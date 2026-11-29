#!/opt/homebrew/bin/python3.11
"""
Assainissement chirurgical, deduplication et compaction de la base LightRAG D-Bot.

Fonctionnalites :
- Elagage des chunks orphelins dans GraphML, entity_chunks, relation_chunks et NanoVectorDB
- Deduplication des documents actifs (y compris entrees 'unknown_source' avec en-tete Fichier:)
- Purge des documents supprimes ou desormais exclus (ex. Code/rag/*.py, *test*.py)
- Compaction de kv_store_llm_response_cache.json (suppression des entrees extract orphelines)
- Synchronisation optionnelle vers le miroir de sauvegarde Google Drive
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import networkx as nx
import numpy as np

_RAG_DIR = str(Path(__file__).resolve().parent)
if _RAG_DIR not in sys.path:
    sys.path.insert(0, _RAG_DIR)

from agent_indexing import IndexingFileLock  # noqa: E402
from rag_chunking import (  # noqa: E402
    collect_docs_files,
    compute_normalized_sha256,
)
from rag_graph_explorer import (  # noqa: E402
    DEFAULT_ALIASES_PATH,
    load_entity_aliases,
    normalize_entity_key,
    pick_canonical_name,
)
from rag_runtime import (  # noqa: E402
    DEFAULT_EMBED_MODEL,
    DEFAULT_FASTEMBED_CACHE_DIR,
    build_embed_model,
    embed_texts_chunked,
    resolve_default_db_path,
    sync_db_to_backup_mirror,
)
from source_key_utils import (  # noqa: E402
    build_active_source_aliases,
    build_claimed_source_map,
    build_rag_source_key,
    build_section_source_key,
    canonical_source_name,
    extract_rel_path,
    extract_section_key,
)

DEFAULT_DB_PATH = resolve_default_db_path()
DEFAULT_DOCS_ROOT = "/Users/Shared/Mon Google Drive Physique/Documentation"
SEP = "<SEP>"


def _atomic_write_text(target: Path, content: str) -> None:
    """Ecrit un fichier texte de maniere atomique dans le meme repertoire."""
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.", dir=str(target.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
        tmp_path.replace(target)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise


def _atomic_write_json(target: Path, payload: object, indent: int | None = None) -> None:
    """Serialise et ecrit un fichier JSON de maniere atomique."""
    text = json.dumps(payload, ensure_ascii=False, indent=indent)
    _atomic_write_text(target, text)


def _load_json_dict(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    return raw if isinstance(raw, dict) else {}


def _prune_sep_ids(raw: str | None, valid_chunks: set[str]) -> list[str]:
    """Filtre une chaine d'IDs separes par <SEP> en preservant l'ordre sans doublons."""
    if not raw:
        return []
    seen: set[str] = set()
    kept: list[str] = []
    for cid in str(raw).split(SEP):
        if cid and cid in valid_chunks and cid not in seen:
            seen.add(cid)
            kept.append(cid)
    return kept


def _load_valid_chunk_ids(db_path: Path) -> tuple[set[str], int, int]:
    """Charge l'intersection exacte des chunks presentes dans text_chunks et vdb_chunks."""
    tc_raw = json.loads((db_path / "kv_store_text_chunks.json").read_text(encoding="utf-8"))
    vdb_raw = json.loads((db_path / "vdb_chunks.json").read_text(encoding="utf-8"))
    tc_ids = set(tc_raw.keys())
    vdb_ids = {row["__id__"] for row in vdb_raw.get("data", [])}
    return tc_ids & vdb_ids, len(tc_ids), len(vdb_ids)


def _parse_weight(raw: Any, default: float = 1.0) -> float:
    """Convertit un poids GraphML en float strict (requis par LightRAG operate.py)."""
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return float(raw)
    try:
        return float(str(raw).strip())
    except (TypeError, ValueError):
        return float(default)


def _parse_created_at(values: list[Any], default_ts: int) -> int:
    """Extrait le plus ancien timestamp entier valide (>= 0), sinon default_ts."""
    parsed: list[int] = []
    for raw in values:
        if isinstance(raw, bool) or raw is None:
            continue
        if isinstance(raw, int):
            if raw > 0:
                parsed.append(raw)
            continue
        if isinstance(raw, float):
            if raw > 0:
                parsed.append(int(raw))
            continue
        s = str(raw).strip()
        if not s:
            continue
        try:
            v = int(float(s))
            if v > 0:
                parsed.append(v)
        except (TypeError, ValueError):
            continue
    return min(parsed) if parsed else int(default_ts)


def _normalize_graphml_attr_types(graph: nx.Graph, default_ts: int | None = None) -> int:
    """Garantit weight: float et created_at: int sur tout GraphML (evite TypeError float+str dans LightRAG)."""
    fallback_ts = int(default_ts if default_ts is not None else time.time())
    changed = 0
    for _, attrs in graph.nodes(data=True):
        cur_ca = attrs.get("created_at")
        if type(cur_ca) is not int or cur_ca <= 0:
            attrs["created_at"] = _parse_created_at([cur_ca], fallback_ts)
            changed += 1
    for _, _, attrs in graph.edges(data=True):
        cur_w = attrs.get("weight")
        if type(cur_w) is not float:
            attrs["weight"] = _parse_weight(cur_w, 1.0)
            changed += 1
        cur_ca = attrs.get("created_at")
        if type(cur_ca) is not int or cur_ca <= 0:
            attrs["created_at"] = _parse_created_at([cur_ca], fallback_ts)
            changed += 1
    return changed


def _repair_graphml(db_path: Path, valid_chunks: set[str], apply: bool) -> dict[str, int]:
    """Elague les source_id orphelins, normalise les types GraphML et supprime les noeuds/aretes vides."""
    graph_path = db_path / "graph_chunk_entity_relation.graphml"
    if not graph_path.is_file():
        return {
            "removed_nodes": 0,
            "pruned_nodes": 0,
            "kept_nodes": 0,
            "removed_edges": 0,
            "pruned_edges": 0,
            "kept_edges": 0,
            "normalized_types": 0,
        }
    graph = nx.read_graphml(graph_path)

    nodes_to_remove: list[str] = []
    pruned_nodes = 0
    for node_id, attrs in graph.nodes(data=True):
        raw_src = attrs.get("source_id", "")
        raw_list = [c for c in str(raw_src).split(SEP) if c]
        kept = _prune_sep_ids(raw_src, valid_chunks)
        if not kept:
            nodes_to_remove.append(node_id)
        elif kept != raw_list:
            pruned_nodes += 1
            attrs["source_id"] = SEP.join(kept)

    removed_node_set = set(nodes_to_remove)
    edges_to_remove: list[tuple] = []
    pruned_edges = 0
    for u, v, attrs in graph.edges(data=True):
        if u in removed_node_set or v in removed_node_set:
            edges_to_remove.append((u, v))
            continue
        raw_src = attrs.get("source_id", "")
        raw_list = [c for c in str(raw_src).split(SEP) if c]
        kept = _prune_sep_ids(raw_src, valid_chunks)
        if not kept:
            edges_to_remove.append((u, v))
        elif kept != raw_list:
            pruned_edges += 1
            attrs["source_id"] = SEP.join(kept)

    graph.remove_edges_from(edges_to_remove)
    graph.remove_nodes_from(nodes_to_remove)
    normalized_types = _normalize_graphml_attr_types(graph)

    if apply and (nodes_to_remove or edges_to_remove or pruned_nodes or pruned_edges or normalized_types > 0):
        fd, tmp_name = tempfile.mkstemp(prefix=".graphml.", dir=str(db_path))
        os.close(fd)
        tmp_path = Path(tmp_name)
        try:
            nx.write_graphml(graph, tmp_path)
            tmp_path.replace(graph_path)
        except Exception:
            if tmp_path.exists():
                tmp_path.unlink()
            raise

    return {
        "removed_nodes": len(nodes_to_remove),
        "pruned_nodes": pruned_nodes,
        "kept_nodes": graph.number_of_nodes(),
        "removed_edges": len(edges_to_remove),
        "pruned_edges": pruned_edges,
        "kept_edges": graph.number_of_edges(),
        "normalized_types": normalized_types,
    }


def _repair_kv_chunks(file_path: Path, valid_chunks: set[str], apply: bool) -> dict[str, int]:
    """Filtre chunk_ids dans kv_store_entity_chunks.json ou kv_store_relation_chunks.json."""
    if not file_path.is_file():
        return {"removed": 0, "pruned": 0, "kept": 0}
    store = json.loads(file_path.read_text(encoding="utf-8"))
    cleaned: dict = {}
    removed = 0
    pruned = 0

    for key, val in store.items():
        if isinstance(val, dict):
            orig = list(val.get("chunk_ids", []))
            kept = [c for c in dict.fromkeys(orig) if c in valid_chunks]
            if not kept:
                removed += 1
                continue
            if kept != orig or val.get("count") != len(kept):
                pruned += 1
                val = dict(val)
                val["chunk_ids"] = kept
                val["count"] = len(kept)
            cleaned[key] = val
        elif isinstance(val, list):
            kept = [c for c in dict.fromkeys(val) if c in valid_chunks]
            if not kept:
                removed += 1
                continue
            if kept != val:
                pruned += 1
            cleaned[key] = kept

    if apply and (removed > 0 or pruned > 0):
        _atomic_write_json(file_path, cleaned)

    return {"removed": removed, "pruned": pruned, "kept": len(cleaned)}


def _repair_vdb(file_path: Path, valid_chunks: set[str], apply: bool) -> dict[str, int]:
    """Synchronise un index NanoVectorDB JSON en preservant exactement la matrice float32."""
    if not file_path.is_file():
        return {"removed": 0, "pruned": 0, "kept": 0}
    raw = json.loads(file_path.read_text(encoding="utf-8"))
    dim = int(raw["embedding_dim"])
    rows = raw.get("data", [])
    matrix = np.frombuffer(base64.b64decode(raw["matrix"]), dtype=np.float32).reshape(-1, dim)
    if len(rows) != matrix.shape[0]:
        raise RuntimeError(
            f"Incoherence matrice dans {file_path.name}: len(data)={len(rows)} vs matrix={matrix.shape[0]}"
        )

    keep_indices: list[int] = []
    kept_rows: list[dict] = []
    removed = 0
    pruned = 0

    for idx, row in enumerate(rows):
        raw_src = row.get("source_id", "")
        raw_list = [c for c in str(raw_src).split(SEP) if c]
        kept = _prune_sep_ids(raw_src, valid_chunks)
        if not kept:
            removed += 1
            continue
        if kept != raw_list:
            pruned += 1
            row = dict(row)
            row["source_id"] = SEP.join(kept)
        keep_indices.append(idx)
        kept_rows.append(row)

    new_matrix = matrix[keep_indices] if keep_indices else np.empty((0, dim), dtype=np.float32)
    if new_matrix.shape != (len(kept_rows), dim):
        raise RuntimeError(f"Erreur shape apres filtrage sur {file_path.name}")

    if apply and (removed > 0 or pruned > 0):
        updated = {
            **raw,
            "data": kept_rows,
            "matrix": base64.b64encode(np.ascontiguousarray(new_matrix, dtype=np.float32).tobytes()).decode(),
        }
        _atomic_write_json(file_path, updated)

    return {"removed": removed, "pruned": pruned, "kept": len(kept_rows)}


def _prune_vdb_chunks(
    file_path: Path,
    kept_chunk_ids: set[str],
    repaired_chunk_fps: dict[str, str],
    apply: bool,
) -> dict[str, int]:
    """Filtre vdb_chunks.json sur les chunks survivants tout en preservant la matrice float32."""
    if not file_path.is_file():
        return {"removed": 0, "updated_fp": 0, "kept": 0}
    raw = json.loads(file_path.read_text(encoding="utf-8"))
    dim = int(raw["embedding_dim"])
    rows = raw.get("data", [])
    matrix = np.frombuffer(base64.b64decode(raw["matrix"]), dtype=np.float32).reshape(-1, dim)
    if len(rows) != matrix.shape[0]:
        raise RuntimeError(
            f"Incoherence matrice dans {file_path.name}: len(data)={len(rows)} vs matrix={matrix.shape[0]}"
        )

    keep_indices: list[int] = []
    kept_rows: list[dict] = []
    removed = 0
    updated_fp = 0

    for idx, row in enumerate(rows):
        cid = str(row.get("__id__", ""))
        if cid not in kept_chunk_ids:
            removed += 1
            continue
        new_fp = repaired_chunk_fps.get(cid)
        if new_fp and row.get("file_path") != new_fp:
            row = dict(row)
            row["file_path"] = new_fp
            updated_fp += 1
        keep_indices.append(idx)
        kept_rows.append(row)

    new_matrix = matrix[keep_indices] if keep_indices else np.empty((0, dim), dtype=np.float32)
    if new_matrix.shape != (len(kept_rows), dim):
        raise RuntimeError(f"Erreur shape apres filtrage sur {file_path.name}")

    if apply and (removed > 0 or updated_fp > 0):
        updated = {
            **raw,
            "data": kept_rows,
            "matrix": base64.b64encode(np.ascontiguousarray(new_matrix, dtype=np.float32).tobytes()).decode(),
        }
        _atomic_write_json(file_path, updated)

    return {"removed": removed, "updated_fp": updated_fp, "kept": len(kept_rows)}


def _resolve_doc_rel_map(
    ds_map: dict[str, Any],
    fd_map: dict[str, Any],
    idx_map: dict[str, Any],
    docs_root: Path,
    active_rel_set: set[str],
    active_basenames: set[str],
) -> dict[str, str | None]:
    """Resout le chemin relatif canonique de chaque doc_id dans doc_status."""
    doc_id_to_idx_rel: dict[str, str] = {}
    for abs_p, entry in idx_map.items():
        if not isinstance(entry, dict):
            continue
        try:
            rel = str(Path(abs_p).resolve().relative_to(docs_root.resolve()))
        except Exception:
            rel = abs_p
        if entry.get("doc_id"):
            doc_id_to_idx_rel[str(entry["doc_id"])] = rel
        for sec in (entry.get("sections") or {}).values():
            if isinstance(sec, dict) and sec.get("doc_id"):
                doc_id_to_idx_rel[str(sec["doc_id"])] = rel

    flat_to_rel: dict[str, str] = {}
    base_to_unique_rel: dict[str, str] = {}
    base_counts: Counter[str] = Counter()
    for rel in active_rel_set:
        flat = rel.replace("/", "--") if "/" in rel else f"root--{rel}"
        flat_to_rel[flat] = rel
        b = os.path.basename(rel)
        base_counts[b] += 1
        base_to_unique_rel[b] = rel

    resolved: dict[str, str | None] = {}
    for d_id, d_data in ds_map.items():
        if not isinstance(d_data, dict):
            continue
        fd_entry = fd_map.get(d_id)
        rel = extract_rel_path(fd_entry.get("content", "")) if isinstance(fd_entry, dict) else None
        if not rel and d_id in doc_id_to_idx_rel:
            rel = doc_id_to_idx_rel[d_id]
        if not rel:
            fp = str(d_data.get("file_path", "") or "").strip()
            if "/" in fp:
                try:
                    p = Path(fp)
                    rel = (
                        str(p.resolve().relative_to(docs_root.resolve()))
                        if p.is_absolute()
                        else fp
                    )
                except Exception:
                    rel = fp
            else:
                canon = canonical_source_name(fp)
                if fp in flat_to_rel:
                    rel = flat_to_rel[fp]
                elif canon in flat_to_rel:
                    rel = flat_to_rel[canon]
                elif canon in active_basenames and base_counts.get(canon, 0) == 1:
                    rel = base_to_unique_rel[canon]
        resolved[d_id] = rel
    return resolved


def _compact_llm_cache(
    db_path: Path,
    kept_chunk_ids: set[str],
    apply: bool,
    summary_keep_limit: int = 1500,
) -> dict[str, int]:
    """Supprime les entrees 'extract' orphelines et borne les anciens 'summary'."""
    cache_path = db_path / "kv_store_llm_response_cache.json"
    if not cache_path.is_file():
        return {"before": 0, "after": 0, "removed_extract": 0, "removed_summary": 0}

    tc_map = _load_json_dict(db_path / "kv_store_text_chunks.json")
    referenced_extract_keys: set[str] = set()
    for cid in kept_chunk_ids:
        tc_row = tc_map.get(cid)
        if isinstance(tc_row, dict):
            for ck in tc_row.get("llm_cache_list") or []:
                referenced_extract_keys.add(str(ck))

    cache_map = _load_json_dict(cache_path)
    before_count = len(cache_map)
    kept_cache: dict[str, Any] = {}
    summary_items: list[tuple[int, str, Any]] = []
    removed_extract = 0

    for k, v in cache_map.items():
        if not isinstance(v, dict):
            kept_cache[k] = v
            continue
        ctype = str(v.get("cache_type") or "").strip().lower()
        if ctype == "extract":
            cid = str(v.get("chunk_id") or "")
            if k in referenced_extract_keys or (cid and cid in kept_chunk_ids):
                kept_cache[k] = v
            else:
                removed_extract += 1
        elif ctype == "summary":
            ts = int(v.get("update_time") or v.get("create_time") or 0)
            summary_items.append((ts, k, v))
        else:
            kept_cache[k] = v

    summary_items.sort(key=lambda item: item[0], reverse=True)
    kept_summaries = summary_items[: max(0, int(summary_keep_limit))]
    removed_summary = len(summary_items) - len(kept_summaries)
    for _, sk, sv in kept_summaries:
        kept_cache[sk] = sv

    if apply and (removed_extract > 0 or removed_summary > 0):
        _atomic_write_json(cache_path, kept_cache)

    return {
        "before": before_count,
        "after": len(kept_cache),
        "removed_extract": removed_extract,
        "removed_summary": removed_summary,
    }


_SEC_META_HEADER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n+(.*)$", flags=re.DOTALL)
_SEC_TITRE_LINE_RE = re.compile(r"(?m)^SectionTitre:\s*(.+)$")
_SEC_H1_PREFIX_RE = re.compile(r"^#\s+[^\n]+\n+(.*)$", flags=re.DOTALL)


def _extract_section_title_and_sha(full_content: str) -> tuple[str, str]:
    """Extrait SectionTitre et recalcule le sha256 normalise du corps de section."""
    if not full_content:
        return "", ""
    m_hdr = _SEC_META_HEADER_RE.match(full_content)
    if not m_hdr:
        return "", ""
    yaml_block, body = m_hdr.group(1), m_hdr.group(2)
    m_title = _SEC_TITRE_LINE_RE.search(yaml_block)
    sec_title = m_title.group(1).strip() if m_title else ""
    if m_title:
        m_h1 = _SEC_H1_PREFIX_RE.match(body)
        if m_h1:
            body = m_h1.group(1)
    sha = compute_normalized_sha256(body, ext=".md") if body.strip() else ""
    return sec_title, sha


def _build_repaired_section_meta(
    doc_id: str,
    sec_key: str,
    fd_entry: Any,
    prev_sec: Any,
) -> dict[str, str]:
    """Construit les metadonnees d'une section virtuelle en preservant/rehydratant sha256 et titre."""
    full_content = fd_entry.get("content", "") if isinstance(fd_entry, dict) else ""
    ext_title, ext_sha = _extract_section_title_and_sha(str(full_content or ""))

    prev_dict = prev_sec if isinstance(prev_sec, dict) else {}
    prev_matches = str(prev_dict.get("doc_id") or "") == doc_id
    prev_sha = str(prev_dict.get("sha256") or "") if prev_matches else ""
    prev_title = str(prev_dict.get("title") or "") if prev_matches else ""
    clean_prev_title = prev_title if prev_title and prev_title != sec_key else ""

    return {
        "doc_id": doc_id,
        "sha256": prev_sha or ext_sha,
        "title": ext_title or clean_prev_title or sec_key,
    }


def _run_doc_and_chunk_hygiene(
    db_path: Path,
    docs_root: Path,
    *,
    dedupe_docs: bool,
    purge_excluded: bool,
    apply: bool,
) -> tuple[dict[str, Any], set[str]]:
    """Nettoie doublons, unknown_source et fichiers exclus/supprimes de maniere atomique."""
    ds_path = db_path / "kv_store_doc_status.json"
    fd_path = db_path / "kv_store_full_docs.json"
    fe_path = db_path / "kv_store_full_entities.json"
    fr_path = db_path / "kv_store_full_relations.json"
    tc_path = db_path / "kv_store_text_chunks.json"
    vdb_c_path = db_path / "vdb_chunks.json"
    idx_path = db_path / "indexed_files.json"

    ds_map = _load_json_dict(ds_path)
    fd_map = _load_json_dict(fd_path)
    fe_map = _load_json_dict(fe_path)
    fr_map = _load_json_dict(fr_path)
    tc_map = _load_json_dict(tc_path)
    idx_map = _load_json_dict(idx_path)

    vdb_raw = json.loads(vdb_c_path.read_text(encoding="utf-8"))
    vdb_chunk_ids = {str(r.get("__id__")) for r in (vdb_raw.get("data") or []) if isinstance(r, dict)}

    docs_dir = docs_root.resolve()
    disk_files = collect_docs_files(docs_dir)
    all_files_str = {str(p.resolve()) for p in disk_files}
    disk_by_rel = {str(p.resolve().relative_to(docs_dir)): p.resolve() for p in disk_files}
    active_rel_set = set(disk_by_rel.keys())
    active_name_counts = Counter(p.name for p in disk_files)
    active_basenames = set(active_name_counts.keys())
    active_flat_keys = build_active_source_aliases(active_rel_set)

    resolved_rels = _resolve_doc_rel_map(
        ds_map, fd_map, idx_map, docs_dir, active_rel_set, active_basenames
    )

    idx_expected_ids: set[str] = set()
    for entry in idx_map.values():
        if not isinstance(entry, dict):
            continue
        if entry.get("doc_id"):
            idx_expected_ids.add(str(entry["doc_id"]))
        for sec in (entry.get("sections") or {}).values():
            if isinstance(sec, dict) and sec.get("doc_id"):
                idx_expected_ids.add(str(sec["doc_id"]))

    docs_to_remove: set[str] = set()
    purged_dup_prefix = 0
    purged_excluded_count = 0
    deduped_count = 0

    for d_id, d_data in ds_map.items():
        if d_id.startswith("dup-"):
            docs_to_remove.add(d_id)
            purged_dup_prefix += 1
            continue
        if not isinstance(d_data, dict):
            docs_to_remove.add(d_id)
            continue
        rel = resolved_rels.get(d_id)
        if purge_excluded:
            is_excluded = False
            if rel is not None:
                is_excluded = rel not in active_rel_set
            else:
                fp = str(d_data.get("file_path", "") or "").strip()
                if fp and fp != "unknown_source":
                    base = os.path.basename(fp)
                    if fp not in active_flat_keys and base not in active_flat_keys and base not in active_basenames:
                        is_excluded = True
            if is_excluded:
                docs_to_remove.add(d_id)
                purged_excluded_count += 1

    if dedupe_docs:
        grouped: dict[tuple[str, str | None], list[str]] = defaultdict(list)
        rel_sections: dict[str, set[str | None]] = defaultdict(set)
        for d_id in ds_map:
            if d_id in docs_to_remove:
                continue
            rel = resolved_rels.get(d_id)
            if not rel:
                continue
            fd_entry = fd_map.get(d_id)
            sec_k = extract_section_key(fd_entry.get("content", "")) if isinstance(fd_entry, dict) else None
            grouped[(rel, sec_k)].append(d_id)
            rel_sections[rel].add(sec_k)

        for rel, sk_set in rel_sections.items():
            non_null_secs = {sk for sk in sk_set if sk is not None}
            if len(non_null_secs) >= 2 and None in sk_set:
                for old_mono_id in grouped.get((rel, None), []):
                    docs_to_remove.add(old_mono_id)
                    deduped_count += 1

        def _candidate_rank(did: str) -> tuple[int, int, int, int, int, str]:
            d_row = ds_map.get(did) or {}
            st_ok = 1 if str(d_row.get("status", "")).lower() == "processed" else 0
            c_list = list(d_row.get("chunks_list") or [])
            valid_c = sum(1 for cid in c_list if cid in tc_map and cid in vdb_chunk_ids)
            in_idx = 1 if did in idx_expected_ids else 0
            c_opts = str(((d_row.get("metadata") or {}).get("chunk_opts") or ""))
            is_1600 = 1 if "1600" in c_opts else 0
            upd = str(d_row.get("updated_at") or d_row.get("created_at") or "")
            return (st_ok, 1 if valid_c > 0 else 0, in_idx, is_1600, valid_c, upd)

        for (rel, sec_k), dids in grouped.items():
            if len(dids) <= 1:
                continue
            ranked = sorted(dids, key=_candidate_rank, reverse=True)
            for loser in ranked[1:]:
                if loser not in docs_to_remove:
                    docs_to_remove.add(loser)
                    deduped_count += 1

        # Retire les entrees bloquees en 'processing' sans aucun chunk valide
        for d_id, d_row in list(ds_map.items()):
            if d_id in docs_to_remove or not isinstance(d_row, dict):
                continue
            if str(d_row.get("status", "")).lower() != "processed":
                c_list = list(d_row.get("chunks_list") or [])
                valid_c = sum(1 for cid in c_list if cid in tc_map and cid in vdb_chunk_ids)
                if valid_c == 0:
                    docs_to_remove.add(d_id)

    kept_doc_ids = [d_id for d_id in ds_map if d_id not in docs_to_remove]

    # Repare les file_path 'unknown_source' sur les documents survivants
    repaired_doc_fps: dict[str, str] = {}
    repaired_chunk_fps: dict[str, str] = {}
    if dedupe_docs:
        surviving_ds = {d_id: ds_map[d_id] for d_id in kept_doc_ids}
        surviving_rels = {d_id: resolved_rels.get(d_id) for d_id in kept_doc_ids}
        claimed_sources = build_claimed_source_map(surviving_ds, surviving_rels)
        for d_id in kept_doc_ids:
            d_row = ds_map[d_id]
            rel = resolved_rels.get(d_id)
            if not rel or not isinstance(d_row, dict):
                continue
            fp_cur = str(d_row.get("file_path") or "").strip()
            if fp_cur not in ("", "unknown_source") and "/" not in fp_cur:
                continue
            fd_entry = fd_map.get(d_id)
            sec_k = extract_section_key(fd_entry.get("content", "")) if isinstance(fd_entry, dict) else None
            if sec_k:
                new_fp = build_section_source_key(rel, sec_k, claimed_sources=claimed_sources)
            else:
                other_bases = {
                    canonical_source_name(rv)
                    for did2, rv in surviving_rels.items()
                    if rv and rv != rel and did2 not in docs_to_remove
                }
                new_fp = build_rag_source_key(
                    rel,
                    name_counts=active_name_counts,
                    claimed_sources=claimed_sources,
                    other_basenames=other_bases,
                )
            claimed_sources.setdefault(canonical_source_name(new_fp), set()).add(rel)
            repaired_doc_fps[d_id] = new_fp
            for cid in d_row.get("chunks_list") or []:
                repaired_chunk_fps[str(cid)] = new_fp

    kept_chunk_ids: set[str] = set()
    for d_id in kept_doc_ids:
        for cid in (ds_map[d_id].get("chunks_list") or []):
            if cid in tc_map and cid in vdb_chunk_ids:
                kept_chunk_ids.add(str(cid))

    # Synchronise indexed_files.json avec les survivants
    new_idx_map: dict[str, Any] = {}
    survivors_by_rel: dict[str, list[tuple[str, str | None]]] = defaultdict(list)
    for d_id in kept_doc_ids:
        rel = resolved_rels.get(d_id)
        if rel:
            fd_entry = fd_map.get(d_id)
            sk = extract_section_key(fd_entry.get("content", "")) if isinstance(fd_entry, dict) else None
            survivors_by_rel[rel].append((d_id, sk))

    for abs_p_str, entry in idx_map.items():
        try:
            res_abs = str(Path(abs_p_str).resolve())
        except Exception:
            res_abs = abs_p_str
        if res_abs not in all_files_str:
            continue
        if not isinstance(entry, dict):
            continue
        new_entry = dict(entry)
        p_obj = Path(res_abs)
        rel = str(p_obj.relative_to(docs_dir))
        surv = survivors_by_rel.get(rel, [])
        if surv:
            sec_surv = [(did, sk) for did, sk in surv if sk is not None]
            if len(sec_surv) >= 2:
                old_sections = entry.get("sections") if isinstance(entry.get("sections"), dict) else {}
                sec_dict = {}
                for did, sk in sec_surv:
                    sk_str = str(sk)
                    sec_dict[sk_str] = _build_repaired_section_meta(
                        did,
                        sk_str,
                        fd_map.get(did),
                        old_sections.get(sk_str),
                    )
                new_entry["doc_id"] = sec_surv[0][0]
                new_entry["sections"] = sec_dict
            else:
                new_entry["doc_id"] = surv[0][0]
                new_entry.pop("sections", None)
            if p_obj.suffix.lower() in (".md", ".py", ".txt") and not new_entry.get("content_sha256"):
                try:
                    if p_obj.stat().st_mtime <= float(new_entry.get("mtime", 0)) + 0.5:
                        new_entry["content_sha256"] = compute_normalized_sha256(
                            p_obj.read_text(encoding="utf-8"), ext=p_obj.suffix.lower()
                        )
                except OSError:
                    pass
        new_idx_map[res_abs] = new_entry

    pruned_chunks_kv = len(tc_map) - len([cid for cid in tc_map if cid in kept_chunk_ids])

    if apply:
        new_ds = {}
        for d_id in kept_doc_ids:
            row = dict(ds_map[d_id])
            if d_id in repaired_doc_fps:
                row["file_path"] = repaired_doc_fps[d_id]
            new_ds[d_id] = row
        _atomic_write_json(ds_path, new_ds)
        _atomic_write_json(fd_path, {k: v for k, v in fd_map.items() if k in kept_doc_ids})
        _atomic_write_json(fe_path, {k: v for k, v in fe_map.items() if k in kept_doc_ids})
        _atomic_write_json(fr_path, {k: v for k, v in fr_map.items() if k in kept_doc_ids})

        new_tc = {}
        for cid in tc_map:
            if cid not in kept_chunk_ids:
                continue
            crow = dict(tc_map[cid]) if isinstance(tc_map[cid], dict) else tc_map[cid]
            if isinstance(crow, dict) and cid in repaired_chunk_fps:
                crow["file_path"] = repaired_chunk_fps[cid]
            new_tc[cid] = crow
        _atomic_write_json(tc_path, new_tc)
        _atomic_write_json(idx_path, new_idx_map, indent=2)

    vdb_c_stats = _prune_vdb_chunks(vdb_c_path, kept_chunk_ids, repaired_chunk_fps, apply=apply)

    summary = {
        "docs_before": len(ds_map),
        "docs_after": len(kept_doc_ids),
        "removed_docs": len(docs_to_remove),
        "purged_dup_prefix": purged_dup_prefix,
        "purged_excluded": purged_excluded_count,
        "deduped_docs": deduped_count,
        "repaired_unknown_source": len(repaired_doc_fps),
        "chunks_before": len(tc_map),
        "chunks_after": len(kept_chunk_ids),
        "pruned_text_chunks": pruned_chunks_kv,
        "vdb_chunks": vdb_c_stats,
        "indexed_files_before": len(idx_map),
        "indexed_files_after": len(new_idx_map),
    }
    return summary, kept_chunk_ids


def create_backup(db_path: Path) -> Path:
    """Cree une sauvegarde complete horodatee dans le repertoire parent."""
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = db_path.parent / f"{db_path.name}_backup_{stamp}"
    shutil.copytree(db_path, backup_path)
    return backup_path


def _mdhash_id(content: str, prefix: str) -> str:
    """Calcule un identifiant deterministe compatible LightRAG (md5 non-cryptographique)."""
    digest = hashlib.md5(content.encode("utf-8"), usedforsecurity=False).hexdigest()
    return f"{prefix}{digest}"


def _merge_sep_values(values: list[str], *, drop_unknown_source: bool = False) -> str:
    """Fusionne des chaines <SEP> en preservant l'ordre sans doublons."""
    seen: set[str] = set()
    ordered: list[str] = []
    for raw in values:
        for part in str(raw or "").split(SEP):
            item = part.strip()
            if item and item not in seen:
                seen.add(item)
                ordered.append(item)
    if drop_unknown_source and len(ordered) > 1:
        ordered = [x for x in ordered if x != "unknown_source"]
    return SEP.join(ordered)


def _merge_keywords(values: list[str]) -> str:
    """Fusionne des mots-cles separes par virgule sans doublons."""
    seen: set[str] = set()
    ordered: list[str] = []
    for raw in values:
        for part in str(raw or "").split(","):
            kw = part.strip()
            low = kw.lower()
            if kw and low not in seen:
                seen.add(low)
                ordered.append(kw)
    return ", ".join(ordered)


def _pick_entity_type(types: list[str], preferred_type: str = "") -> str:
    """Choisit le type d'entite le plus informatif hors UNKNOWN/other."""
    pref = str(preferred_type or "").strip()
    if pref and pref.upper() != "UNKNOWN" and pref.lower() != "other":
        return pref
    counts: Counter[str] = Counter()
    for t in types:
        val = str(t or "").strip()
        if val and val.upper() != "UNKNOWN" and val.lower() != "other":
            counts[val] += 1
    if counts:
        return counts.most_common(1)[0][0]
    for t in types:
        val = str(t or "").strip()
        if val:
            return val
    return "UNKNOWN"


def build_entity_merge_plan(
    graph: nx.Graph,
    *,
    include_syntactic: bool = True,
    aliases_path: Path | None = None,
) -> dict[str, Any]:
    """Construit le plan de fusion d'entites (alias metier + doublons syntaxiques)."""
    cfg = load_entity_aliases(aliases_path or DEFAULT_ALIASES_PATH)
    protected = set(cfg.get("protected_entities") or [])
    explicit_aliases = dict(cfg.get("canonical_aliases") or {})
    preferred_targets = set(explicit_aliases.values())

    raw_merge: dict[str, str] = {}
    rule_kind: dict[str, str] = {}
    for src, tgt in explicit_aliases.items():
        if src in graph and src not in protected and src != tgt:
            raw_merge[src] = tgt
            rule_kind[src] = "alias"

    if include_syntactic:
        groups: dict[str, list[str]] = defaultdict(list)
        for nid in graph.nodes():
            name = str(nid)
            if name in protected:
                continue
            nk = normalize_entity_key(name)
            if len(nk) >= 3:
                groups[nk].append(name)

        for _, members in groups.items():
            if len(members) < 2:
                continue
            # Si un membre a deja une cible explicite dans explicit_aliases, on s'aligne dessus
            explicit_tgts = [raw_merge[m] for m in members if m in raw_merge]
            if explicit_tgts:
                canon = explicit_tgts[0]
            else:
                with_deg = [(m, int(graph.degree(m))) for m in members]
                canon = pick_canonical_name(with_deg, preferred_targets=preferred_targets)
            for m in members:
                if m != canon and m not in protected and m not in raw_merge:
                    raw_merge[m] = canon
                    rule_kind[m] = "syntactic"

    # Aplatit les chaines eventuelles (A -> B -> C => A -> C)
    merge_map: dict[str, str] = {}
    for src, tgt in raw_merge.items():
        cur = tgt
        seen = {src}
        while cur in raw_merge and cur not in seen:
            seen.add(cur)
            cur = raw_merge[cur]
        if cur != src and src not in protected:
            merge_map[src] = cur

    by_target: dict[str, list[str]] = defaultdict(list)
    for src, tgt in merge_map.items():
        by_target[tgt].append(src)

    clusters: list[dict[str, Any]] = []
    total_exclusive = 0
    for tgt, srcs in by_target.items():
        tgt_nbrs = set(graph.neighbors(tgt)) if tgt in graph else set()
        other_nbrs: set[str] = set()
        for s in srcs:
            if s in graph:
                other_nbrs.update(graph.neighbors(s))
        excl = len(other_nbrs - tgt_nbrs - set(srcs) - {tgt})
        total_exclusive += excl
        clusters.append(
            {
                "target": tgt,
                "target_in_graph": tgt in graph,
                "sources": sorted(srcs),
                "kinds": sorted({rule_kind.get(s, "alias") for s in srcs}),
                "exclusive_neighbors_reconnected": excl,
            }
        )
    clusters.sort(
        key=lambda c: (c["exclusive_neighbors_reconnected"], len(c["sources"])),
        reverse=True,
    )

    return {
        "merge_map": merge_map,
        "clusters": clusters,
        "total_aliases": len(merge_map),
        "total_targets": len(by_target),
        "total_exclusive_reconnected": total_exclusive,
    }


_FASTEMBED_CACHE: dict[str, Any] = {}


def _compute_batch_embeddings(texts: list[str], cache_dir: str) -> np.ndarray | None:
    """Calcule des embeddings L2-normalises FastEmbed uniquement si le modele local est disponible."""
    if not texts:
        return None
    try:
        model = _FASTEMBED_CACHE.get(cache_dir)
        if model is None:
            model = build_embed_model(cache_dir=cache_dir)
            _FASTEMBED_CACHE[cache_dir] = model
        # Tronque a 1600 car. (~512 tokens max du modele) et limite batch_size pour eviter les pics RAM
        truncated = [str(t or "")[:1600] for t in texts]
        vecs = embed_texts_chunked(model, truncated)
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        norms = np.where(norms == 0.0, 1.0, norms)
        return (vecs / norms).astype(np.float32, copy=False)
    except Exception:
        return None


def _l2_average_vectors(vec_list: list[np.ndarray]) -> np.ndarray:
    avg = np.mean(np.stack(vec_list, axis=0), axis=0).astype(np.float32)
    norm = float(np.linalg.norm(avg))
    if norm > 0.0:
        avg = (avg / norm).astype(np.float32)
    return avg


def _merge_vdb_entities(
    vdb_path: Path,
    merge_map: dict[str, str],
    graph_nodes_attrs: dict[str, dict[str, Any]],
    *,
    apply: bool,
    reembed: bool,
    cache_dir: str,
) -> dict[str, Any]:
    """Synchronise vdb_entities.json apres fusion d'entites en conservant la matrice float32."""
    if not vdb_path.is_file():
        return {"before": 0, "after": 0, "merged_rows": 0, "reembedded": 0}
    raw = json.loads(vdb_path.read_text(encoding="utf-8"))
    dim = int(raw["embedding_dim"])
    rows = raw.get("data", [])
    matrix = np.frombuffer(base64.b64decode(raw["matrix"]), dtype=np.float32).reshape(-1, dim)
    if len(rows) != matrix.shape[0]:
        raise RuntimeError(f"Incoherence matrice dans {vdb_path.name}")

    affected_targets = set(merge_map.values())
    grouped: dict[str, list[tuple[int, dict[str, Any]]]] = defaultdict(list)
    order: list[str] = []
    for idx, row in enumerate(rows):
        ename = str(row.get("entity_name") or "")
        canon = merge_map.get(ename, ename)
        if canon not in grouped:
            order.append(canon)
        grouped[canon].append((idx, row))

    new_rows: list[dict[str, Any]] = []
    new_vecs: list[np.ndarray] = []
    to_reembed_indices: list[int] = []
    to_reembed_texts: list[str] = []
    merged_rows = 0

    for canon in order:
        items = grouped[canon]
        if len(items) == 1 and canon not in affected_targets and items[0][1].get("entity_name") == canon:
            orig_idx, orig_row = items[0]
            new_rows.append(orig_row)
            new_vecs.append(matrix[orig_idx])
            continue

        merged_rows += max(0, len(items) - 1)
        first_idx, first_row = items[0]
        g_attrs = graph_nodes_attrs.get(canon) or {}
        desc = str(g_attrs.get("description") or "").strip()
        if not desc:
            bodies = []
            for _, r in items:
                c_txt = str(r.get("content") or "")
                body = c_txt.split("\n", 1)[1] if "\n" in c_txt else ""
                if body.strip():
                    bodies.append(body.strip())
            desc = _merge_sep_values(bodies)

        src_id = str(g_attrs.get("source_id") or "") or _merge_sep_values([str(r.get("source_id") or "") for _, r in items])
        fp = str(g_attrs.get("file_path") or "") or _merge_sep_values(
            [str(r.get("file_path") or "") for _, r in items], drop_unknown_source=True
        )
        content = f"{canon}\n{desc}" if desc else canon

        updated_row = dict(first_row)
        updated_row["__id__"] = _mdhash_id(canon, "ent-")
        updated_row["entity_name"] = canon
        updated_row["content"] = content
        updated_row["source_id"] = src_id
        updated_row["file_path"] = fp or "unknown_source"

        out_pos = len(new_rows)
        new_rows.append(updated_row)
        new_vecs.append(_l2_average_vectors([matrix[i] for i, _ in items]))
        to_reembed_indices.append(out_pos)
        to_reembed_texts.append(content)

    reembedded = 0
    if apply and reembed and dim == 1024 and to_reembed_texts:
        emb = _compute_batch_embeddings(to_reembed_texts, cache_dir=cache_dir)
        if emb is not None and emb.shape == (len(to_reembed_indices), dim):
            for pos, vec in zip(to_reembed_indices, emb):
                new_vecs[pos] = vec
            reembedded = len(to_reembed_indices)

    new_matrix = np.stack(new_vecs, axis=0).astype(np.float32) if new_vecs else np.empty((0, dim), dtype=np.float32)
    if new_matrix.shape != (len(new_rows), dim):
        raise RuntimeError(f"Erreur shape apres fusion sur {vdb_path.name}")

    if apply and (len(new_rows) != len(rows) or to_reembed_indices):
        payload = {
            **raw,
            "data": new_rows,
            "matrix": base64.b64encode(np.ascontiguousarray(new_matrix, dtype=np.float32).tobytes()).decode(),
        }
        _atomic_write_json(vdb_path, payload)

    return {
        "before": len(rows),
        "after": len(new_rows),
        "merged_rows": merged_rows,
        "updated_targets": len(to_reembed_indices),
        "reembedded": reembedded,
    }


def _merge_vdb_relationships(
    vdb_path: Path,
    merge_map: dict[str, str],
    graph_edges_attrs: dict[tuple[str, str], dict[str, Any]],
    *,
    apply: bool,
    reembed: bool,
    cache_dir: str,
) -> dict[str, Any]:
    """Synchronise vdb_relationships.json apres fusion d'entites (tri + suppression boucles)."""
    if not vdb_path.is_file():
        return {"before": 0, "after": 0, "dropped_self_loops": 0, "merged_rows": 0, "reembedded": 0}
    raw = json.loads(vdb_path.read_text(encoding="utf-8"))
    dim = int(raw["embedding_dim"])
    rows = raw.get("data", [])
    matrix = np.frombuffer(base64.b64decode(raw["matrix"]), dtype=np.float32).reshape(-1, dim)
    if len(rows) != matrix.shape[0]:
        raise RuntimeError(f"Incoherence matrice dans {vdb_path.name}")

    grouped: dict[tuple[str, str], list[tuple[int, dict[str, Any]]]] = defaultdict(list)
    order: list[tuple[str, str]] = []
    dropped_self = 0

    for idx, row in enumerate(rows):
        s_raw = str(row.get("src_id") or "")
        t_raw = str(row.get("tgt_id") or "")
        s = merge_map.get(s_raw, s_raw)
        t = merge_map.get(t_raw, t_raw)
        if not s or not t or s == t:
            dropped_self += 1
            continue
        a, b = sorted((s, t))
        pair = (a, b)
        if pair not in grouped:
            order.append(pair)
        grouped[pair].append((idx, row))

    new_rows: list[dict[str, Any]] = []
    new_vecs: list[np.ndarray] = []
    to_reembed_indices: list[int] = []
    to_reembed_texts: list[str] = []
    merged_rows = 0

    for pair in order:
        a, b = pair
        items = grouped[pair]
        first_idx, first_row = items[0]
        expected_id = _mdhash_id(a + b, "rel-")
        untouched = (
            len(items) == 1
            and first_row.get("src_id") == a
            and first_row.get("tgt_id") == b
            and first_row.get("__id__") == expected_id
        )
        if untouched:
            new_rows.append(first_row)
            new_vecs.append(matrix[first_idx])
            continue

        merged_rows += max(0, len(items) - 1)
        g_attrs = graph_edges_attrs.get(pair) or {}
        kw = str(g_attrs.get("keywords") or "").strip()
        desc = str(g_attrs.get("description") or "").strip()
        if not kw or not desc:
            row_kws: list[str] = []
            row_descs: list[str] = []
            for _, r in items:
                c_txt = str(r.get("content") or "")
                if "\t" in c_txt:
                    k_part, rest = c_txt.split("\t", 1)
                    row_kws.append(k_part)
                    lines = rest.split("\n", 2)
                    if len(lines) == 3 and lines[2].strip():
                        row_descs.append(lines[2].strip())
            if not kw:
                kw = _merge_keywords(row_kws)
            if not desc:
                desc = _merge_sep_values(row_descs)

        src_id = str(g_attrs.get("source_id") or "") or _merge_sep_values([str(r.get("source_id") or "") for _, r in items])
        fp = str(g_attrs.get("file_path") or "") or _merge_sep_values(
            [str(r.get("file_path") or "") for _, r in items], drop_unknown_source=True
        )
        content = f"{kw}\t{a}\n{b}\n{desc}".strip()

        updated_row = dict(first_row)
        updated_row["__id__"] = expected_id
        updated_row["src_id"] = a
        updated_row["tgt_id"] = b
        updated_row["content"] = content
        updated_row["source_id"] = src_id
        updated_row["file_path"] = fp or "unknown_source"

        out_pos = len(new_rows)
        new_rows.append(updated_row)
        new_vecs.append(_l2_average_vectors([matrix[i] for i, _ in items]))
        to_reembed_indices.append(out_pos)
        to_reembed_texts.append(content)

    reembedded = 0
    if apply and reembed and dim == 1024 and to_reembed_texts:
        emb = _compute_batch_embeddings(to_reembed_texts, cache_dir=cache_dir)
        if emb is not None and emb.shape == (len(to_reembed_indices), dim):
            for pos, vec in zip(to_reembed_indices, emb):
                new_vecs[pos] = vec
            reembedded = len(to_reembed_indices)

    new_matrix = np.stack(new_vecs, axis=0).astype(np.float32) if new_vecs else np.empty((0, dim), dtype=np.float32)
    if new_matrix.shape != (len(new_rows), dim):
        raise RuntimeError(f"Erreur shape apres fusion sur {vdb_path.name}")

    if apply and (len(new_rows) != len(rows) or to_reembed_indices or dropped_self > 0):
        payload = {
            **raw,
            "data": new_rows,
            "matrix": base64.b64encode(np.ascontiguousarray(new_matrix, dtype=np.float32).tobytes()).decode(),
        }
        _atomic_write_json(vdb_path, payload)

    return {
        "before": len(rows),
        "after": len(new_rows),
        "dropped_self_loops": dropped_self,
        "merged_rows": merged_rows,
        "updated_pairs": len(to_reembed_indices),
        "reembedded": reembedded,
    }


def merge_graph_entities(
    db_path: Path,
    *,
    include_syntactic: bool = True,
    aliases_path: Path | None = None,
    apply: bool = False,
    reembed: bool = True,
    cache_dir: str = DEFAULT_FASTEMBED_CACHE_DIR,
) -> dict[str, Any]:
    """Fusionne les entites doublons/alias dans les 7 stores LightRAG de facon atomique."""
    graph_path = db_path / "graph_chunk_entity_relation.graphml"
    if not graph_path.is_file():
        return {"available": False, "apply": apply, "total_aliases": 0, "clusters": []}

    graph = nx.read_graphml(graph_path)
    plan = build_entity_merge_plan(
        graph,
        include_syntactic=include_syntactic,
        aliases_path=aliases_path,
    )
    merge_map: dict[str, str] = plan["merge_map"]
    if not merge_map:
        return {
            "available": True,
            "apply": apply,
            **plan,
            "graphml": {"nodes_before": graph.number_of_nodes(), "nodes_after": graph.number_of_nodes(), "edges_before": graph.number_of_edges(), "edges_after": graph.number_of_edges(), "self_loops_removed": 0},
            "vdb_entities": {"before": 0, "after": 0, "merged_rows": 0, "reembedded": 0},
            "vdb_relationships": {"before": 0, "after": 0, "dropped_self_loops": 0, "merged_rows": 0, "reembedded": 0},
            "entity_chunks": {"before": 0, "after": 0, "merged": 0},
            "relation_chunks": {"before": 0, "after": 0, "merged": 0, "dropped_self_loops": 0},
            "full_entities": {"updated_docs": 0},
            "full_relations": {"updated_docs": 0},
        }

    # 1. Reconstruit GraphML fusionne en memoire
    nodes_grouped: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    for nid, attrs in graph.nodes(data=True):
        canon = merge_map.get(str(nid), str(nid))
        nodes_grouped[canon].append((str(nid), dict(attrs)))

    now_ts = int(time.time())
    new_graph = nx.Graph()
    graph_nodes_attrs: dict[str, dict[str, Any]] = {}
    for canon, items in nodes_grouped.items():
        if len(items) == 1 and items[0][0] == canon and canon not in merge_map.values():
            orig_attrs = dict(items[0][1])
            orig_attrs["created_at"] = _parse_created_at([orig_attrs.get("created_at")], now_ts)
            new_graph.add_node(canon, **orig_attrs)
            graph_nodes_attrs[canon] = orig_attrs
            continue
        pref_type = ""
        for nid, attrs in items:
            if nid == canon:
                pref_type = str(attrs.get("entity_type") or "")
                break
        merged_attrs = {
            "entity_id": canon,
            "entity_type": _pick_entity_type([str(a.get("entity_type") or "") for _, a in items], pref_type),
            "description": _merge_sep_values([str(a.get("description") or "") for _, a in items]),
            "source_id": _merge_sep_values([str(a.get("source_id") or "") for _, a in items]),
            "file_path": _merge_sep_values([str(a.get("file_path") or "") for _, a in items], drop_unknown_source=True) or "unknown_source",
            "created_at": _parse_created_at([a.get("created_at") for _, a in items], now_ts),
            "truncate": "",
        }
        new_graph.add_node(canon, **merged_attrs)
        graph_nodes_attrs[canon] = merged_attrs

    edges_grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    self_loops_removed = 0
    for u, v, attrs in graph.edges(data=True):
        nu = merge_map.get(str(u), str(u))
        nv = merge_map.get(str(v), str(v))
        if nu == nv:
            self_loops_removed += 1
            continue
        a, b = sorted((nu, nv))
        edges_grouped[(a, b)].append(dict(attrs))

    graph_edges_attrs: dict[tuple[str, str], dict[str, Any]] = {}
    for (a, b), attrs_list in edges_grouped.items():
        if len(attrs_list) == 1:
            eattrs = dict(attrs_list[0])
            eattrs["weight"] = _parse_weight(eattrs.get("weight"), 1.0)
            eattrs["created_at"] = _parse_created_at([eattrs.get("created_at")], now_ts)
        else:
            total_w = sum(_parse_weight(ea.get("weight"), 1.0) for ea in attrs_list)
            eattrs = {
                "weight": float(round(total_w, 4)),
                "description": _merge_sep_values([str(x.get("description") or "") for x in attrs_list]),
                "keywords": _merge_keywords([str(x.get("keywords") or "") for x in attrs_list]),
                "source_id": _merge_sep_values([str(x.get("source_id") or "") for x in attrs_list]),
                "file_path": _merge_sep_values([str(x.get("file_path") or "") for x in attrs_list], drop_unknown_source=True) or "unknown_source",
                "created_at": _parse_created_at([x.get("created_at") for x in attrs_list], now_ts),
                "truncate": "",
            }
        new_graph.add_edge(a, b, **eattrs)
        graph_edges_attrs[(a, b)] = eattrs

    if apply:
        fd, tmp_name = tempfile.mkstemp(prefix=".graphml.", dir=str(db_path))
        os.close(fd)
        tmp_path = Path(tmp_name)
        try:
            nx.write_graphml(new_graph, tmp_path)
            tmp_path.replace(graph_path)
        except Exception:
            if tmp_path.exists():
                tmp_path.unlink()
            raise

    graph_stats = {
        "nodes_before": graph.number_of_nodes(),
        "nodes_after": new_graph.number_of_nodes(),
        "edges_before": graph.number_of_edges(),
        "edges_after": new_graph.number_of_edges(),
        "self_loops_removed": self_loops_removed,
    }

    # 2 & 3. VDB entities & relationships
    ve_stats = _merge_vdb_entities(
        db_path / "vdb_entities.json",
        merge_map,
        graph_nodes_attrs,
        apply=apply,
        reembed=reembed,
        cache_dir=cache_dir,
    )
    vr_stats = _merge_vdb_relationships(
        db_path / "vdb_relationships.json",
        merge_map,
        graph_edges_attrs,
        apply=apply,
        reembed=reembed,
        cache_dir=cache_dir,
    )

    now_ts = int(time.time())

    # 4. kv_store_entity_chunks.json
    ec_path = db_path / "kv_store_entity_chunks.json"
    ec_map = _load_json_dict(ec_path)
    new_ec: dict[str, Any] = {}
    ec_merged = 0
    for k, val in ec_map.items():
        canon = merge_map.get(k, k)
        cids = list(val.get("chunk_ids") or []) if isinstance(val, dict) else (list(val) if isinstance(val, list) else [])
        if canon not in new_ec:
            entry = dict(val) if isinstance(val, dict) else {"chunk_ids": cids}
            entry["chunk_ids"] = list(dict.fromkeys(cids))
            entry["count"] = len(entry["chunk_ids"])
            entry["_id"] = canon
            if k != canon:
                entry["update_time"] = now_ts
            new_ec[canon] = entry
        else:
            ec_merged += 1
            cur = new_ec[canon]
            merged_cids = list(dict.fromkeys(list(cur.get("chunk_ids") or []) + cids))
            cur["chunk_ids"] = merged_cids
            cur["count"] = len(merged_cids)
            cur["update_time"] = now_ts
    if apply and ec_map and (len(new_ec) != len(ec_map) or ec_merged > 0):
        _atomic_write_json(ec_path, new_ec)

    # 5. kv_store_relation_chunks.json
    rc_path = db_path / "kv_store_relation_chunks.json"
    rc_map = _load_json_dict(rc_path)
    new_rc: dict[str, Any] = {}
    rc_merged = 0
    rc_dropped_self = 0
    for k, val in rc_map.items():
        parts = str(k).split(SEP, 1)
        if len(parts) == 2:
            s = merge_map.get(parts[0], parts[0])
            t = merge_map.get(parts[1], parts[1])
            if s == t:
                rc_dropped_self += 1
                continue
            a, b = sorted((s, t))
            new_key = f"{a}{SEP}{b}"
        else:
            new_key = str(k)
        cids = list(val.get("chunk_ids") or []) if isinstance(val, dict) else (list(val) if isinstance(val, list) else [])
        if new_key not in new_rc:
            entry = dict(val) if isinstance(val, dict) else {"chunk_ids": cids}
            entry["chunk_ids"] = list(dict.fromkeys(cids))
            entry["count"] = len(entry["chunk_ids"])
            entry["_id"] = new_key
            if new_key != k:
                entry["update_time"] = now_ts
            new_rc[new_key] = entry
        else:
            rc_merged += 1
            cur = new_rc[new_key]
            merged_cids = list(dict.fromkeys(list(cur.get("chunk_ids") or []) + cids))
            cur["chunk_ids"] = merged_cids
            cur["count"] = len(merged_cids)
            cur["update_time"] = now_ts
    if apply and rc_map and (len(new_rc) != len(rc_map) or rc_merged > 0 or rc_dropped_self > 0):
        _atomic_write_json(rc_path, new_rc)

    # 6. kv_store_full_entities.json
    fe_path = db_path / "kv_store_full_entities.json"
    fe_map = _load_json_dict(fe_path)
    fe_updated_docs = 0
    new_fe: dict[str, Any] = {}
    for did, val in fe_map.items():
        if not isinstance(val, dict):
            new_fe[did] = val
            continue
        orig_names = list(val.get("entity_names") or [])
        remapped = list(dict.fromkeys(merge_map.get(str(nm), str(nm)) for nm in orig_names))
        if remapped != orig_names:
            fe_updated_docs += 1
            upd = dict(val)
            upd["entity_names"] = remapped
            upd["count"] = len(remapped)
            upd["update_time"] = now_ts
            new_fe[did] = upd
        else:
            new_fe[did] = val
    if apply and fe_updated_docs > 0:
        _atomic_write_json(fe_path, new_fe)

    # 7. kv_store_full_relations.json
    fr_path = db_path / "kv_store_full_relations.json"
    fr_map = _load_json_dict(fr_path)
    fr_updated_docs = 0
    new_fr: dict[str, Any] = {}
    for did, val in fr_map.items():
        if not isinstance(val, dict):
            new_fr[did] = val
            continue
        orig_pairs = list(val.get("relation_pairs") or [])
        seen_pairs: set[tuple[str, str]] = set()
        remapped_pairs: list[list[str]] = []
        for pair in orig_pairs:
            if not isinstance(pair, (list, tuple)) or len(pair) < 2:
                continue
            s = merge_map.get(str(pair[0]), str(pair[0]))
            t = merge_map.get(str(pair[1]), str(pair[1]))
            if s == t:
                continue
            a, b = sorted((s, t))
            if (a, b) not in seen_pairs:
                seen_pairs.add((a, b))
                remapped_pairs.append([a, b])
        if remapped_pairs != orig_pairs:
            fr_updated_docs += 1
            upd = dict(val)
            upd["relation_pairs"] = remapped_pairs
            upd["count"] = len(remapped_pairs)
            upd["update_time"] = now_ts
            new_fr[did] = upd
        else:
            new_fr[did] = val
    if apply and fr_updated_docs > 0:
        _atomic_write_json(fr_path, new_fr)

    # Validation post-fusion
    validation: dict[str, Any] = {"ok": True}
    if apply:
        check_g = nx.read_graphml(graph_path)
        leftover_sources = [s for s in merge_map if s in check_g or s in new_ec]
        loops = sum(1 for u, v in check_g.edges() if u == v)
        validation = {
            "ok": (len(leftover_sources) == 0 and loops == 0),
            "leftover_sources": len(leftover_sources),
            "self_loops": loops,
        }
        if not validation["ok"]:
            raise RuntimeError(f"Echec validation post-fusion: {validation}")

    return {
        "available": True,
        "apply": apply,
        **plan,
        "graphml": graph_stats,
        "vdb_entities": ve_stats,
        "vdb_relationships": vr_stats,
        "entity_chunks": {"before": len(ec_map), "after": len(new_ec), "merged": ec_merged},
        "relation_chunks": {"before": len(rc_map), "after": len(new_rc), "merged": rc_merged, "dropped_self_loops": rc_dropped_self},
        "full_entities": {"updated_docs": fe_updated_docs},
        "full_relations": {"updated_docs": fr_updated_docs},
        "validation": validation,
    }


def run_repair(
    db_path: Path,
    apply: bool,
    make_backup: bool,
    *,
    docs_root: Path = Path(DEFAULT_DOCS_ROOT),
    dedupe_docs: bool = False,
    purge_excluded: bool = False,
    compact_cache: bool = False,
    sync_mirror: bool = False,
    merge_aliases: bool = False,
    aliases_path: Path | None = None,
    include_syntactic: bool = True,
    reembed: bool = True,
    output_json: bool = False,
) -> int:
    """Execute le diagnostic, la reparation optionnelle et la verification finale."""
    if not db_path.is_dir():
        print(f"Repertoire introuvable : {db_path}")
        return 1

    def _execute_all() -> int:
        if apply and make_backup:
            backup_path = create_backup(db_path)
            if not output_json:
                print(f"Sauvegarde creee : {backup_path}")

        hygiene_stats: dict[str, Any] | None = None
        if dedupe_docs or purge_excluded:
            hygiene_stats, valid_chunks = _run_doc_and_chunk_hygiene(
                db_path,
                docs_root,
                dedupe_docs=dedupe_docs,
                purge_excluded=purge_excluded,
                apply=apply,
            )
            tc_count = hygiene_stats["chunks_before"]
            vdb_count = hygiene_stats["vdb_chunks"]["kept"] + hygiene_stats["vdb_chunks"]["removed"]
        else:
            valid_chunks, tc_count, vdb_count = _load_valid_chunk_ids(db_path)

        if not output_json:
            print(
                f"Base : {db_path}\n"
                f"Chunks valides retenus : {len(valid_chunks)} (text_chunks={tc_count}, vdb_chunks={vdb_count})"
            )

        g_stats = _repair_graphml(db_path, valid_chunks, apply=apply)
        ec_stats = _repair_kv_chunks(db_path / "kv_store_entity_chunks.json", valid_chunks, apply=apply)
        rc_stats = _repair_kv_chunks(db_path / "kv_store_relation_chunks.json", valid_chunks, apply=apply)
        ve_stats = _repair_vdb(db_path / "vdb_entities.json", valid_chunks, apply=apply)
        vr_stats = _repair_vdb(db_path / "vdb_relationships.json", valid_chunks, apply=apply)
        cache_stats = (
            _compact_llm_cache(db_path, valid_chunks, apply=apply)
            if compact_cache
            else None
        )
        merge_stats = (
            merge_graph_entities(
                db_path,
                include_syntactic=include_syntactic,
                aliases_path=aliases_path,
                apply=apply,
                reembed=reembed,
            )
            if merge_aliases
            else None
        )

        if output_json:
            print(
                json.dumps(
                    {
                        "apply": apply,
                        "doc_hygiene": hygiene_stats,
                        "graphml": g_stats,
                        "entity_chunks": ec_stats,
                        "relation_chunks": rc_stats,
                        "vdb_entities": ve_stats,
                        "vdb_relationships": vr_stats,
                        "llm_cache": cache_stats,
                        "merge_aliases": merge_stats,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
        else:
            mode_label = "APPLIQUE" if apply else "SIMULATION (--dry-run)"
            print(f"\n=== BILAN [{mode_label}] ===")
            if hygiene_stats is not None:
                print(f"  doc_hygiene      : {hygiene_stats}")
            print(f"  graphml          : {g_stats}")
            print(f"  entity_chunks    : {ec_stats}")
            print(f"  relation_chunks  : {rc_stats}")
            print(f"  vdb_entities     : {ve_stats}")
            print(f"  vdb_relationships: {vr_stats}")
            if cache_stats is not None:
                print(f"  llm_cache        : {cache_stats}")
            if merge_stats is not None:
                print(
                    f"  merge_aliases    : aliases={merge_stats['total_aliases']} -> targets={merge_stats['total_targets']} | "
                    f"voisins_exclusifs_reconnectes={merge_stats['total_exclusive_reconnected']} | "
                    f"graphml={merge_stats['graphml']} | vdb_ent={merge_stats['vdb_entities']} | vdb_rel={merge_stats['vdb_relationships']}"
                )

        if apply:
            check_g = _repair_graphml(db_path, valid_chunks, apply=False)
            check_ec = _repair_kv_chunks(db_path / "kv_store_entity_chunks.json", valid_chunks, apply=False)
            check_rc = _repair_kv_chunks(db_path / "kv_store_relation_chunks.json", valid_chunks, apply=False)
            check_ve = _repair_vdb(db_path / "vdb_entities.json", valid_chunks, apply=False)
            check_vr = _repair_vdb(db_path / "vdb_relationships.json", valid_chunks, apply=False)
            leftovers = (
                check_g["removed_nodes"] + check_g["pruned_nodes"]
                + check_g["removed_edges"] + check_g["pruned_edges"]
                + check_g.get("normalized_types", 0)
                + check_ec["removed"] + check_ec["pruned"]
                + check_rc["removed"] + check_rc["pruned"]
                + check_ve["removed"] + check_ve["pruned"]
                + check_vr["removed"] + check_vr["pruned"]
            )
            if not output_json:
                print(f"Verification post-reparation : reliquats orphelins = {leftovers}")
            if leftovers != 0:
                return 2
            if sync_mirror:
                ok_m, msg_m = sync_db_to_backup_mirror(db_path)
                if not output_json:
                    print(f"Miroir sauvegarde : {msg_m}")
                if not ok_m:
                    return 3
        return 0

    if apply:
        with IndexingFileLock(db_path):
            return _execute_all()
    return _execute_all()


def main() -> int:
    parser = argparse.ArgumentParser(description="Assainit, deduplique et compacte la base LightRAG D-Bot")
    parser.add_argument("--db-path", default=DEFAULT_DB_PATH, help="Chemin de la base LightRAG")
    parser.add_argument("--docs-root", default=DEFAULT_DOCS_ROOT, help="Racine de la documentation")
    parser.add_argument("--dry-run", action="store_true", help="Analyse sans modifier la base (defaut si --apply absent)")
    parser.add_argument("--apply", action="store_true", help="Applique les suppressions/elagages avec sauvegarde")
    parser.add_argument("--no-backup", action="store_true", help="Desactive la copie de sauvegarde prealable")
    parser.add_argument("--dedupe-docs", action="store_true", help="Deduplique les doc_id et repare unknown_source")
    parser.add_argument("--purge-excluded", action="store_true", help="Purge les documents supprimes ou desormais exclus")
    parser.add_argument("--compact-cache", action="store_true", help="Supprime les entrees extract orphelines du cache LLM")
    parser.add_argument(
        "--full-hygiene",
        action="store_true",
        help="Active --dedupe-docs, --purge-excluded et --compact-cache en une passe",
    )
    parser.add_argument(
        "--merge-aliases",
        action="store_true",
        help="Fusionne les entites doublons syntaxiques et alias metier dans les 7 stores LightRAG",
    )
    parser.add_argument(
        "--aliases-file",
        default=str(DEFAULT_ALIASES_PATH),
        help="Chemin du registre JSON d'alias (defaut: Code/rag/entity_aliases.json)",
    )
    parser.add_argument(
        "--aliases-only",
        action="store_true",
        help="Avec --merge-aliases, applique uniquement canonical_aliases sans fusion syntaxique auto",
    )
    parser.add_argument(
        "--no-reembed",
        action="store_true",
        help="Avec --merge-aliases, utilise la moyenne L2 des vecteurs existants sans recalcul FastEmbed",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Affiche le bilan au format JSON",
    )
    parser.add_argument(
        "--sync-mirror",
        action="store_true",
        help="Synchronise la base locale vers le miroir Google Drive apres reparation",
    )
    args = parser.parse_args()
    do_dedupe = bool(args.dedupe_docs or args.full_hygiene)
    do_purge = bool(args.purge_excluded or args.full_hygiene)
    do_compact = bool(args.compact_cache or args.full_hygiene)
    return run_repair(
        Path(args.db_path),
        apply=args.apply,
        make_backup=not args.no_backup,
        docs_root=Path(args.docs_root),
        dedupe_docs=do_dedupe,
        purge_excluded=do_purge,
        compact_cache=do_compact,
        sync_mirror=bool(args.sync_mirror),
        merge_aliases=bool(args.merge_aliases),
        aliases_path=Path(args.aliases_file) if args.aliases_file else None,
        include_syntactic=not bool(args.aliases_only),
        reembed=not bool(args.no_reembed),
        output_json=bool(args.json),
    )


if __name__ == "__main__":
    raise SystemExit(main())
