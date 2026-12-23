# -*- coding: utf-8 -*-
"""
02_assemble_physcad_mcp.py — Assemble un export modulaire Fusion 360 dans PhysCAD v0.9.45 via MCP.

Phases :
  A. Pour chaque composant unique du manifeste :
     - Cree ou valide parts/<comp_id>.physcad (hook timeline optionnel si < 200 Mo, sinon STEP AP242).
     - Applique le materiau et la densite exacte (FR -> EN + PA12-CF FDM D-Bot).
     - Enregistre le checkpoint dans bridge_state.json.
  B. Monte <slice_name>_Master.physcad :
     - Injecte user_parameters.
     - Insere les instances liees (document_addToFile how="linked").
     - Positionne chaque instance via sa matrice 4x4 (rotation axe-angle puis translation).
     - Controle CoM immediat, component_ground, assembly_rigidGroup.
     - Recree les joints cinematiques par matching geometrique (inspect_body faces autour de l'origine).

Zero dependance externe, zero shell=True, zero LaTeX.
"""

import argparse
import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from geometry_math import (
    axis_alignment_abs,
    compute_simplified_fastener_geom,
    distance_mm,
    is_heavy_fastener,
    map_fusion_material,
    match_bodies_to_fusion,
    rotation_matrix_to_axis_angle,
)
from mcp_client import PhysCADMCPClient, PhysCADMCPError

MAX_HISTORY_FILE_BYTES = 200 * 1024 * 1024
VOLUME_TOL_RATIO = 0.005  # 0.5 %
COM_WARN_MM = 1.5
JOINT_SEARCH_BOX_HALF_MM = 15.0


def load_state(state_path):
    if os.path.exists(state_path):
        try:
            with open(state_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"components": {}, "occurrences": {}, "rigid_groups": [], "joints": []}


def save_state(state_path, state):
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def extract_ids(doc_summary):
    """Extrait les ensembles (body_ids, component_ids) depuis document_get()."""
    body_ids = set()
    comp_ids = set()
    if isinstance(doc_summary, dict):
        for b in doc_summary.get("bodies") or []:
            if isinstance(b, dict) and b.get("id"):
                body_ids.add(b["id"])
        for c in doc_summary.get("components") or []:
            if isinstance(c, dict) and c.get("id"):
                comp_ids.add(c["id"])
    return body_ids, comp_ids


def parse_version_tuple(ver):
    parts = []
    for tok in str(ver or "").replace("v", "").split("."):
        try:
            parts.append(int(tok))
        except ValueError:
            break
    return tuple(parts)


def inspect_bodies_summary(client, body_ids):
    total_vol = 0.0
    total_mass = 0.0
    all_solid = True
    details = []
    for bid in sorted(body_ids):
        info = client.call("inspect_body", {"body": bid, "summary": True})
        if not isinstance(info, dict):
            continue
        mp = info.get("massProps") if isinstance(info.get("massProps"), dict) else {}
        vol = float(mp.get("volume", info.get("volume", info.get("volume_mm3", 0.0))) or 0.0)
        mass = float(info.get("mass", 0.0) or 0.0)
        valid = bool(info.get("valid", info.get("isValid", True)))
        is_surface = bool(info.get("isSurface", False)) or str(info.get("kind", "")).lower() == "surface"
        if is_surface or not valid or vol <= 0.0:
            all_solid = False
        total_vol += vol
        total_mass += mass
        details.append({
            "id": bid,
            "volume_mm3": vol,
            "mass_g": mass,
            "material": info.get("material"),
            "valid": valid,
            "is_surface": is_surface,
            "inertia": mp.get("inertia"),
        })
    return total_vol, all_solid, details


def call_with_timeout_retry(client, tool_name, arguments=None, retries=1):
    """Appelle un outil MCP avec une nouvelle tentative en cas de timeout transitoire."""
    last_err = None
    for attempt in range(retries + 1):
        try:
            return client.call(tool_name, arguments)
        except PhysCADMCPError as err:
            last_err = err
            if "timed out" in str(err).lower() and attempt < retries:
                print("  [RETRY] Timeout transitoire sur {} (tentative {}/{})".format(tool_name, attempt + 2, retries + 1))
                continue
            raise
    raise last_err


def patch_physcad_body_names(part_path, body_name_map):
    """Inscrit les noms de corps Fusion dans bodyProps[bid]['name'] du .physcad sauvegarde."""
    if not body_name_map or not os.path.exists(part_path):
        return 0
    try:
        with open(part_path, "r", encoding="utf-8") as f:
            doc = json.load(f)
    except Exception as err:
        print("  [WARN] Patch noms impossible sur {} : {}".format(os.path.basename(part_path), err))
        return 0
    bp = doc.get("bodyProps")
    if not isinstance(bp, dict):
        bp = {}
        doc["bodyProps"] = bp
    renamed = 0
    for bid, new_name in body_name_map.items():
        clean = str(new_name or "").strip()
        if not clean:
            continue
        entry = bp.get(bid)
        if not isinstance(entry, dict):
            entry = {}
            bp[bid] = entry
        if entry.get("name") != clean:
            entry["name"] = clean
            renamed += 1
    if renamed > 0:
        with open(part_path, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    return renamed


def build_unit_part(client, comp_id, cinfo, out_dir, holes=False, simplify_fasteners=False, dry_run=False):
    parts_dir = os.path.join(out_dir, "parts")
    os.makedirs(parts_dir, exist_ok=True)
    part_path = os.path.join(parts_dir, "{}.physcad".format(comp_id))
    step_abs = os.path.join(out_dir, cinfo["step_file"])
    f3d_rel = cinfo.get("f3d_file")
    f3d_abs = os.path.join(out_dir, f3d_rel) if f3d_rel else None
    hist_rel = cinfo.get("history_physcad_file")
    hist_abs = os.path.join(out_dir, hist_rel) if hist_rel else None
    fusion_vol = float(cinfo.get("total_volume_mm3") or 0.0)
    fusion_bodies = cinfo.get("local_bodies") or []
    step_bytes = os.path.getsize(step_abs) if os.path.exists(step_abs) else 0
    want_simplify = simplify_fasteners and is_heavy_fastener(cinfo.get("component_name") or comp_id, step_bytes=step_bytes)
    simp_geom = compute_simplified_fastener_geom(cinfo) if want_simplify else None

    if dry_run:
        return {
            "status": "dry_run_simplified" if simp_geom else "dry_run",
            "part_path": part_path,
            "fusion_volume_mm3": fusion_vol,
            "physcad_volume_mm3": None,
            "is_all_solid": None,
        }

    status = "step_solid"
    opened_from_history = False
    client.call("document_new", {"name": comp_id, "scratch": True})

    try:
        # Option A : simplification geometrique de la visserie filetee lourde (cylindre/bague a masse exacte)
        if simp_geom is not None:
            res_cyl = client.call("model_cylinder", {
                "origin": simp_geom["origin"],
                "axis": simp_geom["axis"],
                "radius": simp_geom["outer_radius_mm"],
                "height": simp_geom["height_mm"],
                "operation": "new",
            })
            created = (res_cyl.get("createdBodies") if isinstance(res_cyl, dict) else None) or []
            if simp_geom["kind"] == "ring" and simp_geom["inner_radius_mm"] > 0.0 and created:
                client.call("model_cylinder", {
                    "origin": simp_geom["origin"],
                    "axis": simp_geom["axis"],
                    "radius": simp_geom["inner_radius_mm"],
                    "height": simp_geom["height_mm"],
                    "operation": "cut",
                    "targets": created,
                })
            opened_from_history = True
            status = "simplified_fastener"

        # Tentative 1 : .physcad unitaire avec historique s'il existe et reste leger
        if not opened_from_history and hist_abs and os.path.exists(hist_abs) and os.path.getsize(hist_abs) < MAX_HISTORY_FILE_BYTES:
            try:
                client.call("document_open", {"path": hist_abs, "force": True})
                doc_h = client.call("document_get", {})
                bids, _ = extract_ids(doc_h)
                if bids:
                    pvol, all_solid, _ = inspect_bodies_summary(client, bids)
                    vol_ok = fusion_vol <= 0 or abs(pvol - fusion_vol) / fusion_vol <= VOLUME_TOL_RATIO
                    if all_solid and vol_ok:
                        opened_from_history = True
                        status = "timeline_ok"
            except PhysCADMCPError:
                opened_from_history = False

        # Tentative 2 : archive Fusion .f3d unitaire (pieces maison non importees)
        if not opened_from_history and f3d_abs and os.path.exists(f3d_abs) and os.path.getsize(f3d_abs) < MAX_HISTORY_FILE_BYTES:
            try:
                client.call("f3d_inspect", {"path": f3d_abs})
                client.call("document_open", {"path": f3d_abs, "force": True})
                doc_f = client.call("document_get", {})
                bids, _ = extract_ids(doc_f)
                if bids:
                    pvol, all_solid, _ = inspect_bodies_summary(client, bids)
                    vol_ok = fusion_vol <= 0 or abs(pvol - fusion_vol) / fusion_vol <= VOLUME_TOL_RATIO
                    if all_solid and vol_ok:
                        opened_from_history = True
                        status = "f3d_timeline_ok"
            except PhysCADMCPError:
                opened_from_history = False

        # Fallback fiable : import STEP AP242 local
        if not opened_from_history:
            client.call("document_new", {"name": comp_id, "scratch": True, "force": True})
            if not os.path.exists(step_abs):
                raise FileNotFoundError("STEP manquant : {}".format(step_abs))
            call_with_timeout_retry(client, "file_importStep", {
                "path": step_abs,
                "move": False,
                "holes": bool(holes),
                "partName": cinfo.get("component_name") or comp_id,
            }, retries=1)

        doc_cur = client.call("document_get", {})
        bids, _ = extract_ids(doc_cur)
        pvol, all_solid, details = inspect_bodies_summary(client, bids)

        # Appariement corps PhysCAD <-> corps Fusion (noms, materiaux par corps, visibilite)
        body_match = {}
        if status != "simplified_fastener" and fusion_bodies:
            body_match = match_bodies_to_fusion(details, fusion_bodies)

        # Materiau par defaut du composant
        comp_mat_spec = map_fusion_material(
            cinfo.get("material_name"),
            density_g_cm3=cinfo.get("material_density_g_cm3"),
            youngs_gpa=cinfo.get("youngs_modulus_gpa"),
            poisson_ratio=cinfo.get("poisson_ratio"),
            yield_mpa=cinfo.get("yield_strength_mpa"),
            color_hex=cinfo.get("color_hex"),
            roughness=cinfo.get("roughness"),
        )

        # Injection et application des materiaux (regroupes par material_id pour performance)
        mat_specs_by_id = {}
        bids_by_mat = {}
        body_name_map = {}
        hidden_bids = []
        used_mat_ids = set()

        for d in details:
            bid = d["id"]
            fb = body_match.get(bid)
            if fb and fb.get("material_name"):
                ms = map_fusion_material(
                    fb.get("material_name"),
                    density_g_cm3=fb.get("material_density_g_cm3") or cinfo.get("material_density_g_cm3"),
                    youngs_gpa=fb.get("youngs_modulus_gpa"),
                    poisson_ratio=fb.get("poisson_ratio"),
                    yield_mpa=fb.get("yield_strength_mpa"),
                    color_hex=fb.get("color_hex"),
                    roughness=fb.get("roughness"),
                )
            else:
                ms = comp_mat_spec
            mid = ms["id"]
            mat_specs_by_id[mid] = ms
            bids_by_mat.setdefault(mid, []).append(bid)
            if fb:
                if fb.get("name"):
                    body_name_map[bid] = fb["name"]
                if fb.get("is_visible") is False:
                    hidden_bids.append(bid)
            elif status == "simplified_fastener":
                body_name_map[bid] = cinfo.get("component_name") or comp_id

        if not details and bids:
            mat_specs_by_id[comp_mat_spec["id"]] = comp_mat_spec
            bids_by_mat[comp_mat_spec["id"]] = sorted(bids)

        for mid, m_bids in bids_by_mat.items():
            ms = mat_specs_by_id[mid]
            try:
                client.call("material_add", ms)
                client.call("material_set", {"bodies": sorted(m_bids), "material": mid})
                used_mat_ids.add(mid)
            except PhysCADMCPError as mat_err:
                print("  [WARN] Materiau {} non applique sur {}: {}".format(mid, comp_id, mat_err))

        # Visibilite des corps masques dans Fusion
        if hidden_bids:
            try:
                client.call("view_setVisibility", {"ids": sorted(hidden_bids), "visible": False})
            except PhysCADMCPError as vis_err:
                print("  [WARN] Visibilite corps masques non appliquee sur {}: {}".format(comp_id, vis_err))

        client.call("document_saveAs", {"path": part_path})
        renamed_count = patch_physcad_body_names(part_path, body_name_map)
        delta_pct = ((pvol - fusion_vol) / fusion_vol * 100.0) if fusion_vol > 0 else 0.0
        return {
            "status": status if all_solid else "has_surface",
            "part_path": part_path,
            "material_id": comp_mat_spec["id"] if len(used_mat_ids) <= 1 else ",".join(sorted(used_mat_ids)),
            "materials_applied": sorted(used_mat_ids),
            "density_g_cm3": comp_mat_spec["density"],
            "fusion_volume_mm3": round(fusion_vol, 3),
            "physcad_volume_mm3": round(pvol, 3),
            "volume_delta_pct": round(delta_pct, 4),
            "is_all_solid": all_solid,
            "body_count": len(bids),
            "hidden_body_count": len(hidden_bids),
            "renamed_body_count": renamed_count,
            "bodies": details,
        }
    finally:
        try:
            client.call("tab_close", {"force": True})
        except Exception:
            pass


def find_best_joint_face(client, body_ids, origin_mm, axis_vec, prefer_surface=None):
    """Cherche la face cylindrique/plane la plus proche et alignee dans une boite autour de l'origine."""
    if not body_ids or not origin_mm or not axis_vec:
        return None
    h = JOINT_SEARCH_BOX_HALF_MM
    box = {
        "min": [origin_mm[0] - h, origin_mm[1] - h, origin_mm[2] - h],
        "max": [origin_mm[0] + h, origin_mm[1] + h, origin_mm[2] + h],
    }
    best = None
    best_score = None
    for bid in body_ids:
        try:
            res = client.call("inspect_body", {"body": bid, "faces": {"box": box}, "edges": False})
        except PhysCADMCPError:
            continue
        faces = (res.get("faces") if isinstance(res, dict) else None) or []
        for f in faces:
            if not isinstance(f, dict):
                continue
            fname = f.get("name")
            stype = str(f.get("surface") or f.get("type") or "").lower()
            if prefer_surface and prefer_surface not in stype:
                continue
            vec = f.get("axis") or f.get("normal")
            if isinstance(vec, dict):
                vec = vec.get("dir") or vec.get("direction")
            cent = f.get("centroid")
            if not fname or not isinstance(vec, (list, tuple)) or len(vec) != 3 or not cent:
                continue
            align = axis_alignment_abs(vec, axis_vec)
            if align < 0.99:
                continue
            dist = distance_mm(cent, origin_mm)
            # Score : priviligie distance faible et bon alignement
            score = dist - (align - 0.99) * 10.0
            if best_score is None or score < best_score:
                best_score = score
                best = {"body": bid, "face": fname, "at": "face", "surface": stype, "dist_mm": round(dist, 3), "align": round(align, 5)}
    return best


def assemble_master(client, manifest, state, out_dir, no_joints=False, dry_run=False):
    slice_name = manifest["metadata"]["slice_name"]
    master_path = os.path.join(out_dir, "{}_Master.physcad".format(slice_name))
    if dry_run:
        print("[DRY-RUN] Assemblage maitre prevu : {}".format(master_path))
        return master_path

    client.call("document_new", {"name": "{}_Master".format(slice_name), "scratch": True})

    # Parametres utilisateur
    for up in manifest.get("user_parameters") or []:
        try:
            args = {"name": up["name"], "value": up["expression"]}
            if up.get("unit"):
                args["unit"] = up["unit"]
            if up.get("comment"):
                args["note"] = up["comment"]
            client.call("parameters_set", args)
        except PhysCADMCPError as err:
            print("  [WARN] Parametre {} ignore : {}".format(up.get("name"), err))

    # Insertion des instances liees et placement 4x4 deterministe
    occ_to_ids = {}  # full_path -> {"bodies": [...], "comps": [...]}
    for idx, occ in enumerate(manifest.get("occurrences") or []):
        fp = occ["full_path"]
        cid = occ["component_id"]
        c_state = state["components"].get(cid, {})
        part_path = c_state.get("part_path")
        if not part_path or not os.path.exists(part_path):
            print("  [SKIP] Instance {} : piece {} absente".format(fp, cid))
            continue

        before_doc = client.call("document_get", {})
        prev_b, prev_c = extract_ids(before_doc)

        client.call("document_addToFile", {
            "path": part_path,
            "how": "linked",
            "where": "top",
            "move": False,
        })

        after_doc = client.call("document_get", {})
        cur_b, cur_c = extract_ids(after_doc)
        new_b = sorted(cur_b - prev_b)
        new_c = sorted(cur_c - prev_c)

        axis, angle_deg = rotation_matrix_to_axis_angle(
            occ["world_x_axis"], occ["world_y_axis"], occ["world_z_axis"]
        )
        origin = occ["world_origin_mm"]

        if new_b and abs(angle_deg) > 1e-4:
            client.call("model_move", {
                "bodies": new_b,
                "rotate": {"center": [0.0, 0.0, 0.0], "axis": axis, "angle": round(angle_deg, 6)},
            })
        if new_b and (abs(origin[0]) > 1e-4 or abs(origin[1]) > 1e-4 or abs(origin[2]) > 1e-4):
            client.call("model_move", {"bodies": new_b, "translate": origin})

        com_err = None
        if new_b and occ.get("world_com_mm"):
            try:
                cm_res = client.call("inspect_centerOfMass", {"bodies": new_b})
                cm_pt = cm_res.get("center") or cm_res.get("centerOfMass") if isinstance(cm_res, dict) else None
                if isinstance(cm_pt, list) and len(cm_pt) == 3:
                    com_err = round(distance_mm(cm_pt, occ["world_com_mm"]), 3)
                    if com_err > COM_WARN_MM:
                        print("  [WARN] CoM delta {:.2f} mm sur {}".format(com_err, occ["instance_name"]))
            except PhysCADMCPError:
                pass

        if occ.get("is_grounded") and new_c:
            try:
                client.call("component_ground", {"id": new_c[0], "grounded": True})
            except PhysCADMCPError as g_err:
                print("  [WARN] Ground {} : {}".format(occ["instance_name"], g_err))

        if occ.get("is_visible") is False:
            try:
                vis_args = {"visible": False}
                if new_c:
                    vis_args["components"] = new_c
                elif new_b:
                    vis_args["ids"] = new_b
                if "components" in vis_args or "ids" in vis_args:
                    client.call("view_setVisibility", vis_args)
            except PhysCADMCPError as v_err:
                print("  [WARN] Masquage {} : {}".format(occ["instance_name"], v_err))

        occ_to_ids[fp] = {"bodies": new_b, "comps": new_c}
        state["occurrences"][fp] = {
            "component_id": cid,
            "instance_name": occ["instance_name"],
            "is_visible": bool(occ.get("is_visible", True)),
            "bodies": new_b,
            "comps": new_c,
            "rotation_angle_deg": round(angle_deg, 4),
            "com_delta_mm": com_err,
        }
        print("  [{}/{}] Liee : {} (angle={:.2f} deg, CoM_err={})".format(
            idx + 1, len(manifest.get("occurrences") or []), occ["instance_name"], angle_deg, com_err
        ))

    # RigidGroups
    rigid_covered = set()
    state["rigid_groups"] = []
    for rg in manifest.get("rigid_groups") or []:
        comp_ids = []
        body_ids = []
        for fp in rg.get("occurrences") or []:
            mapped = occ_to_ids.get(fp)
            if mapped:
                comp_ids.extend(mapped["comps"])
                body_ids.extend(mapped["bodies"])
        if len(comp_ids) >= 2 or len(body_ids) >= 2:
            try:
                args = {"name": rg["name"]}
                if comp_ids:
                    args["components"] = sorted(set(comp_ids))
                else:
                    args["bodies"] = sorted(set(body_ids))
                call_with_timeout_retry(client, "assembly_rigidGroup", args, retries=1)
                state["rigid_groups"].append({"name": rg["name"], "status": "created", "count": len(rg["occurrences"])})
                for i in range(len(rg["occurrences"])):
                    for j in range(i + 1, len(rg["occurrences"])):
                        rigid_covered.add(tuple(sorted((rg["occurrences"][i], rg["occurrences"][j]))))
            except PhysCADMCPError as err:
                state["rigid_groups"].append({"name": rg["name"], "status": "error", "error": str(err)})

    # Joints cinematiques par matching geometrique (zero index en dur)
    state["joints"] = []
    if not no_joints:
        for j in manifest.get("joints") or []:
            pair = tuple(sorted((j["occ_one"], j["occ_two"])))
            if j["kind"] == "rigid" and pair in rigid_covered:
                state["joints"].append({"name": j["name"], "kind": j["kind"], "status": "covered_by_rigid_group"})
                continue
            m1 = occ_to_ids.get(j["occ_one"])
            m2 = occ_to_ids.get(j["occ_two"])
            if not m1 or not m2:
                state["joints"].append({"name": j["name"], "kind": j["kind"], "status": "missing_occurrence"})
                continue
            # Pour les liaisons rigides entre pieces deja positionnees a 0.000 mm,
            # assembly_rigidGroup maintient la position exacte sans snapping de face.
            if j["kind"] == "rigid":
                rg_args = {"name": j["name"]}
                cids = sorted(set((m1["comps"] or []) + (m2["comps"] or [])))
                if len(cids) >= 2:
                    rg_args["components"] = cids
                else:
                    rg_args["bodies"] = sorted(set((m1["bodies"] or []) + (m2["bodies"] or [])))
                try:
                    client.call("assembly_rigidGroup", rg_args)
                    state["joints"].append({"name": j["name"], "kind": "rigid", "status": "created_as_rigid_group"})
                except PhysCADMCPError as rg_err:
                    state["joints"].append({"name": j["name"], "kind": "rigid", "status": "manual_review", "reason": str(rg_err)})
                continue
            prefer = "cylinder" if j["kind"] in ("revolute", "cylindrical", "slider", "screw") else None
            fa = find_best_joint_face(client, m1["bodies"], j.get("origin_world_mm"), j.get("primary_axis_world"), prefer)
            fb = find_best_joint_face(client, m2["bodies"], j.get("origin_world_mm"), j.get("primary_axis_world"), prefer)
            if not fa or not fb:
                state["joints"].append({
                    "name": j["name"],
                    "kind": j["kind"],
                    "status": "manual_review",
                    "reason": "face_not_found",
                    "origin_world_mm": j.get("origin_world_mm"),
                })
                continue
            j_args = {
                "kind": j["kind"],
                "a": {"body": fa["body"], "face": fa["face"], "at": "face"},
                "b": {"body": fb["body"], "face": fb["face"], "at": "face"},
                "alone": True,
            }
            if j["kind"] in ("revolute", "slider", "cylindrical"):
                j_args["axis"] = "z"
            if j.get("limits"):
                j_args["limits"] = j["limits"]
            try:
                client.call("model_joint", j_args)
                state["joints"].append({
                    "name": j["name"],
                    "kind": j["kind"],
                    "status": "created",
                    "a": fa,
                    "b": fb,
                })
            except PhysCADMCPError as j_err:
                state["joints"].append({
                    "name": j["name"],
                    "kind": j["kind"],
                    "status": "manual_review",
                    "reason": str(j_err),
                })

    client.call("document_saveAs", {"path": master_path})
    return master_path


def main():
    parser = argparse.ArgumentParser(description="Assemble un export modulaire Fusion 360 dans PhysCAD via MCP.")
    parser.add_argument("--manifest", required=True, help="Chemin vers manifest_fusion.json")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=47173)
    parser.add_argument("--skip-existing", action="store_true", help="Reutilise les pieces deja validees dans bridge_state.json")
    parser.add_argument("--dry-run", action="store_true", help="Simule sans modifier PhysCAD")
    parser.add_argument("--no-joints", action="store_true", help="Ne recree pas les joints cinematiques")
    parser.add_argument("--holes", action="store_true", help="Active la reconnaissance de percages sur les STEP")
    parser.add_argument(
        "--simplify-fasteners",
        action="store_true",
        help="Remplace la visserie filetee lourde par des cylindres/bagues a masse exacte (evite le plafond JSON 512 MiB)",
    )
    args = parser.parse_args()

    with open(args.manifest, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    out_dir = os.path.dirname(os.path.abspath(args.manifest))
    state_path = os.path.join(out_dir, "bridge_state.json")
    state = load_state(state_path) if args.skip_existing else {"components": {}, "occurrences": {}, "rigid_groups": [], "joints": []}

    client = None
    if not args.dry_run:
        client = PhysCADMCPClient(host=args.host, port=args.port)
        client.initialize()
        ver = client.version()
        print("PhysCAD MCP connecte : v{} ({})".format(ver, client.url))
        if parse_version_tuple(ver) < (0, 9, 43):
            print("[WARN] Version < 0.9.43 : les assemblages lies multiples peuvent echouer.")

    comps = manifest.get("components") or {}
    print("=== Phase A : {} composant(s) unique(s) ===".format(len(comps)))
    for cid, cinfo in comps.items():
        if args.skip_existing and cid in state["components"] and os.path.exists(state["components"][cid].get("part_path", "")):
            print("  [SKIP] {} (checkpoint)".format(cid))
            continue
        try:
            res = build_unit_part(
                client,
                cid,
                cinfo,
                out_dir,
                holes=args.holes,
                simplify_fasteners=args.simplify_fasteners,
                dry_run=args.dry_run,
            )
            state["components"][cid] = res
            print("  [{}] {} | delta_vol={} % | solid={} | hidden={} | renamed={}".format(
                res["status"],
                cid,
                res.get("volume_delta_pct"),
                res.get("is_all_solid"),
                res.get("hidden_body_count", 0),
                res.get("renamed_body_count", 0),
            ))
        except Exception as err:
            state["components"][cid] = {"status": "error", "error": str(err)}
            print("  [ERROR] {} : {}".format(cid, err))
        if not args.dry_run:
            save_state(state_path, state)

    print("=== Phase B : Montage de l'assemblage maitre ===")
    master_path = assemble_master(client, manifest, state, out_dir, no_joints=args.no_joints, dry_run=args.dry_run)
    state["master_path"] = master_path
    if not args.dry_run:
        save_state(state_path, state)

    print("Termine. Etat sauvegarde : {}".format(state_path))
    print("Assemblage maitre : {}".format(master_path))
    if not args.dry_run and os.path.exists(master_path):
        mib = os.path.getsize(master_path) / (1024.0 * 1024.0)
        print("Taille Master : {:.2f} MiB (limite Electron/V8 ~ 512 MiB)".format(mib))
        if mib > 450.0:
            print("[WARN] Taille proche du plafond JSON V8 (~512 MiB) ! Active --simplify-fasteners.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
