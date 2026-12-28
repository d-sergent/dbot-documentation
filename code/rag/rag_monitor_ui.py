#!/opt/homebrew/bin/python3.11
"""Mini-site web local FastAPI de monitoring qualite pour LightRAG D-Bot.

Fonctionne en mode strictement non-intrusif (lecture seule JSON/GraphML +
retrieval vectoriel en memoire NumPy/FastEmbed) meme lorsqu'une indexation
index_docs.py est active en parallele. Toute action d'ecriture est bloquee
(HTTP 409) des que .indexing.lock ou index_docs.py est actif.
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import numpy as np
import uvicorn
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, Field

_RAG_DIR = str(Path(__file__).resolve().parent)
if _RAG_DIR not in sys.path:
    sys.path.insert(0, _RAG_DIR)

from agent_indexing import IMAGE_EXTS, compute_rag_disk_stamp, is_indexing_lock_active  # noqa: E402
from rag_authority import apply_authority_reranking  # noqa: E402
from rag_graph_explorer import GraphExplorerService  # noqa: E402
from rag_impact_check import (  # noqa: E402
    acknowledge_impact,
    compute_impact_report,
    resolve_state_path,
)
from rag_okf import (  # noqa: E402
    archive_markdown_with_okf,
    build_prefilled_okf_template,
    generate_okf_indexes,
    maintain_okf_hygiene,
    parse_okf_frontmatter,
    validate_okf_corpus,
)
from rag_power import DEFAULT_SLEEP_GRACE_SECONDS, NightSleepController  # noqa: E402
from rag_runtime import (  # noqa: E402
    DEFAULT_RERANK_POOL_SIZE,
    build_embed_model,
    build_rerank_model,
    embed_texts_chunked,
    score_documents_with_reranker,
)
from rag_quality_audit import (  # noqa: E402
    DEFAULT_AUDIT_MD_PATH,
    DEFAULT_BENCHMARK_PATH,
    DEFAULT_DB_PATH,
    DEFAULT_DOCS_ROOT,
    DEFAULT_LOG_PATH,
    _safe_read_json,
    detect_live_indexing_status,
    export_static_html_report,
    inspect_document_detail,
    resolve_all_cad_sources,
    run_full_audit,
)
from repair_db_sync import merge_graph_entities  # noqa: E402
from rag_studio_service import (  # noqa: E402
    DBOT_SYSTEM_PROMPT_BASE,
    DEFAULT_FUSION_SNAPSHOTS_ROOT,
    DEFAULT_SNAPSHOTS_ROOT,
    build_antigravity_dispatch_prompt,
    build_cad_drift_messages,
    build_chat_context,
    build_system_prompt,
    build_vlm_cad_context,
    capture_physcad_live_view,
    complete_llm_chat,
    dispatch_to_antigravity,
    encode_image_file_b64,
    get_engines_status,
    list_visual_snapshots,
    load_arena_questions,
    resolve_profile_target,
    resolve_snapshot_path,
    run_arena_comparison,
    search_searxng,
    start_searxng,
    stop_searxng,
    stream_llm_chat,
    unload_ollama_models,
)
from source_key_utils import (  # noqa: E402
    canonical_source_name,
    extract_rel_path,
    extract_section_key,
)

DEFAULT_CACHE_DIR = os.environ.get(
    "FASTEMBED_CACHE_PATH",
    "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/models_cache",
)
_MODEL_NAME_RE = re.compile(r"^[A-Za-z0-9_.:/-]{1,80}$")


class RetrievalRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=600)
    top_k: int = Field(default=8, ge=1, le=30)
    use_reranker: bool = True
    skip_images: bool = True


class ReindexRequest(BaseModel):
    rel_paths: list[str] = Field(..., min_length=1, max_length=100)
    provider: str = Field(default="auto")
    model: str | None = Field(default=None)
    summary_mode: str = Field(default="deterministic")
    gleaning_mode: str = Field(default="adaptive")
    batch_size: int = Field(default=8, ge=1, le=32)
    mirror_backup: bool = Field(default=False)
    no_section_split: bool = Field(default=False)
    incremental: bool = Field(default=True)
    keep_awake: bool = Field(default=True)
    sleep_after: bool | None = Field(default=None)


class AutoHealRequest(BaseModel):
    mode: str = Field(default="incremental", pattern="^(incremental|legacy_critical|fix_syntax)$")
    provider: str = Field(default="auto")
    summary_mode: str = Field(default="deterministic")
    gleaning_mode: str = Field(default="adaptive")
    batch_size: int = Field(default=8, ge=1, le=32)
    mirror_backup: bool = Field(default=True)
    max_files: int = Field(default=10, ge=1, le=50)
    keep_awake: bool = Field(default=True)
    sleep_after: bool | None = Field(default=None)


class HygieneRequest(BaseModel):
    full_hygiene: bool = Field(default=True)
    sync_mirror: bool = Field(default=False)
    dry_run: bool = Field(default=False)
    keep_awake: bool = Field(default=True)
    sleep_after: bool | None = Field(default=None)


class UnloadOllamaRequest(BaseModel):
    models: list[str] = Field(default_factory=list, max_length=16)


class WebSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=600)
    max_results: int = Field(default=5, ge=1, le=8)
    categories: str = Field(default="general", pattern="^(general|it|science|news)$")
    fetch_pages: bool = True


class ChatMessageInput(BaseModel):
    role: str = Field(..., pattern="^(user|assistant)$")
    content: str = Field(..., min_length=1, max_length=16000)


class ChatStreamRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=4000)
    profile: str = Field(default="ollama_gemma4")
    context_mode: str = Field(default="hybrid", pattern="^(hybrid|naive|file|okf|none)$")
    target_rel_path: str | None = Field(default=None, max_length=500)
    top_k: int = Field(default=8, ge=1, le=20)
    thinking: bool = Field(default=False)
    use_web: bool = Field(default=False)
    web_max_results: int = Field(default=5, ge=1, le=8)
    web_categories: str = Field(default="general", pattern="^(general|it|science|news)$")
    web_fetch_pages: bool = Field(default=True)
    history: list[ChatMessageInput] = Field(default_factory=list, max_length=20)
    max_tokens: int = Field(default=1800, ge=64, le=8192)
    custom_url: str | None = Field(default=None, max_length=300)
    custom_model: str | None = Field(default=None, max_length=120)


class VlmAnalyzeRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=4000)
    profile: str = Field(default="ollama_gemma4")
    snapshot_rel_path: str | None = Field(default=None, max_length=500)
    image_b64: str | None = Field(default=None, max_length=15_000_000)
    include_cad_context: bool = Field(default=True)
    thinking: bool = Field(default=False)
    max_tokens: int = Field(default=1600, ge=64, le=4096)


class CadDiagnoseRequest(BaseModel):
    mode: str = Field(default="diagnose", pattern="^(diagnose|diff)$")
    profile: str = Field(default="ollama_gemma4")
    rel_path: str = Field(default="", max_length=500)
    drift_item: dict[str, Any] = Field(default_factory=dict)
    thinking: bool = Field(default=False)


class AntigravityDispatchRequest(BaseModel):
    scope: str = Field(default="manual_all", pattern="^(single|selected|manual_all|cad_all|impact_all)$")
    rel_paths: list[str] = Field(default_factory=list, max_length=50)
    launch: bool = Field(default=True)
    model: str = Field(default="pro", pattern="^(flash_lite|flash|pro)$")


class ArenaTargetInput(BaseModel):
    profile: str = Field(..., min_length=1, max_length=60)
    custom_url: str | None = Field(default=None, max_length=300)
    custom_model: str | None = Field(default=None, max_length=120)
    thinking: bool = Field(default=False)


class ArenaRunRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    targets: list[ArenaTargetInput] = Field(..., min_length=2, max_length=4)
    use_rag: bool = Field(default=True)
    use_web: bool = Field(default=False)
    context_mode: str = Field(default="hybrid", pattern="^(hybrid|naive)$")
    unload_ollama_between: bool = Field(default=True)
    expected_token: str | None = Field(default=None, max_length=200)
    max_tokens: int = Field(default=1200, ge=64, le=4096)


class GraphCompareRequest(BaseModel):
    entities: list[str] = Field(..., min_length=2, max_length=5)
    max_neighbors_per_side: int = Field(default=45, ge=10, le=120)


class AliasUpdateRequest(BaseModel):
    action: str = Field(
        ...,
        pattern="^(add_alias|remove_alias|protect|unprotect|add_stop_hub|remove_stop_hub)$",
    )
    source: str = Field(..., min_length=1, max_length=200)
    target: str | None = Field(default=None, max_length=200)


class MergeAliasesRequest(BaseModel):
    include_syntactic: bool = Field(default=True)
    dry_run: bool = Field(default=True)
    reembed: bool = Field(default=True)
    sync_mirror: bool = Field(default=False)
    make_backup: bool = Field(default=True)
    keep_awake: bool = Field(default=True)
    sleep_after: bool | None = Field(default=None)


class NightModeRequest(BaseModel):
    enabled: bool
    grace_seconds: int = Field(default=DEFAULT_SLEEP_GRACE_SECONDS, ge=5, le=600)
    sleep_on_error: bool = Field(default=True)


class OkfGenerateRequest(BaseModel):
    apply: bool = Field(default=False)


class OkfArchiveRequest(BaseModel):
    rel_path: str = Field(..., min_length=1, max_length=500)
    superseded_by: str = Field(default="", max_length=500)
    dry_run: bool = Field(default=False)


class ImpactAckRequest(BaseModel):
    scope: Literal["pair", "source", "all"]
    source_rel_path: str = Field(default="", max_length=500)
    target_rel_path: str = Field(default="", max_length=500)
    reason: str = Field(default="no_impact", max_length=120)


class PhyscadJobRequest(BaseModel):
    action: str = Field(..., min_length=1, max_length=32)
    sub: Literal["torse", "tete"] = Field(default="torse")
    rev: str = Field(default="", max_length=32)
    note: str = Field(default="", max_length=240)


_PHYSCAD_REV_RE = re.compile(r"^v\d{1,4}(?:_[A-Za-z0-9_-]{1,24})?$")
_PHYSCAD_CTRL_RE = re.compile(r"[\x00-\x1f\x7f]+")
_FREECAD_CMD_BIN = "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"


class _AuditCache:
    """Cache thread-safe a duree de vie bornee pour accelerer la navigation UI."""

    def __init__(
        self,
        *,
        db_path: Path,
        docs_root: Path,
        log_path: Path,
        ttl_s: float = 20.0,
    ) -> None:
        self.db_path = Path(db_path)
        self.docs_root = Path(docs_root)
        self.log_path = Path(log_path)
        self.ttl_s = ttl_s
        self._lock = threading.Lock()
        self._cached_at = 0.0
        self._report: dict[str, Any] | None = None

    def get_report(self, force_refresh: bool = False) -> dict[str, Any]:
        with self._lock:
            now = time.monotonic()
            if (
                not force_refresh
                and self._report is not None
                and (now - self._cached_at) < self.ttl_s
            ):
                # Actualise uniquement le statut temps reel sans relire les 230 Mo de cache
                refreshed = dict(self._report)
                refreshed["live_indexing"] = detect_live_indexing_status(
                    self.db_path, self.log_path
                )
                return refreshed

        report = run_full_audit(
            db_path=self.db_path,
            docs_root=self.docs_root,
            log_path=self.log_path,
            include_log_scan=True,
        )
        with self._lock:
            self._report = report
            self._cached_at = time.monotonic()
        return report


_LEX_STOPWORDS = frozenset(
    {
        "les", "des", "une", "pour", "par", "avec", "dans", "sur", "est", "sont",
        "qui", "que", "quel", "quelle", "quelles", "quels", "plus", "sans", "sous",
        "cette", "tout", "elle", "entre", "associe", "associee", "associes",
        "associees", "utilise", "utilisee", "utilisees", "specifie", "specifiee",
        "valeur", "calcule", "calculee", "indiquee", "reste", "fixation",
        "traversante", "couple", "serrage", "deux", "ainsi",
    }
)
_LEX_RARE_NUM_RE = re.compile(r"\b\d+(?:\.\d+)+\b")
_LEX_CATALOG_RE = re.compile(r"\b(?:9\d{4}[a-z]\d{3}|rs-?0\d|bmi270|dm20|dw20|rb8016|kt|m[3-8]|imu|dyneema)\b")
_LEX_WORD_RE = re.compile(r"[a-z0-9]{2,}")


def _norm_lex(text: str) -> str:
    """Normalise accents, casse et virgules decimales pour le rappel lexical."""
    nfd = unicodedata.normalize("NFKD", text or "")
    folded = "".join(ch for ch in nfd if not unicodedata.combining(ch)).lower()
    return re.sub(r"(\d),(\d)", r"\1.\2", folded)


def _extract_query_terms(query: str) -> tuple[list[str], list[str], list[str]]:
    """Extrait termes techniques rares, termes generaux et bigrammes de la requete."""
    norm_q = _norm_lex(query)
    rare: list[str] = []
    seen_rare: set[str] = set()
    for pat in (_LEX_RARE_NUM_RE, _LEX_CATALOG_RE):
        for m in pat.finditer(norm_q):
            tok = m.group(0)
            if tok not in seen_rare:
                seen_rare.add(tok)
                rare.append(tok)

    general: list[str] = []
    seen_gen: set[str] = set()
    for w in _LEX_WORD_RE.findall(norm_q):
        if len(w) >= 4 and w not in _LEX_STOPWORDS and w not in seen_rare and w not in seen_gen:
            seen_gen.add(w)
            general.append(w)

    bigrams = [f"{general[i]} {general[i + 1]}" for i in range(len(general) - 1)]
    return rare, general, bigrams


def _score_row_lexical(norm_text: str, rare: list[str], general: list[str], bigrams: list[str]) -> float:
    if not norm_text:
        return 0.0
    score = 0.0
    for term in rare:
        if term in norm_text:
            score += 3.0
    for term in general:
        if term in norm_text:
            score += 1.0
    for bg in bigrams:
        if bg in norm_text:
            score += 2.0
    return score


class _ReadOnlyVectorSearcher:
    """Moteur vectoriel + rappel lexical + reranker en memoire pure sans instancier LightRAG."""

    def __init__(
        self,
        db_path: Path,
        cache_dir: str = DEFAULT_CACHE_DIR,
        docs_root: Path = DEFAULT_DOCS_ROOT,
    ) -> None:
        self.db_path = Path(db_path)
        self.cache_dir = cache_dir
        self.docs_root = Path(docs_root)
        self._lock = threading.Lock()
        self._stamp: tuple | None = None
        self._rows: list[dict[str, Any]] = []
        self._norm_matrix: np.ndarray | None = None
        self._tc_map: dict[str, Any] = {}
        self._doc_rel_map: dict[str, str] = {}
        self._doc_section_map: dict[str, str | None] = {}
        self._row_norm_texts: list[str] = []
        self._embed_model: Any = None
        self._rerank_model: Any = None

    def _ensure_models(self, need_rerank: bool) -> None:
        if self._embed_model is None:
            self._embed_model = build_embed_model(self.cache_dir)
        if need_rerank and self._rerank_model is None:
            self._rerank_model = build_rerank_model(self.cache_dir)

    def _ensure_index_loaded(self) -> None:
        cur_stamp = compute_rag_disk_stamp(self.db_path)
        if self._norm_matrix is not None and cur_stamp == self._stamp:
            return
        vdb_raw, err = _safe_read_json(self.db_path / "vdb_chunks.json")
        if not isinstance(vdb_raw, dict):
            raise RuntimeError(err or "Impossible de lire vdb_chunks.json")
        tc_raw, _ = _safe_read_json(self.db_path / "kv_store_text_chunks.json")
        tc_map = tc_raw if isinstance(tc_raw, dict) else {}
        fd_raw, _ = _safe_read_json(self.db_path / "kv_store_full_docs.json")
        fd_map = fd_raw if isinstance(fd_raw, dict) else {}

        doc_rel_map: dict[str, str] = {}
        doc_section_map: dict[str, str | None] = {}
        for did, fd_entry in fd_map.items():
            if not isinstance(fd_entry, dict):
                continue
            fd_txt = str(fd_entry.get("content") or "")
            rel = extract_rel_path(fd_txt)
            if rel:
                doc_rel_map[str(did)] = rel
            sec = extract_section_key(fd_txt)
            if sec:
                doc_section_map[str(did)] = sec

        dim = int(vdb_raw.get("embedding_dim", 1024))
        rows = list(vdb_raw.get("data") or [])
        mat_b64 = vdb_raw.get("matrix") or ""
        if rows and mat_b64:
            mat = np.frombuffer(base64.b64decode(mat_b64), dtype=np.float32).reshape(-1, dim)
            norms = np.linalg.norm(mat, axis=1, keepdims=True)
            norms = np.where(norms == 0.0, 1.0, norms)
            norm_mat = mat / norms
        else:
            norm_mat = np.empty((0, dim), dtype=np.float32)

        row_norm_texts: list[str] = []
        for row in rows:
            cid = str(row.get("__id__", ""))
            tc_row = tc_map.get(cid) if isinstance(tc_map.get(cid), dict) else {}
            content = str(tc_row.get("content") or row.get("content") or "")
            row_norm_texts.append(_norm_lex(content))

        self._rows = rows
        self._norm_matrix = norm_mat
        self._tc_map = tc_map
        self._doc_rel_map = doc_rel_map
        self._doc_section_map = doc_section_map
        self._row_norm_texts = row_norm_texts
        self._stamp = cur_stamp

    def search(
        self,
        query: str,
        *,
        top_k: int = 8,
        use_reranker: bool = True,
        skip_images: bool = True,
        apply_authority: bool = True,
    ) -> list[dict[str, Any]]:
        with self._lock:
            self._ensure_index_loaded()
            self._ensure_models(need_rerank=use_reranker)
            if self._norm_matrix is None or len(self._rows) == 0:
                return []

            q_vec = embed_texts_chunked(self._embed_model, [query], context="query")[0]
            q_norm = float(np.linalg.norm(q_vec))
            if q_norm > 0.0:
                q_vec = q_vec / q_norm
            sims = self._norm_matrix @ q_vec

            dense_pool = min(len(self._rows), max(top_k * 6, 45))
            top_dense_idx = [int(i) for i in np.argsort(sims)[::-1][:dense_pool]]
            seen_idx = set(top_dense_idx)

            rare_terms, gen_terms, bigrams = _extract_query_terms(query)
            lex_scores: dict[int, float] = {}
            if rare_terms or gen_terms:
                lex_candidates: list[tuple[float, int]] = []
                for idx, norm_txt in enumerate(self._row_norm_texts):
                    sc = _score_row_lexical(norm_txt, rare_terms, gen_terms, bigrams)
                    if sc > 0.0:
                        lex_scores[idx] = sc
                        if idx not in seen_idx and sc >= 2.0:
                            lex_candidates.append((sc + 0.1 * float(sims[idx]), idx))
                lex_candidates.sort(key=lambda item: item[0], reverse=True)
                top_lex_idx = [idx for _, idx in lex_candidates[:20]]
            else:
                top_lex_idx = []

            merged_idx = top_dense_idx + top_lex_idx

            candidates: list[dict[str, Any]] = []
            for idx in merged_idx:
                row = self._rows[int(idx)]
                cid = str(row.get("__id__", ""))
                tc_row = self._tc_map.get(cid) if isinstance(self._tc_map.get(cid), dict) else {}
                content = str(tc_row.get("content") or row.get("content") or "")
                file_path = str(tc_row.get("file_path") or row.get("file_path") or "")
                full_doc_id = str(row.get("full_doc_id") or tc_row.get("full_doc_id") or "")

                rel_hint = ""
                for line in content.splitlines()[:6]:
                    if line.startswith("Fichier:"):
                        rel_hint = line.split(":", 1)[1].strip()
                        break

                resolved_fp = (
                    rel_hint
                    or self._doc_rel_map.get(full_doc_id)
                    or canonical_source_name(file_path)
                    or file_path
                )
                ext = Path(resolved_fp).suffix.lower()
                if skip_images and ext in IMAGE_EXTS:
                    continue
                candidates.append(
                    {
                        "chunk_id": cid,
                        "full_doc_id": full_doc_id,
                        "file_path": resolved_fp,
                        "section_key": self._doc_section_map.get(full_doc_id),
                        "cosine_score": round(float(sims[int(idx)]), 4),
                        "lexical_score": round(float(lex_scores.get(int(idx), 0.0)), 2),
                        "rerank_score": None,
                        "content": content,
                    }
                )

            candidates.sort(
                key=lambda c: c["cosine_score"] + min(0.30, 0.05 * c["lexical_score"]),
                reverse=True,
            )
            if use_reranker and self._rerank_model is not None and candidates:
                pool_limit = max(top_k, DEFAULT_RERANK_POOL_SIZE)
                rerank_pool = candidates[:pool_limit]
                texts = [c["content"] for c in rerank_pool]
                scores = score_documents_with_reranker(self._rerank_model, query, texts)
                for cand, s_val in zip(rerank_pool, scores):
                    cand["rerank_score"] = round(float(s_val), 4)
                for cand in candidates[pool_limit:]:
                    cand["rerank_score"] = 0.0
                candidates.sort(
                    key=lambda c: (
                        c["rerank_score"] if c["rerank_score"] is not None else 0.0,
                        c["cosine_score"] + min(0.30, 0.05 * c["lexical_score"]),
                    ),
                    reverse=True,
                )

            if apply_authority and candidates:
                score_field = (
                    "rerank_score"
                    if (use_reranker and self._rerank_model is not None)
                    else "cosine_score"
                )
                candidates = apply_authority_reranking(
                    candidates,
                    docs_root=self.docs_root,
                    score_key=score_field,
                    fallback_score_key="cosine_score",
                )

            return candidates[:top_k]


def _validate_target_rel_paths(rel_paths: list[str], docs_root: Path) -> list[str]:
    root_resolved = docs_root.resolve()
    validated: list[str] = []
    seen: set[str] = set()
    for raw in rel_paths:
        cand = (root_resolved / raw).resolve()
        if not cand.is_relative_to(root_resolved) or not cand.is_file():
            raise HTTPException(
                status_code=400, detail=f"Chemin fichier invalide ou introuvable: {raw}"
            )
        rel = str(cand.relative_to(root_resolved))
        if rel not in seen:
            seen.add(rel)
            validated.append(rel)
    return validated


def _run_benchmark_eval(
    searcher: _ReadOnlyVectorSearcher,
    benchmark_path: Path,
    *,
    top_k: int = 10,
    use_reranker: bool = True,
) -> dict[str, Any]:
    raw, err = _safe_read_json(benchmark_path)
    if not isinstance(raw, dict):
        raise HTTPException(status_code=404, detail=err or "Benchmark QA introuvable")

    qa_items = list(raw.get("data_recipes_qa") or [])
    results: list[dict[str, Any]] = []
    r1 = 0
    r5 = 0
    r10 = 0
    mrr_sum = 0.0
    tok_hits = 0

    for item in qa_items:
        q = str(item.get("question") or "")
        expected_doc = str(item.get("source_doc") or "")
        expected_tok = str(item.get("numeric_token") or "").replace(",", ".").strip()
        hits = searcher.search(q, top_k=top_k, use_reranker=use_reranker, skip_images=True)

        rank: int | None = None
        tok_found = False
        for idx, h in enumerate(hits, 1):
            fp = h["file_path"]
            if expected_doc and (expected_doc in fp or os.path.basename(fp) == expected_doc):
                if rank is None:
                    rank = idx
            if expected_tok and expected_tok in h["content"].replace(",", "."):
                tok_found = True

        if rank is not None:
            if rank <= 1:
                r1 += 1
            if rank <= 5:
                r5 += 1
            if rank <= 10:
                r10 += 1
            mrr_sum += 1.0 / rank
        if tok_found:
            tok_hits += 1

        results.append(
            {
                "id": item.get("id"),
                "category": item.get("category"),
                "source_doc": expected_doc,
                "numeric_token": item.get("numeric_token"),
                "question": q,
                "matched_rank": rank,
                "token_found": tok_found,
                "top_hit_file": hits[0]["file_path"] if hits else "",
                "top_hit_score": (
                    hits[0]["rerank_score"]
                    if hits and hits[0]["rerank_score"] is not None
                    else (hits[0]["cosine_score"] if hits else 0.0)
                ),
            }
        )

    n = max(1, len(qa_items))
    return {
        "benchmark_name": raw.get("benchmark_name", "D-Bot QA Benchmark"),
        "total_questions": len(qa_items),
        "recall_at_1": round(r1 / n, 3),
        "recall_at_5": round(r5 / n, 3),
        "recall_at_10": round(r10 / n, 3),
        "mrr": round(mrr_sum / n, 3),
        "numeric_token_hit_rate": round(tok_hits / n, 3),
        "items": results,
    }


def _build_dashboard_html() -> str:
    """Retourne l'application monopage du cockpit qualite (zero CDN externe)."""
    return """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>D-Bot LightRAG — Cockpit Qualite</title>
<style>
:root {
  --bg:#0b1120; --panel:#111a2e; --card:#16223b; --border:#273654;
  --text:#e2e8f0; --muted:#94a3b8; --accent:#38bdf8;
  --ok:#10b981; --warn:#f59e0b; --crit:#ef4444;
}
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--text); font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; font-size:14px; }
header { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px; padding:14px 20px; background:var(--panel); border-bottom:1px solid var(--border); position:sticky; top:0; z-index:20; }
.brand { display:flex; align-items:center; gap:10px; font-weight:700; font-size:16px; }
.pill { display:inline-flex; align-items:center; gap:6px; padding:4px 10px; border-radius:999px; font-size:12px; font-weight:600; border:1px solid var(--border); background:var(--card); }
.pill.live { background:#451a03; border-color:#f59e0b; color:#fde68a; }
.pill.idle { background:#052e16; border-color:#10b981; color:#a7f3d0; }
.dot { width:8px; height:8px; border-radius:50%; background:currentColor; }
.pill.live .dot { animation:pulse 1.4s infinite; }
@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.25} }
.actions { display:flex; gap:8px; align-items:center; flex-wrap:wrap; }
button, select, input { background:var(--card); color:var(--text); border:1px solid var(--border); border-radius:8px; padding:7px 12px; font-size:13px; }
button { cursor:pointer; font-weight:600; }
button:hover:not(:disabled) { border-color:var(--accent); color:#fff; }
button.primary { background:#0284c7; border-color:#0284c7; color:#fff; }
button.danger { background:#991b1b; border-color:#dc2626; color:#fff; }
button:disabled { opacity:0.45; cursor:not-allowed; }
nav.tabs { display:flex; gap:6px; padding:10px 20px; background:#0e1729; border-bottom:1px solid var(--border); overflow-x:auto; }
nav.tabs button { background:transparent; border:1px solid transparent; color:var(--muted); padding:8px 14px; }
nav.tabs button.active { background:var(--card); border-color:var(--border); color:var(--accent); }
main { padding:16px 24px; width:100%; max-width:none; margin:0; }
.tab-pane { display:none; }
.tab-pane.active { display:block; }
.kpi-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; margin-bottom:18px; }
.card { background:var(--card); border:1px solid var(--border); border-radius:10px; padding:14px; min-width:0; }
.kpi-val { font-size:24px; font-weight:700; color:var(--accent); }
.kpi-lbl { font-size:12px; color:var(--muted); margin-top:4px; }
.two-col { display:grid; grid-template-columns:minmax(0, 1fr) minmax(0, 1fr); gap:14px; margin-bottom:16px; }
@media (max-width:960px) { .two-col { grid-template-columns:1fr; } }
.bar-row { display:flex; align-items:center; gap:10px; margin:7px 0; font-size:12px; }
.bar-lbl { width:190px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; color:var(--muted); }
.bar-track { flex:1; height:10px; background:#0b1120; border-radius:999px; overflow:hidden; }
.bar-fill { height:100%; background:var(--accent); border-radius:999px; }
.toolbar { display:flex; flex-wrap:wrap; gap:8px; margin-bottom:12px; align-items:center; }
table { width:100%; border-collapse:collapse; background:var(--panel); border:1px solid var(--border); border-radius:10px; overflow:hidden; font-size:12.5px; }
th, td { padding:8px 10px; border-bottom:1px solid var(--border); text-align:left; vertical-align:top; }
th { background:#0b1220; color:var(--muted); font-weight:600; position:sticky; top:0; }
tr:hover td { background:#18243f; }
.badge { display:inline-block; padding:2px 8px; border-radius:999px; font-weight:700; font-size:11px; }
.badge.critical { background:#7f1d1d; color:#fecaca; }
.badge.warning { background:#78350f; color:#fde68a; }
.badge.healthy { background:#064e3b; color:#a7f3d0; }
.action-pill { display:inline-block; padding:2px 8px; border-radius:999px; font-weight:700; font-size:11px; border:1px solid transparent; }
.action-pill.auto { background:#064e3b; color:#6ee7b7; border-color:#10b981; }
.action-pill.semi { background:#1e3a8a; color:#bfdbfe; border-color:#3b82f6; }
.action-pill.manual { background:#451a03; color:#fde68a; border-color:#f59e0b; }
.action-pill.ok { background:#0f172a; color:#94a3b8; border-color:#334155; }
.tag { display:inline-block; padding:2px 6px; margin:1px 3px 1px 0; border-radius:5px; font-size:11px; background:#0f172a; border:1px solid var(--border); color:#cbd5e1; }
code, pre { font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:12px; }
pre { background:#090f1d; border:1px solid var(--border); border-radius:8px; padding:10px; overflow:auto; max-height:280px; white-space:pre-wrap; word-break:break-word; }
.split { display:grid; grid-template-columns:minmax(0, 1.1fr) minmax(0, 1fr); gap:14px; }
@media (max-width:1100px) { .split { grid-template-columns:1fr; } }
.banner-ro { display:none; margin-bottom:14px; padding:14px 16px; border-radius:10px; background:#1c140a; border:1px solid #d97706; color:#fef3c7; }
.banner-ro.show { display:block; }
.live-hdr { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px; margin-bottom:8px; }
.live-title { font-size:14.5px; font-weight:700; color:#fef3c7; display:flex; flex-wrap:wrap; align-items:center; gap:8px; }
.live-pct { font-size:17px; font-weight:800; color:#fbbf24; }
.live-kpis { display:flex; flex-wrap:wrap; gap:6px; align-items:center; }
.live-kpi { display:inline-flex; align-items:center; gap:5px; padding:3px 9px; border-radius:999px; font-size:12px; background:#0f172a; border:1px solid #334155; color:#e2e8f0; }
.live-kpi.eta { background:#0c2d48; border-color:#38bdf8; color:#bae6fd; font-weight:600; }
.live-grid { display:grid; grid-template-columns:minmax(0, 1.35fr) minmax(0, 1fr) minmax(0, 1fr); gap:10px; margin-top:10px; }
@media (max-width:1050px) { .live-grid { grid-template-columns:1fr; } }
.live-col { background:#0f172a; border:1px solid #273654; border-radius:8px; padding:9px 11px; min-width:0; }
.live-col-hdr { font-size:11.5px; font-weight:700; text-transform:uppercase; letter-spacing:0.4px; margin-bottom:6px; display:flex; justify-content:space-between; align-items:center; }
.live-col-hdr.active { color:#fbbf24; }
.live-col-hdr.done { color:#34d399; }
.live-col-hdr.pending { color:#94a3b8; }
.live-doc-row { margin-bottom:7px; font-size:12px; }
.live-doc-row:last-child { margin-bottom:0; }
.live-doc-top { display:flex; justify-content:space-between; gap:8px; align-items:baseline; }
.live-doc-name { color:#f1f5f9; font-weight:600; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.live-doc-meta { color:#94a3b8; font-size:11.5px; white-space:nowrap; }
.live-mini-track { height:5px; background:#1e293b; border-radius:999px; overflow:hidden; margin-top:4px; }
.live-mini-fill { height:100%; background:#f59e0b; border-radius:999px; }
.live-chip-list { display:flex; flex-direction:column; gap:4px; max-height:145px; overflow:auto; }
.live-item { font-size:12px; color:#cbd5e1; display:flex; justify-content:space-between; gap:6px; align-items:center; }
.live-item-name { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.live-item-meta { color:#94a3b8; font-size:11px; white-space:nowrap; }
.live-item.done { color:#a7f3d0; }
.live-item.pending { color:#94a3b8; }
.live-item.failed { color:#fecaca; }
.live-op { margin-top:8px; padding-top:7px; border-top:1px solid #1e293b; font-size:11.5px; color:#cbd5e1; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.live-foot { margin-top:8px; font-size:11.5px; color:#d6b27c; display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; }
#subgraph-svg { width:100%; height:420px; background:#090f1d; border:1px solid var(--border); border-radius:10px; }
.muted { color:var(--muted); }
.modal-backdrop { display:none; position:fixed; inset:0; background:rgba(2,6,23,0.78); z-index:50; align-items:center; justify-content:center; padding:20px; }
.modal-backdrop.show { display:flex; }
.modal-box { background:var(--panel); border:1px solid var(--border); border-radius:12px; max-width:94vw; width:100%; max-height:86vh; overflow:auto; padding:18px 22px; box-shadow:0 20px 50px rgba(0,0,0,0.65); }
.modal-hdr { display:flex; align-items:center; justify-content:space-between; border-bottom:1px solid var(--border); padding-bottom:10px; margin-bottom:14px; }
.help-grid { display:grid; grid-template-columns:1fr 1fr; gap:14px; }
@media (max-width:960px) { .help-grid { grid-template-columns:1fr; } }
.help-list { margin:6px 0 0 0; padding-left:18px; line-height:1.55; font-size:12.5px; color:var(--text); }
.help-list li { margin-bottom:6px; }
.pill.warn { background:#451a03; border-color:#f59e0b; color:#fde68a; }
.pill.down { background:#450a0a; border-color:#ef4444; color:#fecaca; }
.banner-warn { display:none; margin-bottom:14px; padding:10px 14px; border-radius:8px; background:#451a03; border:1px solid #f59e0b; color:#fde68a; align-items:center; justify-content:space-between; gap:10px; }
.banner-warn.show { display:flex; }
textarea { background:var(--card); color:var(--text); border:1px solid var(--border); border-radius:8px; padding:9px 12px; font-size:13px; font-family:inherit; resize:vertical; }
.chat-grid { display:grid; grid-template-columns:minmax(0, 2.2fr) minmax(360px, 1fr); gap:14px; }
@media (max-width:1100px) { .chat-grid { grid-template-columns:1fr; } }
#chat-sources-box { overflow-wrap:anywhere; word-break:break-word; }
.chat-log { height:calc(100vh - 280px); min-height:520px; overflow:auto; background:#090f1d; border:1px solid var(--border); border-radius:10px; padding:12px; display:flex; flex-direction:column; gap:10px; }
.chat-msg { padding:10px 12px; border-radius:10px; border:1px solid var(--border); line-height:1.5; white-space:pre-wrap; word-break:break-word; }
.chat-msg.user { background:#132a4a; border-color:#0284c7; align-self:flex-end; max-width:90%; }
.chat-msg.assistant { background:#111a2e; align-self:stretch; }
.chat-meta { display:flex; flex-wrap:wrap; align-items:center; gap:8px; margin-bottom:6px; font-size:11.5px; color:var(--muted); }
.chat-think { margin:6px 0; border:1px dashed var(--border); border-radius:8px; padding:6px 8px; background:#0b1222; font-size:12px; }
.chip-row { display:flex; flex-wrap:wrap; gap:6px; margin-top:6px; align-items:center; }
.copy-chip { background:#0f172a; border:1px solid var(--accent); color:var(--accent); border-radius:6px; padding:3px 8px; font-size:11.5px; cursor:pointer; }
.drop-zone { border:2px dashed var(--border); border-radius:10px; padding:14px; text-align:center; background:#090f1d; cursor:pointer; margin-bottom:10px; }
.drop-zone.dragover { border-color:var(--accent); background:#0f1e36; }
.snap-list { max-height:260px; overflow:auto; border:1px solid var(--border); border-radius:8px; background:#090f1d; }
.snap-item { padding:7px 10px; border-bottom:1px solid var(--border); cursor:pointer; font-size:12px; display:flex; justify-content:space-between; gap:8px; }
.snap-item:hover, .snap-item.active { background:#18243f; color:var(--accent); }
.arena-cols { display:grid; grid-template-columns:minmax(0, 1fr) minmax(0, 1fr); gap:14px; margin-top:12px; }
@media (max-width:1000px) { .arena-cols { grid-template-columns:1fr; } }
.graph-studio-grid { display:grid; grid-template-columns:minmax(0, 1.85fr) minmax(320px, 1fr); gap:14px; align-items:start; }
@media (max-width:1100px) { .graph-studio-grid { grid-template-columns:1fr; } }
.canvas-wrap { position:relative; background:#090f1d; border:1px solid var(--border); border-radius:10px; overflow:hidden; }
#graph-explorer-canvas { width:100%; height:540px; display:block; cursor:grab; }
#graph-explorer-canvas:active { cursor:grabbing; }
.canvas-legend { display:flex; flex-wrap:wrap; gap:10px; padding:8px 10px; background:#0b1220; border-top:1px solid var(--border); font-size:11.5px; color:var(--muted); align-items:center; justify-content:space-between; }
.lg-dot { display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:4px; vertical-align:middle; }
.ac-wrap { position:relative; display:inline-block; min-width:230px; }
.ac-wrap input { width:100%; }
.ac-list { position:absolute; top:100%; left:0; right:0; z-index:45; background:var(--panel); border:1px solid var(--border); border-radius:8px; max-height:220px; overflow:auto; display:none; box-shadow:0 10px 30px rgba(0,0,0,0.6); }
.ac-item { padding:6px 10px; cursor:pointer; font-size:12px; display:flex; justify-content:space-between; gap:8px; border-bottom:1px solid #1e293b; }
.ac-item:hover { background:#18243f; color:var(--accent); }
.mode-btn.active { background:#0284c7; border-color:#0284c7; color:#fff; }
</style>
</head>
<body>
<header>
  <div class="brand">
    <span>D-Bot LightRAG — Cockpit &amp; Studio</span>
    <span id="live-pill" class="pill idle" title="Etat temps reel du verrou d'indexation LightRAG"><span class="dot"></span><span id="live-pill-txt">Verification...</span></span>
    <span id="storage-pill" class="pill" title="Taille de la base active sur SSD local et du miroir Google Drive">Stockage...</span>
    <span id="ollama-pill" class="pill" title="Etat Ollama :11434 et VRAM occupee">Ollama...</span>
    <span id="unsloth-pill" class="pill" title="Etat Unsloth Studio :8888">Unsloth...</span>
    <span id="searxng-pill" class="pill" title="Etat SearXNG natif Python (:8088, 0 Docker)">SearXNG...</span>
    <span id="physcad-pill" class="pill" title="Etat PhysCAD MCP (:47173) — outil CAO principal">PhysCAD...</span>
    <span id="ram-pill" class="pill" title="Memoire unifiee macOS utilisee (M1 Max 64 Go)">RAM...</span>
    <span id="power-pill" class="pill" title="Anti-veille macOS (caffeinate) et Mode Nuit (pmset sleepnow)">Alimentation: normal</span>
  </div>
  <div class="actions">
    <button id="btn-toggle-searxng" onclick="toggleSearxng()" title="Demarrer ou arreter SearXNG natif Python (:8088, 0 Docker, ~32 Mo RAM actif)">Demarrer SearXNG</button>
    <button id="btn-unload-ollama" onclick="unloadOllamaVram()" title="Libere immediatement les modeles charges en VRAM Ollama (keep_alive=0)">Decharger Ollama VRAM</button>
    <button id="btn-auto-heal" class="primary" onclick="triggerAutoHeal('incremental')" title="Synchronise les snapshots media/, execute Hygiene & Miroir Drive et re-indexe uniquement les documents/sections modifies (--update)">Auto-Heal RAG (1 clic)</button>
    <button id="btn-night-mode" onclick="toggleNightMode()" title="Mode Nuit : empeche la veille pendant l'indexation (caffeinate -i -m -s) puis declenche pmset sleepnow apres un compte a rebours annulable de 45 s (meme en cas d'echec)">Mode Nuit: OFF</button>
    <button id="btn-run-hygiene" onclick="triggerHygiene(true)" title="Purge les orphelins, elague le graphe, compacte le cache LLM inutilise et synchronise le SSD local vers Google Drive">Hygiene &amp; Miroir Drive</button>
    <button id="btn-refresh-audit" onclick="loadAudit(true)" title="Force le recalcul immediat du score de sante de tous les fichiers">Rafraichir l'audit</button>
    <button onclick="downloadHtmlSnapshot()" title="Telecharge un rapport HTML autonome de l'audit actuel">Exporter HTML</button>
    <button id="btn-open-help" onclick="toggleHelpModal(true)" title="Guide complet des boutons, options d'indexation et Studio IA">? Aide &amp; Guide</button>
  </div>
</header>

<nav class="tabs">
  <button class="active" data-tab="overview" onclick="switchTab('overview', this)">Vue Globale</button>
  <button data-tab="files" onclick="switchTab('files', this)">Matrice Fichiers & Re-indexation</button>
  <button data-tab="inspector" onclick="switchTab('inspector', this)">Inspecteur & Sous-Graphe</button>
  <button data-tab="graph" onclick="switchTab('graph', this)">Graphe & Synchronisation</button>
  <button data-tab="cad" onclick="switchTab('cad', this)">Parite CAO / BOM / SVG<span id="badge-tab-impact" class="badge warning" style="display:none; margin-left:6px;"></span></button>
  <button data-tab="retrieval" onclick="switchTab('retrieval', this)">Test Retrieval & Arena</button>
  <button data-tab="chat" onclick="switchTab('chat', this)">Chat D-Bot</button>
  <button data-tab="vision" onclick="switchTab('vision', this)">Vision CAO / FEA</button>
</nav>

<main>
  <div id="ro-banner" class="banner-ro"></div>
  <div id="ram-guard-banner" class="banner-warn"><span id="ram-guard-text"></span><button onclick="unloadOllamaVram()">Decharger Ollama</button></div>
  <div id="night-sleep-banner" class="banner-warn" style="border-color:#8b5cf6; background:#1e1b4b; color:#ede9fe;"><span id="night-sleep-text"></span><button id="btn-cancel-night-sleep" class="danger" onclick="cancelNightSleep()">Annuler la mise en veille</button></div>

  <section id="tab-overview" class="tab-pane active">
    <div id="kpi-overview" class="kpi-grid"></div>
    <div class="card" id="overview-legend-card" style="margin-bottom:14px;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:8px;">
        <h3 style="margin:0;">Resolution des Alertes : Auto RAG vs Actions Manuelles</h3>
        <div id="overview-action-btns" style="display:flex; gap:8px; flex-wrap:wrap;"></div>
      </div>
      <div id="overview-action-summary" class="muted" style="font-size:12.5px;"></div>
    </div>
    <div class="two-col">
      <div class="card"><h3>Repartition Chunking & Sante</h3><div id="chart-health"></div></div>
      <div class="card"><h3>Top Anomalies Detectees</h3><div id="chart-reasons"></div></div>
    </div>
    <div class="two-col">
      <div class="card"><h3>Activations Moteurs (rag_indexing.log)</h3><div id="chart-engines"></div></div>
      <div class="card">
        <h3>Journal d'Indexation Temps Reel (20 dernieres lignes)</h3>
        <div id="live-chunk-meta" class="muted" style="margin-bottom:8px; font-size:12px;"></div>
        <pre id="live-log-tail"></pre>
      </div>
    </div>
  </section>

  <section id="tab-files" class="tab-pane">
    <div class="toolbar">
      <input id="f-search" type="text" placeholder="Filtrer par chemin ou anomalie..." oninput="renderFilesTable()" style="min-width:250px;">
      <select id="f-status" onchange="renderFilesTable()">
        <option value="all">Tous statuts</option>
        <option value="critical">Critiques</option>
        <option value="warning">Avertissements</option>
        <option value="healthy">Sains</option>
      </select>
      <select id="f-priority" onchange="renderFilesTable()">
        <option value="all">Toutes priorites</option>
        <option value="critical">Niveau 1 / PDF</option>
        <option value="svg">Schemas SVG</option>
        <option value="standard">Standard</option>
        <option value="image">Images VLM</option>
      </select>
      <select id="f-reason" onchange="renderFilesTable()">
        <option value="all">Toutes anomalies</option>
      </select>
      <select id="f-action" onchange="renderFilesTable()" title="Filtrer par type de resolution">
        <option value="all">Toutes actions</option>
        <option value="auto">Auto RAG (1 clic)</option>
        <option value="semi">Re-indexation ciblee</option>
        <option value="manual">Action manuelle / CAO / .md</option>
        <option value="ok">Sains (Aucune action)</option>
      </select>
      <select id="re-provider" title="Moteur LLM">
        <option value="auto" selected>Moteur: auto (Gemini -> Ollama)</option>
        <option value="ollama">Moteur: ollama (qwen4:35b-a3b-dflash2-nvfp4)</option>
        <option value="gemini">Moteur: gemini (Free Tier non-lite)</option>
        <option value="1minai">Moteur: 1minai (mistral-small-latest)</option>
      </select>
      <select id="re-summary" title="Mode de fusion hubs">
        <option value="deterministic" selected>Fusion: deterministic (0 LLM)</option>
        <option value="gemma4">Fusion: gemma4</option>
        <option value="llm">Fusion: llm</option>
      </select>
      <select id="re-gleaning" title="Politique de gleaning">
        <option value="adaptive" selected>Gleaning: adaptive (1 crit / 0 std)</option>
        <option value="on">Gleaning: on (1 partout)</option>
        <option value="off">Gleaning: off (0 partout)</option>
      </select>
      <select id="re-batch" title="Taille de lot rag.ainsert">
        <option value="4">Lot: 4</option>
        <option value="8" selected>Lot: 8</option>
        <option value="16">Lot: 16</option>
      </select>
      <label title="Avec --files, ne re-indexe que les sections ## modifiees ou absentes selon indexed_files.json"><input id="re-incremental" type="checkbox" checked> Incremental (sections)</label>
      <label><input id="re-mirror" type="checkbox"> Miroir Drive</label>
      <button onclick="selectVisibleFiles(true)">Cocher visibles (max 25)</button>
      <button onclick="selectVisibleFiles(false)">Decocher tout</button>
      <button class="primary" onclick="copySelectedCommand()">Copier commande CLI</button>
      <button id="btn-run-reindex" class="danger" onclick="triggerReindex()">Re-indexer selection</button>
      <button id="btn-force-ollama-selection" class="danger" onclick="triggerReindex({ provider: 'ollama', incremental: false })" title="Re-indexe completement les fichiers coches avec Ollama local (force ollama + complet sans toucher aux menus)">Forcer Ollama (selection)</button>
      <button id="btn-auto-heal-tab" class="primary" onclick="triggerAutoHeal('incremental')" title="Enchaine sync snapshots + hygiene DB + --update incremental">Auto-Heal RAG</button>
      <button id="btn-heal-legacy" onclick="triggerAutoHeal('legacy_critical')" title="Modernise par lot les documents critiques encore en chunking LEGACY_1200_100">Moderniser Critiques</button>
      <button id="btn-heal-syntax" onclick="triggerAutoHeal('fix_syntax')" title="Re-indexe avec Ollama --no-cache les documents avec SYNTAX_ERRORS_EXTRACT / BROKEN_DELIMITERS / ZERO_ENTITIES">Corriger Syntaxe</button>
      <button onclick="sendSelectedToAntigravity()" title="Genere et envoie a Antigravity un ordre de mission pour les fichiers coches">Envoyer selection -&gt; Antigravity</button>
    </div>
    <details id="action-legend-panel" open style="margin-bottom:12px;">
      <summary style="cursor:pointer; font-weight:700; padding:8px 12px; background:var(--panel); border:1px solid var(--border); border-radius:8px; color:var(--accent);">Index &amp; Legende des Anomalies (Auto-Resolution vs Actions Manuelles)</summary>
      <div class="card" style="margin-top:6px; overflow:auto;">
        <table style="font-size:12px;">
          <thead>
            <tr>
              <th>Categorie</th><th>Mode</th><th>Codes d'anomalie</th><th>Signification</th><th>Action recommandee</th><th>Impactes</th><th>Filtre</th>
            </tr>
          </thead>
          <tbody id="legend-tbody"></tbody>
        </table>
      </div>
    </details>
    <pre id="cli-preview" style="display:none; margin-bottom:12px;"></pre>
    <div style="overflow:auto; max-height:68vh;">
      <table>
        <thead>
          <tr>
            <th></th><th>Score</th><th>Priorite</th><th>Fichier</th><th>Chunking</th>
            <th>Ent / Rel</th><th>Rel/1k tok</th><th>Retention</th><th>Ancrage</th><th>Anomalies</th><th>Resolution</th><th>Action</th>
          </tr>
        </thead>
        <tbody id="files-tbody"></tbody>
      </table>
    </div>
  </section>

  <section id="tab-inspector" class="tab-pane">
    <div class="toolbar">
      <span id="insp-title" class="muted">Selectionnez un fichier dans l'onglet Matrice Fichiers (bouton Inspecter).</span>
    </div>
    <div class="split">
      <div class="card">
        <h3>Chunks & Sortie Cache LLM</h3>
        <div id="insp-chunks"></div>
      </div>
      <div class="card">
        <h3>Sous-graphe Local (<span id="insp-graph-stats">0</span>)</h3>
        <svg id="subgraph-svg" viewBox="0 0 680 420"></svg>
        <div id="insp-node-detail" class="muted" style="margin-top:8px;">Cliquez sur un noeud du graphe pour voir sa description.</div>
      </div>
    </div>
  </section>

  <section id="tab-graph" class="tab-pane">
    <div id="kpi-graph" class="kpi-grid"></div>

    <div class="card" style="margin-bottom:14px;">
      <div class="toolbar" style="justify-content:space-between; margin-bottom:10px;">
        <div style="display:flex; gap:6px; flex-wrap:wrap; align-items:center;">
          <strong style="margin-right:6px;">Explorateur &amp; Studio Graphe :</strong>
          <button id="gs-mode-blast" class="mode-btn active" onclick="setGraphStudioMode('blast')">Blast Radius (Impact Multi-Sauts)</button>
          <button id="gs-mode-path" class="mode-btn" onclick="setGraphStudioMode('path')">Chemin (A -&gt; B)</button>
          <button id="gs-mode-dups" class="mode-btn" onclick="setGraphStudioMode('dups')">Atelier Defragmentation &amp; Doublons</button>
          <button id="gs-mode-macro" class="mode-btn" onclick="setGraphStudioMode('macro')">Vue Macro Domaines</button>
        </div>
        <div style="display:flex; gap:6px;">
          <button onclick="resetGraphViewport()" title="Recentrer et ajuster le zoom du graphe">Ajuster vue</button>
          <button onclick="recenterGraphLayout()" title="Recalculer le placement des noeuds">Re-agencer</button>
        </div>
      </div>

      <div id="gs-ctrl-blast">
        <div class="toolbar">
          <div class="ac-wrap">
            <input id="gs-blast-entity" type="text" placeholder="Entite cible (ex: RS-04, RB8016, PA12-CF)..." oninput="onGraphAutocomplete('gs-blast-entity', 'gs-blast-ac')" onkeydown="if(event.key==='Enter'){hideGraphAc('gs-blast-ac');runBlastRadius();}">
            <div id="gs-blast-ac" class="ac-list"></div>
          </div>
          <select id="gs-blast-hops">
            <option value="1" selected>1 saut (Direct)</option>
            <option value="2">2 sauts (Multi-sauts)</option>
          </select>
          <select id="gs-blast-max">
            <option value="60">Max 60 noeuds</option>
            <option value="120" selected>Max 120 noeuds</option>
            <option value="200">Max 200 noeuds</option>
          </select>
          <label title="Masque les super-hubs generiques (D-Bot, Moteur, Motor...) pour eviter l'effet trou noir"><input id="gs-hide-stops" type="checkbox" checked> Masquer super-hubs</label>
          <label title="Regroupe temporairement les variantes syntaxiques et alias pour reveler les liens perdus"><input id="gs-inc-variants" type="checkbox" checked> Grouper variantes/alias</label>
          <button class="primary" onclick="runBlastRadius()">Explorer Blast Radius</button>
        </div>
        <div class="toolbar" style="font-size:12px;">
          <span class="muted">Niveaux docs :</span>
          <label><input type="checkbox" class="gs-lvl-cb" value="level1" checked> Niveau 1 (FINAL_/DOSSIER_)</label>
          <label><input type="checkbox" class="gs-lvl-cb" value="level2" checked> Niveau 2 (STUDY_/AUDIT_)</label>
          <label><input type="checkbox" class="gs-lvl-cb" value="pdf" checked> PDF</label>
          <label><input type="checkbox" class="gs-lvl-cb" value="svg" checked> SVG</label>
          <label><input type="checkbox" class="gs-lvl-cb" value="code" checked> Code</label>
          <span class="muted" style="margin-left:8px;">Raccourcis :</span>
          <button class="copy-chip" onclick="openEntityBlastRadius('RS-04')">RS-04</button>
          <button class="copy-chip" onclick="openEntityBlastRadius('RS-06')">RS-06</button>
          <button class="copy-chip" onclick="openEntityBlastRadius('RB8016')">RB8016</button>
          <button class="copy-chip" onclick="openEntityBlastRadius('Waist_Plate_7075')">Waist_Plate_7075</button>
          <button class="copy-chip" onclick="openEntityBlastRadius('Torse-123 v42')">Torse-123 v42</button>
          <button class="copy-chip" onclick="openEntityBlastRadius('PA12-CF')">PA12-CF</button>
          <button class="copy-chip" onclick="openEntityBlastRadius('CAN-FD')">CAN-FD</button>
        </div>
      </div>

      <div id="gs-ctrl-path" style="display:none;">
        <div class="toolbar">
          <div class="ac-wrap">
            <input id="gs-path-src" type="text" placeholder="Entite A (depart)..." oninput="onGraphAutocomplete('gs-path-src', 'gs-path-src-ac')">
            <div id="gs-path-src-ac" class="ac-list"></div>
          </div>
          <span class="muted">-&gt;</span>
          <div class="ac-wrap">
            <input id="gs-path-tgt" type="text" placeholder="Entite B (arrivee)..." oninput="onGraphAutocomplete('gs-path-tgt', 'gs-path-tgt-ac')" onkeydown="if(event.key==='Enter'){hideGraphAc('gs-path-tgt-ac');runShortestPath();}">
            <div id="gs-path-tgt-ac" class="ac-list"></div>
          </div>
          <label><input id="gs-path-stops" type="checkbox" checked> Masquer super-hubs</label>
          <button class="primary" onclick="runShortestPath()">Trouver Chemin</button>
          <button class="copy-chip" onclick="quickPath('RS-04','CAN-FD')">RS-04 -&gt; CAN-FD</button>
          <button class="copy-chip" onclick="quickPath('RB8016','Torse-123 v42')">RB8016 -&gt; Torse-123 v42</button>
        </div>
      </div>

      <div id="gs-ctrl-dups" style="display:none;">
        <div class="toolbar">
          <select id="gs-dup-mode">
            <option value="all" selected>Scan complet (Syntaxique + Semantique VDB)</option>
            <option value="syntactic">Etage 1 seul (Syntaxique 100 % sur)</option>
            <option value="semantic">Etage 2 seul (Semantique cosine VDB)</option>
          </select>
          <select id="gs-dup-thresh">
            <option value="0.91" selected>Seuil cosine: 0.91</option>
            <option value="0.88">Seuil cosine: 0.88</option>
            <option value="0.94">Seuil cosine: 0.94</option>
          </select>
          <button class="primary" onclick="scanDuplicates()">Scanner doublons</button>
          <button onclick="runMergeAliases(true)">Simuler fusion (--dry-run)</button>
          <button id="btn-merge-apply" class="danger" onclick="runMergeAliases(false)">Appliquer fusion (+ backup auto)</button>
          <label title="Coche : fusionne syntaxique + entity_aliases.json ; decoche : uniquement entity_aliases.json"><input id="gs-merge-syn" type="checkbox" checked> Inclure Etage 1 syntaxique</label>
          <label title="Recalcule les vecteurs via FastEmbed (~1-2 min) ; decoche = moyenne L2 des vecteurs existants (~10 s, recommande)"><input id="gs-merge-reembed" type="checkbox"> Recalcul FastEmbed</label>
          <label title="Synchronise le miroir Google Drive apres la fusion"><input id="gs-merge-mirror" type="checkbox"> Miroir Drive</label>
        </div>
      </div>

      <div id="gs-ctrl-macro" style="display:none;">
        <div class="toolbar">
          <button class="primary" onclick="loadMacroGraph()">Actualiser Vue Macro Domaines</button>
          <span class="muted">Agregation des entites et relations par grand dossier D-Bot.</span>
        </div>
      </div>

      <div class="graph-studio-grid">
        <div class="canvas-wrap">
          <canvas id="graph-explorer-canvas"></canvas>
          <div class="canvas-legend">
            <div>
              <span><i class="lg-dot" style="background:#38bdf8;"></i>Cible</span>
              <span style="margin-left:8px;"><i class="lg-dot" style="background:#a855f7;"></i>Variante / Alias</span>
              <span style="margin-left:8px;"><i class="lg-dot" style="background:#10b981;"></i>Saut 1 / Partage</span>
              <span style="margin-left:8px;"><i class="lg-dot" style="background:#f59e0b;"></i>Saut 2</span>
              <span style="margin-left:8px;"><i class="lg-dot" style="background:#f97316;"></i>Exclusif / Recupere</span>
              <span style="margin-left:8px;"><i class="lg-dot" style="background:#c084fc;"></i>Lien OKF depends_on</span>
            </div>
            <span class="muted">Molette: zoom | Glisser fond: deplacer | Double-clic noeud: re-centrer</span>
          </div>
        </div>
        <div class="card" style="background:#0e1729; max-height:575px; overflow:auto;">
          <h3 style="margin-top:0;">Inspecteur Graphe &amp; Documents</h3>
          <div id="gs-summary-box" class="muted" style="font-size:12px; margin-bottom:10px;">Lancez un Blast Radius, un Chemin ou un Comparateur pour inspecter le graphe.</div>
          <div id="gs-selection-box" style="margin-bottom:10px;"></div>
          <div id="gs-files-box"></div>
        </div>
      </div>

      <div id="gs-dup-panel" style="display:none; margin-top:14px;">
        <div id="gs-merge-preview" style="margin-bottom:12px;"></div>
        <div id="gs-dup-table-wrap" style="max-height:360px; overflow:auto; margin-bottom:12px;"></div>
        <details style="border:1px solid var(--border); border-radius:8px; padding:10px; background:#0b1220;">
          <summary style="cursor:pointer; font-weight:600;">Registre actif <code>entity_aliases.json</code> (Alias, Entites protegees &amp; Stop-Hubs)</summary>
          <div id="gs-aliases-box" style="margin-top:10px;"></div>
        </details>
      </div>
    </div>

    <div class="two-col">
      <div class="card">
        <h3>Clusters d'entites quasi-doublons (Audit rapide)</h3>
        <div id="graph-dups" style="max-height:320px; overflow:auto;"></div>
      </div>
      <div class="card">
        <h3>Documents orphelins en base (<span id="orphans-count">0</span>)</h3>
        <div id="graph-orphans" style="max-height:320px; overflow:auto;"></div>
      </div>
    </div>
    <div class="card">
      <h3>Dernier rapport d'integrite Markdown (AUDIT_INTEGRITE.md)</h3>
      <pre id="audit-md-preview" style="max-height:340px;"></pre>
    </div>
  </section>

  <section id="tab-cad" class="tab-pane">
    <div id="kpi-cad" class="kpi-grid"></div>
    <div class="card" id="physcad-control-card" style="margin-bottom:14px;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:8px;">
        <h3 style="margin:0;">Pilotage PhysCAD &amp; Chaine Souveraine (Outil CAO Principal)</h3>
        <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
          <select id="cad-assembly-select" onchange="onCadAssemblyChange()" title="Selectionner le sous-assemblage CAO actif">
            <option value="torse">Torse &amp; Bassin (01_Torse_et_Bassin)</option>
            <option value="tete">Tete &amp; Cou (02_Tete_et_Cou)</option>
          </select>
          <span id="physcad-engine-badge" class="badge healthy">Chargement...</span>
        </div>
      </div>
      <div id="physcad-meta-row" class="muted" style="margin-bottom:10px; font-size:13px;">Chargement des metadonnees PhysCAD / FreeCAD / VERSIONS.json...</div>
      <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
        <button id="btn-physcad-audit" onclick="runPhyscadAction('audit')" title="Execute 08_audit_physcad.py --sub (audit metrologique, cinematique, inerties URDF, 10 captures)">Audit PhysCAD (08)</button>
        <button id="btn-physcad-export" onclick="runPhyscadAction('export_rebuild')" title="Execute 09_export_sovereign_physcad.py --sub puis freecadcmd 10_rebuild_freecad_sovereign.py">Export Souverain + FreeCAD (09 -&gt; 10)</button>
        <input id="physcad-rev-input" type="text" placeholder="Rev (ex: v58 / v1)" style="width:130px;">
        <input id="physcad-note-input" type="text" placeholder="Note courte du jalon..." style="flex:1; min-width:200px;">
        <button id="btn-physcad-snapshot" class="primary" onclick="runPhyscadAction('snapshot')" title="Execute 11_snapshot_physcad.py --mode both --verify (restic + archive ZIP + SHA-256)">Snapshot Jalon (11)</button>
      </div>
      <pre id="physcad-job-box" style="display:none; margin-top:10px; max-height:180px;"></pre>
    </div>
    <div class="card" style="margin-bottom:14px;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:8px;">
        <h3 style="margin:0;">1. Controle Metrologique &amp; Versions (JSON CAO &lt;-&gt; Dossiers Markdown)</h3>
        <button class="primary" onclick="sendToAntigravity('cad_all', [])" title="Envoie toutes les derives CAO et BOM vers Antigravity en 1 clic">Tout envoyer a Antigravity (derives CAO / BOM)</button>
      </div>
      <div style="overflow:auto;">
        <table>
          <thead>
            <tr>
              <th>Statut</th><th>Document cible</th><th>Versions CAO citees</th><th>Pieces controlees / Derive</th><th>Anomalies detectees</th><th>Diagnostic IA</th>
            </tr>
          </thead>
          <tbody id="cad-docs-tbody"></tbody>
        </table>
      </div>
    </div>
    <div class="two-col">
      <div class="card">
        <h3>2. Parite Quincaillerie McMaster-Carr (CAO &lt;-&gt; FINAL_BOM)</h3>
        <div id="cad-bom-box" style="max-height:360px; overflow:auto;"></div>
      </div>
      <div class="card">
        <h3>3. Fraicheur des Schemas SVG &amp; Snapshots (mtime CAO vs SVG)</h3>
        <div id="cad-svg-box" style="max-height:360px; overflow:auto;"></div>
      </div>
    </div>
    <div class="card" style="margin-top:14px;">
      <h3>4. Hierarchie Bi-Temporelle Niveau 1 &gt; Niveau 2 (Etudes STUDY_ plus recentes que FINAL_ / DOSSIER_TECHNIQUE_)</h3>
      <div id="cad-bitemporal-box" style="max-height:320px; overflow:auto;"></div>
    </div>
    <div class="card" style="margin-top:14px;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:8px;">
        <h3 style="margin:0;">5. Gouvernance OKF &amp; Catalogues <code>index.md</code> (YAML Frontmatter + Dependances Certifiees)</h3>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button onclick="triggerOkfMaintain()" title="Repare automatiquement les liens depends_on brises sans ambiguite et met a jour index.md OKF">Auto-reparer liens + index.md</button>
          <button onclick="triggerOkfGenerate(false)" title="Simule la generation des catalogues index.md OKF sans ecrire sur disque">Simuler index.md (Dry-Run)</button>
          <button id="btn-okf-generate" class="primary" onclick="triggerOkfGenerate(true)" title="Ecrit les catalogues index.md conformes OKF sans toucher aux INDEX.md manuels">Regenerer index.md OKF</button>
        </div>
      </div>
      <div id="cad-okf-box" class="muted">Chargement du statut OKF...</div>
    </div>
    <div class="card" style="margin-top:14px;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:8px;">
        <h3 style="margin:0;">6. File d'Impact Persistante (Git + OKF depends_on + Regles Code/CAO)</h3>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button onclick="loadImpactStatus()" title="Recalcule la file d'impact en lecture seule (0 LLM)">Rafraichir impact</button>
          <button class="primary" onclick="sendToAntigravity('impact_all', [])" title="Envoie directement le lot d'impact vers Antigravity en 1 clic">Envoyer a Antigravity</button>
          <button onclick="copyImpactBrief(this)" title="Copie le brief consolide pour traiter le lot dans Antigravity">Copier le brief</button>
          <button onclick="ackImpact('all', '', '', 'reviewed')" title="Enregistre le jalon Git et acquitte le lot courant">Acquitter tout (nouveau jalon)</button>
        </div>
      </div>
      <div id="cad-impact-box" class="muted">Chargement de la file d'impact...</div>
    </div>
  </section>

  <section id="tab-retrieval" class="tab-pane">
    <div class="toolbar">
      <input id="q-input" type="text" placeholder="Question technique D-Bot (ex: couple serrage IMU plaque haute 91292A017)..." style="flex:1; min-width:300px;">
      <select id="q-topk">
        <option value="5">Top 5</option>
        <option value="8" selected>Top 8</option>
        <option value="15">Top 15</option>
      </select>
      <label><input id="q-rerank" type="checkbox" checked> Reranker BGE</label>
      <label><input id="q-skipimg" type="checkbox" checked> Ignorer images</label>
      <button class="primary" onclick="runRetrieval()">Tester Retrieval</button>
      <button onclick="runBenchmark()">Lancer Benchmark QA (100 % sans LLM)</button>
    </div>
    <div id="retrieval-results"></div>
    <div id="benchmark-results" style="margin-top:16px;"></div>

    <div class="card" style="margin-top:18px;">
      <h3 style="margin-top:0;">Comparateur A/B &amp; Arena Locale (Sequentiel 64 Go M1 Max)</h3>
      <div class="toolbar">
        <select id="arena-q-select" onchange="onSelectArenaQuestion()" style="max-width:440px;">
          <option value="">-- Charger une question depuis BENCHMARK_QA_DBOT_120.json --</option>
        </select>
        <input id="arena-token" type="text" placeholder="Token attendu (optionnel, ex: 85 MPa)" style="width:220px;">
        <label><input id="arena-rag" type="checkbox" checked> Injecter contexte RAG</label>
        <label><input id="arena-web" type="checkbox"> + Web (SearXNG)</label>
        <select id="arena-rag-mode">
          <option value="hybrid" selected>Mode RAG: hybrid</option>
          <option value="naive">Mode RAG: naive</option>
        </select>
        <label><input id="arena-unload-between" type="checkbox" checked> Decharger Ollama entre runs</label>
      </div>
      <div class="toolbar">
        <label>Cible A:
          <select id="arena-t1">
            <option value="ollama_gemma4" selected>Ollama gemma4:26b (Quotidien)</option>
            <option value="unsloth_qwen4">Unsloth Qwen4-35B-A3B-GGUF</option>
            <option value="ollama_qwen4">Ollama qwen4:35b-a3b-dflash2-nvfp4</option>
          </select>
        </label>
        <label>Cible B:
          <select id="arena-t2" onchange="toggleCustomArenaFields()">
            <option value="unsloth_qwen4" selected>Unsloth Qwen4-35B-A3B-GGUF</option>
            <option value="ollama_qwen4">Ollama qwen4:35b-a3b-dflash2-nvfp4</option>
            <option value="ollama_gemma4">Ollama gemma4:26b</option>
            <option value="custom_openai">Serveur OpenAI local custom (loopback)</option>
          </select>
        </label>
        <input id="arena-custom-url" type="text" placeholder="http://127.0.0.1:8080/v1" style="display:none; width:210px;">
        <input id="arena-custom-model" type="text" placeholder="nom-modele" style="display:none; width:160px;">
        <button id="btn-run-arena" class="primary" onclick="runArena()">Lancer Arena Sequentielle</button>
      </div>
      <textarea id="arena-question" rows="2" style="width:100%;" placeholder="Saisissez la question technique a evaluer cote a cote..."></textarea>
      <div id="arena-results" style="margin-top:12px;"></div>
    </div>
  </section>

  <section id="tab-chat" class="tab-pane">
    <div class="toolbar">
      <label>Profil:
        <select id="chat-profile">
          <option value="ollama_gemma4" selected>Rapide &amp; Multimodal : Ollama gemma4:26b</option>
          <option value="unsloth_qwen4">Expert Ingenierie : Unsloth Qwen4-35B-A3B-GGUF</option>
          <option value="ollama_qwen4">Souverain MLX : Ollama qwen4:35b-a3b-dflash2-nvfp4</option>
        </select>
      </label>
      <label>Contexte:
        <select id="chat-context-mode">
          <option value="hybrid" selected>Hybride (Vecteurs + GraphML)</option>
          <option value="naive">Vectoriel + Rerank BGE</option>
          <option value="okf">Catalogue OKF (Vue Domaine ~1-3 Ko)</option>
          <option value="file">Fichier specifique</option>
          <option value="none">Chat libre (0 RAG)</option>
        </select>
      </label>
      <span id="chat-target-badge" class="tag" style="display:none;"></span>
      <button id="btn-clear-target-file" onclick="clearChatTargetFile()" style="display:none;">Retirer fichier</button>
      <label><input id="chat-thinking" type="checkbox"> Activer Thinking</label>
      <label><input id="chat-use-web" type="checkbox"> + Web (SearXNG)</label>
      <select id="chat-web-cat" title="Categorie de recherche SearXNG">
        <option value="general" selected>Web: general</option>
        <option value="it">Web: dev / IT</option>
        <option value="science">Web: science</option>
        <option value="news">Web: actualites</option>
      </select>
      <label title="Lire le contenu texte des 3 premieres pages publiques (filtre anti-SSRF)"><input id="chat-web-fetch" type="checkbox" checked> Lire pages</label>
      <button onclick="resetChatSession()">Nouvelle session</button>
    </div>
    <div class="chat-grid">
      <div class="card">
        <div id="chat-messages" class="chat-log"></div>
        <div class="chip-row" style="margin-top:8px;">
          <button class="copy-chip" onclick="setChatPrompt('Donne le couple de serrage, la reference McMaster-Carr et le materiau des fixations du roulement RB8016.')">RB8016 &amp; Vis</button>
          <button class="copy-chip" onclick="setChatPrompt('Resume les contraintes Von Mises max et le facteur de securite Sf pour la Bride Epaule RS-04.')">FEA Bride RS-04</button>
          <button class="copy-chip" onclick="setChatPrompt('Explique la regle de routage de cable sur les actionneurs RobStride RS-00 a RS-06.')">Routage RobStride</button>
          <button class="copy-chip" onclick="setOkfChatPrompt('Fais un etat des lieux des documents actifs, derives CAO et etudes a consolider.')">Etat des lieux OKF</button>
        </div>
        <div class="toolbar" style="margin-top:8px; margin-bottom:0; align-items:flex-end;">
          <textarea id="chat-input" rows="2" style="flex:1;" placeholder="Posez votre question technique D-Bot (Ctrl+Entree pour envoyer)..." onkeydown="if((event.ctrlKey||event.metaKey)&&event.key==='Enter'){event.preventDefault();sendChatMessage();}"></textarea>
          <button id="btn-chat-send" class="primary" onclick="sendChatMessage()">Envoyer</button>
          <button id="btn-chat-stop" class="danger" onclick="stopChatStream()" disabled>Arreter</button>
        </div>
      </div>
      <div class="card">
        <h3 style="margin-top:0;">Sources &amp; References McMaster Detectees</h3>
        <div id="chat-mcmaster-box" class="chip-row" style="margin-bottom:10px;"><span class="muted">Aucune reference detectee pour l'instant.</span></div>
        <div id="chat-sources-box" style="max-height:calc(100vh - 310px); min-height:490px; overflow:auto;"><span class="muted">Les extraits LightRAG, entites GraphML et liens vers l'Inspecteur apparaitront ici.</span></div>
      </div>
    </div>
  </section>

  <section id="tab-vision" class="tab-pane">
    <div class="two-col">
      <div class="card">
        <h3 style="margin-top:0;">1. Navigateur Visual_Snapshots &amp; Import Image</h3>
        <div class="toolbar">
          <select id="vlm-source" onchange="renderSnapshotList()" title="Filtrer par source CAO">
            <option value="ALL">Toutes sources</option>
            <option value="physcad">PhysCAD (Actif)</option>
            <option value="fusion_archive">Archive Fusion</option>
          </select>
          <select id="vlm-group" onchange="renderSnapshotList()">
            <option value="ALL">Tous dossiers</option>
            <option value="Vues_Ensemble">Vues_Ensemble</option>
            <option value="Assemblages">Assemblages</option>
            <option value="Pieces_Isolees">Pieces_Isolees</option>
          </select>
          <input id="vlm-filter" type="text" placeholder="Filtrer piece (ex: selle, bride, pelvis)..." oninput="renderSnapshotList()" style="flex:1;">
          <button id="btn-vlm-physcad-live" class="primary" onclick="capturePhyscadLive()" title="Capture la vue 3D active dans PhysCAD via MCP :47173 (view_capture)">Capturer vue live PhysCAD</button>
          <button onclick="loadSnapshots()">Actualiser PNG</button>
        </div>
        <div id="vlm-snap-list" class="snap-list"></div>
        <div id="vlm-drop-zone" class="drop-zone" style="margin-top:10px;" onclick="document.getElementById('vlm-file-input').click()">
          Glissez-deposez ici une capture PNG/JPG/WebP (ou cliquez pour importer)
          <input id="vlm-file-input" type="file" accept="image/png,image/jpeg,image/webp" style="display:none;" onchange="handleVlmFileInput(this.files)">
        </div>
        <div id="vlm-preview-wrap" style="text-align:center;">
          <div id="vlm-selected-label" class="muted" style="margin-bottom:6px;">Aucune image selectionnee.</div>
          <img id="vlm-preview-img" alt="Apercu CAO" style="max-width:100%; max-height:280px; border-radius:8px; border:1px solid var(--border); display:none;">
        </div>
      </div>
      <div class="card">
        <h3 style="margin-top:0;">2. Inspection Multimodale CAO / FEA</h3>
        <div class="toolbar">
          <label>Modele VLM:
            <select id="vlm-profile">
              <option value="ollama_gemma4" selected>Ollama gemma4:26b (VLM Natif)</option>
              <option value="unsloth_qwen4">Unsloth Qwen4-35B-A3B-GGUF</option>
              <option value="ollama_qwen4">Ollama qwen4:35b-a3b-dflash2-nvfp4</option>
            </select>
          </label>
          <label><input id="vlm-include-cad" type="checkbox" checked> Croiser JSON metrologique + RAG</label>
          <label><input id="vlm-thinking" type="checkbox"> Thinking</label>
        </div>
        <div class="chip-row" style="margin-bottom:8px;">
          <button class="copy-chip" onclick="setVlmPrompt('Decris la geometrie visible, identifie les perçages, bossages et symetries par rapport au JSON metrologique CAO.')">Controler silhouette &amp; percages</button>
          <button class="copy-chip" onclick="setVlmPrompt('Verifie les degagements d assemblage, l absence d interference visuelle et rappelle le passage de cable deporte si un moteur RobStride est present.')">Degagements &amp; routage</button>
          <button class="copy-chip" onclick="setVlmPrompt('Lis les zones critiques, concentrations de contraintes ou annotations visibles sur cette capture FEA / technique.')">Analyser carte FEA</button>
        </div>
        <textarea id="vlm-prompt" rows="3" style="width:100%;" placeholder="Question d'inspection sur l'image selectionnee..."></textarea>
        <div class="toolbar" style="margin-top:8px;">
          <button id="btn-vlm-analyze" class="primary" onclick="runVlmAnalysis()">Analyser Image</button>
        </div>
        <div id="vlm-result" style="max-height:360px; overflow:auto;"></div>
      </div>
    </div>
  </section>
</main>

<div id="cad-diag-modal" class="modal-backdrop" onclick="if(event.target===this)toggleCadDiagModal(false)">
  <div class="modal-box">
    <div class="modal-hdr">
      <h2 id="cad-diag-title" style="margin:0; font-size:16px; color:var(--accent);">Diagnostic CAO / BOM / SVG</h2>
      <div style="display:flex; gap:8px;">
        <button id="btn-copy-cad-diag" onclick="copyCadDiagText()">Copier le texte / prompt</button>
        <button onclick="toggleCadDiagModal(false)">Fermer (Echap)</button>
      </div>
    </div>
    <div id="cad-diag-meta" class="muted" style="margin-bottom:8px; font-size:12px;"></div>
    <div id="cad-diag-chips" class="chip-row" style="margin-bottom:8px;"></div>
    <pre id="cad-diag-body" style="max-height:60vh;"></pre>
  </div>
</div>

<div id="help-modal" class="modal-backdrop" onclick="if(event.target===this)toggleHelpModal(false)">
  <div class="modal-box">
    <div class="modal-hdr">
      <h2 style="margin:0; font-size:17px; color:var(--accent);">Guide du Cockpit Qualite LightRAG D-Bot</h2>
      <button onclick="toggleHelpModal(false)">Fermer (Echap)</button>
    </div>
    <div class="help-grid">
      <div class="card">
        <h3 style="margin-top:0;">1. Bandeau Haut &amp; Maintenance (Hygiene)</h3>
        <ul class="help-list">
          <li><strong>Base disponible / Indexation active</strong> : surveille le verrou <code>.indexing.lock</code> et <code>.indexing_progress.json</code>. Pendant une indexation, l'interface passe automatiquement en lecture seule et affiche la barre de progression en direct.</li>
          <li><strong>SSD local ... Mo | Miroir ... Mo</strong> : compare la taille de la base active sur SSD local (<code>/Users/Shared/dbot_rag_local/lightrag_dbot_db</code>) avec la sauvegarde sur Google Drive. Un ecart signifie que de nouvelles indexations ou du cache doivent etre compactes/synchronises.</li>
          <li><strong>Auto-Heal RAG (1 clic)</strong> : enchaine automatiquement la synchronisation des PNG (<code>sync_visual_snapshots.py --sync</code>), l'hygiene DB (<code>repair_db_sync.py --full-hygiene --apply</code>) et <code>index_docs.py --update</code> (strictement incremental section par section pour <code>NOT_INDEXED</code> et <code>STALE_MTIME</code>). Les derives CAO/BOM (<code>CAD_*_DRIFT</code>) et symboles dollar/LaTeX restent signales comme actions manuelles sur les <code>.md</code>.</li>
          <li><strong>Hygiene &amp; Miroir Drive</strong> : lance <code>repair_db_sync.py --full-hygiene --apply --sync-mirror</code>. Cette etape : (1) purge les documents/chunks/vecteurs orphelins ou archives, (2) elague chirurgicalement les noeuds et aretes morts de <code>graph_chunk_entity_relation.graphml</code>, (3) compacte <code>kv_store_llm_response_cache.json</code> en supprimant les vieilles entrees de cache non referencees, et (4) synchronise le SSD local vers Google Drive.</li>
          <li><strong>Rafraichir l'audit</strong> : recalcule immediatement tous les scores (vide le cache de 20 s).</li>
          <li><strong>Exporter HTML</strong> : telecharge une photographie HTML autonome du rapport.</li>
        </ul>
      </div>
      <div class="card">
        <h3 style="margin-top:0;">2. Options de Re-indexation &amp; Legende (Matrice Fichiers)</h3>
        <ul class="help-list">
          <li><strong>Moteur (Provider)</strong> :
            <br>- <code>auto (Gemini -&gt; Ollama)</code> : utilise la cascade Gemini Free Tier non-lite en priorite puis bascule automatiquement sur Ollama local (<code>qwen4:35b-a3b-dflash2-nvfp4</code>) si les quotas cloud sont satures.
            <br>- <code>ollama (qwen4:35b-a3b-dflash2-nvfp4)</code> : force le modele local souverain Qwen4 MLX (recommande pour les dossiers techniques et tableaux critiques ; ne pas utiliser le GGUF Unsloth en indexation).
            <br>- <code>gemini</code> / <code>1minai</code> : force uniquement le fournisseur cloud choisi.</li>
          <li><strong>Fusion (Summary Mode)</strong> : <code>deterministic (0 LLM)</code> (recommande : fusionne les descriptions d'entites par deduplication instantanee sans appel LLM), <code>gemma4</code> ou <code>llm</code> (appelle un LLM sur les gros noeuds hubs <code>&gt;= 24</code> fragments).</li>
          <li><strong>Gleaning (Passe de relecture)</strong> : <code>adaptive</code> (recommande : <code>G1</code> = 1 passe de relecture sur les fichiers critiques Niveau 1 / PDF / SVG, <code>G0</code> = 0 passe sur les fichiers standards/code), <code>on</code> (<code>G1</code> partout) ou <code>off</code> (<code>G0</code> partout).</li>
          <li><strong>Incremental (sections)</strong> : coche par defaut ; passe <code>--incremental-sections</code> avec <code>--files</code> pour comparer chaque section <code>##</code> a <code>indexed_files.json</code> et ne re-indexer que les sections modifiees. Decocher pour forcer une re-indexation complete (ex. passer de <code>LEGACY_1200_100</code> a <code>1600/150</code>).</li>
          <li><strong>Moderniser Critiques / Corriger Syntaxe</strong> : files ciblees par lots (max 10) pour moderniser les critiques <code>LEGACY_1200_100</code> ou reparer <code>SYNTAX_ERRORS_EXTRACT</code> / <code>BROKEN_DELIMITERS</code> via Ollama <code>--no-cache</code>.</li>
          <li><strong>Lot &amp; Miroir Drive</strong> : taille de lot <code>rag.ainsert</code> (<code>8</code> par defaut) et synchronisation optionnelle vers Google Drive en fin de traitement.</li>
          <li><strong>Re-indexer selection / Copier commande CLI</strong> : lance en arriere-plan (ou copie) <code>index_docs.py --files ...</code>.</li>
        </ul>
      </div>
      <div class="card">
        <h3 style="margin-top:0;">3. Scores, Badges &amp; Colonnes</h3>
        <ul class="help-list">
          <li><strong>Score (0 a 100)</strong> : somme de 5 sous-scores — Synchro &amp; chunking <code>1600/150</code> (<code>20 pts</code>), Densite graphe entites/relations (<code>25 pts</code>), Integrite syntaxique cache (<code>20 pts</code>), Retention des cotes/references (<code>20 pts</code>) et Hygiene/Ancrage lexical (<code>15 pts</code>).</li>
          <li><strong>Statuts de sante</strong> :
            <br>- <span class="badge healthy">Sain (&gt;= 75)</span> : extraction complete et bien ancree.
            <br>- <span class="badge warning">Avertissement (50-74)</span> : ou fichier critique encore en ancien chunking <code>1200/100</code>.
            <br>- <span class="badge critical">Critique (&lt; 50)</span> : non traite, 0 entite/relation ou ancrage <code>&lt; 60 %</code>.</li>
          <li><strong>Badges <code>G1 / G0</code> et <code>N sec. ##</code></strong> : politique de gleaning du fichier, et nombre de sous-documents virtuels decoupes par section <code>##</code> (pour les gros Markdown <code>&gt;= 24 Ko</code>).</li>
          <li><strong>Retention &amp; Ancrage</strong> : <code>%</code> des valeurs chiffrees/codes (<code>mm</code>, <code>Nm</code>, McMaster, <code>RS-04</code>...) retrouvees dans l'extraction, et <code>%</code> des entites presentes dans le texte source.</li>
        </ul>
      </div>
      <div class="card">
        <h3 style="margin-top:0;">4. Dictionnaire des Anomalies (Top Anomalies)</h3>
        <ul class="help-list">
          <li><code>LEGACY_1200_100</code> (<code>-3 pts</code>) : fichier indexe dans le passe avec l'ancien decoupage <code>1200/100</code> (avant passage a <code>1600/150</code>). Comme <code>--update</code> ne touche qu'aux fichiers modifies, ce compteur reste stable tant que ces anciens fichiers (souvent deja sains) ne sont pas modifies ou re-indexes.</li>
          <li><code>MISSING_COMPLETE_TAG</code> (<code>-2 a -8 pts</code>) : ancienne passe LLM terminee sans balise <code>&lt;|COMPLETE|&gt;</code>.</li>
          <li><code>SYNTAX_ERRORS_EXTRACT</code> / <code>BROKEN_DELIMITERS</code> : lignes historiques mal formatees en cache (corrigees a la re-indexation par le nouveau sanitizer).</li>
          <li><code>LOW_METRIC_RETENTION</code> / <code>LOW_REL_DENSITY</code> / <code>LOW_ENT_DENSITY</code> : faible densite de cotes ou de relations (frequent sur du code Python ; sur un dossier technique, re-indexer avec <code>Moteur: ollama</code>).</li>
          <li><code>UNGROUNDED_ENTITIES</code> : entites extraites en francais non retrouvees litteralement dans un fichier source anglais/code.</li>
          <li><code>DOLLAR_OR_LATEX_ARTIFACT</code> / <code>EMPTY_GLEANING_HIGH</code> / <code>NO_CACHE_TRACE</code> : residu dollar/LaTeX en cache, passe <code>G1</code> majoritairement vide, ou trace cache absente.</li>
          <li><code>CAD_VERSION_DRIFT</code> / <code>PART_MASS_DRIFT</code> / <code>CAD_BOM_MISSING_REF</code> / <code>STALE_VISUAL_SNAPSHOT</code> : derive deterministe en temps reel entre la source CAO principale <strong>PhysCAD</strong> (<code>Exports_CAO_DBot_PhysCAD/01_Torse_et_Bassin/Audits/AUDIT_METROLOGIQUE_Torse_et_Bassin.json</code> + <code>VERSIONS.json</code>, repli auto Fusion si absent), les dossiers techniques, la BOM McMaster-Carr et les schemas <code>media/*.svg</code>.</li>
        </ul>
      </div>
      <div class="card">
        <h3 style="margin-top:0;">5. Studio IA Local (Gemma4 + Unsloth Qwen3.8 + Garde RAM)</h3>
        <ul class="help-list">
          <li><strong>Bandeau Moteurs &amp; RAM</strong> : surveille Ollama (<code>:11434</code>), Unsloth Studio (<code>:8888</code>) et la RAM macOS. Le bouton <code>Decharger Ollama VRAM</code> libere la VRAM (<code>keep_alive=0</code>) avant de lancer Unsloth pour eviter les swap sur 64 Go.</li>
          <li><strong>Verrou d'indexation</strong> : si <code>.indexing.lock</code> est actif, Chat, VLM, Diagnostic CAO et Arena sont verrouilles (HTTP 409) par securite.</li>
          <li><strong>Chat D-Bot &amp; Vision CAO</strong> : streaming SSE avec raisonnement depliable, citations cliquables vers l'Inspecteur, extraction 1-clic des references McMaster-Carr 9 caracteres, navigation hybride <code>Visual_Snapshots</code> (<strong>PhysCAD actif</strong> + <code>Archive Fusion</code> pour les rendus FEA/pieces isolees) et <strong>capture live 3D PhysCAD</strong> via MCP <code>:47173</code>.</li>
          <li><strong>Pilotage PhysCAD &amp; Chaine Souveraine (onglet Parite CAO)</strong> : boutons 1-clic pour <code>08_audit_physcad.py</code>, <code>09_export_sovereign_physcad.py -&gt; 10_rebuild_freecad_sovereign.py</code> et <code>11_snapshot_physcad.py</code> (sauvegardes <code>restic</code> + archive <code>.zip</code> jalon + SHA-256).</li>
          <li><strong>Diagnostic CAO &amp; Arena A/B</strong> : propositions de correctifs strictement en lecture seule (aucune ecriture disque) et comparatif sequentiel TTFT / tok/s sur <code>BENCHMARK_QA_DBOT_120.json</code>.</li>
          <li><strong>Recherche Web Souveraine (SearXNG natif :8088, 0 Docker)</strong> : demarrez/arretez SearXNG a la demande depuis le bandeau haut (<code>0 Mo</code> lorsque arrete), puis cochez <code>+ Web (SearXNG)</code> dans <code>Chat D-Bot</code> ou <code>Arena</code>. Protection anti-SSRF sur les URL externes et priorite absolue a la verite terrain D-Bot.</li>
          <li><strong>Alimentation macOS &amp; Mode Nuit</strong> : pendant toute action lancee depuis le cockpit, <code>caffeinate -i -m -s</code> empeche la veille systeme/disque (l'ecran continue de s'eteindre normalement). Activez <code>Mode Nuit</code> avant ou pendant un Auto-Heal pour declencher <code>pmset sleepnow</code> apres un compte a rebours annulable de 45 s des la fin du traitement (y compris en cas d'echec).</li>
          <li><strong>Gouvernance OKF Hybride</strong> : dans <em>Parite CAO</em>, suivez la couverture YAML frontmatter, regenerez les catalogues <code>index.md</code> OKF (sans ecraser les <code>INDEX.md</code> manuels) et archivez une etude supplantee en 1 clic (<code>Archiver ce .md</code>). Utilisez <code>Copier en-tete OKF</code> dans l'<em>Inspecteur</em>, le mode <code>Catalogue OKF</code> dans <em>Chat D-Bot</em> et observez les arretes pointillees violettes <code>depends_on</code> dans le <em>Studio Graphe</em>.</li>
        </ul>
      </div>
      <div class="card">
        <h3 style="margin-top:0;">6. Studio Graphe : Blast Radius &amp; Defragmentation</h3>
        <ul class="help-list">
          <li><strong>Blast Radius (1–2 sauts)</strong> : explore l'impact multi-sauts autour d'un composant (<code>RS-04</code>, <code>RB8016</code>, <code>Waist_Plate_7075</code>), filtre par niveau documentaire (<code>Niveau 1</code> / <code>Niveau 2</code> / <code>PDF</code> / <code>SVG</code>) et masque les super-hubs generiques (<code>D-Bot</code>, <code>Moteur</code>, <code>Motor</code>).</li>
          <li><strong>Grouper variantes/alias</strong> : mesure en direct combien de voisins supplementaires sont recuperes via les doublons non fusionnes.</li>
          <li><strong>Atelier Defragmentation</strong> : classe les clusters syntaxiques (Etage 1) et semantiques VDB (Etage 2) par <em>voisins exclusifs perdus</em>, affiche les deux ego-graphes cote a cote (<code>Comparer</code>), gere <code>entity_aliases.json</code> et execute la fusion multi-stores atomique (avec sauvegarde auto et recalcul FastEmbed).</li>
        </ul>
      </div>
    </div>
  </div>
</div>

<script>
let AUDIT_DATA = null;
let SELECTED_RELS = new Set();
let NIGHT_MODE_ARMED = false;
let NIGHT_FAST_TIMER = null;
let WAS_INDEXING_ACTIVE = null;
let OKF_STATUS_DATA = null;
let OKF_MAP = {};

function updatePowerUi(power) {
  if (!power) return;
  NIGHT_MODE_ARMED = Boolean(power.sleep_after_armed);
  var pill = document.getElementById("power-pill");
  var btn = document.getElementById("btn-night-mode");
  var banner = document.getElementById("night-sleep-banner");
  var txt = document.getElementById("night-sleep-text");

  if (btn) {
    btn.className = NIGHT_MODE_ARMED ? "mode-btn active" : "";
    btn.textContent = NIGHT_MODE_ARMED ? "Mode Nuit: ON" : "Mode Nuit: OFF";
  }
  if (pill) {
    if (power.countdown_active) {
      pill.className = "pill live";
      pill.textContent = "Veille dans " + (power.countdown_remaining_s || 0) + " s";
    } else if (power.keep_awake_active && NIGHT_MODE_ARMED) {
      pill.className = "pill warn";
      pill.textContent = "Anti-veille + Mode Nuit";
    } else if (power.keep_awake_active) {
      pill.className = "pill warn";
      pill.textContent = "Anti-veille actif (caffeinate)";
    } else if (NIGHT_MODE_ARMED) {
      pill.className = "pill idle";
      pill.textContent = "Mode Nuit arme";
    } else {
      pill.className = "pill";
      pill.textContent = "Alimentation: normal";
    }
    pill.title = power.last_event || "Controle alimentation macOS (caffeinate / pmset sleepnow)";
  }
  if (banner && txt) {
    if (power.countdown_active) {
      banner.classList.add("show");
      txt.textContent = "Mode Nuit : mise en veille forcee macOS dans " +
        (power.countdown_remaining_s || 0) + " s (" + (power.last_event || "traitement termine") + ")";
      if (!NIGHT_FAST_TIMER) {
        NIGHT_FAST_TIMER = setInterval(pollLiveStatus, 1000);
      }
    } else {
      banner.classList.remove("show");
      if (NIGHT_FAST_TIMER) {
        clearInterval(NIGHT_FAST_TIMER);
        NIGHT_FAST_TIMER = null;
      }
    }
  }
}

async function toggleNightMode() {
  var target = !NIGHT_MODE_ARMED;
  var resp = await fetch("/api/power/night-mode", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ enabled: target, grace_seconds: 45, sleep_on_error: true })
  });
  var data = await resp.json();
  if (!resp.ok) { alert("Erreur Mode Nuit : " + (data.detail || resp.status)); return; }
  updatePowerUi(data);
  pollLiveStatus();
}

async function cancelNightSleep() {
  var resp = await fetch("/api/power/cancel-sleep", { method: "POST" });
  var data = await resp.json();
  if (!resp.ok) { alert("Erreur annulation veille : " + (data.detail || resp.status)); return; }
  updatePowerUi(data);
  pollLiveStatus();
}

function toggleHelpModal(show) {
  var m = document.getElementById("help-modal");
  if (!m) return;
  m.className = show ? "modal-backdrop show" : "modal-backdrop";
}

document.addEventListener("keydown", function(e) {
  if (e.key === "Escape") {
    toggleHelpModal(false);
    toggleCadDiagModal(false);
  }
});

function escapeHtml(str) {
  return String(str == null ? "" : str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function switchTab(tabId, btn) {
  document.querySelectorAll(".tab-pane").forEach(function(el) { el.classList.remove("active"); });
  document.querySelectorAll("nav.tabs button").forEach(function(el) { el.classList.remove("active"); });
  document.getElementById("tab-" + tabId).classList.add("active");
  if (btn) btn.classList.add("active");
  if (tabId === "vision" && !VLM_SNAPSHOTS_LOADED) loadSnapshots();
  if (tabId === "retrieval" && !ARENA_QUESTIONS_LOADED) loadArenaQuestions();
  if (tabId === "graph") ensureGraphStudioInit();
}

function switchTabById(tabId) {
  var btn = document.querySelector("nav.tabs button[data-tab='" + tabId + "']");
  switchTab(tabId, btn);
}

function renderBars(containerId, items, color) {
  var el = document.getElementById(containerId);
  if (!items || !items.length) { el.innerHTML = "<span class='muted'>Aucune donnee.</span>"; return; }
  var maxVal = Math.max.apply(null, items.map(function(i) { return i.val; }).concat([1]));
  el.innerHTML = items.map(function(i) {
    var pct = Math.round((i.val / maxVal) * 100);
    return "<div class='bar-row'><div class='bar-lbl' title='" + escapeHtml(i.label) + "'>" + escapeHtml(i.label) +
      "</div><div class='bar-track'><div class='bar-fill' style='width:" + pct + "%;background:" + (i.color || color || "#38bdf8") + "'></div></div>" +
      "<div style='min-width:54px;text-align:right;'>" + escapeHtml(i.val) + "</div></div>";
  }).join("");
}

function formatElapsed(sec) {
  if (sec == null) return "-";
  var s = Math.max(0, Math.round(Number(sec)));
  var h = Math.floor(s / 3600);
  var m = Math.floor((s % 3600) / 60);
  var r = s % 60;
  if (h > 0) return h + "h " + (m < 10 ? "0" + m : m) + "m";
  return m > 0 ? (m + "m " + r + "s") : (r + "s");
}

function updateStoragePill(storage) {
  var sp = document.getElementById("storage-pill");
  if (!sp || !storage) return;
  var kind = storage.is_local_ssd ? "SSD local" : "Drive";
  var mir = storage.mirror_exists ? (" | Miroir " + storage.mirror_size_mb + " Mo") : " | Miroir absent";
  sp.className = storage.is_local_ssd ? "pill idle" : "pill";
  sp.textContent = kind + " " + storage.db_size_mb + " Mo" + mir;
  sp.title = "Base: " + (storage.db_path || "") + " | Miroir: " + (storage.mirror_path || "");
}

function updateLiveBanner(live) {
  var pill = document.getElementById("live-pill");
  var txt = document.getElementById("live-pill-txt");
  var banner = document.getElementById("ro-banner");
  var btnRe = document.getElementById("btn-run-reindex");
  var btnHy = document.getElementById("btn-run-hygiene");
  var chunkMeta = document.getElementById("live-chunk-meta");
  if (live && live.indexing_active) {
    pill.className = "pill live";
    txt.textContent = "Indexation active — Mode Lecture Seule";
    banner.className = "banner-ro show";
    var prog = live.progress || null;
    var sum = live.live_summary || null;
    var phaseLabels = { prepare: "Preparation", purge: "Purge", insert: "Insertion lots", mirror_backup: "Miroir Drive" };
    var rawPhase = (sum && sum.phase) || (prog && prog.phase) || "insert";
    var phTxt = phaseLabels[rawPhase] || rawPhase || "Indexation";
    var pct = Math.max(0, Math.min(100, Number((sum && sum.effective_pct != null) ? sum.effective_pct : (prog && prog.pct != null ? prog.pct : 0))));
    var doneFiles = (sum && sum.effective_done_files != null) ? sum.effective_done_files : ((prog && prog.done_files) || 0);
    var totalFiles = (sum && sum.total_files != null) ? sum.total_files : ((prog && prog.total_files) || (prog && prog.total_units) || 0);
    var elapsedSec = (sum && sum.elapsed_s != null) ? sum.elapsed_s : (prog ? prog.elapsed_s : null);
    var etaLabel = (sum && sum.eta_label) || (prog && prog.eta_label) || "Calcul en cours...";
    var engineLabel = (sum && sum.effective_engine) || (prog && prog.effective_engine) || (prog && prog.active_engine) || live.active_engine || "auto";
    var avgChunkTxt = (sum && sum.avg_chunk_s) ? ("Cadence observee : ~" + sum.avg_chunk_s + "s / chunk") : "Estimation basee sur l'avancement du lot";

    var totalUnits = (sum && sum.total_units != null) ? Number(sum.total_units) : ((prog && prog.total_units) || 0);
    var multiUnit = totalUnits > totalFiles && totalFiles > 0;
    var chunkCounterTxt = "";
    var chunkCounterTitle = "";
    if (sum && sum.total_chunks_run_est > sum.chunks_total_batch && sum.chunks_total_batch > 0) {
      chunkCounterTxt = " · " + sum.done_chunks_run_est + "/~" + sum.total_chunks_run_est + " chunks est.";
      chunkCounterTitle = "Lot courant : " + sum.chunks_done_batch + "/" + sum.chunks_total_batch + " chunks";
    } else if (sum && sum.chunks_total_batch > 0) {
      chunkCounterTxt = " · " + sum.chunks_done_batch + "/" + sum.chunks_total_batch + " chunks";
    }
    var fileCounterTxt = (totalFiles > 0)
      ? (doneFiles + "/" + totalFiles + " fichiers termines" + (multiUnit && rawPhase === "insert" ? (" (" + totalUnits + " unites)") : ""))
      : "Traitement en cours";
    if (rawPhase === "prepare" && prog && prog.total_files > 0) {
      fileCounterTxt = (prog.prepared_files || 0) + "/" + prog.total_files + " fichiers prepares";
    } else if (rawPhase === "purge") {
      if (sum && sum.purge_total > 0) {
        fileCounterTxt = (sum.purge_done || 0) + "/" + sum.purge_total + " anciennes versions purgees · " + totalFiles + " fichiers a indexer";
      } else {
        fileCounterTxt = "Nettoyage anciennes versions · " + totalFiles + " fichiers a indexer";
      }
    }

    var kpiHtml = "<span class='live-kpi'>Ecoule : " + escapeHtml(formatElapsed(elapsedSec)) + "</span>" +
      "<span class='live-kpi eta' title='" + escapeHtml(avgChunkTxt) + "'>Restant estime : " + escapeHtml(etaLabel) + "</span>" +
      "<span class='live-kpi'>" + escapeHtml(engineLabel) + "</span>";
    if (prog && prog.total_batches > 0) {
      kpiHtml += "<span class='live-kpi'>Lot " + (prog.current_batch_index || 1) + "/" + prog.total_batches +
        " (G" + (prog.current_batch_gleaning != null ? prog.current_batch_gleaning : "?") + ")</span>";
    }

    var hdrHtml = "<div class='live-hdr'>" +
      "<div class='live-title'><span>" + escapeHtml(phTxt) + "</span>" +
      "<span class='live-pct'>" + pct.toFixed(1) + " %</span>" +
      "<span style='font-weight:500;font-size:12.5px;color:#fde68a;' title='" + escapeHtml(chunkCounterTitle) + "'>" + escapeHtml(fileCounterTxt + chunkCounterTxt) + "</span></div>" +
      "<div class='live-kpis'>" + kpiHtml + "</div>" +
      "</div>" +
      "<div class='bar-track' style='margin:0;height:10px;background:#0f172a;'><div class='bar-fill' style='width:" + pct + "%;background:linear-gradient(90deg,#f59e0b,#fbbf24);'></div></div>";

    var gridHtml = "";
    if (sum) {
      var activeDocs = sum.active_docs || [];
      var doneDocs = sum.done_docs || [];
      var pendingDocs = sum.pending_docs || [];
      var failedDocs = sum.failed_docs || [];
      var donePrev = Number(sum.done_prev_units || 0);
      var pendingFuture = Number(sum.pending_future_batches || 0);

      var activeBody = "";
      if (activeDocs.length) {
        activeBody = activeDocs.map(function(d) {
          var dPct = Math.max(0, Math.min(100, Number(d.pct || 0)));
          var stageTxt = (d.stage === "purge")
            ? ("Purge " + (d.total_chunks > 0 ? (d.done_chunks + "/" + d.total_chunks + " (" + dPct.toFixed(0) + " %)") : "en cours..."))
            : ((d.stage === "fusion" && d.total_chunks > 0)
              ? ("Fusion graphe (" + d.done_chunks + "/" + d.total_chunks + " ch)")
              : (d.total_chunks > 0 ? (d.done_chunks + "/" + d.total_chunks + " chunks (" + dPct.toFixed(0) + " %)") : "Demarrage..."));
          var durTxt = d.elapsed_s != null ? (" · " + formatElapsed(d.elapsed_s)) : "";
          return "<div class='live-doc-row'>" +
            "<div class='live-doc-top'><span class='live-doc-name' title='" + escapeHtml(d.rel_path) + "'>" + escapeHtml(d.name) + "</span>" +
            "<span class='live-doc-meta'>" + escapeHtml(stageTxt + durTxt) + "</span></div>" +
            "<div class='live-mini-track'><div class='live-mini-fill' style='width:" + dPct + "%;'></div></div>" +
            "</div>";
        }).join("");
      } else {
        var idlePhaseMsg = "Finalisation du lot courant...";
        if (rawPhase === "prepare") idlePhaseMsg = "Preparation et normalisation des documents...";
        else if (rawPhase === "purge") idlePhaseMsg = "Nettoyage des anciennes versions dans le graphe (reconstruction cache)...";
        activeBody = "<div class='muted' style='font-size:12px;'>" + escapeHtml(idlePhaseMsg) + "</div>";
      }
      var opTxt = live.last_ollama_call || live.current_chunk_progress || "";
      var opHtml = opTxt ? ("<div class='live-op' title='" + escapeHtml(opTxt) + "'>LLM : " + escapeHtml(opTxt) + "</div>") : "";

      var doneTotalCount = donePrev + doneDocs.length;
      var doneItems = [];
      if (donePrev > 0) {
        var prevUnitLbl = multiUnit ? "unite(s)" : "fichier(s)";
        doneItems.push("<div class='live-item done'><span class='live-item-name'>+ " + donePrev + " " + prevUnitLbl + " des lots precedents</span><span class='live-item-meta'>OK</span></div>");
      }
      doneDocs.forEach(function(d) {
        var meta = [];
        if (d.chunks_count > 0) meta.push(d.chunks_count + " ch");
        if (d.duration_s != null) meta.push(formatElapsed(d.duration_s));
        doneItems.push("<div class='live-item done'><span class='live-item-name' title='" + escapeHtml(d.rel_path) + "'>OK · " + escapeHtml(d.name) + "</span>" +
          "<span class='live-item-meta'>" + escapeHtml(meta.join(" · ")) + "</span></div>");
      });
      var doneBody = doneItems.length
        ? ("<div class='live-chip-list'>" + doneItems.join("") + "</div>")
        : "<div class='muted' style='font-size:12px;'>Aucun fichier termine pour l'instant.</div>";

      var pendTotalCount = pendingDocs.length + pendingFuture + failedDocs.length;
      var pendItems = [];
      var pendGrouped = {};
      var pendOrder = [];
      pendingDocs.forEach(function(d) {
        var key = d.rel_path || d.name;
        if (!pendGrouped[key]) {
          pendGrouped[key] = { name: d.name, rel_path: d.rel_path, count: 0, chunks: 0, est_chunks: 0 };
          pendOrder.push(key);
        }
        pendGrouped[key].count += 1;
        pendGrouped[key].chunks += Number(d.chunks_count || 0);
        pendGrouped[key].est_chunks += Number(d.est_chunks || 0);
      });
      pendOrder.forEach(function(key) {
        var g = pendGrouped[key];
        var metaParts = [];
        if (g.count > 1) metaParts.push(g.count + " sections");
        if (g.chunks > 0) metaParts.push(g.chunks + " ch");
        else if (g.est_chunks > 0) metaParts.push("~" + g.est_chunks + " ch");
        else metaParts.push("en file");
        pendItems.push("<div class='live-item pending'><span class='live-item-name' title='" + escapeHtml(g.rel_path) + "'>" + escapeHtml(g.name) + "</span>" +
          "<span class='live-item-meta'>" + escapeHtml(metaParts.join(" · ")) + "</span></div>");
      });
      if (pendingFuture > 0) {
        var futureLabel = (rawPhase === "purge")
          ? ("+ " + pendingFuture + " fichier(s) a indexer apres purge")
          : ("+ " + pendingFuture + " " + (multiUnit ? "unite(s)/section(s)" : "fichier(s)") + " dans les lots suivants");
        var futureMeta = (rawPhase === "purge") ? "a indexer" : "lots";
        pendItems.push("<div class='live-item pending'><span class='live-item-name'>" + escapeHtml(futureLabel) + "</span><span class='live-item-meta'>" + futureMeta + "</span></div>");
      }
      failedDocs.forEach(function(d) {
        pendItems.push("<div class='live-item failed'><span class='live-item-name' title='" + escapeHtml(d.rel_path) + "'>Echec · " + escapeHtml(d.name) + "</span><span class='live-item-meta'>erreur</span></div>");
      });
      var pendBody = pendItems.length
        ? ("<div class='live-chip-list'>" + pendItems.join("") + "</div>")
        : "<div class='muted' style='font-size:12px;'>Aucun autre fichier en attente.</div>";

      gridHtml = "<div class='live-grid'>" +
        "<div class='live-col'><div class='live-col-hdr active'><span>En cours</span><span>" + activeDocs.length + "</span></div>" + activeBody + opHtml + "</div>" +
        "<div class='live-col'><div class='live-col-hdr done'><span>Termines</span><span>" + doneTotalCount + "</span></div>" + doneBody + "</div>" +
        "<div class='live-col'><div class='live-col-hdr pending'><span>Reste a faire</span><span>" + pendTotalCount + "</span></div>" + pendBody + "</div>" +
        "</div>";
    } else {
      var fallbackOp = [live.current_progress, live.current_chunk_progress, live.last_ollama_call].filter(Boolean).join(" | ");
      gridHtml = fallbackOp ? ("<div class='live-op' style='border-top:none;'>" + escapeHtml(fallbackOp) + "</div>") : "";
    }

    var footRight = live.summary_stats_line ? ("<span>Fusions : " + escapeHtml(live.summary_stats_line) + "</span>") : "";
    var footHtml = "<div class='live-foot'><span>Mode lecture seule actif — le dashboard reste consultable, les ecritures sont verrouillees par securite.</span>" + footRight + "</div>";

    banner.innerHTML = hdrHtml + gridHtml + footHtml;
    if (chunkMeta) {
      var metaParts = [pct.toFixed(1) + " %", fileCounterTxt, "Restant: " + etaLabel];
      if (live.last_ollama_call) metaParts.push(live.last_ollama_call);
      chunkMeta.textContent = metaParts.join(" | ");
    }
    if (btnRe) btnRe.disabled = true;
    if (btnHy) btnHy.disabled = true;
    ["btn-force-ollama-selection", "btn-merge-apply", "btn-auto-heal", "btn-auto-heal-ov", "btn-auto-heal-tab", "btn-heal-legacy", "btn-heal-syntax", "btn-okf-generate"].forEach(function(id) {
      var b = document.getElementById(id);
      if (b) b.disabled = true;
    });
  } else {
    pill.className = "pill idle";
    txt.textContent = "Base disponible";
    banner.className = "banner-ro";
    if (chunkMeta) {
      var idleParts = [];
      if (live && live.last_log_time) idleParts.push("Dernier evenement log: " + live.last_log_time);
      if (live && live.current_chunk_progress) idleParts.push(live.current_chunk_progress);
      if (live && live.summary_stats_line) idleParts.push("Fusions: " + live.summary_stats_line);
      chunkMeta.textContent = idleParts.length ? idleParts.join(" | ") : "Aucune indexation active.";
    }
    if (btnRe) btnRe.disabled = false;
    if (btnHy) btnHy.disabled = false;
    ["btn-force-ollama-selection", "btn-merge-apply", "btn-auto-heal", "btn-auto-heal-ov", "btn-auto-heal-tab", "btn-heal-legacy", "btn-heal-syntax", "btn-okf-generate"].forEach(function(id) {
      var b = document.getElementById(id);
      if (b) b.disabled = false;
    });
  }
  var logTail = document.getElementById("live-log-tail");
  if (logTail && live && live.recent_log_lines) {
    logTail.textContent = live.recent_log_lines.join("\\n");
  }
  if (live && live.power) {
    updatePowerUi(live.power);
  }
}

async function pollLiveStatus() {
  try {
    var resp = await fetch("/api/status");
    if (!resp.ok) return;
    var live = await resp.json();
    var isActive = Boolean(live && live.indexing_active);
    var finishedNow = (WAS_INDEXING_ACTIVE === true && !isActive);
    WAS_INDEXING_ACTIVE = isActive;
    updateLiveBanner(live);
    if (finishedNow) {
      loadAudit(true);
    }
  } catch (e) {}
}

async function loadAudit(forceRefresh) {
  var btn = document.getElementById("btn-refresh-audit");
  if (btn) { btn.disabled = true; btn.textContent = "Rafraichissement..."; }
  try {
    var url = forceRefresh ? "/api/audit?refresh=1" : "/api/audit";
    var resp = await fetch(url);
    if (!resp.ok) { alert("Erreur chargement audit HTTP " + resp.status); return; }
    AUDIT_DATA = await resp.json();
    renderAll();
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = "Rafraichir l'audit"; }
  }
}

function renderAll() {
  if (!AUDIT_DATA) return;
  updateLiveBanner(AUDIT_DATA.live_indexing);
  updateStoragePill(AUDIT_DATA.storage);
  var s = AUDIT_DATA.summary || {};
  var st = AUDIT_DATA.storage || {};
  var g = AUDIT_DATA.graph_health || {};
  var hc = s.health_counts || {};
  var storageVal = (st.is_local_ssd ? "SSD local " : "Drive ") + (st.db_size_mb || 0) + " Mo";

  document.getElementById("kpi-overview").innerHTML = [
    ["Score moyen base", (s.avg_health_score || 0) + " / 100", "#38bdf8"],
    ["Critiques (a re-indexer)", hc.critical || 0, "#ef4444"],
    ["Avertissements", hc.warning || 0, "#f59e0b"],
    ["Fichiers sains", hc.healthy || 0, "#10b981"],
    ["Disque / doc_status / log", (s.disk_files_count || 0) + " / " + (s.doc_status_count || 0) + " / " + (s.indexed_files_log_count || 0), "#38bdf8"],
    ["Sections virtuelles ##", (s.sectioned_files_count || 0) + " fichiers / " + (s.virtual_sections_total || 0) + " sec.", "#38bdf8"],
    ["Stockage actif", storageVal, st.is_local_ssd ? "#10b981" : "#f59e0b"],
    ["Orphelins / Cache sans COMPLETE", (s.orphans_count || 0) + " / " + (s.cache_missing_complete || 0), "#f59e0b"],
    ["Derive CAO / BOM", (AUDIT_DATA.cad_drift && AUDIT_DATA.cad_drift.available) ? (s.cad_drift_alerts_count || 0) : "-", (s.cad_drift_alerts_count || 0) > 0 ? "#f59e0b" : "#10b981"]
  ].map(function(k) {
    return "<div class='card'><div class='kpi-val' style='color:" + k[2] + "'>" + escapeHtml(k[1]) + "</div><div class='kpi-lbl'>" + escapeHtml(k[0]) + "</div></div>";
  }).join("");

  var chunkBars = Object.keys(s.chunk_opts_breakdown || {}).map(function(k) {
    return { label: k, val: s.chunk_opts_breakdown[k], color: k.indexOf("1600") >= 0 ? "#10b981" : "#f59e0b" };
  });
  renderBars("chart-health", chunkBars);

  var reasonBars = Object.keys(s.reason_counts || {}).slice(0, 10).map(function(k) {
    return { label: k, val: s.reason_counts[k], color: "#ef4444" };
  });
  renderBars("chart-reasons", reasonBars);

  var engines = (AUDIT_DATA.log_summary && AUDIT_DATA.log_summary.engine_activations) || {};
  var engBars = Object.keys(engines).map(function(k) {
    return { label: k, val: engines[k], color: "#38bdf8" };
  });
  renderBars("chart-engines", engBars);

  var rSel = document.getElementById("f-reason");
  var prevR = rSel.value;
  rSel.innerHTML = "<option value='all'>Toutes anomalies</option>" + Object.keys(s.reason_counts || {}).map(function(r) {
    return "<option value='" + escapeHtml(r) + "'>" + escapeHtml(r) + " (" + s.reason_counts[r] + ")</option>";
  }).join("");
  if (prevR) rSel.value = prevR;

  renderOverviewActionCard();
  renderLegendPanel();
  renderFilesTable();
  renderGraphTab();
  renderCadTab();
  updateLiveBanner(AUDIT_DATA.live_indexing);
}

function _actionGroupOf(actionKind) {
  if (actionKind === "auto_update" || actionKind === "auto_hygiene") return "auto";
  if (actionKind === "semi_auto_reindex") return "semi";
  if (actionKind === "manual_cad" || actionKind === "manual_latex" || actionKind === "manual_inspect") return "manual";
  return "ok";
}

function _actionBadgeHtml(doc) {
  var kind = doc.action_kind || "ok";
  var tip = escapeHtml(doc.recommended_action || "");
  if (kind === "auto_update" || kind === "auto_hygiene") {
    return "<span class='action-pill auto' title='" + tip + "'>Auto RAG</span>";
  }
  if (kind === "semi_auto_reindex") {
    return "<span class='action-pill semi' title='" + tip + "'>Reindex cible</span>";
  }
  if (kind === "manual_cad") {
    return "<span class='action-pill manual' title='" + tip + "'>Editer .md / CAO</span>";
  }
  if (kind === "manual_latex") {
    return "<span class='action-pill manual' title='" + tip + "'>Nettoyer .md</span>";
  }
  if (kind === "manual_inspect") {
    return "<span class='action-pill manual' title='" + tip + "'>Inspecter</span>";
  }
  return "<span class='action-pill ok' title='" + tip + "'>OK</span>";
}

function jumpToActionFilter(actionGroup, reasonCode) {
  var filesBtn = document.querySelector("nav.tabs button[data-tab='files']");
  switchTab("files", filesBtn);
  var fAct = document.getElementById("f-action");
  var fReas = document.getElementById("f-reason");
  if (fAct) fAct.value = actionGroup || "all";
  if (fReas) fReas.value = reasonCode || "all";
  renderFilesTable();
}

function renderOverviewActionCard() {
  var btnsEl = document.getElementById("overview-action-btns");
  var sumEl = document.getElementById("overview-action-summary");
  if (!btnsEl || !sumEl || !AUDIT_DATA) return;
  var ac = (AUDIT_DATA.summary && AUDIT_DATA.summary.action_counts) || {};
  var autoCount = (ac.auto_update || 0) + (ac.auto_hygiene || 0);
  var semiCount = ac.semi_auto_reindex || 0;
  var cadCount = ac.manual_cad || 0;
  var latexCount = ac.manual_latex || 0;
  var manualTotal = cadCount + latexCount + (ac.manual_inspect || 0);

  var cadLatexCount = cadCount + latexCount;
  btnsEl.innerHTML =
    "<button id='btn-auto-heal-ov' class='primary' onclick='triggerAutoHeal(" + JSON.stringify("incremental") + ")'>Auto-Heal RAG (" + autoCount + ")</button>" +
    (cadLatexCount > 0 ? "<button class='primary' onclick='sendToAntigravity(" + JSON.stringify("manual_all") + ", [])'>Envoyer a Antigravity (" + cadLatexCount + ")</button>" : "") +
    "<button onclick='jumpToActionFilter(" + JSON.stringify("semi") + ")'>Reindex ciblee (" + semiCount + ")</button>" +
    (cadCount > 0 ? "<button onclick='switchTabById(" + JSON.stringify("cad") + ")'>Parite CAO (" + cadCount + ")</button>" : "") +
    "<button onclick='jumpToActionFilter(" + JSON.stringify("manual") + ")'>Actions .md / Manuel (" + manualTotal + ")</button>";

  sumEl.innerHTML =
    "<div style='display:flex; flex-wrap:wrap; gap:8px; margin-bottom:6px;'>" +
      "<span class='action-pill auto'>Auto RAG (1 clic) : " + autoCount + "</span>" +
      "<span class='action-pill semi'>Re-indexation ciblee : " + semiCount + "</span>" +
      "<span class='action-pill manual'>Edition Markdown / CAO requise : " + manualTotal + " (dont " + cadCount + " CAO/BOM, " + latexCount + " symbole dollar/LaTeX)</span>" +
    "</div>" +
    "<div>Important : la re-indexation ne corrige pas <code>CAD_VERSION_DRIFT</code>, <code>PART_MASS_DRIFT</code>, <code>CAD_BOM_MISSING_REF</code> ni <code>DOLLAR_OR_LATEX_ARTIFACT</code> tant que le fichier <code>.md</code> source n'est pas mis a jour. Consultez la legende detaillee dans l'onglet <em>Matrice Fichiers</em>.</div>";
}

function renderLegendPanel() {
  var tbody = document.getElementById("legend-tbody");
  if (!tbody || !AUDIT_DATA) return;
  var legend = AUDIT_DATA.action_legend || [];
  var docs = AUDIT_DATA.documents || [];
  var rCounts = (AUDIT_DATA.summary && AUDIT_DATA.summary.reason_counts) || {};
  var aCounts = (AUDIT_DATA.summary && AUDIT_DATA.summary.action_counts) || {};
  tbody.innerHTML = legend.map(function(item) {
    var mode = item.automatable || "manual";
    var modeLbl = mode === "auto" ? "Automatique" : (mode === "semi" ? "Semi-auto" : "Manuel");
    var cat = item.category || "";
    var codes = item.codes || [];
    var codeTags = codes.map(function(c) {
      var n = rCounts[c] || 0;
      return "<span class='tag' style='cursor:pointer;' onclick='jumpToActionFilter(" + JSON.stringify("all") + ", " + JSON.stringify(c) + ")'>" +
        escapeHtml(c) + (n > 0 ? " (" + n + ")" : "") + "</span>";
    }).join(" ");
    var impacted = aCounts[cat];
    if (impacted == null) {
      impacted = docs.filter(function(d) {
        return (d.reasons || []).some(function(r) { return codes.indexOf(r) >= 0; });
      }).length;
    }
    var filterGrp = mode === "auto" ? "auto" : (cat === "semi_auto_reindex" ? "semi" : "manual");
    return "<tr>" +
      "<td><strong>" + escapeHtml(item.label) + "</strong></td>" +
      "<td><span class='action-pill " + escapeHtml(mode) + "'>" + escapeHtml(modeLbl) + "</span></td>" +
      "<td>" + codeTags + "</td>" +
      "<td>" + escapeHtml(item.meaning) + "</td>" +
      "<td>" + escapeHtml(item.action) + "</td>" +
      "<td><strong>" + impacted + "</strong></td>" +
      "<td><button onclick='jumpToActionFilter(" + JSON.stringify(filterGrp) + ")'>Filtrer</button></td>" +
      "</tr>";
  }).join("");
}

function getFilteredDocs() {
  if (!AUDIT_DATA) return [];
  var q = (document.getElementById("f-search").value || "").toLowerCase();
  var st = document.getElementById("f-status").value;
  var pr = document.getElementById("f-priority").value;
  var rs = document.getElementById("f-reason").value;
  var ac = (document.getElementById("f-action") && document.getElementById("f-action").value) || "all";
  return (AUDIT_DATA.documents || []).filter(function(d) {
    if (st !== "all" && d.health_status !== st) return false;
    if (pr !== "all" && d.priority !== pr) return false;
    if (rs !== "all" && (d.reasons || []).indexOf(rs) < 0) return false;
    if (ac !== "all" && _actionGroupOf(d.action_kind || "ok") !== ac) return false;
    if (q) {
      var hay = (d.rel_path + " " + (d.reasons || []).join(" ") + " " + (d.recommended_action || "")).toLowerCase();
      if (hay.indexOf(q) < 0) return false;
    }
    return true;
  });
}

function renderFilesTable() {
  var docs = getFilteredDocs();
  var tbody = document.getElementById("files-tbody");
  tbody.innerHTML = docs.slice(0, 300).map(function(d) {
    var checked = SELECTED_RELS.has(d.rel_path) ? "checked" : "";
    var ret = d.metric_retention != null ? Math.round(d.metric_retention * 100) + " %" : "-";
    var grd = d.grounding_rate != null ? Math.round(d.grounding_rate * 100) + " %" : "-";
    var tags = (d.reasons || []).map(function(r) { return "<span class='tag'>" + escapeHtml(r) + "</span>"; }).join("");
    var secBadge = (d.sections_count && d.sections_count > 0)
      ? " <span class='tag'>" + d.sections_count + " sec. ##</span>"
      : "";
    var okfMeta = OKF_MAP[d.rel_path];
    var okfBadge = okfMeta
      ? " <span class='tag' style='border-color:#8b5cf6;color:#c4b5fd;' title='Frontmatter OKF detecte (" +
        escapeHtml(okfMeta.type || "-") + ", " + escapeHtml(okfMeta.updated || "-") + ")'>OKF" +
        (okfMeta.cad_version ? (" " + escapeHtml(okfMeta.cad_version)) : "") + "</span>"
      : "";
    var gTag = "<span class='tag'>G" + (d.gleaning_policy != null ? d.gleaning_policy : 1) + "</span>";
    var prioMap = { critical: "Niv.1/PDF", svg: "Schema SVG", image: "Image VLM", standard: "Standard" };
    var prioLabel = prioMap[d.priority] || d.priority || "Standard";
    var kind = d.action_kind || "ok";
    var quickBtn = "";
    if (kind === "auto_update" || kind === "auto_hygiene") {
      quickBtn = "<button class='primary' onclick='reindexSingleDoc(" + JSON.stringify(d.rel_path) + ", true)'>Auto-Update</button> ";
    } else if (kind === "semi_auto_reindex") {
      quickBtn = "<button onclick='reindexSingleDoc(" + JSON.stringify(d.rel_path) + ", false)'>Forcer Ollama</button> ";
    } else if (kind === "manual_cad") {
      quickBtn = "<button class='primary' onclick='sendToAntigravity(" + JSON.stringify("single") + ", [" + JSON.stringify(d.rel_path) + "])'>Envoyer a Antigravity</button> " +
        "<button onclick='switchTabById(" + JSON.stringify("cad") + ")'>Parite CAO</button> ";
    } else if (kind === "manual_latex") {
      quickBtn = "<button class='primary' onclick='sendToAntigravity(" + JSON.stringify("single") + ", [" + JSON.stringify(d.rel_path) + "])'>Envoyer a Antigravity</button> ";
    }
    return "<tr>" +
      "<td><input type='checkbox' " + checked + " onchange='toggleSelectDoc(" + JSON.stringify(d.rel_path) + ", this.checked)'></td>" +
      "<td><span class='badge " + escapeHtml(d.health_status) + "'>" + d.score + "</span></td>" +
      "<td>" + escapeHtml(prioLabel) + " " + gTag + "</td>" +
      "<td><code>" + escapeHtml(d.rel_path) + "</code>" + secBadge + okfBadge + "</td>" +
      "<td>" + escapeHtml(d.chunk_opts) + "</td>" +
      "<td>" + d.entities_count + " / " + d.relations_count + "</td>" +
      "<td>" + d.relations_per_1k_tok + "</td>" +
      "<td>" + ret + "</td>" +
      "<td>" + grd + "</td>" +
      "<td>" + (tags || "<span class='muted'>OK</span>") + "</td>" +
      "<td>" + _actionBadgeHtml(d) + "</td>" +
      "<td style='white-space:nowrap;'>" + quickBtn +
      "<button onclick='inspectFile(" + JSON.stringify(d.rel_path) + ")'>Inspecter</button> " +
      "<button onclick='openFileInChat(" + JSON.stringify(d.rel_path) + ")'>Discuter</button></td>" +
      "</tr>";
  }).join("");
}

function toggleSelectDoc(rel, isChecked) {
  if (isChecked) SELECTED_RELS.add(rel); else SELECTED_RELS.delete(rel);
}

function selectVisibleFiles(select) {
  if (!select) { SELECTED_RELS.clear(); renderFilesTable(); return; }
  getFilteredDocs().slice(0, 25).forEach(function(d) { SELECTED_RELS.add(d.rel_path); });
  renderFilesTable();
}

function _readReindexOpts() {
  return {
    provider: (document.getElementById("re-provider") && document.getElementById("re-provider").value) || "auto",
    summary_mode: (document.getElementById("re-summary") && document.getElementById("re-summary").value) || "deterministic",
    gleaning_mode: (document.getElementById("re-gleaning") && document.getElementById("re-gleaning").value) || "adaptive",
    batch_size: Number((document.getElementById("re-batch") && document.getElementById("re-batch").value) || 8),
    incremental: document.getElementById("re-incremental") ? Boolean(document.getElementById("re-incremental").checked) : true,
    mirror_backup: Boolean(document.getElementById("re-mirror") && document.getElementById("re-mirror").checked)
  };
}

function copySelectedCommand() {
  var arr = Array.from(SELECTED_RELS);
  if (!arr.length) { alert("Cochez au moins un fichier."); return; }
  var opts = _readReindexOpts();
  var quoted = arr.map(function(p) { return '"' + p + '"'; }).join(" ");
  var cmd = '/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py"' +
    ' --provider ' + opts.provider +
    ' --summary-mode ' + opts.summary_mode +
    ' --gleaning-mode ' + opts.gleaning_mode +
    ' --batch-size ' + opts.batch_size +
    (opts.incremental ? ' --incremental-sections' : '') +
    (opts.mirror_backup ? ' --mirror-backup' : '') +
    ' --files ' + quoted;
  var box = document.getElementById("cli-preview");
  box.style.display = "block";
  box.textContent = cmd;
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(cmd).catch(function() {});
  }
}

async function reindexSingleDoc(relPath, isIncremental) {
  var opts = _readReindexOpts();
  var provider = isIncremental ? opts.provider : "ollama";
  var resp = await fetch("/api/actions/reindex", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      rel_paths: [relPath],
      provider: provider,
      summary_mode: opts.summary_mode,
      gleaning_mode: opts.gleaning_mode,
      batch_size: opts.batch_size,
      incremental: Boolean(isIncremental),
      mirror_backup: opts.mirror_backup
    })
  });
  var data = await resp.json();
  if (!resp.ok) { alert("Action refusee : " + (data.detail || resp.status)); return; }
  alert("Re-indexation lancee (PID=" + data.pid + ", " + data.provider + ", " + (data.incremental ? "incremental" : "complet") + ") sur " + relPath);
  pollLiveStatus();
}

async function triggerReindex(overrides) {
  var arr = Array.from(SELECTED_RELS);
  if (!arr.length) { alert("Cochez au moins un fichier."); return; }
  var opts = _readReindexOpts();
  var provider = (overrides && overrides.provider != null) ? overrides.provider : opts.provider;
  var incremental = (overrides && overrides.incremental != null) ? Boolean(overrides.incremental) : opts.incremental;
  var resp = await fetch("/api/actions/reindex", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      rel_paths: arr,
      provider: provider,
      summary_mode: opts.summary_mode,
      gleaning_mode: opts.gleaning_mode,
      batch_size: opts.batch_size,
      incremental: incremental,
      mirror_backup: opts.mirror_backup
    })
  });
  var data = await resp.json();
  if (!resp.ok) { alert("Action refusee : " + (data.detail || resp.status)); return; }
  alert("Re-indexation V2 lancee (PID=" + data.pid + ", " + data.provider + ", gleaning=" + data.gleaning_mode + ", " + (data.incremental ? "incremental" : "complet") + ") sur " + data.files_count + " fichier(s).");
  pollLiveStatus();
}

async function triggerAutoHeal(mode) {
  var healMode = mode || "incremental";
  var opts = _readReindexOpts();
  var resp = await fetch("/api/actions/auto-heal", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      mode: healMode,
      provider: opts.provider,
      summary_mode: opts.summary_mode,
      gleaning_mode: opts.gleaning_mode,
      batch_size: opts.batch_size,
      mirror_backup: healMode === "incremental" ? true : opts.mirror_backup,
      max_files: 10
    })
  });
  var data = await resp.json();
  if (!resp.ok) { alert("Action Auto-Heal refusee : " + (data.detail || resp.status)); return; }
  if (data.status === "noop") {
    alert(data.message || "Aucune action Auto-Heal necessaire.");
    return;
  }
  if (data.status === "okf_repaired") {
    alert(data.message || "Liens OKF repares.");
    loadOkfStatus();
    loadImpactStatus();
    loadAudit(false);
    return;
  }
  alert("Auto-Heal lance (mode=" + data.mode + ", PID=" + data.pid + ", fichiers cibles=" + (data.files_count || 0) + ").");
  pollLiveStatus();
}

async function triggerHygiene(syncMirror) {
  var resp = await fetch("/api/actions/hygiene", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      full_hygiene: true,
      sync_mirror: Boolean(syncMirror),
      dry_run: false
    })
  });
  var data = await resp.json();
  if (!resp.ok) { alert("Action refusee : " + (data.detail || resp.status)); return; }
  alert("Hygiene & compaction lancee (PID=" + data.pid + (data.sync_mirror ? ", avec miroir Drive" : "") + ").");
  pollLiveStatus();
}

async function inspectFile(relPath) {
  switchTab("inspector", document.querySelector("nav.tabs button[data-tab='inspector']"));
  document.getElementById("insp-title").textContent = "Chargement de " + relPath + "...";
  var resp = await fetch("/api/file?rel_path=" + encodeURIComponent(relPath));
  if (!resp.ok) { document.getElementById("insp-title").textContent = "Erreur HTTP " + resp.status; return; }
  var data = await resp.json();
  var a = data.audit || {};
  var secTxt = (a.sections_count && a.sections_count > 0) ? (" | Sections: <strong>" + a.sections_count + "</strong>") : "";
  var okfInfo = data.okf || {};
  var okfBar = okfInfo.has_frontmatter
    ? ("<div style='margin-top:6px; font-size:12px;'>" +
        "<span class='tag' style='border-color:#8b5cf6;color:#c4b5fd;'>OKF: " + escapeHtml(okfInfo.type || "-") + "</span> " +
        "<span class='tag'>status: " + escapeHtml(okfInfo.status || "active") + "</span> " +
        (okfInfo.cad_version ? ("<span class='tag'>CAO: " + escapeHtml(okfInfo.cad_version) + "</span> ") : "") +
        (okfInfo.updated ? ("<span class='tag'>updated: " + escapeHtml(okfInfo.updated) + "</span> ") : "") +
        ((okfInfo.depends_on && okfInfo.depends_on.length) ? ("<span class='muted'>depends_on: " + okfInfo.depends_on.map(escapeHtml).join(", ") + "</span>") : "") +
      "</div>")
    : "";
  document.getElementById("insp-title").innerHTML = "<strong>" + escapeHtml(relPath) + "</strong> | Score: <span class='badge " +
    escapeHtml(a.health_status) + "'>" + a.score + "/100</span>" + secTxt + " | doc_id: <code>" + escapeHtml(a.doc_id || "absent") +
    "</code> <button style='margin-left:8px;' onclick='openFileInChat(" + JSON.stringify(relPath) + ")'>Discuter de ce fichier</button>" +
    " <button style='margin-left:6px;' onclick='copyOkfTemplate(" + JSON.stringify(relPath) + ")'>Copier en-tete OKF</button>" + okfBar;

  var chunksHtml = (data.chunks || []).map(function(c) {
    var errs = (c.syntax_errors || []).length
      ? "<div style='color:#fca5a5;margin:4px 0;'>Erreurs syntaxe : " + escapeHtml(c.syntax_errors.join(" ; ")) + "</div>"
      : "<div style='color:#6ee7b7;margin:4px 0;'>Syntaxe OK</div>";
    var rawCache = (c.cache_passes || []).map(function(p) {
      return "=== Passe " + p.pass_index + " (COMPLETE=" + p.has_complete + ", " + p.char_len + " car.) ===\\n" + p.raw_return;
    }).join("\\n\\n");
    var secInfo = c.section_key ? (" | Section: <code>" + escapeHtml(c.section_key) + "</code>") : "";
    return "<details style='margin-bottom:10px;border:1px solid #273654;border-radius:8px;padding:8px;'>" +
      "<summary><strong>Chunk #" + (c.order + 1) + "</strong> (" + c.tokens + " tok | VDB=" + c.in_vdb_chunks +
      " | Ent=" + c.entities.length + " | Rel=" + c.relations.length + ")" + secInfo + "</summary>" +
      errs +
      "<div class='two-col' style='margin-top:6px;'>" +
      "<div><div class='muted'>Texte source</div><pre>" + escapeHtml(c.content_preview) + "</pre></div>" +
      "<div><div class='muted'>Cache LLM brut</div><pre>" + escapeHtml(rawCache || "Aucune entree cache") + "</pre></div>" +
      "</div></details>";
  }).join("");
  document.getElementById("insp-chunks").innerHTML = chunksHtml || "<span class='muted'>Aucun chunk en base pour ce document.</span>";
  renderSubgraph(data.subgraph || { nodes: [], edges: [] });
}

function renderSubgraph(sg) {
  var svg = document.getElementById("subgraph-svg");
  var nodes = sg.nodes || [];
  var edges = sg.edges || [];
  document.getElementById("insp-graph-stats").textContent = nodes.length + " noeuds / " + edges.length + " aretes";
  if (!nodes.length) { svg.innerHTML = "<text x='20' y='40' fill='#94a3b8'>Aucun noeud associe dans GraphML.</text>"; return; }

  var W = 680, H = 420, cx = W / 2, cy = H / 2;
  var pos = {};
  nodes.forEach(function(n, idx) {
    var ring = idx === 0 ? 0 : (1 + Math.floor((idx - 1) / 14));
    var r = ring === 0 ? 0 : Math.min(185, 65 + (ring - 1) * 48);
    var angle = (idx * 2.39996);
    pos[n.id] = { x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle), node: n };
  });

  var out = [];
  edges.forEach(function(e) {
    var a = pos[e.source], b = pos[e.target];
    if (!a || !b) return;
    out.push("<line x1='" + a.x.toFixed(1) + "' y1='" + a.y.toFixed(1) + "' x2='" + b.x.toFixed(1) + "' y2='" + b.y.toFixed(1) + "' stroke='#334155' stroke-width='1.2'/>");
  });
  nodes.forEach(function(n) {
    var p = pos[n.id];
    var rad = Math.max(5, Math.min(13, 4 + Math.sqrt(n.degree || 1) * 1.4));
    var col = n.degree === 0 ? "#ef4444" : "#38bdf8";
    out.push("<g style='cursor:pointer' onclick='showNodeInfo(" + JSON.stringify(n) + ")'>" +
      "<circle cx='" + p.x.toFixed(1) + "' cy='" + p.y.toFixed(1) + "' r='" + rad.toFixed(1) + "' fill='" + col + "' stroke='#0b1120' stroke-width='1.5'/>" +
      "<text x='" + (p.x + rad + 3).toFixed(1) + "' y='" + (p.y + 4).toFixed(1) + "' fill='#cbd5e1' font-size='10'>" + escapeHtml(n.id.slice(0, 26)) + "</text></g>");
  });
  svg.innerHTML = out.join("");
}

function showNodeInfo(n) {
  document.getElementById("insp-node-detail").innerHTML =
    "<strong>" + escapeHtml(n.id) + "</strong> [" + escapeHtml(n.type) + ", degre=" + n.degree + "] : " + escapeHtml(n.description || "-");
}

function renderGraphTab() {
  var g = AUDIT_DATA.graph_health || {};
  document.getElementById("kpi-graph").innerHTML = [
    ["Noeuds GraphML", g.nodes || 0],
    ["Aretes GraphML", g.edges || 0],
    ["Noeuds isoles (degre 0)", g.degree_zero_nodes || 0],
    ["Composantes connexes", g.connected_components || 0],
    ["Chunks KV / VDB", (g.text_chunks_count || 0) + " / " + (g.vdb_chunks_count || 0)],
    ["Vecteurs Ent / Rel", (g.vdb_entities_count || 0) + " / " + (g.vdb_relationships_count || 0)]
  ].map(function(k) {
    return "<div class='card'><div class='kpi-val'>" + escapeHtml(k[1]) + "</div><div class='kpi-lbl'>" + escapeHtml(k[0]) + "</div></div>";
  }).join("");

  var dups = g.potential_duplicate_clusters || [];
  document.getElementById("graph-dups").innerHTML = dups.length
    ? dups.map(function(d) {
        return "<div style='margin:5px 0; display:flex; justify-content:space-between; align-items:center; gap:8px;'>" +
          "<span><code>" + escapeHtml(d.key) + "</code> : " + escapeHtml(d.variants.join(" | ")) + "</span>" +
          "<button class='copy-chip' onclick='compareEntities(" + JSON.stringify(d.variants.slice(0, 4)) + ")'>Comparer</button></div>";
      }).join("")
    : "<span class='muted'>Aucun cluster doublon detecte.</span>";

  var orphans = AUDIT_DATA.orphans || [];
  document.getElementById("orphans-count").textContent = orphans.length;
  document.getElementById("graph-orphans").innerHTML = orphans.length
    ? orphans.slice(0, 100).map(function(o) { return "<div style='margin:4px 0;'><code>" + escapeHtml(o.doc_id) + "</code> — " + escapeHtml(o.rel_or_file) + "</div>"; }).join("")
    : "<span class='muted'>Aucun orphelin en base.</span>";

  loadAuditMd();
}

function _registerCadDriftItem(relPath, payload) {
  window._CAD_DRIFT_ITEMS = window._CAD_DRIFT_ITEMS || [];
  var idx = window._CAD_DRIFT_ITEMS.length;
  window._CAD_DRIFT_ITEMS.push({ rel_path: relPath || "", drift_item: payload || {} });
  return idx;
}

function _cadActionButtons(idx) {
  return "<button class='primary' onclick='sendCadItemToAntigravity(" + idx + ")'>Envoyer a Antigravity</button> " +
    "<button onclick='runCadDiagnose(" + idx + ", &quot;diagnose&quot;, &quot;ollama_gemma4&quot;)'>Diagnostiquer (Gemma4)</button> " +
    "<button onclick='runCadDiagnose(" + idx + ", &quot;diff&quot;, &quot;unsloth_qwen4&quot;)'>Proposer Diff (Unsloth)</button>";
}

function renderBitemporalBox(bt) {
  var btBox = document.getElementById("cad-bitemporal-box");
  if (!btBox) return;
  bt = bt || {};
  var pending = bt.pending_consolidations || [];
  var superseded = bt.superseded_studies || [];
  var hdr = "<div style='margin-bottom:10px;'>" +
    "Niveau 1 (Verite Terrain) : <strong>" + (bt.level1_count || 0) + " fichiers</strong> | " +
    "Etudes STUDY_ anterieures (supplantees / t_invalid) : <strong>" + (bt.level2_superseded_count || 0) + "</strong> | " +
    "Etudes STUDY_ plus recentes a consolider : <span class='badge " + (pending.length > 0 ? "warning" : "healthy") + "'>" + pending.length + "</span>" +
    "</div>";

  var html = hdr;
  if (!pending.length) {
    html += "<div style='margin-bottom:10px;'><span class='badge healthy'>Aucune etude STUDY_ plus recente que son dossier Niveau 1.</span></div>";
  } else {
    var rows = pending.map(function(it) {
      var idx = _registerCadDriftItem(it.target_level1_rel_path || it.study_rel_path, it);
      return "<tr>" +
        "<td><code>" + escapeHtml(it.study_rel_path) + "</code></td>" +
        "<td>" + escapeHtml(it.study_date) + "</td>" +
        "<td><code>" + escapeHtml(it.target_level1_rel_path) + "</code></td>" +
        "<td>" + escapeHtml(it.target_level1_date) + "</td>" +
        "<td><span class='badge warning'>+" + escapeHtml(it.lead_days) + " j</span></td>" +
        "<td style='white-space:nowrap;'>" + _cadActionButtons(idx) + "</td>" +
        "</tr>";
    }).join("");
    html += "<table><thead><tr><th>Etude STUDY_ recente</th><th>Date etude</th><th>Dossier Niveau 1 cible</th><th>Date Niveau 1</th><th>Avance</th><th>Diagnostic IA</th></tr></thead><tbody>" + rows + "</tbody></table>";
  }

  if (superseded.length) {
    var supRows = superseded.map(function(it) {
      return "<tr>" +
        "<td><code>" + escapeHtml(it.study_rel_path) + "</code></td>" +
        "<td>" + escapeHtml(it.study_date) + "</td>" +
        "<td><code>" + escapeHtml(it.superseded_by) + "</code></td>" +
        "<td>" + escapeHtml(it.superseded_by_date) + "</td>" +
        "<td style='white-space:nowrap;'>" +
          "<button onclick='copyArchiveOkfYaml(" + JSON.stringify(it.study_rel_path) + ", " + JSON.stringify(it.superseded_by || "") + ")'>Copier YAML archive</button> " +
          "<button class='danger' onclick='archiveSupersededDoc(" + JSON.stringify(it.study_rel_path) + ", " + JSON.stringify(it.superseded_by || "") + ")'>Archiver ce .md</button>" +
        "</td>" +
        "</tr>";
    }).join("");
    html += "<details style='margin-top:10px; border:1px solid var(--border); border-radius:8px; padding:8px; background:#0b1220;'>" +
      "<summary style='cursor:pointer; font-weight:600;'>Etudes STUDY_ supplantées par un Niveau 1 (" + superseded.length + ") — Archivage OKF 1 clic</summary>" +
      "<div style='margin-top:8px; overflow:auto; max-height:240px;'>" +
      "<table><thead><tr><th>Etude supplantee</th><th>Date etude</th><th>Remplacee par (Niveau 1)</th><th>Date Niveau 1</th><th>Action OKF</th></tr></thead><tbody>" + supRows + "</tbody></table>" +
      "</div></details>";
  }
  btBox.innerHTML = html;
}

async function copyOkfTemplate(relPath) {
  var resp = await fetch("/api/okf/template?rel_path=" + encodeURIComponent(relPath));
  var data = await resp.json();
  if (!resp.ok) { alert("Erreur template OKF : " + (data.detail || resp.status)); return; }
  var txt = data.yaml_block || "";
  if (navigator.clipboard && navigator.clipboard.writeText) {
    try { await navigator.clipboard.writeText(txt); } catch (e) {}
  }
  alert("En-tete OKF pre-rempli copie pour " + relPath + " :\\n\\n" + txt);
}

async function copyArchiveOkfYaml(relPath, supersededBy) {
  var resp = await fetch("/api/okf/archive-doc", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ rel_path: relPath, superseded_by: supersededBy || "", dry_run: true })
  });
  var data = await resp.json();
  if (!resp.ok) { alert("Erreur YAML archivage : " + (data.detail || resp.status)); return; }
  var txt = data.header_preview || "";
  if (navigator.clipboard && navigator.clipboard.writeText) {
    try { await navigator.clipboard.writeText(txt); } catch (e) {}
  }
  alert("YAML d'archivage copie pour " + relPath + " :\\n\\n" + txt);
}

async function archiveSupersededDoc(relPath, supersededBy) {
  var prevResp = await fetch("/api/okf/archive-doc", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ rel_path: relPath, superseded_by: supersededBy || "", dry_run: true })
  });
  var prev = await prevResp.json();
  if (!prevResp.ok) { alert("Previsualisation impossible : " + (prev.detail || prevResp.status)); return; }
  if (!confirm("Archiver ce document sur disque via frontmatter OKF ?\\n\\nFichier : " + relPath + "\\n\\nEn-tete applique (corps conserve intact) :\\n" + (prev.header_preview || ""))) {
    return;
  }
  var resp = await fetch("/api/okf/archive-doc", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ rel_path: relPath, superseded_by: supersededBy || "", dry_run: false })
  });
  var data = await resp.json();
  if (!resp.ok) { alert("Archivage refuse : " + (data.detail || resp.status)); return; }
  alert("Archive OKF appliquee sur " + relPath + ". Lancez Hygiene & Miroir Drive pour la retirer de la base RAG.");
  loadOkfStatus();
  loadAudit(true);
}

function renderOkfBox() {
  var box = document.getElementById("cad-okf-box");
  if (!box) return;
  if (!OKF_STATUS_DATA || !OKF_STATUS_DATA.audit) {
    box.innerHTML = "<span class='muted'>Statut OKF indisponible.</span>";
    return;
  }
  var a = OKF_STATUS_DATA.audit;
  var plan = OKF_STATUS_DATA.index_plan || {};
  var broken = a.broken_depends_on || [];
  var archived = a.archived_by_frontmatter || [];
  var historical = a.historical_by_frontmatter || [];
  var skipped = plan.skipped_manual || [];
  var planned = plan.planned_writes || [];
  var html = "<div style='margin-bottom:8px;'>" +
    "Couverture Frontmatter OKF : <strong>" + (a.with_frontmatter || 0) + " / " + (a.total_md || 0) + "</strong> Markdown (" + (a.okf_coverage_pct || 0) + " %) | " +
    "<code>cad_version</code> declarees : <strong>" + ((a.docs_with_cad_version || []).length) + "</strong> | " +
    "Archives par frontmatter : <strong>" + archived.length + "</strong> | " +
    "Historiques figes : <strong>" + historical.length + "</strong> | " +
    "Liens <code>depends_on</code> brises : <span class='badge " + (broken.length ? "critical" : "healthy") + "'>" + broken.length + "</span>" +
    "</div>";
  html += "<div class='muted' style='font-size:12px; margin-bottom:6px;'>Catalogues <code>index.md</code> planifies (" + planned.length + ") : <code>" +
    escapeHtml(planned.join(", ") || "aucun") + "</code>" +
    (skipped.length ? (" | Manuels proteges : <code>" + escapeHtml(skipped.join(", ")) + "</code>") : "") +
    "</div>";
  if (broken.length) {
    html += "<div style='margin-top:6px;'>" + broken.map(function(b) {
      return "<div><span class='badge critical'>LIEN BRISE</span> <code>" + escapeHtml(b.rel_path) + "</code> -> <code>" + escapeHtml(b.depends_on) + "</code></div>";
    }).join("") + "</div>";
  }
  box.innerHTML = html;
}

async function loadOkfStatus() {
  try {
    var resp = await fetch("/api/okf/status");
    if (!resp.ok) return;
    OKF_STATUS_DATA = await resp.json();
    OKF_MAP = {};
    var fmList = (OKF_STATUS_DATA.audit && OKF_STATUS_DATA.audit.frontmatter_files) || [];
    fmList.forEach(function(item) {
      if (item && item.rel_path) OKF_MAP[item.rel_path] = item;
    });
    renderOkfBox();
    if (AUDIT_DATA) renderFilesTable();
  } catch (e) {}
}

async function triggerOkfGenerate(applyFlag) {
  if (applyFlag && !confirm("Generer / mettre a jour les catalogues index.md OKF sur disque ? (Les INDEX.md manuels ne sont jamais ecrases.)")) {
    return;
  }
  var resp = await fetch("/api/okf/generate-indexes", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ apply: Boolean(applyFlag) })
  });
  var data = await resp.json();
  if (!resp.ok) { alert("Generation OKF refusee : " + (data.detail || resp.status)); return; }
  var list = applyFlag ? (data.written_files || []) : (data.planned_writes || []);
  var skip = data.skipped_manual || [];
  alert((applyFlag ? "Catalogues index.md ecrits (" : "Simulation Dry-Run OKF (") + list.length + ") :\\n" +
    list.join(", ") + (skip.length ? ("\\n\\nManuels proteges : " + skip.join(", ")) : ""));
  loadOkfStatus();
}

async function triggerOkfMaintain() {
  if (!confirm("Reparer automatiquement les liens depends_on brises sans ambiguite et mettre a jour les catalogues index.md OKF ?")) {
    return;
  }
  var resp = await fetch("/api/okf/maintain", { method: "POST" });
  var data = await resp.json();
  if (!resp.ok) { alert("Maintenance OKF refusee : " + (data.detail || resp.status)); return; }
  var rep = data.repaired || [];
  var unres = data.unresolved || [];
  var chg = data.changed_indexes || [];
  alert("Maintenance OKF terminee : " + rep.length + " lien(s) repare(s), " +
    chg.length + " index.md modifie(s), " + unres.length + " non resolu(s).");
  loadOkfStatus();
  loadImpactStatus();
}

var IMPACT_STATUS_DATA = null;

function renderImpactBox() {
  var badge = document.getElementById("badge-tab-impact");
  var box = document.getElementById("cad-impact-box");
  if (!IMPACT_STATUS_DATA) {
    if (badge) badge.style.display = "none";
    if (box) box.innerHTML = "<span class='muted'>File d'impact indisponible.</span>";
    return;
  }
  var pending = Number(IMPACT_STATUS_DATA.pending_targets || 0);
  if (badge) {
    if (pending > 0) {
      badge.textContent = String(pending);
      badge.style.display = "inline-block";
    } else {
      badge.style.display = "none";
    }
  }
  if (!box) return;
  var sources = IMPACT_STATUS_DATA.structural_sources || [];
  var cosmetic = IMPACT_STATUS_DATA.skipped_cosmetic || [];
  var targets = IMPACT_STATUS_DATA.impacted_targets || [];
  var excluded = IMPACT_STATUS_DATA.excluded_historical || [];
  var feaList = IMPACT_STATUS_DATA.fea_revalidation_targets || [];
  var batchCnt = Number(IMPACT_STATUS_DATA.updated_in_batch_targets || 0);
  var ackCnt = Number(IMPACT_STATUS_DATA.acknowledged_targets || 0);

  var html = "<div style='margin-bottom:8px;'>" +
    "Sources structurantes : <strong>" + sources.length + "</strong> | " +
    "Cibles en attente : <span class='badge " + (pending > 0 ? "warning" : "healthy") + "'>" + pending + "</span> | " +
    "Co-modifiees dans le lot : <strong>" + batchCnt + "</strong> | " +
    "Acquittees : <strong>" + ackCnt + "</strong> | " +
    "Cosmetiques/exclues ignorees : <strong>" + cosmetic.length + "</strong> | " +
    "Historiques figes : <strong>" + excluded.length + "</strong>" +
    "</div>";

  if (feaList.length > 0) {
    html += "<div style='margin-bottom:10px; padding:8px 10px; border:1px solid #ef4444; border-radius:6px; background:rgba(239,68,68,0.12);'>" +
      "<span class='badge critical'>FEA_REVALIDATION_REQUIRED</span> " +
      feaList.map(function(f) {
        return "<code>" + escapeHtml(f.source_rel_path || "") + "</code> (" + escapeHtml(f.rule_label || "") + ")";
      }).join(" ; ") +
      "</div>";
  }

  if (targets.length === 0) {
    html += "<div class='muted'>Aucun document aval impacte en file depuis le dernier jalon.</div>";
  } else {
    html += "<div style='overflow:auto; max-height:320px;'><table><thead><tr>" +
      "<th>Statut</th><th>Document cible</th><th>Via sources</th><th>Regles / Mecanismes</th><th>Action</th>" +
      "</tr></thead><tbody>";
    targets.forEach(function(t) {
      var st = String(t.status || "pending");
      var badgeCls = st === "pending" ? "warning" : (st === "updated_in_batch" ? "healthy" : "muted");
      var stLabel = st === "pending" ? "EN ATTENTE" : (st === "updated_in_batch" ? "MIS A JOUR LOT" : "ACQUITTE");
      var viaHtml = (t.via_sources || []).map(function(s) {
        return "<code>" + escapeHtml(s) + "</code>";
      }).join("<br>");
      var rulesHtml = escapeHtml((t.rule_labels || []).join(" | ") || "depends_on OKF");
      var firstSrc = (t.via_sources && t.via_sources.length) ? String(t.via_sources[0]) : "";
      var actHtml = st === "pending" && firstSrc
        ? "<button data-src='" + escapeHtml(firstSrc) + "' data-tgt='" + escapeHtml(t.rel_path || "") + "' onclick='ackImpactFromBtn(this)'>Acquitter</button>"
        : "<span class='muted'>-</span>";
      html += "<tr>" +
        "<td><span class='badge " + badgeCls + "'>" + stLabel + "</span></td>" +
        "<td><code>" + escapeHtml(t.rel_path || "") + "</code></td>" +
        "<td>" + viaHtml + "</td>" +
        "<td>" + rulesHtml + "</td>" +
        "<td>" + actHtml + "</td>" +
        "</tr>";
    });
    html += "</tbody></table></div>";
  }

  if (cosmetic.length > 0 || excluded.length > 0) {
    html += "<details style='margin-top:8px;'><summary class='muted' style='cursor:pointer;'>Details filtres anti-fatigue : " +
      cosmetic.length + " cosmetique(s)/exclu(s), " + excluded.length + " historique(s) fige(s)</summary><div style='margin-top:6px; font-size:12px;'>";
    cosmetic.forEach(function(c) {
      html += "<div><span class='badge'>IGNORE</span> <code>" + escapeHtml(c.rel_path || "") + "</code> (" + escapeHtml((c.reasons || []).join(", ")) + ")</div>";
    });
    excluded.forEach(function(h) {
      html += "<div><span class='badge'>HISTORIQUE</span> <code>" + escapeHtml(h.rel_path || "") + "</code> (" + escapeHtml(h.status || "") + " / " + escapeHtml(h.reason || "") + ")</div>";
    });
    html += "</div></details>";
  }
  box.innerHTML = html;
}

async function loadImpactStatus() {
  try {
    var resp = await fetch("/api/impact/status");
    if (!resp.ok) return;
    IMPACT_STATUS_DATA = await resp.json();
    renderImpactBox();
  } catch (e) {}
}

function copyImpactBrief(btn) {
  if (!IMPACT_STATUS_DATA || !IMPACT_STATUS_DATA.brief_text) return;
  copyTextOneClick(IMPACT_STATUS_DATA.brief_text, btn);
}

function ackImpactFromBtn(btn) {
  if (!btn) return;
  var src = btn.getAttribute("data-src") || "";
  var tgt = btn.getAttribute("data-tgt") || "";
  ackImpact("pair", src, tgt, "no_impact");
}

async function ackImpact(scope, srcPath, tgtPath, reason) {
  if (scope === "all" && !confirm("Marquer le jalon Git courant comme acquitte et vider la file d'impact ?")) {
    return;
  }
  try {
    var resp = await fetch("/api/impact/ack", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        scope: scope,
        source_rel_path: srcPath || "",
        target_rel_path: tgtPath || "",
        reason: reason || "no_impact"
      })
    });
    if (!resp.ok) {
      var err = await resp.json();
      alert("Acquittement refuse : " + (err.detail || resp.status));
      return;
    }
    IMPACT_STATUS_DATA = await resp.json();
    renderImpactBox();
  } catch (e) {}
}

var CURRENT_CAD_ASSEMBLY = "torse";

function onCadAssemblyChange() {
  var sel = document.getElementById("cad-assembly-select");
  CURRENT_CAD_ASSEMBLY = sel ? (sel.value || "torse") : "torse";
  renderCadTab();
}

function renderCadTab() {
  window._CAD_DRIFT_ITEMS = [];
  var cdRoot = AUDIT_DATA.cad_drift || {};
  var asmMap = cdRoot.assemblies || {};
  var sel = document.getElementById("cad-assembly-select");
  if (sel && Object.keys(asmMap).length) {
    var prevVal = CURRENT_CAD_ASSEMBLY || sel.value || "torse";
    var opts = Object.keys(asmMap).map(function(aid) {
      var info = asmMap[aid] || {};
      var lbl = info.label || aid;
      var suffix = info.available ? "" : " (non genere)";
      return "<option value='" + escapeHtml(aid) + "'" + (aid === prevVal ? " selected" : "") + ">" + escapeHtml(lbl + suffix) + "</option>";
    }).join("");
    sel.innerHTML = opts;
    CURRENT_CAD_ASSEMBLY = asmMap[prevVal] ? prevVal : Object.keys(asmMap)[0];
    sel.value = CURRENT_CAD_ASSEMBLY;
  }
  var cd = asmMap[CURRENT_CAD_ASSEMBLY] || cdRoot;
  var kpiBox = document.getElementById("kpi-cad");
  var docsBody = document.getElementById("cad-docs-tbody");
  var bomBox = document.getElementById("cad-bom-box");
  var svgBox = document.getElementById("cad-svg-box");
  renderBitemporalBox(cdRoot.bitemporal_hierarchy || {});
  renderOkfBox();
  renderImpactBox();
  if (!kpiBox || !docsBody || !bomBox || !svgBox) return;

  if (!cd.available) {
    kpiBox.innerHTML = "<div class='card'><div class='kpi-val'>Indisponible</div><div class='kpi-lbl'>AUDIT_METROLOGIQUE absent pour " + escapeHtml(CURRENT_CAD_ASSEMBLY) + "</div></div>";
    docsBody.innerHTML = "<tr><td colspan='6' class='muted'>Aucun audit metrologique CAO trouve dans le workspace.</td></tr>";
    bomBox.innerHTML = "<span class='muted'>Donnees indisponibles.</span>";
    svgBox.innerHTML = "<span class='muted'>Donnees indisponibles.</span>";
    return;
  }

  var cs = cd.cad_summary || {};
  var bc = cd.bom_check || {};
  var sf = cd.svg_freshness || {};
  var docChecks = cd.doc_checks || [];
  var alignedCount = docChecks.filter(function(d) { return d.status === "aligned"; }).length;
  var driftCount = docChecks.filter(function(d) { return d.status === "drift"; }).length;
  var missLocal = (bc.missing_in_local_bom || []).length;
  var missGlobal = (bc.missing_in_global_bom || []).length;
  var eng = cd.cad_engine || cs.cad_engine || "fusion";
  var modelLabel = cs.display_name || cs.document_name || "-";

  kpiBox.innerHTML = [
    ["Modele CAO Reference (" + eng.toUpperCase() + ")", modelLabel + " (" + (cs.total_mass_kg || 0) + " kg)", "#38bdf8"],
    ["Instances / Refs BOM CAO", (cs.instances_count || 0) + " / " + (cs.unique_bom_count || 0), "#38bdf8"],
    ["Docs Alignes / En Derive", alignedCount + " / " + driftCount, driftCount > 0 ? "#f59e0b" : "#10b981"],
    ["McMaster CAO (Manq. Loc / Glob)", (bc.cad_refs_count || 0) + " (" + missLocal + " / " + missGlobal + ")", (missLocal + missGlobal) > 0 ? "#ef4444" : "#10b981"],
    ["SVG Anterieurs a CAO", (sf.svgs_older_than_cad_count || 0) + " / " + (sf.total_svgs || 0), (sf.svgs_older_than_cad_count || 0) > 0 ? "#f59e0b" : "#10b981"]
  ].map(function(k) {
    return "<div class='card'><div class='kpi-val' style='color:" + k[2] + "'>" + escapeHtml(k[1]) + "</div><div class='kpi-lbl'>" + escapeHtml(k[0]) + "</div></div>";
  }).join("");

  var engBadge = document.getElementById("physcad-engine-badge");
  var metaRow = document.getElementById("physcad-meta-row");
  if (engBadge && metaRow) {
    if (eng === "physcad") {
      engBadge.className = "badge healthy";
      engBadge.textContent = "Actif : PhysCAD " + (cs.physcad_version || "") + (cs.cad_rev ? (" (" + cs.cad_rev + ")") : "");
    } else {
      engBadge.className = "badge warning";
      engBadge.textContent = "Repli : Fusion 360";
    }
    var parts = [];
    if (cs.center_of_mass_mm && cs.center_of_mass_mm.length === 3) {
      parts.push("<strong>CoM</strong> (" + cs.center_of_mass_mm.map(function(x) { return Number(x).toFixed(2); }).join(" ; ") + ") mm");
    }
    if (cs.total_bodies_count) {
      parts.push("<strong>Inerties URDF</strong> " + (cs.urdf_inertia_count || 0) + " / " + cs.total_bodies_count);
    }
    if (cs.freecad_sovereign && cs.freecad_sovereign.exists) {
      parts.push("<strong>FreeCAD</strong> <code>" + escapeHtml(cs.freecad_sovereign.name) + "</code> (" + cs.freecad_sovereign.size_mb + " Mo)");
    }
    if (cs.latest_snapshot && cs.latest_snapshot.rev) {
      var ls = cs.latest_snapshot;
      parts.push("<strong>Jalon</strong> <code>" + escapeHtml(ls.rev) + "</code>" +
        (ls.restic_id_short ? (" · restic <code>" + escapeHtml(ls.restic_id_short) + "</code>") : "") +
        (ls.zip_size_mib ? (" · zip " + ls.zip_size_mib + " MiB") : ""));
    }
    metaRow.innerHTML = parts.length ? parts.join(" &nbsp;|&nbsp; ") : "Aucune metadonnee complementaire.";
  }
  pollPhyscadJobStatus();

  docsBody.innerHTML = docChecks.map(function(d) {
    var badgeCls = d.status === "aligned" ? "healthy" : (d.status === "drift" ? "warning" : "critical");
    var vers = (d.versions_found && d.versions_found.length) ? d.versions_found.join(", ") : "-";
    var issHtml = (d.issues || []).length
      ? d.issues.map(function(i) { return "<div><span class='tag'>" + escapeHtml(i.code) + "</span> " + escapeHtml(i.message) + "</div>"; }).join("")
      : "<span class='muted'>Aucune derive detectee</span>";
    var idx = _registerCadDriftItem(d.rel_path, d);
    return "<tr>" +
      "<td><span class='badge " + badgeCls + "'>" + escapeHtml(d.status) + "</span></td>" +
      "<td><code>" + escapeHtml(d.rel_path) + "</code></td>" +
      "<td>" + escapeHtml(vers) + "</td>" +
      "<td>" + (d.checked_parts || 0) + " / " + (d.drifted_parts || 0) + "</td>" +
      "<td>" + issHtml + "</td>" +
      "<td style='white-space:nowrap;'>" + _cadActionButtons(idx) + "</td>" +
      "</tr>";
  }).join("");

  var bomParts = [];
  bomParts.push("<div style='margin-bottom:8px;'><strong>BOM Locale</strong> (<code>" + escapeHtml(bc.local_bom_rel || "-") + "</code>) : " +
    (missLocal === 0 ? "<span class='badge healthy'>100 % des " + (bc.cad_refs_count || 0) + " refs presentes</span>" : "<span class='badge critical'>" + missLocal + " manquante(s)</span>") + "</div>");
  if (missLocal > 0) {
    var bomLocalIdx = _registerCadDriftItem(bc.local_bom_rel || "", { kind: "missing_in_local_bom", items: bc.missing_in_local_bom });
    bomParts.push("<div style='margin-bottom:6px;'>" + _cadActionButtons(bomLocalIdx) + "</div>");
    bomParts.push("<div style='margin-bottom:8px;'>" + bc.missing_in_local_bom.map(function(m) {
      return "<div><span class='tag'>" + escapeHtml(m.ref) + "</span> " + escapeHtml(m.component_name || "") + " (qte " + (m.quantity || 1) + ")</div>";
    }).join("") + "</div>");
  }
  bomParts.push("<div style='margin-bottom:8px;'><strong>BOM Globale</strong> (<code>" + escapeHtml(bc.global_bom_rel || "-") + "</code>) : " +
    (missGlobal === 0 ? "<span class='badge healthy'>Complete</span>" : "<span class='badge warning'>" + missGlobal + " manquante(s) en CAO->Globale</span>") + "</div>");
  if (missGlobal > 0) {
    var bomGlobIdx = _registerCadDriftItem(bc.global_bom_rel || "", { kind: "missing_in_global_bom", items: bc.missing_in_global_bom });
    bomParts.push("<div style='margin-bottom:6px;'>" + _cadActionButtons(bomGlobIdx) + "</div>");
    bomParts.push("<div>" + bc.missing_in_global_bom.map(function(m) {
      return "<div><span class='tag'>" + escapeHtml(m.ref) + "</span> " + escapeHtml(m.component_name || "") + " (qte " + (m.quantity || 1) + ")</div>";
    }).join("") + "</div>");
  }
  if ((bc.extra_in_local_bom || []).length) {
    bomParts.push("<div class='muted' style='margin-top:8px;font-size:12px;'>Refs BOM locale absentes du JSON CAO : " + escapeHtml(bc.extra_in_local_bom.join(", ")) + "</div>");
  }
  bomBox.innerHTML = bomParts.join("");

  var svgParts = [];
  var expLabel = sf.exports_dir_name || "Exports_CAO_DBot_PhysCAD";
  svgParts.push("<div style='margin-bottom:8px;'>" + escapeHtml(expLabel) + " : <strong>" + (sf.exports_available ? "Disponible" : "Non monte") + "</strong>" +
    (sf.newest_snapshot_png ? (" | Dernier PNG : <code>" + escapeHtml(sf.newest_snapshot_png) + "</code>") : "") + "</div>");
  if ((sf.stale_manifest_pngs || []).length) {
    svgParts.push("<div style='margin-bottom:8px;color:#fca5a5;'>Snapshots manifestes desynchronises : " +
      sf.stale_manifest_pngs.map(function(x) { return "<code>" + escapeHtml(x.target) + "</code> (" + escapeHtml(x.reason) + ")"; }).join(", ") + "</div>");
  } else if (sf.exports_available) {
    svgParts.push("<div style='margin-bottom:8px;color:#6ee7b7;'>Parite SHA-256 des snapshots manifestes OK.</div>");
  }
  var verDriftSvgs = sf.svgs_version_drift || [];
  if (verDriftSvgs.length) {
    svgParts.push("<div style='margin-bottom:6px;color:#fcd34d;'><strong>SVG citant une ancienne version CAO (" + (sf.svgs_version_drift_count || verDriftSvgs.length) + ") :</strong></div>");
    svgParts.push("<div style='margin-bottom:8px;'>" + verDriftSvgs.map(function(s) {
      var vers = (s.versions_found && s.versions_found.length) ? (" (" + s.versions_found.join(", ") + ")") : "";
      return "<div style='margin:2px 0;'><code>" + escapeHtml(s.file_name) + "</code> <span class='muted'>" + escapeHtml(vers) + "</span></div>";
    }).join("") + "</div>");
  }
  var olderSvgs = sf.svgs_older_than_cad || [];
  if (olderSvgs.length) {
    var svgIdx = _registerCadDriftItem("", { kind: "svgs_older_than_cad", svgs: olderSvgs });
    svgParts.push("<div style='margin-bottom:6px;'><strong>SVG anterieurs au JSON CAO (" + (sf.svgs_older_than_cad_count || olderSvgs.length) + ") :</strong> " + _cadActionButtons(svgIdx) + "</div>");
    svgParts.push(olderSvgs.map(function(s) {
      return "<div style='margin:3px 0;'><code>" + escapeHtml(s.file_name) + "</code> <span class='muted'>(-" + escapeHtml(s.lag_hours) + " h)</span></div>";
    }).join(""));
  } else {
    svgParts.push("<span class='badge healthy'>Tous les schemas SVG sont posterieurs ou egaux au JSON CAO.</span>");
  }
  svgBox.innerHTML = svgParts.join("");
}

async function loadAuditMd() {
  try {
    var resp = await fetch("/api/audit-integrity-md");
    if (!resp.ok) return;
    var data = await resp.json();
    document.getElementById("audit-md-preview").textContent = data.content || "Aucun AUDIT_INTEGRITE.md.";
  } catch (e) {}
}

function renderAuthorityBadge(status, badgeText) {
  if (!badgeText) return "";
  var cls = "healthy";
  if (status === "DERIVE_CAO" || status === "ETUDE_RECENTE_A_CONSOLIDER" || status === "SCHEMA_ANTERIEUR_CAO") cls = "warning";
  else if (status === "ETUDE_SUPPLANTEE" || status === "ARCHIVE") cls = "critical";
  return " <span class='badge " + cls + "'>" + escapeHtml(badgeText) + "</span>";
}

async function runRetrieval() {
  var q = (document.getElementById("q-input").value || "").trim();
  if (!q) return;
  var box = document.getElementById("retrieval-results");
  box.innerHTML = "<div class='card'>Calcul embedding FastEmbed + reranking BGE en cours...</div>";
  var resp = await fetch("/api/retrieval/test", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      query: q,
      top_k: Number(document.getElementById("q-topk").value || 8),
      use_reranker: document.getElementById("q-rerank").checked,
      skip_images: document.getElementById("q-skipimg").checked
    })
  });
  var data = await resp.json();
  if (!resp.ok) { box.innerHTML = "<div class='card'>Erreur : " + escapeHtml(data.detail || resp.status) + "</div>"; return; }
  box.innerHTML = (data.results || []).map(function(r, idx) {
    var secTag = r.section_key ? (" <span class='tag'>sec: " + escapeHtml(r.section_key) + "</span>") : "";
    var authBadge = renderAuthorityBadge(r.freshness_status, r.authority_badge);
    var adjTag = r.authority_score != null ? (" | Autorite=" + r.authority_score) : "";
    return "<div class='card' style='margin-bottom:10px;'>" +
      "<div><strong>#" + (idx + 1) + "</strong> <code>" + escapeHtml(r.file_path) + "</code>" + secTag + authBadge +
      " | Cosine=" + r.cosine_score +
      (r.rerank_score != null ? " | Rerank=" + r.rerank_score : "") + adjTag + "</div>" +
      "<pre style='margin-top:8px;'>" + escapeHtml(r.content) + "</pre></div>";
  }).join("") || "<div class='card'>Aucun extrait retourne.</div>";
}

async function runBenchmark() {
  var box = document.getElementById("benchmark-results");
  box.innerHTML = "<div class='card'>Evaluation de BENCHMARK_QA_DBOT_120.json en cours...</div>";
  var resp = await fetch("/api/benchmark/run", { method: "POST" });
  var data = await resp.json();
  if (!resp.ok) { box.innerHTML = "<div class='card'>Erreur : " + escapeHtml(data.detail || resp.status) + "</div>"; return; }
  var summary = "<div class='kpi-grid'>" +
    "<div class='card'><div class='kpi-val'>" + Math.round(data.recall_at_1 * 100) + " %</div><div class='kpi-lbl'>Recall@1</div></div>" +
    "<div class='card'><div class='kpi-val'>" + Math.round(data.recall_at_5 * 100) + " %</div><div class='kpi-lbl'>Recall@5</div></div>" +
    "<div class='card'><div class='kpi-val'>" + Math.round(data.recall_at_10 * 100) + " %</div><div class='kpi-lbl'>Recall@10</div></div>" +
    "<div class='card'><div class='kpi-val'>" + data.mrr + "</div><div class='kpi-lbl'>MRR</div></div>" +
    "<div class='card'><div class='kpi-val'>" + Math.round(data.numeric_token_hit_rate * 100) + " %</div><div class='kpi-lbl'>Token Cible Trouve</div></div>" +
    "</div>";
  var rows = (data.items || []).map(function(it) {
    var ok = it.matched_rank != null && it.matched_rank <= 5;
    return "<tr><td><span class='badge " + (ok ? "healthy" : "critical") + "'>" + (it.matched_rank || "MISS") + "</span></td>" +
      "<td>" + (it.token_found ? "OK" : "ABSENT") + "</td>" +
      "<td><code>" + escapeHtml(it.source_doc) + "</code></td>" +
      "<td><code>" + escapeHtml(it.numeric_token || "-") + "</code></td>" +
      "<td>" + escapeHtml(it.question) + "</td>" +
      "<td><code>" + escapeHtml(it.top_hit_file) + "</code> (" + it.top_hit_score + ")</td></tr>";
  }).join("");
  box.innerHTML = summary + "<table><thead><tr><th>Rang</th><th>Token</th><th>Source attendue</th><th>Token</th><th>Question</th><th>Top 1 remonte</th></tr></thead><tbody>" + rows + "</tbody></table>";
}

function downloadHtmlSnapshot() {
  window.open("/api/export/html", "_blank");
}

var CHAT_HISTORY = [];
var CHAT_TARGET_FILE = null;
var CHAT_ABORT = null;
var VLM_SNAPSHOTS_DATA = null;
var VLM_SNAPSHOTS_LOADED = false;
var VLM_SELECTED_SNAPSHOT = null;
var VLM_UPLOADED_B64 = null;
var ARENA_QUESTIONS = [];
var ARENA_QUESTIONS_LOADED = false;
var CAD_DIAG_LAST_TEXT = "";
var SEARXNG_RUNNING = false;

function copyTextOneClick(txt, btn) {
  if (!navigator.clipboard) return;
  navigator.clipboard.writeText(txt || "").then(function() {
    if (btn) {
      var old = btn.textContent;
      btn.textContent = "Copie OK";
      setTimeout(function() { btn.textContent = old; }, 1200);
    }
  });
}

function renderMcmasterChips(refs) {
  if (!refs || !refs.length) return "<span class='muted'>Aucune reference McMaster-Carr 9 car. detectee.</span>";
  return refs.map(function(code) {
    return "<button class='copy-chip' title='Copier uniquement " + escapeHtml(code) + " pour Fusion 360' onclick='copyTextOneClick(" + JSON.stringify(code) + ", this)'>" + escapeHtml(code) + " (Copier)</button>";
  }).join("");
}

function hasDollarOrLatexClient(txt) {
  if (!txt) return false;
  if (txt.indexOf(String.fromCharCode(36)) !== -1) return true;
  return /\\\\text\\{|\\\\approx|\\\\pm|\\\\varnothing|\\\\sqrt\\{|\\\\circ/.test(txt);
}

function formatRichAnswerHtml(rawText) {
  var txt = String(rawText || "");
  var fence = String.fromCharCode(96, 96, 96);
  var parts = txt.split(fence);
  if (parts.length === 1) return "<div style='white-space:pre-wrap;'>" + escapeHtml(txt) + "</div>";
  var out = [];
  for (var i = 0; i < parts.length; i++) {
    if (i % 2 === 0) {
      if (parts[i]) out.push("<div style='white-space:pre-wrap;'>" + escapeHtml(parts[i]) + "</div>");
    } else {
      var lines = parts[i].split("\\n");
      var lang = lines[0].trim();
      var codeBody = lines.length > 1 ? lines.slice(1).join("\\n") : parts[i];
      out.push("<div style='margin:6px 0;'><div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:3px;'>" +
        "<span class='tag'>" + escapeHtml(lang || "code") + "</span>" +
        "<button class='copy-chip' onclick='copyTextOneClick(" + JSON.stringify(codeBody) + ", this)'>Copier bloc</button></div>" +
        "<pre style='margin:0;'>" + escapeHtml(codeBody) + "</pre></div>");
    }
  }
  return out.join("");
}

async function loadEnginesStatus() {
  try {
    var resp = await fetch("/api/engines/status");
    if (!resp.ok) return;
    var st = await resp.json();
    var ol = st.ollama || {};
    var un = st.unsloth || {};
    var sx = st.searxng || {};
    var mem = st.memory || {};
    var idx = st.indexing || {};

    var olPill = document.getElementById("ollama-pill");
    if (olPill) {
      if (!ol.reachable) {
        olPill.className = "pill down";
        olPill.textContent = "Ollama : OFF";
      } else {
        var loadedNames = (ol.loaded_models || []).map(function(m) { return m.name; });
        olPill.className = (ol.total_vram_gb > 0) ? "pill warn" : "pill idle";
        olPill.textContent = loadedNames.length
          ? ("Ollama : " + loadedNames.join(", ") + " (" + ol.total_vram_gb + " Go)")
          : "Ollama : Pret (0 Go VRAM)";
      }
    }

    var unPill = document.getElementById("unsloth-pill");
    if (unPill) {
      if (!un.reachable) {
        unPill.className = "pill down";
        unPill.textContent = "Unsloth : OFF";
        unPill.title = "Unsloth Studio (:8888) non detecte";
      } else {
        var unLoaded = un.loaded_models || [];
        if (unLoaded.length) {
          unPill.className = "pill idle";
          unPill.textContent = "Unsloth : " + unLoaded.join(", ");
          unPill.title = "Unsloth Studio :8888 | Charge(s): " + unLoaded.join(", ");
        } else {
          unPill.className = "pill";
          unPill.textContent = "Unsloth : Pret (0 modele charge)";
          unPill.title = "Unsloth Studio :8888 en veille — chargement automatique actif via /api/inference/load";
        }
      }
    }

    var sxPill = document.getElementById("searxng-pill");
    var sxBtn = document.getElementById("btn-toggle-searxng");
    SEARXNG_RUNNING = Boolean(sx.reachable || sx.running_pid);
    if (sxPill) {
      if (!sx.installed) {
        sxPill.className = "pill down";
        sxPill.textContent = "SearXNG : Non installe";
      } else if (sx.reachable) {
        sxPill.className = "pill idle";
        sxPill.textContent = "SearXNG : Actif (" + (sx.rss_mb || 0) + " Mo)";
      } else {
        sxPill.className = "pill";
        sxPill.textContent = "SearXNG : OFF (0 Mo)";
      }
    }
    if (sxBtn) {
      sxBtn.disabled = !sx.installed;
      sxBtn.textContent = SEARXNG_RUNNING ? "Arreter SearXNG" : "Demarrer SearXNG";
    }

    var pc = st.physcad || {};
    var pcPill = document.getElementById("physcad-pill");
    if (pcPill) {
      if (pc.reachable) {
        var pcDoc = pc.active_doc || ("v" + (pc.app_version || "?"));
        if (pc.dirty) {
          pcPill.className = "pill warn";
          pcPill.textContent = "PhysCAD : " + pcDoc + " (non sauvegarde)";
        } else {
          pcPill.className = "pill idle";
          pcPill.textContent = "PhysCAD : " + pcDoc + " (propre)";
        }
        pcPill.title = "PhysCAD MCP " + (pc.url || ":47173") + " | v" + (pc.app_version || "?") + " | " + (pc.tabs_count || 0) + " onglet(s)";
      } else {
        pcPill.className = "pill";
        pcPill.textContent = "PhysCAD : OFF (:47173)";
        pcPill.title = "PhysCAD MCP non joignable (" + (pc.error || "hors ligne") + ")";
      }
    }

    var ramPill = document.getElementById("ram-pill");
    if (ramPill) {
      if (mem.available) {
        ramPill.className = mem.percent_used >= 85 ? "pill warn" : "pill";
        ramPill.textContent = "RAM : " + mem.used_gb + " / " + mem.total_gb + " Go (" + mem.percent_used + " %)";
      } else {
        ramPill.className = "pill";
        ramPill.textContent = "RAM : N/A";
      }
    }

    var warnBanner = document.getElementById("ram-guard-banner");
    var warnTxt = document.getElementById("ram-guard-text");
    if (warnBanner && warnTxt) {
      var reasons = st.warning_reasons || [];
      if (reasons.length) {
        warnBanner.classList.add("show");
        warnTxt.textContent = reasons.join(" | ");
      } else {
        warnBanner.classList.remove("show");
      }
    }

    var locked = Boolean(idx.lock_active);
    ["btn-unload-ollama", "btn-chat-send", "btn-vlm-analyze", "btn-run-arena", "btn-merge-apply"].forEach(function(id) {
      var el = document.getElementById(id);
      if (el) el.disabled = locked;
    });
  } catch (e) {}
}

async function toggleSearxng() {
  var btn = document.getElementById("btn-toggle-searxng");
  if (btn) {
    btn.disabled = true;
    btn.textContent = SEARXNG_RUNNING ? "Arret..." : "Demarrage...";
  }
  try {
    var endpoint = SEARXNG_RUNNING ? "/api/engines/searxng/stop" : "/api/engines/searxng/start";
    var resp = await fetch(endpoint, { method: "POST" });
    if (!resp.ok) {
      var err = await resp.json();
      alert("Action SearXNG echouee : " + (err.detail || resp.status));
    }
  } finally {
    await loadEnginesStatus();
  }
}

async function unloadOllamaVram() {
  var btn = document.getElementById("btn-unload-ollama");
  if (btn) btn.disabled = true;
  try {
    var resp = await fetch("/api/engines/ollama/unload", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({})
    });
    if (!resp.ok) {
      var err = await resp.json();
      alert("Dechargement bloque : " + (err.detail || resp.status));
    }
  } finally {
    await loadEnginesStatus();
  }
}

function openFileInChat(relPath) {
  CHAT_TARGET_FILE = relPath;
  var modeSel = document.getElementById("chat-context-mode");
  if (modeSel) modeSel.value = "file";
  var badge = document.getElementById("chat-target-badge");
  var clr = document.getElementById("btn-clear-target-file");
  if (badge) { badge.style.display = "inline-block"; badge.textContent = "Fichier: " + relPath; }
  if (clr) clr.style.display = "inline-block";
  switchTab("chat", document.querySelector("nav.tabs button[data-tab='chat']"));
  var inp = document.getElementById("chat-input");
  if (inp) inp.focus();
}

function clearChatTargetFile() {
  CHAT_TARGET_FILE = null;
  var modeSel = document.getElementById("chat-context-mode");
  if (modeSel && modeSel.value === "file") modeSel.value = "hybrid";
  var badge = document.getElementById("chat-target-badge");
  var clr = document.getElementById("btn-clear-target-file");
  if (badge) badge.style.display = "none";
  if (clr) clr.style.display = "none";
}

function resetChatSession() {
  CHAT_HISTORY = [];
  var box = document.getElementById("chat-messages");
  if (box) box.innerHTML = "";
  var mc = document.getElementById("chat-mcmaster-box");
  if (mc) mc.innerHTML = "<span class='muted'>Session reinitialisee.</span>";
}

function setChatPrompt(txt) {
  var inp = document.getElementById("chat-input");
  if (inp) { inp.value = txt; inp.focus(); }
}

function setOkfChatPrompt(txt) {
  var sel = document.getElementById("chat-context-mode");
  if (sel) sel.value = "okf";
  setChatPrompt(txt);
}

function stopChatStream() {
  if (CHAT_ABORT) CHAT_ABORT.abort();
}

async function sendChatMessage() {
  var inp = document.getElementById("chat-input");
  var query = (inp && inp.value || "").trim();
  if (!query) return;
  var profile = document.getElementById("chat-profile").value;
  var ctxMode = document.getElementById("chat-context-mode").value;
  if (ctxMode === "file" && !CHAT_TARGET_FILE) {
    alert("Selectionnez un fichier via Discuter dans la matrice, ou passez en mode Hybride.");
    return;
  }
  var thinking = document.getElementById("chat-thinking").checked;

  var logBox = document.getElementById("chat-messages");
  var userBubble = document.createElement("div");
  userBubble.className = "chat-msg user";
  userBubble.textContent = query;
  logBox.appendChild(userBubble);
  inp.value = "";

  var asstBubble = document.createElement("div");
  asstBubble.className = "chat-msg assistant";
  asstBubble.innerHTML = "<div class='chat-meta'><span class='tag'>" + escapeHtml(profile) + "</span> <span class='tag'>" + escapeHtml(ctxMode) + "</span> <span class='chat-stat muted'>Connexion...</span></div>" +
    "<details class='chat-think' style='display:none;'><summary>Raisonnement (thinking)</summary><pre class='think-pre' style='margin-top:6px;'></pre></details>" +
    "<div class='answer-body'></div><div class='chip-row answer-chips'></div>";
  logBox.appendChild(asstBubble);
  logBox.scrollTop = logBox.scrollHeight;

  var statEl = asstBubble.querySelector(".chat-stat");
  var thinkDet = asstBubble.querySelector(".chat-think");
  var thinkPre = asstBubble.querySelector(".think-pre");
  var ansBody = asstBubble.querySelector(".answer-body");
  var chipsEl = asstBubble.querySelector(".answer-chips");

  var sendBtn = document.getElementById("btn-chat-send");
  var stopBtn = document.getElementById("btn-chat-stop");
  sendBtn.disabled = true;
  stopBtn.disabled = false;
  CHAT_ABORT = new AbortController();

  var accAnswer = "";
  var accThink = "";
  try {
    var resp = await fetch("/api/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      signal: CHAT_ABORT.signal,
      body: JSON.stringify({
        query: query,
        profile: profile,
        context_mode: ctxMode,
        target_rel_path: CHAT_TARGET_FILE,
        thinking: thinking,
        use_web: Boolean(document.getElementById("chat-use-web") && document.getElementById("chat-use-web").checked),
        web_categories: (document.getElementById("chat-web-cat") && document.getElementById("chat-web-cat").value) || "general",
        web_fetch_pages: Boolean(document.getElementById("chat-web-fetch") && document.getElementById("chat-web-fetch").checked),
        history: CHAT_HISTORY.slice(-8)
      })
    });
    if (!resp.ok) {
      var errObj = await resp.json();
      throw new Error(errObj.detail || ("HTTP " + resp.status));
    }
    var reader = resp.body.getReader();
    var decoder = new TextDecoder("utf-8");
    var buf = "";
    while (true) {
      var rd = await reader.read();
      if (rd.done) break;
      buf += decoder.decode(rd.value, { stream: true }).replace(/\\r/g, "");
      var frames = buf.split("\\n\\n");
      buf = frames.pop() || "";
      frames.forEach(function(frame) {
        var evName = "message";
        var dataStr = "";
        frame.split("\\n").forEach(function(ln) {
          if (ln.indexOf("event:") === 0) evName = ln.slice(6).trim();
          else if (ln.indexOf("data:") === 0) dataStr += ln.slice(5).trim();
        });
        if (!dataStr) return;
        var ev = JSON.parse(dataStr);
        if (evName === "context") {
          var srcBox = document.getElementById("chat-sources-box");
          var srcs = ev.sources || [];
          var webSrcs = ev.web_sources || [];
          var gEnts = ev.graph_entities || [];
          var gChips = gEnts.length
            ? ("<div class='chip-row' style='margin:4px 0 8px 0;'><span class='muted'>Blast Radius :</span>" +
               gEnts.map(function(gn) {
                 return "<button class='copy-chip' onclick='openEntityBlastRadius(" + JSON.stringify(gn) + ")'>" + escapeHtml(gn) + "</button>";
               }).join("") + "</div>")
            : "";
          var gSum = ev.graph_summary ? ("<div style='margin-bottom:8px;'><strong>Sous-graphe LightRAG</strong>" + gChips + "<pre>" + escapeHtml(ev.graph_summary) + "</pre></div>") : "";
          var sHtml = srcs.map(function(s) {
            var authHtml = renderAuthorityBadge(s.freshness_status, s.authority_badge);
            return "<div style='border:1px solid #273654;border-radius:8px;padding:8px;margin-bottom:8px;'>" +
              "<div><a href='#' style='color:#38bdf8;font-weight:700;' onclick='inspectFile(" + JSON.stringify(s.rel_path) + ");return false;'>" + escapeHtml(s.rel_path) + "</a> " +
              "<span class='tag'>score=" + escapeHtml(s.score) + "</span>" + authHtml + "</div>" +
              "<div class='muted' style='font-size:11.5px;margin-top:4px;'>" + escapeHtml(s.snippet) + "</div></div>";
          }).join("");
          var wHtml = "";
          if (ev.web_error) {
            wHtml += "<div style='border:1px solid #f59e0b;border-radius:8px;padding:8px;margin-bottom:8px;color:#fde68a;'>SearXNG indisponible : " + escapeHtml(ev.web_error) + "</div>";
          }
          if (webSrcs.length) {
            wHtml += "<div style='margin:8px 0 6px 0;'><strong>Sources Web SearXNG (" + webSrcs.length + ")</strong></div>" +
              webSrcs.map(function(w) {
                var safeHref = (w.url && (w.url.indexOf("http://") === 0 || w.url.indexOf("https://") === 0)) ? w.url : "#";
                return "<div style='border:1px solid #0e7490;border-radius:8px;padding:8px;margin-bottom:8px;background:#0a1929;'>" +
                  "<div><a href='" + escapeHtml(safeHref) + "' target='_blank' rel='noopener noreferrer' style='color:#22d3ee;font-weight:700;'>" + escapeHtml(w.title || safeHref) + "</a> " +
                  "<span class='tag'>" + escapeHtml(w.engine || "web") + "</span></div>" +
                  "<div class='muted' style='font-size:11px;word-break:break-all;'>" + escapeHtml(w.url || "") + "</div>" +
                  "<div class='muted' style='font-size:11.5px;margin-top:4px;'>" + escapeHtml(w.snippet || "") + "</div></div>";
              }).join("");
          }
          srcBox.innerHTML = gSum + sHtml + wHtml || "<span class='muted'>Mode sans retrieval RAG ni Web (0 sources).</span>";
        } else if (evName === "thinking") {
          accThink += (ev.delta || "");
          thinkDet.style.display = "block";
          thinkPre.textContent = accThink;
        } else if (evName === "token") {
          accAnswer += (ev.delta || "");
          statEl.textContent = "Streaming...";
          ansBody.textContent = accAnswer;
          logBox.scrollTop = logBox.scrollHeight;
        } else if (evName === "done") {
          accAnswer = ev.answer || accAnswer;
          ansBody.innerHTML = formatRichAnswerHtml(accAnswer);
          var m = ev.metrics || {};
          var latexFlag = ev.has_dollar_or_latex ? "<span class='badge warning'>Attention LaTeX/Dollar</span>" : "<span class='badge healthy'>Zero-Dollar OK</span>";
          statEl.innerHTML = "TTFT " + m.ttft_s + " s | " + m.tok_per_s + " tok/s | " + m.total_s + " s " + latexFlag;
          var mcRefs = ev.mcmaster_refs || [];
          document.getElementById("chat-mcmaster-box").innerHTML = renderMcmasterChips(mcRefs);
          chipsEl.innerHTML = "<button class='copy-chip' onclick='copyTextOneClick(" + JSON.stringify(accAnswer) + ", this)'>Copier reponse</button> " + (mcRefs.length ? renderMcmasterChips(mcRefs) : "");
          CHAT_HISTORY.push({ role: "user", content: query });
          CHAT_HISTORY.push({ role: "assistant", content: accAnswer });
        } else if (evName === "error") {
          statEl.innerHTML = "<span class='badge critical'>Erreur</span>";
          ansBody.textContent = ev.message || "Erreur moteur LLM";
        }
      });
    }
  } catch (err) {
    if (err.name === "AbortError") {
      statEl.textContent = "Interrompu par utilisateur";
    } else {
      statEl.innerHTML = "<span class='badge critical'>Erreur</span>";
      ansBody.textContent = err.message || String(err);
    }
  } finally {
    sendBtn.disabled = false;
    stopBtn.disabled = true;
    CHAT_ABORT = null;
    loadEnginesStatus();
  }
}

async function loadSnapshots() {
  var box = document.getElementById("vlm-snap-list");
  if (!box) return;
  try {
    var resp = await fetch("/api/vlm/snapshots");
    if (!resp.ok) return;
    VLM_SNAPSHOTS_DATA = await resp.json();
    VLM_SNAPSHOTS_LOADED = true;
    renderSnapshotList();
  } catch (e) {}
}

function renderSnapshotList() {
  var box = document.getElementById("vlm-snap-list");
  if (!box || !VLM_SNAPSHOTS_DATA) return;
  if (!VLM_SNAPSHOTS_DATA.available) {
    box.innerHTML = "<div class='muted' style='padding:10px;'>Dossier Visual_Snapshots non monte : " + escapeHtml(VLM_SNAPSHOTS_DATA.root) + "</div>";
    return;
  }
  var srcFilterEl = document.getElementById("vlm-source");
  var srcFlt = srcFilterEl ? srcFilterEl.value : "ALL";
  var grp = document.getElementById("vlm-group").value;
  var flt = (document.getElementById("vlm-filter").value || "").toLowerCase();
  var groups = VLM_SNAPSHOTS_DATA.groups || {};
  var list = [];
  Object.keys(groups).forEach(function(k) {
    if (grp !== "ALL" && k !== grp) return;
    (groups[k] || []).forEach(function(item) {
      if (srcFlt !== "ALL" && item.source !== srcFlt) return;
      list.push(item);
    });
  });
  if (flt) list = list.filter(function(it) { return it.rel_path.toLowerCase().indexOf(flt) !== -1; });
  if (!list.length) {
    box.innerHTML = "<div class='muted' style='padding:10px;'>Aucun snapshot correspondant.</div>";
    return;
  }
  box.innerHTML = list.slice(0, 200).map(function(it) {
    var cls = VLM_SELECTED_SNAPSHOT === it.rel_path ? "snap-item active" : "snap-item";
    var srcTag = it.source === "fusion_archive"
      ? " <span class='badge warning'>Archive Fusion</span>"
      : (it.source === "physcad" ? " <span class='badge healthy'>PhysCAD</span>" : "");
    return "<div class='" + cls + "' onclick='selectSnapshot(" + JSON.stringify(it.rel_path) + ")'>" +
      "<span><code>" + escapeHtml(it.rel_path) + "</code>" + srcTag + "</span>" +
      "<span class='muted'>" + it.size_kb + " Ko</span></div>";
  }).join("");
}

function selectSnapshot(relPath) {
  VLM_SELECTED_SNAPSHOT = relPath;
  VLM_UPLOADED_B64 = null;
  renderSnapshotList();
  var img = document.getElementById("vlm-preview-img");
  var lbl = document.getElementById("vlm-selected-label");
  lbl.textContent = "Snapshot : " + relPath;
  img.src = "/api/vlm/snapshot-image?rel_path=" + encodeURIComponent(relPath);
  img.style.display = "inline-block";
}

function handleVlmFileInput(files) {
  if (!files || !files.length) return;
  var f = files[0];
  var reader = new FileReader();
  reader.onload = function(ev) {
    VLM_SELECTED_SNAPSHOT = null;
    VLM_UPLOADED_B64 = String(ev.target.result || "");
    renderSnapshotList();
    var img = document.getElementById("vlm-preview-img");
    var lbl = document.getElementById("vlm-selected-label");
    lbl.textContent = "Image importee : " + f.name;
    img.src = VLM_UPLOADED_B64;
    img.style.display = "inline-block";
  };
  reader.readAsDataURL(f);
}

function setVlmPrompt(txt) {
  var el = document.getElementById("vlm-prompt");
  if (el) { el.value = txt; el.focus(); }
}

async function capturePhyscadLive() {
  var btn = document.getElementById("btn-vlm-physcad-live");
  var lbl = document.getElementById("vlm-selected-label");
  var img = document.getElementById("vlm-preview-img");
  if (btn) btn.disabled = true;
  if (lbl) lbl.textContent = "Capture 3D live depuis PhysCAD MCP (:47173)...";
  try {
    var resp = await fetch("/api/vlm/physcad-capture", { method: "POST" });
    var data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || ("HTTP " + resp.status));
    VLM_SELECTED_SNAPSHOT = null;
    VLM_UPLOADED_B64 = String(data.data_uri || ("data:image/png;base64," + data.image_b64));
    renderSnapshotList();
    if (lbl) lbl.textContent = data.label || "Capture live PhysCAD";
    if (img) {
      img.src = VLM_UPLOADED_B64;
      img.style.display = "inline-block";
    }
  } catch (err) {
    if (lbl) lbl.textContent = "Echec capture PhysCAD : " + (err.message || err);
  } finally {
    if (btn) btn.disabled = false;
  }
}

var PHYSCAD_JOB_TIMER = null;

async function pollPhyscadJobStatus() {
  var box = document.getElementById("physcad-job-box");
  if (!box) return;
  try {
    var resp = await fetch("/api/cad/physcad/job-status");
    if (!resp.ok) return;
    var st = await resp.json();
    if (!st.action && !st.running) return;
    box.style.display = "block";
    var header = "[" + (st.running ? "EN COURS" : (st.returncode === 0 ? "OK" : "ERREUR")) + "] " +
      (st.action || "") + (st.started_at ? (" | debut " + st.started_at) : "") +
      (st.finished_at ? (" | fin " + st.finished_at) : "") +
      (st.returncode !== null && st.returncode !== undefined ? (" | rc=" + st.returncode) : "");
    box.textContent = header + "\\n" + (st.log_tail || []).join("\\n");
    var btns = ["btn-physcad-audit", "btn-physcad-export", "btn-physcad-snapshot"];
    btns.forEach(function(id) {
      var b = document.getElementById(id);
      if (b) b.disabled = Boolean(st.running);
    });
    if (st.running) {
      if (!PHYSCAD_JOB_TIMER) {
        PHYSCAD_JOB_TIMER = setTimeout(function() {
          PHYSCAD_JOB_TIMER = null;
          pollPhyscadJobStatus();
        }, 2500);
      }
    } else if (st.just_finished) {
      loadAudit(true);
    }
  } catch (e) {}
}

async function runPhyscadAction(action) {
  var payload = { action: action, sub: CURRENT_CAD_ASSEMBLY || "torse", rev: "", note: "" };
  if (action === "snapshot") {
    payload.rev = (document.getElementById("physcad-rev-input").value || "").trim();
    payload.note = (document.getElementById("physcad-note-input").value || "").trim();
    if (!payload.rev) { alert("Renseignez un numero de revision (ex: v58 ou v1)."); return; }
  }
  var box = document.getElementById("physcad-job-box");
  if (box) { box.style.display = "block"; box.textContent = "Lancement de " + action + "..."; }
  try {
    var resp = await fetch("/api/cad/physcad/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    var data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || ("HTTP " + resp.status));
    pollPhyscadJobStatus();
  } catch (err) {
    if (box) box.textContent = "Erreur : " + (err.message || err);
  }
}

async function runVlmAnalysis() {
  var prompt = (document.getElementById("vlm-prompt").value || "").trim();
  if (!prompt) { alert("Saisissez une question pour l'analyse image."); return; }
  if (!VLM_SELECTED_SNAPSHOT && !VLM_UPLOADED_B64) { alert("Selectionnez un snapshot ou importez une image."); return; }
  var out = document.getElementById("vlm-result");
  var btn = document.getElementById("btn-vlm-analyze");
  btn.disabled = true;
  out.innerHTML = "<div class='card'>Analyse multimodale VLM en cours...</div>";
  try {
    var resp = await fetch("/api/vlm/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        prompt: prompt,
        profile: document.getElementById("vlm-profile").value,
        snapshot_rel_path: VLM_SELECTED_SNAPSHOT,
        image_b64: VLM_UPLOADED_B64,
        include_cad_context: document.getElementById("vlm-include-cad").checked,
        thinking: document.getElementById("vlm-thinking").checked
      })
    });
    var data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || ("HTTP " + resp.status));
    var m = data.metrics || {};
    var thinkHtml = data.thinking ? ("<details class='chat-think'><summary>Raisonnement VLM</summary><pre>" + escapeHtml(data.thinking) + "</pre></details>") : "";
    var srcsHtml = (data.sources || []).map(function(s) {
      return "<span class='tag'><a href='#' style='color:#38bdf8;' onclick='inspectFile(" + JSON.stringify(s.rel_path) + ");return false;'>" + escapeHtml(s.rel_path) + "</a></span>";
    }).join(" ");
    out.innerHTML = "<div class='card'>" +
      "<div class='chat-meta'><strong>" + escapeHtml(data.model) + "</strong> | TTFT " + m.ttft_s + " s | " + m.tok_per_s + " tok/s | " + m.total_s + " s " +
      (data.has_dollar_or_latex ? "<span class='badge warning'>LaTeX detecte</span>" : "<span class='badge healthy'>Zero-Dollar OK</span>") + "</div>" +
      thinkHtml +
      formatRichAnswerHtml(data.answer) +
      "<div class='chip-row'><button class='copy-chip' onclick='copyTextOneClick(" + JSON.stringify(data.answer) + ", this)'>Copier analyse</button>" + renderMcmasterChips(data.mcmaster_refs) + "</div>" +
      (srcsHtml ? ("<div style='margin-top:8px;'>Sources RAG : " + srcsHtml + "</div>") : "") +
      "</div>";
  } catch (err) {
    out.innerHTML = "<div class='card'><span class='badge critical'>Erreur VLM</span> " + escapeHtml(err.message || err) + "</div>";
  } finally {
    btn.disabled = false;
    loadEnginesStatus();
  }
}

function toggleCadDiagModal(show) {
  var m = document.getElementById("cad-diag-modal");
  if (m) m.className = show ? "modal-backdrop show" : "modal-backdrop";
}

function copyCadDiagText() {
  copyTextOneClick(CAD_DIAG_LAST_TEXT, document.getElementById("btn-copy-cad-diag"));
}

async function runCadDiagnose(idx, mode, profile) {
  var entry = (window._CAD_DRIFT_ITEMS || [])[idx];
  if (!entry) return;
  document.getElementById("cad-diag-title").textContent = (mode === "diff" ? "Proposition Diff Read-Only (" + profile + ")" : "Diagnostic Derive CAO (" + profile + ")") + (entry.rel_path ? (" — " + entry.rel_path) : "");
  document.getElementById("cad-diag-meta").textContent = "Generation en cours (strictement lecture seule, aucune modification disque)...";
  document.getElementById("cad-diag-chips").innerHTML = "";
  document.getElementById("cad-diag-body").textContent = "Patientez...";
  CAD_DIAG_LAST_TEXT = "";
  toggleCadDiagModal(true);
  try {
    var resp = await fetch("/api/cad/diagnose", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        mode: mode,
        profile: profile,
        rel_path: entry.rel_path,
        drift_item: entry.drift_item
      })
    });
    var data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || ("HTTP " + resp.status));
    var m = data.metrics || {};
    CAD_DIAG_LAST_TEXT = data.answer || "";
    document.getElementById("cad-diag-meta").textContent = "Modele : " + data.model + " | TTFT " + m.ttft_s + " s | " + m.tok_per_s + " tok/s | Zero modification disque";
    document.getElementById("cad-diag-chips").innerHTML = renderMcmasterChips(data.mcmaster_refs || []);
    document.getElementById("cad-diag-body").textContent = CAD_DIAG_LAST_TEXT;
  } catch (err) {
    document.getElementById("cad-diag-meta").textContent = "Echec";
    document.getElementById("cad-diag-body").textContent = err.message || String(err);
  } finally {
    loadEnginesStatus();
  }
}

async function sendToAntigravity(scope, relPaths) {
  document.getElementById("cad-diag-title").textContent = "Envoi vers Antigravity (" + scope + ")";
  document.getElementById("cad-diag-meta").textContent = "Preparation de l'ordre de mission avec dependances CAO/BOM...";
  document.getElementById("cad-diag-chips").innerHTML = "";
  document.getElementById("cad-diag-body").textContent = "Patientez...";
  CAD_DIAG_LAST_TEXT = "";
  toggleCadDiagModal(true);
  try {
    var resp = await fetch("/api/antigravity/dispatch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        scope: scope || "manual_all",
        rel_paths: Array.isArray(relPaths) ? relPaths : [],
        launch: true,
        model: "pro"
      })
    });
    var data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || ("HTTP " + resp.status));
    CAD_DIAG_LAST_TEXT = data.prompt || "";
    if (data.mode === "noop" || !CAD_DIAG_LAST_TEXT) {
      document.getElementById("cad-diag-meta").textContent = data.message || "Aucune anomalie a envoyer.";
      document.getElementById("cad-diag-body").textContent = data.message || "Aucune cible detectee.";
      return;
    }
    var copyNote = "";
    if (!data.dispatched && navigator.clipboard && navigator.clipboard.writeText) {
      try {
        await navigator.clipboard.writeText(CAD_DIAG_LAST_TEXT);
        copyNote = " — Copie dans le presse-papiers (faites Cmd+V dans Antigravity).";
      } catch (e) {
        copyNote = " — Cliquez sur 'Copier le texte / prompt' ci-dessus puis Cmd+V dans Antigravity.";
      }
    }
    if (data.dispatched) {
      document.getElementById("cad-diag-meta").innerHTML =
        "<span class='badge healthy'>Conversation lancee</span> ID : <code>" + escapeHtml(data.conversation_id || "-") + "</code> | " +
        (data.targets || []).length + " fichier(s) | " + (data.alerts_count || 0) + " alerte(s)";
    } else {
      document.getElementById("cad-diag-meta").innerHTML =
        "<span class='badge warning'>Mode Repli Presse-papiers</span> " +
        escapeHtml((data.message || "") + copyNote) + " (" + (data.targets || []).length + " fichier(s))";
    }
    document.getElementById("cad-diag-body").textContent = CAD_DIAG_LAST_TEXT;
  } catch (err) {
    document.getElementById("cad-diag-meta").textContent = "Echec";
    document.getElementById("cad-diag-body").textContent = err.message || String(err);
  }
}

function sendSelectedToAntigravity() {
  var list = Array.from(SELECTED_RELS || []);
  if (!list.length) {
    alert("Cochez au moins un fichier dans la matrice pour l'envoyer a Antigravity.");
    return;
  }
  sendToAntigravity("selected", list);
}

function sendCadItemToAntigravity(idx) {
  var entry = (window._CAD_DRIFT_ITEMS || [])[idx];
  if (!entry) return;
  var item = entry.drift_item || {};
  if (item.kind === "svgs_older_than_cad" && Array.isArray(item.svgs) && item.svgs.length) {
    var svgPaths = item.svgs.map(function(s) { return s.rel_path; }).filter(Boolean);
    if (svgPaths.length) {
      sendToAntigravity("selected", svgPaths);
      return;
    }
  }
  if (entry.rel_path) {
    sendToAntigravity("single", [entry.rel_path]);
  } else {
    sendToAntigravity("cad_all", []);
  }
}

async function loadArenaQuestions() {
  var sel = document.getElementById("arena-q-select");
  if (!sel) return;
  try {
    var resp = await fetch("/api/arena/questions");
    if (!resp.ok) return;
    var data = await resp.json();
    ARENA_QUESTIONS = data.items || [];
    ARENA_QUESTIONS_LOADED = true;
    sel.innerHTML = "<option value=''>-- Charger une question depuis BENCHMARK_QA_DBOT_120.json (" + ARENA_QUESTIONS.length + ") --</option>" +
      ARENA_QUESTIONS.map(function(it, i) {
        return "<option value='" + i + "'>[" + escapeHtml(it.id) + "] " + escapeHtml(it.question.slice(0, 95)) + "</option>";
      }).join("");
  } catch (e) {}
}

function onSelectArenaQuestion() {
  var sel = document.getElementById("arena-q-select");
  var idx = sel && sel.value !== "" ? Number(sel.value) : -1;
  if (idx < 0 || !ARENA_QUESTIONS[idx]) return;
  var it = ARENA_QUESTIONS[idx];
  document.getElementById("arena-question").value = it.question || "";
  document.getElementById("arena-token").value = it.numeric_token || "";
}

function toggleCustomArenaFields() {
  var isCust = document.getElementById("arena-t2").value === "custom_openai";
  document.getElementById("arena-custom-url").style.display = isCust ? "inline-block" : "none";
  document.getElementById("arena-custom-model").style.display = isCust ? "inline-block" : "none";
}

async function runArena() {
  var q = (document.getElementById("arena-question").value || "").trim();
  if (!q) { alert("Saisissez une question pour lancer l'Arena."); return; }
  var t1 = document.getElementById("arena-t1").value;
  var t2 = document.getElementById("arena-t2").value;
  var target2 = { profile: t2 };
  if (t2 === "custom_openai") {
    target2.custom_url = document.getElementById("arena-custom-url").value.trim();
    target2.custom_model = document.getElementById("arena-custom-model").value.trim();
  }
  var out = document.getElementById("arena-results");
  var btn = document.getElementById("btn-run-arena");
  btn.disabled = true;
  out.innerHTML = "<div class='card'>Execution sequentielle en cours (A puis B)...</div>";
  try {
    var resp = await fetch("/api/arena/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question: q,
        targets: [{ profile: t1 }, target2],
        use_rag: document.getElementById("arena-rag").checked,
        use_web: Boolean(document.getElementById("arena-web") && document.getElementById("arena-web").checked),
        context_mode: document.getElementById("arena-rag-mode").value,
        unload_ollama_between: document.getElementById("arena-unload-between").checked,
        expected_token: document.getElementById("arena-token").value.trim() || null
      })
    });
    var data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || ("HTTP " + resp.status));
    var rows = (data.results || []).map(function(r) {
      var m = r.metrics || {};
      var tokCell = r.token_matched == null ? "-" : (r.token_matched ? "<span class='badge healthy'>OK</span>" : "<span class='badge critical'>ABSENT</span>");
      var lxCell = r.has_dollar_or_latex ? "<span class='badge warning'>LaTeX/Dollar</span>" : "<span class='badge healthy'>OK</span>";
      return "<tr><td><strong>" + escapeHtml(r.label) + "</strong></td>" +
        "<td><span class='badge " + (r.status === "ok" ? "healthy" : "critical") + "'>" + escapeHtml(r.status) + "</span></td>" +
        "<td>" + (m.ttft_s != null ? m.ttft_s + " s" : "-") + "</td>" +
        "<td>" + (m.tok_per_s || 0) + " tok/s</td>" +
        "<td>" + (m.total_s || 0) + " s</td>" +
        "<td>" + (r.ram_used_gb != null ? r.ram_used_gb + " Go" : "-") + "</td>" +
        "<td>" + tokCell + "</td><td>" + lxCell + "</td></tr>";
    }).join("");
    var cards = (data.results || []).map(function(r) {
      return "<div class='card'>" +
        "<div class='chat-meta'><strong>" + escapeHtml(r.label) + "</strong> | " + (r.metrics.tok_per_s || 0) + " tok/s</div>" +
        (r.error ? ("<div style='color:#fca5a5;'>" + escapeHtml(r.error) + "</div>") : formatRichAnswerHtml(r.answer)) +
        "<div class='chip-row'><button class='copy-chip' onclick='copyTextOneClick(" + JSON.stringify(r.answer || "") + ", this)'>Copier</button>" + renderMcmasterChips(r.mcmaster_refs || []) + "</div></div>";
    }).join("");
    out.innerHTML = "<table><thead><tr><th>Cible</th><th>Statut</th><th>TTFT</th><th>Debit</th><th>Duree</th><th>RAM Mac</th><th>Token Cible</th><th>Zero-Dollar</th></tr></thead><tbody>" + rows + "</tbody></table>" +
      "<div class='arena-cols'>" + cards + "</div>";
  } catch (err) {
    out.innerHTML = "<div class='card'><span class='badge critical'>Erreur Arena</span> " + escapeHtml(err.message || err) + "</div>";
  } finally {
    btn.disabled = false;
    loadEnginesStatus();
  }
}

(function initVlmDropZone() {
  var dz = document.getElementById("vlm-drop-zone");
  if (!dz) return;
  dz.addEventListener("dragover", function(e) { e.preventDefault(); dz.classList.add("dragover"); });
  dz.addEventListener("dragleave", function() { dz.classList.remove("dragover"); });
  dz.addEventListener("drop", function(e) {
    e.preventDefault();
    dz.classList.remove("dragover");
    if (e.dataTransfer && e.dataTransfer.files) handleVlmFileInput(e.dataTransfer.files);
  });
})();

/* === Graph Studio Interactive Canvas (Blast Radius, Path, Duplicates, Macro) === */
var GS_INIT = false;
var GS_MODE = "blast";
var GS_NODES = [];
var GS_EDGES = [];
var GS_NODE_MAP = {};
var GS_SELECTED_NODE = null;
var GS_SELECTED_EDGE = null;
var GS_HOVER_NODE = null;
var GS_CAM = { x: 0, y: 0, zoom: 1.0 };
var GS_DRAG = null;
var GS_AC_TIMERS = {};
var GS_DUPLICATES_CACHE = [];

function ensureGraphStudioInit() {
  initGraphCanvasEvents();
  if (!GS_INIT) {
    GS_INIT = true;
    var inp = document.getElementById("gs-blast-entity");
    if (inp && !inp.value.trim()) inp.value = "RS-04";
    runBlastRadius();
  } else {
    drawGraphCanvas();
  }
}

function setGraphStudioMode(mode) {
  GS_MODE = mode;
  ["blast", "path", "dups", "macro"].forEach(function(m) {
    var b = document.getElementById("gs-mode-" + m);
    var c = document.getElementById("gs-ctrl-" + m);
    if (b) b.classList.toggle("active", m === mode);
    if (c) c.style.display = (m === mode) ? "block" : "none";
  });
  var dp = document.getElementById("gs-dup-panel");
  if (dp) dp.style.display = (mode === "dups") ? "block" : "none";
  if (mode === "macro") loadMacroGraph();
  if (mode === "dups") {
    loadAliasesRegistry();
    if (!GS_DUPLICATES_CACHE.length) scanDuplicates();
  }
}

function hideGraphAc(listId) {
  var el = document.getElementById(listId);
  if (el) el.style.display = "none";
}

function onGraphAutocomplete(inputId, listId) {
  clearTimeout(GS_AC_TIMERS[inputId]);
  GS_AC_TIMERS[inputId] = setTimeout(async function() {
    var inp = document.getElementById(inputId);
    var box = document.getElementById(listId);
    if (!inp || !box) return;
    var q = (inp.value || "").trim();
    if (q.length < 1) { box.style.display = "none"; return; }
    try {
      var resp = await fetch("/api/graph/search?q=" + encodeURIComponent(q) + "&limit=15");
      if (!resp.ok) return;
      var data = await resp.json();
      var items = data.items || [];
      if (!items.length) { box.style.display = "none"; return; }
      box.innerHTML = items.map(function(it) {
        return "<div class='ac-item' onmousedown='pickGraphAc(" + JSON.stringify(inputId) + "," + JSON.stringify(listId) + "," + JSON.stringify(it.id) + ")'>" +
          "<span>" + escapeHtml(it.id) + "</span><span class='muted'>deg " + it.degree + "</span></div>";
      }).join("");
      box.style.display = "block";
    } catch (e) {}
  }, 160);
}

function pickGraphAc(inputId, listId, val) {
  var inp = document.getElementById(inputId);
  if (inp) inp.value = val;
  hideGraphAc(listId);
  if (inputId === "gs-blast-entity") runBlastRadius();
}

function openEntityBlastRadius(entityName) {
  switchTab("graph", document.querySelector("nav.tabs button[data-tab='graph']"));
  setGraphStudioMode("blast");
  var inp = document.getElementById("gs-blast-entity");
  if (inp) inp.value = entityName;
  runBlastRadius();
}

function quickPath(src, tgt) {
  document.getElementById("gs-path-src").value = src;
  document.getElementById("gs-path-tgt").value = tgt;
  runShortestPath();
}

async function runBlastRadius() {
  var entity = (document.getElementById("gs-blast-entity").value || "").trim();
  if (!entity) return;
  var hops = Number(document.getElementById("gs-blast-hops").value || 1);
  var maxNodes = Number(document.getElementById("gs-blast-max").value || 120);
  var hideStops = document.getElementById("gs-hide-stops").checked;
  var incVars = document.getElementById("gs-inc-variants").checked;
  var levels = [];
  document.querySelectorAll(".gs-lvl-cb:checked").forEach(function(cb) { levels.push(cb.value); });

  var sumBox = document.getElementById("gs-summary-box");
  sumBox.innerHTML = "Calcul Blast Radius pour <strong>" + escapeHtml(entity) + "</strong>...";
  try {
    var qs = "entity=" + encodeURIComponent(entity) +
      "&hops=" + hops +
      "&max_nodes=" + maxNodes +
      "&hide_stop_hubs=" + hideStops +
      "&include_variants=" + incVars +
      "&doc_levels=" + encodeURIComponent(levels.join(","));
    var resp = await fetch("/api/graph/blast-radius?" + qs);
    var data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || ("HTTP " + resp.status));

    var s = data.summary || {};
    var varsHtml = (s.variants_included || []).length
      ? ("<div>Variantes regroupees : " + s.variants_included.map(function(v) { return "<span class='tag'>" + escapeHtml(v) + "</span>"; }).join("") + "</div>")
      : "<div class='muted'>Aucune variante active groupee.</div>";
    var recBadge = s.recovered_via_variants_count > 0
      ? (" <span class='badge warning'>+" + s.recovered_via_variants_count + " liens recuperes via variantes</span>")
      : "";
    var stopTxt = (s.stop_hubs_hidden || []).length
      ? ("<div class='muted' style='margin-top:4px;'>Super-hubs masques : " + escapeHtml(s.stop_hubs_hidden.join(", ")) + "</div>")
      : "";
    sumBox.innerHTML =
      "<div><strong>" + escapeHtml(data.seed) + "</strong> (degre=" + (s.seed_degree || 0) + ") | " +
      (s.total_impacted_nodes || 0) + " noeuds / " + (s.total_impacted_edges || 0) + " aretes" + recBadge +
      (s.truncated ? " <span class='tag'>tronque (" + s.total_untruncated_nodes + ")</span>" : "") + "</div>" +
      varsHtml + stopTxt;

    renderImpactedFilesBox(data.impacted_files || [], "Documents impactes");
    loadGraphScene(data.nodes || [], data.edges || [], "force");
  } catch (err) {
    sumBox.innerHTML = "<span class='badge critical'>Erreur</span> " + escapeHtml(err.message || err);
  }
}

async function runShortestPath() {
  var src = (document.getElementById("gs-path-src").value || "").trim();
  var tgt = (document.getElementById("gs-path-tgt").value || "").trim();
  if (!src || !tgt) { alert("Renseignez les deux entites A et B."); return; }
  var hideStops = document.getElementById("gs-path-stops").checked;
  var sumBox = document.getElementById("gs-summary-box");
  sumBox.innerHTML = "Recherche du plus court chemin...";
  try {
    var qs = "source=" + encodeURIComponent(src) + "&target=" + encodeURIComponent(tgt) + "&hide_stop_hubs=" + hideStops;
    var resp = await fetch("/api/graph/path?" + qs);
    var data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || ("HTTP " + resp.status));

    if (!data.found) {
      sumBox.innerHTML = "<span class='badge critical'>Aucun chemin</span> entre <strong>" + escapeHtml(data.source) + "</strong> et <strong>" + escapeHtml(data.target) + "</strong>.";
      renderImpactedFilesBox([], "Documents ponts");
      loadGraphScene(data.nodes || [], [], "force");
      return;
    }
    var pathsHtml = (data.paths || []).map(function(p) {
      return "<div style='margin:3px 0;'>" + p.map(function(x) { return "<code>" + escapeHtml(x) + "</code>"; }).join(" -&gt; ") + "</div>";
    }).join("");
    sumBox.innerHTML =
      "<div><strong>Chemin trouve</strong> (longueur=" + data.length + " saut(s))" +
      (data.used_stop_hubs_fallback ? " <span class='badge warning'>via super-hub</span>" : "") + "</div>" + pathsHtml;
    renderImpactedFilesBox(data.bridging_files || [], "Documents ponts");
    loadGraphScene(data.nodes || [], data.edges || [], "force");
  } catch (err) {
    sumBox.innerHTML = "<span class='badge critical'>Erreur</span> " + escapeHtml(err.message || err);
  }
}

async function loadMacroGraph() {
  var sumBox = document.getElementById("gs-summary-box");
  sumBox.innerHTML = "Agregation des domaines D-Bot...";
  try {
    var resp = await fetch("/api/graph/macro");
    var data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || ("HTTP " + resp.status));
    sumBox.innerHTML = "<strong>Vue Macro Domaines</strong> : " + (data.total_graph_nodes || 0) + " entites / " + (data.total_graph_edges || 0) + " relations totales regroupees en " + (data.nodes || []).length + " domaines.";
    renderImpactedFilesBox([], "Documents");
    loadGraphScene(data.nodes || [], data.edges || [], "force");
  } catch (err) {
    sumBox.innerHTML = "<span class='badge critical'>Erreur</span> " + escapeHtml(err.message || err);
  }
}

async function scanDuplicates() {
  var mode = document.getElementById("gs-dup-mode").value;
  var thresh = Number(document.getElementById("gs-dup-thresh").value || 0.91);
  var wrap = document.getElementById("gs-dup-table-wrap");
  wrap.innerHTML = "<div class='muted'>Analyse des clusters de fragmentation (calcul VDB si mode semantique)...</div>";
  try {
    var qs = "mode=" + encodeURIComponent(mode) + "&min_exclusive=1&limit=70&semantic_threshold=" + thresh;
    var resp = await fetch("/api/graph/duplicates?" + qs);
    var data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || ("HTTP " + resp.status));
    var clusters = data.clusters || [];
    GS_DUPLICATES_CACHE = clusters;
    var hdr = "<div style='margin-bottom:8px;font-size:12px;'>" +
      "Total clusters : <strong>" + (data.total_clusters || 0) + "</strong> " +
      "(Syntaxiques: <strong>" + (data.syntactic_clusters_count || 0) + "</strong> | Semantiques VDB: <strong>" + (data.semantic_clusters_count || 0) + "</strong>) | " +
      "Regles <code>entity_aliases.json</code> en attente : <strong>" + (data.configured_aliases_pending || 0) + "</strong></div>";
    if (!clusters.length) {
      wrap.innerHTML = hdr + "<span class='badge healthy'>Aucun cluster fragmentant detecte sur ces criteres.</span>";
      return;
    }
    var rows = clusters.map(function(c, idx) {
      var vars = c.variants || [];
      var varNames = vars.map(function(v) { return v.id; });
      var secondary = vars.filter(function(v) { return v.id !== c.canonical; });
      var firstAlias = secondary.length ? secondary[0].id : "";
      var varChips = vars.map(function(v) {
        var star = v.id === c.canonical ? " style='border-color:#38bdf8;color:#38bdf8;'" : "";
        return "<span class='tag'" + star + ">" + escapeHtml(v.id) + " (" + v.degree + ")</span>";
      }).join(" ");
      var kindCls = c.kind === "syntactic" ? "healthy" : "warning";
      var addBtn = firstAlias
        ? "<button class='copy-chip' onclick='quickAliasAction(&quot;add_alias&quot;," + JSON.stringify(firstAlias) + "," + JSON.stringify(c.canonical) + ")'>+ Alias</button> "
        : "";
      var protBtn = firstAlias
        ? "<button class='copy-chip' onclick='quickAliasAction(&quot;protect&quot;," + JSON.stringify(firstAlias) + ",null)'>Proteger</button>"
        : "";
      return "<tr>" +
        "<td><span class='badge " + kindCls + "'>" + escapeHtml(c.kind) + "</span></td>" +
        "<td><strong>" + c.exclusive_neighbors_lost + "</strong> <span class='muted'>(partages: " + c.shared_neighbors_count + ")</span></td>" +
        "<td>" + (c.similarity != null ? c.similarity : "-") + "</td>" +
        "<td><code>" + escapeHtml(c.canonical) + "</code></td>" +
        "<td>" + varChips + "</td>" +
        "<td style='white-space:nowrap;'><button onclick='compareEntities(" + JSON.stringify(varNames.slice(0, 4)) + ")'>Comparer</button> " + addBtn + protBtn + "</td>" +
        "</tr>";
    }).join("");
    wrap.innerHTML = hdr + "<table><thead><tr><th>Type</th><th>Voisins perdus</th><th>Sim.</th><th>Cible canonique</th><th>Variantes (degre)</th><th>Actions</th></tr></thead><tbody>" + rows + "</tbody></table>";
  } catch (err) {
    wrap.innerHTML = "<span class='badge critical'>Erreur scan</span> " + escapeHtml(err.message || err);
  }
}

async function compareEntities(entityList) {
  if (!entityList || entityList.length < 2) return;
  switchTab("graph", document.querySelector("nav.tabs button[data-tab='graph']"));
  setGraphStudioMode("dups");
  var sumBox = document.getElementById("gs-summary-box");
  sumBox.innerHTML = "Comparaison cote a cote en cours...";
  try {
    var resp = await fetch("/api/graph/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ entities: entityList.slice(0, 5), max_neighbors_per_side: 45 })
    });
    var data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || ("HTTP " + resp.status));
    var entBadges = (data.entities || []).map(function(e) {
      return "<span class='tag'><strong>" + escapeHtml(e.id) + "</strong> deg=" + e.degree + ", excl=" + e.exclusive_neighbors_count +
        (e.protected ? " [PROTEGE]" : "") + "</span>";
    }).join(" ");
    sumBox.innerHTML =
      "<div><strong>Comparateur Visuel</strong> | Partages: <strong>" + (data.shared_neighbors_count || 0) + "</strong> | Jaccard: <strong>" + (data.jaccard_similarity || 0) + "</strong></div>" +
      "<div style='margin-top:4px;'>" + entBadges + "</div>";
    renderImpactedFilesBox([], "Documents");
    loadGraphScene(data.nodes || [], data.edges || [], "compare");
  } catch (err) {
    sumBox.innerHTML = "<span class='badge critical'>Erreur comparateur</span> " + escapeHtml(err.message || err);
  }
}

async function loadAliasesRegistry() {
  var box = document.getElementById("gs-aliases-box");
  if (!box) return;
  try {
    var resp = await fetch("/api/graph/aliases");
    if (!resp.ok) return;
    var data = await resp.json();
    var rules = data.active_rules || [];
    var rulesHtml = rules.map(function(r) {
      var st = r.source_in_graph ? "<span class='badge warning'>actif en base</span>" : "<span class='badge healthy'>deja fusionne</span>";
      return "<div style='margin:3px 0; display:flex; justify-content:space-between; gap:8px; align-items:center;'>" +
        "<span><code>" + escapeHtml(r.source) + "</code> -&gt; <code>" + escapeHtml(r.target) + "</code> " + st + "</span>" +
        "<button class='copy-chip' onclick='quickAliasAction(&quot;remove_alias&quot;," + JSON.stringify(r.source) + ",null)'>Retirer</button></div>";
    }).join("");
    var protHtml = (data.protected_entities || []).map(function(p) {
      return "<span class='tag'>" + escapeHtml(p) + " <a href='#' style='color:#fca5a5;' onclick='quickAliasAction(&quot;unprotect&quot;," + JSON.stringify(p) + ",null);return false;'>x</a></span>";
    }).join(" ");
    var stopHtml = (data.stop_hubs || []).map(function(h) {
      return "<span class='tag'>" + escapeHtml(h) + " <a href='#' style='color:#fca5a5;' onclick='quickAliasAction(&quot;remove_stop_hub&quot;," + JSON.stringify(h) + ",null);return false;'>x</a></span>";
    }).join(" ");
    box.innerHTML =
      "<div style='margin-bottom:8px;'><strong>Alias canoniques (" + rules.length + ") :</strong>" + (rulesHtml || "<div class='muted'>Aucun alias configure.</div>") + "</div>" +
      "<div style='margin-bottom:8px;'><strong>Entites protegees :</strong> " + (protHtml || "-") + "</div>" +
      "<div><strong>Stop-Hubs :</strong> " + (stopHtml || "-") + "</div>";
  } catch (e) {}
}

async function quickAliasAction(action, source, target) {
  try {
    var resp = await fetch("/api/graph/aliases", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: action, source: source, target: target })
    });
    var data = await resp.json();
    if (!resp.ok) { alert("Erreur registre alias : " + (data.detail || resp.status)); return; }
    await loadAliasesRegistry();
    scanDuplicates();
  } catch (err) {
    alert("Erreur reseau : " + err);
  }
}

async function runMergeAliases(dryRun) {
  var includeSyn = Boolean(document.getElementById("gs-merge-syn") && document.getElementById("gs-merge-syn").checked);
  var doReembed = Boolean(document.getElementById("gs-merge-reembed") && document.getElementById("gs-merge-reembed").checked);
  var syncMirror = Boolean(document.getElementById("gs-merge-mirror") && document.getElementById("gs-merge-mirror").checked);
  if (!dryRun && !confirm("Confirmer la fusion multi-stores des entites doublons/alias dans LightRAG ? Une sauvegarde horodatee automatique sera creee avant ecriture.")) {
    return;
  }
  var box = document.getElementById("gs-merge-preview");
  box.innerHTML = "<div class='card'>" + (dryRun ? "Simulation de fusion (--dry-run)..." : "Lancement de la fusion atomique (+ backup)...") + "</div>";
  try {
    var resp = await fetch("/api/actions/merge-aliases", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        include_syntactic: includeSyn,
        dry_run: Boolean(dryRun),
        reembed: doReembed,
        sync_mirror: syncMirror,
        make_backup: true
      })
    });
    var data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || ("HTTP " + resp.status));
    if (!dryRun) {
      box.innerHTML = "<div class='card'><span class='badge healthy'>Fusion lancee (PID=" + escapeHtml(data.pid) + ")</span> " +
        "Sauvegarde automatique activee. Rafraichissez l'audit et le scan apres execution.</div>";
      pollLiveStatus();
      return;
    }
    var g = data.graphml || {};
    var ve = data.vdb_entities || {};
    var vr = data.vdb_relationships || {};
    var topCl = (data.clusters || []).slice(0, 15).map(function(c) {
      return "<div style='margin:2px 0;font-size:12px;'><code>" + escapeHtml(c.target) + "</code> &lt;- " +
        escapeHtml((c.sources || []).join(", ")) + " <span class='muted'>(+" + c.exclusive_neighbors_reconnected + " liens reconnectes)</span></div>";
    }).join("");
    box.innerHTML = "<div class='card' style='border-color:#0284c7;'>" +
      "<div><strong>Simulation Fusion (--dry-run, 0 modification disque)</strong></div>" +
      "<div style='margin:6px 0;'>Alias fusionnes : <strong>" + (data.total_aliases || 0) + "</strong> -&gt; Cibles : <strong>" + (data.total_targets || 0) + "</strong> | " +
      "Voisins exclusifs reconnectes : <strong>" + (data.total_exclusive_reconnected || 0) + "</strong></div>" +
      "<div class='muted' style='font-size:12px;'>GraphML noeuds: " + (g.nodes_before || 0) + " -&gt; " + (g.nodes_after || 0) +
      " | aretes: " + (g.edges_before || 0) + " -&gt; " + (g.edges_after || 0) + " (auto-boucles retirees: " + (g.self_loops_removed || 0) + ")</div>" +
      "<div class='muted' style='font-size:12px;margin-bottom:6px;'>VDB entites: " + (ve.before || 0) + " -&gt; " + (ve.after || 0) +
      " | VDB relations: " + (vr.before || 0) + " -&gt; " + (vr.after || 0) + "</div>" +
      (topCl ? ("<div><strong>Top fusions prevues :</strong>" + topCl + "</div>") : "") +
      "</div>";
  } catch (err) {
    box.innerHTML = "<div class='card'><span class='badge critical'>Erreur fusion</span> " + escapeHtml(err.message || err) + "</div>";
  }
}

function renderImpactedFilesBox(files, title) {
  var box = document.getElementById("gs-files-box");
  if (!box) return;
  if (!files || !files.length) { box.innerHTML = ""; return; }
  var lvlBadge = { level1: "healthy", pdf: "healthy", svg: "warning", level2: "warning", code: "", other: "" };
  box.innerHTML = "<div style='margin-top:8px;'><strong>" + escapeHtml(title || "Documents") + " (" + files.length + ")</strong></div>" +
    files.slice(0, 40).map(function(f) {
      var cls = lvlBadge[f.level] || "";
      return "<div style='margin:4px 0; font-size:12px;'>" +
        "<span class='badge " + cls + "'>" + escapeHtml(f.level) + "</span> " +
        "<a href='#' style='color:#38bdf8;' onclick='inspectFile(" + JSON.stringify(f.file_path) + ");return false;'>" + escapeHtml(f.file_path) + "</a> " +
        "<span class='muted'>(" + f.hits + ")</span></div>";
    }).join("");
}

function renderGraphSelection(node, edge) {
  var box = document.getElementById("gs-selection-box");
  if (!box) return;
  if (node) {
    var relEdges = GS_EDGES.filter(function(e) { return e.source === node.id || e.target === node.id; });
    var relHtml = relEdges.slice(0, 12).map(function(e) {
      var other = e.source === node.id ? e.target : e.source;
      return "<div style='font-size:11.5px;margin:2px 0;'>-&gt; <code>" + escapeHtml(other) + "</code> <span class='muted'>(" + escapeHtml(e.keywords || "lien") + ")</span></div>";
    }).join("");
    var filesHtml = (node.file_paths || []).slice(0, 6).map(function(fp) {
      return "<a href='#' style='color:#38bdf8;margin-right:6px;font-size:11.5px;' onclick='inspectFile(" + JSON.stringify(fp) + ");return false;'>" + escapeHtml(fp) + "</a>";
    }).join("");
    box.innerHTML = "<div style='border:1px solid var(--border);border-radius:8px;padding:9px;background:#0b1220;'>" +
      "<div><strong>" + escapeHtml(node.id) + "</strong> <span class='tag'>" + escapeHtml(node.entity_type || "") + "</span> <span class='tag'>deg " + (node.degree || 0) + "</span></div>" +
      "<div style='font-size:12px;margin:6px 0;white-space:pre-wrap;'>" + escapeHtml((node.description || "-").slice(0, 500)) + "</div>" +
      (filesHtml ? ("<div style='margin-bottom:6px;'>" + filesHtml + "</div>") : "") +
      "<div class='chip-row' style='margin-bottom:6px;'>" +
      "<button class='copy-chip' onclick='openEntityBlastRadius(" + JSON.stringify(node.id) + ")'>Centrer Blast Radius</button>" +
      "<button class='copy-chip' onclick='quickAliasAction(&quot;protect&quot;," + JSON.stringify(node.id) + ",null)'>Proteger</button>" +
      "<button class='copy-chip' onclick='quickAliasAction(&quot;add_stop_hub&quot;," + JSON.stringify(node.id) + ",null)'>Masquer (Stop-Hub)</button>" +
      "</div>" +
      (relHtml ? ("<div><strong>Liens visibles (" + relEdges.length + ") :</strong>" + relHtml + "</div>") : "") +
      "</div>";
  } else if (edge) {
    box.innerHTML = "<div style='border:1px solid var(--border);border-radius:8px;padding:9px;background:#0b1220;'>" +
      "<div><strong>" + escapeHtml(edge.source) + "</strong> &lt;-&gt; <strong>" + escapeHtml(edge.target) + "</strong> <span class='tag'>poids " + edge.weight + "</span></div>" +
      "<div class='muted' style='font-size:12px;margin:4px 0;'>" + escapeHtml(edge.keywords || "") + "</div>" +
      "<div style='font-size:12px;white-space:pre-wrap;'>" + escapeHtml((edge.description || "-").slice(0, 500)) + "</div>" +
      "</div>";
  } else {
    box.innerHTML = "<div class='muted' style='font-size:12px;'>Cliquez sur un noeud ou une arete pour voir ses details.</div>";
  }
}

function loadGraphScene(nodes, edges, layoutKind) {
  GS_NODES = (nodes || []).map(function(n) { return Object.assign({}, n); });
  GS_EDGES = (edges || []).map(function(e) { return Object.assign({}, e); });
  GS_NODE_MAP = {};
  GS_NODES.forEach(function(n) { GS_NODE_MAP[n.id] = n; });
  GS_SELECTED_NODE = GS_NODES.length ? GS_NODES[0] : null;
  GS_SELECTED_EDGE = null;
  layoutGraphNodes(layoutKind || "force");
  resetGraphViewport();
  renderGraphSelection(GS_SELECTED_NODE, null);
}

function recenterGraphLayout() {
  layoutGraphNodes(GS_MODE === "dups" ? "compare" : "force");
  resetGraphViewport();
}

function layoutGraphNodes(layoutKind) {
  var nCount = GS_NODES.length;
  if (!nCount) return;

  if (layoutKind === "compare") {
    var roots = GS_NODES.filter(function(n) { return n.role === "root"; });
    var shared = GS_NODES.filter(function(n) { return n.role === "shared"; });
    var excl = GS_NODES.filter(function(n) { return n.role === "exclusive"; });
    var spanY = Math.max(260, shared.length * 24);
    roots.forEach(function(r, idx) {
      var side = (idx % 2 === 0) ? -280 : 280;
      var row = Math.floor(idx / 2) * 140 - ((Math.ceil(roots.length / 2) - 1) * 70);
      r.x = side;
      r.y = row;
    });
    shared.forEach(function(s, i) {
      s.x = (i % 2 === 0 ? -18 : 18);
      s.y = (i - (shared.length - 1) / 2) * (spanY / Math.max(1, shared.length));
    });
    var byOwner = {};
    excl.forEach(function(e) {
      var ow = e.owner_idx || 0;
      byOwner[ow] = byOwner[ow] || [];
      byOwner[ow].push(e);
    });
    Object.keys(byOwner).forEach(function(owKey) {
      var list = byOwner[owKey];
      var ow = Number(owKey);
      var root = roots[ow] || { x: (ow % 2 === 0 ? -280 : 280), y: 0 };
      var dir = root.x < 0 ? -1 : 1;
      list.forEach(function(nd, idx) {
        var ang = ((idx + 0.5) / list.length - 0.5) * Math.PI * 0.9;
        var rad = 175 + (idx % 3) * 42;
        nd.x = root.x + dir * Math.cos(ang) * rad;
        nd.y = root.y + Math.sin(ang) * rad * 1.15;
      });
    });
    return;
  }

  // Placement initial en anneaux par hop puis relaxation force-directed rapide
  GS_NODES.forEach(function(n, idx) {
    if (n.is_seed && n.hop === 0) {
      n.x = (idx === 0 ? 0 : Math.cos(idx * 2.1) * 55);
      n.y = (idx === 0 ? 0 : Math.sin(idx * 2.1) * 55);
    } else {
      var baseR = (n.hop || 1) === 1 ? 190 : 340;
      var ang = idx * 2.39996;
      n.x = (baseR + (idx % 5) * 18) * Math.cos(ang);
      n.y = (baseR + (idx % 5) * 18) * Math.sin(ang);
    }
    n.vx = 0;
    n.vy = 0;
  });

  if (nCount <= 1) return;
  var ticks = nCount > 140 ? 60 : 100;
  var repulse = 4200;
  for (var t = 0; t < ticks; t++) {
    for (var i = 0; i < nCount; i++) {
      var a = GS_NODES[i];
      for (var j = i + 1; j < nCount; j++) {
        var b = GS_NODES[j];
        var dx = a.x - b.x;
        var dy = a.y - b.y;
        var d2 = dx * dx + dy * dy + 25;
        if (d2 > 260000) continue;
        var f = repulse / d2;
        var fx = dx * f;
        var fy = dy * f;
        a.vx += fx; a.vy += fy;
        b.vx -= fx; b.vy -= fy;
      }
    }
    for (var k = 0; k < GS_EDGES.length; k++) {
      var ed = GS_EDGES[k];
      var u = GS_NODE_MAP[ed.source];
      var v = GS_NODE_MAP[ed.target];
      if (!u || !v) continue;
      var edx = v.x - u.x;
      var edy = v.y - u.y;
      var dist = Math.sqrt(edx * edx + edy * edy) || 1;
      var targetLen = 115;
      var pull = (dist - targetLen) * 0.045;
      var px = (edx / dist) * pull;
      var py = (edy / dist) * pull;
      u.vx += px; u.vy += py;
      v.vx -= px; v.vy -= py;
    }
    for (var m = 0; m < nCount; m++) {
      var nd = GS_NODES[m];
      if (nd.is_seed && nd.hop === 0 && layoutKind === "force" && GS_NODES.filter(function(x) { return x.is_seed; }).length === 1) {
        nd.x = 0; nd.y = 0; nd.vx = 0; nd.vy = 0;
        continue;
      }
      nd.vx = (nd.vx - nd.x * 0.008) * 0.72;
      nd.vy = (nd.vy - nd.y * 0.008) * 0.72;
      nd.x += Math.max(-24, Math.min(24, nd.vx));
      nd.y += Math.max(-24, Math.min(24, nd.vy));
    }
  }
}

function resetGraphViewport() {
  var canvas = document.getElementById("graph-explorer-canvas");
  if (!canvas) return;
  var w = canvas.clientWidth || 720;
  var h = canvas.clientHeight || 540;
  if (!GS_NODES.length) {
    GS_CAM = { x: w / 2, y: h / 2, zoom: 1.0 };
    drawGraphCanvas();
    return;
  }
  var minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  GS_NODES.forEach(function(n) {
    if (n.x < minX) minX = n.x;
    if (n.x > maxX) maxX = n.x;
    if (n.y < minY) minY = n.y;
    if (n.y > maxY) maxY = n.y;
  });
  var spanX = Math.max(160, maxX - minX + 140);
  var spanY = Math.max(160, maxY - minY + 110);
  var zoom = Math.max(0.25, Math.min(1.6, Math.min(w / spanX, h / spanY)));
  var cx = (minX + maxX) / 2;
  var cy = (minY + maxY) / 2;
  GS_CAM = { x: w / 2 - cx * zoom, y: h / 2 - cy * zoom, zoom: zoom };
  drawGraphCanvas();
}

function _nodeColor(n) {
  if (n.role === "root" || n.is_seed) return "#38bdf8";
  if (n.is_variant) return "#a855f7";
  if (n.role === "shared") return "#10b981";
  if (n.role === "exclusive") return "#f97316";
  if (n.variant_only) return "#f97316";
  if (n.hop === 1) return "#10b981";
  if (n.hop >= 2) return "#f59e0b";
  return "#38bdf8";
}

function _nodeRadius(n) {
  if (n.role === "root" || n.is_seed) return 14;
  return Math.max(5.5, Math.min(13, 4.5 + Math.sqrt(n.degree || 1) * 0.9));
}

function drawGraphCanvas() {
  var canvas = document.getElementById("graph-explorer-canvas");
  if (!canvas) return;
  var cssW = canvas.clientWidth || 720;
  var cssH = canvas.clientHeight || 540;
  var dpr = window.devicePixelRatio || 1;
  if (canvas.width !== Math.round(cssW * dpr) || canvas.height !== Math.round(cssH * dpr)) {
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
  }
  var ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, cssW, cssH);

  ctx.save();
  ctx.translate(GS_CAM.x, GS_CAM.y);
  ctx.scale(GS_CAM.zoom, GS_CAM.zoom);

  GS_EDGES.forEach(function(e) {
    var a = GS_NODE_MAP[e.source];
    var b = GS_NODE_MAP[e.target];
    if (!a || !b) return;
    var isSel = GS_SELECTED_EDGE === e;
    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(b.x, b.y);
    if (e.certified_okf) {
      ctx.setLineDash([6, 4]);
      ctx.strokeStyle = isSel ? "#ffffff" : "#c084fc";
      ctx.lineWidth = (isSel ? 3.0 : 2.0) / Math.sqrt(GS_CAM.zoom);
      ctx.globalAlpha = isSel ? 1.0 : 0.92;
    } else {
      ctx.setLineDash([]);
      ctx.strokeStyle = isSel ? "#38bdf8" : (e.via_variant ? "#a855f7" : "#334155");
      ctx.lineWidth = (isSel ? 2.6 : (e.via_variant ? 1.7 : 1.0)) / Math.sqrt(GS_CAM.zoom);
      ctx.globalAlpha = isSel ? 1.0 : 0.72;
    }
    ctx.stroke();
    ctx.setLineDash([]);
  });
  ctx.globalAlpha = 1.0;

  GS_NODES.forEach(function(n) {
    var rad = _nodeRadius(n);
    var isSel = GS_SELECTED_NODE && GS_SELECTED_NODE.id === n.id;
    var isHov = GS_HOVER_NODE && GS_HOVER_NODE.id === n.id;
    ctx.beginPath();
    ctx.arc(n.x, n.y, rad, 0, Math.PI * 2);
    ctx.fillStyle = _nodeColor(n);
    ctx.fill();
    ctx.lineWidth = (isSel || isHov) ? 2.5 : 1.2;
    ctx.strokeStyle = isSel ? "#ffffff" : "#0b1120";
    ctx.stroke();

    if (GS_CAM.zoom >= 0.55 || n.is_seed || n.is_variant || isSel || isHov || GS_NODES.length <= 45) {
      ctx.font = (n.is_seed ? "600 11.5px" : "10.5px") + " -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif";
      ctx.fillStyle = (isSel || isHov) ? "#ffffff" : "#cbd5e1";
      var lbl = n.id.length > 28 ? (n.id.slice(0, 26) + "..") : n.id;
      ctx.fillText(lbl, n.x + rad + 4, n.y + 3.5);
    }
  });
  ctx.restore();
}

function _canvasToWorld(ev, canvas) {
  var rect = canvas.getBoundingClientRect();
  var sx = ev.clientX - rect.left;
  var sy = ev.clientY - rect.top;
  return {
    sx: sx,
    sy: sy,
    wx: (sx - GS_CAM.x) / GS_CAM.zoom,
    wy: (sy - GS_CAM.y) / GS_CAM.zoom
  };
}

function _hitTestNode(wx, wy) {
  for (var i = GS_NODES.length - 1; i >= 0; i--) {
    var n = GS_NODES[i];
    var rad = _nodeRadius(n) + 4 / GS_CAM.zoom;
    var dx = wx - n.x;
    var dy = wy - n.y;
    if (dx * dx + dy * dy <= rad * rad) return n;
  }
  return null;
}

function _hitTestEdge(wx, wy) {
  var best = null;
  var bestD = 7 / GS_CAM.zoom;
  for (var i = 0; i < GS_EDGES.length; i++) {
    var e = GS_EDGES[i];
    var a = GS_NODE_MAP[e.source];
    var b = GS_NODE_MAP[e.target];
    if (!a || !b) continue;
    var vx = b.x - a.x;
    var vy = b.y - a.y;
    var len2 = vx * vx + vy * vy;
    if (!len2) continue;
    var t = Math.max(0, Math.min(1, ((wx - a.x) * vx + (wy - a.y) * vy) / len2));
    var px = a.x + t * vx;
    var py = a.y + t * vy;
    var dist = Math.hypot(wx - px, wy - py);
    if (dist < bestD) { bestD = dist; best = e; }
  }
  return best;
}

function initGraphCanvasEvents() {
  var canvas = document.getElementById("graph-explorer-canvas");
  if (!canvas || canvas._gsBound) return;
  canvas._gsBound = true;

  canvas.addEventListener("mousedown", function(ev) {
    var pt = _canvasToWorld(ev, canvas);
    var nd = _hitTestNode(pt.wx, pt.wy);
    GS_DRAG = {
      node: nd,
      startSx: pt.sx,
      startSy: pt.sy,
      camX: GS_CAM.x,
      camY: GS_CAM.y,
      moved: false
    };
  });

  window.addEventListener("mousemove", function(ev) {
    if (!GS_DRAG) return;
    var rect = canvas.getBoundingClientRect();
    var sx = ev.clientX - rect.left;
    var sy = ev.clientY - rect.top;
    var dx = sx - GS_DRAG.startSx;
    var dy = sy - GS_DRAG.startSy;
    if (Math.abs(dx) > 2 || Math.abs(dy) > 2) GS_DRAG.moved = true;
    if (GS_DRAG.node) {
      GS_DRAG.node.x = (sx - GS_CAM.x) / GS_CAM.zoom;
      GS_DRAG.node.y = (sy - GS_CAM.y) / GS_CAM.zoom;
    } else {
      GS_CAM.x = GS_DRAG.camX + dx;
      GS_CAM.y = GS_DRAG.camY + dy;
    }
    drawGraphCanvas();
  });

  window.addEventListener("mouseup", function(ev) {
    if (!GS_DRAG) return;
    var wasMoved = GS_DRAG.moved;
    var draggedNode = GS_DRAG.node;
    GS_DRAG = null;
    if (!wasMoved) {
      var pt = _canvasToWorld(ev, canvas);
      var nd = draggedNode || _hitTestNode(pt.wx, pt.wy);
      if (nd) {
        GS_SELECTED_NODE = nd;
        GS_SELECTED_EDGE = null;
        renderGraphSelection(nd, null);
      } else {
        var ed = _hitTestEdge(pt.wx, pt.wy);
        GS_SELECTED_NODE = null;
        GS_SELECTED_EDGE = ed;
        renderGraphSelection(null, ed);
      }
      drawGraphCanvas();
    }
  });

  canvas.addEventListener("mousemove", function(ev) {
    if (GS_DRAG) return;
    var pt = _canvasToWorld(ev, canvas);
    var nd = _hitTestNode(pt.wx, pt.wy);
    if (nd !== GS_HOVER_NODE) {
      GS_HOVER_NODE = nd;
      canvas.style.cursor = nd ? "pointer" : "grab";
      drawGraphCanvas();
    }
  });

  canvas.addEventListener("dblclick", function(ev) {
    var pt = _canvasToWorld(ev, canvas);
    var nd = _hitTestNode(pt.wx, pt.wy);
    if (nd && nd.domain && GS_MODE === "macro") return;
    if (nd) openEntityBlastRadius(nd.id);
  });

  canvas.addEventListener("wheel", function(ev) {
    ev.preventDefault();
    var pt = _canvasToWorld(ev, canvas);
    var factor = ev.deltaY < 0 ? 1.12 : 0.89;
    var nextZoom = Math.max(0.2, Math.min(3.5, GS_CAM.zoom * factor));
    GS_CAM.x = pt.sx - pt.wx * nextZoom;
    GS_CAM.y = pt.sy - pt.wy * nextZoom;
    GS_CAM.zoom = nextZoom;
    drawGraphCanvas();
  }, { passive: false });
}

loadAudit(false);
loadOkfStatus();
loadImpactStatus();
pollLiveStatus();
loadEnginesStatus();
setInterval(pollLiveStatus, 5000);
setInterval(loadEnginesStatus, 10000);
</script>
</body>
</html>"""


def create_app(
    *,
    db_path: Path = DEFAULT_DB_PATH,
    docs_root: Path = DEFAULT_DOCS_ROOT,
    log_path: Path = DEFAULT_LOG_PATH,
    benchmark_path: Path = DEFAULT_BENCHMARK_PATH,
    audit_md_path: Path = DEFAULT_AUDIT_MD_PATH,
    snapshots_root: Path = DEFAULT_SNAPSHOTS_ROOT,
    cache_ttl_s: float = 20.0,
    power_controller: NightSleepController | None = None,
) -> FastAPI:
    """Construit l'application FastAPI du cockpit qualite LightRAG D-Bot."""
    app = FastAPI(title="D-Bot LightRAG Quality Monitor", version="1.1.0")
    audit_cache = _AuditCache(
        db_path=db_path, docs_root=docs_root, log_path=log_path, ttl_s=cache_ttl_s
    )
    searcher = _ReadOnlyVectorSearcher(db_path=db_path, docs_root=docs_root)
    graph_explorer = GraphExplorerService(db_path=db_path, docs_root=docs_root)
    impact_state_path = resolve_state_path(Path(docs_root))
    power_ctrl = (
        power_controller
        if power_controller is not None
        else NightSleepController(
            is_external_busy_fn=lambda: bool(is_indexing_lock_active(Path(db_path)))
        )
    )
    app.state.power_controller = power_ctrl
    fallback_snapshots_root: Path | None = (
        DEFAULT_FUSION_SNAPSHOTS_ROOT
        if Path(snapshots_root) == DEFAULT_SNAPSHOTS_ROOT
        else None
    )
    extra_snapshot_roots: dict[str, Path] = {}
    if Path(snapshots_root) == DEFAULT_SNAPSHOTS_ROOT:
        for asm_id, src_info in resolve_all_cad_sources(Path(docs_root)).items():
            if asm_id == "torse":
                continue
            sr = Path(src_info["snapshots_root"])
            if sr.is_dir():
                extra_snapshot_roots[str(src_info["folder_prefix"])] = sr
    physcad_job_lock = threading.Lock()
    physcad_job_state: dict[str, Any] = {
        "running": False,
        "action": "",
        "started_at": "",
        "finished_at": "",
        "returncode": None,
        "log_tail": [],
        "just_finished": False,
    }
    app.state.physcad_job_state = physcad_job_state

    def _assert_llm_ready_for_interactive_use() -> None:
        live = detect_live_indexing_status(db_path=db_path, log_path=log_path)
        if live["indexing_active"] or is_indexing_lock_active(Path(db_path)):
            raise HTTPException(
                status_code=409,
                detail="Une indexation RAG est active (.indexing.lock). Inference et gestion VRAM bloquees par securite.",
            )

    @app.get("/", response_class=HTMLResponse)
    def index_page() -> HTMLResponse:
        return HTMLResponse(_build_dashboard_html())

    @app.get("/api/status")
    def api_status() -> JSONResponse:
        status = detect_live_indexing_status(db_path=db_path, log_path=log_path)
        status["power"] = power_ctrl.tick()
        return JSONResponse(status)

    @app.get("/api/power/status")
    def api_power_status() -> JSONResponse:
        return JSONResponse(power_ctrl.tick())

    @app.post("/api/power/night-mode")
    def api_power_night_mode(req: NightModeRequest) -> JSONResponse:
        return JSONResponse(
            power_ctrl.set_night_mode(
                enabled=req.enabled,
                grace_seconds=req.grace_seconds,
                sleep_on_error=req.sleep_on_error,
            )
        )

    @app.post("/api/power/cancel-sleep")
    def api_power_cancel_sleep() -> JSONResponse:
        return JSONResponse(power_ctrl.cancel_sleep())

    @app.get("/api/audit")
    def api_audit(refresh: bool = Query(default=False)) -> JSONResponse:
        return JSONResponse(audit_cache.get_report(force_refresh=refresh))

    @app.get("/api/cad-drift")
    def api_cad_drift(refresh: bool = Query(default=False)) -> JSONResponse:
        report = audit_cache.get_report(force_refresh=refresh)
        return JSONResponse(report.get("cad_drift") or {"available": False})

    @app.get("/api/file")
    def api_file_detail(rel_path: str = Query(..., min_length=1)) -> JSONResponse:
        try:
            detail = inspect_document_detail(
                rel_path, db_path=db_path, docs_root=docs_root
            )
            root_res = Path(docs_root).resolve()
            cand = (root_res / rel_path).resolve()
            if cand.is_relative_to(root_res) and cand.is_file() and cand.suffix.lower() == ".md":
                detail["okf"] = parse_okf_frontmatter(cand)
            else:
                detail["okf"] = {"has_frontmatter": False}
            return JSONResponse(detail)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


    @app.get("/api/okf/status")
    def api_okf_status() -> JSONResponse:
        audit = validate_okf_corpus(Path(docs_root))
        plan = generate_okf_indexes(Path(docs_root), write=False)
        return JSONResponse(
            {
                "audit": audit,
                "index_plan": {
                    "planned_writes": plan.get("planned_writes") or [],
                    "skipped_manual": plan.get("skipped_manual") or [],
                },
            }
        )

    @app.get("/api/okf/template")
    def api_okf_template(rel_path: str = Query(..., min_length=1)) -> JSONResponse:
        try:
            return JSONResponse(build_prefilled_okf_template(rel_path, Path(docs_root)))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


    @app.post("/api/okf/generate-indexes")
    def api_okf_generate_indexes(req: OkfGenerateRequest) -> JSONResponse:
        if req.apply:
            live = detect_live_indexing_status(db_path=db_path, log_path=log_path)
            if live["indexing_active"] or is_indexing_lock_active(Path(db_path)):
                raise HTTPException(
                    status_code=409,
                    detail="Une indexation RAG est active (.indexing.lock). Generation OKF bloquee par securite.",
                )
        res = generate_okf_indexes(Path(docs_root), write=bool(req.apply))
        out = {k: v for k, v in res.items() if k != "previews"}
        out["preview_keys"] = list((res.get("previews") or {}).keys())
        return JSONResponse(out)

    @app.post("/api/okf/maintain")
    def api_okf_maintain() -> JSONResponse:
        live = detect_live_indexing_status(db_path=db_path, log_path=log_path)
        if live["indexing_active"] or is_indexing_lock_active(Path(db_path)):
            raise HTTPException(
                status_code=409,
                detail="Une indexation RAG est active (.indexing.lock). Maintenance OKF bloquee par securite.",
            )
        res = maintain_okf_hygiene(Path(docs_root), write=True)
        with audit_cache._lock:
            audit_cache._report = None
        return JSONResponse(res)

    @app.post("/api/okf/archive-doc")
    def api_okf_archive_doc(req: OkfArchiveRequest) -> JSONResponse:
        if not req.dry_run:
            live = detect_live_indexing_status(db_path=db_path, log_path=log_path)
            if live["indexing_active"] or is_indexing_lock_active(Path(db_path)):
                raise HTTPException(
                    status_code=409,
                    detail="Une indexation RAG est active (.indexing.lock). Archivage OKF bloque par securite.",
                )
        try:
            res = archive_markdown_with_okf(
                req.rel_path,
                Path(docs_root),
                superseded_by=req.superseded_by,
                dry_run=req.dry_run,
            )
            if res.get("written"):
                with audit_cache._lock:
                    audit_cache._report = None
            return JSONResponse(res)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/impact/status")
    def api_impact_status() -> JSONResponse:
        report = compute_impact_report(
            docs_root=Path(docs_root),
            state_path=impact_state_path,
        )
        return JSONResponse(report)

    @app.post("/api/impact/ack")
    def api_impact_ack(req: ImpactAckRequest) -> JSONResponse:
        try:
            report = acknowledge_impact(
                Path(docs_root),
                scope=req.scope,
                source_rel_path=req.source_rel_path,
                target_rel_path=req.target_rel_path,
                reason=req.reason,
                state_path=impact_state_path,
            )
            return JSONResponse(report)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/audit-integrity-md")
    def api_audit_integrity_md() -> JSONResponse:
        if not Path(audit_md_path).is_file():
            return JSONResponse({"exists": False, "content": ""})
        txt = Path(audit_md_path).read_text(encoding="utf-8", errors="replace")
        return JSONResponse({"exists": True, "content": txt[:120000]})

    @app.get("/api/export/html")
    def api_export_html() -> Response:
        report = audit_cache.get_report(force_refresh=False)
        html_doc = export_static_html_report(report, output_path=None)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        headers = {
            "Content-Disposition": f'attachment; filename="dbot_rag_health_{stamp}.html"'
        }
        return Response(content=html_doc, media_type="text/html; charset=utf-8", headers=headers)

    @app.post("/api/retrieval/test")
    def api_retrieval_test(req: RetrievalRequest) -> JSONResponse:
        try:
            hits = searcher.search(
                req.query,
                top_k=req.top_k,
                use_reranker=req.use_reranker,
                skip_images=req.skip_images,
            )
            return JSONResponse({"query": req.query, "results": hits})
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/benchmark/run")
    def api_benchmark_run() -> JSONResponse:
        return JSONResponse(
            _run_benchmark_eval(
                searcher, Path(benchmark_path), top_k=10, use_reranker=True
            )
        )

    @app.post("/api/actions/reindex")
    def api_action_reindex(req: ReindexRequest) -> JSONResponse:
        live = detect_live_indexing_status(db_path=db_path, log_path=log_path)
        if live["indexing_active"] or is_indexing_lock_active(Path(db_path)):
            raise HTTPException(
                status_code=409,
                detail="Une indexation RAG est deja en cours. Re-indexation bloquee par securite.",
            )
        if req.provider not in ("ollama", "auto", "gemini", "1minai"):
            raise HTTPException(status_code=400, detail="Fournisseur non autorise.")
        if req.summary_mode not in ("deterministic", "gemma4", "llm"):
            raise HTTPException(status_code=400, detail="summary_mode invalide.")
        if req.gleaning_mode not in ("adaptive", "on", "off"):
            raise HTTPException(status_code=400, detail="gleaning_mode invalide.")
        if req.model and not _MODEL_NAME_RE.match(req.model):
            raise HTTPException(status_code=400, detail="Nom de modele invalide.")

        validated_rels = _validate_target_rel_paths(req.rel_paths, Path(docs_root))
        index_script = Path(__file__).resolve().parent / "index_docs.py"
        cmd = [
            sys.executable,
            str(index_script),
            "--provider",
            req.provider,
            "--summary-mode",
            req.summary_mode,
            "--gleaning-mode",
            req.gleaning_mode,
            "--batch-size",
            str(req.batch_size),
        ]
        if req.model:
            cmd.extend(["--model", req.model])
        if req.mirror_backup:
            cmd.append("--mirror-backup")
        if req.no_section_split:
            cmd.append("--no-section-split")
        if req.incremental:
            cmd.append("--incremental-sections")
        if not req.keep_awake:
            cmd.append("--no-keep-awake")
        cmd.extend(["--files", *validated_rels])

        env = os.environ.copy()
        env["RAG_DB_PATH"] = str(db_path)
        proc = subprocess.Popen(cmd, env=env, cwd=str(docs_root))
        power_state = power_ctrl.register_job(
            proc,
            label=f"Re-indexation ({len(validated_rels)} doc)",
            keep_awake=req.keep_awake,
            sleep_after=req.sleep_after,
        )
        return JSONResponse(
            status_code=202,
            content={
                "status": "started",
                "pid": proc.pid,
                "files_count": len(validated_rels),
                "files": validated_rels,
                "provider": req.provider,
                "summary_mode": req.summary_mode,
                "gleaning_mode": req.gleaning_mode,
                "batch_size": req.batch_size,
                "incremental": req.incremental,
                "mirror_backup": req.mirror_backup,
                "power": power_state,
            },
        )

    @app.post("/api/actions/auto-heal")
    def api_action_auto_heal(req: AutoHealRequest) -> JSONResponse:
        live = detect_live_indexing_status(db_path=db_path, log_path=log_path)
        if live["indexing_active"] or is_indexing_lock_active(Path(db_path)):
            raise HTTPException(
                status_code=409,
                detail="Une indexation RAG est deja en cours. Auto-Heal bloque par securite.",
            )
        if req.provider not in ("ollama", "auto", "gemini", "1minai"):
            raise HTTPException(status_code=400, detail="Fournisseur non autorise.")
        if req.summary_mode not in ("deterministic", "gemma4", "llm"):
            raise HTTPException(status_code=400, detail="summary_mode invalide.")
        if req.gleaning_mode not in ("adaptive", "on", "off"):
            raise HTTPException(status_code=400, detail="gleaning_mode invalide.")

        report = audit_cache.get_report(force_refresh=True)
        docs = report.get("documents") or []
        summary = report.get("summary") or {}
        cad_drift = report.get("cad_drift") or {}
        stale_pngs = bool((cad_drift.get("svg_freshness") or {}).get("stale_manifest_pngs"))
        index_script = Path(__file__).resolve().parent / "index_docs.py"

        cmd = [
            sys.executable,
            str(index_script),
        ]
        target_rels: list[str] = []
        effective_provider = req.provider

        if req.mode == "incremental":
            okf_audit = validate_okf_corpus(Path(docs_root))
            repaired_links = 0
            okf_modified: list[str] = []
            okf_written_indexes: list[str] = []
            if okf_audit.get("broken_depends_on"):
                okf_maint = maintain_okf_hygiene(Path(docs_root), write=True)
                repaired_links = len(okf_maint.get("repaired") or [])
                okf_modified = list(okf_maint.get("modified_files") or [])
                okf_written_indexes = list(okf_maint.get("written_indexes") or [])
                if okf_modified:
                    with audit_cache._lock:
                        audit_cache._report = None
                    report = audit_cache.get_report(force_refresh=True)
                    docs = report.get("documents") or []
                    summary = report.get("summary") or {}

            target_rels = [
                str(d.get("rel_path"))
                for d in docs
                if d.get("action_kind") in ("auto_update", "auto_hygiene") and d.get("rel_path")
            ]
            needs_hygiene = (
                bool(summary.get("orphans_count") or 0)
                or stale_pngs
                or any(d.get("action_kind") == "auto_hygiene" for d in docs)
            )
            if not target_rels and not needs_hygiene:
                if repaired_links > 0:
                    return JSONResponse(
                        status_code=200,
                        content={
                            "status": "okf_repaired",
                            "mode": req.mode,
                            "files_count": len(okf_modified),
                            "files": okf_modified,
                            "repaired_links": repaired_links,
                            "written_indexes": okf_written_indexes,
                            "message": f"{repaired_links} lien(s) OKF depends_on repare(s) et index.md mis a jour (0 LLM).",
                        },
                    )
                return JSONResponse(
                    status_code=200,
                    content={
                        "status": "noop",
                        "mode": req.mode,
                        "files_count": 0,
                        "files": [],
                        "message": "Aucune anomalie auto-corrigeable (seulement actions manuelles CAO/Markdown ou base saine).",
                    },
                )
            cmd.extend(
                [
                    "--update",
                    "--with-hygiene",
                    "--provider",
                    effective_provider,
                    "--summary-mode",
                    req.summary_mode,
                    "--gleaning-mode",
                    req.gleaning_mode,
                    "--batch-size",
                    str(req.batch_size),
                ]
            )
            if req.mirror_backup:
                cmd.append("--mirror-backup")
        elif req.mode == "legacy_critical":
            target_rels = [
                str(d.get("rel_path"))
                for d in docs
                if d.get("priority") == "critical"
                and "LEGACY_1200_100" in (d.get("reasons") or [])
                and d.get("rel_path")
            ][: req.max_files]
            if not target_rels:
                return JSONResponse(
                    status_code=200,
                    content={
                        "status": "noop",
                        "mode": req.mode,
                        "files_count": 0,
                        "files": [],
                        "message": "Aucun document critique en ancien chunking LEGACY_1200_100.",
                    },
                )
            validated_rels = _validate_target_rel_paths(target_rels, Path(docs_root))
            target_rels = validated_rels
            cmd.extend(
                [
                    "--provider",
                    effective_provider,
                    "--summary-mode",
                    req.summary_mode,
                    "--gleaning-mode",
                    req.gleaning_mode,
                    "--batch-size",
                    str(req.batch_size),
                ]
            )
            if req.mirror_backup:
                cmd.append("--mirror-backup")
            cmd.extend(["--files", *validated_rels])
        else:
            syntax_reasons = {
                "BROKEN_DELIMITERS",
                "SYNTAX_ERRORS_EXTRACT",
                "ZERO_ENTITIES",
                "ZERO_RELATIONS",
            }
            target_rels = [
                str(d.get("rel_path"))
                for d in docs
                if (set(d.get("reasons") or []) & syntax_reasons) and d.get("rel_path")
            ][: req.max_files]
            if not target_rels:
                return JSONResponse(
                    status_code=200,
                    content={
                        "status": "noop",
                        "mode": req.mode,
                        "files_count": 0,
                        "files": [],
                        "message": "Aucun document avec erreur syntaxique ou entites nulles.",
                    },
                )
            validated_rels = _validate_target_rel_paths(target_rels, Path(docs_root))
            target_rels = validated_rels
            effective_provider = "ollama" if req.provider == "auto" else req.provider
            cmd.extend(
                [
                    "--provider",
                    effective_provider,
                    "--summary-mode",
                    req.summary_mode,
                    "--gleaning-mode",
                    req.gleaning_mode,
                    "--batch-size",
                    str(req.batch_size),
                    "--no-cache",
                ]
            )
            if req.mirror_backup:
                cmd.append("--mirror-backup")
            cmd.extend(["--files", *validated_rels])

        if not req.keep_awake:
            cmd.append("--no-keep-awake")

        env = os.environ.copy()
        env["RAG_DB_PATH"] = str(db_path)
        proc = subprocess.Popen(cmd, env=env, cwd=str(docs_root))
        power_state = power_ctrl.register_job(
            proc,
            label=f"Auto-Heal ({req.mode})",
            keep_awake=req.keep_awake,
            sleep_after=req.sleep_after,
        )
        return JSONResponse(
            status_code=202,
            content={
                "status": "started",
                "mode": req.mode,
                "pid": proc.pid,
                "files_count": len(target_rels),
                "files": target_rels,
                "provider": effective_provider,
                "summary_mode": req.summary_mode,
                "gleaning_mode": req.gleaning_mode,
                "batch_size": req.batch_size,
                "mirror_backup": req.mirror_backup,
                "power": power_state,
            },
        )

    @app.post("/api/actions/hygiene")
    def api_action_hygiene(req: HygieneRequest) -> JSONResponse:
        live = detect_live_indexing_status(db_path=db_path, log_path=log_path)
        if live["indexing_active"] or is_indexing_lock_active(Path(db_path)):
            raise HTTPException(
                status_code=409,
                detail="Une indexation RAG est deja en cours. Maintenance bloquee par securite.",
            )
        repair_script = Path(__file__).resolve().parent / "repair_db_sync.py"
        cmd = [
            sys.executable,
            str(repair_script),
            "--db-path",
            str(db_path),
            "--docs-root",
            str(docs_root),
        ]
        if req.full_hygiene:
            cmd.append("--full-hygiene")
        if not req.dry_run:
            cmd.extend(["--apply", "--no-backup"])
        if req.sync_mirror:
            cmd.append("--sync-mirror")

        env = os.environ.copy()
        env["RAG_DB_PATH"] = str(db_path)
        proc = subprocess.Popen(cmd, env=env, cwd=str(docs_root))
        power_state = power_ctrl.register_job(
            proc,
            label="Hygiene & Miroir Drive",
            keep_awake=req.keep_awake,
            sleep_after=req.sleep_after,
        )
        return JSONResponse(
            status_code=202,
            content={
                "status": "started",
                "pid": proc.pid,
                "dry_run": req.dry_run,
                "full_hygiene": req.full_hygiene,
                "sync_mirror": req.sync_mirror,
                "power": power_state,
            },
        )

    @app.get("/api/engines/status")
    def api_engines_status() -> JSONResponse:
        return JSONResponse(get_engines_status(db_path=db_path, log_path=log_path))

    @app.post("/api/engines/ollama/unload")
    def api_engines_ollama_unload(req: UnloadOllamaRequest) -> JSONResponse:
        _assert_llm_ready_for_interactive_use()
        res = unload_ollama_models(req.models or None)
        return JSONResponse(res)

    @app.post("/api/engines/searxng/start")
    def api_engines_searxng_start() -> JSONResponse:
        try:
            return JSONResponse(start_searxng())
        except RuntimeError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/engines/searxng/stop")
    def api_engines_searxng_stop() -> JSONResponse:
        return JSONResponse(stop_searxng())

    @app.post("/api/web/search")
    def api_web_search(req: WebSearchRequest) -> JSONResponse:
        res = search_searxng(
            req.query,
            max_results=req.max_results,
            categories=req.categories,
            fetch_pages=req.fetch_pages,
        )
        if not res.get("available"):
            raise HTTPException(
                status_code=502,
                detail=str(res.get("error") or "SearXNG local injoignable."),
            )
        return JSONResponse(res)

    @app.post("/api/chat/stream")
    def api_chat_stream(req: ChatStreamRequest) -> StreamingResponse:
        _assert_llm_ready_for_interactive_use()
        try:
            target = resolve_profile_target(
                req.profile,
                custom_url=req.custom_url,
                custom_model=req.custom_model,
                thinking=req.thinking,
            )
            ctx_info = build_chat_context(
                query=req.query,
                context_mode=req.context_mode,
                docs_root=docs_root,
                db_path=db_path,
                searcher=searcher,
                target_rel_path=req.target_rel_path,
                top_k=req.top_k,
                use_web=req.use_web,
                web_max_results=req.web_max_results,
                web_categories=req.web_categories,
                web_fetch_pages=req.web_fetch_pages,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


        messages: list[dict[str, Any]] = [{"role": "system", "content": build_system_prompt(use_web=req.use_web)}]
        for prev in req.history[-8:]:
            messages.append({"role": prev.role, "content": prev.content})
        user_content = (
            f"Contexte D-Bot recupere (mode={ctx_info['mode']}, web={req.use_web}) :\n{ctx_info['context_text']}\n\nQuestion :\n{req.query}"
            if ctx_info.get("context_text")
            else req.query
        )
        messages.append({"role": "user", "content": user_content})

        def _sse_gen() -> Any:
            graph_sum = ctx_info.get("graph_summary") or ""
            graph_entities: list[str] = []
            for ln in graph_sum.splitlines():
                if ln.startswith("- ") and " -> " not in ln:
                    ent_name = ln[2:].split(" : ", 1)[0].strip()
                    if ent_name and ent_name not in graph_entities:
                        graph_entities.append(ent_name)
            ctx_payload = {
                "mode": ctx_info["mode"],
                "sources": ctx_info.get("sources") or [],
                "web_sources": ctx_info.get("web_sources") or [],
                "web_error": ctx_info.get("web_error"),
                "graph_summary": graph_sum,
                "graph_entities": graph_entities,
            }
            yield f"event: context\ndata: {json.dumps(ctx_payload, ensure_ascii=False)}\n\n"
            for ev in stream_llm_chat(target=target, messages=messages, max_tokens=req.max_tokens):
                ev_type = str(ev.get("type") or "token")
                yield f"event: {ev_type}\ndata: {json.dumps(ev, ensure_ascii=False)}\n\n"

        return StreamingResponse(_sse_gen(), media_type="text/event-stream")

    @app.get("/api/vlm/snapshots")
    def api_vlm_snapshots() -> JSONResponse:
        return JSONResponse(
            list_visual_snapshots(
                snapshots_root=snapshots_root,
                fallback_snapshots_root=fallback_snapshots_root,
                extra_snapshot_roots=extra_snapshot_roots,
            )
        )

    @app.get("/api/vlm/snapshot-image")
    def api_vlm_snapshot_image(rel_path: str = Query(..., min_length=1)) -> Response:
        try:
            img_path = resolve_snapshot_path(
                rel_path,
                snapshots_root=snapshots_root,
                fallback_snapshots_root=fallback_snapshots_root,
                extra_snapshot_roots=extra_snapshot_roots,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        ext = img_path.suffix.lower()
        media = "image/png" if ext == ".png" else ("image/webp" if ext == ".webp" else "image/jpeg")
        return Response(content=img_path.read_bytes(), media_type=media)

    @app.post("/api/vlm/physcad-capture")
    def api_vlm_physcad_capture() -> JSONResponse:
        try:
            cap = capture_physcad_live_view()
            return JSONResponse(cap)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"PhysCAD MCP indisponible : {exc}") from exc

    @app.get("/api/cad/physcad/job-status")
    def api_cad_physcad_job_status() -> JSONResponse:
        with physcad_job_lock:
            snap = dict(physcad_job_state)
            snap["log_tail"] = list(physcad_job_state.get("log_tail") or [])
            if physcad_job_state.get("just_finished"):
                physcad_job_state["just_finished"] = False
        return JSONResponse(snap)

    @app.post("/api/cad/physcad/run")
    def api_cad_physcad_run(req: PhyscadJobRequest) -> JSONResponse:
        if req.action not in ("audit", "export_rebuild", "snapshot"):
            raise HTTPException(status_code=400, detail="Action PhysCAD invalide.")
        bridge_dir = Path(docs_root) / "Code" / "scripts" / "physcad_bridge"
        cmds: list[tuple[list[str], dict[str, str] | None]] = []
        sub_id = req.sub
        if req.action == "audit":
            cmds.append(([sys.executable, str(bridge_dir / "08_audit_physcad.py"), "--sub", sub_id], None))
        elif req.action == "export_rebuild":
            cmds.append(([sys.executable, str(bridge_dir / "09_export_sovereign_physcad.py"), "--sub", sub_id], None))
            cmds.append(
                (
                    [_FREECAD_CMD_BIN, str(bridge_dir / "10_rebuild_freecad_sovereign.py")],
                    {**os.environ, "DBOT_REBUILD_SUB": sub_id},
                )
            )
        else:
            rev = req.rev.strip()
            if not _PHYSCAD_REV_RE.match(rev):
                raise HTTPException(
                    status_code=400,
                    detail="Revision invalide (format attendu : v1, v58 ou v58_jalon).",
                )
            note = _PHYSCAD_CTRL_RE.sub(" ", req.note or "").strip()[:240]
            cmds.append(
                (
                    [
                        sys.executable,
                        str(bridge_dir / "11_snapshot_physcad.py"),
                        "--sub",
                        sub_id,
                        "--rev",
                        rev,
                        "--note",
                        note or f"Snapshot jalon {sub_id} {rev} depuis RAG UI",
                        "--mode",
                        "both",
                        "--verify",
                    ],
                    None,
                )
            )

        with physcad_job_lock:
            if physcad_job_state["running"]:
                raise HTTPException(
                    status_code=409,
                    detail=f"Un job PhysCAD ({physcad_job_state['action']}) est deja en cours.",
                )
            physcad_job_state.update(
                {
                    "running": True,
                    "action": req.action,
                    "started_at": datetime.now(timezone.utc).strftime("%H:%M:%S"),
                    "finished_at": "",
                    "returncode": None,
                    "log_tail": [f"Execution : {req.action}"],
                    "just_finished": False,
                }
            )

        def _worker() -> None:
            rc_final = 0
            try:
                for cmd, cmd_env in cmds:
                    with physcad_job_lock:
                        physcad_job_state["log_tail"].append(f"> {' '.join(cmd)}")
                        physcad_job_state["log_tail"] = physcad_job_state["log_tail"][-40:]
                    proc = subprocess.Popen(
                        cmd,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        text=True,
                        cwd=str(docs_root),
                        env=cmd_env,
                        shell=False,
                    )
                    assert proc.stdout is not None
                    for line in proc.stdout:
                        clean = line.rstrip("\r\n")
                        if not clean:
                            continue
                        with physcad_job_lock:
                            physcad_job_state["log_tail"].append(clean[:240])
                            physcad_job_state["log_tail"] = physcad_job_state["log_tail"][-40:]
                    rc = proc.wait()
                    if rc != 0:
                        rc_final = rc
                        break
            except Exception as exc:
                rc_final = 1
                with physcad_job_lock:
                    physcad_job_state["log_tail"].append(f"Erreur execution : {exc}")
                    physcad_job_state["log_tail"] = physcad_job_state["log_tail"][-40:]
            finally:
                with physcad_job_lock:
                    physcad_job_state["running"] = False
                    physcad_job_state["finished_at"] = datetime.now(timezone.utc).strftime("%H:%M:%S")
                    physcad_job_state["returncode"] = rc_final
                    physcad_job_state["just_finished"] = True
                if rc_final == 0:
                    try:
                        audit_cache.get_report(force_refresh=True)
                    except Exception:
                        pass

        threading.Thread(target=_worker, daemon=True).start()
        return JSONResponse(status_code=202, content={"status": "started", "action": req.action})

    @app.post("/api/vlm/analyze")
    def api_vlm_analyze(req: VlmAnalyzeRequest) -> JSONResponse:
        _assert_llm_ready_for_interactive_use()
        if not req.snapshot_rel_path and not req.image_b64:
            raise HTTPException(status_code=400, detail="Fournissez snapshot_rel_path ou image_b64.")
        try:
            target = resolve_profile_target(req.profile, thinking=req.thinking)
            if req.snapshot_rel_path:
                img_path = resolve_snapshot_path(
                    req.snapshot_rel_path,
                    snapshots_root=snapshots_root,
                    fallback_snapshots_root=fallback_snapshots_root,
                    extra_snapshot_roots=extra_snapshot_roots,
                )
                img_b64 = encode_image_file_b64(img_path)
                img_label = req.snapshot_rel_path
            else:
                img_b64 = str(req.image_b64 or "").strip()
                img_label = "image_importee"
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


        cad_ctx = (
            build_vlm_cad_context(
                docs_root=docs_root,
                searcher=searcher,
                query_hint=f"{img_label} {req.prompt}",
            )
            if req.include_cad_context
            else {"cad_context": "", "rag_context": "", "sources": []}
        )
        user_txt = (
            f"Analyse visuelle CAO/FEA pour : {img_label}\n"
            + (f"\nMetriques JSON CAO associees :\n{cad_ctx['cad_context']}\n" if cad_ctx.get("cad_context") else "")
            + (f"\nExtraits RAG associes :\n{cad_ctx['rag_context']}\n" if cad_ctx.get("rag_context") else "")
            + f"\nConsigne utilisateur :\n{req.prompt}"
        )
        messages = [
            {"role": "system", "content": DBOT_SYSTEM_PROMPT_BASE},
            {"role": "user", "content": user_txt},
        ]
        try:
            res = complete_llm_chat(
                target=target,
                messages=messages,
                images_b64=[img_b64],
                max_tokens=req.max_tokens,
            )
        except Exception as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

        return JSONResponse(
            {
                "image_label": img_label,
                "model": res["metrics"]["model"],
                "answer": res["answer"],
                "thinking": res.get("thinking") or "",
                "mcmaster_refs": res.get("mcmaster_refs") or [],
                "has_dollar_or_latex": bool(res.get("has_dollar_or_latex")),
                "metrics": res["metrics"],
                "sources": cad_ctx.get("sources") or [],
            }
        )

    @app.post("/api/cad/diagnose")
    def api_cad_diagnose(req: CadDiagnoseRequest) -> JSONResponse:
        _assert_llm_ready_for_interactive_use()
        try:
            target = resolve_profile_target(req.profile, thinking=req.thinking)
            messages = build_cad_drift_messages(
                mode=req.mode,
                rel_path=req.rel_path,
                drift_item=req.drift_item,
                docs_root=docs_root,
            )
            res = complete_llm_chat(target=target, messages=messages, max_tokens=1600)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        except Exception as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        return JSONResponse(
            {
                "mode": req.mode,
                "rel_path": req.rel_path,
                "model": res["metrics"]["model"],
                "answer": res["answer"],
                "thinking": res.get("thinking") or "",
                "mcmaster_refs": res.get("mcmaster_refs") or [],
                "has_dollar_or_latex": bool(res.get("has_dollar_or_latex")),
                "metrics": res["metrics"],
            }
        )

    @app.post("/api/antigravity/dispatch")
    def api_antigravity_dispatch(req: AntigravityDispatchRequest) -> JSONResponse:
        if req.scope == "impact_all":
            impact_report = compute_impact_report(
                docs_root=Path(docs_root),
                state_path=impact_state_path,
            )
            pending_list = [
                str(t.get("rel_path"))
                for t in (impact_report.get("impacted_targets") or [])
                if t.get("status") == "pending" and t.get("rel_path")
            ]
            if not pending_list:
                return JSONResponse(
                    {
                        "dispatched": False,
                        "mode": "noop",
                        "api_available": False,
                        "conversation_id": "",
                        "title": "Propagation d'Impact D-Bot",
                        "targets": [],
                        "alerts_count": 0,
                        "prompt": "",
                        "message": "Aucun document cible en attente dans la file d'impact.",
                    }
                )
            res = dispatch_to_antigravity(
                title=f"Propagation d'Impact D-Bot ({len(pending_list)} cible(s))",
                prompt=str(impact_report.get("brief_text") or ""),
                model=req.model,
                tags=["rag-studio", "scope-impact_all"],
                launch=req.launch,
            )
            res["targets"] = pending_list
            res["alerts_count"] = len(pending_list)
            return JSONResponse(res)

        report = audit_cache.get_report(force_refresh=False)
        try:
            built = build_antigravity_dispatch_prompt(
                report=report,
                rel_paths=req.rel_paths,
                scope=req.scope,
                docs_root=docs_root,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


        if not built["targets"]:
            return JSONResponse(
                {
                    "dispatched": False,
                    "mode": "noop",
                    "api_available": False,
                    "conversation_id": "",
                    "title": built["title"],
                    "targets": [],
                    "alerts_count": 0,
                    "prompt": "",
                    "message": "Aucune anomalie manuelle/CAO a envoyer a Antigravity.",
                }
            )

        res = dispatch_to_antigravity(
            title=built["title"],
            prompt=built["prompt"],
            model=req.model,
            tags=["rag-studio", f"scope-{req.scope}"],
            launch=req.launch,
        )
        res["targets"] = built["targets"]
        res["alerts_count"] = built["alerts_count"]
        return JSONResponse(res)

    @app.get("/api/arena/questions")
    def api_arena_questions() -> JSONResponse:
        return JSONResponse(load_arena_questions(benchmark_path=benchmark_path))

    @app.post("/api/arena/run")
    def api_arena_run(req: ArenaRunRequest) -> JSONResponse:
        _assert_llm_ready_for_interactive_use()
        try:
            resolved_targets = [
                resolve_profile_target(
                    t.profile,
                    custom_url=t.custom_url,
                    custom_model=t.custom_model,
                    thinking=t.thinking,
                )
                for t in req.targets
            ]
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        out = run_arena_comparison(
            question=req.question,
            targets=resolved_targets,
            use_rag=req.use_rag,
            context_mode=req.context_mode,
            unload_ollama_between=req.unload_ollama_between,
            docs_root=docs_root,
            db_path=db_path,
            searcher=searcher,
            use_web=req.use_web,
            expected_token=req.expected_token,
            max_tokens=req.max_tokens,
        )
        return JSONResponse(out)

    @app.get("/api/graph/search")
    def api_graph_search(
        q: str = Query(default=""),
        limit: int = Query(default=25, ge=1, le=100),
    ) -> JSONResponse:
        try:
            return JSONResponse({"items": graph_explorer.search_entities(q, limit=limit)})
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.get("/api/graph/blast-radius")
    def api_graph_blast_radius(
        entity: str = Query(..., min_length=1),
        hops: int = Query(default=1, ge=1, le=4),
        max_nodes: int = Query(default=120, ge=10, le=400),
        hide_stop_hubs: bool = Query(default=True),
        include_variants: bool = Query(default=True),
        doc_levels: str = Query(default=""),
        entity_types: str = Query(default=""),
        ranking: str = Query(default="bfs"),
    ) -> JSONResponse:
        try:
            levels = [x.strip() for x in doc_levels.split(",") if x.strip()] or None
            etypes = [x.strip() for x in entity_types.split(",") if x.strip()] or None
            return JSONResponse(
                graph_explorer.get_blast_radius(
                    entity,
                    hops=hops,
                    max_nodes=max_nodes,
                    hide_stop_hubs=hide_stop_hubs,
                    include_variants=include_variants,
                    doc_levels=levels,
                    entity_types=etypes,
                    ranking=ranking,
                )
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.get("/api/graph/path")
    def api_graph_path(
        source: str = Query(..., min_length=1),
        target: str = Query(..., min_length=1),
        hide_stop_hubs: bool = Query(default=True),
        max_paths: int = Query(default=3, ge=1, le=6),
    ) -> JSONResponse:
        try:
            return JSONResponse(
                graph_explorer.get_shortest_path(
                    source,
                    target,
                    hide_stop_hubs=hide_stop_hubs,
                    max_paths=max_paths,
                )
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.get("/api/graph/macro")
    def api_graph_macro() -> JSONResponse:
        try:
            return JSONResponse(graph_explorer.get_macro_domain_graph())
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.get("/api/graph/duplicates")
    def api_graph_duplicates(
        mode: str = Query(default="all", pattern="^(all|syntactic|semantic)$"),
        min_exclusive: int = Query(default=1, ge=0, le=50),
        limit: int = Query(default=60, ge=5, le=200),
        semantic_threshold: float = Query(default=0.91, ge=0.7, le=0.99),
    ) -> JSONResponse:
        try:
            return JSONResponse(
                graph_explorer.list_fragmentation_clusters(
                    mode=mode,
                    min_exclusive=min_exclusive,
                    limit=limit,
                    semantic_threshold=semantic_threshold,
                )
            )
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/graph/compare")
    def api_graph_compare(req: GraphCompareRequest) -> JSONResponse:
        try:
            return JSONResponse(
                graph_explorer.compare_entities(
                    req.entities, max_neighbors_per_side=req.max_neighbors_per_side
                )
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.get("/api/graph/aliases")
    def api_graph_aliases_get() -> JSONResponse:
        return JSONResponse(graph_explorer.get_aliases_state())

    @app.post("/api/graph/aliases")
    def api_graph_aliases_post(req: AliasUpdateRequest) -> JSONResponse:
        try:
            return JSONResponse(
                graph_explorer.update_aliases(
                    action=req.action, source=req.source, target=req.target
                )
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


    @app.post("/api/actions/merge-aliases")
    def api_action_merge_aliases(req: MergeAliasesRequest) -> JSONResponse:
        if req.dry_run:
            try:
                res = merge_graph_entities(
                    Path(db_path),
                    include_syntactic=req.include_syntactic,
                    aliases_path=graph_explorer.aliases_path,
                    apply=False,
                    reembed=req.reembed,
                )
                return JSONResponse(res)
            except Exception as exc:
                raise HTTPException(status_code=500, detail=str(exc)) from exc

        live = detect_live_indexing_status(db_path=db_path, log_path=log_path)
        if live["indexing_active"] or is_indexing_lock_active(Path(db_path)):
            raise HTTPException(
                status_code=409,
                detail="Une indexation RAG est active (.indexing.lock). Fusion bloquee par securite.",
            )
        repair_script = Path(__file__).resolve().parent / "repair_db_sync.py"
        cmd = [
            sys.executable,
            str(repair_script),
            "--db-path",
            str(db_path),
            "--docs-root",
            str(docs_root),
            "--merge-aliases",
            "--aliases-file",
            str(graph_explorer.aliases_path),
            "--apply",
        ]
        if not req.make_backup:
            cmd.append("--no-backup")
        if not req.include_syntactic:
            cmd.append("--aliases-only")
        if not req.reembed:
            cmd.append("--no-reembed")
        if req.sync_mirror:
            cmd.append("--sync-mirror")

        env = os.environ.copy()
        env["RAG_DB_PATH"] = str(db_path)
        proc = subprocess.Popen(cmd, env=env, cwd=str(docs_root))
        power_state = power_ctrl.register_job(
            proc,
            label="Fusion Alias Graphe",
            keep_awake=req.keep_awake,
            sleep_after=req.sleep_after,
        )
        return JSONResponse(
            status_code=202,
            content={
                "status": "started",
                "pid": proc.pid,
                "include_syntactic": req.include_syntactic,
                "sync_mirror": req.sync_mirror,
                "make_backup": req.make_backup,
                "power": power_state,
            },
        )

    return app


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Serveur Web local de monitoring qualite RAG D-Bot (FastAPI)"
    )
    parser.add_argument("--host", default="127.0.0.1", help="Adresse bind locale (defaut: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Port HTTP local (defaut: 8765)")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--docs-root", type=Path, default=DEFAULT_DOCS_ROOT)
    parser.add_argument("--snapshots-root", type=Path, default=DEFAULT_SNAPSHOTS_ROOT)
    parser.add_argument("--ttl", type=float, default=20.0, help="Cache audit en secondes")
    return parser


def main() -> int:
    args = build_arg_parser().parse_args()
    app = create_app(
        db_path=args.db_path,
        docs_root=args.docs_root,
        snapshots_root=args.snapshots_root,
        cache_ttl_s=args.ttl,
    )
    print(f"D-Bot RAG Quality Monitor pret sur http://{args.host}:{args.port}")
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
