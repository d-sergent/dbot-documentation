# -*- coding: utf-8 -*-
"""
11_snapshot_physcad.py — Versioning & sauvegarde souveraine des assemblages PhysCAD.

Combine deux couches complementaires sur Google Drive :
  1. Option A (`restic`) : depot deduplique par blocs + compresse (`_Backups_Restic/`),
     ideal pour les snapshots frequents avec une cle locale hors Git/Drive (`~/.config/dbot-physcad/restic.key`).
  2. Option B (archives jalons `.zip`) : archives autonomes ouvrables nativement dans le Finder
     (`_Archives_Jalons/`), accompagnees de `VERSIONS.json` et `VERSIONS.md`.
  3. Bonus (`--backup-app`) : archive macOS `/Applications/PhysCAD.app` via `ditto` (signatures preservees)
     dans `_Installateurs_PhysCAD/` avec empreinte SHA-256 (`SHA256SUMS.txt`).

Zero dependance Python externe (stdlib + mcp_client.py), zero shell=True, zero secret hardcode,
zero LaTeX, zero signe dollar.
"""

import argparse
import fnmatch
import hashlib
import json
import os
import plistlib
import secrets
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from mcp_client import PhysCADMCPClient, PhysCADMCPError

DEFAULT_WORKSPACE_ROOT = Path.home() / "Documents" / "PhysCAD" / "D-Bot"
DEFAULT_DRIVE_ROOT = Path("/Users/Shared/Mon Google Drive Physique/Exports_CAO_DBot_PhysCAD")
DEFAULT_RESTIC_REPO = DEFAULT_DRIVE_ROOT / "_Backups_Restic"
DEFAULT_ARCHIVES_DIR = DEFAULT_DRIVE_ROOT / "_Archives_Jalons"
DEFAULT_INSTALLERS_DIR = DEFAULT_DRIVE_ROOT / "_Installateurs_PhysCAD"
DEFAULT_KEY_FILE = Path.home() / ".config" / "dbot-physcad" / "restic.key"
DEFAULT_APP_PATH = Path("/Applications/PhysCAD.app")

SUBASSEMBLY_DEFAULTS = {
    "torse": {
        "src": "Torse_Full_All",
        "master": "Torse_Full_All_Master.physcad",
        "audit_rel": "01_Torse_et_Bassin/Audits/AUDIT_METROLOGIQUE_Torse_et_Bassin.json",
        "label": "Torse_et_Bassin",
        "extra_libs": ["_Bibliotheque_Interfaces"],
    },
    "tete": {
        "src": "Tete_Cou",
        "master": "Tete_Cou_Master.physcad",
        "audit_rel": "02_Tete_et_Cou/Audits/AUDIT_METROLOGIQUE_Tete_et_Cou.json",
        "label": "Tete_et_Cou",
        "extra_libs": ["_Bibliotheque_Capteurs", "_Bibliotheque_Interfaces"],
    },
}

EXCLUDE_PATTERNS = (
    ".DS_Store",
    "*.bak",
    "*.bak_*",
    ".*.autosave*",
    "*.tmp",
    "_staging_*",
    "root_archive",
)

METADATA_FILES = (
    "manifest_fusion.json",
    "bridge_state.json",
    "parity_report.md",
)


def detect_physcad_version(app_path=DEFAULT_APP_PATH):
    """Lit CFBundleShortVersionString dans Contents/Info.plist de PhysCAD.app."""
    plist_path = Path(app_path) / "Contents" / "Info.plist"
    if not plist_path.is_file():
        return "unknown"
    try:
        with plist_path.open("rb") as f:
            info = plistlib.load(f)
        ver = str(info.get("CFBundleShortVersionString") or info.get("CFBundleVersion") or "").strip()
        return ver or "unknown"
    except (OSError, plistlib.InvalidFileException, ValueError):
        return "unknown"


def compute_sha256(path):
    """Calcule l'empreinte SHA-256 d'un fichier par blocs de 1 MiB."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1048576)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def ensure_restic_key(key_file=DEFAULT_KEY_FILE):
    """Cree la cle locale restic (chmod 600, hors Git et hors Drive) si absente."""
    kf = Path(key_file)
    parent = kf.parent
    parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(parent, 0o700)
    except OSError:
        pass
    if not kf.is_file():
        token = secrets.token_urlsafe(32)
        fd = os.open(str(kf), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(token + "\n")
        except Exception:
            try:
                os.unlink(str(kf))
            except OSError:
                pass
            raise
    else:
        try:
            os.chmod(kf, 0o600)
        except OSError:
            pass
    return kf


def find_restic_bin():
    """Localise le binaire restic installe."""
    for candidate in ("/opt/homebrew/bin/restic", "/usr/local/bin/restic"):
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    found = shutil.which("restic")
    return found


def should_exclude_relpath(rel_path):
    """Indique si un chemin relatif doit etre exclu des sauvegardes PhysCAD."""
    rel_norm = str(rel_path).replace("\\", "/").lstrip("/")
    if not rel_norm:
        return True
    parts = [p for p in rel_norm.split("/") if p]
    for part in parts:
        for pat in EXCLUDE_PATTERNS:
            if fnmatch.fnmatch(part, pat):
                return True
    return False


def check_live_physcad_clean(expected_master_name, host="127.0.0.1", port=47173):
    """Verifie via PhysCAD MCP que le Master ouvert est sauvegarde (dirty=False) et sans erreur timeline."""
    client = PhysCADMCPClient(host=host, port=port, timeout=10.0)
    try:
        client.initialize()
        doc = client.call("document_get", {})
    except PhysCADMCPError as exc:
        return False, "PhysCAD MCP inaccessible ({})".format(exc)

    active_name = str(doc.get("name") or "")
    expected_stem = os.path.splitext(expected_master_name)[0]
    if active_name != expected_stem:
        return True, "Document actif different ({} != {}), controle dirty ignore.".format(active_name, expected_stem)

    if doc.get("dirty"):
        return False, "Le document actif '{}' a des modifications non sauvegardees (dirty=True).".format(active_name)

    errors = []
    for item in doc.get("timeline") or []:
        if isinstance(item, dict) and (item.get("state") == "error" or item.get("error")):
            errors.append(item.get("id") or item.get("name") or "unknown")
    if errors:
        return False, "Erreurs de timeline detectees sur '{}' : {}".format(active_name, errors[:10])

    return True, "Document actif '{}' propre (dirty=False, 0 erreur timeline).".format(active_name)


def read_audited_mass_g(drive_root, audit_rel):
    """Lit la masse totale auditée si disponible."""
    if not audit_rel:
        return None
    p = Path(drive_root) / audit_rel
    if not p.is_file():
        return None
    try:
        with p.open("r", encoding="utf-8") as f:
            data = json.load(f)
        val = (data.get("assembly_summary") or {}).get("total_mass_g")
        return float(val) if val is not None else None
    except (OSError, ValueError, TypeError):
        return None


def _run_restic(restic_bin, repo_dir, key_file, args, check=True):
    cmd = [str(restic_bin), "-r", str(repo_dir), "--password-file", str(key_file)] + list(args)
    return subprocess.run(cmd, capture_output=True, text=True, shell=False, check=check)


def ensure_restic_repo(restic_bin, repo_dir, key_file):
    """Initialise le depot restic si le fichier config est absent."""
    repo = Path(repo_dir)
    repo.mkdir(parents=True, exist_ok=True)
    if (repo / "config").is_file():
        return False
    res = _run_restic(restic_bin, repo, key_file, ["init"], check=False)
    if res.returncode != 0:
        raise RuntimeError("restic init a echoue : {}".format((res.stderr or res.stdout).strip()))
    return True


def run_restic_backup(restic_bin, repo_dir, key_file, paths, tags):
    """Execute un snapshot restic deduplique et retourne (snapshot_id, summary_dict)."""
    args = ["backup", "--compression", "auto", "--json"]
    for pat in EXCLUDE_PATTERNS:
        args.extend(["--exclude", pat])
    for tag in tags:
        if tag:
            args.extend(["--tag", str(tag)])
    for p in paths:
        args.append(str(p))

    res = _run_restic(restic_bin, repo_dir, key_file, args, check=False)
    if res.returncode != 0:
        raise RuntimeError("restic backup a echoue : {}".format((res.stderr or res.stdout).strip()))

    summary = {}
    snapshot_id = ""
    for line in (res.stdout or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if obj.get("message_type") == "summary":
            summary = obj
            snapshot_id = str(obj.get("snapshot_id") or "")
    return snapshot_id, summary


def create_milestone_zip(src_dir, lib_dir, master_filename, out_zip, extra_lib_dirs=None):
    """Cree une archive jalon .zip atomique et verifie son integrite par testzip()."""
    src_path = Path(src_dir)
    out_path = Path(out_zip)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = Path(str(out_path) + ".tmp")
    if tmp_path.exists():
        tmp_path.unlink()

    file_count = 0
    src_root_name = src_path.name
    added_arcnames = set()

    def _add_file(full_path, arcname):
        nonlocal file_count
        if arcname in added_arcnames:
            return
        zf.write(full_path, arcname=arcname)
        added_arcnames.add(arcname)
        file_count += 1

    try:
        with zipfile.ZipFile(tmp_path, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            # Master file
            master_path = src_path / master_filename
            if not master_path.is_file():
                raise FileNotFoundError("Fichier Master introuvable : {}".format(master_path))
            _add_file(master_path, "{}/{}".format(src_root_name, master_filename))

            # Companion metadata files
            for fn in METADATA_FILES:
                mp = src_path / fn
                if mp.is_file():
                    _add_file(mp, "{}/{}".format(src_root_name, fn))

            # Companion CAD/mesh files at src_dir root (ex. Coque_*.ply/.stl, Anneau_*.ply/.stl)
            for fn in sorted(os.listdir(src_path)):
                full = src_path / fn
                if not full.is_file() or should_exclude_relpath(fn):
                    continue
                if fn.lower().endswith((".stl", ".ply", ".step", ".stp", ".physcad")):
                    _add_file(full, "{}/{}".format(src_root_name, fn))

            # parts/ (excluding backups / DS_Store / autosaves)
            parts_dir = src_path / "parts"
            if parts_dir.is_dir():
                for root, dirs, files in os.walk(parts_dir):
                    dirs[:] = sorted(d for d in dirs if not should_exclude_relpath(d))
                    for fn in sorted(files):
                        full = Path(root) / fn
                        rel = full.relative_to(src_path)
                        if should_exclude_relpath(rel):
                            continue
                        _add_file(full, "{}/{}".format(src_root_name, str(rel).replace("\\", "/")))

            # Optional shared libraries (RobStride OEM, Capteurs, etc.)
            all_libs = []
            if lib_dir is not None:
                all_libs.append(lib_dir)
            for elib in (extra_lib_dirs or []):
                if elib is not None:
                    all_libs.append(elib)
            for ldir in all_libs:
                lib_path = Path(ldir)
                if lib_path.is_dir():
                    lib_root_name = lib_path.name
                    for root, dirs, files in os.walk(lib_path):
                        dirs[:] = sorted(d for d in dirs if not should_exclude_relpath(d))
                        for fn in sorted(files):
                            full = Path(root) / fn
                            rel = full.relative_to(lib_path)
                            if should_exclude_relpath(rel):
                                continue
                            _add_file(full, "{}/{}".format(lib_root_name, str(rel).replace("\\", "/")))

        # Verify archive CRC before atomic rename
        with zipfile.ZipFile(tmp_path, mode="r") as zf:
            bad_member = zf.testzip()
            if bad_member is not None:
                raise RuntimeError("Archive ZIP corrompue sur le membre : {}".format(bad_member))

        os.replace(tmp_path, out_path)
    except Exception:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise

    size_mib = out_path.stat().st_size / 1048576.0
    sha256 = compute_sha256(out_path)
    return size_mib, sha256, file_count


def _update_sha256sums(sums_path, filename, digest):
    entries = {}
    if sums_path.is_file():
        for line in sums_path.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split(None, 1)
            if len(parts) == 2:
                entries[parts[1].lstrip("*")] = parts[0]
    entries[filename] = digest
    lines = ["{}  {}".format(entries[name], name) for name in sorted(entries.keys())]
    tmp = Path(str(sums_path) + ".tmp")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.replace(tmp, sums_path)


def backup_physcad_app(app_path, installers_dir, force=False):
    """Archive /Applications/PhysCAD.app via ditto (signatures macOS preservees)."""
    app = Path(app_path)
    if not app.is_dir():
        raise FileNotFoundError("Application introuvable : {}".format(app))
    ver = detect_physcad_version(app)
    out_dir = Path(installers_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_name = "PhysCAD_{}.app.zip".format(ver)
    out_zip = out_dir / zip_name
    sums_path = out_dir / "SHA256SUMS.txt"

    if out_zip.is_file() and not force:
        digest = compute_sha256(out_zip)
        _update_sha256sums(sums_path, zip_name, digest)
        return {"skipped": True, "path": str(out_zip), "version": ver, "size_mib": out_zip.stat().st_size / 1048576.0, "sha256": digest}

    tmp_zip = Path(str(out_zip) + ".tmp")
    if tmp_zip.exists():
        tmp_zip.unlink()
    ditto_bin = "/usr/bin/ditto"
    cmd = [ditto_bin, "-c", "-k", "--sequesterRsrc", "--keepParent", str(app), str(tmp_zip)]
    res = subprocess.run(cmd, capture_output=True, text=True, shell=False, check=False)
    if res.returncode != 0:
        if tmp_zip.exists():
            tmp_zip.unlink()
        raise RuntimeError("ditto a echoue : {}".format((res.stderr or res.stdout).strip()))

    os.replace(tmp_zip, out_zip)
    digest = compute_sha256(out_zip)
    _update_sha256sums(sums_path, zip_name, digest)
    return {"skipped": False, "path": str(out_zip), "version": ver, "size_mib": out_zip.stat().st_size / 1048576.0, "sha256": digest}


def update_versions_registry(archives_dir, entry):
    """Met a jour VERSIONS.json et regenere VERSIONS.md dans _Archives_Jalons/."""
    out_dir = Path(archives_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "VERSIONS.json"
    md_path = out_dir / "VERSIONS.md"

    records = []
    if json_path.is_file():
        try:
            loaded = json.loads(json_path.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                records = loaded
        except (OSError, ValueError):
            records = []

    records.append(entry)

    tmp_json = Path(str(json_path) + ".tmp")
    tmp_json.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp_json, json_path)

    lines = [
        "# Registre des Versions PhysCAD — D-Bot",
        "",
        "> Genere automatiquement par `11_snapshot_physcad.py`.",
        "> Cle `restic` stockee localement hors Git/Drive : `~/.config/dbot-physcad/restic.key`.",
        "",
        "| Date | Sous-ensemble | Rev | PhysCAD | Masse (g) | Restic ID | Archive ZIP | Taille | SHA-256 (12) | Note |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :--- | :---: | :---: | :--- |",
    ]
    for r in reversed(records):
        mass_str = "{:.2f}".format(r["mass_g"]) if r.get("mass_g") is not None else "-"
        rid = str(r.get("restic_id") or "-")[:8]
        zname = str(r.get("zip_file") or "-")
        zsize = "{:.2f} MiB".format(r["zip_size_mib"]) if r.get("zip_size_mib") is not None else "-"
        zsha = str(r.get("zip_sha256") or "-")[:12]
        note = str(r.get("note") or "").replace("|", "/")
        lines.append(
            "| {} | {} | `{}` | `{}` | {} | `{}` | `{}` | {} | `{}` | {} |".format(
                r.get("date", "-"),
                r.get("sub", "-"),
                r.get("rev", "-"),
                r.get("physcad_version", "-"),
                mass_str,
                rid,
                zname,
                zsize,
                zsha,
                note,
            )
        )
    lines.append("")

    tmp_md = Path(str(md_path) + ".tmp")
    tmp_md.write_text("\n".join(lines), encoding="utf-8")
    os.replace(tmp_md, md_path)
    return json_path, md_path


def verify_all(restic_bin, repo_dir, key_file, archives_dir, installers_dir):
    """Verifie le depot restic, les archives jalons (SHA-256 + CRC) et les installateurs PhysCAD."""
    ok = True
    print("=== 1. Verification depot restic ===")
    if Path(repo_dir, "config").is_file() and restic_bin and Path(key_file).is_file():
        res = _run_restic(restic_bin, repo_dir, key_file, ["check"], check=False)
        if res.returncode == 0:
            print("  OK restic check :", repo_dir)
        else:
            print("  FAIL restic check :", (res.stderr or res.stdout).strip())
            ok = False
    else:
        print("  SKIP depot restic ou cle absente.")

    print("=== 2. Verification archives jalons (_Archives_Jalons) ===")
    json_path = Path(archives_dir) / "VERSIONS.json"
    if json_path.is_file():
        records = json.loads(json_path.read_text(encoding="utf-8"))
        for r in records:
            zname = r.get("zip_file")
            if not zname:
                continue
            zpath = Path(archives_dir) / zname
            if not zpath.is_file():
                print("  FAIL archive absente :", zpath)
                ok = False
                continue
            actual_sha = compute_sha256(zpath)
            if r.get("zip_sha256") and actual_sha != r["zip_sha256"]:
                print("  FAIL SHA-256 mismatch :", zname)
                ok = False
                continue
            with zipfile.ZipFile(zpath, "r") as zf:
                bad = zf.testzip()
            if bad is not None:
                print("  FAIL CRC corrompu :", zname, bad)
                ok = False
                continue
            print("  OK {} (SHA-256 + CRC valides)".format(zname))
    else:
        print("  SKIP VERSIONS.json absent.")

    print("=== 3. Verification sauvegardes PhysCAD.app (_Installateurs_PhysCAD) ===")
    sums_path = Path(installers_dir) / "SHA256SUMS.txt"
    if sums_path.is_file():
        for line in sums_path.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split(None, 1)
            if len(parts) != 2:
                continue
            expected_sha, fn = parts[0], parts[1].lstrip("*")
            fpath = Path(installers_dir) / fn
            if not fpath.is_file():
                print("  FAIL fichier absent :", fpath)
                ok = False
                continue
            actual_sha = compute_sha256(fpath)
            if actual_sha != expected_sha:
                print("  FAIL SHA-256 mismatch :", fn)
                ok = False
                continue
            if fn.lower().endswith(".zip"):
                with zipfile.ZipFile(fpath, "r") as zf:
                    bad = zf.testzip()
                if bad is not None:
                    print("  FAIL CRC corrompu :", fn, bad)
                    ok = False
                    continue
            print("  OK {} (SHA-256 + CRC valides)".format(fn))
    else:
        print("  SKIP SHA256SUMS.txt absent.")

    return ok


def list_all(restic_bin, repo_dir, key_file, archives_dir):
    """Affiche les snapshots restic et les jalons enregistres."""
    print("=== Snapshots restic ===")
    if Path(repo_dir, "config").is_file() and restic_bin and Path(key_file).is_file():
        res = _run_restic(restic_bin, repo_dir, key_file, ["snapshots"], check=False)
        print((res.stdout or res.stderr).strip())
    else:
        print("  (aucun depot initialise)")

    print("=== Registre VERSIONS.json ===")
    jp = Path(archives_dir) / "VERSIONS.json"
    if jp.is_file():
        for r in json.loads(jp.read_text(encoding="utf-8")):
            print("  {} | {} {} | PhysCAD {} | restic={} | zip={} ({:.2f} MiB) | {}".format(
                r.get("date"), r.get("sub"), r.get("rev"), r.get("physcad_version"),
                str(r.get("restic_id") or "-")[:8], r.get("zip_file") or "-",
                float(r.get("zip_size_mib") or 0.0), r.get("note") or "",
            ))
    else:
        print("  (aucun jalon enregistre)")


def rotate_zips(archives_dir, sub, keep=10):
    """Supprime les archives .zip les plus anciennes d'un sous-ensemble au-dela de keep."""
    if keep <= 0:
        return []
    zdir = Path(archives_dir)
    if not zdir.is_dir():
        return []
    matches = sorted(zdir.glob("*_{}_*.zip".format(sub)))
    removed = []
    if len(matches) > keep:
        for old in matches[: len(matches) - keep]:
            old.unlink()
            removed.append(old.name)
    return removed


def main():
    parser = argparse.ArgumentParser(description="Versioning & sauvegarde PhysCAD (restic + archives jalons + PhysCAD.app).")
    parser.add_argument("--sub", default="torse", choices=sorted(SUBASSEMBLY_DEFAULTS.keys()))
    parser.add_argument("--rev", default="", help="Revision/jalon (ex: v55)")
    parser.add_argument("--note", default="", help="Description courte du jalon")
    parser.add_argument("--mode", default="both", choices=("both", "restic", "zip"))
    parser.add_argument("--backup-app", action="store_true", help="Sauvegarder /Applications/PhysCAD.app dans _Installateurs_PhysCAD/")
    parser.add_argument("--force-app", action="store_true", help="Re-archiver PhysCAD.app meme si deja present")
    parser.add_argument("--no-library", action="store_true", help="Exclure _Bibliotheque_Moteurs_RobStride/")
    parser.add_argument("--skip-live-check", action="store_true", help="Ne pas interroger PhysCAD MCP avant snapshot")
    parser.add_argument("--verify", action="store_true", help="Verifier restic + SHA-256/CRC des archives et installateurs")
    parser.add_argument("--list", action="store_true", help="Lister les snapshots restic et les jalons")
    parser.add_argument("--keep-zips", type=int, default=0, help="Rotation optionnelle (ex: 10), 0 = illimite")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=47173)
    args = parser.parse_args()

    restic_bin = find_restic_bin()

    if args.verify and not args.rev and not args.backup_app:
        ok = verify_all(restic_bin, DEFAULT_RESTIC_REPO, DEFAULT_KEY_FILE, DEFAULT_ARCHIVES_DIR, DEFAULT_INSTALLERS_DIR)
        if args.list:
            list_all(restic_bin, DEFAULT_RESTIC_REPO, DEFAULT_KEY_FILE, DEFAULT_ARCHIVES_DIR)
        raise SystemExit(0 if ok else 1)

    if args.list and not args.rev and not args.backup_app:
        list_all(restic_bin, DEFAULT_RESTIC_REPO, DEFAULT_KEY_FILE, DEFAULT_ARCHIVES_DIR)
        raise SystemExit(0)

    cfg = SUBASSEMBLY_DEFAULTS[args.sub]
    src_dir = DEFAULT_WORKSPACE_ROOT / cfg["src"]
    lib_dir = None if args.no_library else (DEFAULT_WORKSPACE_ROOT / "_Bibliotheque_Moteurs_RobStride")
    extra_lib_dirs = [] if args.no_library else [
        DEFAULT_WORKSPACE_ROOT / name for name in (cfg.get("extra_libs") or [])
    ]
    physcad_ver = detect_physcad_version(DEFAULT_APP_PATH)
    now = datetime.now()
    date_tag = now.strftime("%Y-%m-%d_%H%M")
    rev = args.rev or now.strftime("snap-%Y%m%d-%H%M")

    if not src_dir.is_dir():
        raise FileNotFoundError("Dossier source introuvable : {}".format(src_dir))

    print("=== SNAPSHOT PHYSCAD : {} | rev={} | PhysCAD {} | mode={} ===".format(
        args.sub, rev, physcad_ver, args.mode
    ))

    if not args.skip_live_check:
        clean, msg = check_live_physcad_clean(cfg["master"], host=args.host, port=args.port)
        print("  Live check :", msg)
        if not clean:
            raise RuntimeError("Snapshot annule : " + msg)

    mass_g = read_audited_mass_g(DEFAULT_DRIVE_ROOT, cfg["audit_rel"])
    if mass_g is not None:
        print("  Masse auditee :", "{:.2f} g".format(mass_g))

    if args.dry_run:
        print("  DRY-RUN : aucune ecriture effectuee.")
        raise SystemExit(0)

    restic_id = ""
    if args.mode in ("both", "restic"):
        if not restic_bin:
            raise RuntimeError("Binaire restic introuvable. Installer via : brew install restic")
        key_file = ensure_restic_key(DEFAULT_KEY_FILE)
        inited = ensure_restic_repo(restic_bin, DEFAULT_RESTIC_REPO, key_file)
        if inited:
            print("  Depot restic initialise :", DEFAULT_RESTIC_REPO)
        paths = [src_dir]
        if lib_dir is not None and lib_dir.is_dir():
            paths.append(lib_dir)
        for elib in extra_lib_dirs:
            if elib.is_dir():
                paths.append(elib)
        tags = [args.sub, rev, "physcad-{}".format(physcad_ver)]
        print("  Execution restic backup...")
        restic_id, summary = run_restic_backup(restic_bin, DEFAULT_RESTIC_REPO, key_file, paths, tags)
        added_mb = float(summary.get("data_added") or 0) / 1048576.0
        print("  OK restic snapshot={} | data_added={:.2f} MiB | files={}".format(
            restic_id[:8], added_mb, summary.get("total_files_processed")
        ))

    zip_name = ""
    zip_size_mib = None
    zip_sha256 = ""
    if args.mode in ("both", "zip"):
        zip_name = "{}_{}_{}_physcad-{}.zip".format(date_tag, args.sub, rev, physcad_ver)
        out_zip = DEFAULT_ARCHIVES_DIR / zip_name
        print("  Creation archive jalon :", zip_name)
        zip_size_mib, zip_sha256, fcount = create_milestone_zip(
            src_dir, lib_dir, cfg["master"], out_zip, extra_lib_dirs=extra_lib_dirs
        )
        print("  OK archive : {:.2f} MiB | {} fichiers | sha256={}".format(zip_size_mib, fcount, zip_sha256[:12]))
        if args.keep_zips > 0:
            removed = rotate_zips(DEFAULT_ARCHIVES_DIR, args.sub, keep=args.keep_zips)
            if removed:
                print("  Rotation ZIP : supprime", removed)

    entry = {
        "date": now.strftime("%Y-%m-%d %H:%M:%S"),
        "sub": args.sub,
        "rev": rev,
        "physcad_version": physcad_ver,
        "mass_g": mass_g,
        "restic_id": restic_id,
        "zip_file": zip_name,
        "zip_size_mib": round(zip_size_mib, 2) if zip_size_mib is not None else None,
        "zip_sha256": zip_sha256,
        "note": args.note,
    }
    json_path, md_path = update_versions_registry(DEFAULT_ARCHIVES_DIR, entry)
    print("  OK registre :", md_path)

    if args.backup_app:
        print("  Sauvegarde /Applications/PhysCAD.app via ditto...")
        app_res = backup_physcad_app(DEFAULT_APP_PATH, DEFAULT_INSTALLERS_DIR, force=args.force_app)
        status = "deja present" if app_res["skipped"] else "cree"
        print("  OK {} ({}) : {:.2f} MiB | sha256={}".format(
            os.path.basename(app_res["path"]), status, app_res["size_mib"], app_res["sha256"][:12]
        ))

    if args.verify:
        ok = verify_all(restic_bin, DEFAULT_RESTIC_REPO, DEFAULT_KEY_FILE, DEFAULT_ARCHIVES_DIR, DEFAULT_INSTALLERS_DIR)
        if args.list:
            list_all(restic_bin, DEFAULT_RESTIC_REPO, DEFAULT_KEY_FILE, DEFAULT_ARCHIVES_DIR)
        raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
