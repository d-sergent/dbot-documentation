# -*- coding: utf-8 -*-
"""
06_build_robstride_library.py — Construit la bibliotheque PhysCAD officielle des moteurs RobStride.

Importe tous les STEPs officiels constructeur depuis :
  /Users/Shared/Mon Google Drive Physique/Ressources 3D/moteurs/robstride
vers une bibliotheque unique partagee et reutilisable par lien :
  ~/Documents/PhysCAD/D-Bot/_Bibliotheque_Moteurs_RobStride/<MODELE>_RobStride.physcad

Preserve 100% de la geometrie 1:1, des couleurs et des sous-corps reels.
Calibre la masse exacte (densite effective globale uniforme si masse connue) et ecrit catalog.json.

Zero dependance externe, zero shell=True, zero secret, zero signe dollar.
"""

import argparse
import base64
import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from mcp_client import PhysCADMCPClient, PhysCADMCPError

DEFAULT_SRC_DIR = "/Users/Shared/Mon Google Drive Physique/Ressources 3D/moteurs/robstride"
DEFAULT_LIB_DIR = os.path.expanduser("~/Documents/PhysCAD/D-Bot/_Bibliotheque_Moteurs_RobStride")

# Masses de reference (g) : EL05/RS04/RS06 alignees sur la CAO D-Bot (Torse_Full_All) ;
# autres modeles = masses constructeur courantes ou None (conserve Acier/Alu par defaut si inconnu).
TARGET_MASSES_G = {
    "EL05": 228.46,    # Torse-123 v54 (210.44 g nu)
    "RS04": 1559.43,   # Torse-123 v54 (1420 g nu)
    "RS06": 550.97,    # Torse-123 v54
    "RS00": None,
    "RS01": None,
    "RS02": None,
    "RS03": None,
    "RS10": None,
}


def save_capture(client, png_path):
    res = client.call("view_capture", {})
    if isinstance(res, dict):
        for item in res.get("content") or []:
            if isinstance(item, dict) and item.get("type") == "image" and item.get("data"):
                with open(png_path, "wb") as f:
                    f.write(base64.b64decode(item["data"]))
                return True
    return False


def import_one_motor(client, model_name, step_path, lib_dir, preview_dir=None, skip_existing=False, no_inspect=False):
    out_name = "{}_RobStride".format(model_name)
    out_path = os.path.join(lib_dir, "{}.physcad".format(out_name))
    if skip_existing and os.path.exists(out_path) and os.path.getsize(out_path) > 10000:
        return {
            "model": model_name,
            "source_step": step_path,
            "source_mb": round(os.path.getsize(step_path) / (1024.0 * 1024.0), 2),
            "physcad_path": out_path,
            "physcad_mb": round(os.path.getsize(out_path) / (1024.0 * 1024.0), 2),
            "status": "reused_existing",
        }
    client.call("document_new", {"name": out_name, "scratch": True})
    try:
        client.call("file_importStep", {
            "path": step_path,
            "move": False,
            "holes": False,
            "partName": out_name,
        })
        doc = client.call("document_get", {})
        bodies = [b for b in (doc.get("bodies") or []) if isinstance(b, dict) and b.get("id")]
        body_ids = [b["id"] for b in bodies]

        # 1 seul appel inspect_centerOfMass (desactivable via --no-inspect si un STEP bloque OCCT)
        total_vol = 0.0
        com_pt = None
        if body_ids and not no_inspect:
            try:
                cm = client.call("inspect_centerOfMass", {"bodies": body_ids})
                if isinstance(cm, dict):
                    total_vol = float(cm.get("volume") or 0.0)
                    if isinstance(cm.get("center"), list):
                        com_pt = [round(float(v), 4) for v in cm["center"]]
            except PhysCADMCPError as cm_err:
                print("  [WARN] inspect_centerOfMass {}: {}".format(model_name, cm_err))

        # Calibration massique homogene si masse cible connue et volume > 0
        target_g = TARGET_MASSES_G.get(model_name)
        applied_rho = None
        if target_g and total_vol > 0.0 and body_ids:
            applied_rho = round(target_g / (total_vol / 1000.0), 5)
            mat_id = "dbot_robstride_{}".format(model_name.lower())
            client.call("material_add", {
                "id": mat_id,
                "name": "RobStride {} (calibre)".format(model_name),
                "base": "steel-1018",
                "category": "Composite",
                "density": applied_rho,
                "color": "#6b7280",
                "roughness": 0.4,
                "note": "STEP officiel constructeur calibre masse D-Bot",
            })
            client.call("material_set", {"bodies": sorted(body_ids), "material": mat_id})

        client.call("document_saveAs", {"path": out_path})

        png_path = None
        if preview_dir and model_name in ("EL05", "RS04", "RS06"):
            os.makedirs(preview_dir, exist_ok=True)
            png_path = os.path.join(preview_dir, "{}_officiel_iso.png".format(model_name))
            try:
                client.call("view_iso", {})
                client.call("view_fit", {})
                if not save_capture(client, png_path):
                    png_path = None
            except PhysCADMCPError:
                png_path = None

        return {
            "model": model_name,
            "source_step": step_path,
            "source_mb": round(os.path.getsize(step_path) / (1024.0 * 1024.0), 2),
            "physcad_path": out_path,
            "physcad_mb": round(os.path.getsize(out_path) / (1024.0 * 1024.0), 2),
            "body_count": len(body_ids),
            "total_volume_mm3": round(total_vol, 3),
            "target_mass_g": target_g,
            "calibrated_density_g_cm3": applied_rho,
            "center_of_mass_mm": com_pt,
            "preview_png": png_path,
        }
    finally:
        try:
            client.call("tab_close", {"force": True})
        except Exception:
            pass


def main():
    parser = argparse.ArgumentParser(description="Construit la bibliotheque officielle RobStride.")
    parser.add_argument("--src-dir", default=DEFAULT_SRC_DIR)
    parser.add_argument("--lib-dir", default=DEFAULT_LIB_DIR)
    parser.add_argument("--preview-dir", default=None)
    parser.add_argument("--models", nargs="*", default=None, help="Filtrer certains modeles (ex. EL05 RS04 RS06)")
    parser.add_argument("--skip-existing", action="store_true", help="Conserve les .physcad deja importes")
    parser.add_argument("--no-inspect", action="store_true", help="N'appelle pas inspect_centerOfMass (import ultra-rapide)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=47173)
    args = parser.parse_args()

    os.makedirs(args.lib_dir, exist_ok=True)
    files = sorted(
        f for f in os.listdir(args.src_dir)
        if f.lower().endswith((".step", ".stp"))
    )
    want = {m.upper() for m in args.models} if args.models else None

    client = PhysCADMCPClient(host=args.host, port=args.port, timeout=180.0)
    client.initialize()

    # Charger le catalogue existant pour ne pas ecraser les modeles deja indexes
    cat_path = os.path.join(args.lib_dir, "catalog.json")
    catalog_by_model = {}
    if os.path.exists(cat_path):
        try:
            with open(cat_path, "r", encoding="utf-8") as f:
                existing = json.load(f)
            if isinstance(existing, list):
                for item in existing:
                    if isinstance(item, dict) and item.get("model"):
                        catalog_by_model[item["model"]] = item
        except (OSError, ValueError):
            pass

    # Traiter EL05 en dernier (historique blocage OCCT sur integration de masse)
    files.sort(key=lambda fn: (1 if os.path.splitext(fn)[0].upper() == "EL05" else 0, fn.upper()))

    for fn in files:
        model = os.path.splitext(fn)[0].upper()
        if want and model not in want:
            continue
        sp = os.path.join(args.src_dir, fn)
        print("Import {} ({}) ...".format(model, fn))
        try:
            entry = import_one_motor(
                client, model, sp, args.lib_dir, args.preview_dir,
                skip_existing=args.skip_existing, no_inspect=args.no_inspect,
            )
            if entry.get("status") == "reused_existing":
                prev = catalog_by_model.get(model)
                if prev and prev.get("body_count") is not None:
                    entry = prev
                print("  [SKIP] {} ({:.2f} MiB)".format(model, entry["physcad_mb"]))
            else:
                print("  OK | {:.2f} MiB | corps={} | vol={:.1f} mm3 | com={}".format(
                    entry["physcad_mb"], entry["body_count"], entry["total_volume_mm3"], entry["center_of_mass_mm"]
                ))
            catalog_by_model[model] = entry
        except Exception as err:
            print("  [ERROR] {} : {}".format(model, err))
            catalog_by_model[model] = {"model": model, "source_step": sp, "error": str(err)}

        # Sauvegarde incrementale apres chaque modele pour ne rien perdre
        catalog = [catalog_by_model[k] for k in sorted(catalog_by_model.keys())]
        with open(cat_path, "w", encoding="utf-8") as f:
            json.dump(catalog, f, indent=2, ensure_ascii=False)

    print("\nCatalogue sauvegarde : {}".format(cat_path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
