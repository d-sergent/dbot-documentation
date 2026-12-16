#!/opt/homebrew/bin/python3.11
"""Couche d'autorite documentaire, fraicheur bi-temporelle et alerte derive CAO pour le RAG D-Bot.

Strictement lecture seule (0 LLM, sur pendant .indexing.lock). Enrichit les chunks
remontes par ask_rag.py, mcp_lightrag_server.py, rag_studio_service.py et
rag_monitor_ui.py sans modifier la base LightRAG ni les fichiers sources.
"""

from __future__ import annotations

import os
import re
import sys
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_RAG_DIR = str(Path(__file__).resolve().parent)
if _RAG_DIR not in sys.path:
    sys.path.insert(0, _RAG_DIR)

from rag_chunking import collect_docs_files, has_archived_header  # noqa: E402
from rag_okf import parse_okf_frontmatter  # noqa: E402
from rag_quality_audit import (  # noqa: E402
    DEFAULT_DOCS_ROOT,
    LEVEL1_DOC_PREFIXES,
    LEVEL2_STUDY_PREFIXES,
    audit_cad_doc_drift,
)
from source_key_utils import extract_rel_path  # noqa: E402

AUTHORITY_PROMPT_DIRECTIVE = (
    "Regle d'autorite temporelle et CAO : priorise toujours les sources dans cet ordre strict : "
    "Niveau 0 CAO (SYNTHESE_METROLOGIQUE_) > Niveau 1 Actif (FINAL_, DOSSIER_TECHNIQUE_, GUIDE_COMPLET_) "
    "> ETUDE RECENTE (STUDY_ posterieure a son Niveau 1) > SUPPLANTEE (ancienne etude STUDY_). "
    "Si une source porte une ALERTE DERIVE CAO, signale-le explicitement et privilegie la version et les masses "
    "certifiees de la synthese metrologique CAO active."
)

_SECTION_KEY_RE = re.compile(r"^(.+?)--sec-[^-].*(\.[A-Za-z0-9]+)$")
_ARCHIVE_PARTS = frozenset({"Archives", "00_Archives_Recherche"})

_AUTHORITY_DELTAS = {
    (0, "ACTIF"): 0.08,
    (1, "ACTIF"): 0.05,
    (1, "DERIVE_CAO"): -0.04,
    (1, "HISTORICAL"): -0.03,
    (2, "ETUDE_RECENTE_A_CONSOLIDER"): 0.03,
    (2, "ACTIF"): 0.0,
    (2, "ETUDE_SUPPLANTEE"): -0.12,
    (2, "HISTORICAL"): -0.05,
    (3, "ACTIF"): 0.0,
    (3, "HISTORICAL"): -0.03,
    (4, "ACTIF"): -0.05,
    (4, "SCHEMA_ANTERIEUR_CAO"): -0.07,
    (4, "DERIVE_CAO"): -0.10,
    (4, "HISTORICAL"): -0.08,
}

_CACHE_LOCK = threading.Lock()
_CACHE_TTL_S = 30.0
_INDEX_CACHE: dict[str, tuple[float, "DocumentAuthorityIndex"]] = {}


def clear_authority_cache() -> None:
    """Vide le cache d'autorite (principalement pour les tests unitaires)."""
    with _CACHE_LOCK:
        _INDEX_CACHE.clear()


def _classify_tier_and_label(
    rel_or_name: str,
    *,
    fm: dict[str, Any] | None = None,
) -> tuple[int, str]:
    base = os.path.basename(rel_or_name or "")
    upper = base.upper()
    if Path(base).suffix.lower() == ".svg":
        return 4, "Schema SVG"
    if upper.startswith("SYNTHESE_METROLOGIQUE_"):
        return 0, "Niveau 0 CAO"
    if base.startswith(LEVEL1_DOC_PREFIXES) or Path(base).suffix.lower() == ".pdf":
        return 1, "Niveau 1 Actif"
    if base.startswith(LEVEL2_STUDY_PREFIXES):
        return 2, "Niveau 2 Etude"
    if isinstance(fm, dict) and fm.get("has_frontmatter"):
        okf_type = str(fm.get("type") or "").strip().lower()
        if okf_type == "synthese_cao":
            return 0, "Niveau 0 CAO"
        if okf_type in ("dossier_technique", "final", "guide", "bom"):
            return 1, "Niveau 1 Actif"
        if okf_type in ("study", "audit"):
            return 2, "Niveau 2 Etude"
    return 3, "Annexe/Code"


def _strip_section_suffix(name: str) -> str:
    m = _SECTION_KEY_RE.match(name or "")
    if m:
        return f"{m.group(1)}{m.group(2)}"
    return name


def _format_cad_drift_note(doc_check: dict[str, Any], cad_version_num: Any) -> str:
    vers = [str(v) for v in (doc_check.get("versions_found") or []) if v]
    drifted = int(doc_check.get("drifted_parts") or 0)
    checked = int(doc_check.get("checked_parts") or 0)
    parts: list[str] = []
    if vers and cad_version_num:
        parts.append(f"cite {', '.join(vers[:2])} vs CAO active v{cad_version_num}")
    elif cad_version_num:
        parts.append(f"derive vs CAO active v{cad_version_num}")
    if drifted > 0:
        parts.append(f"{drifted}/{checked} derive(s) masse")
    return ", ".join(parts) if parts else "derive CAO detectee"


def _format_badge(
    *,
    label: str,
    doc_date: str,
    freshness_status: str,
    cad_drift_note: str = "",
    lead_days: float | None = None,
    target_level1_rel_path: str = "",
    superseded_by: str = "",
) -> str:
    date_part = f" | {doc_date}" if doc_date else ""
    if freshness_status == "DERIVE_CAO":
        note = f" ({cad_drift_note})" if cad_drift_note else ""
        return f"{label}{date_part} | ALERTE DERIVE CAO{note}"
    if freshness_status == "ETUDE_RECENTE_A_CONSOLIDER":
        tgt_name = os.path.basename(target_level1_rel_path) if target_level1_rel_path else "Niveau 1"
        lead_str = f"+{int(round(lead_days))} j" if lead_days is not None else "plus recente"
        return f"{label}{date_part} | ETUDE RECENTE ({lead_str} vs {tgt_name})"
    if freshness_status == "ETUDE_SUPPLANTEE":
        tgt_name = os.path.basename(superseded_by) if superseded_by else "Niveau 1 plus recent"
        return f"{label}{date_part} | SUPPLANTEE par {tgt_name}"
    if freshness_status == "ARCHIVE":
        return f"{label}{date_part} | ARCHIVE"
    if freshness_status == "HISTORICAL":
        return f"{label}{date_part} | HISTORIQUE FIGE"
    if freshness_status == "SCHEMA_ANTERIEUR_CAO":
        return f"{label}{date_part} | SCHEMA ANTERIEUR CAO"
    return f"{label}{date_part} | ACTIF"


class DocumentAuthorityIndex:
    """Index en memoire des niveaux d'autorite, dates, etats bi-temporels et derives CAO."""

    def __init__(self, docs_root: Path) -> None:
        self.docs_root = Path(docs_root)
        self.by_rel: dict[str, dict[str, Any]] = {}
        self.by_flat: dict[str, str] = {}
        self.by_unique_base: dict[str, str] = {}
        self._build()

    def _build(self) -> None:
        if not self.docs_root.is_dir():
            return
        root_res = self.docs_root.resolve()
        drift_report = audit_cad_doc_drift(docs_root=self.docs_root)
        bitemporal = drift_report.get("bitemporal_hierarchy") or {}
        cad_summary = drift_report.get("cad_summary") or {}
        cad_ver = cad_summary.get("cad_version_num")
        svg_freshness = drift_report.get("svg_freshness") or {}
        svg_ver_drift_by_rel = svg_freshness.get("svgs_version_drift_by_rel") or {}
        svg_older_rels = set(svg_freshness.get("svgs_older_than_cad_rels") or [])

        drift_by_rel: dict[str, dict[str, Any]] = {}
        for dc in drift_report.get("doc_checks") or []:
            if isinstance(dc, dict) and dc.get("rel_path") and dc.get("status") == "drift":
                drift_by_rel[str(dc["rel_path"])] = dc

        pending_by_rel: dict[str, dict[str, Any]] = {}
        for pc in bitemporal.get("pending_consolidations") or []:
            if isinstance(pc, dict) and pc.get("study_rel_path"):
                pending_by_rel[str(pc["study_rel_path"])] = pc

        superseded_by_rel: dict[str, dict[str, Any]] = {}
        for sp in bitemporal.get("superseded_studies") or []:
            if isinstance(sp, dict) and sp.get("study_rel_path"):
                superseded_by_rel[str(sp["study_rel_path"])] = sp

        files = collect_docs_files(self.docs_root)
        base_counts: Counter[str] = Counter(p.name for p in files)

        for p in files:
            try:
                rel = str(p.resolve().relative_to(root_res))
            except ValueError:
                rel = p.name
            fm = parse_okf_frontmatter(p) if p.suffix.lower() == ".md" else {}
            if fm.get("updated"):
                doc_date = str(fm["updated"])
            else:
                try:
                    doc_date = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%d")
                except OSError:
                    doc_date = ""

            tier, label = _classify_tier_and_label(rel, fm=fm)
            cad_drift_note = ""
            lead_days: float | None = None
            target_l1 = ""
            sup_by = ""

            if tier == 4 and rel in svg_ver_drift_by_rel:
                freshness = "DERIVE_CAO"
                vers = svg_ver_drift_by_rel[rel].get("versions_found") or []
                if vers and cad_ver:
                    cad_drift_note = f"cite {', '.join(str(v) for v in vers[:2])} vs CAO active v{cad_ver}"
                else:
                    cad_drift_note = "derive CAO SVG detectee"
            elif tier == 4 and rel in svg_older_rels:
                freshness = "SCHEMA_ANTERIEUR_CAO"
            elif rel in drift_by_rel:
                freshness = "DERIVE_CAO"
                cad_drift_note = _format_cad_drift_note(drift_by_rel[rel], cad_ver)
            elif fm.get("is_historical"):
                freshness = "HISTORICAL"
            elif rel in pending_by_rel:
                freshness = "ETUDE_RECENTE_A_CONSOLIDER"
                pc = pending_by_rel[rel]
                lead_days = pc.get("lead_days")
                target_l1 = str(pc.get("target_level1_rel_path") or "")
            elif rel in superseded_by_rel:
                freshness = "ETUDE_SUPPLANTEE"
                sup_by = str(superseded_by_rel[rel].get("superseded_by") or "")
            else:
                freshness = "ACTIF"

            delta = float(_AUTHORITY_DELTAS.get((tier, freshness), 0.0))
            badge = _format_badge(
                label=label,
                doc_date=doc_date,
                freshness_status=freshness,
                cad_drift_note=cad_drift_note,
                lead_days=lead_days,
                target_level1_rel_path=target_l1,
                superseded_by=sup_by,
            )

            meta = {
                "rel_path": rel,
                "authority_tier": tier,
                "authority_label": label,
                "doc_date": doc_date,
                "freshness_status": freshness,
                "cad_drift_note": cad_drift_note,
                "authority_delta": delta,
                "authority_badge": badge,
                "okf_frontmatter": bool(fm.get("has_frontmatter", False)),
                "okf_type": str(fm.get("type") or ""),
                "okf_cad_version": str(fm.get("cad_version") or ""),
                "okf_depends_on": list(fm.get("depends_on") or []),
                "okf_is_historical": bool(fm.get("is_historical", False)),
            }
            self.by_rel[rel] = meta
            flat = rel.replace("/", "--") if "/" in rel else f"root--{rel}"
            self.by_flat[flat] = rel
            if base_counts.get(p.name, 0) == 1:
                self.by_unique_base[p.name] = rel

    def resolve(self, raw_path: str, content: str = "") -> dict[str, Any]:
        """Resout les metadonnees d'autorite a partir d'un chemin ou d'un en-tete Fichier:."""
        hint = extract_rel_path(content) if content else None
        candidates = [c for c in (hint, raw_path) if c]

        for cand in candidates:
            clean = str(cand).replace("\\", "/").strip()
            if clean in self.by_rel:
                return dict(self.by_rel[clean])
            if clean in self.by_flat:
                return dict(self.by_rel[self.by_flat[clean]])
            stripped = _strip_section_suffix(clean)
            if stripped in self.by_rel:
                return dict(self.by_rel[stripped])
            if stripped in self.by_flat:
                return dict(self.by_rel[self.by_flat[stripped]])
            base = os.path.basename(stripped)
            if base in self.by_unique_base:
                return dict(self.by_rel[self.by_unique_base[base]])

        # Repli pour fichiers hors index actif (ex. archive ou chemin inconnu)
        ref = hint or raw_path or ""
        clean_ref = str(ref).replace("\\", "/").strip()
        tier, label = _classify_tier_and_label(clean_ref)
        parts = set(Path(clean_ref).parts)
        is_arch = bool(_ARCHIVE_PARTS & parts)
        if not is_arch and clean_ref:
            disk_cand = (self.docs_root / clean_ref)
            if disk_cand.is_file() and has_archived_header(disk_cand):
                is_arch = True
        if is_arch:
            return {
                "rel_path": clean_ref,
                "authority_tier": tier,
                "authority_label": label,
                "doc_date": "",
                "freshness_status": "ARCHIVE",
                "cad_drift_note": "",
                "authority_delta": -0.25,
                "authority_badge": _format_badge(
                    label=label, doc_date="", freshness_status="ARCHIVE"
                ),
            }
        return {
            "rel_path": clean_ref,
            "authority_tier": tier,
            "authority_label": label,
            "doc_date": "",
            "freshness_status": "ACTIF",
            "cad_drift_note": "",
            "authority_delta": float(_AUTHORITY_DELTAS.get((tier, "ACTIF"), 0.0)),
            "authority_badge": _format_badge(
                label=label, doc_date="", freshness_status="ACTIF"
            ),
        }


def get_authority_index(docs_root: Path = DEFAULT_DOCS_ROOT) -> DocumentAuthorityIndex:
    """Retourne l'index d'autorite en cache (TTL 30 s)."""
    root_path = Path(docs_root)
    try:
        key = str(root_path.resolve())
    except OSError:
        key = str(root_path)
    now = time.monotonic()
    with _CACHE_LOCK:
        cached = _INDEX_CACHE.get(key)
        if cached is not None and (now - cached[0]) < _CACHE_TTL_S:
            return cached[1]
    idx = DocumentAuthorityIndex(root_path)
    with _CACHE_LOCK:
        _INDEX_CACHE[key] = (time.monotonic(), idx)
    return idx


def resolve_document_authority(
    file_path_or_chunk: str | dict[str, Any],
    *,
    docs_root: Path = DEFAULT_DOCS_ROOT,
) -> dict[str, Any]:
    """Resout les metadonnees d'autorite et le badge d'etat d'un fichier ou d'un chunk."""
    if isinstance(file_path_or_chunk, dict):
        fp = str(file_path_or_chunk.get("file_path") or "")
        content = str(file_path_or_chunk.get("content") or "")
    else:
        fp = str(file_path_or_chunk or "")
        content = ""
    idx = get_authority_index(docs_root)
    return idx.resolve(fp, content=content)


def apply_authority_reranking(
    chunks: list[dict[str, Any]],
    *,
    docs_root: Path = DEFAULT_DOCS_ROOT,
    score_key: str = "rerank_score",
    fallback_score_key: str | None = "cosine_score",
) -> list[dict[str, Any]]:
    """Annote chaque chunk avec son statut temporel/CAO et ajuste son classement final."""
    if not chunks:
        return []
    idx = get_authority_index(docs_root)
    enriched: list[tuple[float, float, int, dict[str, Any]]] = []

    for pos, chunk in enumerate(chunks):
        if not isinstance(chunk, dict):
            continue
        item = dict(chunk)
        fp = str(item.get("file_path") or "")
        content = str(item.get("content") or "")
        meta = idx.resolve(fp, content=content)

        base_raw = item.get(score_key)
        if base_raw is None and fallback_score_key:
            base_raw = item.get(fallback_score_key)
        has_base = base_raw is not None
        try:
            base_val = float(base_raw) if has_base else 0.5
        except (TypeError, ValueError):
            base_val = 0.5

        delta = float(meta["authority_delta"])
        adj_score = round(max(0.0, min(1.0, base_val + delta)), 4)

        item["authority_tier"] = meta["authority_tier"]
        item["authority_label"] = meta["authority_label"]
        item["doc_date"] = meta["doc_date"]
        item["freshness_status"] = meta["freshness_status"]
        item["authority_badge"] = meta["authority_badge"]
        item["cad_drift_note"] = meta["cad_drift_note"]
        item["authority_delta"] = delta
        item["authority_score"] = adj_score
        enriched.append((adj_score, base_val, -pos, item))

    enriched.sort(key=lambda row: (row[0], row[1], row[2]), reverse=True)
    return [row[3] for row in enriched]
