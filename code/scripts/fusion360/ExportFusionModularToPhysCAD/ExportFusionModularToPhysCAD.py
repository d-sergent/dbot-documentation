# -*- coding: utf-8 -*-
"""
ExportFusionModularToPhysCAD.py — Export modulaire souverain Fusion 360 -> PhysCAD v0.9.45
===========================================================================================
Execute dans Autodesk Fusion 360 (Maj + S > Scripts > ExportFusionModularToPhysCAD > Executer).

Fonctionnalites :
  1. Perimetre intelligent :
     - Si des occurrences/composants sont selectionnes -> exporte uniquement cette selection
       (avec ses sous-occurrences visibles).
     - Sinon propose :
       * Oui     : Tranche pilote Torse (Waist_Plate, Moyeu_Waist, Ensemble_Waist_Mobile, Colonne, RS06)
       * Non     : Tout l'assemblage visible
       * Annuler : Quitte sans modification
  2. Hygiene stricte : ignore les occurrences/corps masques et les micro-slivers (< 1.0 mm3).
  3. Deduplication par composant unique (component.id) :
     - Exporte un STEP AP242 local dans step_archive/<safe_comp_id>.step (checkpoint si deja present).
     - Expose un hook history_physcad_file (null par defaut, rempli si un .physcad unitaire est
       present dans parts_history/<safe_comp_id>.physcad).
  4. Ecrit manifest_fusion.json avec :
     - materiaux/densites reelles (conversion kg/m3 -> g/cm3), modules elastiques, apparences ;
     - occurrences + matrices monde 4x4 (mm) + CoM et bbox monde ;
     - allJoints, allAsBuiltJoints et allRigidGroups filtres au perimetre ;
     - userParameters.

Zero LaTeX, zero dependance externe, non destructif sur le modele Fusion actif.
"""

import json
import os
import re
import traceback
from datetime import datetime

import adsk.core
import adsk.fusion

BASE_OUTPUT_ROOT = os.path.expanduser("~/Documents/PhysCAD/D-Bot")
PILOT_PATTERNS = ("waist_plate", "moyeu_waist", "ensemble_waist_mobile", "colonne", "rs06")
MIN_SOLID_VOLUME_MM3 = 1.0

CM_TO_MM = 10.0
CM3_TO_MM3 = 1000.0
KG_TO_G = 1000.0
PA_TO_GPA = 1e-9
PA_TO_MPA = 1e-6

JOINT_TYPE_MAP = {
    0: "rigid",
    1: "revolute",
    2: "slider",
    3: "cylindrical",
    4: "pinSlot",
    5: "planar",
    6: "ball",
}


def sanitize_name(name):
    clean = re.sub(r"[^A-Za-z0-9._-]+", "_", str(name or "component"))
    clean = re.sub(r"_+", "_", clean).strip("_.")
    return (clean or "component")[:90]


def make_safe_comp_id(comp, used_ids):
    base = sanitize_name(comp.name)
    raw_id = str(getattr(comp, "id", "") or base)
    # Court suffixe deterministe base sur l'id Fusion pour eviter toute collision
    suffix = re.sub(r"[^A-Za-z0-9]", "", raw_id)[-8:] or "00000000"
    cand = "{}_{}".format(base[:64], suffix)
    i = 2
    final = cand
    while final in used_ids:
        final = "{}_{}".format(cand[:75], i)
        i += 1
    used_ids.add(final)
    return final


def is_occ_visible(occ):
    try:
        return bool(occ.isLightBulbOn) and bool(occ.isVisible)
    except Exception:
        try:
            return bool(occ.isLightBulbOn)
        except Exception:
            return True


def is_body_visible(body):
    try:
        return bool(body.isLightBulbOn) and bool(body.isVisible)
    except Exception:
        try:
            return bool(body.isVisible)
        except Exception:
            return True


def get_transform_matrix(occ):
    try:
        return occ.transform2
    except Exception:
        return occ.transform


def matrix_to_frame(mat):
    origin, x_ax, y_ax, z_ax = mat.getAsCoordinateSystem()
    return {
        "world_origin_mm": [
            round(origin.x * CM_TO_MM, 6),
            round(origin.y * CM_TO_MM, 6),
            round(origin.z * CM_TO_MM, 6),
        ],
        "world_x_axis": [round(x_ax.x, 8), round(x_ax.y, 8), round(x_ax.z, 8)],
        "world_y_axis": [round(y_ax.x, 8), round(y_ax.y, 8), round(y_ax.z, 8)],
        "world_z_axis": [round(z_ax.x, 8), round(z_ax.y, 8), round(z_ax.z, 8)],
    }


def extract_color_roughness(comp):
    color_hex = None
    roughness = 0.5
    try:
        ap = comp.material.appearance if comp.material else None
        if not ap and comp.bRepBodies.count > 0:
            ap = comp.bRepBodies.item(0).appearance
        if ap and ap.appearanceProperties:
            props = ap.appearanceProperties
            for i in range(props.count):
                p = props.item(i)
                pid = (p.id or "").lower()
                pname = (p.name or "").lower()
                if color_hex is None and p.objectType == adsk.core.ColorProperty.classType():
                    cp = adsk.core.ColorProperty.cast(p)
                    c = cp.value if cp else None
                    if c and ("albedo" in pid or "color" in pid or "colour" in pid or pname == "color"):
                        color_hex = "#{:02x}{:02x}{:02x}".format(c.red, c.green, c.blue)
                if "roughness" in pid and p.objectType == adsk.core.FloatProperty.classType():
                    fp = adsk.core.FloatProperty.cast(p)
                    if fp and fp.value is not None:
                        roughness = max(0.0, min(1.0, float(fp.value)))
    except Exception:
        pass
    return color_hex, round(roughness, 4)


def extract_material_props_from_obj(mat, fallback_appearance=None):
    info = {
        "material_name": "Unknown",
        "material_density_g_cm3": None,
        "youngs_modulus_gpa": None,
        "poisson_ratio": None,
        "yield_strength_mpa": None,
        "tensile_strength_mpa": None,
        "color_hex": None,
        "roughness": 0.5,
    }
    try:
        if mat:
            info["material_name"] = str(mat.name or "Unknown")
            props = mat.materialProperties
            if props:
                for i in range(props.count):
                    p = props.item(i)
                    nl = (p.name or "").lower()
                    val = getattr(p, "value", None)
                    if not isinstance(val, (int, float)):
                        continue
                    fval = float(val)
                    if "density" in nl or "densit" in nl or "masse volum" in nl:
                        # API Fusion materialProperties.density est en kg/m3
                        info["material_density_g_cm3"] = round(fval / 1000.0, 6)
                    elif ("young" in nl or "elastic" in nl) and "modulus" in nl:
                        info["youngs_modulus_gpa"] = round(fval * PA_TO_GPA, 4)
                    elif "poisson" in nl:
                        info["poisson_ratio"] = round(fval, 4)
                    elif "yield" in nl and "strength" in nl:
                        info["yield_strength_mpa"] = round(fval * PA_TO_MPA, 3)
                    elif "tensile" in nl and "strength" in nl:
                        info["tensile_strength_mpa"] = round(fval * PA_TO_MPA, 3)
    except Exception:
        pass
    try:
        ap = mat.appearance if mat else None
        if not ap:
            ap = fallback_appearance
        if ap and ap.appearanceProperties:
            props = ap.appearanceProperties
            for i in range(props.count):
                p = props.item(i)
                pid = (p.id or "").lower()
                pname = (p.name or "").lower()
                if info["color_hex"] is None and p.objectType == adsk.core.ColorProperty.classType():
                    cp = adsk.core.ColorProperty.cast(p)
                    c = cp.value if cp else None
                    if c and ("albedo" in pid or "color" in pid or "colour" in pid or pname == "color"):
                        info["color_hex"] = "#{:02x}{:02x}{:02x}".format(c.red, c.green, c.blue)
                if "roughness" in pid and p.objectType == adsk.core.FloatProperty.classType():
                    fp = adsk.core.FloatProperty.cast(p)
                    if fp and fp.value is not None:
                        info["roughness"] = round(max(0.0, min(1.0, float(fp.value))), 4)
    except Exception:
        pass
    return info


def extract_material_props(comp):
    mat = None
    fallback_ap = None
    try:
        mat = comp.material
        if not mat and comp.bRepBodies.count > 0:
            for bi in range(comp.bRepBodies.count):
                b = comp.bRepBodies.item(bi)
                if is_body_visible(b) and b.material:
                    mat = b.material
                    fallback_ap = b.appearance
                    break
            if not mat:
                b0 = comp.bRepBodies.item(0)
                mat = b0.material
                fallback_ap = b0.appearance
        if fallback_ap is None and comp.bRepBodies.count > 0:
            fallback_ap = comp.bRepBodies.item(0).appearance
    except Exception:
        pass
    return extract_material_props_from_obj(mat, fallback_appearance=fallback_ap)


def extract_body_material_props(body, comp):
    mat = None
    fallback_ap = None
    try:
        mat = body.material
        fallback_ap = body.appearance
    except Exception:
        pass
    if mat is None:
        try:
            mat = comp.material
        except Exception:
            pass
    return extract_material_props_from_obj(mat, fallback_appearance=fallback_ap)


def body_metrics(body, transform=None, comp=None, include_material=False):
    is_solid = bool(getattr(body, "isSolid", False))
    vol_mm3 = 0.0
    mass_g = 0.0
    com_mm = None
    bbox_mm = None
    try:
        pp = body.physicalProperties
        if pp:
            vol_mm3 = float(pp.volume) * CM3_TO_MM3
            mass_g = float(pp.mass) * KG_TO_G
            cm = pp.centerOfMass
            if cm:
                p = cm.copy()
                if transform is not None:
                    p.transformBy(transform)
                com_mm = [round(p.x * CM_TO_MM, 4), round(p.y * CM_TO_MM, 4), round(p.z * CM_TO_MM, 4)]
    except Exception:
        pass
    try:
        bb = body.boundingBox
        if bb:
            pmin, pmax = bb.minPoint, bb.maxPoint
            bbox_mm = {
                "min": [round(pmin.x * CM_TO_MM, 4), round(pmin.y * CM_TO_MM, 4), round(pmin.z * CM_TO_MM, 4)],
                "max": [round(pmax.x * CM_TO_MM, 4), round(pmax.y * CM_TO_MM, 4), round(pmax.z * CM_TO_MM, 4)],
            }
    except Exception:
        pass
    info = {
        "name": str(getattr(body, "name", "") or ""),
        "is_solid": is_solid,
        "is_visible": bool(is_body_visible(body)),
        "is_lightbulb_on": bool(getattr(body, "isLightBulbOn", True)),
        "volume_mm3": round(vol_mm3, 4),
        "mass_g": round(mass_g, 4),
        "com_mm": com_mm,
        "bbox_mm": bbox_mm,
    }
    if include_material and comp is not None:
        info.update(extract_body_material_props(body, comp))
    return info


def component_has_base_feature(comp):
    try:
        if comp.features and comp.features.baseFeatures and comp.features.baseFeatures.count > 0:
            return True
    except Exception:
        pass
    return False


def collect_subtree_occurrences(occ, out_list, seen_paths, include_hidden=False):
    if not include_hidden and not is_occ_visible(occ):
        return
    fp = str(occ.fullPathName)
    if fp in seen_paths:
        return
    seen_paths.add(fp)
    out_list.append(occ)
    try:
        children = occ.childOccurrences
        for i in range(children.count):
            collect_subtree_occurrences(children.item(i), out_list, seen_paths, include_hidden=include_hidden)
    except Exception:
        pass


def select_scope(ui, root_comp):
    """Retourne (slice_name, slice_mode, occ_list, include_hidden) ou None si annule."""
    selected_occs = []
    if ui and ui.activeSelections and ui.activeSelections.count > 0:
        seen = set()
        for i in range(ui.activeSelections.count):
            ent = ui.activeSelections.item(i).entity
            occ = adsk.fusion.Occurrence.cast(ent)
            if occ:
                collect_subtree_occurrences(occ, selected_occs, seen, include_hidden=True)
        if selected_occs:
            first_name = sanitize_name(selected_occs[0].component.name)
            slice_name = first_name if len(selected_occs) == 1 else "Selection_{}_occs".format(len(selected_occs))
            return slice_name, "selection", selected_occs, True

    if not ui:
        return "Torse_Full_All", "full_all", list(root_comp.allOccurrences), True

    ans = ui.messageBox(
        "Aucune occurrence selectionnee.\n\n"
        "OUI     : Exporter TOUT l'assemblage COMPLET (Torse_Full_All)\n"
        "          incluant les pieces et corps MASQUES (etat conserve)\n"
        "NON     : Choix reduit (Tranche pilote ou visibles uniquement)\n"
        "ANNULER : Quitter",
        "Export Fusion -> PhysCAD Modulaire",
        adsk.core.MessageBoxButtonTypes.YesNoCancelButtonType,
        adsk.core.MessageBoxIconTypes.QuestionIconType,
    )
    if ans == adsk.core.DialogResults.DialogCancel:
        return None
    if ans == adsk.core.DialogResults.DialogYes:
        all_list = []
        seen = set()
        all_occs = root_comp.allOccurrences
        for i in range(all_occs.count):
            occ = all_occs.item(i)
            fp = str(occ.fullPathName)
            if fp not in seen:
                seen.add(fp)
                all_list.append(occ)
        return "Torse_Full_All", "full_all", all_list, True

    ans2 = ui.messageBox(
        "Mode reduit :\n\n"
        "OUI     : Tranche PILOTE Torse\n"
        "          (Waist_Plate, Moyeu_Waist, Ensemble_Waist_Mobile, Colonne, RS06)\n"
        "NON     : Tout l'assemblage VISIBLE uniquement (Torse_Full_Visible)\n"
        "ANNULER : Quitter",
        "Export Fusion -> PhysCAD Modulaire",
        adsk.core.MessageBoxButtonTypes.YesNoCancelButtonType,
        adsk.core.MessageBoxIconTypes.QuestionIconType,
    )
    if ans2 == adsk.core.DialogResults.DialogCancel:
        return None
    if ans2 == adsk.core.DialogResults.DialogYes:
        matched = []
        seen = set()
        all_occs = root_comp.allOccurrences
        for i in range(all_occs.count):
            occ = all_occs.item(i)
            if not is_occ_visible(occ):
                continue
            nl = "{} {}".format(occ.name, occ.component.name).lower()
            if any(pat in nl for pat in PILOT_PATTERNS):
                collect_subtree_occurrences(occ, matched, seen, include_hidden=False)
        if not matched:
            ui.messageBox(
                "Aucune occurrence pilote trouvee pour les motifs : " + ", ".join(PILOT_PATTERNS),
                "Export Fusion -> PhysCAD Modulaire",
            )
            return None
        return "Torse_Pilot_Waist_Colonne", "pilot_waist_colonne", matched, False

    visible = []
    seen = set()
    all_occs = root_comp.allOccurrences
    for i in range(all_occs.count):
        occ = all_occs.item(i)
        if is_occ_visible(occ):
            fp = str(occ.fullPathName)
            if fp not in seen:
                seen.add(fp)
                visible.append(occ)
    return "Torse_Full_Visible", "full_visible", visible, False


def extract_geometry_hint(geom):
    if geom is None:
        return None
    hint = {"face_type": None, "centroid_mm": None, "normal_or_axis": None, "origin_world_mm": None}
    try:
        og = getattr(geom, "origin", None)
        if og:
            hint["origin_world_mm"] = [round(og.x * CM_TO_MM, 4), round(og.y * CM_TO_MM, 4), round(og.z * CM_TO_MM, 4)]
    except Exception:
        pass
    try:
        pa = getattr(geom, "primaryAxisVector", None)
        if pa:
            hint["normal_or_axis"] = [round(pa.x, 8), round(pa.y, 8), round(pa.z, 8)]
    except Exception:
        pass
    try:
        ent = getattr(geom, "entityOne", None)
        face = adsk.fusion.BRepFace.cast(ent) if ent else None
        if face and face.geometry:
            stype = str(face.geometry.surfaceType)
            if "Cylinder" in str(face.geometry.objectType):
                hint["face_type"] = "cylinder"
                ax = face.geometry.axis
                hint["normal_or_axis"] = [round(ax.x, 8), round(ax.y, 8), round(ax.z, 8)]
            elif "Plane" in str(face.geometry.objectType):
                hint["face_type"] = "plane"
                nm = face.geometry.normal
                hint["normal_or_axis"] = [round(nm.x, 8), round(nm.y, 8), round(nm.z, 8)]
            else:
                hint["face_type"] = stype
            cp = face.centroid
            if cp:
                hint["centroid_mm"] = [round(cp.x * CM_TO_MM, 4), round(cp.y * CM_TO_MM, 4), round(cp.z * CM_TO_MM, 4)]
    except Exception:
        pass
    return hint


def extract_joint_limits(motion):
    limits = {}
    if motion is None:
        return limits
    for attr_name, key, scale in (
        ("rotationLimits", "r", 57.29577951308232),
        ("slideLimits", "t", CM_TO_MM),
    ):
        try:
            lim = getattr(motion, attr_name, None)
            if lim and (getattr(lim, "isMinimumValueEnabled", False) or getattr(lim, "isMaximumValueEnabled", False)):
                entry = {}
                if getattr(lim, "isMinimumValueEnabled", False):
                    entry["min"] = round(float(lim.minimumValue) * scale, 4)
                if getattr(lim, "isMaximumValueEnabled", False):
                    entry["max"] = round(float(lim.maximumValue) * scale, 4)
                if entry:
                    limits[key] = entry
        except Exception:
            pass
    return limits


def iter_fusion_collection(coll):
    """Itere sur une collection Fusion (.count/.item) ou un vecteur iterable (JointVector, etc.)."""
    if coll is None:
        return
    if hasattr(coll, "count") and hasattr(coll, "item"):
        for idx in range(coll.count):
            yield idx, coll.item(idx)
    else:
        for idx, item in enumerate(coll):
            yield idx, item


def extract_joints_and_groups(root_comp, allowed_full_paths):
    joints_out = []
    for attr, source in (("allJoints", "joint"), ("allAsBuiltJoints", "asBuilt")):
        coll = getattr(root_comp, attr, None)
        if coll is None:
            continue
        for i, j in iter_fusion_collection(coll):
            try:
                if getattr(j, "isSuppressed", False):
                    continue
                occ1 = getattr(j, "occurrenceOne", None)
                occ2 = getattr(j, "occurrenceTwo", None)
                fp1 = str(occ1.fullPathName) if occ1 else None
                fp2 = str(occ2.fullPathName) if occ2 else None
                if not fp1 or not fp2:
                    continue
                if fp1 not in allowed_full_paths or fp2 not in allowed_full_paths:
                    continue
                motion = getattr(j, "jointMotion", None)
                jtype_raw = int(motion.jointType) if motion is not None else 0
                kind = JOINT_TYPE_MAP.get(jtype_raw, "rigid")
                geom1 = getattr(j, "geometryOrOriginOne", None) if source == "joint" else getattr(j, "geometry", None)
                geom2 = getattr(j, "geometryOrOriginTwo", None) if source == "joint" else None
                hint1 = extract_geometry_hint(geom1)
                hint2 = extract_geometry_hint(geom2)
                origin_w = (hint1 or {}).get("origin_world_mm") or (hint2 or {}).get("origin_world_mm")
                primary_ax = None
                secondary_ax = None
                cur_val = None
                if motion is not None:
                    for ax_attr in ("rotationAxisVector", "slideDirectionVector", "primaryAxisVector"):
                        vec = getattr(motion, ax_attr, None)
                        if vec:
                            primary_ax = [round(vec.x, 8), round(vec.y, 8), round(vec.z, 8)]
                            break
                    sec_vec = getattr(motion, "secondaryAxisVector", None)
                    if sec_vec:
                        secondary_ax = [round(sec_vec.x, 8), round(sec_vec.y, 8), round(sec_vec.z, 8)]
                    if hasattr(motion, "rotationValue"):
                        cur_val = round(float(motion.rotationValue) * 57.29577951308232, 4)
                    elif hasattr(motion, "slideValue"):
                        cur_val = round(float(motion.slideValue) * CM_TO_MM, 4)
                joints_out.append({
                    "name": str(getattr(j, "name", "") or "joint_{}".format(i)),
                    "source": source,
                    "kind": kind,
                    "occ_one": fp1,
                    "occ_two": fp2,
                    "origin_world_mm": origin_w,
                    "primary_axis_world": primary_ax or (hint1 or {}).get("normal_or_axis"),
                    "secondary_axis_world": secondary_ax,
                    "limits": extract_joint_limits(motion),
                    "current_value": cur_val,
                    "geometry_hint_one": hint1,
                    "geometry_hint_two": hint2,
                })
            except Exception:
                continue

    groups_out = []
    rg_coll = getattr(root_comp, "allRigidGroups", None)
    if rg_coll is not None:
        for i, rg in iter_fusion_collection(rg_coll):
            try:
                if getattr(rg, "isSuppressed", False):
                    continue
                occs_in = []
                for _, occ_item in iter_fusion_collection(getattr(rg, "occurrences", None)):
                    fp = str(occ_item.fullPathName)
                    if fp in allowed_full_paths:
                        occs_in.append(fp)
                if len(occs_in) >= 2:
                    groups_out.append({
                        "name": str(getattr(rg, "name", "") or "rigid_group_{}".format(i)),
                        "occurrences": occs_in,
                    })
            except Exception:
                continue
    return joints_out, groups_out


def extract_user_parameters(design):
    params = []
    try:
        up = design.userParameters
        for i in range(up.count):
            p = up.item(i)
            params.append({
                "name": str(p.name),
                "expression": str(p.expression),
                "value": float(p.value),
                "unit": str(p.unit or ""),
                "comment": str(p.comment or ""),
            })
    except Exception:
        pass
    return params


def export_component_step_preserving_visibility(export_mgr, step_path, comp, occ, include_hidden):
    """Exporte comp en STEP en affichant temporairement occurrence, parents, dossier Corps et corps masques."""
    restored = []
    try:
        if include_hidden:
            cur = occ
            seen_occ_paths = set()
            while cur is not None:
                try:
                    fp = str(getattr(cur, "fullPathName", ""))
                    if fp and fp in seen_occ_paths:
                        break
                    if fp:
                        seen_occ_paths.add(fp)
                    prev_occ = bool(cur.isLightBulbOn)
                    if not prev_occ:
                        cur.isLightBulbOn = True
                        restored.append((cur, "isLightBulbOn", prev_occ))
                except Exception:
                    pass
                try:
                    cur = cur.assemblyContext
                except Exception:
                    break

            try:
                if hasattr(comp, "isBodiesFolderLightBulbOn") and not bool(comp.isBodiesFolderLightBulbOn):
                    comp.isBodiesFolderLightBulbOn = True
                    restored.append((comp, "isBodiesFolderLightBulbOn", False))
            except Exception:
                pass

            for bi in range(comp.bRepBodies.count):
                b = comp.bRepBodies.item(bi)
                try:
                    prev_state = bool(b.isLightBulbOn)
                    if not prev_state:
                        b.isLightBulbOn = True
                        restored.append((b, "isLightBulbOn", prev_state))
                except Exception:
                    pass
        opts = export_mgr.createSTEPExportOptions(step_path, comp)
        export_mgr.execute(opts)
    finally:
        for obj, attr, prev_state in reversed(restored):
            try:
                setattr(obj, attr, prev_state)
            except Exception:
                pass


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            if ui:
                ui.messageBox("Aucun design Fusion 360 actif.", "Export Fusion -> PhysCAD Modulaire")
            return

        root_comp = design.rootComponent
        doc_name = str(app.activeDocument.name or root_comp.name)

        scope = select_scope(ui, root_comp)
        if scope is None:
            return
        slice_name, slice_mode, scoped_occs, include_hidden = scope

        output_dir = os.path.join(BASE_OUTPUT_ROOT, sanitize_name(slice_name))
        step_dir = os.path.join(output_dir, "step_archive")
        f3d_dir = os.path.join(output_dir, "f3d_archive")
        history_dir = os.path.join(output_dir, "parts_history")
        os.makedirs(step_dir, exist_ok=True)
        os.makedirs(f3d_dir, exist_ok=True)
        os.makedirs(history_dir, exist_ok=True)

        export_mgr = design.exportManager
        comp_id_map = {}  # fusion_comp_id -> safe_comp_id
        used_safe_ids = set()
        components_data = {}
        occurrences_data = []
        allowed_full_paths = set()
        skipped_slivers = 0
        hidden_occ_count = 0
        hidden_body_count = 0
        f3d_exported_count = 0
        export_errors = []

        # Conserver uniquement les occurrences ayant au moins 1 corps solide/significatif
        for occ in scoped_occs:
            comp = occ.component
            raw_cid = str(getattr(comp, "id", "") or comp.name)

            # Inspecter les corps en local (visibles seuls ou tous si include_hidden)
            kept_bodies = []
            for bi in range(comp.bRepBodies.count):
                b = comp.bRepBodies.item(bi)
                if not include_hidden and not is_body_visible(b):
                    continue
                bm = body_metrics(b, transform=None, comp=comp, include_material=True)
                if bm["volume_mm3"] < MIN_SOLID_VOLUME_MM3 and bm["is_solid"]:
                    skipped_slivers += 1
                    continue
                kept_bodies.append((b, bm))

            # Inclure aussi les conteneurs si deja des sous-occurrences (necessaire pour joints)
            has_children = occ.childOccurrences.count > 0 if occ.childOccurrences else False
            if not kept_bodies and not has_children:
                continue

            fp = str(occ.fullPathName)
            allowed_full_paths.add(fp)

            if not kept_bodies:
                continue

            if raw_cid not in comp_id_map:
                safe_cid = make_safe_comp_id(comp, used_safe_ids)
                comp_id_map[raw_cid] = safe_cid

                step_filename = "{}.step".format(safe_cid)
                step_path = os.path.join(step_dir, step_filename)
                if not (os.path.exists(step_path) and os.path.getsize(step_path) > 0):
                    try:
                        export_component_step_preserving_visibility(export_mgr, step_path, comp, occ, include_hidden)
                    except Exception as step_err:
                        export_errors.append("{}: {}".format(comp.name, step_err))
                        continue

                # Export .f3d unitaire uniquement pour les pieces natives maison (hors imports/BaseFeature)
                is_ref = bool(getattr(occ, "isReferencedComponent", False))
                has_bf = component_has_base_feature(comp)
                sk_count = int(comp.sketches.count) if comp.sketches else 0
                f3d_rel = None
                if not is_ref and not has_bf and sk_count > 0:
                    f3d_filename = "{}.f3d".format(safe_cid)
                    f3d_path = os.path.join(f3d_dir, f3d_filename)
                    f3z_path = os.path.join(f3d_dir, "{}.f3z".format(safe_cid))
                    if os.path.exists(f3d_path) and os.path.getsize(f3d_path) > 0:
                        f3d_rel = os.path.join("f3d_archive", f3d_filename)
                    elif os.path.exists(f3z_path) and os.path.getsize(f3z_path) > 0:
                        f3d_rel = os.path.join("f3d_archive", "{}.f3z".format(safe_cid))
                    else:
                        try:
                            f3d_opts = export_mgr.createFusionArchiveExportOptions(f3d_path, comp)
                            export_mgr.execute(f3d_opts)
                            if os.path.exists(f3d_path) and os.path.getsize(f3d_path) > 0:
                                f3d_rel = os.path.join("f3d_archive", f3d_filename)
                                f3d_exported_count += 1
                            elif os.path.exists(f3z_path) and os.path.getsize(f3z_path) > 0:
                                f3d_rel = os.path.join("f3d_archive", "{}.f3z".format(safe_cid))
                                f3d_exported_count += 1
                        except Exception as f3d_err:
                            export_errors.append("F3D {}: {}".format(comp.name, f3d_err))

                # Hook optionnel : si un .physcad unitaire genere separement existe deja
                hist_filename = "{}.physcad".format(safe_cid)
                hist_path = os.path.join(history_dir, hist_filename)
                hist_rel = os.path.join("parts_history", hist_filename) if os.path.exists(hist_path) else None

                mat_info = extract_material_props(comp)
                local_bodies = [bm for _, bm in kept_bodies]
                hidden_body_count += sum(1 for bm in local_bodies if not bm.get("is_visible", True))
                total_vol_mm3 = round(sum(bm["volume_mm3"] for bm in local_bodies), 4)
                total_mass_g = round(sum(bm["mass_g"] for bm in local_bodies), 4)
                visible_mass_g = round(sum(bm["mass_g"] for bm in local_bodies if bm.get("is_visible", True)), 4)

                components_data[safe_cid] = {
                    "component_name": str(comp.name),
                    "fusion_component_id": raw_cid,
                    "part_number": str(comp.partNumber or ""),
                    "description": str(comp.description or ""),
                    "is_referenced": is_ref,
                    "has_base_feature": has_bf,
                    "sketch_count": sk_count,
                    "step_file": os.path.join("step_archive", step_filename),
                    "f3d_file": f3d_rel,
                    "history_physcad_file": hist_rel,
                    "total_volume_mm3": total_vol_mm3,
                    "total_mass_g": total_mass_g,
                    "visible_mass_g": visible_mass_g,
                    "local_bodies": local_bodies,
                    **mat_info,
                }

            safe_cid = comp_id_map.get(raw_cid)
            if not safe_cid or safe_cid not in components_data:
                continue

            mat4 = get_transform_matrix(occ)
            frame = matrix_to_frame(mat4)

            # Calcul CoM monde de l'occurrence (moyenne ponderee par volume des corps inclus)
            w_sum = 0.0
            cx = cy = cz = 0.0
            for b, bm in kept_bodies:
                wm = body_metrics(b, transform=mat4)
                if wm["com_mm"] and wm["volume_mm3"] > 0:
                    w = wm["volume_mm3"]
                    w_sum += w
                    cx += wm["com_mm"][0] * w
                    cy += wm["com_mm"][1] * w
                    cz += wm["com_mm"][2] * w
            world_com = [round(cx / w_sum, 4), round(cy / w_sum, 4), round(cz / w_sum, 4)] if w_sum > 0 else None

            parent_occ = occ.assemblyContext
            parent_path = str(parent_occ.fullPathName) if parent_occ else "Root"
            occ_vis = bool(is_occ_visible(occ))
            if not occ_vis:
                hidden_occ_count += 1

            occurrences_data.append({
                "instance_name": str(occ.name),
                "full_path": fp,
                "component_id": safe_cid,
                "parent_path": parent_path,
                "is_visible": occ_vis,
                "is_lightbulb_on": bool(getattr(occ, "isLightBulbOn", True)),
                "is_grounded": bool(getattr(occ, "isGrounded", False)),
                "world_com_mm": world_com,
                **frame,
            })

        # Archive dediee de la racine (esquisses, plans, parametres du document maitre)
        root_f3d_rel = None
        root_sketch_count = int(root_comp.sketches.count) if root_comp.sketches else 0
        root_body_count = int(root_comp.bRepBodies.count) if root_comp.bRepBodies else 0
        if slice_mode in ("full_visible", "full_all"):
            root_dir = os.path.join(output_dir, "root_archive")
            os.makedirs(root_dir, exist_ok=True)
            root_base = "{}_root".format(sanitize_name(doc_name))
            root_f3d = os.path.join(root_dir, "{}.f3d".format(root_base))
            root_f3z = os.path.join(root_dir, "{}.f3z".format(root_base))
            if os.path.exists(root_f3d) and os.path.getsize(root_f3d) > 0:
                root_f3d_rel = os.path.join("root_archive", "{}.f3d".format(root_base))
            elif os.path.exists(root_f3z) and os.path.getsize(root_f3z) > 0:
                root_f3d_rel = os.path.join("root_archive", "{}.f3z".format(root_base))
            else:
                try:
                    r_opts = export_mgr.createFusionArchiveExportOptions(root_f3d, root_comp)
                    export_mgr.execute(r_opts)
                    if os.path.exists(root_f3d) and os.path.getsize(root_f3d) > 0:
                        root_f3d_rel = os.path.join("root_archive", "{}.f3d".format(root_base))
                    elif os.path.exists(root_f3z) and os.path.getsize(root_f3z) > 0:
                        root_f3d_rel = os.path.join("root_archive", "{}.f3z".format(root_base))
                except Exception as r_err:
                    export_errors.append("ROOT_F3D: {}".format(r_err))

        joints_data, rigid_groups_data = extract_joints_and_groups(root_comp, allowed_full_paths)
        user_params = extract_user_parameters(design)

        manifest = {
            "metadata": {
                "source_document": doc_name,
                "slice_name": sanitize_name(slice_name),
                "slice_mode": slice_mode,
                "include_hidden": bool(include_hidden),
                "hidden_occ_count": hidden_occ_count,
                "hidden_body_count": hidden_body_count,
                "export_date": datetime.now().isoformat(),
                "fusion_version": str(app.version),
                "output_dir": output_dir,
                "min_solid_volume_mm3": MIN_SOLID_VOLUME_MM3,
                "skipped_slivers": skipped_slivers,
                "root_f3d_file": root_f3d_rel,
                "root_sketch_count": root_sketch_count,
                "root_body_count": root_body_count,
                "export_errors": export_errors,
                "units": {"length": "mm", "volume": "mm3", "mass": "g", "angle": "deg"},
            },
            "user_parameters": user_params,
            "components": components_data,
            "occurrences": occurrences_data,
            "joints": joints_data,
            "rigid_groups": rigid_groups_data,
        }

        manifest_path = os.path.join(output_dir, "manifest_fusion.json")
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, separators=(",", ":"))

        cmd = (
            '/opt/homebrew/bin/python3.11 '
            '"/Users/Shared/Mon Google Drive Physique/Documentation/Code/scripts/physcad_bridge/02_assemble_physcad_mcp.py" '
            '--manifest "{}" --simplify-fasteners'
        ).format(manifest_path)

        msg = (
            "Export modulaire termine !\n\n"
            "- Document : {}\n"
            "- Tranche : {} ({})\n"
            "- Inclut masques : {} (occs masquees : {}, corps masques : {})\n"
            "- Composants uniques STEP : {}\n"
            "- Archives natives .f3d (pieces maison) : {}\n"
            "- Archive racine (.f3d/.f3z) : {} (esquisses racine : {}, corps racine : {})\n"
            "- Instances positionnees : {}\n"
            "- Joints exportes : {}\n"
            "- RigidGroups exportes : {}\n"
            "- Micro-corps ignores (< 1 mm3) : {}\n"
            "- Erreurs export : {}\n\n"
            "Manifeste :\n{}\n\n"
            "Etape 2 (Mac Terminal) :\n{}"
        ).format(
            doc_name,
            sanitize_name(slice_name),
            slice_mode,
            "Oui" if include_hidden else "Non",
            hidden_occ_count,
            hidden_body_count,
            len(components_data),
            f3d_exported_count,
            root_f3d_rel or "non exportee",
            root_sketch_count,
            root_body_count,
            len(occurrences_data),
            len(joints_data),
            len(rigid_groups_data),
            skipped_slivers,
            len(export_errors),
            manifest_path,
            cmd,
        )
        if ui:
            ui.messageBox(msg, "Export Fusion -> PhysCAD Modulaire")
        else:
            print(msg)

    except Exception as e:
        err = "Erreur ExportFusionModularToPhysCAD :\n{}\n\n{}".format(e, traceback.format_exc())
        if ui:
            ui.messageBox(err, "Erreur Export Fusion -> PhysCAD")
        else:
            print(err)
