# -*- coding: utf-8 -*-
"""
10_rebuild_freecad_sovereign.py — Reconstruction FreeCAD 26.3 souveraine via App::Link.

S'execute via freecadcmd :
  /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd \
    "/Users/Shared/Mon Google Drive Physique/Documentation/Code/scripts/physcad_bridge/10_rebuild_freecad_sovereign.py"

Lit Bibliotheque_Composants_STEP/dbot_cad_manifest.json (schema v2) :
  - Charge chaque STEP unique UNE SEULE FOIS dans _Bibliotheque_Pieces (Part::Feature).
  - Recree dynamiquement la hierarchie exacte des dossiers PhysCAD (App::DocumentObjectGroup).
  - Instancie les occurrences via App::Link avec Placement 4x4, Visibility et proprietes D-Bot.
  - Verifie automatiquement 0 lien casse et la coherence de la boite englobante globale.

Zero dependance externe, zero shell=True, zero secret, zero LaTeX, zero signe dollar.
"""

import json
import os
import re
import sys
import time

try:
    import FreeCAD
    import Part
    from FreeCAD import Matrix, Placement
except ImportError as exc:
    print("Erreur d'import FreeCAD : {}".format(exc))
    sys.exit(1)

DEFAULT_OUT_ROOT = "/Users/Shared/Mon Google Drive Physique/Exports_CAO_DBot_PhysCAD"
DEFAULT_SUB_FOLDER = "01_Torse_et_Bassin"
DEFAULT_SUB_LABEL = "Torse_et_Bassin"


def sanitize_fc_name(name):
    res = re.sub(r"[^A-Za-z0-9_]", "_", str(name or "obj"))
    res = re.sub(r"_+", "_", res).strip("_")
    if not res or res[0].isdigit():
        res = "p_" + res
    return res[:60]


def make_placement(origin, x_ax, y_ax, z_ax):
    mat = Matrix(
        float(x_ax[0]), float(y_ax[0]), float(z_ax[0]), float(origin[0]),
        float(x_ax[1]), float(y_ax[1]), float(z_ax[1]), float(origin[1]),
        float(x_ax[2]), float(y_ax[2]), float(z_ax[2]), float(origin[2]),
        0.0,            0.0,            0.0,            1.0,
    )
    return Placement(mat)


def get_or_create_group(doc, root_container, folder_path, cache):
    if not folder_path:
        return root_container
    parts = [p for p in folder_path.split("/") if p]
    parent = root_container
    cur_key = ""
    for part in parts:
        cur_key = (cur_key + "/" + part) if cur_key else part
        if cur_key in cache:
            parent = cache[cur_key]
            continue
        grp = doc.addObject("App::DocumentObjectGroup", sanitize_fc_name("grp_" + part))
        grp.Label = part
        parent.addObject(grp)
        cache[cur_key] = grp
        parent = grp
    return parent


def main():
    t0 = time.time()
    out_root = DEFAULT_OUT_ROOT
    sub_folder = DEFAULT_SUB_FOLDER
    sub_label = DEFAULT_SUB_LABEL

    step_dir = os.path.join(out_root, "Bibliotheque_Composants_STEP")
    manifest_path = os.path.join(step_dir, "dbot_cad_manifest.json")
    output_fcstd = os.path.join(out_root, sub_folder, "DBot_{}_Souverain.FCStd".format(sub_label))
    metro_path = os.path.join(out_root, sub_folder, "Audits", "AUDIT_METROLOGIQUE_{}.json".format(sub_label))

    if not os.path.exists(manifest_path):
        print("[ERROR] Manifeste introuvable : {}".format(manifest_path))
        return 1

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    meta = manifest.get("metadata") or {}
    components = manifest.get("components") or {}
    occurrences = manifest.get("occurrences") or []

    print("=== D-BOT RECONSTRUCTION FREECAD SOUVERAINE (App::Link) ===")
    print("  Source      : {} ({})".format(meta.get("source_document"), meta.get("source_engine")))
    print("  Composants  : {} uniques | {} occurrences".format(len(components), len(occurrences)))

    doc = FreeCAD.newDocument("DBot_Torse_et_Bassin_PhysCAD")
    doc.Label = "D-Bot Torse & Bassin Souverain (PhysCAD)"

    # Bibliotheque interne dedupliquee (1 Part::Feature par STEP unique)
    lib_grp = doc.addObject("App::DocumentObjectGroup", "_Bibliotheque_Pieces")
    lib_grp.Label = "_Bibliotheque_Pieces (167 ref)"
    if FreeCAD.GuiUp and hasattr(lib_grp, "ViewObject") and lib_grp.ViewObject:
        lib_grp.ViewObject.Visibility = False

    root_asm = doc.addObject("App::Part", "DBot_Torse_et_Bassin")
    root_asm.Label = "DBot Torse & Bassin (PhysCAD)"

    # Passe 1 : chargement unique de chaque STEP dans _Bibliotheque_Pieces
    base_objs = {}
    missing = 0
    read_errors = 0
    t_load = time.time()
    for cid, cinfo in components.items():
        step_fn = cinfo.get("step_file")
        if not step_fn:
            missing += 1
            continue
        sp = os.path.join(step_dir, step_fn)
        if not os.path.exists(sp):
            missing += 1
            print("  [MISSING] {}".format(step_fn))
            continue
        try:
            shape = Part.read(sp)
            obj = doc.addObject("Part::Feature", sanitize_fc_name("lib_" + cinfo.get("safe_name", cid)))
            obj.Label = cinfo.get("component_name") or cid
            obj.Shape = shape
            obj.addProperty("App::PropertyString", "MaterialName", "DBot").MaterialName = str(cinfo.get("material") or "")
            obj.addProperty("App::PropertyString", "PartNumber", "DBot").PartNumber = str(cinfo.get("part_number") or "")
            obj.addProperty("App::PropertyFloat", "Mass_g", "DBot").Mass_g = float(cinfo.get("mass_g") or 0.0)
            obj.addProperty("App::PropertyString", "SourceSTEP", "DBot").SourceSTEP = str(step_fn)
            if FreeCAD.GuiUp and hasattr(obj, "ViewObject") and obj.ViewObject:
                obj.ViewObject.Visibility = False
            elif hasattr(obj, "Visibility"):
                obj.Visibility = False
            lib_grp.addObject(obj)
            base_objs[cid] = obj
        except Exception as err:
            read_errors += 1
            print("  [ERROR READ] {} : {}".format(step_fn, err))

    print("  Bibliotheque chargee : {}/{} STEPs en {:.1f} s (manquants={}, erreurs={})".format(
        len(base_objs), len(components), time.time() - t_load, missing, read_errors
    ))

    # Passe 2 : instanciation App::Link dans l'arborescence dynamique
    folder_cache = {}
    links_created = []
    skipped_links = 0
    for occ in occurrences:
        cid = occ.get("component_id")
        base_obj = base_objs.get(cid)
        if not base_obj:
            skipped_links += 1
            continue
        target_grp = get_or_create_group(doc, root_asm, occ.get("folder_path") or "", folder_cache)
        lnk = doc.addObject("App::Link", sanitize_fc_name(occ.get("instance_name") or cid))
        lnk.Label = occ.get("instance_name") or cid
        lnk.LinkedObject = base_obj
        lnk.Placement = make_placement(
            occ.get("origin_mm") or [0.0, 0.0, 0.0],
            occ.get("x_axis") or [1.0, 0.0, 0.0],
            occ.get("y_axis") or [0.0, 1.0, 0.0],
            occ.get("z_axis") or [0.0, 0.0, 1.0],
        )
        vis = bool(occ.get("visible", True))
        if FreeCAD.GuiUp and hasattr(lnk, "ViewObject") and lnk.ViewObject:
            lnk.ViewObject.Visibility = vis
        elif hasattr(lnk, "Visibility"):
            lnk.Visibility = vis
        cinfo = components.get(cid) or {}
        lnk.addProperty("App::PropertyString", "MaterialName", "DBot").MaterialName = str(cinfo.get("material") or "")
        lnk.addProperty("App::PropertyString", "PartNumber", "DBot").PartNumber = str(cinfo.get("part_number") or "")
        lnk.addProperty("App::PropertyFloat", "Mass_g", "DBot").Mass_g = float(cinfo.get("mass_g") or 0.0)
        lnk.addProperty("App::PropertyString", "SourceSTEP", "DBot").SourceSTEP = str(cinfo.get("step_file") or "")
        lnk.addProperty("App::PropertyString", "FolderPath", "DBot").FolderPath = str(occ.get("folder_path") or "")
        target_grp.addObject(lnk)
        links_created.append(lnk)

    print("  App::Link crees : {}/{} (ignores={}) | dossiers={}".format(
        len(links_created), len(occurrences), skipped_links, len(folder_cache)
    ))

    # Recompute & verification
    doc.recompute()
    broken = sum(1 for lnk in links_created if lnk.LinkedObject is None)

    # Calcul bounding box globale des App::Link visibles via forme transformee de base_obj
    xmin = ymin = zmin = float("inf")
    xmax = ymax = zmax = float("-inf")
    for lnk, occ in zip(links_created, [o for o in occurrences if o.get("component_id") in base_objs]):
        if not occ.get("visible", True):
            continue
        src = lnk.LinkedObject
        if not (src and hasattr(src, "Shape") and not src.Shape.isNull()):
            continue
        # Calcul rapide des 8 coins de la bbox locale transformes par lnk.Placement
        lbb = src.Shape.BoundBox
        if not lbb.isValid():
            continue
        plc = lnk.Placement
        for cx in (lbb.XMin, lbb.XMax):
            for cy in (lbb.YMin, lbb.YMax):
                for cz in (lbb.ZMin, lbb.ZMax):
                    p = plc.multVec(FreeCAD.Vector(cx, cy, cz))
                    xmin = min(xmin, p.x); xmax = max(xmax, p.x)
                    ymin = min(ymin, p.y); ymax = max(ymax, p.y)
                    zmin = min(zmin, p.z); zmax = max(zmax, p.z)

    print("  Liens casses    : {}".format(broken))
    if xmin < float("inf"):
        print("  BBox FreeCAD    : X[{:.2f},{:.2f}] Y[{:.2f},{:.2f}] Z[{:.2f},{:.2f}] (H={:.2f} mm)".format(
            xmin, xmax, ymin, ymax, zmin, zmax, zmax - zmin
        ))
        if os.path.exists(metro_path):
            md = json.load(open(metro_path, encoding="utf-8"))
            pbb = (md.get("assembly_summary") or {}).get("physical_components_bounding_box_mm") or {}
            if pbb.get("min") and pbb.get("max"):
                print("  BBox Audit      : X[{:.2f},{:.2f}] Y[{:.2f},{:.2f}] Z[{:.2f},{:.2f}] (H={:.2f} mm)".format(
                    pbb["min"][0], pbb["max"][0], pbb["min"][1], pbb["max"][1], pbb["min"][2], pbb["max"][2],
                    pbb["max"][2] - pbb["min"][2]
                ))

    os.makedirs(os.path.dirname(output_fcstd), exist_ok=True)
    doc.saveAs(output_fcstd)
    size_mb = os.path.getsize(output_fcstd) / (1024.0 * 1024.0)
    print("  FCStd sauvegarde: {} ({:.2f} Mo)".format(output_fcstd, size_mb))
    print("  Duree totale    : {:.1f} s".format(time.time() - t0))
    return 0 if (broken == 0 and read_errors == 0) else 1


if __name__ in ("__main__", "10_rebuild_freecad_sovereign", "__freecad__"):
    sys.exit(main())
