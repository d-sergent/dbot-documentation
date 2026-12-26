#!/opt/homebrew/bin/python3.11
"""Support hybride Open Knowledge Format (OKF) + LightRAG pour D-Bot.

Fournit :
1. Le parseur retro-compatible de frontmatter YAML (cles canoniques OKF et cles
   historiques francaises) via ``yaml.safe_load`` avec repli ligne-par-ligne.
2. Le linter/validateur OKF (couverture frontmatter, liens ``depends_on`` brises,
   versions CAO declarees, archivage par statut).
3. Le generateur deterministe (`0` LLM) de catalogues ``index.md`` conformes a la
   specification Open Knowledge Format (OKF v0.3 — open-knowledge-format/open-knowledge-format)
   (racine avec ``okf_version``, sous-dossiers sans frontmatter), en protegeant
   strictement tout ``INDEX.md`` manuel existant.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import yaml

OKF_SPEC_VERSION = "0.3"
OKF_GENERATED_MARKER = "<!-- okf-auto-index: d-bot -->"
OKF_ARCHIVED_STATUSES = frozenset(
    {"archive", "archivee", "archived", "obsolete", "superseded", "deprecated"}
)
OKF_HISTORICAL_STATUSES = frozenset(
    {"historical", "historique", "frozen", "fige", "figee", "snapshot"}
)
OKF_EMPTY_VALUES = frozenset({"", "none", "null", "nil", "n/a", "na", "-", "~"})
OKF_DOC_TYPES = (
    "synthese_cao",
    "dossier_technique",
    "final",
    "guide",
    "bom",
    "study",
    "audit",
    "concept",
    "reference",
)
OKF_TOP_DOMAINS = (
    "00_Architecture_Centrale",
    "01_Mecanique_et_Chassis",
    "02_Electronique_et_Energie",
    "03_Intelligence_et_Logiciel",
    "04_Perception_et_Sensors",
    "05_Gestion_Projet",
    "Annexes",
)

_FRENCH_MONTHS = {
    "janvier": 1,
    "janv": 1,
    "jan": 1,
    "fevrier": 2,
    "fevr": 2,
    "feb": 2,
    "mars": 3,
    "mar": 3,
    "avril": 4,
    "avr": 4,
    "apr": 4,
    "mai": 5,
    "may": 5,
    "juin": 6,
    "jun": 6,
    "juillet": 7,
    "juil": 7,
    "jul": 7,
    "aout": 8,
    "aug": 8,
    "septembre": 9,
    "sept": 9,
    "sep": 9,
    "octobre": 10,
    "oct": 10,
    "novembre": 11,
    "nov": 11,
    "decembre": 12,
    "dec": 12,
}

_ISO_DATE_RE = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})")
_FR_SLASH_DATE_RE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_FR_TEXT_DATE_RE = re.compile(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})")
_CAD_VER_TOKEN_RE = re.compile(r"\bv(\d{1,4})(?=$|[^0-9])", re.IGNORECASE)

_KEY_ALIASES = {
    "type": "type",
    "type_de_document": "type",
    "title": "title",
    "titre": "title",
    "description": "description",
    "objet": "description",
    "resume": "description",
    "subsystem": "subsystem",
    "sous_systeme": "subsystem",
    "domaine": "subsystem",
    "status": "status",
    "statut": "status",
    "statut_du_document": "status",
    "superseded_by": "superseded_by",
    "remplace_par": "superseded_by",
    "cad_source": "cad_source",
    "modele_cao": "cad_source",
    "modele_cao_de_reference": "cad_source",
    "source_cao": "cad_source",
    "cad_version": "cad_version",
    "version_cao": "cad_version",
    "updated": "updated",
    "timestamp": "updated",
    "date": "updated",
    "date_maj": "updated",
    "mis_a_jour": "updated",
    "tags": "tags",
    "depends_on": "depends_on",
    "dependances": "depends_on",
    "documents_associes": "depends_on",
    "sources": "depends_on",
    "okf_version": "okf_version",
    "license": "license",
    "licence": "license",
}


def _fold_ascii(text: str) -> str:
    nfd = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(ch for ch in nfd if not unicodedata.combining(ch))


def _norm_key(key: Any) -> str:
    folded = _fold_ascii(str(key or "")).lower().strip()
    folded = re.sub(r"[\s-]+", "_", folded)
    folded = re.sub(r"[^a-z0-9_]", "", folded)
    return _KEY_ALIASES.get(folded, folded)


def _clean_scalar(val: Any) -> str:
    if val is None:
        return ""
    if isinstance(val, (datetime, date)):
        iso, _ = parse_okf_date(val)
        return iso
    if isinstance(val, bool):
        return "true" if val else "false"
    txt = str(val).strip()
    if len(txt) >= 2 and ((txt[0] == '"' and txt[-1] == '"') or (txt[0] == "'" and txt[-1] == "'")):
        txt = txt[1:-1].strip()
    if txt.lower() in OKF_EMPTY_VALUES:
        return ""
    return txt


def _clean_str_list(val: Any) -> list[str]:
    if val is None:
        return []
    items: list[str] = []
    if isinstance(val, (list, tuple, set)):
        raw_items = list(val)
    elif isinstance(val, str):
        stripped = val.strip()
        if not stripped:
            return []
        if stripped.startswith("[") and stripped.endswith("]"):
            stripped = stripped[1:-1]
        raw_items = [part for part in stripped.split(",")]
    else:
        raw_items = [str(val)]

    for entry in raw_items:
        cleaned = _clean_scalar(entry)
        if cleaned and cleaned not in items:
            items.append(cleaned)
    return items


def parse_okf_date(raw: Any) -> tuple[str, float | None]:
    """Parse une date OKF (ISO, DD/MM/YYYY ou texte francais) en (YYYY-MM-DD, epoch UTC)."""
    if raw is None or isinstance(raw, bool):
        return "", None
    if isinstance(raw, datetime):
        dt = raw if raw.tzinfo is not None else raw.replace(tzinfo=timezone.utc)
        dt_utc = dt.astimezone(timezone.utc)
        return dt_utc.strftime("%Y-%m-%d"), dt_utc.timestamp()
    if isinstance(raw, date):
        dt = datetime(raw.year, raw.month, raw.day, tzinfo=timezone.utc)
        return dt.strftime("%Y-%m-%d"), dt.timestamp()

    text = _fold_ascii(str(raw)).strip()
    if not text or text.lower() in OKF_EMPTY_VALUES:
        return "", None

    m_iso = _ISO_DATE_RE.search(text)
    if m_iso:
        try:
            y, m, d = int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3))
            dt = datetime(y, m, d, tzinfo=timezone.utc)
            return dt.strftime("%Y-%m-%d"), dt.timestamp()
        except ValueError:
            pass

    m_fr_slash = _FR_SLASH_DATE_RE.search(text)
    if m_fr_slash:
        try:
            d, m, y = int(m_fr_slash.group(1)), int(m_fr_slash.group(2)), int(m_fr_slash.group(3))
            dt = datetime(y, m, d, tzinfo=timezone.utc)
            return dt.strftime("%Y-%m-%d"), dt.timestamp()
        except ValueError:
            pass

    m_fr_txt = _FR_TEXT_DATE_RE.search(text)
    if m_fr_txt:
        day_i = int(m_fr_txt.group(1))
        month_tok = m_fr_txt.group(2).lower()
        year_i = int(m_fr_txt.group(3))
        month_i = _FRENCH_MONTHS.get(month_tok)
        if month_i:
            try:
                dt = datetime(year_i, month_i, day_i, tzinfo=timezone.utc)
                return dt.strftime("%Y-%m-%d"), dt.timestamp()
            except ValueError:
                pass

    return "", None


def _normalize_doc_type(raw_type: str, filename: str = "") -> str:
    folded = _fold_ascii(raw_type).lower().strip()
    if folded:
        if folded in OKF_DOC_TYPES or folded == "index":
            return folded
        if "synthese" in folded and ("cao" in folded or "metrolog" in folded):
            return "synthese_cao"
        if "dossier" in folded:
            return "dossier_technique"
        if "bom" in folded or "nomenclature" in folded:
            return "bom"
        if "final" in folded or "consolide" in folded:
            return "final"
        if "guide" in folded:
            return "guide"
        if "etude" in folded or "study" in folded:
            return "study"
        if "audit" in folded:
            return "audit"
        if "index" in folded:
            return "index"
        if "concept" in folded:
            return "concept"
        if "reference" in folded:
            return "reference"

    base = os.path.basename(filename or "")
    upper = base.upper()
    if upper.startswith("SYNTHESE_METROLOGIQUE_"):
        return "synthese_cao"
    if upper.startswith("FINAL_BOM_"):
        return "bom"
    if upper.startswith("FINAL_"):
        return "final"
    if upper.startswith("DOSSIER_TECHNIQUE_"):
        return "dossier_technique"
    if upper.startswith("GUIDE_COMPLET_"):
        return "guide"
    if upper.startswith("STUDY_"):
        return "study"
    if upper.startswith("AUDIT_"):
        return "audit"
    if base.lower() == "index.md":
        return "index"
    return folded


def _fallback_parse_yaml_lines(block: str) -> dict[str, Any]:
    """Parseur ligne-a-ligne resilient pour frontmatter legacy avec deux-points non quotes."""
    data: dict[str, Any] = {}
    current_list_key: str | None = None
    for raw_line in block.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- ") and current_list_key is not None:
            existing = data.get(current_list_key)
            if not isinstance(existing, list):
                existing = []
                data[current_list_key] = existing
            existing.append(stripped[2:].strip())
            continue
        if ":" in line and not line[0].isspace():
            key_raw, val_raw = line.split(":", 1)
            k = key_raw.strip()
            v = val_raw.strip()
            if not k:
                current_list_key = None
                continue
            if v == "":
                data[k] = []
                current_list_key = k
            else:
                data[k] = v
                current_list_key = None
        else:
            current_list_key = None
    return data


def _extract_frontmatter_block(head_text: str) -> tuple[bool, str]:
    clean = (head_text or "").lstrip("\ufeff")
    lines = clean.splitlines()
    if not lines or lines[0].strip() != "---":
        return False, ""
    body: list[str] = []
    for line in lines[1:]:
        s = line.strip()
        if s in ("---", "..."):
            return True, "\n".join(body)
        body.append(line)
    return False, ""


def _empty_frontmatter_result(filename: str = "", parse_error: str = "") -> dict[str, Any]:
    return {
        "has_frontmatter": False,
        "okf_version": "",
        "license": "",
        "type": _normalize_doc_type("", filename=filename),
        "title": "",
        "description": "",
        "subsystem": "",
        "status": "active",
        "superseded_by": "",
        "is_archived": False,
        "is_historical": False,
        "cad_source": "",
        "cad_version": "",
        "cad_version_raw": "",
        "cad_version_num": None,
        "updated": "",
        "updated_ts": None,
        "tags": [],
        "depends_on": [],
        "parse_error": parse_error,
    }


def parse_okf_frontmatter(path_or_text: Path | str) -> dict[str, Any]:
    """Parse le frontmatter YAML OKF (ou legacy francais) d'un fichier Markdown ou texte."""
    filename = ""
    if isinstance(path_or_text, Path):
        filename = path_or_text.name
        if not path_or_text.is_file():
            return _empty_frontmatter_result(filename=filename)
        try:
            with path_or_text.open("r", encoding="utf-8", errors="replace") as fh:
                head_text = fh.read(4096)
        except OSError:
            return _empty_frontmatter_result(filename=filename)
    else:
        head_text = str(path_or_text or "")[:8192]

    has_fm, yaml_block = _extract_frontmatter_block(head_text)
    if not has_fm:
        return _empty_frontmatter_result(filename=filename)

    parsed_raw: Any = None
    parse_error = ""
    if yaml_block.strip():
        try:
            parsed_raw = yaml.safe_load(yaml_block)
        except yaml.YAMLError as exc:
            fallback = _fallback_parse_yaml_lines(yaml_block)
            if fallback:
                parsed_raw = fallback
            else:
                parse_error = str(exc)
    else:
        parsed_raw = {}

    if not isinstance(parsed_raw, dict):
        fallback = _fallback_parse_yaml_lines(yaml_block)
        if fallback:
            parsed_raw = fallback
        else:
            res = _empty_frontmatter_result(
                filename=filename,
                parse_error=parse_error or "Frontmatter YAML non objet",
            )
            res["has_frontmatter"] = True
            return res

    norm_map: dict[str, Any] = {}
    for k, v in parsed_raw.items():
        nk = _norm_key(k)
        if nk:
            norm_map[nk] = v

    raw_status = _fold_ascii(_clean_scalar(norm_map.get("status"))).lower()
    status = raw_status if raw_status else "active"
    superseded_by = _clean_scalar(norm_map.get("superseded_by"))
    is_archived = (status in OKF_ARCHIVED_STATUSES) or bool(superseded_by)
    is_historical = (status in OKF_HISTORICAL_STATUSES) and not is_archived

    cad_source = _clean_scalar(norm_map.get("cad_source"))
    cad_ver_raw = _clean_scalar(norm_map.get("cad_version"))
    cad_ver = ""
    cad_ver_num: int | None = None
    m_src_torse = re.search(r"Torse-123\s*v(\d+)", cad_source, re.IGNORECASE) if cad_source else None
    if m_src_torse:
        cad_ver_num = int(m_src_torse.group(1))
        cad_ver = f"v{cad_ver_num}"
    else:
        for candidate in (cad_ver_raw, cad_source):
            if not candidate:
                continue
            m_ver = _CAD_VER_TOKEN_RE.search(candidate)
            if m_ver:
                cad_ver_num = int(m_ver.group(1))
                cad_ver = f"v{cad_ver_num}"
                break
            if candidate.isdigit():
                cad_ver_num = int(candidate)
                cad_ver = f"v{cad_ver_num}"
                break

    updated_iso, updated_ts = parse_okf_date(norm_map.get("updated"))
    doc_type = _normalize_doc_type(_clean_scalar(norm_map.get("type")), filename=filename)

    return {
        "has_frontmatter": True,
        "okf_version": _clean_scalar(norm_map.get("okf_version")),
        "license": _clean_scalar(norm_map.get("license")),
        "type": doc_type,
        "title": _clean_scalar(norm_map.get("title")),
        "description": _clean_scalar(norm_map.get("description")),
        "subsystem": _clean_scalar(norm_map.get("subsystem")),
        "status": status,
        "superseded_by": superseded_by,
        "is_archived": is_archived,
        "is_historical": is_historical,
        "cad_source": cad_source,
        "cad_version": cad_ver,
        "cad_version_raw": cad_ver_raw,
        "cad_version_num": cad_ver_num,
        "updated": updated_iso,
        "updated_ts": updated_ts,
        "tags": _clean_str_list(norm_map.get("tags")),
        "depends_on": _clean_str_list(norm_map.get("depends_on")),
        "parse_error": parse_error,
    }


def is_okf_auto_index_file(path: Path) -> bool:
    """Identifie strictement un catalogue ``index.md`` auto-genere par OKF (jamais ``INDEX.md`` manuel)."""
    if not path.is_file() or path.name.lower() != "index.md":
        return False
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            head = fh.read(1024)
    except OSError:
        return False
    if OKF_GENERATED_MARKER in head:
        return True
    fm = parse_okf_frontmatter(head)
    return bool(fm.get("has_frontmatter") and fm.get("okf_version"))


def _resolve_depends_on_target(doc_path: Path, docs_root: Path, ref: str) -> Path | None:
    """Resout un lien depends_on selon la regle OKF 0.3 (/ = racine bundle, sinon repertoire du fichier)."""
    clean = str(ref or "").strip()
    if not clean or "://" in clean or clean.startswith("mailto:"):
        return None
    clean = clean.split("#", 1)[0].strip()
    if not clean:
        return None
    root_res = Path(docs_root).resolve()
    if clean.startswith("/"):
        rel_root = clean.lstrip("/")
        if not rel_root:
            return None
        cand = (root_res / rel_root).resolve()
        if not cand.is_relative_to(root_res):
            return None
        return cand if cand.exists() else None
    cand = (doc_path.parent / clean).resolve()
    return cand if cand.exists() else None


def validate_okf_corpus(docs_root: Path) -> dict[str, Any]:
    """Audite la couverture et la conformite OKF des fichiers Markdown actifs."""
    from rag_chunking import collect_docs_files  # noqa: E402

    root = Path(docs_root)
    if not root.is_dir():
        return {
            "docs_root": str(root),
            "total_md": 0,
            "with_frontmatter": 0,
            "okf_coverage_pct": 0.0,
            "archived_by_frontmatter": [],
            "historical_by_frontmatter": [],
            "broken_depends_on": [],
            "parse_errors": [],
            "docs_with_cad_version": [],
            "frontmatter_files": [],
        }

    root_res = root.resolve()
    md_files = [p for p in collect_docs_files(root) if p.suffix.lower() == ".md"]
    # Inclure aussi dans le comptage d'archivage les .md exclus uniquement par frontmatter
    frontmatter_files: list[dict[str, Any]] = []
    broken_depends_on: list[dict[str, str]] = []
    parse_errors: list[dict[str, str]] = []
    docs_with_cad_version: list[dict[str, Any]] = []
    archived_by_frontmatter: list[dict[str, str]] = []
    historical_by_frontmatter: list[dict[str, str]] = []

    for p in sorted(root.rglob("*.md")):
        if any(
            part in p.parts
            for part in (
                ".git",
                ".continue",
                "__pycache__",
                "Archives",
                "00_Archives_Recherche",
                ".kilo",
                ".gemini",
                ".cursor",
                ".roo",
                "scratch",
                "cad_views",
                "node_modules",
                "models_cache",
            )
        ):
            continue
        if is_okf_auto_index_file(p):
            continue
        fm = parse_okf_frontmatter(p)
        try:
            rel = str(p.resolve().relative_to(root_res))
        except ValueError:
            rel = p.name

        if fm["has_frontmatter"] and fm["is_archived"]:
            archived_by_frontmatter.append(
                {
                    "rel_path": rel,
                    "status": fm["status"],
                    "superseded_by": fm["superseded_by"],
                }
            )

    for p in md_files:
        try:
            rel = str(p.resolve().relative_to(root_res))
        except ValueError:
            rel = p.name
        fm = parse_okf_frontmatter(p)
        if not fm["has_frontmatter"]:
            continue
        frontmatter_files.append(
            {
                "rel_path": rel,
                "type": fm["type"],
                "status": fm["status"],
                "is_historical": fm["is_historical"],
                "updated": fm["updated"],
                "cad_version": fm["cad_version"],
            }
        )
        if fm["is_historical"]:
            historical_by_frontmatter.append(
                {
                    "rel_path": rel,
                    "status": fm["status"],
                    "updated": fm["updated"],
                }
            )
        if fm["parse_error"]:
            parse_errors.append({"rel_path": rel, "error": fm["parse_error"]})
        if fm["cad_version"]:
            docs_with_cad_version.append(
                {
                    "rel_path": rel,
                    "cad_source": fm["cad_source"],
                    "cad_version": fm["cad_version"],
                }
            )
        for dep in fm["depends_on"]:
            if _resolve_depends_on_target(p, root_res, dep) is None:
                broken_depends_on.append({"rel_path": rel, "depends_on": dep})

    total_md = len(md_files)
    with_fm = len(frontmatter_files)
    cov_pct = round((with_fm / total_md) * 100.0, 1) if total_md > 0 else 0.0
    return {
        "docs_root": str(root),
        "total_md": total_md,
        "with_frontmatter": with_fm,
        "okf_coverage_pct": cov_pct,
        "archived_by_frontmatter": archived_by_frontmatter,
        "historical_by_frontmatter": historical_by_frontmatter,
        "broken_depends_on": broken_depends_on,
        "parse_errors": parse_errors,
        "docs_with_cad_version": docs_with_cad_version,
        "frontmatter_files": frontmatter_files,
    }


def _find_case_insensitive_index(folder: Path) -> Path | None:
    if not folder.is_dir():
        return None
    for child in sorted(folder.iterdir()):
        if child.is_file() and child.name.lower() == "index.md":
            return child
    return None


def generate_okf_indexes(docs_root: Path, *, write: bool = False) -> dict[str, Any]:
    """Genere les catalogues ``index.md`` conformes OKF sans ecraser de ``INDEX.md`` manuel."""
    from rag_authority import DocumentAuthorityIndex  # noqa: E402
    from rag_chunking import collect_docs_files  # noqa: E402

    root = Path(docs_root)
    if not root.is_dir():
        return {
            "docs_root": str(root),
            "write": write,
            "planned_writes": [],
            "written_files": [],
            "skipped_manual": [],
            "previews": {},
        }

    root_res = root.resolve()
    auth_index = DocumentAuthorityIndex(root)
    active_mds = [p for p in collect_docs_files(root) if p.suffix.lower() == ".md"]
    today_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    domain_docs: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    for p in active_mds:
        try:
            rel = str(p.resolve().relative_to(root_res))
        except ValueError:
            rel = p.name
        parts = Path(rel).parts
        if not parts or parts[0] not in OKF_TOP_DOMAINS:
            continue
        domain = parts[0]
        meta = auth_index.resolve(rel)
        domain_docs.setdefault(domain, []).append((rel, meta))

    planned_writes: list[str] = []
    written_files: list[str] = []
    skipped_manual: list[str] = []
    previews: dict[str, str] = {}
    domain_catalog_links: dict[str, str] = {}

    for domain in OKF_TOP_DOMAINS:
        domain_dir = root / domain
        if not domain_dir.is_dir():
            continue
        existing = _find_case_insensitive_index(domain_dir)
        if existing is not None and not is_okf_auto_index_file(existing):
            manual_rel = str(existing.resolve().relative_to(root_res))
            skipped_manual.append(manual_rel)
            domain_catalog_links[domain] = f"./{manual_rel}"
            continue

        target_path = domain_dir / "index.md"
        target_rel = f"{domain}/index.md"
        domain_catalog_links[domain] = f"./{target_rel}"

        # Specification Google Cloud OKF : les index.md imbriques NE doivent PAS avoir de frontmatter YAML
        lines = [
            OKF_GENERATED_MARKER,
            f"# {domain.replace('_', ' ')}",
            "",
            f"> Catalogue OKF auto-genere le {today_iso} — ne pas editer manuellement.",
            "",
        ]
        entries = domain_docs.get(domain) or []
        tier_groups = [
            (0, "Niveau 0 — Syntheses Metrologiques CAO"),
            (1, "Niveau 1 — Documents Actifs (FINAL / DOSSIER_TECHNIQUE / GUIDE)"),
            (2, "Niveau 2 — Etudes & Audits (STUDY / AUDIT)"),
            (3, "Autres Documents & Annexes"),
        ]
        for tier_id, heading in tier_groups:
            subset = [item for item in entries if int(item[1].get("authority_tier", 3)) == tier_id]
            if not subset:
                continue
            lines.append(f"## {heading}")
            lines.append("")
            for rel_doc, meta in sorted(subset, key=lambda it: it[0]):
                rel_from_domain = os.path.relpath(root_res / rel_doc, domain_dir.resolve()).replace(
                    "\\", "/"
                )
                badge = str(meta.get("authority_badge") or "ACTIF")
                lines.append(f"- [{os.path.basename(rel_doc)}](./{rel_from_domain}) — `{badge}`")
            lines.append("")

        content = "\n".join(lines).rstrip() + "\n"
        planned_writes.append(target_rel)
        previews[target_rel] = content
        if write:
            target_path.write_text(content, encoding="utf-8")
            written_files.append(target_rel)

    # Racine index.md (seul fichier autorise a declarer okf_version)
    existing_root = _find_case_insensitive_index(root)
    if existing_root is not None and not is_okf_auto_index_file(existing_root):
        skipped_manual.append(existing_root.name)
    else:
        root_lines = [
            "---",
            f'okf_version: "{OKF_SPEC_VERSION}"',
            "type: index",
            "title: D-Bot Documentation Knowledge Base",
            "description: Catalogue racine OKF genere automatiquement depuis les metadonnees et l'autorite RAG D-Bot.",
            f"updated: {today_iso}",
            "---",
            OKF_GENERATED_MARKER,
            "# D-Bot — Catalogue OKF de la Documentation",
            "",
            "| Domaine | Catalogue | Documents actifs |",
            "| :--- | :--- | ---: |",
        ]
        for domain in OKF_TOP_DOMAINS:
            if domain not in domain_catalog_links:
                continue
            link = domain_catalog_links[domain]
            count = len(domain_docs.get(domain) or [])
            note = " (manuel)" if link.lstrip("./") in skipped_manual else ""
            root_lines.append(f"| `{domain}` | [{os.path.basename(link)}{note}]({link}) | {count} |")
        root_lines.append("")
        root_content = "\n".join(root_lines)
        planned_writes.insert(0, "index.md")
        previews["index.md"] = root_content
        if write:
            (root / "index.md").write_text(root_content, encoding="utf-8")
            written_files.insert(0, "index.md")

    return {
        "docs_root": str(root),
        "write": write,
        "planned_writes": planned_writes,
        "written_files": written_files,
        "skipped_manual": skipped_manual,
        "previews": previews,
    }


def render_okf_template(
    doc_type: str = "dossier_technique",
    *,
    title: str = "",
    subsystem: str = "",
    cad_source: str = "",
    cad_version: str = "",
    updated: str = "",
    depends_on: list[str] | None = None,
    status: str = "active",
    superseded_by: str = "",
) -> str:
    """Genere un en-tete YAML OKF pret a copier pour un document Markdown D-Bot."""
    eff_type = _normalize_doc_type(doc_type) or "dossier_technique"
    today_iso = updated or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    deps = list(depends_on) if depends_on else ["./SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md"]
    payload: dict[str, Any] = {
        "type": eff_type,
        "title": title or "<Titre exact du document>",
        "subsystem": subsystem or "Torse_et_Bassin",
        "status": status or "active",
        "superseded_by": superseded_by or "",
    }
    if cad_source:
        payload["cad_source"] = cad_source
    if cad_version:
        payload["cad_version"] = cad_version
    payload["updated"] = today_iso
    payload["depends_on"] = deps
    dumped = yaml.safe_dump(payload, sort_keys=False, allow_unicode=True).rstrip()
    return f"---\n{dumped}\n---\n"


def _resolve_safe_md_path(
    rel_path: str,
    docs_root: Path,
    *,
    forbid_code_and_archives: bool = False,
) -> tuple[Path, str]:
    clean_rel = str(rel_path or "").strip()
    if not clean_rel or "\x00" in clean_rel:
        raise ValueError("Chemin relatif invalide.")
    root_res = Path(docs_root).resolve()
    target = (root_res / clean_rel).resolve()
    if not target.is_relative_to(root_res):
        raise ValueError(f"Chemin hors workspace interdit : {rel_path}")
    if target.suffix.lower() != ".md":
        raise ValueError(f"Seuls les fichiers .md sont pris en charge : {rel_path}")
    if not target.is_file():
        raise ValueError(f"Fichier introuvable : {rel_path}")
    norm_rel = str(target.relative_to(root_res)).replace("\\", "/")
    parts = Path(norm_rel).parts
    if forbid_code_and_archives:
        if parts and parts[0].lower() == "code":
            raise ValueError(f"Modification OKF interdite sous Code/ : {norm_rel}")
        if {"Archives", "00_Archives_Recherche"} & set(parts):
            raise ValueError(f"Fichier deja situe dans un dossier d'archives : {norm_rel}")
    return target, norm_rel


def _extract_first_h1(md_text: str) -> str:
    for line in (md_text or "").splitlines():
        s = line.strip()
        if s.startswith("# "):
            title = s[2:].strip()
            # Nettoyer un eventuel prefixe emoji decoratif simple sans casser les titres techniques
            return title[:180]
    return ""


def _read_torse_cad_version_hint(docs_root: Path) -> tuple[str, str]:
    docs_dir = Path(docs_root)
    env_engine = os.environ.get("DBOT_CAD_ENGINE", "physcad").strip().lower()
    if env_engine != "fusion":
        env_root = os.environ.get("DBOT_CAD_EXPORTS_ROOT", "").strip()
        physcad_root = Path(env_root) if env_root else (docs_dir.resolve().parent / "Exports_CAO_DBot_PhysCAD")
        physcad_audit = physcad_root / "01_Torse_et_Bassin" / "Audits" / "AUDIT_METROLOGIQUE_Torse_et_Bassin.json"
        if physcad_audit.is_file():
            ver_str = ""
            versions_path = physcad_root / "_Archives_Jalons" / "VERSIONS.json"
            if versions_path.is_file():
                try:
                    v_list = json.loads(versions_path.read_text(encoding="utf-8", errors="replace"))
                    if isinstance(v_list, list):
                        torse_items = [
                            it for it in v_list
                            if isinstance(it, dict) and str(it.get("sub") or "torse").lower() == "torse"
                        ]
                        if torse_items:
                            torse_items.sort(key=lambda it: str(it.get("date") or ""))
                            rev = str(torse_items[-1].get("rev") or "").strip()
                            m_rev = _CAD_VER_TOKEN_RE.search(rev)
                            if m_rev:
                                ver_str = f"v{int(m_rev.group(1))}"
                except (OSError, json.JSONDecodeError):
                    pass
            try:
                p_raw = json.loads(physcad_audit.read_text(encoding="utf-8", errors="replace"))
                p_name = str(((p_raw.get("metadata") or {}).get("document_name")) or "").strip()
            except (OSError, json.JSONDecodeError):
                p_name = ""
            return p_name or "Torse_Full_All_Master (PhysCAD)", ver_str

    cad_json = docs_dir / "01_Mecanique_et_Chassis" / "Torse_et_Bassin" / "Audits" / "AUDIT_METROLOGIQUE_Torse_et_Bassin.json"
    if not cad_json.is_file():
        return "", ""
    try:
        raw = json.loads(cad_json.read_text(encoding="utf-8", errors="replace"))
    except (OSError, json.JSONDecodeError):
        return "", ""
    doc_name = str(((raw.get("metadata") or {}).get("document_name")) or "").strip()
    if not doc_name:
        return "", ""
    m = _CAD_VER_TOKEN_RE.search(doc_name)
    if not m:
        return doc_name, ""
    ver = f"v{int(m.group(1))}"
    src = re.sub(r"\s+v\d+\b.*$", "", doc_name, flags=re.IGNORECASE).strip() or doc_name
    return src, ver


def build_prefilled_okf_template(rel_path: str, docs_root: Path) -> dict[str, Any]:
    """Construit un frontmatter OKF pre-rempli automatiquement pour un fichier Markdown donne."""
    target, norm_rel = _resolve_safe_md_path(rel_path, docs_root, forbid_code_and_archives=False)
    raw_text = target.read_text(encoding="utf-8", errors="replace")
    fm = parse_okf_frontmatter(target)

    doc_type = fm.get("type") or _normalize_doc_type("", filename=target.name) or "dossier_technique"
    title = fm.get("title") or _extract_first_h1(raw_text) or target.stem.replace("_", " ")
    parent_name = target.parent.name if target.parent != Path(docs_root).resolve() else "Racine"
    subsystem = fm.get("subsystem") or parent_name
    updated = fm.get("updated") or datetime.fromtimestamp(
        target.stat().st_mtime, tz=timezone.utc
    ).strftime("%Y-%m-%d")

    cad_source = fm.get("cad_source") or ""
    cad_version = fm.get("cad_version") or ""
    if "Torse_et_Bassin" in Path(norm_rel).parts and (not cad_source or not cad_version):
        hint_src, hint_ver = _read_torse_cad_version_hint(docs_root)
        cad_source = cad_source or hint_src
        cad_version = cad_version or hint_ver

    deps = list(fm.get("depends_on") or [])
    if not deps and target.parent.is_dir():
        ref_prefixes = ("SYNTHESE_METROLOGIQUE_", "FINAL_BOM_", "FINAL_", "DOSSIER_TECHNIQUE_")
        siblings = sorted(
            p.name
            for p in target.parent.iterdir()
            if p.is_file()
            and p.suffix.lower() == ".md"
            and p != target
            and p.name.startswith(ref_prefixes)
        )
        deps = [f"./{name}" for name in siblings[:3]]

    yaml_block = render_okf_template(
        doc_type=doc_type,
        title=title,
        subsystem=subsystem,
        cad_source=cad_source,
        cad_version=cad_version,
        updated=updated,
        depends_on=deps or ["./INDEX.md"],
        status=fm.get("status") or "active",
        superseded_by=fm.get("superseded_by") or "",
    )
    return {
        "rel_path": norm_rel,
        "has_frontmatter": bool(fm.get("has_frontmatter")),
        "yaml_block": yaml_block,
        "metadata": {
            "type": doc_type,
            "title": title,
            "subsystem": subsystem,
            "status": fm.get("status") or "active",
            "superseded_by": fm.get("superseded_by") or "",
            "cad_source": cad_source,
            "cad_version": cad_version,
            "updated": updated,
            "depends_on": deps,
        },
    }


def _split_frontmatter_and_body(raw_text: str) -> tuple[bool, str, str]:
    clean = (raw_text or "").lstrip("\ufeff")
    lines = clean.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return False, "", clean
    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            return True, "".join(lines[1:idx]), "".join(lines[idx + 1 :])
    return False, "", clean


def archive_markdown_with_okf(
    rel_path: str,
    docs_root: Path,
    *,
    superseded_by: str = "",
    dry_run: bool = False,
) -> dict[str, Any]:
    """Ajoute ou met a jour le frontmatter OKF pour archiver un .md sans alterer le corps du texte."""
    target, norm_rel = _resolve_safe_md_path(rel_path, docs_root, forbid_code_and_archives=True)
    raw_text = target.read_text(encoding="utf-8", errors="replace")
    had_fm, yaml_raw, body_str = _split_frontmatter_and_body(raw_text)
    today_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    clean_sup = str(superseded_by or "").strip()

    existing_dict: dict[str, Any] = {}
    if had_fm and yaml_raw.strip():
        try:
            loaded = yaml.safe_load(yaml_raw)
            if isinstance(loaded, dict):
                existing_dict = dict(loaded)
        except yaml.YAMLError:
            existing_dict = _fallback_parse_yaml_lines(yaml_raw)

    if had_fm and existing_dict:
        for drop_k in ("status", "statut", "Statut", "superseded_by", "remplace_par", "Remplace par"):
            if drop_k in existing_dict and drop_k not in ("status", "superseded_by"):
                existing_dict.pop(drop_k, None)
        existing_dict["status"] = "archived"
        existing_dict["superseded_by"] = clean_sup
        if "updated" in existing_dict or "Date" not in existing_dict:
            existing_dict["updated"] = today_iso
        dumped = yaml.safe_dump(existing_dict, sort_keys=False, allow_unicode=True).rstrip()
        header_preview = f"---\n{dumped}\n---\n"
    else:
        doc_type = _normalize_doc_type("", filename=target.name) or "study"
        title = _extract_first_h1(body_str) or target.stem.replace("_", " ")
        parent_name = target.parent.name if target.parent != Path(docs_root).resolve() else "Racine"
        payload = {
            "type": doc_type,
            "title": title,
            "subsystem": parent_name,
            "status": "archived",
            "superseded_by": clean_sup,
            "updated": today_iso,
        }
        dumped = yaml.safe_dump(payload, sort_keys=False, allow_unicode=True).rstrip()
        header_preview = f"---\n{dumped}\n---\n"

    if dry_run:
        return {
            "status": "preview",
            "rel_path": norm_rel,
            "had_frontmatter": had_fm,
            "superseded_by": clean_sup,
            "header_preview": header_preview,
            "written": False,
        }

    new_content = header_preview + body_str
    fd, tmp_name = tempfile.mkstemp(prefix=".okf_tmp_", suffix=".md", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(new_content)
        os.replace(tmp_name, target)
    except Exception:
        if os.path.exists(tmp_name):
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
        raise

    try:
        from rag_authority import clear_authority_cache  # noqa: E402

        clear_authority_cache()
    except Exception:
        pass

    return {
        "status": "archived",
        "rel_path": norm_rel,
        "had_frontmatter": had_fm,
        "superseded_by": clean_sup,
        "header_preview": header_preview,
        "written": True,
    }


_DOMAIN_KEYWORDS: dict[str, tuple[str, ...]] = {
    "01_Mecanique_et_Chassis": (
        "torse", "bassin", "waist", "epaule", "hanche", "genou", "cheville", "tete", "cou",
        "bras", "main", "mecanique", "chassis", "cao", "fea", "rb8016", "rs-0", "robstride",
        "pa12", "7075", "cnc", "moteur", "bom", "mcmaster", "vis", "couple", "bride", "urdf",
    ),
    "02_Electronique_et_Energie": (
        "electronique", "energie", "batterie", "48v", "can", "can-fd", "pcb", "pdb",
        "cablage", "fil", "alimentation", "solenoid", "courant", "tension", "relais",
    ),
    "03_Intelligence_et_Logiciel": (
        "logiciel", "software", "jetson", "orin", "ros", "ros2", "rag", "lightrag",
        "llm", "ia", "vla", "inference", "os", "jetpack", "docker", "mcp",
    ),
    "04_Perception_et_Sensors": (
        "perception", "sensor", "capteur", "camera", "oak", "lidar", "imu", "audio",
        "micro", "xmos", "vision", "slam",
    ),
    "05_Gestion_Projet": (
        "projet", "roadmap", "achat", "achats", "budget", "planning", "master", "v1",
    ),
    "00_Architecture_Centrale": (
        "architecture", "synthese", "global", "bilan", "ressource", "overview",
    ),
    "Annexes": (
        "annexe", "etabli", "support", "imprimante", "qidi", "nestworks", "outillage",
    ),
}


def build_okf_catalog_context(
    docs_root: Path,
    *,
    query: str = "",
    domain: str | None = None,
    max_chars: int = 8000,
) -> dict[str, Any]:
    """Charge les catalogues OKF pertinents (sur disque ou en memoire live) pour Chat D-Bot."""
    root = Path(docs_root)
    if not root.is_dir():
        return {"selected_domains": [], "catalog_text": "", "sources": []}

    selected: list[str] = []
    clean_domain = str(domain or "").strip().strip("/")
    if clean_domain and clean_domain in OKF_TOP_DOMAINS:
        selected.append(clean_domain)
    else:
        q_fold = _fold_ascii(query or "").lower()
        scored: list[tuple[int, str]] = []
        for dom, kws in _DOMAIN_KEYWORDS.items():
            hits = sum(1 for kw in kws if kw in q_fold)
            if hits > 0:
                scored.append((hits, dom))
        scored.sort(key=lambda item: (-item[0], item[1]))
        selected = [dom for _, dom in scored[:2]]

    if not selected:
        selected = ["__ROOT__", "00_Architecture_Centrale", "01_Mecanique_et_Chassis"]
    elif "__ROOT__" not in selected:
        selected = ["__ROOT__"] + selected

    fallback_previews: dict[str, str] | None = None
    blocks: list[str] = []
    sources: list[dict[str, Any]] = []
    budget = max(800, int(max_chars))
    used = 0

    for item in selected:
        if item == "__ROOT__":
            disk_cand = _find_case_insensitive_index(root)
            rel_key = disk_cand.name if disk_cand is not None else "index.md"
            text = ""
            if disk_cand is not None and disk_cand.is_file():
                text = disk_cand.read_text(encoding="utf-8", errors="replace")
            else:
                if fallback_previews is None:
                    fallback_previews = generate_okf_indexes(root, write=False).get("previews") or {}
                text = fallback_previews.get("index.md", "")
        else:
            dom_dir = root / item
            disk_cand = _find_case_insensitive_index(dom_dir)
            rel_key = f"{item}/{disk_cand.name}" if disk_cand is not None else f"{item}/index.md"
            text = ""
            if disk_cand is not None and disk_cand.is_file():
                text = disk_cand.read_text(encoding="utf-8", errors="replace")
            else:
                if fallback_previews is None:
                    fallback_previews = generate_okf_indexes(root, write=False).get("previews") or {}
                text = fallback_previews.get(f"{item}/index.md", "")

        if not text.strip():
            continue
        remaining = budget - used
        if remaining <= 120:
            break
        excerpt = text.strip()[:remaining]
        used += len(excerpt)
        blocks.append(f"[Catalogue OKF | {rel_key}]\n{excerpt}")
        sources.append(
            {
                "index": len(sources) + 1,
                "rel_path": rel_key,
                "score": 1.0,
                "section_key": None,
                "snippet": excerpt[:380],
                "authority_badge": "Catalogue OKF",
                "freshness_status": "ACTIF",
                "authority_label": "Catalogue OKF",
                "doc_date": "",
                "cad_drift_note": "",
            }
        )

    return {
        "selected_domains": [s["rel_path"] for s in sources],
        "catalog_text": "\n\n".join(blocks),
        "sources": sources,
    }


def extract_okf_dependency_edges(docs_root: Path) -> list[dict[str, Any]]:
    """Extrait les arretes certifiees ``depends_on`` depuis les frontmatters OKF actifs."""
    from rag_chunking import collect_docs_files  # noqa: E402

    root = Path(docs_root)
    if not root.is_dir():
        return []
    root_res = root.resolve()
    edges: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    for p in collect_docs_files(root):
        if p.suffix.lower() != ".md":
            continue
        fm = parse_okf_frontmatter(p)
        if not fm.get("has_frontmatter") or not fm.get("depends_on"):
            continue
        try:
            src_rel = str(p.resolve().relative_to(root_res)).replace("\\", "/")
        except ValueError:
            src_rel = p.name
        src_dom = Path(src_rel).parts[0] if "/" in src_rel else "Racine"

        for dep in fm["depends_on"]:
            resolved = _resolve_depends_on_target(p, root_res, dep)
            if resolved is None:
                continue
            try:
                tgt_rel = str(resolved.resolve().relative_to(root_res)).replace("\\", "/")
            except ValueError:
                continue
            pair = (src_rel, tgt_rel)
            if src_rel == tgt_rel or pair in seen:
                continue
            seen.add(pair)
            tgt_dom = Path(tgt_rel).parts[0] if "/" in tgt_rel else "Racine"
            edges.append(
                {
                    "source_rel": src_rel,
                    "target_rel": tgt_rel,
                    "source_domain": src_dom,
                    "target_domain": tgt_dom,
                    "source_name": os.path.basename(src_rel),
                    "target_name": os.path.basename(tgt_rel),
                    "certified_okf": True,
                }
            )
    return edges


def _split_frontmatter_lines(text: str) -> tuple[bool, list[str], list[str], str]:
    has_bom = text.startswith("\ufeff")
    clean = text[1:] if has_bom else text
    lines = clean.splitlines()
    if not lines or lines[0].strip() != "---":
        return False, [], [], "\ufeff" if has_bom else ""
    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            return True, lines[: idx + 1], lines[idx + 1 :], ("\ufeff" if has_bom else "")
    return False, [], [], "\ufeff" if has_bom else ""


def _resolve_repair_candidate(
    doc_path: Path,
    docs_root: Path,
    raw_ref: str,
    by_basename: dict[str, list[Path]],
) -> str | None:
    clean = str(raw_ref or "").strip()
    if not clean or "://" in clean:
        return None
    base_part, sep, frag = clean.partition("#")
    norm_base = base_part.replace("\\", "/").strip()
    if not norm_base:
        return None
    suffix = f"{sep}{frag}" if sep else ""

    stripped_tail = re.sub(r"^(?:\.\./|\./)+", "", norm_base).strip("/")
    resolved_target: Path | None = None
    if stripped_tail:
        for anchor in (doc_path.parent, docs_root):
            cand = (anchor / stripped_tail).resolve()
            if cand.is_file() and cand.is_relative_to(docs_root):
                resolved_target = cand
                break

    if resolved_target is None:
        base_name = os.path.basename(stripped_tail or norm_base)
        matches = by_basename.get(base_name) or []
        if len(matches) == 1:
            cand = matches[0].resolve()
            if cand.is_file() and cand.is_relative_to(docs_root):
                resolved_target = cand

    if resolved_target is None:
        return None

    rel_out = os.path.relpath(resolved_target, doc_path.parent.resolve()).replace("\\", "/")
    if not rel_out.startswith("../"):
        rel_out = f"./{rel_out}"
    return f"{rel_out}{suffix}"


def _rewrite_depends_on_lines(fm_lines: list[str], replacements: dict[str, str]) -> tuple[list[str], int]:
    """Remplace uniquement les entrees ciblees dans la section ``depends_on`` du frontmatter."""
    out_lines = list(fm_lines)
    applied = 0
    in_depends_block = False

    for idx in range(1, len(out_lines) - 1):
        raw = out_lines[idx]
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if ":" in raw and not raw[0].isspace():
            key_part, val_part = raw.split(":", 1)
            nk = _norm_key(key_part)
            in_depends_block = nk == "depends_on"
            if in_depends_block and val_part.strip():
                new_val = val_part
                for old_ref, new_ref in replacements.items():
                    if old_ref in new_val:
                        new_val = new_val.replace(old_ref, new_ref)
                        applied += 1
                out_lines[idx] = f"{key_part}:{new_val}"
                in_depends_block = False
            continue

        if in_depends_block and stripped.startswith("- "):
            for old_ref, new_ref in replacements.items():
                cand_val = stripped[2:].strip().strip("\"'")
                if cand_val == old_ref:
                    prefix_idx = raw.find("-")
                    prefix = raw[: prefix_idx + 1] + " "
                    tail_quote = ""
                    val_after_dash = raw[prefix_idx + 1 :].lstrip()
                    if val_after_dash.startswith('"') and f'"{old_ref}"' in raw:
                        out_lines[idx] = raw.replace(f'"{old_ref}"', f'"{new_ref}"', 1)
                    elif val_after_dash.startswith("'") and f"'{old_ref}'" in raw:
                        out_lines[idx] = raw.replace(f"'{old_ref}'", f"'{new_ref}'", 1)
                    else:
                        out_lines[idx] = f"{prefix}{new_ref}{tail_quote}"
                    applied += 1
                    break

    return out_lines, applied


def _atomic_write_utf8(target: Path, content: str) -> None:
    tmp_path = ""
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=str(target.parent),
            prefix=f".{target.name}.",
            suffix=".tmp",
            delete=False,
        ) as fh:
            tmp_path = fh.name
            fh.write(content)
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        raise


def repair_broken_okf_depends_on(
    docs_root: Path,
    *,
    write: bool = False,
    only_rel_paths: list[str] | None = None,
) -> dict[str, Any]:
    """Repare sans ambiguite les liens ``depends_on`` brises dans les frontmatters OKF."""
    from rag_chunking import collect_docs_files  # noqa: E402

    root = Path(docs_root)
    if not root.is_dir():
        return {
            "docs_root": str(root),
            "write": write,
            "repaired": [],
            "unresolved": [],
            "modified_files": [],
        }

    root_res = root.resolve()
    md_files = [p for p in collect_docs_files(root) if p.suffix.lower() == ".md"]
    by_basename: dict[str, list[Path]] = {}
    for p in md_files:
        by_basename.setdefault(p.name, []).append(p)

    filter_set: set[str] | None = None
    if only_rel_paths is not None:
        filter_set = {
            str(x or "").replace("\\", "/").strip().lstrip("./")
            for x in only_rel_paths
            if str(x or "").strip()
        }

    repaired: list[dict[str, str]] = []
    unresolved: list[dict[str, str]] = []
    modified_files: list[str] = []

    for p in md_files:
        try:
            rel = str(p.resolve().relative_to(root_res)).replace("\\", "/")
        except ValueError:
            rel = p.name
        if filter_set is not None and rel not in filter_set:
            continue

        fm = parse_okf_frontmatter(p)
        if not fm.get("has_frontmatter") or fm.get("parse_error") or not fm.get("depends_on"):
            continue

        file_repls: dict[str, str] = {}
        for dep in fm["depends_on"]:
            if _resolve_depends_on_target(p, root_res, dep) is not None:
                continue
            cand_new = _resolve_repair_candidate(p, root_res, dep, by_basename)
            if cand_new and cand_new != dep and _resolve_depends_on_target(p, root_res, cand_new) is not None:
                file_repls[dep] = cand_new
            else:
                unresolved.append({"rel_path": rel, "depends_on": dep})

        if not file_repls:
            continue

        try:
            raw_text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            for old_ref in file_repls:
                unresolved.append({"rel_path": rel, "depends_on": old_ref})
            continue

        has_split, fm_lines, body_lines, bom_prefix = _split_frontmatter_lines(raw_text)
        if not has_split:
            for old_ref in file_repls:
                unresolved.append({"rel_path": rel, "depends_on": old_ref})
            continue

        new_fm_lines, count_applied = _rewrite_depends_on_lines(fm_lines, file_repls)
        if count_applied <= 0:
            for old_ref in file_repls:
                unresolved.append({"rel_path": rel, "depends_on": old_ref})
            continue

        trailing_nl = "\n" if raw_text.endswith("\n") else ""
        new_text = bom_prefix + "\n".join(new_fm_lines + body_lines) + trailing_nl
        if new_text == raw_text:
            continue

        if write:
            _atomic_write_utf8(p, new_text)

        modified_files.append(rel)
        for old_ref, new_ref in file_repls.items():
            repaired.append({"rel_path": rel, "old_ref": old_ref, "new_ref": new_ref})

    return {
        "docs_root": str(root),
        "write": write,
        "repaired": repaired,
        "unresolved": unresolved,
        "modified_files": modified_files,
    }


def maintain_okf_hygiene(
    docs_root: Path,
    *,
    write: bool = True,
    only_rel_paths: list[str] | None = None,
) -> dict[str, Any]:
    """Repare les ``depends_on`` brises puis met a jour les ``index.md`` OKF modifies."""
    root = Path(docs_root)
    rep_res = repair_broken_okf_depends_on(root, write=write, only_rel_paths=only_rel_paths)
    idx_plan = generate_okf_indexes(root, write=False)
    previews = idx_plan.get("previews") or {}

    written_indexes: list[str] = []
    changed_indexes: list[str] = []
    for rel_idx, new_content in previews.items():
        target_path = root / rel_idx
        old_content = ""
        if target_path.is_file():
            try:
                old_content = target_path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                old_content = ""
        written_indexes.append(rel_idx)
        if old_content != new_content:
            changed_indexes.append(rel_idx)
            if write:
                _atomic_write_utf8(target_path, new_content)

    modified_all = list(dict.fromkeys([*(rep_res.get("modified_files") or []), *changed_indexes]))
    return {
        "docs_root": str(root),
        "write": write,
        "repaired": rep_res.get("repaired") or [],
        "unresolved": rep_res.get("unresolved") or [],
        "written_indexes": written_indexes,
        "changed_indexes": changed_indexes,
        "skipped_manual": idx_plan.get("skipped_manual") or [],
        "modified_files": modified_all,
    }


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Outil hybride Open Knowledge Format (OKF) + LightRAG D-Bot"
    )
    parser.add_argument(
        "--docs-root",
        type=Path,
        default=Path("/Users/Shared/Mon Google Drive Physique/Documentation"),
        help="Racine du corpus documentaire D-Bot",
    )
    parser.add_argument("--audit", action="store_true", help="Audite la couverture et les liens OKF")
    parser.add_argument(
        "--generate-index",
        action="store_true",
        help="Prepare ou ecrit les catalogues index.md conformes OKF (dry-run par defaut)",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Ecrit effectivement les index.md autorises lors de --generate-index",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simule --generate-index sans ecrire sur disque (defaut)",
    )
    parser.add_argument(
        "--template",
        type=str,
        default=None,
        help="Affiche un modele YAML frontmatter OKF (ex: dossier_technique, study, final)",
    )
    parser.add_argument(
        "--maintain-staged",
        action="store_true",
        help="Repare les depends_on brises sur --files et met a jour les index.md OKF modifies",
    )
    parser.add_argument(
        "--files",
        nargs="*",
        default=None,
        help="Sous-ensemble de chemins relatifs a traiter (pour --maintain-staged)",
    )
    parser.add_argument("--json", action="store_true", help="Sortie JSON structuree")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    if args.template:
        print(render_okf_template(args.template))
        return 0

    if args.maintain_staged:
        res = maintain_okf_hygiene(
            args.docs_root,
            write=not bool(args.dry_run),
            only_rel_paths=args.files,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(
                f"OKF Maintain : {len(res['repaired'])} lien(s) repare(s), "
                f"{len(res['changed_indexes'])} index.md modifie(s), "
                f"{len(res['unresolved'])} non resolu(s)."
            )
        return 0

    if args.generate_index:
        write_flag = bool(args.apply) and not bool(args.dry_run)
        res = generate_okf_indexes(args.docs_root, write=write_flag)
        if args.json:
            compact = {k: v for k, v in res.items() if k != "previews"}
            compact["preview_keys"] = list((res.get("previews") or {}).keys())
            print(json.dumps(compact, ensure_ascii=False, indent=2))
        else:
            print(
                f"OKF Index ({'APPLY' if write_flag else 'DRY-RUN'}) : "
                f"{len(res['planned_writes'])} catalogue(s) planifie(s), "
                f"{len(res['skipped_manual'])} manuel(s) protege(s) ({res['skipped_manual']})."
            )
        return 0

    audit_res = validate_okf_corpus(args.docs_root)
    if args.json:
        print(json.dumps(audit_res, ensure_ascii=False, indent=2))
    else:
        print(
            f"Audit OKF : {audit_res['with_frontmatter']}/{audit_res['total_md']} Markdown avec frontmatter "
            f"({audit_res['okf_coverage_pct']} %), {len(audit_res['docs_with_cad_version'])} avec cad_version, "
            f"{len(audit_res['broken_depends_on'])} lien(s) depends_on brise(s), "
            f"{len(audit_res['parse_errors'])} erreur(s) YAML."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
