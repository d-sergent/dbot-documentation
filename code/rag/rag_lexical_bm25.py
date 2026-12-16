#!/opt/homebrew/bin/python3.11
"""Index lexical SQLite FTS5 (BM25) et fusion RRF pour le RAG D-Bot (P2).

Fournit un rappel lexical exact a 0 appel LLM (< 5 ms par requete) sur les
identifiants alphanumeriques (McMaster-Carr 91292A118, registres 0x7005,
actionneurs RS-06, PA12-CF, symboles Python/C++) en complement de NanoVectorDB
et du graphe LightRAG, suivi d'une fusion RRF (Reciprocal Rank Fusion) devant
le cross-encoder BAAI/bge-reranker-v2-m3-int8.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any, Iterable

_RAG_DIR = str(Path(__file__).resolve().parent)
if _RAG_DIR not in sys.path:
    sys.path.insert(0, _RAG_DIR)

from agent_indexing import is_indexing_lock_active  # noqa: E402
from rag_runtime import env_flag  # noqa: E402

BM25_DB_FILENAME = "lexical_bm25_fts5.sqlite"
DEFAULT_RRF_K = 60
DEFAULT_MAX_SVG_IN_POOL = 2
DEFAULT_IMAGE_EXTS = frozenset({".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tiff"})


def _resolve_max_svg_in_pool(override: int | None = None) -> int | None:
    """Retourne le plafond maximal de chunks .svg dans le pool RRF (None si illimite)."""
    if override is not None:
        val = int(override)
        return None if val < 0 else val
    raw = os.environ.get("RAG_MAX_SVG_IN_POOL", "").strip()
    if raw:
        try:
            val = int(raw)
            return None if val < 0 else val
        except ValueError:
            pass
    return DEFAULT_MAX_SVG_IN_POOL

_TERM_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.\-/:]*")
_WORD_RE = re.compile(r"[^\W_]+", re.UNICODE)
_CODE_LITERAL_RE = re.compile(r"(?:\d|[_\-/:.]|^[A-Z]{2,}$)")

_STOPWORDS = frozenset({
    "le", "la", "les", "de", "des", "du", "un", "une", "et", "ou", "en", "au", "aux",
    "sur", "dans", "par", "pour", "avec", "sans", "sous", "vers", "chez", "entre",
    "est", "sont", "ete", "etre", "avoir", "qui", "que", "quoi", "dont", "quel",
    "quelle", "quels", "quelles", "comment", "pourquoi", "combien", "si", "ce", "cet",
    "cette", "ces", "mon", "ton", "son", "notre", "votre", "leur", "leurs", "plus",
    "moins", "tres", "tout", "tous", "toute", "toutes", "donne", "moi", "peux",
    "the", "and", "for", "with", "from", "that", "this", "what", "how", "why",
    "not", "or", "near",
})


def is_bm25_enabled() -> bool:
    """Indique si la passe BM25 + RRF est activee (RAG_ENABLE_BM25, defaut True)."""
    return env_flag("RAG_ENABLE_BM25", True)


def _quote_fts5_term(term: str) -> str:
    escaped = term.replace('"', '""')
    return f'"{escaped}"'


def extract_fts5_query_terms(query: str) -> tuple[list[str], list[str]]:
    """Extrait les clauses FTS5 securisees et les identifiants exacts d'une requete."""
    raw = str(query or "").strip()
    if not raw:
        return [], []

    seen_clauses: set[str] = set()
    fts_clauses: list[str] = []
    seen_literals: set[str] = set()
    literal_codes: list[str] = []

    def _add_clause(token: str) -> None:
        cleaned = token.strip(".,:/-")
        if len(cleaned) < 2:
            return
        low = cleaned.lower()
        is_code = bool(_CODE_LITERAL_RE.search(cleaned)) and low not in _STOPWORDS
        if low in _STOPWORDS:
            return
        quoted = _quote_fts5_term(cleaned)
        if quoted not in seen_clauses:
            seen_clauses.add(quoted)
            fts_clauses.append(quoted)
        if is_code and low not in seen_literals:
            seen_literals.add(low)
            literal_codes.append(low)

    for match in _TERM_RE.finditer(raw):
        tok = match.group(0)
        _add_clause(tok)
        if any(sep in tok for sep in ("-", "/", ":", ".")):
            for sub in re.split(r"[-/:.]+", tok):
                if len(sub) >= 2 and _CODE_LITERAL_RE.search(sub):
                    _add_clause(sub)

    for match in _WORD_RE.finditer(raw):
        _add_clause(match.group(0))

    return fts_clauses[:24], literal_codes[:16]


def _read_sqlite_meta(con: sqlite3.Connection) -> dict[str, str]:
    try:
        rows = con.execute("SELECT key, value FROM meta").fetchall()
        return {str(k): str(v) for k, v in rows}
    except sqlite3.Error:
        return {}


def ensure_bm25_index(db_path: str | Path, *, force: bool = False) -> Path | None:
    """Construit ou met a jour lexical_bm25_fts5.sqlite si kv_store_text_chunks.json a change."""
    target_dir = Path(db_path)
    chunks_path = target_dir / "kv_store_text_chunks.json"
    if not chunks_path.is_file():
        return None

    try:
        st = chunks_path.stat()
    except OSError:
        return None

    mtime_str = str(st.st_mtime_ns)
    size_str = str(st.st_size)
    sqlite_path = target_dir / BM25_DB_FILENAME

    if not force and sqlite_path.is_file():
        try:
            con = sqlite3.connect(str(sqlite_path), timeout=5.0)
            try:
                meta = _read_sqlite_meta(con)
            finally:
                con.close()
            if meta.get("source_mtime_ns") == mtime_str and meta.get("source_size") == size_str:
                return sqlite_path
        except sqlite3.Error:
            pass

    if is_indexing_lock_active(target_dir):
        return sqlite_path if sqlite_path.is_file() else None

    try:
        raw_chunks = json.loads(chunks_path.read_text(encoding="utf-8"))
    except Exception:
        return sqlite_path if sqlite_path.is_file() else None

    if not isinstance(raw_chunks, dict):
        return sqlite_path if sqlite_path.is_file() else None

    tmp_path = target_dir / f".{BM25_DB_FILENAME}.{os.getpid()}.tmp"
    if tmp_path.exists():
        tmp_path.unlink()

    rows_to_insert: list[tuple[str, str, str, str]] = []
    for chunk_id, entry in raw_chunks.items():
        if not isinstance(entry, dict):
            continue
        content = str(entry.get("content") or "")
        if not content.strip():
            continue
        file_path = str(entry.get("file_path") or "")
        full_doc_id = str(entry.get("full_doc_id") or "")
        rows_to_insert.append((str(chunk_id), file_path, content, full_doc_id))

    con = sqlite3.connect(str(tmp_path), timeout=10.0)
    try:
        con.execute("PRAGMA journal_mode = DELETE")
        con.execute("PRAGMA synchronous = NORMAL")
        con.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        con.execute(
            "CREATE VIRTUAL TABLE chunks_fts USING fts5("
            "chunk_id UNINDEXED, "
            "file_path, "
            "content, "
            "full_doc_id UNINDEXED, "
            "tokenize = \"unicode61 remove_diacritics 2 tokenchars '_'\""
            ")"
        )
        con.executemany(
            "INSERT INTO chunks_fts (chunk_id, file_path, content, full_doc_id) VALUES (?, ?, ?, ?)",
            rows_to_insert,
        )
        con.executemany(
            "INSERT INTO meta (key, value) VALUES (?, ?)",
            [
                ("source_mtime_ns", mtime_str),
                ("source_size", size_str),
                ("chunk_count", str(len(rows_to_insert))),
            ],
        )
        con.commit()
    except Exception:
        con.close()
        if tmp_path.exists():
            tmp_path.unlink()
        raise
    else:
        con.close()

    os.replace(tmp_path, sqlite_path)
    return sqlite_path


def search_bm25_chunks(
    db_path: str | Path,
    query: str,
    *,
    limit: int = 20,
    fetch_limit: int = 80,
) -> list[dict[str, Any]]:
    """Recherche les meilleurs chunks par BM25 + correspondance exacte d'identifiants."""
    clauses, literal_codes = extract_fts5_query_terms(query)
    if not clauses:
        return []

    sqlite_path = ensure_bm25_index(db_path)
    if sqlite_path is None or not sqlite_path.is_file():
        return []

    match_expr = " OR ".join(clauses)
    top_n = max(1, int(limit))
    sql_limit = max(top_n, int(fetch_limit))

    con = sqlite3.connect(str(sqlite_path), timeout=5.0)
    try:
        rows = con.execute(
            "SELECT chunk_id, file_path, content, full_doc_id, "
            "bm25(chunks_fts, 2.0, 1.0) AS raw_bm25 "
            "FROM chunks_fts "
            "WHERE chunks_fts MATCH ? "
            "ORDER BY raw_bm25 ASC "
            "LIMIT ?",
            (match_expr, sql_limit),
        ).fetchall()
    except sqlite3.Error:
        return []
    finally:
        con.close()

    scored: list[dict[str, Any]] = []
    for chunk_id, file_path, content, full_doc_id, raw_bm25 in rows:
        bm25_pos = max(0.0, -float(raw_bm25 or 0.0))
        hay_content = str(content or "").lower()
        hay_path = str(file_path or "").lower()
        exact_hits = sum(
            1 for code in literal_codes if code in hay_content or code in hay_path
        )
        path_hits = sum(1 for code in literal_codes if code in hay_path)
        lexical_score = bm25_pos + (25.0 * exact_hits) + (10.0 * path_hits)
        scored.append(
            {
                "chunk_id": str(chunk_id),
                "id": str(chunk_id),
                "content": str(content or ""),
                "file_path": str(file_path or "source_inconnue"),
                "full_doc_id": str(full_doc_id or ""),
                "bm25_score": lexical_score,
                "exact_hits": exact_hits,
            }
        )

    scored.sort(key=lambda item: (item["exact_hits"], item["bm25_score"]), reverse=True)
    return scored[:top_n]


def _chunk_dedup_key(chunk: dict[str, Any]) -> str:
    cid = str(chunk.get("chunk_id") or chunk.get("id") or "").strip()
    if cid:
        return cid
    src = str(chunk.get("file_path") or "")
    body = str(chunk.get("content") or "")[:240]
    digest = hashlib.md5(f"{src}\0{body}".encode("utf-8"), usedforsecurity=False).hexdigest()
    return f"anon-{digest}"


def _accumulate_rrf_list(
    merged: dict[str, dict[str, Any]],
    scores: dict[str, float],
    sources: dict[str, list[str]],
    ranked_chunks: list[dict[str, Any]],
    *,
    source_tag: str,
    weight: float,
    rrf_k: int,
    exact_hit_bonus: float = 0.0,
) -> None:
    """Agrege un classement candidat dans les tables RRF partagees."""
    for rank, chunk in enumerate(ranked_chunks, start=1):
        if not isinstance(chunk, dict):
            continue
        key = _chunk_dedup_key(chunk)
        if key not in merged:
            merged[key] = dict(chunk)
        else:
            for meta_key in ("bm25_score", "exact_hits", "ppr_score", "ppr_entities"):
                if meta_key in chunk:
                    merged[key][meta_key] = chunk[meta_key]
        exact_hits = int(chunk.get("exact_hits") or 0)
        bonus = float(exact_hit_bonus) * min(3, exact_hits) if exact_hits > 0 else 0.0
        scores[key] = scores.get(key, 0.0) + (float(weight) / float(rrf_k + rank)) + bonus
        src_list = sources.setdefault(key, [])
        if source_tag not in src_list:
            src_list.append(source_tag)


def rrf_fuse_chunks(
    primary_chunks: list[dict[str, Any]],
    bm25_chunks: list[dict[str, Any]],
    *,
    extra_ranked_lists: Iterable[tuple[str, list[dict[str, Any]], float]] | None = None,
    pool_limit: int = 20,
    rrf_k: int = DEFAULT_RRF_K,
    primary_weight: float = 1.0,
    bm25_weight: float = 1.0,
    exact_hit_bonus: float = 0.02,
    max_svg_in_pool: int | None = None,
) -> tuple[list[dict[str, Any]], int]:
    """Fusionne LightRAG, BM25 et d'eventuelles sources (ex. PPR) par Reciprocal Rank Fusion."""
    extras = [
        (str(tag), list(items), float(w))
        for tag, items, w in (extra_ranked_lists or ())
        if items
    ]
    if not bm25_chunks and not extras:
        return list(primary_chunks), 0

    k = max(1, int(rrf_k))
    merged: dict[str, dict[str, Any]] = {}
    scores: dict[str, float] = {}
    sources: dict[str, list[str]] = {}
    primary_keys: set[str] = {
        _chunk_dedup_key(c) for c in primary_chunks if isinstance(c, dict)
    }

    _accumulate_rrf_list(
        merged,
        scores,
        sources,
        primary_chunks,
        source_tag="lightrag",
        weight=primary_weight,
        rrf_k=k,
    )
    if bm25_chunks:
        _accumulate_rrf_list(
            merged,
            scores,
            sources,
            bm25_chunks,
            source_tag="bm25",
            weight=bm25_weight,
            rrf_k=k,
            exact_hit_bonus=exact_hit_bonus,
        )
    for tag, items, weight in extras:
        _accumulate_rrf_list(
            merged,
            scores,
            sources,
            items,
            source_tag=tag,
            weight=weight,
            rrf_k=k,
        )

    ordered_keys = sorted(
        merged.keys(),
        key=lambda k_id: (
            scores[k_id],
            int(merged[k_id].get("exact_hits") or 0),
            float(merged[k_id].get("ppr_score") or 0.0),
            1 if k_id in primary_keys else 0,
        ),
        reverse=True,
    )

    cap = max(1, int(pool_limit))
    svg_cap = _resolve_max_svg_in_pool(max_svg_in_pool)
    fused: list[dict[str, Any]] = []
    deferred_svg_keys: list[str] = []
    svg_count = 0

    for key in ordered_keys:
        if len(fused) >= cap:
            break
        item = merged[key]
        is_svg = os.path.splitext(str(item.get("file_path") or ""))[1].lower() == ".svg"
        if is_svg and svg_cap is not None and svg_count >= svg_cap:
            deferred_svg_keys.append(key)
            continue
        item["rrf_score"] = round(scores[key], 6)
        item["retrieval_sources"] = sources.get(key, [])
        fused.append(item)
        if is_svg:
            svg_count += 1

    for key in deferred_svg_keys:
        if len(fused) >= cap:
            break
        item = merged[key]
        item["rrf_score"] = round(scores[key], 6)
        item["retrieval_sources"] = sources.get(key, [])
        fused.append(item)

    injected_kept = sum(1 for item in fused if _chunk_dedup_key(item) not in primary_keys)
    return fused, injected_kept


def merge_rag_and_bm25_chunks(
    db_path: str | Path,
    query: str,
    primary_chunks: list[dict[str, Any]],
    *,
    pool_limit: int = 20,
    skip_images: bool = True,
    image_exts: Iterable[str] = DEFAULT_IMAGE_EXTS,
    enabled: bool | None = None,
    extra_ranked_lists: Iterable[tuple[str, list[dict[str, Any]], float]] | None = None,
    max_svg_in_pool: int | None = None,
) -> tuple[list[dict[str, Any]], int]:
    """Execute BM25 + fusion RRF (avec sources supplementaires optionnelles type PPR)."""
    active = is_bm25_enabled() if enabled is None else bool(enabled)
    extras = [
        (str(tag), list(items), float(w))
        for tag, items, w in (extra_ranked_lists or ())
        if items
    ]
    svg_cap = _resolve_max_svg_in_pool(max_svg_in_pool)
    bm25_hits: list[dict[str, Any]] = []
    if active:
        try:
            fetch_k = max(pool_limit * 2, 30) if svg_cap is not None else max(pool_limit, 20)
            bm25_hits = search_bm25_chunks(db_path, query, limit=fetch_k)
            if skip_images and bm25_hits:
                exts = frozenset(ext.lower() for ext in image_exts)
                bm25_hits = [
                    c
                    for c in bm25_hits
                    if os.path.splitext(str(c.get("file_path") or ""))[1].lower() not in exts
                ]
        except Exception:
            bm25_hits = []

    if not bm25_hits and not extras:
        return list(primary_chunks), 0

    try:
        return rrf_fuse_chunks(
            primary_chunks,
            bm25_hits,
            extra_ranked_lists=extras,
            pool_limit=pool_limit,
            max_svg_in_pool=max_svg_in_pool,
        )
    except Exception:
        return list(primary_chunks), 0
