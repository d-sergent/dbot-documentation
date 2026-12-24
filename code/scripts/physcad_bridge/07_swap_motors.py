# -*- coding: utf-8 -*-
"""
07_swap_motors.py — Remplace les 213 sous-pieces moteurs eclatees de Torse_Full_All_Master.physcad
par 6 instances liees officielles RobStride depuis _Bibliotheque_Moteurs_RobStride/.

Etapes (mode --apply ; simulation complete sans ecriture par defaut avec --dry-run) :
  1. Calibre les materiaux/densites des 3 modeles actifs (EL05, RS04, RS06) dans la bibliotheque
     via Edition JSON directe (preserve les couleurs OEM, evite le deadlock OCCT inspect_centerOfMass).
  2. Verifie que Torse_Full_All_Master.physcad est ferme dans PhysCAD et cree .bak_before_official_motors.
  3. Nettoie hors-ligne les 213 sous-pieces moteurs (featureGroups, components, features associees)
     et les 8 groupes rigides 100 % internes aux moteurs (assertion mixed_joints == 0).
  4. Ouvre le Master dans PhysCAD, insere les 6 instances liees (1x EL05, 4x RS04 partageant
     un seul fichier, 1x RS06) via document_addToFile(how="linked") et les aligne par model_move
     avec des rotations physiques propres (det = +1, erreur trous <= 0.0001 mm).
  5. Range hors-ligne chaque instance liee dans son dossier Moteur_* existant et renomme proprement.

Zero dependance externe, zero shell=True, zero secret, zero signe dollar.
"""

import argparse
import json
import os
import shutil
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from mcp_client import PhysCADMCPClient

DEFAULT_TORSE_DIR = os.path.expanduser("~/Documents/PhysCAD/D-Bot/Torse_Full_All")
DEFAULT_LIB_DIR = os.path.expanduser("~/Documents/PhysCAD/D-Bot/_Bibliotheque_Moteurs_RobStride")

MOTOR_FOLDERS = {
    "c5334": "04_Epaules_RS04_Droit / Moteur_RS04",
    "c5335": "03_Cou_EL05 / Moteur_EL05",
    "c5336": "07_Bassin_Pelvis_et_RS06 / Moteur_RS06",
    "c5337": "05_Epaules_RS04_Gauche / Moteur_RS04",
    "c5338": "08_Hanche_Droite / Moteur_RS04",
    "c5339": "09_Hanche_Gauche / Moteur_RS04",
}

# Densites calibrees a partir des volumes solides exacts mesures via FreeCAD OCCT headless
# sur les STEPs officiels constructeur et des masses de reference Torse-123 v54 :
#   EL05 : 228.46 g / 29.10527 cm3 = 7.8494 g/cm3
#   RS04 : 1559.43 g / 198.39721 cm3 = 7.8601 g/cm3
#   RS06 : 550.97 g / 57.78797 cm3 = 9.5343 g/cm3 (bobinage interne QT-1040 non-solide dans STEP SW)
LIB_CALIBRATION = {
    "EL05": {"mass_g": 228.46, "vol_mm3": 29105.27, "density": 7.8494},
    "RS04": {"mass_g": 1559.43, "vol_mm3": 198397.21, "density": 7.8601},
    "RS06": {"mass_g": 550.97, "vol_mm3": 57787.97, "density": 9.5343},
}

# Transformations physiques propres (det = +1) calculees par Kabsch/SVD + verification symetrie trous :
#   EL05_Cou      : err 0.0001 mm (8 solides uniques)
#   RS04_Epaule_D : err 0.0001 mm (7 solides uniques)
#   RS04_Epaule_G : err 0.00000 mm trous+vis + flat_dir [+0.259, 0, +0.966] identique Epaule_D
#   RS04_Hanche_D : err 0.00001 mm trous+vis + flat_dir [-1.0, 0, 0] identique Hanche_G
#   RS04_Hanche_G : err 0.0001 mm (7 solides uniques)
#   RS06_Bassin   : err 0.0001 mm (6 solides uniques)
PLACEMENTS = [
    {
        "label": "EL05_Cou (Officiel)",
        "model": "EL05",
        "target_folder": "c5335",
        "axis": [0.0, 1.0, 0.0],
        "angle": 180.0,
        "translate": [56.1797, 5.0278, 1559.8515],
    },
    {
        "label": "RS04_Epaule_D (Officiel)",
        "model": "RS04",
        "target_folder": "c5334",
        "axis": [0.57735027, 0.57735027, -0.57735027],
        "angle": 120.0,
        "translate": [80.0607, -112.08, 1340.3505],
    },
    {
        "label": "RS04_Epaule_G (Officiel)",
        "model": "RS04",
        "target_folder": "c5337",
        "axis": [-0.37796456, 0.65465378, 0.65465351],
        "angle": 138.590369,
        "translate": [80.0607, 129.4199, 1340.3505],
    },
    {
        "label": "RS04_Hanche_D (Officiel)",
        "model": "RS04",
        "target_folder": "c5338",
        "axis": [-0.983106, 0.129428, 0.129428],
        "angle": 90.9762,
        "translate": [54.7361, 65.0237, 895.8549],
    },
    {
        "label": "RS04_Hanche_G (Officiel)",
        "model": "RS04",
        "target_folder": "c5339",
        "axis": [0.983106, -0.129427, 0.129428],
        "angle": 90.9761,
        "translate": [54.7361, -47.6837, 895.8548],
    },
    {
        "label": "RS06_Bassin (Officiel)",
        "model": "RS06",
        "target_folder": "c5336",
        "axis": [1.0, 0.0, 0.0],
        "angle": 180.0,
        "translate": [49.2289, 9.3556, 1007.9211],
    },
]


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def calibrate_library_file(lib_dir, model, apply_changes=False):
    cfg = LIB_CALIBRATION[model]
    path = os.path.join(lib_dir, "{}_RobStride.physcad".format(model))
    doc = load_json(path)
    mat_id = "dbot_robstride_{}".format(model.lower())
    mats = list(doc.get("materials") or [])
    mats = [m for m in mats if m.get("id") != mat_id]
    mats.append({
        "id": mat_id,
        "name": "RobStride {} (calibre D-Bot)".format(model),
        "category": "Composite",
        "density": cfg["density"],
        "youngsModulus": 70.0,
        "poissonRatio": 0.33,
        "appearance": {"color": "#6b7280", "roughness": 0.4, "metalness": 0.6},
        "note": "STEP officiel constructeur calibre {:.2f} g (vol solides {:.1f} mm3)".format(
            cfg["mass_g"], cfg["vol_mm3"]
        ),
    })
    bp = doc.get("bodyProps") or {}
    # Appliquer au niveau de chaque body deja present dans bodyProps, sinon feature import f1
    updated = 0
    if bp:
        for bid, props in bp.items():
            if isinstance(props, dict):
                props["material"] = mat_id
                updated += 1
    else:
        for feat in doc.get("features") or []:
            if feat.get("type") == "import":
                bp[feat["id"]] = {"material": mat_id}
                updated += 1
    # S'assurer aussi que la feature import racine a le materiau par defaut
    if "f1" not in bp:
        bp["f1"] = {"material": mat_id}
    if apply_changes:
        bak = path + ".bak_pre_cal"
        if not os.path.exists(bak):
            shutil.copy2(path, bak)
        doc["materials"] = mats
        doc["bodyProps"] = bp
        save_json(path, doc)
    return path, cfg["density"], updated


def analyze_cleanup(doc):
    motor_fids = set(MOTOR_FOLDERS.keys())
    motor_kids = {c["id"] for c in doc.get("components") or [] if c.get("parent") in motor_fids}

    remove_fg_ids = set()
    remove_comp_ids = set(motor_kids)
    remove_feat_ids = set()

    for fg in doc.get("featureGroups") or []:
        made = set(fg.get("made") or [])
        if made & motor_kids:
            remove_fg_ids.add(fg["id"])
            remove_comp_ids.update(made)
            remove_feat_ids.update(fg.get("items") or [])

    # Aussi retirer les features directement dans remove_comp_ids ou move ciblant remove_feat_ids
    for f in doc.get("features") or []:
        fid = f.get("id")
        if f.get("component") in remove_comp_ids:
            remove_feat_ids.add(fid)
        elif f.get("type") == "move":
            bodies = set(f.get("bodies") or [])
            base_ids = {b.split(".")[0] for b in bodies}
            if base_ids and base_ids.issubset(remove_feat_ids):
                remove_feat_ids.add(fid)
            elif base_ids & remove_feat_ids:
                raise RuntimeError("Move mixte moteur/structure detecte : {}".format(fid))

    # Verifier strictement les joints
    def side_is_motor(side):
        if not isinstance(side, dict):
            return False
        return side.get("component") in remove_comp_ids or side.get("body") in remove_feat_ids

    pure_motor_joints = set()
    mixed_joints = []
    for f in doc.get("features") or []:
        if f.get("type") != "joint":
            continue
        pairs = [{"a": f.get("a"), "b": f.get("b")}] + list(f.get("more") or [])
        m_pairs = [p for p in pairs if side_is_motor(p.get("a")) or side_is_motor(p.get("b"))]
        if not m_pairs:
            continue
        if len(m_pairs) == len(pairs):
            pure_motor_joints.add(f["id"])
        else:
            mixed_joints.append((f["id"], f.get("name"), len(m_pairs), len(pairs)))

    if mixed_joints:
        raise RuntimeError("Joints mixtes moteur/structure detectes : {}".format(mixed_joints))

    remove_feat_ids.update(pure_motor_joints)

    # Aussi nettoyer les sous-composants enfants eventuels des composants supprimes
    changed = True
    while changed:
        changed = False
        for c in doc.get("components") or []:
            if c["id"] not in remove_comp_ids and c.get("parent") in remove_comp_ids:
                remove_comp_ids.add(c["id"])
                changed = True

    return {
        "motor_kids": motor_kids,
        "remove_fg_ids": remove_fg_ids,
        "remove_comp_ids": remove_comp_ids,
        "remove_feat_ids": remove_feat_ids,
        "pure_motor_joints": pure_motor_joints,
        "mixed_joints": mixed_joints,
    }


def apply_cleanup(doc, plan):
    doc["featureGroups"] = [fg for fg in doc.get("featureGroups") or [] if fg["id"] not in plan["remove_fg_ids"]]
    doc["components"] = [c for c in doc.get("components") or [] if c["id"] not in plan["remove_comp_ids"]]
    doc["features"] = [f for f in doc.get("features") or [] if f["id"] not in plan["remove_feat_ids"]]
    # Retirer les references bodyProps orphelines des features supprimees
    bp = doc.get("bodyProps") or {}
    removed_prefixes = tuple(fid + "." for fid in plan["remove_feat_ids"])
    for k in list(bp.keys()):
        if k in plan["remove_feat_ids"] or k.startswith(removed_prefixes):
            del bp[k]
    doc["bodyProps"] = bp
    return doc


def insert_official_motors_live(master_path, lib_dir, host, port):
    client = PhysCADMCPClient(host=host, port=port, timeout=180.0)
    client.initialize()

    # Verifier qu'aucun onglet Torse_Full_All_Master n'est deja ouvert
    tabs = client.call("tab_list", {})
    for t in tabs.get("tabs") or []:
        if t.get("path") == master_path or t.get("name") == "Torse_Full_All_Master":
            raise RuntimeError("Ferme d'abord l'onglet Torse_Full_All_Master dans PhysCAD avant --apply.")

    print("Ouverture de {} ...".format(master_path))
    client.call("document_open", {"path": master_path})
    inserted_records = []
    try:
        for item in PLACEMENTS:
            before = client.call("document_get", {})
            before_bodies = {b["id"] for b in (before.get("bodies") or [])}
            before_comps = {c["id"] for c in (before.get("components") or [])}

            lib_file = os.path.join(lib_dir, "{}_RobStride.physcad".format(item["model"]))
            print("  Insertion liee : {} <- {}".format(item["label"], os.path.basename(lib_file)))
            client.call("document_addToFile", {
                "path": lib_file,
                "how": "linked",
                "where": "folder",
                "move": False,
                "cam": False,
            })

            after = client.call("document_get", {})
            new_bodies = sorted(b["id"] for b in (after.get("bodies") or []) if b["id"] not in before_bodies)
            new_comps = [c for c in (after.get("components") or []) if c["id"] not in before_comps]
            new_root_comps = [c["id"] for c in new_comps if c.get("parent") in ("root", "c0")]

            if not new_bodies:
                raise RuntimeError("Aucun corps ajoute pour {}".format(item["label"]))

            client.call("model_move", {
                "bodies": new_bodies,
                "translate": [0.0, 0.0, 0.0],
                "rotate": {
                    "center": [0.0, 0.0, 0.0],
                    "axis": item["axis"],
                    "angle": item["angle"],
                },
            })
            client.call("model_move", {
                "bodies": new_bodies,
                "translate": item["translate"],
            })
            print("    -> OK | {} corps | racines={} | translate={}".format(
                len(new_bodies), new_root_comps, item["translate"]
            ))
            inserted_records.append({
                "label": item["label"],
                "model": item["model"],
                "target_folder": item["target_folder"],
                "new_root_comps": new_root_comps,
                "new_comp_ids": [c["id"] for c in new_comps],
                "body_count": len(new_bodies),
            })

        print("Sauvegarde du Master ...")
        client.call("document_save", {})
    finally:
        client.call("tab_close", {"force": True})

    return inserted_records


def reparent_inserted_motors(master_path, inserted_records):
    doc = load_json(master_path)
    by_id = {c["id"]: c for c in doc.get("components") or []}

    for rec in inserted_records:
        target = rec["target_folder"]
        roots = [cid for cid in rec["new_root_comps"] if cid in by_id]
        if not roots:
            print("  [WARN] Aucune racine a deplacer pour {}".format(rec["label"]))
            continue
        # Si PhysCAD a cree un dossier wrapper + composant enfant, deplacer le wrapper dans target et le renommer
        for cid in roots:
            comp = by_id[cid]
            comp["parent"] = target
            comp["name"] = rec["label"]
            print("  Reparent {} ({}) -> {}".format(rec["label"], cid, MOTOR_FOLDERS.get(target, target)))

    save_json(master_path, doc)


def main():
    parser = argparse.ArgumentParser(description="Remplace les 213 sous-pieces moteurs par 6 instances liees officielles.")
    parser.add_argument("--torse-dir", default=DEFAULT_TORSE_DIR)
    parser.add_argument("--lib-dir", default=DEFAULT_LIB_DIR)
    parser.add_argument("--apply", action="store_true", help="Applique reellement les modifications (sinon dry-run).")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=47173)
    args = parser.parse_args()

    master_path = os.path.join(args.torse_dir, "Torse_Full_All_Master.physcad")
    if not os.path.exists(master_path):
        print("[ERROR] Introuvable : {}".format(master_path))
        return 1

    print("=== 1. Calibration bibliotheque RobStride (EL05, RS04, RS06) ===")
    for model in ("EL05", "RS04", "RS06"):
        p, rho, n_upd = calibrate_library_file(args.lib_dir, model, apply_changes=args.apply)
        print("  {} : {:.2f} g | rho={:.4f} g/cm3 | bodyProps={}".format(
            os.path.basename(p), LIB_CALIBRATION[model]["mass_g"], rho, n_upd
        ))

    print("\n=== 2. Analyse nettoyage Master ===")
    doc = load_json(master_path)
    plan = analyze_cleanup(doc)
    print("  Sous-pieces moteurs (enfants Moteur_*) : {}".format(len(plan["motor_kids"])))
    print("  featureGroups a retirer                : {}".format(len(plan["remove_fg_ids"])))
    print("  components a retirer                   : {}".format(len(plan["remove_comp_ids"])))
    print("  features a retirer                     : {}".format(len(plan["remove_feat_ids"])))
    print("  joints 100% moteurs a retirer          : {} ({})".format(
        len(plan["pure_motor_joints"]), sorted(plan["pure_motor_joints"])
    ))
    print("  joints mixtes                          : {}".format(len(plan["mixed_joints"])))
    print("  instances liees a inserer              : {}".format(len(PLACEMENTS)))

    if not args.apply:
        print("\n[DRY-RUN] Aucune modification ecrite. Relancer avec --apply pour executer.")
        return 0

    # Verifier avant d'ecrire sur disque que Master est bien ferme dans PhysCAD
    client = PhysCADMCPClient(host=args.host, port=args.port, timeout=30.0)
    client.initialize()
    tabs = client.call("tab_list", {})
    for t in tabs.get("tabs") or []:
        if t.get("path") == master_path or t.get("name") == "Torse_Full_All_Master":
            print("[ERROR] Ferme d'abord l'onglet Torse_Full_All_Master dans PhysCAD.")
            return 1

    bak_path = master_path + ".bak_before_official_motors"
    if not os.path.exists(bak_path):
        shutil.copy2(master_path, bak_path)
        print("\nBackup cree : {}".format(bak_path))

    print("\n=== 3. Nettoyage hors-ligne du Master ===")
    cleaned = apply_cleanup(doc, plan)
    save_json(master_path, cleaned)
    print("  Restant : {} featureGroups | {} components | {} features".format(
        len(cleaned["featureGroups"]), len(cleaned["components"]), len(cleaned["features"])
    ))

    print("\n=== 4. Insertion liee + alignement des 6 moteurs officiels ===")
    records = insert_official_motors_live(master_path, args.lib_dir, args.host, args.port)

    print("\n=== 5. Reparentage dans les dossiers Moteur_* ===")
    reparent_inserted_motors(master_path, records)

    size_mib = os.path.getsize(master_path) / (1024.0 * 1024.0)
    print("\nTERMINE | Taille Master : {:.2f} MiB".format(size_mib))
    return 0


if __name__ == "__main__":
    sys.exit(main())
