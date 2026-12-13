#!/opt/homebrew/bin/python3.11
"""Moteur persistant de propagation d'impact documentaire et code pour D-Bot (0 LLM).

Combine :
1. L'historique Git depuis le dernier jalon acquitte (file persistante multi-modifications).
2. Un filtre structurant/cosmetique sur les diffs Markdown (Parade n° 1 anti-fatigue).
3. Le graphe inverse OKF ``depends_on`` + les regles declaratives ``impact_rules.yaml``.
4. L'exclusion stricte des documents ``status: historical`` / ``frozen`` et archives (Parade n° 2).
5. La consolidation par lot et l'acquittement granulaire pair/source/all (Parade n° 3).

Strictement lecture seule sur la base LightRAG et sur pendant ``.indexing.lock``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

_RAG_DIR = str(Path(__file__).resolve().parent)
if _RAG_DIR not in sys.path:
    sys.path.insert(0, _RAG_DIR)

from rag_chunking import collect_docs_files  # noqa: E402
from rag_okf import _resolve_depends_on_target, parse_okf_frontmatter  # noqa: E402

DEFAULT_DOCS_ROOT = Path(
    os.environ.get("RAG_DOCS_ROOT", "/Users/Shared/Mon Google Drive Physique/Documentation")
)
DEFAULT_RULES_PATH = Path(__file__).resolve().parent / "impact_rules.yaml"
DEFAULT_IMPACT_STATE_PATH = Path(__file__).resolve().parent / ".rag_impact_state.json"

_ARCHIVE_DIR_NAMES = frozenset({"Archives", "00_Archives_Recherche"})
_CODE_OR_DATA_EXTS = frozenset({".py", ".json", ".yaml", ".yml", ".svg"})
_DIFF_TEXT_EXTS = frozenset({".md", ".py", ".json", ".yaml", ".yml", ".txt", ".toml", ".sh", ".svg"})
_MAX_UNTRACKED_DIFF_BYTES = 131072
_GIT_TIMEOUT_S = 10

_FRONTMATTER_META_RE = re.compile(
    r"^\s*(cad_version|version_cao|status|statut|superseded_by|remplace_par|depends_on|dependances|sources|type|type_de_document)\s*:",
    re.IGNORECASE,
)
_HEADING_CHANGE_RE = re.compile(r"^#{2,3}\s+\S")
_NUMERIC_UNIT_RE = re.compile(
    r"\b\d+(?:[.,]\d+)?\s*(?:kg|g|mm|cm|m|Nm|N\.m|MPa|GPa|V|VDC|A|W|Wh|Ah|Hz|kHz|deg|%|tokens|Go|Mo|ms|s|EUR)\b",
    re.IGNORECASE,
)
_TECH_ID_RE = re.compile(
    r"(?:\bRS-0[0-6]\b|\bRB\d{4}\b|\b9\d{4}A\d{3}\b|BAAI/|\bqwen|\bgemma|\bv\d{2,3}\b|7075-T6|PA12-CF|\bJetson\b|\bTeensy\b|\bSpresense\b)",
    re.IGNORECASE,
)


def resolve_state_path(docs_root: Path, state_path: Path | None = None) -> Path:
    """Retourne le chemin de persistance d'etat adapte au workspace cible (isolation tests)."""
    if state_path is not None:
        return Path(state_path)
    try:
        if Path(docs_root).resolve() == DEFAULT_DOCS_ROOT.resolve():
            return DEFAULT_IMPACT_STATE_PATH
    except OSError:
        pass
    return Path(docs_root) / ".rag_impact_state.json"


def _validate_rel_path(rel_path: str, *, allow_empty: bool = False) -> str:
    clean = str(rel_path or "").replace("\\", "/").strip()
    if not clean:
        if allow_empty:
            return ""
        raise ValueError("Chemin relatif requis.")
    if clean.startswith("/") or "\x00" in clean:
        raise ValueError(f"Chemin relatif invalide : {rel_path}")
    parts = [part for part in clean.split("/") if part]
    if any(part == ".." for part in parts):
        raise ValueError(f"Traversee interdite dans le chemin : {rel_path}")
    return "/".join(parts)


@lru_cache(maxsize=256)
def _compile_glob_regex(pattern: str) -> re.Pattern[str]:
    norm = str(pattern or "").replace("\\", "/").strip().lstrip("./")
    regex_parts: list[str] = ["^"]
    i = 0
    n = len(norm)
    while i < n:
        ch = norm[i]
        if ch == "*":
            if i + 1 < n and norm[i + 1] == "*":
                if i + 2 < n and norm[i + 2] == "/":
                    regex_parts.append("(?:.+/)?")
                    i += 3
                    continue
                regex_parts.append(".*")
                i += 2
                continue
            regex_parts.append("[^/]*")
            i += 1
        elif ch == "?":
            regex_parts.append("[^/]")
            i += 1
        else:
            regex_parts.append(re.escape(ch))
            i += 1
    regex_parts.append("$")
    return re.compile("".join(regex_parts))


def _match_rel_glob(rel_path: str, pattern: str) -> bool:
    norm_rel = str(rel_path or "").replace("\\", "/").strip().lstrip("./")
    if not norm_rel or not pattern:
        return False
    return bool(_compile_glob_regex(pattern).match(norm_rel))


def _is_in_archive_path(rel_path: str) -> bool:
    parts = str(rel_path or "").replace("\\", "/").split("/")
    return any(part in _ARCHIVE_DIR_NAMES for part in parts)


def load_impact_rules(rules_path: Path = DEFAULT_RULES_PATH) -> dict[str, Any]:
    """Charge la configuration YAML des exclusions et regles d'impact."""
    p = Path(rules_path)
    if not p.is_file():
        return {"version": 1, "structural_exclusions": [], "rules": []}
    try:
        raw = yaml.safe_load(p.read_text(encoding="utf-8", errors="replace"))
    except (OSError, yaml.YAMLError):
        return {"version": 1, "structural_exclusions": [], "rules": []}
    if not isinstance(raw, dict):
        return {"version": 1, "structural_exclusions": [], "rules": []}
    exclusions = [str(x).strip() for x in (raw.get("structural_exclusions") or []) if str(x).strip()]
    rules: list[dict[str, Any]] = []
    for item in raw.get("rules") or []:
        if not isinstance(item, dict):
            continue
        rid = str(item.get("id") or "").strip()
        if not rid:
            continue
        rules.append(
            {
                "id": rid,
                "label": str(item.get("label") or rid).strip(),
                "category": str(item.get("category") or "general").strip(),
                "severity": str(item.get("severity") or "medium").strip().lower(),
                "triggers_fea_check": bool(item.get("triggers_fea_check", False)),
                "source_globs": [str(g).strip() for g in (item.get("source_globs") or []) if str(g).strip()],
                "target_globs": [str(g).strip() for g in (item.get("target_globs") or []) if str(g).strip()],
                "notes": str(item.get("notes") or "").strip(),
            }
        )
    return {
        "version": int(raw.get("version") or 1),
        "structural_exclusions": exclusions,
        "rules": rules,
    }


def _default_impact_state() -> dict[str, Any]:
    return {
        "version": 1,
        "baseline_commit": "",
        "acknowledged_items": {},
        "acknowledged_sources": {},
        "updated_at": "",
    }


def load_impact_state(state_path: Path) -> dict[str, Any]:
    """Charge l'etat persistant des jalons et acquittements."""
    p = Path(state_path)
    if not p.is_file():
        return _default_impact_state()
    try:
        raw = json.loads(p.read_text(encoding="utf-8", errors="replace"))
    except (OSError, json.JSONDecodeError):
        return _default_impact_state()
    if not isinstance(raw, dict):
        return _default_impact_state()
    state = _default_impact_state()
    state["version"] = int(raw.get("version") or 1)
    state["baseline_commit"] = str(raw.get("baseline_commit") or "").strip()
    state["updated_at"] = str(raw.get("updated_at") or "").strip()
    if isinstance(raw.get("acknowledged_items"), dict):
        state["acknowledged_items"] = dict(raw["acknowledged_items"])
    if isinstance(raw.get("acknowledged_sources"), dict):
        state["acknowledged_sources"] = dict(raw["acknowledged_sources"])
    return state


def save_impact_state(state_path: Path, state: dict[str, Any]) -> None:
    """Ecrit atomiquement l'etat d'impact sur disque sans risque de corruption."""
    p = Path(state_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    payload = dict(state)
    payload["version"] = int(payload.get("version") or 1)
    payload["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    tmp_path = ""
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=str(p.parent),
            prefix=".rag_impact_state_",
            suffix=".tmp",
            delete=False,
        ) as fh:
            tmp_path = fh.name
            json.dump(payload, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        os.replace(tmp_path, p)
    except Exception:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        raise


def compute_file_signature(path: Path) -> str:
    """Calcule une empreinte SHA-256 courte (16 hex) d'un fichier, ou 'missing'."""
    p = Path(path)
    if not p.is_file():
        return "missing"
    h = hashlib.sha256()
    try:
        with p.open("rb") as fh:
            while True:
                chunk = fh.read(65536)
                if not chunk:
                    break
                h.update(chunk)
    except OSError:
        return "missing"
    return h.hexdigest()[:16]


def _run_git(docs_root: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    git_bin = shutil.which("git") or "/usr/bin/git"
    try:
        return subprocess.run(
            [git_bin, "-C", str(docs_root), *args],
            capture_output=True,
            text=True,
            check=False,
            timeout=_GIT_TIMEOUT_S,
        )
    except (OSError, subprocess.SubprocessError):
        return subprocess.CompletedProcess(args=args, returncode=1, stdout="", stderr="")


def _is_valid_git_commit(docs_root: Path, commit_ref: str) -> bool:
    clean = str(commit_ref or "").strip()
    if not clean or clean.startswith("-"):
        return False
    res = _run_git(docs_root, ["cat-file", "-e", f"{clean}^{{commit}}"])
    return res.returncode == 0


def get_git_head(docs_root: Path) -> str:
    """Retourne le hash HEAD du depot Git, ou chaine vide si hors depot Git."""
    res = _run_git(docs_root, ["rev-parse", "HEAD"])
    if res.returncode != 0:
        return ""
    return res.stdout.strip()


def _parse_batched_git_diff(diff_stdout: str) -> dict[str, str]:
    """Decoupe la sortie d'un ``git diff -U0`` multi-fichiers par chemin relatif."""
    per_file: dict[str, list[str]] = {}
    current_path: str | None = None
    for line in (diff_stdout or "").splitlines():
        if line.startswith("diff --git "):
            m = re.match(r"^diff --git a/(.+?) b/(.+)$", line)
            current_path = m.group(2).strip() if m else None
            if current_path:
                per_file.setdefault(current_path, []).append(line)
            continue
        if current_path is not None:
            per_file[current_path].append(line)
    return {k: "\n".join(v) for k, v in per_file.items()}


def _synthetic_added_diff(docs_root: Path, rel_path: str) -> str:
    target = Path(docs_root) / rel_path
    if not target.is_file():
        return ""
    try:
        raw = target.read_bytes()[:_MAX_UNTRACKED_DIFF_BYTES]
    except OSError:
        return ""
    text = raw.decode("utf-8", errors="replace")
    lines = [f"+++ b/{rel_path}"]
    lines.extend(f"+{ln}" for ln in text.splitlines())
    return "\n".join(lines)


def collect_changed_files(
    docs_root: Path,
    *,
    baseline_commit: str = "",
    staged_only: bool = False,
    explicit_files: list[str] | None = None,
) -> tuple[list[str], dict[str, str]]:
    """Collecte les fichiers modifies et leurs diffs unifies -U0 (rapide et non bloquant)."""
    root = Path(docs_root)
    valid_baseline = (not staged_only) and _is_valid_git_commit(root, baseline_commit)
    changed_set: set[str] = set()
    diffs_by_rel: dict[str, str] = {}

    if explicit_files is not None:
        for raw_item in explicit_files:
            raw_clean = str(raw_item or "").strip()
            if not raw_clean:
                continue
            cand = Path(raw_clean)
            if cand.is_absolute():
                try:
                    rel = str(cand.resolve().relative_to(root.resolve())).replace("\\", "/")
                except ValueError:
                    continue
            else:
                rel = _validate_rel_path(raw_clean)
            changed_set.add(rel)
    elif staged_only:
        res = _run_git(root, ["diff", "--cached", "--name-only", "--diff-filter=ACMR"])
        for line in res.stdout.splitlines():
            clean = line.strip().replace("\\", "/")
            if clean:
                changed_set.add(clean)
    else:
        queries: list[list[str]] = [
            ["diff", "--cached", "--name-only", "--diff-filter=ACMR"],
            ["diff", "--name-only", "--diff-filter=ACMR"],
            ["ls-files", "--others", "--exclude-standard"],
        ]
        if valid_baseline:
            queries.insert(0, ["diff", "--name-only", "--diff-filter=ACMR", f"{baseline_commit}..HEAD"])
        for q in queries:
            res = _run_git(root, q)
            for line in res.stdout.splitlines():
                clean = line.strip().replace("\\", "/")
                if clean:
                    changed_set.add(clean)

    ordered = sorted(changed_set)
    md_targets = [rel for rel in ordered if Path(rel).suffix.lower() == ".md"]
    if md_targets:
        if staged_only:
            diff_res = _run_git(root, ["diff", "--cached", "-U0", "--", *md_targets])
            diffs_by_rel.update(_parse_batched_git_diff(diff_res.stdout))
        elif valid_baseline:
            diff_res = _run_git(root, ["diff", "-U0", baseline_commit, "--", *md_targets])
            diffs_by_rel.update(_parse_batched_git_diff(diff_res.stdout))
        else:
            has_head = _is_valid_git_commit(root, "HEAD")
            if has_head:
                diff_res = _run_git(root, ["diff", "-U0", "HEAD", "--", *md_targets])
                diffs_by_rel.update(_parse_batched_git_diff(diff_res.stdout))
            else:
                diff_res = _run_git(root, ["diff", "--cached", "-U0", "--", *md_targets])
                diffs_by_rel.update(_parse_batched_git_diff(diff_res.stdout))

        # Completer pour les .md non suivis par Git (aucun hunk retourne par git diff)
        if explicit_files is None:
            for rel in md_targets:
                if rel not in diffs_by_rel:
                    synth = _synthetic_added_diff(root, rel)
                    if synth:
                        diffs_by_rel[rel] = synth

    return ordered, diffs_by_rel


def _matches_any_rule_source(rel_path: str, rules_cfg: dict[str, Any]) -> bool:
    for rule in rules_cfg.get("rules") or []:
        for pat in rule.get("source_globs") or []:
            if _match_rel_glob(rel_path, pat):
                return True
    return False


def classify_change_structural(
    docs_root: Path,
    rel_path: str,
    diff_text: str,
    rules_cfg: dict[str, Any],
    *,
    upstream_sources: set[str] | frozenset[str] | None = None,
) -> tuple[bool, list[str]]:
    """Determine si une modification est structurante ou cosmetique (Parade n° 1)."""
    _ = docs_root
    clean_rel = str(rel_path or "").replace("\\", "/").strip().lstrip("./")
    if not clean_rel or _is_in_archive_path(clean_rel):
        return False, ["excluded_pattern"]

    for excl in rules_cfg.get("structural_exclusions") or []:
        if _match_rel_glob(clean_rel, excl):
            return False, ["excluded_pattern"]

    ext = Path(clean_rel).suffix.lower()
    if ext in _CODE_OR_DATA_EXTS:
        in_rules = _matches_any_rule_source(clean_rel, rules_cfg)
        in_okf = bool(upstream_sources and clean_rel in upstream_sources)
        if in_rules or in_okf:
            return True, ["code_or_data_source"]
        return False, ["unmapped_code_or_data"]

    if ext != ".md":
        if _matches_any_rule_source(clean_rel, rules_cfg) or (
            upstream_sources and clean_rel in upstream_sources
        ):
            return True, ["mapped_asset_source"]
        return False, ["non_doc_unmapped"]

    if not diff_text or not diff_text.strip():
        return True, ["explicit_or_untracked"]

    changed_lines: list[str] = []
    for raw_line in diff_text.splitlines():
        if raw_line.startswith(("+++ ", "--- ", "diff --git ", "@@ ")):
            continue
        if raw_line.startswith("+") or raw_line.startswith("-"):
            changed_lines.append(raw_line[1:])

    if not changed_lines:
        return False, ["cosmetic_prose_only"]

    reasons: list[str] = []
    for line in changed_lines:
        stripped = line.strip()
        if not stripped:
            continue
        if _FRONTMATTER_META_RE.match(stripped) and "frontmatter_meta" not in reasons:
            reasons.append("frontmatter_meta")
        if stripped.count("|") >= 2 and "table_row" not in reasons:
            reasons.append("table_row")
        if _HEADING_CHANGE_RE.match(stripped) and "heading_change" not in reasons:
            reasons.append("heading_change")
        if (_NUMERIC_UNIT_RE.search(stripped) or _TECH_ID_RE.search(stripped)) and (
            "numeric_or_spec" not in reasons
        ):
            reasons.append("numeric_or_spec")

    if reasons:
        return True, reasons
    return False, ["cosmetic_prose_only"]


def build_reverse_okf_graph(
    docs_root: Path,
) -> tuple[dict[str, list[str]], dict[str, dict[str, Any]], list[str]]:
    """Construit le graphe inverse ``upstream_rel -> [downstream_rels]`` depuis OKF ``depends_on``."""
    root = Path(docs_root)
    if not root.is_dir():
        return {}, {}, []
    root_res = root.resolve()
    active_docs = collect_docs_files(root)
    all_rels: list[str] = []
    fm_by_rel: dict[str, dict[str, Any]] = {}
    reverse_graph: dict[str, list[str]] = {}

    for p in active_docs:
        try:
            rel = str(p.resolve().relative_to(root_res)).replace("\\", "/")
        except ValueError:
            rel = p.name
        all_rels.append(rel)
        if p.suffix.lower() != ".md":
            continue
        fm = parse_okf_frontmatter(p)
        fm_by_rel[rel] = fm
        for dep in fm.get("depends_on") or []:
            resolved = _resolve_depends_on_target(p, root_res, dep)
            if resolved is None:
                continue
            try:
                up_rel = str(resolved.resolve().relative_to(root_res)).replace("\\", "/")
            except ValueError:
                continue
            if up_rel == rel:
                continue
            bucket = reverse_graph.setdefault(up_rel, [])
            if rel not in bucket:
                bucket.append(rel)

    agents_md = root / ".agents/AGENTS.md"
    if agents_md.is_file() and ".agents/AGENTS.md" not in all_rels:
        all_rels.append(".agents/AGENTS.md")

    for k in reverse_graph:
        reverse_graph[k].sort()

    return reverse_graph, fm_by_rel, sorted(set(all_rels))


def _expand_target_globs(
    docs_root: Path,
    target_globs: list[str],
    all_rels: list[str],
) -> list[str]:
    targets: list[str] = []
    for pat in target_globs:
        clean = str(pat or "").replace("\\", "/").strip().lstrip("./")
        if not clean:
            continue
        if any(ch in clean for ch in ("*", "?", "[")):
            for rel in all_rels:
                if _match_rel_glob(rel, clean) and rel not in targets:
                    targets.append(rel)
        else:
            if (docs_root / clean).is_file() and clean not in targets:
                targets.append(clean)
    return targets


def _is_pair_acknowledged(
    state: dict[str, Any],
    source_rel: str,
    target_rel: str,
    source_sig: str,
) -> tuple[bool, str]:
    ack_sources = state.get("acknowledged_sources") or {}
    src_entry = ack_sources.get(source_rel)
    if isinstance(src_entry, dict) and src_entry.get("source_sig") == source_sig:
        return True, str(src_entry.get("reason") or "source_acknowledged")

    pair_key = f"{source_rel}::{target_rel}"
    ack_items = state.get("acknowledged_items") or {}
    pair_entry = ack_items.get(pair_key)
    if isinstance(pair_entry, dict) and pair_entry.get("source_sig") == source_sig:
        return True, str(pair_entry.get("reason") or "pair_acknowledged")

    return False, ""


def build_impact_brief(report: dict[str, Any]) -> str:
    """Genere un brief structure sans signe dollar pret a copier dans Antigravity."""
    sources = report.get("structural_sources") or []
    targets = [t for t in (report.get("impacted_targets") or []) if t.get("status") == "pending"]
    fea_targets = report.get("fea_revalidation_targets") or []

    if not sources and not targets:
        return (
            "Aucun impact documentaire en attente. "
            "Toutes les sources modifiees sont soit cosmetiques, soit deja propagees / acquittees."
        )

    lines: list[str] = [
        "PROPAGATION D'IMPACT D-BOT (Fin de lot — mise a jour groupee)",
        f"Sources structurantes modifiees ({len(sources)}) :",
    ]
    for src in sources:
        reasons = ", ".join(src.get("reasons") or [])
        lines.append(f"- {src['rel_path']} [{reasons}]")

    if targets:
        lines.append("")
        lines.append(f"Documents cibles en attente ({len(targets)}) :")
        for tgt in targets:
            via = ", ".join(tgt.get("via_sources") or [])
            rules = ", ".join(tgt.get("rule_labels") or []) or "depends_on OKF"
            lines.append(f"- {tgt['rel_path']} <- {via} ({rules})")
    else:
        lines.append("")
        lines.append("Documents cibles en attente : 0 (deja traites dans le lot ou acquittes).")

    if fea_targets:
        lines.append("")
        lines.append("ALERTES FEA_REVALIDATION_REQUIRED :")
        for ft in fea_targets:
            lines.append(f"- {ft['source_rel_path']} ({ft['rule_label']}) : {ft.get('notes', '')}")

    lines.extend(
        [
            "",
            "Consignes d'execution :",
            "1. Mettre a jour en une seule passe les documents cibles ci-dessus (+ updated: YYYY-MM-DD OKF et sommaires).",
            "2. Appeler rag_analyze_impact (MCP dbot-rag) si le changement touche une interface ou un choix d'architecture global.",
            "3. Ne pas relancer de re-indexation manuelle pendant une session active : laisser --incremental-sections / Nightly RAG Reindex absorber le lot.",
        ]
    )
    return "\n".join(lines)


def compute_impact_report(
    docs_root: Path = DEFAULT_DOCS_ROOT,
    *,
    rules_path: Path = DEFAULT_RULES_PATH,
    state_path: Path | None = None,
    staged_only: bool = False,
    explicit_files: list[str] | None = None,
) -> dict[str, Any]:
    """Calcule la file d'impact persistante en lecture seule (0 LLM, < 1 s)."""
    root = Path(docs_root)
    resolved_state_path = resolve_state_path(root, state_path)
    state = load_impact_state(resolved_state_path)
    rules_cfg = load_impact_rules(Path(rules_path))
    reverse_graph, fm_by_rel, all_rels = build_reverse_okf_graph(root)
    upstream_sources = set(reverse_graph.keys())

    changed_files, diffs_by_rel = collect_changed_files(
        root,
        baseline_commit=state.get("baseline_commit", ""),
        staged_only=staged_only,
        explicit_files=explicit_files,
    )
    changed_set = set(changed_files)

    structural_sources: list[dict[str, Any]] = []
    skipped_cosmetic: list[dict[str, Any]] = []
    excluded_historical_map: dict[str, dict[str, str]] = {}
    fea_flags: dict[str, dict[str, Any]] = {}

    # Agregation cible -> details multi-sources (Parade n° 3 : batching sans doublons)
    targets_acc: dict[str, dict[str, Any]] = {}

    def _register_excluded_target(target_rel: str, reason: str, status_val: str) -> None:
        if target_rel not in excluded_historical_map:
            excluded_historical_map[target_rel] = {
                "rel_path": target_rel,
                "status": status_val,
                "reason": reason,
            }

    def _is_target_historical_or_archived(target_rel: str) -> tuple[bool, str, str]:
        if _is_in_archive_path(target_rel):
            return True, "archive_dir", "archived"
        fm = fm_by_rel.get(target_rel)
        if isinstance(fm, dict):
            if fm.get("is_archived"):
                return True, "okf_archived", str(fm.get("status") or "archived")
            if fm.get("is_historical"):
                return True, "okf_historical", str(fm.get("status") or "historical")
        return False, "", "active"

    for rel in changed_files:
        diff_txt = diffs_by_rel.get(rel, "")
        is_struct, reasons = classify_change_structural(
            root,
            rel,
            diff_txt,
            rules_cfg,
            upstream_sources=upstream_sources,
        )
        if not is_struct:
            skipped_cosmetic.append({"rel_path": rel, "reasons": reasons})
            continue

        src_sig = compute_file_signature(root / rel)
        src_fm = fm_by_rel.get(rel) or {}
        if src_fm.get("is_archived") or src_fm.get("is_historical"):
            _register_excluded_target(
                rel,
                "okf_historical" if src_fm.get("is_historical") else "okf_archived",
                str(src_fm.get("status") or "historical"),
            )
            continue

        # Si la source structurante est deja acquittee a la signature exacte et n'a aucune paire non acquittee
        src_ack_entry = (state.get("acknowledged_sources") or {}).get(rel)
        src_fully_ack = (
            isinstance(src_ack_entry, dict) and src_ack_entry.get("source_sig") == src_sig
        )

        # Cibles via graphe OKF depends_on
        matched_pairs: list[tuple[str, dict[str, Any]]] = []
        for down_rel in reverse_graph.get(rel) or []:
            matched_pairs.append(
                (
                    down_rel,
                    {
                        "source_rel_path": rel,
                        "mechanism": "okf_depends_on",
                        "rule_id": "okf_depends_on",
                        "rule_label": "Dependance OKF (depends_on)",
                        "severity": "medium",
                        "triggers_fea_check": False,
                        "notes": "",
                    },
                )
            )

        # Cibles via impact_rules.yaml
        for rule in rules_cfg.get("rules") or []:
            if not any(_match_rel_glob(rel, pat) for pat in rule.get("source_globs") or []):
                continue
            expanded = _expand_target_globs(root, rule.get("target_globs") or [], all_rels)
            for tgt_rel in expanded:
                if tgt_rel == rel:
                    continue
                matched_pairs.append(
                    (
                        tgt_rel,
                        {
                            "source_rel_path": rel,
                            "mechanism": "impact_rule",
                            "rule_id": rule["id"],
                            "rule_label": rule["label"],
                            "severity": rule["severity"],
                            "triggers_fea_check": bool(rule["triggers_fea_check"]),
                            "notes": rule.get("notes", ""),
                        },
                    )
                )

        structural_sources.append(
            {
                "rel_path": rel,
                "source_sig": src_sig,
                "reasons": reasons,
                "acknowledged": bool(src_fully_ack),
                "downstream_count": len({t for t, _ in matched_pairs}),
            }
        )

        for tgt_rel, edge in matched_pairs:
            is_hist, hist_reason, hist_status = _is_target_historical_or_archived(tgt_rel)
            if is_hist:
                _register_excluded_target(tgt_rel, hist_reason, hist_status)
                continue

            is_ack, ack_reason = _is_pair_acknowledged(state, rel, tgt_rel, src_sig)
            if is_ack:
                pair_status = "acknowledged"
            elif tgt_rel in changed_set:
                pair_status = "updated_in_batch"
            else:
                pair_status = "pending"

            if edge.get("triggers_fea_check") and pair_status == "pending":
                fea_key = f"{rel}::{edge['rule_id']}"
                fea_flags[fea_key] = {
                    "source_rel_path": rel,
                    "rule_id": edge["rule_id"],
                    "rule_label": edge["rule_label"],
                    "notes": edge.get("notes", ""),
                    "flag": "FEA_REVALIDATION_REQUIRED",
                }

            acc = targets_acc.setdefault(
                tgt_rel,
                {
                    "rel_path": tgt_rel,
                    "status": "acknowledged",
                    "via_sources": [],
                    "rule_ids": [],
                    "rule_labels": [],
                    "mechanisms": [],
                    "triggers_fea_check": False,
                    "severity": "medium",
                    "pairs": [],
                    "ack_reasons": [],
                },
            )
            if rel not in acc["via_sources"]:
                acc["via_sources"].append(rel)
            if edge["rule_id"] not in acc["rule_ids"]:
                acc["rule_ids"].append(edge["rule_id"])
            if edge["rule_label"] not in acc["rule_labels"]:
                acc["rule_labels"].append(edge["rule_label"])
            if edge["mechanism"] not in acc["mechanisms"]:
                acc["mechanisms"].append(edge["mechanism"])
            if edge.get("triggers_fea_check"):
                acc["triggers_fea_check"] = True
            if edge.get("severity") == "high":
                acc["severity"] = "high"
            if ack_reason and ack_reason not in acc["ack_reasons"]:
                acc["ack_reasons"].append(ack_reason)
            acc["pairs"].append(
                {
                    "source_rel_path": rel,
                    "source_sig": src_sig,
                    "rule_id": edge["rule_id"],
                    "mechanism": edge["mechanism"],
                    "status": pair_status,
                    "ack_reason": ack_reason,
                }
            )

    impacted_targets: list[dict[str, Any]] = []
    for tgt_rel in sorted(targets_acc.keys()):
        entry = targets_acc[tgt_rel]
        pair_statuses = {p["status"] for p in entry["pairs"]}
        if "pending" in pair_statuses:
            entry["status"] = "pending"
        elif "updated_in_batch" in pair_statuses:
            entry["status"] = "updated_in_batch"
        else:
            entry["status"] = "acknowledged"
        impacted_targets.append(entry)

    # Trier : pending (high d'abord), puis updated_in_batch, puis acknowledged
    _order = {"pending": 0, "updated_in_batch": 1, "acknowledged": 2}
    impacted_targets.sort(
        key=lambda item: (
            _order.get(item["status"], 9),
            0 if item.get("severity") == "high" else 1,
            item["rel_path"],
        )
    )

    pending_count = sum(1 for t in impacted_targets if t["status"] == "pending")
    updated_batch_count = sum(1 for t in impacted_targets if t["status"] == "updated_in_batch")
    acknowledged_count = sum(1 for t in impacted_targets if t["status"] == "acknowledged")

    report: dict[str, Any] = {
        "docs_root": str(root),
        "state_path": str(resolved_state_path),
        "baseline_commit": state.get("baseline_commit", ""),
        "head_commit": get_git_head(root),
        "staged_only": bool(staged_only),
        "changed_files_count": len(changed_files),
        "structural_sources": structural_sources,
        "skipped_cosmetic": skipped_cosmetic,
        "impacted_targets": impacted_targets,
        "excluded_historical": [excluded_historical_map[k] for k in sorted(excluded_historical_map)],
        "pending_targets": pending_count,
        "updated_in_batch_targets": updated_batch_count,
        "acknowledged_targets": acknowledged_count,
        "fea_revalidation_targets": list(fea_flags.values()),
    }
    report["brief_text"] = build_impact_brief(report)
    return report


def acknowledge_impact(
    docs_root: Path = DEFAULT_DOCS_ROOT,
    *,
    scope: str,
    source_rel_path: str = "",
    target_rel_path: str = "",
    reason: str = "no_impact",
    state_path: Path | None = None,
    rules_path: Path = DEFAULT_RULES_PATH,
) -> dict[str, Any]:
    """Acquitte une paire, une source ou tout le lot courant et met a jour le jalon persistant."""
    clean_scope = str(scope or "").strip().lower()
    if clean_scope not in ("pair", "source", "all"):
        raise ValueError(f"Scope d'acquittement invalide : {scope}")

    root = Path(docs_root)
    resolved_state = resolve_state_path(root, state_path)
    state = load_impact_state(resolved_state)
    clean_reason = str(reason or "no_impact").strip() or "no_impact"
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    if clean_scope == "pair":
        src = _validate_rel_path(source_rel_path)
        tgt = _validate_rel_path(target_rel_path)
        pair_key = f"{src}::{tgt}"
        state.setdefault("acknowledged_items", {})[pair_key] = {
            "source_rel_path": src,
            "target_rel_path": tgt,
            "source_sig": compute_file_signature(root / src),
            "target_sig": compute_file_signature(root / tgt),
            "reason": clean_reason,
            "acknowledged_at": now_iso,
        }
    elif clean_scope == "source":
        src = _validate_rel_path(source_rel_path)
        state.setdefault("acknowledged_sources", {})[src] = {
            "source_sig": compute_file_signature(root / src),
            "reason": clean_reason,
            "acknowledged_at": now_iso,
        }
    else:
        current = compute_impact_report(
            root,
            rules_path=rules_path,
            state_path=resolved_state,
        )
        head = get_git_head(root)
        if head:
            state["baseline_commit"] = head
        ack_sources = state.setdefault("acknowledged_sources", {})
        for src_info in current.get("structural_sources") or []:
            s_rel = str(src_info.get("rel_path") or "")
            if not s_rel:
                continue
            ack_sources[s_rel] = {
                "source_sig": str(src_info.get("source_sig") or compute_file_signature(root / s_rel)),
                "reason": clean_reason,
                "acknowledged_at": now_iso,
            }

    save_impact_state(resolved_state, state)
    return compute_impact_report(root, rules_path=rules_path, state_path=resolved_state)


def _format_cli_summary(report: dict[str, Any]) -> str:
    pending = int(report.get("pending_targets") or 0)
    batch_cnt = int(report.get("updated_in_batch_targets") or 0)
    sources = report.get("structural_sources") or []
    cosmetic = report.get("skipped_cosmetic") or []
    fea = report.get("fea_revalidation_targets") or []

    lines: list[str] = [
        f"🧭 [Impact RAG D-Bot] Sources structurantes: {len(sources)} | "
        f"Cosmetiques/exclues ignorees: {len(cosmetic)} | "
        f"Cibles en attente: {pending} | Co-modifiees dans le lot: {batch_cnt}"
    ]
    if pending > 0:
        lines.append("   ⚠️ Documents aval potentiellement impactes (non encore mis a jour ni acquittes) :")
        for tgt in report.get("impacted_targets") or []:
            if tgt.get("status") != "pending":
                continue
            via = ", ".join(tgt.get("via_sources") or [])
            lines.append(f"     - {tgt['rel_path']}  (via: {via})")
    if fea:
        lines.append("   🛑 FEA_REVALIDATION_REQUIRED :")
        for f_item in fea:
            lines.append(f"     - {f_item['source_rel_path']} -> {f_item['rule_label']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Analyse d'impact documentaire persistante D-Bot (0 LLM, Git + OKF + Regles)."
    )
    parser.add_argument("--docs-root", default=str(DEFAULT_DOCS_ROOT))
    parser.add_argument("--rules-path", default=str(DEFAULT_RULES_PATH))
    parser.add_argument("--state-path", default="")
    parser.add_argument("--staged", action="store_true", help="Inspecter uniquement les fichiers stages Git.")
    parser.add_argument("--files", nargs="*", default=None, help="Liste explicite de fichiers modifies.")
    parser.add_argument("--json", action="store_true", help="Sortie JSON brute.")
    parser.add_argument("--warn-only", action="store_true", help="Toujours retourner code 0 (mode conseil).")
    parser.add_argument("--strict", action="store_true", help="Retourner code 2 si au moins 1 cible pending.")
    parser.add_argument("--ack-pair", nargs=2, metavar=("SOURCE", "TARGET"), default=None)
    parser.add_argument("--ack-source", default="")
    parser.add_argument("--ack-all", action="store_true")
    parser.add_argument("--reason", default="reviewed")
    args = parser.parse_args(argv)

    docs_root = Path(args.docs_root)
    rules_path = Path(args.rules_path)
    state_path = Path(args.state_path) if args.state_path else None

    if args.ack_pair:
        report = acknowledge_impact(
            docs_root,
            scope="pair",
            source_rel_path=args.ack_pair[0],
            target_rel_path=args.ack_pair[1],
            reason=args.reason,
            state_path=state_path,
            rules_path=rules_path,
        )
    elif args.ack_source:
        report = acknowledge_impact(
            docs_root,
            scope="source",
            source_rel_path=args.ack_source,
            reason=args.reason,
            state_path=state_path,
            rules_path=rules_path,
        )
    elif args.ack_all:
        report = acknowledge_impact(
            docs_root,
            scope="all",
            reason=args.reason,
            state_path=state_path,
            rules_path=rules_path,
        )
    else:
        report = compute_impact_report(
            docs_root,
            rules_path=rules_path,
            state_path=state_path,
            staged_only=bool(args.staged),
            explicit_files=args.files,
        )

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(_format_cli_summary(report))

    if args.strict and not args.warn_only and int(report.get("pending_targets") or 0) > 0:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
