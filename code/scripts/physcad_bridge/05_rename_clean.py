# -*- coding: utf-8 -*-
"""
05_rename_clean.py — Proposition A : renommage lisible sans _8hex et repli des sous-pieces moteurs.

Modifie uniquement les libelles d'affichage ('name') et le regroupement en sous-dossiers
('Moteur_EL05', 'Moteur_RS04', 'Moteur_RS06') dans doc['components'].
Les noms de fichiers sur disque (.physcad / .step), liens, matrices 3D, masses et RigidGroups
restent strictement inchanges.

Usage :
  Dry-run (lecture seule) :
    python3.11 05_rename_clean.py --dir ~/Documents/PhysCAD/D-Bot/Torse_Full_All --dry-run
  Application (fermer d'abord le fichier dans PhysCAD !) :
    python3.11 05_rename_clean.py --dir ~/Documents/PhysCAD/D-Bot/Torse_Full_All --apply-json

Zero dependance externe, zero shell=True, zero secret, zero signe dollar.
"""

import argparse
import json
import os
import re
import shutil
import sys
from collections import Counter


def clean_display_name(raw_name):
    """Restaure un nom lisible en abregeant (Symetrie miroir) en (Miroir) sans toucher aux refs."""
    name = str(raw_name or "").strip()
    if not name:
        return "Composant"
    # Retirer les suffixes chinois/export STEP tres longs sur les moteurs RobStride
    name = re.sub(r"\^FL82BLW33[^\s]*\.STEP", "", name, flags=re.IGNORECASE)
    # Abreger (Symetrie miroir) -> (Miroir)
    name = re.sub(r"\(\s*Sym[eé]trie\s+miroir\s*\)", " (Miroir)", name, flags=re.IGNORECASE)
    # Compactage propre des espaces
    name = re.sub(r"\s{2,}", " ", name).strip()
    name = name.replace("(Miroir) (Miroir)", "(Miroir x2)")
    return name


def motor_subfolder_name(occ):
    """Retourne ('Moteur_EL05'|'Moteur_RS04'|'Moteur_RS06') si l'occurrence est une sous-piece moteur."""
    pp = str(occ.get("parent_path") or "").lower()
    if pp.startswith("el05:"):
        return "Moteur_EL05"
    if pp.startswith("rs04 droit"):
        return "Moteur_RS04"
    if pp.startswith("ensemble hanche") and "rs04" in pp:
        return "Moteur_RS04"
    if "rs06" in pp:
        return "Moteur_RS06"
    return None


def next_comp_id_counter(doc):
    max_num = int(doc.get("nextId") or 0)
    for c in doc.get("components") or []:
        m = re.fullmatch(r"c(\d+)", str(c.get("id") or ""))
        if m:
            max_num = max(max_num, int(m.group(1)) + 1)
    return max_num


def apply_rename_and_fold_motors(doc, manifest, state):
    """Renomme les composants lies et replie les sous-pieces moteurs dans Moteur_*."""
    comps = doc.get("components") or []
    comp_by_id = {c["id"]: c for c in comps if c.get("id")}
    comps_meta = manifest.get("components") or {}
    occs_state = state.get("occurrences") or {}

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

    def find_top_folder_id(comp_id):
        cur = comp_by_id.get(comp_id)
        seen = set()
        top_folder = None
        while cur is not None:
            cid = cur.get("id")
            if cid in seen:
                break
            seen.add(cid)
            pid = cur.get("parent")
            if pid == "root" or pid is None:
                if cur.get("folder"):
                    top_folder = cid
                break
            parent = comp_by_id.get(pid)
            if parent and parent.get("folder"):
                top_folder = pid
            cur = parent
        return top_folder

    renamed = 0
    folded = 0
    folded_counts = Counter()
    sample_renames = []

    for o in manifest.get("occurrences") or []:
        fp = o["full_path"]
        cid_key = o.get("component_id")
        cinfo = comps_meta.get(cid_key, {})
        raw_name = cinfo.get("component_name") or o.get("instance_name") or cid_key
        new_name = clean_display_name(raw_name)

        ost = occs_state.get(fp)
        if not ost:
            continue
        cids = ost.get("comps") or []
        target_cid = None
        for x in cids:
            obj = comp_by_id.get(x)
            if obj and obj.get("name") != "Component 1":
                target_cid = x
                break
        if target_cid is None and cids:
            target_cid = cids[0]
        obj = comp_by_id.get(target_cid)
        if not obj:
            continue

        old_name = str(obj.get("name") or "")
        if old_name != new_name:
            if len(sample_renames) < 12:
                sample_renames.append((old_name, new_name))
            obj["name"] = new_name
            renamed += 1

        msub = motor_subfolder_name(o)
        if msub:
            top_fid = find_top_folder_id(target_cid)
            if top_fid:
                mfid = ensure_folder(msub, top_fid)
                if obj.get("parent") != mfid:
                    obj["parent"] = mfid
                    folded += 1
                    folded_counts[(comp_by_id[top_fid]["name"], msub)] += 1

    # Supprimer d'eventuels sous-dossiers devenus vides (ex. Visserie vide apres repli moteur)
    child_counts = Counter(c.get("parent") for c in comps if c.get("parent"))
    removed_empty_folders = []
    kept = []
    for c in comps:
        if c.get("folder") and child_counts.get(c["id"], 0) == 0:
            removed_empty_folders.append(c.get("name"))
            continue
        kept.append(c)
    doc["components"] = kept
    doc["nextId"] = max(int(doc.get("nextId") or 0), nid)

    return {
        "renamed": renamed,
        "folded_motor_occs": folded,
        "motor_folders": {f"{t} / {m}": n for (t, m), n in sorted(folded_counts.items())},
        "removed_empty_folders": removed_empty_folders,
        "sample_renames": sample_renames,
    }


def main():
    parser = argparse.ArgumentParser(description="Renomme proprement les composants et replie les moteurs.")
    parser.add_argument("--dir", required=True, help="Dossier d'export (ex. ~/Documents/PhysCAD/D-Bot/Torse_Full_All)")
    parser.add_argument("--master", default=None, help="Chemin explicite vers _Master.physcad")
    parser.add_argument("--dry-run", action="store_true", help="Affiche le bilan sans rien modifier")
    parser.add_argument("--apply-json", action="store_true", help="Applique au JSON sauvegarde (backup cree)")
    args = parser.parse_args()

    out_dir = os.path.expanduser(args.dir)
    with open(os.path.join(out_dir, "manifest_fusion.json"), "r", encoding="utf-8") as f:
        manifest = json.load(f)
    with open(os.path.join(out_dir, "bridge_state.json"), "r", encoding="utf-8") as f:
        state = json.load(f)
    master_path = args.master or state.get("master_path") or os.path.join(
        out_dir, "{}_Master.physcad".format(manifest["metadata"]["slice_name"])
    )

    with open(master_path, "r", encoding="utf-8") as f:
        doc = json.load(f)

    res = apply_rename_and_fold_motors(doc, manifest, state)
    print("=== BILAN RENOMMAGE & REPLI MOTEURS ===")
    print("  Composants renommes : {}".format(res["renamed"]))
    print("  Sous-pieces moteurs repliees : {}".format(res["folded_motor_occs"]))
    for k, v in res["motor_folders"].items():
        print("    └─ {:<38} : {:3d}".format(k, v))
    if res["removed_empty_folders"]:
        print("  Sous-dossiers devenus vides retires : {}".format(res["removed_empty_folders"]))
    print("\nExemples de renommages :")
    for old_n, new_n in res["sample_renames"]:
        print("  {}  ->  {}".format(old_n, new_n))

    if args.dry_run or not args.apply_json:
        if not args.apply_json:
            print("\nMode lecture seule. Relance avec --apply-json (fichier ferme dans PhysCAD) pour appliquer.")
        return 0

    bak_path = master_path + ".bak_before_rename"
    shutil.copy2(master_path, bak_path)
    print("\nBackup cree : {}".format(bak_path))
    with open(master_path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    mib = os.path.getsize(master_path) / (1024.0 * 1024.0)
    print("Fichier ecrit : {} ({:.2f} MiB)".format(master_path, mib))
    return 0


if __name__ == "__main__":
    sys.exit(main())
