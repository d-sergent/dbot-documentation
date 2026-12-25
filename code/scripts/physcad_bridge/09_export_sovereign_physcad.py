# -*- coding: utf-8 -*-
"""
09_export_sovereign_physcad.py — Export STEP souverain deduplique + manifeste v2 depuis PhysCAD.

Produit sous <out-root>/Bibliotheque_Composants_STEP/ :
  - <safe_name>.step          (1 fichier B-Rep unique par composant + STEPs OEM RobStride copies intacts)
  - dbot_cad_manifest.json    (schema v2 : folder_path, visible, bodies[] multi-materiaux/inertie, joints[], 4x4)

Respecte strictement mcpFolders : tout export MCP transite par
  ~/Documents/PhysCAD/D-Bot/_staging_sovereign_export/
puis est copie vers <out-root>/Bibliotheque_Composants_STEP/.
Purge automatiquement les fichiers STEP orphelins.

Zero dependance externe, zero shell=True, zero secret, zero LaTeX, zero signe dollar.
"""

import argparse
import importlib.util
import json
import os
import re
import shutil
import sys
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)


def _load_audit_module():
    path = os.path.join(SCRIPT_DIR, "08_audit_physcad.py")
    spec = importlib.util.spec_from_file_location("audit_physcad_mod", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


audit_mod = _load_audit_module()
from geometry_math import apply_rigid_transform, distance_mm
from mcp_client import PhysCADMCPClient, PhysCADMCPError

DEFAULT_MASTER = os.path.expanduser("~/Documents/PhysCAD/D-Bot/Torse_Full_All/Torse_Full_All_Master.physcad")
DEFAULT_LIB_STEP_SRC = os.path.expanduser("~/Documents/PhysCAD/D-Bot/_Bibliotheque_Moteurs_RobStride/_step_sources")
DEFAULT_STEP_ARCHIVE = os.path.expanduser("~/Documents/PhysCAD/D-Bot/Torse_Full_All/step_archive")
DEFAULT_STAGING_DIR = os.path.expanduser("~/Documents/PhysCAD/D-Bot/_staging_sovereign_export")
DEFAULT_OUT_ROOT = "/Users/Shared/Mon Google Drive Physique/Exports_CAO_DBot_PhysCAD"


def sanitize_filename(name):
    clean = re.sub(r'[\\/*?:"<>| \(\)\[\]:]', "_", str(name or "component"))
    clean = re.sub(r"_+", "_", clean).strip("_")
    return clean or "component"


def find_oem_step_source(model, lib_step_src):
    if not os.path.isdir(lib_step_src):
        return None
    for fn in sorted(os.listdir(lib_step_src)):
        low = fn.lower()
        if low.endswith((".step", ".stp")) and os.path.splitext(fn)[0].upper() == model.upper():
            return os.path.join(lib_step_src, fn)
    return None


def purge_orphans(export_dir, active_step_files):
    active_lower = {f.lower() for f in active_step_files}
    purged = []
    if os.path.isdir(export_dir):
        for fn in sorted(os.listdir(export_dir)):
            low = fn.lower()
            if low.endswith((".step", ".stp")) and low not in active_lower:
                try:
                    os.remove(os.path.join(export_dir, fn))
                    purged.append(fn)
                except OSError:
                    pass
    return purged


def detect_part_kind(part_path):
    """Retourne ('import_only'|'cylinder_only'|'multi_feature'|'missing', import_filename)."""
    if not part_path or not os.path.exists(part_path):
        return "missing", None
    try:
        with open(part_path, "r", encoding="utf-8") as f:
            pdoc = json.load(f)
    except (OSError, ValueError):
        return "missing", None
    feats = pdoc.get("features") or []
    types = {ft.get("type") for ft in feats}
    if len(feats) == 1 and types == {"import"}:
        return "import_only", feats[0].get("fileName")
    if types == {"cylinder"}:
        return "cylinder_only", None
    return "multi_feature", None


def export_part_via_phsycad(client, part_path, staging_path):
    """Ouvre un .physcad dans un onglet scratch, exporte tous ses corps en STEP, referme."""
    if os.path.exists(staging_path):
        os.remove(staging_path)
    client.call("document_open", {"path": part_path})
    try:
        pdoc = client.call("document_get", {})
        bids = [b["id"] for b in (pdoc.get("bodies") or []) if isinstance(b, dict) and b.get("id")]
        if not bids:
            raise RuntimeError("Aucun corps dans {}".format(part_path))
        client.call("file_exportStep", {"path": staging_path, "bodies": bids})
        if not os.path.exists(staging_path) or os.path.getsize(staging_path) == 0:
            raise RuntimeError("Export STEP vide pour {}".format(part_path))
    finally:
        try:
            client.call("tab_close", {"force": True})
        except Exception:
            pass


def main():
    parser = argparse.ArgumentParser(description="Export STEP souverain deduplique + manifeste v2 depuis PhysCAD.")
    parser.add_argument("--master", default=DEFAULT_MASTER)
    parser.add_argument("--out-root", default=DEFAULT_OUT_ROOT)
    parser.add_argument("--sub-label", default="Torse_et_Bassin")
    parser.add_argument("--folder-prefix", default="01_Torse_et_Bassin")
    parser.add_argument("--lib-step-src", default=DEFAULT_LIB_STEP_SRC)
    parser.add_argument("--step-archive", default=DEFAULT_STEP_ARCHIVE)
    parser.add_argument("--staging-dir", default=DEFAULT_STAGING_DIR)
    parser.add_argument("--force-physcad-export-all", action="store_true")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=47173)
    args = parser.parse_args()

    export_dir = os.path.join(args.out_root, "Bibliotheque_Composants_STEP")
    aud_dir = os.path.join(args.out_root, args.folder_prefix, "Audits")
    os.makedirs(export_dir, exist_ok=True)
    os.makedirs(args.staging_dir, exist_ok=True)

    print("=== 1. Chargement Master & Audits existants ===")
    with open(args.master, "r", encoding="utf-8") as f:
        disk_doc = json.load(f)
    by_comp = audit_mod.build_component_map(disk_doc)
    fgs = disk_doc.get("featureGroups") or []
    features = disk_doc.get("features") or []

    metro_path = os.path.join(aud_dir, "AUDIT_METROLOGIQUE_{}.json".format(args.sub_label))
    kin_path = os.path.join(aud_dir, "AUDIT_CINEMATIQUE_{}.json".format(args.sub_label))
    metro_data = json.load(open(metro_path, encoding="utf-8")) if os.path.exists(metro_path) else {"components": []}
    kin_data = json.load(open(kin_path, encoding="utf-8")) if os.path.exists(kin_path) else {"joints": []}

    # Index audit components by instance_name (in exact FG order fallback)
    audit_comps = metro_data.get("components") or []
    audit_by_inst = {}
    for ac in audit_comps:
        audit_by_inst.setdefault(ac.get("instance_name") or "", []).append(ac)

    print("  Master: {} featureGroups | Audit comps: {}".format(len(fgs), len(audit_comps)))

    # Connexion PhysCAD MCP
    client = PhysCADMCPClient(host=args.host, port=args.port, timeout=180.0)
    client.initialize()
    ver = client.version()
    master_name = os.path.splitext(os.path.basename(args.master))[0]
    tabs = client.call("tab_list", {})
    active_tab = next((t for t in (tabs.get("tabs") or []) if t.get("id") == tabs.get("active")), {})
    if active_tab.get("path") != args.master and active_tab.get("name") != master_name:
        client.call("document_open", {"path": args.master})
    live_doc = client.call("document_get", {})
    live_bodies_by_feat = {}
    for b in live_doc.get("bodies") or []:
        bid = b.get("id") or ""
        live_bodies_by_feat.setdefault(bid.split(".")[0], []).append(b)

    manifest_comps = {}
    manifest_occs = []
    exported_comp_files = {}   # link_path -> (comp_id, step_filename, is_world_frame)
    used_step_names = set()
    stats = {"oem_copy": 0, "archive_copy": 0, "physcad_part_export": 0, "master_world_export": 0, "errors": 0}

    def alloc_step_name(base_name):
        safe = sanitize_filename(base_name)
        cand = "{}.step".format(safe)
        n = 2
        while cand.lower() in used_step_names:
            cand = "{}_{}.step".format(safe, n)
            n += 1
        used_step_names.add(cand.lower())
        return cand

    # Pre-detect partial-move featureGroups (ex. Visserie_Electronique_Torse avec f5624/f5625)
    fg_meta = []
    for fg_idx, fg in enumerate(fgs):
        lk = fg.get("link") or {}
        link_path = lk.get("path") or ""
        disp_name = audit_mod.get_fg_display_name(fg, by_comp)
        moves, is_partial = audit_mod.collect_fg_moves(fg, features)
        ac = audit_comps[fg_idx] if fg_idx < len(audit_comps) else {}
        fg_meta.append((fg, link_path, disp_name, moves, is_partial, ac))

    # Garder Master ouvert pour exporter d'abord les featureGroups a sub-body moves (en repere monde)
    print("\n=== 2. Exports STEP uniques ({} featureGroups) ===".format(len(fgs)))
    try:
        # Passe A : copies OEM + exports monde depuis Master (sans changer d'onglet)
        deferred_part_exports = []
        for fg, link_path, disp_name, moves, is_partial, ac in fg_meta:
            lk = fg.get("link") or {}
            root_cid = lk.get("root") or ""
            root_vis = bool(by_comp.get(root_cid, {}).get("visible", True))
            folder_path = audit_mod.resolve_folder_path(by_comp.get(root_cid, {}).get("parent") if root_cid in by_comp else "", by_comp)
            is_rob = audit_mod.is_robstride_link(link_path)

            # Si partial move -> unique par occurrence (exporte en repere monde depuis Master)
            if is_partial:
                comp_id = "{}_world_{}".format(sanitize_filename(disp_name), fg["id"])
                step_fn = alloc_step_name("{}_{}".format(disp_name, fg["id"]))
                dst_step = os.path.join(export_dir, step_fn)
                stg_step = os.path.join(args.staging_dir, step_fn)
                fg_bids = []
                for fid in (fg.get("items") or []):
                    fg_bids.extend(b["id"] for b in live_bodies_by_feat.get(fid, []))
                try:
                    if os.path.exists(stg_step):
                        os.remove(stg_step)
                    client.call("file_exportStep", {"path": stg_step, "bodies": fg_bids})
                    shutil.copy2(stg_step, dst_step)
                    stats["master_world_export"] += 1
                    print("  [WORLD] {} -> {} ({} corps)".format(disp_name, step_fn, len(fg_bids)))
                except Exception as err:
                    stats["errors"] += 1
                    print("  [ERROR WORLD] {} : {}".format(disp_name, err))
                    continue
                manifest_comps[comp_id] = {
                    "component_name": disp_name,
                    "safe_name": os.path.splitext(step_fn)[0],
                    "step_file": step_fn,
                    "part_number": ac.get("part_number") or disp_name,
                    "material": ac.get("material") or "Unknown",
                    "mass_g": float(ac.get("mass_g") or 0.0),
                    "volume_cm3": float(ac.get("volume_cm3") or 0.0),
                    "is_simplified_fastener": False,
                    "is_oem_motor": False,
                    "bodies": ac.get("bodies") or [],
                }
                manifest_occs.append({
                    "instance_name": disp_name,
                    "component_id": comp_id,
                    "folder_path": folder_path,
                    "visible": root_vis,
                    "origin_mm": [0.0, 0.0, 0.0],
                    "x_axis": [1.0, 0.0, 0.0],
                    "y_axis": [0.0, 1.0, 0.0],
                    "z_axis": [0.0, 0.0, 1.0],
                })
                continue

            # Deduplique par fichier lie
            if link_path not in exported_comp_files:
                if is_rob:
                    model = audit_mod.robstride_model_from_path(link_path)
                    oem_src = find_oem_step_source(model, args.lib_step_src)
                    step_fn = alloc_step_name("{}_RobStride".format(model))
                    dst_step = os.path.join(export_dir, step_fn)
                    if oem_src:
                        shutil.copy2(oem_src, dst_step)
                        stats["oem_copy"] += 1
                        print("  [OEM] {} <- {}".format(step_fn, os.path.basename(oem_src)))
                    else:
                        stats["errors"] += 1
                        print("  [ERROR OEM] Source introuvable pour {}".format(model))
                        continue
                    comp_id = "{}_RobStride".format(model)
                    rm = audit_mod.ROBSTRIDE_METRICS.get(model, {})
                    manifest_comps[comp_id] = {
                        "component_name": comp_id,
                        "safe_name": os.path.splitext(step_fn)[0],
                        "step_file": step_fn,
                        "part_number": comp_id,
                        "material": "RobStride {} (calibre)".format(model),
                        "mass_g": float(rm.get("mass_g") or 0.0),
                        "volume_cm3": float(rm.get("volume_cm3") or 0.0),
                        "is_simplified_fastener": False,
                        "is_oem_motor": True,
                        "bodies": ac.get("bodies") or [],
                    }
                    exported_comp_files[link_path] = (comp_id, step_fn, False)
                else:
                    kind, imp_fn = detect_part_kind(link_path)
                    comp_id = sanitize_filename(os.path.splitext(os.path.basename(link_path))[0])
                    step_fn = alloc_step_name(os.path.splitext(os.path.basename(link_path))[0])
                    dst_step = os.path.join(export_dir, step_fn)
                    arch_src = os.path.join(args.step_archive, imp_fn) if (imp_fn and args.step_archive) else None
                    if (kind == "import_only") and (not args.force_physcad_export_all) and arch_src and os.path.exists(arch_src):
                        shutil.copy2(arch_src, dst_step)
                        stats["archive_copy"] += 1
                    else:
                        deferred_part_exports.append((link_path, comp_id, step_fn, dst_step, kind, ac))
                    manifest_comps[comp_id] = {
                        "component_name": audit_mod.normalize_part_name(disp_name),
                        "safe_name": os.path.splitext(step_fn)[0],
                        "step_file": step_fn,
                        "part_number": ac.get("part_number") or audit_mod.normalize_part_name(disp_name),
                        "material": ac.get("material") or "Unknown",
                        "mass_g": float(ac.get("mass_g") or 0.0),
                        "volume_cm3": float(ac.get("volume_cm3") or 0.0),
                        "is_simplified_fastener": (kind == "cylinder_only"),
                        "is_oem_motor": False,
                        "bodies": ac.get("bodies") or [],
                    }
                    exported_comp_files[link_path] = (comp_id, step_fn, False)

            comp_id, _, _ = exported_comp_files[link_path]
            m4 = audit_mod.compose_moves_to_mat4(moves)
            orig, x_ax, y_ax, z_ax = audit_mod.mat4_to_frame(m4)
            manifest_occs.append({
                "instance_name": disp_name,
                "component_id": comp_id,
                "folder_path": folder_path,
                "visible": root_vis,
                "origin_mm": orig,
                "x_axis": x_ax,
                "y_axis": y_ax,
                "z_axis": z_ax,
            })

        # Passe B : ouvrir & exporter les pieces multi_feature / cylinder_only via PhysCAD
        print("\n=== 3. Export PhysCAD des {} pieces modifiees/simplifiees ===".format(len(deferred_part_exports)))
        for i, (link_path, comp_id, step_fn, dst_step, kind, ac) in enumerate(deferred_part_exports, 1):
            stg_step = os.path.join(args.staging_dir, step_fn)
            try:
                export_part_via_phsycad(client, link_path, stg_step)
                shutil.copy2(stg_step, dst_step)
                stats["physcad_part_export"] += 1
                if i % 10 == 0 or i == len(deferred_part_exports) or kind == "multi_feature":
                    print("  [{:2d}/{:2d}] [{}] {} ({:.1f} KiB)".format(
                        i, len(deferred_part_exports), kind, step_fn, os.path.getsize(dst_step) / 1024.0
                    ))
            except Exception as err:
                stats["errors"] += 1
                print("  [ERROR PART] {} : {}".format(step_fn, err))
    finally:
        # Nettoyer le dossier staging
        if os.path.isdir(args.staging_dir):
            shutil.rmtree(args.staging_dir, ignore_errors=True)

    # Purge des STEP orphelins
    active_steps = {c["step_file"] for c in manifest_comps.values() if c.get("step_file")}
    purged = purge_orphans(export_dir, active_steps)

    # Ecriture du manifeste v2
    manifest = {
        "metadata": {
            "schema_version": "2.0",
            "source_document": "Torse_Full_All_Master",
            "source_engine": "PhysCAD",
            "physcad_version": ver,
            "export_date": datetime.now().isoformat(),
            "export_directory": export_dir,
            "purged_orphans": purged,
            "stats": stats,
        },
        "components": manifest_comps,
        "occurrences": manifest_occs,
        "joints": kin_data.get("joints") or [],
    }
    manifest_path = os.path.join(export_dir, "dbot_cad_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print("\n=== BILAN EXPORT SOUVERAIN ===")
    print("  Composants uniques : {} | Occurrences : {} | Joints : {}".format(
        len(manifest_comps), len(manifest_occs), len(manifest["joints"])
    ))
    print("  Stats              : {}".format(stats))
    print("  Orphelins purges   : {}".format(len(purged)))
    print("  Manifeste          : {}".format(manifest_path))
    return 0 if stats["errors"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
