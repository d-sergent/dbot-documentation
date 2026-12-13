#!/usr/bin/env python3
"""
Hook Git Pre-Commit pour le depot D-Bot (.git/hooks/pre-commit -> symlink).
Enchaine :
1. Synchronisation automatique Visual_Snapshots -> media/ avant commit.
2. Audit SAST Bandit (>= medium hors baseline historique) + scan de secrets sur Code/.
3. Scan de secrets sur tous les fichiers texte indexes hors Code/ (.md, .yaml, .json...).
4. Declenchement automatique de l'audit CVE si un manifeste requirements*.txt est modifie.
"""

import json
from pathlib import Path
import shutil
import subprocess
import sys

PYTHON_BIN = "/opt/homebrew/bin/python3.11"
DOCS_ROOT = Path("/Users/Shared/Mon Google Drive Physique/Documentation")
SCRIPT_PATH = DOCS_ROOT / "Code/security/audit_dbot_security.py"
SYNC_SCRIPT_PATH = DOCS_ROOT / "Code/scripts/cad_tools/sync_visual_snapshots.py"
OKF_SCRIPT_PATH = DOCS_ROOT / "Code/rag/rag_okf.py"
IMPACT_SCRIPT_PATH = DOCS_ROOT / "Code/rag/rag_impact_check.py"
_DEP_MANIFEST_NAMES = {"pyproject.toml", "setup.py", "setup.cfg", "uv.lock"}
_NON_CODE_SECRET_EXTS = {".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".sh", ".env", ".cfg", ".ini"}


def _get_staged_paths() -> list[str]:
    """Retourne les chemins relatifs des fichiers ajoutes ou modifies dans l'index Git."""
    git_bin = shutil.which("git") or "/usr/bin/git"
    res = subprocess.run(
        [git_bin, "-C", str(DOCS_ROOT), "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        return []
    return [line.strip() for line in res.stdout.splitlines() if line.strip()]


def _has_dependency_changes(staged_paths: list[str]) -> bool:
    """Detecte si le commit modifie une liste de dependances Python."""
    for rel in staged_paths:
        name = Path(rel).name.lower()
        if name in _DEP_MANIFEST_NAMES or (name.startswith("requirements") and name.endswith(".txt")):
            return True
    return False


def sync_and_stage_snapshots() -> None:
    """Synchronise automatiquement les snapshots CAO/FEA modifies vers media/ avant commit."""
    if not SYNC_SCRIPT_PATH.is_file():
        return
    print("\n🔄 [Git Pre-Commit] Synchronisation automatique Visual_Snapshots -> media/...")
    res = subprocess.run(
        [PYTHON_BIN, str(SYNC_SCRIPT_PATH), "--sync", "--json"],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        print("  ⚠️ Echec non bloquant de la verification snapshots :", res.stderr.strip())
        return
    try:
        payload = json.loads(res.stdout)
    except json.JSONDecodeError:
        return
    updated = payload.get("updated", [])
    if updated:
        git_bin = shutil.which("git") or "/usr/bin/git"
        subprocess.run([git_bin, "-C", str(DOCS_ROOT), "add", "--", *updated], check=False)
        print(f"  ✅ {len(updated)} image(s) media/ mise(s) a jour et ajoutee(s) au commit : {', '.join(updated)}")
    else:
        print(f"  ✅ Snapshots media/ a jour ({len(payload.get('up_to_date', []))} fichier(s)).")


def sync_and_stage_okf_hygiene() -> None:
    """Repare les depends_on brises sur les .md stages et met a jour les index.md OKF modifies."""
    if not OKF_SCRIPT_PATH.is_file():
        return
    staged_mds = [
        rel
        for rel in _get_staged_paths()
        if rel.lower().endswith(".md") and (DOCS_ROOT / rel).is_file()
    ]
    if not staged_mds:
        return
    try:
        res = subprocess.run(
            [
                PYTHON_BIN,
                str(OKF_SCRIPT_PATH),
                "--docs-root",
                str(DOCS_ROOT),
                "--maintain-staged",
                "--json",
                "--files",
                *staged_mds,
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if res.returncode != 0:
            return
        payload = json.loads(res.stdout)
        modified = [str(x) for x in (payload.get("modified_files") or []) if str(x).strip()]
        if modified:
            git_bin = shutil.which("git") or "/usr/bin/git"
            subprocess.run([git_bin, "-C", str(DOCS_ROOT), "add", "--", *modified], check=False)
            print(
                f"  📚 [Git Pre-Commit] Hygiene OKF auto-stagee ({len(modified)} fichier(s)) : "
                + ", ".join(modified)
            )
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        print(f"  ⚠️ Hygiene OKF pre-commit ignoree (non bloquant) : {exc}")


def main() -> None:
    sync_and_stage_snapshots()
    sync_and_stage_okf_hygiene()
    if not SCRIPT_PATH.is_file():
        print("⚠️ [Pre-Commit] Script d'audit introuvable a :", SCRIPT_PATH)
        sys.exit(0)

    staged_paths = _get_staged_paths()
    deps_changed = _has_dependency_changes(staged_paths)

    cmd = [
        PYTHON_BIN,
        str(SCRIPT_PATH),
        "--severity",
        "medium",
    ]
    if deps_changed:
        cmd.append("--sca-warn-only")
        print("\n🛡️ [Git Pre-Commit] Verification securite (SAST medium + Secrets + CVE dependances)...")
    else:
        cmd.append("--skip-sca")
        print("\n🛡️ [Git Pre-Commit] Verification securite (SAST medium + Secrets)...")

    res = subprocess.run(cmd)
    if res.returncode != 0:
        _abort_commit()

    # Scanne aussi les fichiers texte/config indexes hors Code/ pour bloquer toute fuite de cle
    extra_secret_targets = [
        str(DOCS_ROOT / rel)
        for rel in staged_paths
        if not rel.lower().startswith("code/")
        and Path(rel).suffix.lower() in _NON_CODE_SECRET_EXTS
        and (DOCS_ROOT / rel).is_file()
    ]
    if extra_secret_targets:
        res_extra = subprocess.run(
            [
                PYTHON_BIN,
                str(SCRIPT_PATH),
                "--skip-sca",
                "--skip-sast",
                "--paths",
                *extra_secret_targets,
            ]
        )
        if res_extra.returncode != 0:
            _abort_commit()

    check_doc_impact_advisory()
    print("✅ [Git Pre-Commit] Code verifie et conforme. Commit autorise.\n")
    sys.exit(0)


def check_doc_impact_advisory() -> None:
    """Controle d'impact documentaire non bloquant sur les fichiers stages."""
    if not IMPACT_SCRIPT_PATH.is_file():
        return
    try:
        subprocess.run(
            [PYTHON_BIN, str(IMPACT_SCRIPT_PATH), "--staged", "--warn-only"],
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"  ⚠️ Controle d'impact ignore (erreur non bloquante) : {exc}")


def _abort_commit() -> None:
    """Affiche le message de blocage et interrompt le commit."""
    print("\n" + "=" * 70)
    print("🚨 [BLOCAGE PRE-COMMIT] Des failles de securite ou secrets ont ete detectes !")
    print("   Le commit a ete annule pour proteger l'integrite du depot D-Bot.")
    print("   Veuillez corriger les alertes ci-dessus avant de commiter a nouveau.")
    print("=" * 70 + "\n")
    sys.exit(1)


if __name__ == "__main__":
    main()
