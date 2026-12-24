# -*- coding: utf-8 -*-
"""
04_organize_browser.py — Organise les composants d'un assemblage maitre PhysCAD en dossiers intelligents.

Modifie uniquement l'arbre de dossiers du navigateur droit (champ 'folder': true et 'parent'
dans doc['components']). Ne modifie ni les geometries, ni les liens externes, ni les masses,
ni les matrices 3D, ni les joints / RigidGroups.

Usage :
  Dry-run (lecture seule) :
    python3.11 04_organize_browser.py --dir ~/Documents/PhysCAD/D-Bot/Torse_Full_All --dry-run
  Application (fermer d'abord le fichier dans PhysCAD !) :
    python3.11 04_organize_browser.py --dir ~/Documents/PhysCAD/D-Bot/Torse_Full_All --apply-json

Zero dependance externe, zero shell=True, zero secret, zero signe dollar.
"""

import argparse
import json
import math
import os
import re
import shutil
import sys
from collections import Counter, defaultdict

FASTENER_KEYWORDS = (
    "vis ",
    "vis_",
    "rondelle",
    "ecrou",
    "écrou",
    "goupille",
    "insert",
    "luosi",
    "91290",
    "92290",
    "91292",
    "92125",
    "92855",
    "91812",
    "93475",
    "90631",
    "90128",
    "90348",
    "91585",
    "1_2_05_025121",
    "1_2_05_020108",
    "1_2_05_020068",
)

PROXIMITY_MAX_MM = 65.0

FOLDER_ORDER = [
    "01_Carenages_et_Plastron",
    "02_Structure_Torse_et_Cou",
    "03_Cou_EL05",
    "04_Epaules_RS04_Droit",
    "05_Epaules_RS04_Gauche",
    "06_Waist_et_Butees",
    "07_Bassin_Pelvis_et_RS06",
    "08_Hanche_Droite",
    "09_Hanche_Gauche",
    "10_Batteries_Paniers_Capots",
    "11_Electronique_et_Supports",
    "99_Visserie_Non_Rattachee",
]


def is_fastener_name(name):
    low = str(name or "").lower()
    if "insert hanche" in low:
        return False
    return any(kw in low for kw in FASTENER_KEYWORDS)


def classify_fastener_subfamily(name):
    low = str(name or "").lower()
    if "rondelle" in low or "ecrou" in low or "écrou" in low or "91812" in low or "93475" in low or "90631" in low:
        return "Rondelles_et_Ecrous"
    if "goupille" in low or "insert" in low or "91585" in low:
        return "Goupilles_et_Inserts"
    if "m3" in low:
        return "M3"
    if "m4" in low:
        return "M4"
    if "m5" in low:
        return "M5"
    return "Autres"


def classify_top_folder(occ):
    """Classe une occurrence (hors attachement intelligent des vis Root) dans son dossier cible."""
    pp = str(occ.get("parent_path") or "Root")
    nm = str(occ.get("instance_name") or "")
    low = nm.lower()
    pp_low = pp.lower()

    # 1. Sous-ensembles explicites issus de la hierarchie Fusion 360
    if pp_low.startswith("el05:"):
        return "03_Cou_EL05"
    if pp_low.startswith("rs04 droit(symétrie miroir):") or pp_low.startswith("rs04 droit(symetrie miroir):"):
        return "05_Epaules_RS04_Gauche"
    if pp_low.startswith("rs04 droit:"):
        return "04_Epaules_RS04_Droit"
    if pp_low.startswith("ensemble hanche(symétrie miroir):") or pp_low.startswith("ensemble hanche(symetrie miroir):"):
        return "09_Hanche_Gauche"
    if pp_low.startswith("ensemble hanche:"):
        return "08_Hanche_Droite"
    if pp_low.startswith("ensemble_waist_mobile:"):
        return "06_Waist_et_Butees"
    if pp_low.startswith("bassin_pelvis"):
        if "chassis_structurel_bassin_last" in low:
            return "01_Carenages_et_Plastron"
        return "07_Bassin_Pelvis_et_RS06"
    if pp_low.startswith("panier_batterie_coulissant:") or pp_low.startswith("capot_verrouillage_batterie:"):
        return "10_Batteries_Paniers_Capots"
    if pp_low.startswith("maquette_implantation_interne") or pp_low.startswith("supports_et_platines_internes"):
        return "11_Electronique_et_Supports"

    # 2. Pieces situees a la racine Fusion (Root)
    if any(k in low for k in ("plastron_ventral_torse", "carenage_pectoral", "carenage_dorsal", "chassis_structurel_bassin")):
        return "01_Carenages_et_Plastron"
    if any(k in low for k in ("panier_batterie", "capot_droit", "capot_gauche", "support batterie", "fixation batterie")):
        return "10_Batteries_Paniers_Capots"
    if any(k in low for k in ("butee", "butée", "waist_plate", "wst-07")):
        return "06_Waist_et_Butees"
    if any(k in low for k in ("rb8016", "hanche", "pelvis", "rs06")):
        return "07_Bassin_Pelvis_et_RS06"
    if any(k in low for k in (
        "jetson", "spresense", "teensy", "busbar", "rsd60", "rsd30", "sunon",
        "waveshare", "bmi270", "d4184", "rx24", "secu_pcb", "porte_fusible",
        "module_tvs", "bloc_4x_mini", "keepouts", "c-3-1618389", "platine_",
        "support_abdomen", "support_bassin", "support_sommet", "support_jetson",
        "support_rsd", "pont_pectoral", "visserie_electronique",
    )):
        return "11_Electronique_et_Supports"
    if any(k in low for k in (
        "colonne vert", "plaque_de_cou", "cou - tube", "bride epaule",
        "semelle", "equerre", "tube transverse epaules", "corniere",
    )):
        return "02_Structure_Torse_et_Cou"

    return None


def dist3(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def build_folder_plan(manifest):
    """Retourne un dict {full_path: (top_folder, subfolder_or_None)} pour chaque occurrence."""
    occs = manifest.get("occurrences") or []
    occ_by_fp = {o["full_path"]: o for o in occs}
    plan = {}

    # Passe 1 : classer toutes les pieces non-visserie + les vis deja dans un sous-ensemble
    non_fast_anchors = []  # (folder, ref_point_mm)
    root_fasteners = []

    for o in occs:
        fp = o["full_path"]
        nm = o.get("instance_name", "")
        is_fast = is_fastener_name(nm)
        pp = str(o.get("parent_path") or "Root")
        if pp == "Root" and is_fast:
            root_fasteners.append(o)
            continue
        folder = classify_top_folder(o) or "02_Structure_Torse_et_Cou"
        sub = "Visserie" if is_fast else None
        plan[fp] = (folder, sub)
        if not is_fast:
            pt = o.get("world_com_mm") or o.get("world_origin_mm")
            if isinstance(pt, list) and len(pt) == 3:
                non_fast_anchors.append((folder, pt))

    # Indexer les joints et rigid_groups pour rattacher les vis Root intelligemment
    joint_partners = defaultdict(list)
    for j in manifest.get("joints") or []:
        a, b = j.get("occ_one"), j.get("occ_two")
        if a and b:
            joint_partners[a].append(b)
            joint_partners[b].append(a)

    rg_folders = []
    for rg in manifest.get("rigid_groups") or []:
        occ_list = rg.get("occurrences") or []
        cnt = Counter()
        for fp in occ_list:
            if fp in plan and plan[fp][1] is None:
                cnt[plan[fp][0]] += 1
        if cnt:
            rg_folders.append((set(occ_list), cnt.most_common(1)[0][0]))

    # Extraire la bbox monde de la ceinture (Plastron_Ventral_Torse) pour rattacher sa visserie perimetrique
    ceinture_boxes = []
    comps_meta = manifest.get("components") or {}
    for o in occs:
        cid = o.get("component_id")
        cinfo = comps_meta.get(cid, {})
        for b in cinfo.get("local_bodies") or []:
            if "ceinture" in str(b.get("name") or "").lower() and b.get("bbox_mm"):
                bb = b["bbox_mm"]
                org_pt = o.get("world_origin_mm") or [0.0, 0.0, 0.0]
                ceinture_boxes.append((
                    [float(bb["min"][i]) + float(org_pt[i]) for i in range(3)],
                    [float(bb["max"][i]) + float(org_pt[i]) for i in range(3)],
                    plan.get(o["full_path"], ("01_Carenages_et_Plastron", None))[0],
                ))

    def match_ceinture_folder(pt):
        if not isinstance(pt, list) or len(pt) != 3:
            return None
        for bmin, bmax, target_folder in ceinture_boxes:
            if (bmin[0] - 8.0 <= pt[0] <= bmax[0] + 8.0
                    and bmin[1] - 8.0 <= pt[1] <= bmax[1] + 8.0
                    and bmin[2] - 15.0 <= pt[2] <= bmax[2] + 8.0):
                return target_folder
        return None

    # Passe 2 : rattacher les visserie Root (1. joint -> 2. rigid_group -> 3. proximite <= 65 mm -> 4. ceinture -> 5. 99_Visserie)
    for o in root_fasteners:
        fp = o["full_path"]
        nm = o.get("instance_name", "")
        assigned = None

        # Regle speciale pour les vis/rondelles nommees explicitement
        low = nm.lower()
        if "butee" in low or "butée" in low:
            assigned = "06_Waist_et_Butees"

        if assigned is None:
            pt = o.get("world_com_mm") or o.get("world_origin_mm")
            assigned = match_ceinture_folder(pt)

        if assigned is None:
            for partner in joint_partners.get(fp, ()):
                if partner in plan and plan[partner][1] is None:
                    assigned = plan[partner][0]
                    break

        if assigned is None:
            for members, maj_folder in rg_folders:
                if fp in members:
                    assigned = maj_folder
                    break

        if assigned is None:
            pt = o.get("world_com_mm") or o.get("world_origin_mm")
            if isinstance(pt, list) and len(pt) == 3 and non_fast_anchors:
                best_d, best_f = min((dist3(pt, apt), af) for af, apt in non_fast_anchors)
                if best_d <= PROXIMITY_MAX_MM:
                    assigned = best_f

        if assigned is not None:
            plan[fp] = (assigned, "Visserie")
        else:
            plan[fp] = ("99_Visserie_Non_Rattachee", classify_fastener_subfamily(nm))

    return plan


def next_comp_id_counter(doc):
    max_num = int(doc.get("nextId") or 0)
    for c in doc.get("components") or []:
        cid = str(c.get("id") or "")
        m = re.fullmatch(r"c(\d+)", cid)
        if m:
            max_num = max(max_num, int(m.group(1)) + 1)
    return max_num


def find_orphaned_empty_components(doc):
    """Detecte les coquilles de composants vides (0 enfant, 0 feature, 0 bodyProp)."""
    comps = doc.get("components") or []
    children_count = Counter(c.get("parent") for c in comps if c.get("parent"))
    used_by_features = {ft.get("component") for ft in (doc.get("features") or []) if ft.get("component")}
    used_by_fgs = {fg.get("component") for fg in (doc.get("featureGroups") or []) if isinstance(fg, dict) and fg.get("component")}
    # Ne jamais supprimer 'root', 'c0', ni un dossier
    orphans = []
    for c in comps:
        cid = c.get("id")
        if cid in ("root", "c0") or c.get("folder"):
            continue
        if children_count.get(cid, 0) == 0 and cid not in used_by_features and cid not in used_by_fgs:
            orphans.append(cid)
    return orphans


def apply_plan_to_doc(doc, state, plan, remove_orphans=True):
    """Applique le plan de dossiers directement au dict JSON PhysCAD (en memoire)."""
    comps = doc.get("components") or []
    comp_by_id = {c["id"]: c for c in comps if c.get("id")}
    # Retirer les anciens dossiers crees precedemment (idempotence) si vides
    existing_folders = {
        (c.get("parent"), c.get("name")): c["id"]
        for c in comps
        if c.get("folder")
    }
    nid = next_comp_id_counter(doc)

    def ensure_folder(name, parent_id):
        nonlocal nid
        key = (parent_id, name)
        if key in existing_folders:
            return existing_folders[key]
        fid = "c{}".format(nid)
        nid += 1
        entry = {
            "id": fid,
            "name": name,
            "parent": parent_id,
            "visible": True,
            "folder": True,
        }
        comps.append(entry)
        comp_by_id[fid] = entry
        existing_folders[key] = fid
        return fid

    # Creer les dossiers racine dans l'ordre logique
    needed_tops = {t for t, _ in plan.values()}
    top_ids = {}
    for fname in FOLDER_ORDER:
        if fname in needed_tops:
            top_ids[fname] = ensure_folder(fname, "root")
    for fname in sorted(needed_tops - set(FOLDER_ORDER)):
        top_ids[fname] = ensure_folder(fname, "root")

    # Ranger chaque composant lie racine dans son dossier/sous-dossier
    moved = 0
    missing = 0
    occs_state = state.get("occurrences") or {}
    for fp, (top_name, sub_name) in plan.items():
        ost = occs_state.get(fp)
        if not ost:
            missing += 1
            continue
        cids = ost.get("comps") or []
        top_comp_id = None
        for cid in cids:
            cobj = comp_by_id.get(cid)
            if cobj and cobj.get("parent") in ("root", None) or (cobj and comp_by_id.get(cobj.get("parent"), {}).get("folder")):
                top_comp_id = cid
                break
        if top_comp_id is None and cids:
            top_comp_id = cids[0]
        if top_comp_id not in comp_by_id:
            missing += 1
            continue
        target_parent = top_ids[top_name]
        if sub_name:
            target_parent = ensure_folder(sub_name, target_parent)
        comp_by_id[top_comp_id]["parent"] = target_parent
        moved += 1

    removed_orphans = []
    if remove_orphans:
        orphans = set(find_orphaned_empty_components(doc))
        if orphans:
            doc["components"] = [c for c in comps if c.get("id") not in orphans]
            removed_orphans = sorted(orphans)
    else:
        doc["components"] = comps

    doc["nextId"] = max(int(doc.get("nextId") or 0), nid)
    return {"moved": moved, "missing": missing, "folders": len(existing_folders), "removed_orphans": removed_orphans}


def print_plan_summary(plan):
    top_counts = Counter()
    sub_counts = defaultdict(Counter)
    for top, sub in plan.values():
        top_counts[top] += 1
        sub_counts[top][sub or "(pieces)"] += 1
    print("=== PLAN D'ARBORESCENCE ({} occurrences) ===".format(len(plan)))
    for fname in FOLDER_ORDER:
        if fname not in top_counts:
            continue
        print("  {:<30} : {:3d}".format(fname, top_counts[fname]))
        for sname, scnt in sorted(sub_counts[fname].items()):
            if sname != "(pieces)":
                print("    └─ {:<25} : {:3d}".format(sname, scnt))
            else:
                print("    └─ {:<25} : {:3d}".format("(pieces principales)", scnt))


def main():
    parser = argparse.ArgumentParser(description="Organise un .physcad maitre en dossiers intelligents.")
    parser.add_argument("--dir", required=True, help="Dossier d'export (ex. ~/Documents/PhysCAD/D-Bot/Torse_Full_All)")
    parser.add_argument("--master", default=None, help="Chemin explicite vers le _Master.physcad")
    parser.add_argument("--dry-run", action="store_true", help="Affiche le plan sans rien modifier")
    parser.add_argument("--apply-json", action="store_true", help="Applique au JSON sauvegarde (backup .bak cree)")
    parser.add_argument("--keep-orphans", action="store_true", help="Conserve les coquilles de composants vides")
    args = parser.parse_args()

    out_dir = os.path.expanduser(args.dir)
    manifest_path = os.path.join(out_dir, "manifest_fusion.json")
    state_path = os.path.join(out_dir, "bridge_state.json")

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    with open(state_path, "r", encoding="utf-8") as f:
        state = json.load(f)

    master_path = args.master or state.get("master_path") or os.path.join(
        out_dir, "{}_Master.physcad".format(manifest["metadata"]["slice_name"])
    )

    plan = build_folder_plan(manifest)
    print_plan_summary(plan)

    if args.dry_run or not args.apply_json:
        if not args.apply_json:
            print("\nMode lecture seule. Relance avec --apply-json (fichier ferme dans PhysCAD) pour appliquer.")
        return 0

    if not os.path.exists(master_path):
        print("ERREUR : master introuvable : {}".format(master_path))
        return 1

    bak_path = master_path + ".bak"
    shutil.copy2(master_path, bak_path)
    print("\nBackup cree : {}".format(bak_path))

    with open(master_path, "r", encoding="utf-8") as f:
        doc = json.load(f)

    stats = apply_plan_to_doc(doc, state, plan, remove_orphans=not args.keep_orphans)
    with open(master_path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))

    mib = os.path.getsize(master_path) / (1024.0 * 1024.0)
    print("Applique : {}".format(json.dumps(stats, ensure_ascii=False)))
    print("Fichier ecrit : {} ({:.2f} MiB)".format(master_path, mib))
    return 0


if __name__ == "__main__":
    sys.exit(main())
