#!/usr/bin/env python3
"""
Script d'audit de securite unifie pour le projet D-Bot.
Orchestre trois niveaux d'analyse defensive :
1. SCA (Software Composition Analysis) : detection des CVEs dans les dependances via pip-audit / OSV.
2. SAST (Static Application Security Testing) : audit du code source Python via Bandit (niveau medium+ sur delta/baseline).
3. Secret Scanning : detection des fuites d'identifiants et de cles API en clair.

Zero dependance externe requise (utilise uvx pour executer les moteurs d'analyse de maniere isolee).
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

# Constantes de chemins
SECURITY_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SECURITY_DIR.parent.parent
CODE_DIR = PROJECT_ROOT / "Code"
DEFAULT_PYTHON = "/opt/homebrew/bin/python3.11"
DEFAULT_SITE_PACKAGES = "/opt/homebrew/lib/python3.11/site-packages"
DEFAULT_BASELINE = SECURITY_DIR / "bandit_baseline_medium.json"
CVE_STATE_FILE = SECURITY_DIR / ".last_full_cve_audit.json"
DEFAULT_CVE_MAX_AGE_DAYS = 7
UVX_PATH = Path("/Users/davidsergent/.local/bin/uvx")

if not UVX_PATH.is_file():
    found_uvx = shutil.which("uvx")
    if found_uvx:
        UVX_PATH = Path(found_uvx)

# Motifs de cles d'API et secrets pour le Secret Scanning
SECRET_PATTERNS = [
    ("Cle OpenAI (sk-...)", re.compile(r"\bsk-(?!ant-|or-v1-)[a-zA-Z0-9_-]{32,}\b")),
    ("Cle Anthropic (sk-ant-...)", re.compile(r"\bsk-ant-(?:api\d+-)?[a-zA-Z0-9_-]{40,}\b")),
    ("Cle Groq Cloud (gsk_...)", re.compile(r"\bgsk_[a-zA-Z0-9]{40,}\b")),
    ("Cle Google Gemini (AIzaSy...)", re.compile(r"\bAIzaSy[a-zA-Z0-9_-]{33}\b")),
    ("Cle OpenRouter (sk-or-v1-...)", re.compile(r"\bsk-or-v1-[a-f0-9]{64}\b")),
    ("Token Hugging Face (hf_...)", re.compile(r"\bhf_[a-zA-Z0-9]{30,}\b")),
    ("Token GitHub (ghp_/github_pat_)", re.compile(r"\b(?:ghp_[a-zA-Z0-9]{36}|github_pat_[a-zA-Z0-9_]{50,})\b")),
    ("Cle Privee RSA/EC/OpenSSH", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    (
        "Identifiants en clair dans URL",
        re.compile(r"https?://[A-Za-z0-9._-]+:[^/\s@]{8,}@(?!127\.0\.0\.1\b|localhost\b)[A-Za-z0-9.-]+"),
    ),
]

IGNORE_EXTENSIONS = {
    ".pyc", ".png", ".jpg", ".jpeg", ".svg", ".step", ".stp", ".fcstd",
    ".stl", ".bin", ".onnx", ".engine", ".log", ".safetensors", ".pt", ".pth",
    ".npy", ".npz", ".wav", ".mp3", ".pkl", ".pdf",
}
IGNORE_DIRS = {
    ".git", "__pycache__", "venv", ".venv", "build", "dist",
    "node_modules", "Exports_CAO_DBot", "models_cache", "rag_storage",
    ".kilo", ".continue",
}
IGNORE_SECRET_FILES = {
    CVE_STATE_FILE.name,
    DEFAULT_BASELINE.name,
}
MAX_FILE_SIZE_BYTES = 1024 * 1024  # 1 Mo max par fichier pour le scan de secrets
_PLACEHOLDER_MARKERS = ("...", "example", "placeholder", "your_", "dummy", "changeme", "redacted", "<")


def print_banner() -> None:
    """Affiche l'en-tete standard de l'audit unifie."""
    banner = """
======================================================================
           SHIELD D-BOT : AUDIT DE SECURITE UNIFIE
   SCA (CVEs) | SAST (Code Source) | Scan de Secrets
======================================================================
"""
    print(banner)


def _write_json_atomic(path: Path, payload: dict) -> None:
    """Ecrit un fichier JSON de maniere atomique dans son repertoire parent."""
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(raw)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _is_placeholder_secret(matched_text: str) -> bool:
    """Detecte les faux positifs evidents sur un motif capture."""
    lower = matched_text.lower()
    if any(marker in lower for marker in _PLACEHOLDER_MARKERS):
        return True
    alnum = re.sub(r"[^a-zA-Z0-9]", "", matched_text)
    return len(alnum) > 0 and len(set(alnum)) <= 4


def load_cve_freshness(
    max_age_days: int = DEFAULT_CVE_MAX_AGE_DAYS,
    state_path: Path = CVE_STATE_FILE,
    now: datetime | None = None,
) -> dict:
    """Lit l'etat et l'anciennete du dernier audit CVE complet."""
    current = now or datetime.now(timezone.utc)
    if not state_path.is_file():
        return {
            "exists": False,
            "stale": True,
            "age_days": None,
            "last_run_at": None,
            "sca_passed": None,
            "cve_count": None,
            "vulnerable_packages_count": None,
        }
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
        last_raw = str(data.get("last_run_at") or "").strip()
        last_dt = datetime.fromisoformat(last_raw)
        if last_dt.tzinfo is None:
            last_dt = last_dt.replace(tzinfo=timezone.utc)
    except Exception:
        return {
            "exists": False,
            "stale": True,
            "age_days": None,
            "last_run_at": None,
            "sca_passed": None,
            "cve_count": None,
            "vulnerable_packages_count": None,
        }

    age_days = max(0.0, (current.astimezone(timezone.utc) - last_dt.astimezone(timezone.utc)).total_seconds() / 86400.0)
    return {
        "exists": True,
        "stale": age_days > float(max_age_days),
        "age_days": round(age_days, 2),
        "last_run_at": last_raw,
        "sca_passed": bool(data.get("sca_passed")),
        "cve_count": data.get("cve_count"),
        "vulnerable_packages_count": data.get("vulnerable_packages_count"),
    }


def print_cve_freshness_status(
    max_age_days: int = DEFAULT_CVE_MAX_AGE_DAYS,
    state_path: Path = CVE_STATE_FILE,
) -> dict:
    """Affiche un rappel clair si le dernier audit CVE complet depasse le seuil d'anciennete."""
    info = load_cve_freshness(max_age_days=max_age_days, state_path=state_path)
    full_cmd = f'{DEFAULT_PYTHON} "{Path(__file__).resolve()}"'
    if not info["exists"]:
        print(f"⏰ Veille CVE : AUCUN audit complet enregistre (seuil recommande : {max_age_days} j).")
        print(f"   Lancer : {full_cmd}")
        return info

    age = float(info["age_days"] or 0.0)
    cves = info.get("cve_count")
    pkgs = info.get("vulnerable_packages_count")
    summary_suffix = f" | {cves} CVE(s) sur {pkgs} paquet(s)" if cves is not None else ""
    if info["stale"]:
        print(
            f"⏰ Rappel Veille CVE : dernier audit complet il y a {age:.1f} jour(s) "
            f"(le {info['last_run_at'][:10]}, seuil : {max_age_days} j{summary_suffix})."
        )
        print(f"   Pensez a relancer : {full_cmd}")
    else:
        print(
            f"🕒 Veille CVE a jour : dernier audit complet il y a {age:.1f} jour(s) "
            f"(le {info['last_run_at'][:10]}{summary_suffix})."
        )
    return info


def run_sca_audit(
    python_bin: str,
    site_packages_dir: str,
    *,
    full: bool = False,
    warn_only: bool = False,
    state_path: Path = CVE_STATE_FILE,
) -> str:
    """Analyse les vulnerabilites CVEs des bibliotheques via pip-audit isole sous uvx."""
    print("\n🔍 [1/3] Audit SCA des dependances logicielles (pip-audit & Base OSV)...")
    if not UVX_PATH.is_file():
        print("  ⚠️ Binaire uvx introuvable. Veuillez verifier le chemin d'acces a uv.")
        return "failed"

    if not Path(site_packages_dir).is_dir():
        print(f"  ⚠️ Repertoire site-packages introuvable : {site_packages_dir}")
        return "failed"

    cmd = [
        str(UVX_PATH),
        "--python",
        python_bin,
        "pip-audit",
        "--path",
        site_packages_dir,
        "--format",
        "json",
        "--desc",
        "on",
    ]

    print(f"  ⚙️ Execution : pip-audit sur {site_packages_dir}")
    try:
        res = subprocess.run(cmd, capture_output=True, text=True)
    except Exception as exc:
        print(f"  ❌ Erreur lors du lancement de pip-audit : {exc}")
        return "failed"

    try:
        payload = json.loads(res.stdout or "")
    except json.JSONDecodeError:
        payload = None

    if not isinstance(payload, dict) or "dependencies" not in payload:
        err_msg = (res.stderr or res.stdout or "").strip()[:500]
        print(f"  ⚠️ Echec d'execution pip-audit (sortie JSON invalide) : {err_msg}")
        return "warn" if warn_only else "failed"

    by_pkg: dict[tuple[str, str], list[dict]] = {}
    cve_count = 0
    for dep in payload.get("dependencies", []):
        vulns = dep.get("vulns") or []
        if not vulns:
            continue
        key = (str(dep.get("name", "")), str(dep.get("version", "")))
        deduped: dict[str, dict] = {
            str(item.get("id", "?")): item
            for item in by_pkg.get(key, [])
        }
        for vuln in vulns:
            vid = str(vuln.get("id", "?"))
            existing = deduped.get(vid)
            if existing is None:
                deduped[vid] = dict(vuln)
            else:
                merged_fixes = sorted(
                    {
                        *(existing.get("fix_versions") or []),
                        *(vuln.get("fix_versions") or []),
                    }
                )
                existing["fix_versions"] = merged_fixes
                if len(str(vuln.get("description") or "")) > len(str(existing.get("description") or "")):
                    existing["description"] = vuln.get("description")
        by_pkg[key] = list(deduped.values())
    cve_count = sum(len(items) for items in by_pkg.values())

    _write_json_atomic(
        state_path,
        {
            "last_run_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
            "sca_passed": cve_count == 0,
            "cve_count": cve_count,
            "vulnerable_packages_count": len(by_pkg),
            "python_bin": python_bin,
            "site_packages": site_packages_dir,
            "vulnerable_packages": [
                {
                    "name": name,
                    "version": version,
                    "cve_count": len(items),
                    "fix_versions": sorted({fv for item in items for fv in (item.get("fix_versions") or [])}),
                }
                for (name, version), items in sorted(by_pkg.items())
            ],
        },
    )

    if cve_count == 0:
        print("  ✅ Aucune vulnerabilite critique detectee dans les packages installes.")
        return "passed"

    print(f"  ⚠️ {cve_count} CVE(s) connue(s) detectee(s) sur {len(by_pkg)} paquet(s) :")
    sorted_pkgs = sorted(by_pkg.items())
    display_pkgs = sorted_pkgs if full else sorted_pkgs[:30]
    for (name, version), items in display_pkgs:
        fixes = sorted({fv for item in items for fv in (item.get("fix_versions") or [])})
        fix_str = ", ".join(fixes) if fixes else "aucun correctif publie"
        print(f"    - {name}=={version} : {len(items)} CVE(s) [fix: {fix_str}]")
        if full:
            for item in items:
                desc = " ".join(str(item.get("description") or "").split())[:140]
                print(f"        * {item.get('id', '?')}: {desc}")
    if not full and len(sorted_pkgs) > len(display_pkgs):
        print(f"    ... (+{len(sorted_pkgs) - len(display_pkgs)} autre(s) paquet(s), relancer avec --full pour tout voir)")
    elif not full:
        print("    (Relancer avec --full pour afficher le detail CVE par CVE)")

    return "warn" if warn_only else "failed"


def _collect_bandit_targets(target_paths: list[Path]) -> list[str]:
    """Filtre les cibles valides pour Bandit (repertoires ou fichiers .py)."""
    targets: list[str] = []
    for raw_path in target_paths:
        if raw_path.is_dir() or (raw_path.is_file() and raw_path.suffix.lower() == ".py"):
            targets.append(str(raw_path))
    return targets


def run_sast_audit(
    python_bin: str,
    target_paths: list[Path],
    *,
    min_severity: str = "medium",
    baseline_path: Path | None = None,
) -> str:
    """Analyse statique de securite du code Python via Bandit sous uvx."""
    label = ", ".join(p.name for p in target_paths[:3])
    if len(target_paths) > 3:
        label += f" (+{len(target_paths) - 3})"
    print(f"\n🔍 [2/3] Audit SAST du code source Python (Bandit sur {label})...")
    if not UVX_PATH.is_file():
        print("  ⚠️ Binaire uvx introuvable.")
        return "failed"

    py_targets = _collect_bandit_targets(target_paths)
    if not py_targets:
        print("  ✅ Aucun fichier Python cible a analyser dans ce perimetre.")
        return "passed"

    flag = "-ll" if min_severity == "medium" else "-lll"
    cmd = [
        str(UVX_PATH),
        "--python",
        python_bin,
        "bandit",
        "-r",
        *py_targets,
        flag,
    ]
    baseline_active = baseline_path is not None and baseline_path.is_file()
    if baseline_active:
        cmd.extend(["-b", str(baseline_path)])

    mode_note = ", hors baseline historique" if baseline_active else ""
    print(f"  ⚙️ Execution : bandit (Severite >= {min_severity.upper()}{mode_note})")
    try:
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0:
            print(f"  ✅ Aucune nouvelle faille de severite >= {min_severity.upper()} detectee.")
            return "passed"
        print("  ⚠️ Faiblesses de securite detectees dans le code Python :")
        for line in (res.stdout or "").strip().splitlines():
            if ">> Issue:" in line or "Severity:" in line or "Location:" in line:
                print(f"    {line.strip()}")
        return "failed"
    except Exception as exc:
        print(f"  ❌ Erreur lors du lancement de Bandit : {exc}")
        return "failed"


def _iter_secret_scan_files(target_paths: list[Path]):
    """Genere les fichiers texte eligibles a scanner sans suivre de liens hors projet."""
    seen: set[Path] = set()
    for target in target_paths:
        if target.is_file():
            resolved = target.resolve()
            if resolved not in seen:
                seen.add(resolved)
                yield target
            continue
        if not target.is_dir():
            continue
        for root, dirs, files in os.walk(target):
            dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
            for file_name in files:
                file_path = Path(root) / file_name
                resolved = file_path.resolve()
                if resolved not in seen:
                    seen.add(resolved)
                    yield file_path


def run_secret_scanning(target_paths: list[Path]) -> str:
    """Scanne les fichiers pour reperer d'eventuelles cles secretes ou URLs avec mot de passe."""
    label = ", ".join(p.name for p in target_paths[:3])
    if len(target_paths) > 3:
        label += f" (+{len(target_paths) - 3})"
    print(f"\n🔍 [3/3] Scan des secrets et identifiants en clair ({label})...")
    leaks_found = 0

    for file_path in _iter_secret_scan_files(target_paths):
        if file_path.name in IGNORE_SECRET_FILES or file_path.suffix.lower() in IGNORE_EXTENSIONS:
            continue
        try:
            if file_path.stat().st_size > MAX_FILE_SIZE_BYTES:
                continue
            with open(file_path, "r", encoding="utf-8", errors="ignore") as handle:
                for line_num, line in enumerate(handle, start=1):
                    line_matched = False
                    for pat_label, pattern in SECRET_PATTERNS:
                        for match in pattern.finditer(line):
                            if _is_placeholder_secret(match.group(0)):
                                continue
                            try:
                                disp = file_path.resolve().relative_to(PROJECT_ROOT.resolve())
                            except ValueError:
                                disp = file_path
                            print(f"  🚨 Fuite suspectee ({pat_label}) dans {disp}:{line_num}")
                            leaks_found += 1
                            line_matched = True
                            break
                        if line_matched:
                            break
        except OSError:
            continue

    if leaks_found == 0:
        print("  ✅ Aucun secret ou cle API en clair detecte.")
        return "passed"
    print(f"  ⚠️ {leaks_found} motif(s) de secret suspect(s) identifie(s). Verifiez vos fichiers.")
    return "failed"


def _format_status_label(value: str, *, fail_hint: str) -> str:
    """Formate l'etat exact d'un controle dans le bilan final."""
    if value == "passed":
        return "PASSED"
    if value == "skipped":
        return "SKIPPED (desactive via --skip-*)"
    if value == "warn":
        return "ATTENTION (CVEs detectees — mode avertissement)"
    return f"ACTION REQUISE ({fail_hint})"


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit de securite unifie D-Bot")
    parser.add_argument("--python", default=DEFAULT_PYTHON, help="Chemin du binaire Python a auditer")
    parser.add_argument("--site-packages", default=DEFAULT_SITE_PACKAGES, help="Chemin du dossier site-packages")
    parser.add_argument("--code-dir", default=str(CODE_DIR), help="Chemin du dossier de code source a scanner")
    parser.add_argument(
        "--paths",
        nargs="+",
        default=None,
        help="Chemins cibles (fichiers ou dossiers) pour SAST et scan de secrets (remplace --code-dir)",
    )
    parser.add_argument("--severity", choices=["medium", "high"], default="medium", help="Niveau minimal Bandit")
    parser.add_argument("--baseline", default=str(DEFAULT_BASELINE), help="Chemin du fichier baseline JSON Bandit")
    parser.add_argument("--no-baseline", action="store_true", help="Ignore la baseline Bandit (audit complet historique)")
    parser.add_argument("--skip-sca", action="store_true", help="Passer l'audit des dependances pip-audit")
    parser.add_argument("--skip-sast", action="store_true", help="Passer l'audit statique Bandit")
    parser.add_argument("--skip-secrets", action="store_true", help="Passer le scan des secrets")
    parser.add_argument("--sca-warn-only", action="store_true", help="Signale les CVEs sans bloquer le code retour")
    parser.add_argument("--full", action="store_true", help="Affiche le detail CVE par CVE lors de l'audit SCA")
    parser.add_argument("--cve-max-age-days", type=int, default=DEFAULT_CVE_MAX_AGE_DAYS, help="Seuil (jours) avant rappel CVE")
    parser.add_argument(
        "--check-cve-freshness",
        action="store_true",
        help="Verifie uniquement la date du dernier audit CVE complet (0 appel reseau)",
    )

    args = parser.parse_args()

    if args.check_cve_freshness:
        print_cve_freshness_status(max_age_days=args.cve_max_age_days)
        sys.exit(0)

    print_banner()
    target_paths = [Path(p) for p in args.paths] if args.paths else [Path(args.code_dir)]
    baseline_path = None if args.no_baseline else Path(args.baseline)

    status = {
        "sca": "skipped",
        "sast": "skipped",
        "secrets": "skipped",
    }

    if not args.skip_sca:
        status["sca"] = run_sca_audit(
            args.python,
            args.site_packages,
            full=args.full,
            warn_only=args.sca_warn_only,
        )

    if not args.skip_sast:
        status["sast"] = run_sast_audit(
            args.python,
            target_paths,
            min_severity=args.severity,
            baseline_path=baseline_path,
        )

    if not args.skip_secrets:
        status["secrets"] = run_secret_scanning(target_paths)

    print("\n======================================================================")
    print("                      BILAN DE L'AUDIT DE SECURITE")
    print("======================================================================")
    print(f"  1. Audit Dependances (CVEs)  : {_format_status_label(status['sca'], fail_hint='CVEs detectees')}")
    print(f"  2. Audit Code Source (SAST)  : {_format_status_label(status['sast'], fail_hint='Alertes Bandit')}")
    print(f"  3. Scan des Secrets (Cles)   : {_format_status_label(status['secrets'], fail_hint='Secrets trouves')}")
    print("======================================================================\n")

    print_cve_freshness_status(max_age_days=args.cve_max_age_days)
    sys.exit(1 if any(val == "failed" for val in status.values()) else 0)


if __name__ == "__main__":
    main()
