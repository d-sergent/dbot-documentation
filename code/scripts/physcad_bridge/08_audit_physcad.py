# -*- coding: utf-8 -*-
"""
08_audit_physcad.py — Audit metrologique, cinematique, alignement & captures visuelles depuis PhysCAD.

Produit sous <out-root>/01_<sub-label>/ (miroir 1:1 d'AuditTorse Fusion 360) :
  - Audits/AUDIT_METROLOGIQUE_<sub-label>.json    (compatible metrology_markdown.py + inertia URDF)
  - Audits/SYNTHESE_METROLOGIQUE_<sub-label>.md   (generee via metrology_markdown.py partage)
  - Audits/AUDIT_CINEMATIQUE_<sub-label>.json     (joints & rigid groups du Master)
  - Audits/AUDIT_ALIGNEMENT_<sub-label>.json      (Waist, hanches, epaules, symetrie bilaterale)
  - Audits/COMPARE_Fusion_vs_PhysCAD_<sub-label>.md
  - Visual_Snapshots/Vues_Ensemble/01..10.png

Regle critique PhysCAD v0.9.47 : n'appelle JAMAIS inspect_body / inspect_centerOfMass sur
les instances moteurs liees RobStride (EL05, RS04, RS06) afin d'eviter le deadlock OCCT 100 % CPU.

Zero dependance externe, zero shell=True, zero secret, zero LaTeX, zero signe dollar.
"""

import argparse
import base64
import json
import math
import os
import re
import sys
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

AUDIT_TORSE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "fusion360", "AuditTorse"))
if AUDIT_TORSE_DIR not in sys.path:
    sys.path.insert(0, AUDIT_TORSE_DIR)

from geometry_math import (
    _cross,
    _dot,
    _normalize,
    apply_rigid_transform,
    distance_mm,
)
from mcp_client import PhysCADMCPClient, PhysCADMCPError
import metrology_markdown

DEFAULT_MASTER = os.path.expanduser("~/Documents/PhysCAD/D-Bot/Torse_Full_All/Torse_Full_All_Master.physcad")
DEFAULT_LIB_DIR = os.path.expanduser("~/Documents/PhysCAD/D-Bot/_Bibliotheque_Moteurs_RobStride")
DEFAULT_OUT_ROOT = "/Users/Shared/Mon Google Drive Physique/Exports_CAO_DBot_PhysCAD"
DEFAULT_FUSION_AUDIT_DIR = (
    "/Users/Shared/Mon Google Drive Physique/Documentation/01_Mecanique_et_Chassis/Torse_et_Bassin/Audits"
)

ASSEMBLY_PRESETS = {
    "torse": {
        "master": DEFAULT_MASTER,
        "sub_label": "Torse_et_Bassin",
        "folder_prefix": "01_Torse_et_Bassin",
        "doc_display": "Torse_Full_All_Master (PhysCAD)",
        "fusion_audit_dir": DEFAULT_FUSION_AUDIT_DIR,
        "shell_hide_names": ["01_Carenages_et_Plastron"],
        "shell_hide_bodies": [],
        "camera_preset": "torse",
        "sync_doc_subpath": "01_Mecanique_et_Chassis/Torse_et_Bassin",
    },
    "tete": {
        "master": os.path.expanduser("~/Documents/PhysCAD/D-Bot/Tete_Cou/Tete_Cou_Master.physcad"),
        "sub_label": "Tete_et_Cou",
        "folder_prefix": "02_Tete_et_Cou",
        "doc_display": "Tete_Cou_Master (PhysCAD)",
        "fusion_audit_dir": "",
        "shell_hide_names": [
            "Coque_Avant_H2_PA12CF",
            "Coque_Arriere_H2_PA12CF",
            "Anneau_TPU95A_4Cheminees_Affleurantes",
        ],
        "shell_hide_bodies": ["f286"],
        "camera_preset": "auto_plus_x",
        "sync_doc_subpath": "01_Mecanique_et_Chassis/Tete_et_Cou",
    },
}

# Metriques calibrees datasheet pour les capteurs simplifies (_Bibliotheque_Capteurs).
SENSOR_CALIBRATED_METRICS = {
    "OAK_D_Pro_Simple": {
        "mass_g": 91.0,
        "material": "Capteur OAK-D Pro (calibre datasheet)",
        "part_number": "OAK_D_Pro_AF",
        "description": "Camera stereo RGB-D + IR dot projector (masse pesee datasheet 91 g)",
    },
    "ReSpeaker_XVF3800_Simple": {
        "mass_g": 50.0,
        "material": "Capteur ReSpeaker XVF3800 1-up (calibre datasheet)",
        "part_number": "ReSpeaker_XVF3800",
        "description": "PCB Ø 100.0 mm + capot superieur 1-up Ø 106.0x13.0 mm (sans 1-down, 50 g)",
    },
}

_EXCLUDED_NATIVE_TOKENS = ("keepout", "h2_head_yaw_108_local")

# Metriques locales des STEPs officiels RobStride mesurees via FreeCAD OCCT headless
# (evite tout appel inspect_body / inspect_centerOfMass bloquant dans PhysCAD v0.9.47).
ROBSTRIDE_METRICS = {
    "EL05": {
        "mass_g": 228.46,
        "volume_cm3": 29.1053,
        "local_bbox_min": [-37.527, -21.167, 36.75],
        "local_bbox_max": [12.177, 28.451, 83.75],
        "local_com": [-12.675, 3.642, 60.25],
        "density_g_cm3": 7.8494,
    },
    "RS04": {
        "mass_g": 1559.43,
        "volume_cm3": 198.3972,
        "local_bbox_min": [-61.297, -61.16, -27.2],
        "local_bbox_max": [61.16, 61.16, 28.5],
        "local_com": [0.0, 0.0, 0.0],
        "density_g_cm3": 7.8601,
    },
    "RS06": {
        "mass_g": 550.97,
        "volume_cm3": 57.7880,
        "local_bbox_min": [-43.5, -41.0, -1.5],
        "local_bbox_max": [41.0, 41.0, 49.0],
        "local_com": [0.0, 0.0, 23.75],
        "density_g_cm3": 9.5343,
    },
}

_HARDWARE_ACTUATOR_PATTERNS = (
    "vis ", "vis_", "ecrou ", "ecrou_", "rondelle ", "rondelle_", "goupille ", "goupille_",
    "rb8016", "zyd", "luosi", "rs04", "rs06", "el05", "rs00", "rs01", "rs02", "rs03", "rs10",
    "screw", "bolt", "nut", "washer", "bearing", "nylstop", "nord-lock", "visserie",
)

_ELECTRONICS_PATTERNS = (
    "rsd60", "rsd30", "d4184", "jetson", "spresense", "teensy", "busbar", "hub",
    "fusible", "sunon", "bmi270", "secu_pcb", "connectique", "wago", "xt30", "xt60",
)


# ---------------------------------------------------------------------------
# Algebre 4x4 & composition des fonctions move PhysCAD
# ---------------------------------------------------------------------------

def mat4_identity():
    return [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]


def mat4_mul(a, b):
    res = [[0.0] * 4 for _ in range(4)]
    for i in range(4):
        for j in range(4):
            res[i][j] = (
                a[i][0] * b[0][j]
                + a[i][1] * b[1][j]
                + a[i][2] * b[2][j]
                + a[i][3] * b[3][j]
            )
    return res


def mat4_translate(tx, ty, tz):
    m = mat4_identity()
    m[0][3] = float(tx)
    m[1][3] = float(ty)
    m[2][3] = float(tz)
    return m


def mat4_rotate_axis_angle(axis, angle_deg, center=None):
    if abs(float(angle_deg)) < 1e-12:
        return mat4_identity()
    ux, uy, uz = _normalize(axis)
    th = math.radians(float(angle_deg))
    c = math.cos(th)
    s = math.sin(th)
    t = 1.0 - c
    r = [
        [t * ux * ux + c,      t * ux * uy - s * uz, t * ux * uz + s * uy, 0.0],
        [t * ux * uy + s * uz, t * uy * uy + c,      t * uy * uz - s * ux, 0.0],
        [t * ux * uz - s * uy, t * uy * uz + s * ux, t * uz * uz + c,      0.0],
        [0.0,                  0.0,                  0.0,                  1.0],
    ]
    if center and any(abs(float(v)) > 1e-12 for v in center):
        cx, cy, cz = float(center[0]), float(center[1]), float(center[2])
        return mat4_mul(mat4_translate(cx, cy, cz), mat4_mul(r, mat4_translate(-cx, -cy, -cz)))
    return r


def mat4_to_frame(m):
    """Extrait (origin_mm, x_axis, y_axis, z_axis) d'une matrice 4x4 rigide."""
    origin = [round(m[0][3], 6), round(m[1][3], 6), round(m[2][3], 6)]
    x_ax = [round(m[0][0], 8), round(m[1][0], 8), round(m[2][0], 8)]
    y_ax = [round(m[0][1], 8), round(m[1][1], 8), round(m[2][1], 8)]
    z_ax = [round(m[0][2], 8), round(m[1][2], 8), round(m[2][2], 8)]
    return origin, x_ax, y_ax, z_ax


def compose_moves_to_mat4(moves):
    """Compose une liste ordonnee de features move PhysCAD (rotation autour de center puis translation)."""
    acc = mat4_identity()
    for mv in moves or []:
        rot = mv.get("rotate")
        if isinstance(rot, dict) and abs(float(rot.get("angle") or 0.0)) > 1e-12:
            rm = mat4_rotate_axis_angle(
                rot.get("axis") or [0.0, 0.0, 1.0],
                rot.get("angle") or 0.0,
                rot.get("center") or [0.0, 0.0, 0.0],
            )
            acc = mat4_mul(rm, acc)
        tr = mv.get("translate")
        if isinstance(tr, list) and len(tr) == 3:
            if any(abs(float(v)) > 1e-12 for v in tr):
                acc = mat4_mul(mat4_translate(tr[0], tr[1], tr[2]), acc)
    return acc


def transform_bbox_mm(bmin, bmax, origin, x_ax, y_ax, z_ax):
    """Transforme une AABB locale vers le repere global et retourne {min, max, size}."""
    xs, ys, zs = [], [], []
    for cx in (bmin[0], bmax[0]):
        for cy in (bmin[1], bmax[1]):
            for cz in (bmin[2], bmax[2]):
                p = apply_rigid_transform([cx, cy, cz], x_ax, y_ax, z_ax, origin)
                xs.append(p[0])
                ys.append(p[1])
                zs.append(p[2])
    mn = [round(min(xs), 2), round(min(ys), 2), round(min(zs), 2)]
    mx = [round(max(xs), 2), round(max(ys), 2), round(max(zs), 2)]
    sz = [round(mx[i] - mn[i], 2) for i in range(3)]
    return {"min": mn, "max": mx, "size": sz}


def union_bboxes(bboxes):
    valid = [b for b in bboxes if b and b.get("min") and b.get("max")]
    if not valid:
        return {"min": [0.0, 0.0, 0.0], "max": [0.0, 0.0, 0.0], "size": [0.0, 0.0, 0.0]}
    mn = [round(min(b["min"][i] for b in valid), 2) for i in range(3)]
    mx = [round(max(b["max"][i] for b in valid), 2) for i in range(3)]
    sz = [round(mx[i] - mn[i], 2) for i in range(3)]
    return {"min": mn, "max": mx, "size": sz}


# ---------------------------------------------------------------------------
# Helpers structure Master & classification trous
# ---------------------------------------------------------------------------

def is_robstride_link(link_path):
    return "_Bibliotheque_Moteurs_RobStride" in (link_path or "")


def sensor_key_from_link(link_path, disp_name=""):
    base = os.path.splitext(os.path.basename(link_path or ""))[0]
    if base in SENSOR_CALIBRATED_METRICS:
        return base
    for key in SENSOR_CALIBRATED_METRICS:
        if key.lower() in (disp_name or "").lower():
            return key
    return None


def is_component_tree_visible(comp_id, by_comp):
    """Retourne True uniquement si le composant et tous ses ancetres sont visibles."""
    cur = comp_id
    seen = set()
    while cur and cur not in seen:
        seen.add(cur)
        cc = by_comp.get(cur)
        if not cc:
            break
        if cc.get("visible") is False:
            return False
        cur = cc.get("parent")
    return True


def is_excluded_virtual_body(comp_name, body_name):
    """Exclut les keepouts virtuels et gabarits mesh masques du bilan de masse."""
    blob = "{} {}".format(comp_name or "", body_name or "").lower()
    return any(tok in blob for tok in _EXCLUDED_NATIVE_TOKENS)


def robstride_model_from_path(link_path):
    base = os.path.basename(link_path or "")
    for model in ROBSTRIDE_METRICS:
        if base.upper().startswith(model):
            return model
    return None


def is_hardware_or_actuator(name, link_path=""):
    if is_robstride_link(link_path):
        return True
    low = (name or "").lower()
    return any(p in low for p in _HARDWARE_ACTUATOR_PATTERNS)


def is_electronics_name(name):
    low = (name or "").lower()
    return any(p in low for p in _ELECTRONICS_PATTERNS)


def build_component_map(doc):
    return {c["id"]: c for c in (doc.get("components") or []) if isinstance(c, dict) and c.get("id")}


def resolve_folder_path(comp_id, by_comp):
    """Retourne le chemin de dossiers PhysCAD parent d'un composant (ex. '04_Epaules_RS04_Droit/Moteur_RS04')."""
    parts = []
    cur = comp_id
    seen = set()
    while cur and cur not in seen:
        seen.add(cur)
        cc = by_comp.get(cur)
        if not cc:
            break
        if cc.get("folder"):
            parts.append(cc.get("name") or cur)
        cur = cc.get("parent")
    parts.reverse()
    return "/".join(parts)


def get_fg_display_name(fg, by_comp):
    lk = fg.get("link") or {}
    root_cid = lk.get("root")
    if root_cid and root_cid in by_comp:
        nm = by_comp[root_cid].get("name")
        if nm:
            return nm
    return fg.get("name") or lk.get("fileName") or fg["id"]


def collect_fg_moves(fg, features):
    """Retourne (whole_moves, is_partial_move) pour un featureGroup."""
    items = set(fg.get("items") or [])
    if not items:
        return [], False
    # Tous les moves qui touchent au moins un corps de ce featureGroup
    matched = []
    partial = False
    for f in features:
        if f.get("type") != "move":
            continue
        # Exclure les moves internes propres au fichier lie (deja inclus dans fg["items"])
        if f.get("id") in items:
            continue
        bodies = f.get("bodies") or []
        bases = {str(b).split(".")[0] for b in bodies}
        if not (bases & items):
            continue
        # Verifier si c'est un move partiel (ex. seulement f5111.72 sur les 81 corps de f5111)
        if any("." in str(b) for b in bodies) and len(bodies) <= 2:
            # Certains exports multi-corps listent ['fX.0', 'fX.1'] pour le tout (2 corps -> tout) ;
            # on marquera partial uniquement si d'autres moves dans ce meme groupe ont d'autres sous-ensembles.
            pass
        matched.append(f)
    # Detection fiable de sub-body moves heterogenes : ensembles de 'bodies' differents
    if len(matched) > 1:
        body_sets = {tuple(sorted(str(b) for b in (mv.get("bodies") or []))) for mv in matched}
        if len(body_sets) > 1:
            partial = True
    return matched, partial


def classify_holes_from_faces(cyl_faces, cone_faces, comp_name, inst_name):
    """Classe les faces cylindriques/coniques selon les seuils exacts d'AuditTorse.py."""
    buckets = {
        "dowel_pins_dia_3mm": [],
        "countersinks_90deg_fhc_m4": [],
        "clearance_holes_m4_dia_4_5mm": [],
        "clearance_holes_m5_dia_5_5mm": [],
        "large_bores": [],
    }
    for cf in cyl_faces or []:
        diam = float(cf.get("diameter_mm") or 0.0)
        is_hole = cf.get("is_hole")
        entry = {
            "component": comp_name,
            "instance": inst_name,
            "diameter_mm": round(diam, 2),
            "origin_mm": cf.get("origin_global_mm") or [0.0, 0.0, 0.0],
            "axis": cf.get("axis") or [0.0, 0.0, 1.0],
        }
        if is_hole is False:
            continue
        if 2.85 <= diam <= 3.15:
            buckets["dowel_pins_dia_3mm"].append(entry)
        elif 4.2 <= diam <= 4.7:
            buckets["clearance_holes_m4_dia_4_5mm"].append(entry)
        elif 5.2 <= diam <= 5.7:
            buckets["clearance_holes_m5_dia_5_5mm"].append(entry)
        elif diam >= 60.0:
            buckets["large_bores"].append(entry)
    for kn in cone_faces or []:
        full_ang = float(kn.get("full_angle_deg") or 0.0)
        if 85.0 <= full_ang <= 95.0:
            buckets["countersinks_90deg_fhc_m4"].append({
                "component": comp_name,
                "instance": inst_name,
                "angle_deg": round(full_ang, 2),
                "origin_mm": kn.get("origin_global_mm") or [0.0, 0.0, 0.0],
                "axis": kn.get("axis") or [0.0, 0.0, 1.0],
            })
    return buckets


def extract_faces_info(inspect_res):
    cyls = []
    cones = []
    for fc in (inspect_res.get("faces") or []):
        surf = (fc.get("surface") or "").lower()
        if surf == "cylinder":
            r = float(fc.get("radius") or 0.0)
            ax = fc.get("axis") or {}
            orig = ax.get("origin") or fc.get("centroid") or [0.0, 0.0, 0.0]
            dr = ax.get("dir") or [0.0, 0.0, 1.0]
            cyls.append({
                "diameter_mm": round(r * 2.0, 3),
                "radius_mm": round(r, 3),
                "origin_global_mm": [round(float(v), 2) for v in orig],
                "axis": [round(float(v), 3) for v in dr],
                "is_hole": bool(fc["internal"]) if "internal" in fc else None,
            })
        elif surf == "cone":
            half_rad = fc.get("halfAngle")
            if half_rad is None:
                half_deg = float(fc.get("halfAngleDeg") or fc.get("angle") or 45.0)
            else:
                half_deg = math.degrees(float(half_rad)) if float(half_rad) < 3.2 else float(half_rad)
            ax = fc.get("axis") or {}
            orig = ax.get("origin") or fc.get("centroid") or [0.0, 0.0, 0.0]
            dr = ax.get("dir") or [0.0, 0.0, 1.0]
            cones.append({
                "half_angle_deg": round(half_deg, 2),
                "full_angle_deg": round(half_deg * 2.0, 2),
                "origin_global_mm": [round(float(v), 2) for v in orig],
                "axis": [round(float(v), 3) for v in dr],
            })
    return cyls, cones


def normalize_part_name(name):
    s = re.sub(r"\s*\(Officiel\)\s*", "", str(name or "")).strip()
    s = re.sub(r"\s*\(Miroir(?:\s*x\d+)?\)\s*", "", s).strip()
    s = re.sub(r"\s*\(Symétrie miroir\)\s*", "", s).strip()
    s = re.sub(r":\d+\Z", "", s).strip()
    s = re.sub(r"\s+\(\d+\)\Z", "", s).strip()
    return " ".join(s.split())


def canonical_compare_key(name):
    s = normalize_part_name(name).lower()
    s = s.replace("é", "e").replace("è", "e").replace("ê", "e").replace("_", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


# ---------------------------------------------------------------------------
# Audits Cinematique & Alignement
# ---------------------------------------------------------------------------

def build_kinematic_audit(doc, sub_label, doc_name):
    by_comp = build_component_map(doc)
    joints = []
    mobile_active = 0
    mobile_total = 0
    rigid_count = 0

    for idx, f in enumerate(doc.get("features") or []):
        if f.get("type") != "joint":
            continue
        kind = str(f.get("kind") or "rigid").lower()
        is_rigid = (kind == "rigid")
        dof_map = {"rigid": 0, "revolute": 1, "slider": 1, "cylindrical": 2, "pin_slot": 2, "planar": 3, "ball": 3}
        dofs = dof_map.get(kind, 0)
        if is_rigid:
            rigid_count += 1
        else:
            mobile_total += 1
            if not f.get("suppressed"):
                mobile_active += 1

        def side_name(side):
            if not isinstance(side, dict):
                return None
            cid = side.get("component")
            if cid and cid in by_comp:
                return by_comp[cid].get("name") or cid
            return side.get("body")

        more = f.get("more") or []
        joints.append({
            "id": f.get("id"),
            "timeline_index": idx,
            "name": f.get("name") or f.get("id"),
            "category": "Rigid Group (bridged)" if f.get("group") else "Joint PhysCAD",
            "motion_type": kind.capitalize(),
            "degrees_of_freedom": dofs,
            "is_suppressed": bool(f.get("suppressed")),
            "pair_count": 1 + len(more),
            "component_a": side_name(f.get("a")),
            "component_b": side_name(f.get("b")),
        })

    return {
        "metadata": {
            "document_name": doc_name,
            "subassembly": sub_label,
            "timestamp": datetime.now().isoformat(),
            "generator": "08_audit_physcad.py",
            "units": {"length": "mm", "angle": "deg"},
            "note": "Liaisons importees depuis Fusion converties en RigidGroups ; futures liaisons natives PhysCAD trackees ici.",
        },
        "summary": {
            "total_joints": len(joints),
            "total_as_built_joints": 0,
            "total_rigid_groups": rigid_count,
            "total_assembly_constraints": 0,
            "broken_assembly_constraints": 0,
            "total_motion_links": 0,
            "mobile_joints_total": mobile_total,
            "mobile_joints_active": mobile_active,
            "mobile_joints_blocked": mobile_total - mobile_active,
            "health_warnings": 0,
        },
        "joints": joints,
        "as_built_joints": [],
        "rigid_groups": [j for j in joints if j["motion_type"] == "Rigid"],
        "assembly_constraints": [],
        "motion_links": [],
    }


def build_alignment_audit(audit_data, sub_label, doc_name):
    comps = audit_data.get("components") or []

    def find_all(needle):
        nl = needle.lower()
        return [c for c in comps if nl in (c.get("component_name") or "").lower() or nl in (c.get("instance_name") or "").lower()]

    def bbox_center(c):
        bb = c.get("bounding_box_mm")
        if not bb or not bb.get("min") or not bb.get("max"):
            return None
        return [round(0.5 * (bb["min"][i] + bb["max"][i]), 3) for i in range(3)]

    if sub_label == "Tete_et_Cou":
        head_pairs_def = [
            ("Flanc_Pitch", "flanc pitch g", "flanc pitch d"),
            ("Patte_Fixation_Coque", "patte fixation coque g", "patte fixation coque d"),
            ("Montant_Couronne", "montant couronne g", "montant couronne d"),
            ("Entretoise_Avant", "entretoise avant g", "entretoise avant d"),
            ("Hub_Pitch", "hub pitch g", "hub pitch d"),
            ("Roulement_6804_Pitch", "roulement 6804 2rs pitch g", "roulement 6804 2rs pitch d"),
        ]
        sym_rows = []
        sym_ok = 0
        for label, left_k, right_k in head_pairs_def:
            left = next((c for c in comps if left_k in canonical_compare_key(c.get("component_name") or "")), None)
            right = next((c for c in comps if right_k in canonical_compare_key(c.get("component_name") or "")), None)
            if not (left and right):
                continue
            lc = bbox_center(left)
            rc = bbox_center(right)
            if not (lc and rc):
                continue
            ym = 0.5 * (lc[1] + rc[1])
            dx = abs(lc[0] - rc[0])
            dz = abs(lc[2] - rc[2])
            ok = (dx <= 0.5 and dz <= 1.5 and abs(ym) <= 1.5)
            if ok:
                sym_ok += 1
            sym_rows.append({
                "pair_name": label,
                "left_instance": left.get("instance_name"),
                "right_instance": right.get("instance_name"),
                "left_center_mm": lc,
                "right_center_mm": rc,
                "y_mid_mm": round(ym, 3),
                "dx_mm": round(dx, 3),
                "dz_mm": round(dz, 3),
                "y_plane_offset_mm": round(abs(ym), 3),
                "status": "OK" if ok else "CHECK",
            })

        yaw_elems = []
        max_yaw_off = 0.0
        for needle in ("plaque_de_cou", "carter_fixe_yaw", "hub_yaw_double6804", "roulement_6804_2rs_yaw_bas", "roulement_6804_2rs_yaw_haut"):
            found = find_all(needle)
            if found:
                c0 = found[0]
                ctr = bbox_center(c0)
                if ctr:
                    rad = math.hypot(ctr[0], ctr[1])
                    if needle in ("hub_yaw_double6804", "roulement_6804_2rs_yaw_bas", "roulement_6804_2rs_yaw_haut", "plaque_de_cou"):
                        max_yaw_off = max(max_yaw_off, rad)
                    yaw_elems.append({
                        "name": c0.get("instance_name"),
                        "center_xy_mm": [ctr[0], ctr[1]],
                        "radial_offset_mm": round(rad, 3),
                        "z_min": c0["bounding_box_mm"]["min"][2],
                        "z_max": c0["bounding_box_mm"]["max"][2],
                    })

        return {
            "metadata": {
                "document_name": doc_name,
                "subassembly": sub_label,
                "timestamp": datetime.now().isoformat(),
                "generator": "08_audit_physcad.py",
                "units": {"length": "mm", "angle": "deg"},
                "estimated_y_symmetry_plane_mm": 0.0,
            },
            "summary": {
                "structural_components_checked": sum(1 for c in comps if not c.get("is_hardware_or_actuator")),
                "yaw_concentricity_status": "OK" if max_yaw_off <= 0.5 else "CHECK",
                "yaw_max_radial_offset_mm": round(max_yaw_off, 3),
                "symmetry_pairs_checked": len(sym_rows),
                "symmetry_pairs_ok": sym_ok,
            },
            "yaw_concentricity": {
                "status": "OK" if max_yaw_off <= 0.5 else "CHECK",
                "reference_xy_mm": [0.0, 0.0],
                "max_radial_offset_mm": round(max_yaw_off, 3),
                "elements": yaw_elems,
            },
            "bilateral_symmetry": sym_rows,
        }

    # Symetrie bilaterale sur paires Droit / Gauche majeures (Torse et Bassin)
    sym_pairs_def = [
        ("Panier_Batterie", "panier_batterie_gauche", "panier_batterie_droit"),
        ("Capot", "capot_gauche", "capot_droit"),
        ("RS04_Epaule", "rs04_epaule_g", "rs04_epaule_d"),
        ("RS04_Hanche", "rs04_hanche_g", "rs04_hanche_d"),
        ("Bride_Epaule", "bride_epaule_miroir", "bride_epaule"),
        ("Tube_transverse_Epaules", "tube_transverse_epaules_gauche", "tube_transverse_epaules_droit"),
    ]
    y_mids = []
    sym_rows = []
    for label, left_k, right_k in sym_pairs_def:
        left = next((c for c in comps if left_k in canonical_compare_key(c.get("component_name") or "").replace(" ", "_")), None)
        right = next((c for c in comps if right_k in canonical_compare_key(c.get("component_name") or "").replace(" ", "_")), None)
        if not (left and right):
            continue
        lc = bbox_center(left)
        rc = bbox_center(right)
        if not (lc and rc):
            continue
        ym = 0.5 * (lc[1] + rc[1])
        y_mids.append(ym)
        sym_rows.append({
            "pair_name": label,
            "left_instance": left.get("instance_name"),
            "right_instance": right.get("instance_name"),
            "left_center_mm": lc,
            "right_center_mm": rc,
            "y_mid_mm": round(ym, 3),
            "dx_mm": round(abs(lc[0] - rc[0]), 3),
            "dz_mm": round(abs(lc[2] - rc[2]), 3),
        })

    est_y_plane = round(sum(y_mids) / len(y_mids), 3) if y_mids else 8.67
    sym_ok = 0
    for row in sym_rows:
        y_err = abs(row["y_mid_mm"] - est_y_plane)
        row["y_plane_offset_mm"] = round(y_err, 3)
        ok = (row["dx_mm"] <= 0.5 and row["dz_mm"] <= 0.5 and y_err <= 0.5)
        row["status"] = "OK" if ok else "CHECK"
        if ok:
            sym_ok += 1

    # Concentricite Waist (XY)
    waist_elems = []
    waist_xy = []
    for needle in ("rs06_bassin", "moyeu_waist", "rb8016", "waist_plate_7075", "traverse_renfort_bassin"):
        found = find_all(needle)
        if found:
            c0 = found[0]
            if "bride" in needle or ("rb8016" == needle and "bride" in (c0.get("component_name") or "").lower()):
                found2 = [x for x in found if "bride" not in (x.get("component_name") or "").lower()]
                if found2:
                    c0 = found2[0]
            ctr = bbox_center(c0)
            if ctr:
                waist_elems.append({"name": c0.get("instance_name"), "center_xy_mm": [ctr[0], ctr[1]], "z_min": c0["bounding_box_mm"]["min"][2], "z_max": c0["bounding_box_mm"]["max"][2]})
                waist_xy.append((ctr[0], ctr[1]))

    ref_xy = [round(waist_xy[0][0], 3), round(waist_xy[0][1], 3)] if waist_xy else [0.0, 0.0]
    max_rad = 0.0
    for el in waist_elems:
        rad = math.hypot(el["center_xy_mm"][0] - ref_xy[0], el["center_xy_mm"][1] - ref_xy[1])
        el["radial_offset_mm"] = round(rad, 3)
        max_rad = max(max_rad, rad)

    # Epaules (XZ alignment)
    sh_parts = find_all("rs04_epaule") + find_all("tube_transverse_epaules")
    sh_xz = []
    for c0 in sh_parts:
        ctr = bbox_center(c0)
        if ctr:
            sh_xz.append({"name": c0.get("instance_name"), "center_xz_mm": [ctr[0], ctr[2]]})
    max_sh_off = 0.0
    if len(sh_xz) >= 2:
        rx, rz = sh_xz[0]["center_xz_mm"]
        for el in sh_xz:
            d = math.hypot(el["center_xz_mm"][0] - rx, el["center_xz_mm"][1] - rz)
            el["xz_offset_mm"] = round(d, 3)
            max_sh_off = max(max_sh_off, d)

    # Hanches
    selle = find_all("selle de pont") or find_all("selle_de_pont")
    tube_h = find_all("tube_transverse_hanches")
    montants = find_all("montant")

    return {
        "metadata": {
            "document_name": doc_name,
            "subassembly": sub_label,
            "timestamp": datetime.now().isoformat(),
            "generator": "08_audit_physcad.py",
            "units": {"length": "mm", "angle": "deg"},
            "estimated_y_symmetry_plane_mm": est_y_plane,
        },
        "summary": {
            "structural_components_checked": sum(1 for c in comps if not c.get("is_hardware_or_actuator")),
            "waist_concentricity_status": "OK" if max_rad <= 2.0 else "CHECK",
            "waist_max_radial_offset_mm": round(max_rad, 3),
            "hip_bridge_status": "OK" if (selle and tube_h) else "CHECK",
            "shoulder_tube_status": "OK" if max_sh_off <= 1.0 else "CHECK",
            "shoulder_max_xz_offset_mm": round(max_sh_off, 3),
            "symmetry_pairs_checked": len(sym_rows),
            "symmetry_pairs_ok": sym_ok,
        },
        "waist_concentricity": {
            "status": "OK" if max_rad <= 2.0 else "CHECK",
            "reference_xy_mm": ref_xy,
            "max_radial_offset_mm": round(max_rad, 3),
            "elements": waist_elems,
        },
        "hip_bridge_alignment": {
            "selle_de_pont": selle[0]["instance_name"] if selle else None,
            "tube_transverse_hanches": tube_h[0]["instance_name"] if tube_h else None,
            "montants_count": len(montants),
        },
        "shoulder_tube_alignment": {
            "status": "OK" if max_sh_off <= 1.0 else "CHECK",
            "max_center_xz_offset_mm": round(max_sh_off, 3),
            "elements": sh_xz,
        },
        "bilateral_symmetry": sym_rows,
    }


# ---------------------------------------------------------------------------
# Comparateur Fusion 360 vs PhysCAD
# ---------------------------------------------------------------------------

def build_comparison_md(phys_audit, fus_audit, phys_kin, fus_kin, phys_align, fus_align, master_mib):
    ps = phys_audit.get("assembly_summary") or {}
    fs = (fus_audit or {}).get("assembly_summary") or {}
    pm = float(ps.get("total_mass_g") or 0.0)
    fm = float(fs.get("total_mass_g") or 0.0)
    dm = pm - fm
    pct = (dm / fm * 100.0) if fm > 0 else 0.0

    p_bb = ps.get("physical_components_bounding_box_mm") or {}
    f_bb = fs.get("physical_components_bounding_box_mm") or {}
    p_com = ps.get("center_of_mass_mm") or [0.0, 0.0, 0.0]
    f_com = fs.get("center_of_mass_mm") or [0.0, 0.0, 0.0]

    # Aggregation des masses par nom canonique (hors moteurs eclates Fusion)
    def agg_mass(audit_dict):
        res = {}
        for c in (audit_dict or {}).get("components") or []:
            if c.get("is_container"):
                continue
            key = canonical_compare_key(c.get("component_name") or "")
            if not key:
                continue
            res[key] = res.get(key, 0.0) + float(c.get("mass_g") or 0.0)
        return res

    p_agg = agg_mass(phys_audit)
    f_agg = agg_mass(fus_audit) if fus_audit else {}

    # Top deltas (en excluant les sous-pieces moteurs OEM eclatees de Fusion qui sont regroupees en 6 moteurs PhysCAD)
    motor_sub_tokens = ("eb1203", "eb1201", "eb823", "eb821", "gyos72", "pis72", "dianjiban", "00 1-13", "000 1-4238", "1000 1-541385", "prt0001", "zydqhj", "d19 ", "qt-1040", "000326", "063401", "61810", "rs04", "rs06", "el05", "1 2 05", "1 1 02", "1 1 06", "1 1 10", "1 1 31", "1 3 03")
    deltas = []
    for k in sorted(set(p_agg.keys()) | set(f_agg.keys())):
        if any(tok in k for tok in motor_sub_tokens):
            continue
        pv = p_agg.get(k, 0.0)
        fv = f_agg.get(k, 0.0)
        diff = pv - fv
        if abs(diff) >= 2.0 or (fv > 10.0 and abs(diff) / fv >= 0.01):
            deltas.append((abs(diff), k, fv, pv, diff))
    deltas.sort(reverse=True)

    delta_rows = []
    for _, k, fv, pv, diff in deltas[:20]:
        rel = "{:+.2f} %".format(diff / fv * 100.0) if fv > 0.1 else "nouveau"
        delta_rows.append("| `{}` | {:.2f} g | {:.2f} g | {:+.2f} g | {} |".format(k, fv, pv, diff, rel))
    if not delta_rows:
        delta_rows.append("| *(Aucun ecart >= 2 g ou >= 1 %)* | - | - | - | - |")

    # Comptage inerties URDF disponibles
    total_bodies = 0
    bodies_with_inertia = 0
    for c in phys_audit.get("components") or []:
        for b in c.get("bodies") or []:
            total_bodies += 1
            if b.get("inertia_g_mm2"):
                bodies_with_inertia += 1

    # Highlight Support_RSD30L5_5V_PA12CF
    rsd_comp = next((c for c in phys_audit.get("components") or [] if "support_rsd30l5" in (c.get("component_name") or "").lower()), None)
    rsd_info = ""
    if rsd_comp:
        rsd_info = "- **`Support_RSD30L5_5V_PA12CF`** : `{}` corps, masse totale **`{:.2f} g`** (incluant l'encoche `+0.45 mm`, les `2` trous `D4184` corriges, les `4` nervures `PA12-CF` et les `4` tampons `TPU 95A`).".format(
            len(rsd_comp.get("bodies") or []), float(rsd_comp.get("mass_g") or 0.0)
        )

    # Etat dynamique de Torse_Haut_C1
    c1_body = None
    for c in phys_audit.get("components") or []:
        for b in c.get("bodies") or []:
            if "torse_haut_c1" in (b.get("name") or "").lower():
                c1_body = b
                break
        if c1_body:
            break
    if c1_body and float(c1_body.get("volume_cm3") or 0.0) > 0.0:
        c1_line = (
            "- **`Torse_Haut_C1`** (`Plastron_Ventral_Torse`) : solide B-Rep ferme et valide "
            "(`{:.2f} cm3`, `{:.2f} g`, repare le `25/12/2026` par suppression de la fente degeneree "
            "`4.07 mm` sur la face `162`)."
        ).format(float(c1_body.get("volume_cm3") or 0.0), float(c1_body.get("mass_g") or 0.0))
    else:
        c1_line = "- **`Torse_Haut_C1`** (`Plastron_Ventral_Torse`, masque) : importe en surface ouverte (`volume = 0`, soit **`-665.67 g`** par rapport a la masse Fusion)."

    lines = [
        "# Comparaison Fusion 360 vs PhysCAD — Torse et Bassin D-Bot V1",
        "",
        "> Genere automatiquement le `{}` par `08_audit_physcad.py`.".format(datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        "> Source Fusion (lecture seule) : `{}` (`{}`).".format(
            (fus_audit or {}).get("metadata", {}).get("document_name", "N/A"),
            (fus_audit or {}).get("metadata", {}).get("timestamp", "N/A"),
        ),
        "> Source PhysCAD : `Torse_Full_All_Master.physcad` (`{:.2f} MiB`).".format(master_mib or 0.0),
        "",
        "## 1. Bilan Global",
        "",
        "| Indicateur | Fusion 360 (Ref) | PhysCAD (`v0.9.47`) | Ecart |",
        "| :--- | :---: | :---: | :---: |",
        "| **Masse totale** | {:.2f} g ({:.3f} kg) | {:.2f} g ({:.3f} kg) | {:+.2f} g ({:+.2f} %) |".format(
            fm, fm / 1000.0, pm, pm / 1000.0, dm, pct
        ),
        "| **Centre de masse (X, Y, Z)** | ({:.2f}, {:.2f}, {:.2f}) mm | ({:.2f}, {:.2f}, {:.2f}) mm | ({:+.2f}, {:+.2f}, {:+.2f}) mm |".format(
            f_com[0], f_com[1], f_com[2], p_com[0], p_com[1], p_com[2],
            p_com[0] - f_com[0], p_com[1] - f_com[1], p_com[2] - f_com[2],
        ),
        "| **Hauteur physique (Z)** | {:.2f} mm | {:.2f} mm | {:+.2f} mm |".format(
            float(f_bb.get("physical_height_mm") or 0.0),
            float(p_bb.get("physical_height_mm") or 0.0),
            float(p_bb.get("physical_height_mm") or 0.0) - float(f_bb.get("physical_height_mm") or 0.0),
        ),
        "| **Occurrences / featureGroups** | {} | {} | {:+d} *(213 sous-pieces moteurs -> 6 liens)* |".format(
            len((fus_audit or {}).get("components") or []),
            len(phys_audit.get("components") or []),
            len(phys_audit.get("components") or []) - len((fus_audit or {}).get("components") or []),
        ),
        "| **Joints / Liaisons** | {} (+{} as-built) | {} *(RigidGroups)* | - |".format(
            (fus_kin or {}).get("summary", {}).get("total_joints", 0),
            (fus_kin or {}).get("summary", {}).get("total_as_built_joints", 0),
            phys_kin.get("summary", {}).get("total_joints", 0),
        ),
        "| **Symetrie bilaterale OK** | {} / {} | {} / {} | - |".format(
            (fus_align or {}).get("summary", {}).get("symmetry_pairs_ok", 0),
            (fus_align or {}).get("summary", {}).get("symmetry_pairs_checked", 0),
            phys_align.get("summary", {}).get("symmetry_pairs_ok", 0),
            phys_align.get("summary", {}).get("symmetry_pairs_checked", 0),
        ),
        "| **Tenseurs d'inertie URDF** | Non extraits | **`{} / {}` corps** | Gain direct URDF/MJCF |".format(
            bodies_with_inertia, total_bodies
        ),
        "",
        "## 2. Artefacts STEP Connus (Hors Ecarts Fonctionnels)",
        "",
        c1_line,
        "- **`Carenage_Pectoral_Avant`** (`624` surfaces B-spline) : ecart d'integration OCCT connu (`~-11.4 %`).",
        "- **`Carenage_Dorsal_Arriere`** : exporte sans `MANIFOLD_SOLID_BREP` par Fusion (`surface`).",
        "- **`6` moteurs RobStride (`EL05`, `4x RS04`, `RS06`)** : regroupes proprement en `6` liens OEM calibres (`228.46 g`, `4x 1559.43 g`, `550.97 g` = **`7017.15 g`**) au lieu de `213` sous-pieces eclatees dans Fusion ; `inspect_body` evite sur ces `6` liens (bug OCCT `v0.9.47`).",
        "",
        "## 3. Evolutions CAO Reelles Realisees dans PhysCAD (`25/12/2026`)",
        "",
        rsd_info or "- *(Support_RSD30L5_5V_PA12CF non trouve)*",
        "- **Vis `D4184_Torso`** (`f5111.72` / `f5111.73`) : deplacees sur les `2` trous reels du PCB (jeu borniers `3.73 / 8.70 mm`).",
        "",
        "## 4. Top Ecarts de Masse par Piece Normalisee (Hors Sous-Pieces Moteurs)",
        "",
        "| Piece (nom canonique) | Fusion (g) | PhysCAD (g) | Delta (g) | % |",
        "| :--- | :---: | :---: | :---: | :---: |",
        "\n".join(delta_rows),
        "",
        "## 5. Preparation Export FreeCAD & URDF / MJCF",
        "",
        "- Manifeste v2 souverain : `Exports_CAO_DBot_PhysCAD/Bibliotheque_Composants_STEP/dbot_cad_manifest.json`.",
        "- Tous les composants (visibles + masques) conservent leur `folder_path`, visibilite, materiaux par corps et tenseurs `inertia` (hors `6` moteurs OEM lus depuis `catalog.json`).",
        "",
    ]
    return "\n".join(lines)


def build_generic_synthese_markdown(audit_data, sub_label="Tete_et_Cou", doc_name="Tete_Cou_Master (PhysCAD)", ver="0.9.48", cad_rev="v1"):
    """Genere une synthese metrologique Markdown OKF generique pour tout sous-assemblage hors Torse."""
    meta = audit_data.get("metadata") or {}
    summary = audit_data.get("assembly_summary") or {}
    comps = audit_data.get("components") or []
    total_mass_g = float(summary.get("total_mass_g") or 0.0)
    total_vol_cm3 = float(summary.get("total_volume_cm3") or 0.0)
    com = summary.get("center_of_mass_mm") or [0.0, 0.0, 0.0]
    pbb = summary.get("physical_components_bounding_box_mm") or {}
    pmin = pbb.get("min") or [0.0, 0.0, 0.0]
    pmax = pbb.get("max") or [0.0, 0.0, 0.0]
    psize = pbb.get("size") or [0.0, 0.0, 0.0]
    ts = str(meta.get("timestamp") or datetime.now().isoformat())
    date_iso = ts[:10]

    plaque_mass_g = sum(
        float(c.get("mass_g") or 0.0)
        for c in comps
        if "plaque_de_cou_interface_ref" in (c.get("component_name") or "").lower()
    )
    net_mass_g = total_mass_g - plaque_mass_g

    lines = [
        "---",
        "type: synthese_cao",
        "title: Synthese Metrologique et CAO - Tete et Cou D-Bot V2",
        "subsystem: {}".format(sub_label),
        "status: active",
        "superseded_by: \"\"",
        "cad_source: {}".format(doc_name),
        "cad_version: {}".format(cad_rev or "v1"),
        "updated: {}".format(date_iso),
        "depends_on:",
        "  - ./Audits/AUDIT_METROLOGIQUE_{}.json".format(sub_label),
        "---",
        "",
        "# Synthese Metrologique et CAO - Tete et Cou D-Bot V2",
        "",
        "> **Statut** : Document de reference metrologique valide par extraction CAO PhysCAD (v{})  ".format(ver),
        "> **Source de verite CAO** : `{}`  ".format(doc_name),
        "> **Date de l'audit** : {}  ".format(ts),
        "> **Fichier source** : `Exports_CAO_DBot_PhysCAD/02_Tete_et_Cou/Audits/AUDIT_METROLOGIQUE_{}.json`  ".format(sub_label),
        "> **Audits complementaires (`Audits/`)** : `AUDIT_CINEMATIQUE_{}.json`, `AUDIT_ALIGNEMENT_{}.json`".format(sub_label, sub_label),
        "",
        "---",
        "",
        "## 📑 Sommaire",
        "",
        "1. [Vue d'Ensemble et Masses](#1-vue-densemble-et-masses)",
        "2. [Dimensions Physiques Reelles](#2-dimensions-physiques-reelles)",
        "3. [Nomenclature Complete Auditée](#3-nomenclature-complete-auditee)",
        "",
        "---",
        "",
        "## 1. Vue d'Ensemble et Masses",
        "",
        "* **Masse totale assemblage `Tete_Cou_Master`** : **{:.2f} kg** ({:.2f} g, inclut `Plaque_de_Cou_Interface_Ref` {:.2f} g).".format(
            total_mass_g / 1000.0, total_mass_g, plaque_mass_g
        ),
        "* **Masse nette ajoutee au robot (hors `Plaque_de_Cou_Interface_Ref` deja dans le Torse)** : **{:.2f} kg** ({:.2f} g).".format(
            net_mass_g / 1000.0, net_mass_g
        ),
        "* **Volume total (composants hors OEM/keepouts)** : **{:.2f} cm3**.".format(total_vol_cm3),
        "* **Nombre d'entrees composants / instances** : **{}**.".format(len(comps)),
        "* **Centre de gravite global (CoM)** : X = **{:.2f} mm**, Y = **{:.2f} mm**, Z = **{:.2f} mm**.".format(
            com[0], com[1], com[2]
        ),
        "",
        "---",
        "",
        "## 2. Dimensions Physiques Reelles",
        "",
        "| Axe | Min (mm) | Max (mm) | Encombrement (mm) |",
        "| :--- | :---: | :---: | :---: |",
        "| **X (Avant/Arriere, visage +X)** | {:.2f} | {:.2f} | {:.2f} |".format(pmin[0], pmax[0], psize[0]),
        "| **Y (Gauche/Droite)** | {:.2f} | {:.2f} | {:.2f} |".format(pmin[1], pmax[1], psize[1]),
        "| **Z (Hauteur locale cou)** | {:.2f} | {:.2f} | {:.2f} |".format(pmin[2], pmax[2], psize[2]),
        "",
        "---",
        "",
        "## 3. Nomenclature Complete Auditee",
        "",
        "| Composant | Dossier | Materiau | Volume (cm3) | Masse (g) | BBox (X x Y x Z mm) |",
        "| :--- | :--- | :--- | :---: | :---: | :---: |",
    ]
    for c in sorted(comps, key=lambda x: float(x.get("mass_g") or 0.0), reverse=True):
        sz = (c.get("bounding_box_mm") or {}).get("size") or [0.0, 0.0, 0.0]
        lines.append(
            "| `{}` | `{}` | {} | {:.2f} | {:.2f} | {:.1f} x {:.1f} x {:.1f} |".format(
                c.get("component_name") or c.get("instance_name") or "?",
                c.get("folder_path") or "root",
                c.get("material") or "Unknown",
                float(c.get("volume_cm3") or 0.0),
                float(c.get("mass_g") or 0.0),
                float(sz[0]), float(sz[1]), float(sz[2]),
            )
        )
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Captures visuelles Vues_Ensemble (10 PNG)
# ---------------------------------------------------------------------------

def capture_assembly_snapshots(client, doc, live_doc, out_dir, preset=None, phys_bbox=None):
    snap_dir = os.path.join(out_dir, "Visual_Snapshots", "Vues_Ensemble")
    os.makedirs(snap_dir, exist_ok=True)
    preset = preset or ASSEMBLY_PRESETS["torse"]
    cam_mode = preset.get("camera_preset") or "torse"

    # Masquer esquisses et plans temporairement (sans sauvegarder)
    sk_pl_ids = [f["id"] for f in (live_doc.get("timeline") or []) if f.get("type") in ("sketch", "plane")]
    comps = live_doc.get("components") or []
    shell_names = set(preset.get("shell_hide_names") or [])
    shell_cids = [x["id"] for x in comps if x.get("name") in shell_names]
    shell_init_vis = {x["id"]: x.get("visible", True) for x in comps if x["id"] in shell_cids}
    shell_body_ids = list(preset.get("shell_hide_bodies") or [])
    live_body_vis = {b["id"]: bool(b.get("visible", True)) for b in (live_doc.get("bodies") or []) if b.get("id") in shell_body_ids}

    try:
        if sk_pl_ids:
            client.call("view_setVisibility", {"ids": sk_pl_ids, "visible": False})
        if shell_cids:
            client.call("view_setVisibility", {"components": shell_cids, "visible": True})
        if shell_body_ids:
            client.call("view_setVisibility", {"ids": shell_body_ids, "visible": True})

        def snap(fname, pos, tgt):
            client.call("view_camera", {"position": pos, "target": tgt, "animate": False})
            res = client.call("view_capture", {"width": 1280, "height": 960})
            for it in (res.get("content") or []):
                if isinstance(it, dict) and it.get("type") == "image" and it.get("data"):
                    p = os.path.join(snap_dir, fname)
                    with open(p, "wb") as f:
                        f.write(base64.b64decode(it["data"]))
                    print("  SNAP: {}".format(fname))
                    return True
            return False

        if cam_mode == "torse":
            tgt = [55.0, 9.0, 1130.0]
            views_ext = [
                ("01_vue_face.png",             [-1180.0,    9.0, 1130.0]),
                ("02_vue_arriere.png",          [ 1290.0,    9.0, 1130.0]),
                ("03_vue_dessus.png",           [   56.0,    9.0, 2380.0]),
                ("04_vue_dessous.png",          [   56.0,    9.0, -140.0]),
                ("05_vue_profil_droit.png",     [   55.0, -1240.0, 1130.0]),
                ("06_vue_profil_gauche.png",    [   55.0,  1260.0, 1130.0]),
                ("07_vue_isometrique.png",      [ -830.0,  -870.0, 1590.0]),
                ("08_vue_iso_avant_gauche.png", [ -830.0,   890.0, 1590.0]),
            ]
            views_int = [
                ("09_vue_interne_squelette_iso.png", [-830.0, -870.0, 1590.0]),
                ("10_vue_interne_profil.png",        [  55.0, -1240.0, 1130.0]),
            ]
            reset_pos = [-830.0, -870.0, 1590.0]
        else:
            bmin = (phys_bbox or {}).get("min") or [-80.0, -80.0, 0.0]
            bmax = (phys_bbox or {}).get("max") or [120.0, 80.0, 220.0]
            bsz = (phys_bbox or {}).get("size") or [200.0, 160.0, 220.0]
            tgt = [round(0.5 * (bmin[i] + bmax[i]), 2) for i in range(3)]
            dist = round(max(bsz) * 2.6, 1)
            d_iso = round(dist * 0.72, 1)
            z_iso = round(dist * 0.35, 1)
            # Visage oriente vers +X pour Tete_Cou_Master
            views_ext = [
                ("01_vue_face.png",             [tgt[0] + dist,  tgt[1],        tgt[2]]),
                ("02_vue_arriere.png",          [tgt[0] - dist,  tgt[1],        tgt[2]]),
                ("03_vue_dessus.png",           [tgt[0] + 1.0,   tgt[1],        tgt[2] + dist]),
                ("04_vue_dessous.png",          [tgt[0] + 1.0,   tgt[1],        tgt[2] - dist]),
                ("05_vue_profil_droit.png",     [tgt[0],         tgt[1] - dist, tgt[2]]),
                ("06_vue_profil_gauche.png",    [tgt[0],         tgt[1] + dist, tgt[2]]),
                ("07_vue_isometrique.png",      [tgt[0] + d_iso, tgt[1] - d_iso, tgt[2] + z_iso]),
                ("08_vue_iso_avant_gauche.png", [tgt[0] + d_iso, tgt[1] + d_iso, tgt[2] + z_iso]),
            ]
            views_int = [
                ("09_vue_interne_squelette_iso.png", [tgt[0] + d_iso, tgt[1] - d_iso, tgt[2] + z_iso]),
                ("10_vue_interne_profil.png",        [tgt[0],         tgt[1] - dist, tgt[2]]),
            ]
            reset_pos = [tgt[0] + d_iso, tgt[1] - d_iso, tgt[2] + z_iso]

        for fn, pos in views_ext:
            snap(fn, pos, tgt)

        if shell_cids:
            client.call("view_setVisibility", {"components": shell_cids, "visible": False})
        if shell_body_ids:
            client.call("view_setVisibility", {"ids": shell_body_ids, "visible": False})
        for fn, pos in views_int:
            snap(fn, pos, tgt)
    finally:
        if shell_cids:
            for cid, vis in shell_init_vis.items():
                try:
                    client.call("view_setVisibility", {"components": [cid], "visible": bool(vis)})
                except PhysCADMCPError:
                    pass
        if shell_body_ids:
            for bid, vis in live_body_vis.items():
                try:
                    client.call("view_setVisibility", {"ids": [bid], "visible": bool(vis)})
                except PhysCADMCPError:
                    pass
        try:
            client.call("view_camera", {"position": reset_pos, "target": tgt, "animate": False})
        except PhysCADMCPError:
            pass


# ---------------------------------------------------------------------------
# Programme principal
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Audit complet PhysCAD (multi-assemblages torse / tete).")
    parser.add_argument("--sub", default="torse", choices=sorted(ASSEMBLY_PRESETS.keys()))
    parser.add_argument("--master", default=None)
    parser.add_argument("--out-root", default=DEFAULT_OUT_ROOT)
    parser.add_argument("--sub-label", default=None)
    parser.add_argument("--folder-prefix", default=None)
    parser.add_argument("--fusion-audit-dir", default=None)
    parser.add_argument("--cad-rev", default="v1")
    parser.add_argument("--skip-snapshots", action="store_true")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=47173)
    args = parser.parse_args()

    preset = ASSEMBLY_PRESETS[args.sub]
    master_path = args.master or preset["master"]
    sub_label = args.sub_label or preset["sub_label"]
    folder_prefix = args.folder_prefix or preset["folder_prefix"]
    fusion_audit_dir = preset["fusion_audit_dir"] if args.fusion_audit_dir is None else args.fusion_audit_dir

    out_dir = os.path.join(args.out_root, folder_prefix)
    aud_dir = os.path.join(out_dir, "Audits")
    os.makedirs(aud_dir, exist_ok=True)

    print("=== 1. Chargement Master ({}) sur disque ===".format(args.sub))
    with open(master_path, "r", encoding="utf-8") as f:
        disk_doc = json.load(f)
    master_mib = os.path.getsize(master_path) / (1024.0 * 1024.0)
    by_comp = build_component_map(disk_doc)
    fgs = disk_doc.get("featureGroups") or []
    features = disk_doc.get("features") or []
    print("  Master: {:.2f} MiB | {} featureGroups | {} features".format(master_mib, len(fgs), len(features)))

    print("\n=== 2. Connexion PhysCAD MCP ===")
    client = PhysCADMCPClient(host=args.host, port=args.port, timeout=120.0)
    client.initialize()
    ver = client.version()
    tabs = client.call("tab_list", {})
    master_name = os.path.splitext(os.path.basename(master_path))[0]
    active_tab = next((t for t in (tabs.get("tabs") or []) if t.get("id") == tabs.get("active")), {})
    if active_tab.get("path") != master_path and active_tab.get("name") != master_name:
        client.call("document_open", {"path": master_path})
    live_doc = client.call("document_get", {})
    print("  PhysCAD {} | actif: {} | {} corps live".format(ver, live_doc.get("name"), len(live_doc.get("bodies") or [])))

    # Indexer corps live par base feature id
    live_bodies_by_feat = {}
    for b in live_doc.get("bodies") or []:
        bid = b.get("id") or ""
        base_fid = bid.split(".")[0]
        live_bodies_by_feat.setdefault(base_fid, []).append(b)

    # Parametres utilisateur
    user_params = []
    try:
        pr = client.call("parameters_export", {"format": "json", "text": True})
        raw_txt = pr.get("text") if isinstance(pr, dict) else None
        if raw_txt:
            parsed_p = json.loads(raw_txt)
            if isinstance(parsed_p, list):
                user_params = parsed_p
            elif isinstance(parsed_p, dict):
                user_params = parsed_p.get("parameters") or []
    except Exception:
        user_params = []

    print("\n=== 3. Inspection des {} featureGroups (0 inspect sur EL05/RS04/RS06) ===".format(len(fgs)))
    components_out = []
    holes_global = {
        "dowel_pins_dia_3mm": [],
        "countersinks_90deg_fhc_m4": [],
        "clearance_holes_m4_dia_4_5mm": [],
        "clearance_holes_m5_dia_5_5mm": [],
        "large_bores": [],
    }
    bom = {}
    all_bboxes = []
    weighted_com = [0.0, 0.0, 0.0]
    total_mass_g = 0.0
    total_vol_cm3 = 0.0
    mat_by_id = {m.get("id"): m for m in (disk_doc.get("materials") or []) if isinstance(m, dict) and m.get("id")}
    covered_base_fids = set()

    inspected_struct = 0
    inspected_summary = 0
    skipped_robstride = 0

    for idx, fg in enumerate(fgs, 1):
        lk = fg.get("link") or {}
        link_path = lk.get("path") or ""
        root_cid = lk.get("root") or ""
        disp_name = get_fg_display_name(fg, by_comp)
        folder_path = resolve_folder_path(by_comp.get(root_cid, {}).get("parent") if root_cid in by_comp else "", by_comp)
        is_hw = is_hardware_or_actuator(disp_name, link_path)
        is_elec = is_electronics_name(disp_name)
        is_rob = is_robstride_link(link_path)
        sensor_key = sensor_key_from_link(link_path, disp_name)
        root_vis = is_component_tree_visible(root_cid, by_comp) if root_cid else True

        for fid in (fg.get("items") or []):
            covered_base_fids.add(str(fid).split(".")[0])

        # Cas 1 : Moteur OEM RobStride (ZERO inspect_body -> lecture catalog/metriques + moves)
        if is_rob:
            model = robstride_model_from_path(link_path)
            rm = ROBSTRIDE_METRICS.get(model or "", {})
            moves, _ = collect_fg_moves(fg, features)
            m4 = compose_moves_to_mat4(moves)
            orig, x_ax, y_ax, z_ax = mat4_to_frame(m4)
            wbb = transform_bbox_mm(rm["local_bbox_min"], rm["local_bbox_max"], orig, x_ax, y_ax, z_ax)
            wcom = [round(v, 2) for v in apply_rigid_transform(rm["local_com"], x_ax, y_ax, z_ax, orig)]
            mass_g = float(rm["mass_g"])
            vol_cm3 = float(rm["volume_cm3"])
            comp_entry = {
                "instance_name": disp_name,
                "component_name": disp_name,
                "part_number": "{}_RobStride".format(model),
                "description": "STEP officiel constructeur calibre D-Bot",
                "folder_path": folder_path,
                "material": "RobStride {} (calibre)".format(model),
                "is_container": False,
                "is_hardware_or_actuator": True,
                "is_oem_motor": True,
                "bom_unit_quantity": 1,
                "mass_g": round(mass_g, 2),
                "volume_cm3": round(vol_cm3, 3),
                "center_of_mass_mm": wcom,
                "bounding_box_mm": wbb,
                "bodies": [{
                    "name": "{}_RobStride".format(model),
                    "is_visible": root_vis,
                    "volume_cm3": round(vol_cm3, 3),
                    "mass_g": round(mass_g, 2),
                    "center_of_mass_mm": wcom,
                    "bounding_box_mm": wbb,
                    "material": "RobStride {} (calibre)".format(model),
                    "density_g_cm3": rm["density_g_cm3"],
                    "inertia_g_mm2": None,
                    "faces_count": 0,
                }],
                "hole_features": [],
                "cylindrical_faces": [],
                "conical_faces": [],
            }
            components_out.append(comp_entry)
            total_mass_g += mass_g
            total_vol_cm3 += vol_cm3
            for i in range(3):
                weighted_com[i] += mass_g * wcom[i]
            if root_vis:
                all_bboxes.append(wbb)
            bom_k = "{}_RobStride".format(model)
            bom.setdefault(bom_k, {"component_name": bom_k, "part_number": bom_k, "quantity": 0, "occurrences_count": 0})
            bom[bom_k]["quantity"] += 1
            bom[bom_k]["occurrences_count"] += 1
            skipped_robstride += 1
            continue

        # Cas 2 : Toutes les autres pieces liees (et capteurs simplifies)
        fg_items = list(fg.get("items") or [])
        fg_bodies = []
        for fid in fg_items:
            fg_bodies.extend(live_bodies_by_feat.get(fid, []))

        want_faces = (not is_hw) and (not is_elec) and (sensor_key is None)
        comp_bodies_out = []
        comp_cyls = []
        comp_cones = []
        comp_mass = 0.0
        comp_vol_cm3 = 0.0
        comp_wcom = [0.0, 0.0, 0.0]
        comp_mats = set()

        for b in fg_bodies:
            bid = b.get("id")
            try:
                if want_faces and len(fg_bodies) <= 12:
                    ib = client.call("inspect_body", {"body": bid, "edges": False, "maxFaces": 500})
                    inspected_struct += 1
                else:
                    ib = client.call("inspect_body", {"body": bid, "summary": True})
                    inspected_summary += 1
            except PhysCADMCPError as err:
                print("  [WARN] inspect_body {} ({}) : {}".format(bid, disp_name, err))
                continue

            mp = ib.get("massProps") or {}
            vol_mm3 = float(mp.get("volume") or 0.0)
            vol_cm3 = vol_mm3 / 1000.0
            mass_g = float(ib.get("mass") or 0.0)
            com_b = mp.get("centerOfMass") or [0.0, 0.0, 0.0]
            bb_b = mp.get("bbox")
            bb_fmt = None
            if bb_b and bb_b.get("min") and bb_b.get("max"):
                mn = [round(float(v), 2) for v in bb_b["min"]]
                mx = [round(float(v), 2) for v in bb_b["max"]]
                sz = [round(mx[i] - mn[i], 2) for i in range(3)]
                bb_fmt = {"min": mn, "max": mx, "size": sz}

            mat_id = ib.get("material")
            mat_name = mat_by_id.get(mat_id, {}).get("name") if mat_id else None
            mat_rho = mat_by_id.get(mat_id, {}).get("density") if mat_id else None
            if not mat_name:
                mat_name = str(mat_id or "Unknown")
            comp_mats.add(mat_name)

            comp_bodies_out.append({
                "id": bid,
                "name": ib.get("name") or b.get("name") or bid,
                "is_visible": bool(b.get("visible", True)),
                "volume_cm3": round(vol_cm3, 3),
                "mass_g": round(mass_g, 2),
                "center_of_mass_mm": [round(float(v), 2) for v in com_b],
                "bounding_box_mm": bb_fmt,
                "material": mat_name,
                "density_g_cm3": mat_rho,
                "inertia_g_mm2": mp.get("inertia"),
                "faces_count": int(b.get("faces") or len(ib.get("faces") or [])),
            })
            comp_mass += mass_g
            comp_vol_cm3 += vol_cm3
            for i in range(3):
                comp_wcom[i] += mass_g * float(com_b[i])

            if want_faces and ib.get("faces"):
                c_fc, k_fc = extract_faces_info(ib)
                comp_cyls.extend(c_fc)
                comp_cones.extend(k_fc)

        comp_bb = union_bboxes([b["bounding_box_mm"] for b in comp_bodies_out if b.get("bounding_box_mm")])
        if comp_mass > 1e-6:
            final_com = [round(comp_wcom[i] / comp_mass, 3) for i in range(3)]
        elif comp_vol_cm3 > 1e-6:
            vol_wcom = [0.0, 0.0, 0.0]
            for b in comp_bodies_out:
                bv = float(b.get("volume_cm3") or 0.0)
                bc = b.get("center_of_mass_mm") or [0.0, 0.0, 0.0]
                for i in range(3):
                    vol_wcom[i] += bv * float(bc[i])
            final_com = [round(vol_wcom[i] / comp_vol_cm3, 3) for i in range(3)]
        else:
            final_com = [round(0.5 * (comp_bb["min"][i] + comp_bb["max"][i]), 3) for i in range(3)]

        mat_label = next(iter(comp_mats)) if len(comp_mats) == 1 else "Unknown"
        pnum = normalize_part_name(disp_name)
        desc = ""
        if sensor_key:
            sm = SENSOR_CALIBRATED_METRICS[sensor_key]
            comp_mass = float(sm["mass_g"])
            mat_label = sm["material"]
            pnum = sm["part_number"]
            desc = sm["description"]
        else:
            m_ref = re.search(r"\[([A-Za-z0-9_-]{6,})\]", disp_name)
            if m_ref:
                pnum = m_ref.group(1)

        comp_entry = {
            "instance_name": disp_name,
            "component_name": disp_name,
            "part_number": pnum,
            "description": desc,
            "folder_path": folder_path,
            "material": mat_label,
            "is_container": False,
            "is_hardware_or_actuator": is_hw or (sensor_key is not None),
            "bom_unit_quantity": 1,
            "mass_g": round(comp_mass, 2),
            "volume_cm3": round(comp_vol_cm3, 3),
            "center_of_mass_mm": final_com,
            "bounding_box_mm": comp_bb,
            "bodies": comp_bodies_out,
            "hole_features": [],
            "cylindrical_faces": comp_cyls[:200],
            "conical_faces": comp_cones[:200],
        }
        components_out.append(comp_entry)

        if want_faces and (comp_cyls or comp_cones):
            bk = classify_holes_from_faces(comp_cyls, comp_cones, disp_name, disp_name)
            for k, arr in bk.items():
                holes_global[k].extend(arr)

        if root_vis:
            total_mass_g += comp_mass
            total_vol_cm3 += comp_vol_cm3
            for i in range(3):
                weighted_com[i] += comp_mass * final_com[i]
            if comp_bb["size"] != [0.0, 0.0, 0.0]:
                all_bboxes.append(comp_bb)

        bom_k = pnum
        bom.setdefault(bom_k, {"component_name": normalize_part_name(disp_name), "part_number": bom_k, "quantity": 0, "occurrences_count": 0})
        bom[bom_k]["quantity"] += 1
        bom[bom_k]["occurrences_count"] += 1

        if idx % 50 == 0 or idx == len(fgs):
            print("  [{:3d}/{:3d}] struct={} summary={} robstride={}".format(idx, len(fgs), inspected_struct, inspected_summary, skipped_robstride))

    # Cas 3 : Corps natifs & maillages PLY hors featureGroups (indispensable pour Tete_Cou_Master)
    native_bodies = []
    for b in live_doc.get("bodies") or []:
        bid = str(b.get("id") or "")
        base_fid = bid.split(".")[0]
        if base_fid in covered_base_fids:
            continue
        cid = b.get("component") or "root"
        if not is_component_tree_visible(cid, by_comp):
            continue
        if b.get("visible") is False:
            continue
        comp_nm = (by_comp.get(cid) or {}).get("name") or cid
        body_nm = b.get("name") or bid
        if is_excluded_virtual_body(comp_nm, body_nm):
            continue
        native_bodies.append(b)

    if native_bodies:
        print("\n=== 3b. Inspection des {} corps natifs / PLY hors featureGroups ===".format(len(native_bodies)))
        for b in native_bodies:
            bid = b.get("id")
            cid = b.get("component") or "root"
            comp_nm = (by_comp.get(cid) or {}).get("name") or cid
            body_nm = b.get("name") or bid
            folder_path = resolve_folder_path(
                by_comp.get(cid, {}).get("parent") if cid in by_comp else "", by_comp
            ) if cid != "root" else "root"
            if cid != "root" and comp_nm and comp_nm != body_nm and not folder_path:
                folder_path = comp_nm
            is_mesh = (body_nm.lower().startswith(("coque_avant_", "coque_arriere_", "anneau_tpu"))) or int(b.get("faces") or 0) > 1000
            try:
                if not is_mesh:
                    ib = client.call("inspect_body", {"body": bid, "edges": False, "maxFaces": 500})
                    inspected_struct += 1
                else:
                    ib = client.call("inspect_body", {"body": bid, "summary": True})
                    inspected_summary += 1
            except PhysCADMCPError as err:
                print("  [WARN] inspect_body natif {} ({}) : {}".format(bid, body_nm, err))
                continue

            mp = ib.get("massProps") or {}
            vol_cm3 = float(mp.get("volume") or 0.0) / 1000.0
            mass_g = float(ib.get("mass") or 0.0)
            com_b = [round(float(v), 2) for v in (mp.get("centerOfMass") or [0.0, 0.0, 0.0])]
            bb_b = mp.get("bbox")
            bb_fmt = {"min": [0.0, 0.0, 0.0], "max": [0.0, 0.0, 0.0], "size": [0.0, 0.0, 0.0]}
            if bb_b and bb_b.get("min") and bb_b.get("max"):
                mn = [round(float(v), 2) for v in bb_b["min"]]
                mx = [round(float(v), 2) for v in bb_b["max"]]
                sz = [round(mx[i] - mn[i], 2) for i in range(3)]
                bb_fmt = {"min": mn, "max": mx, "size": sz}

            mat_id = ib.get("material")
            mat_name = mat_by_id.get(mat_id, {}).get("name") if mat_id else None
            mat_rho = mat_by_id.get(mat_id, {}).get("density") if mat_id else None
            if not mat_name:
                mat_name = str(mat_id or "Unknown")

            disp_nm = ib.get("name") or body_nm
            is_hw = is_hardware_or_actuator(disp_nm) or ("roulement" in disp_nm.lower())
            cyls, cones = extract_faces_info(ib) if (not is_mesh and ib.get("faces")) else ([], [])
            if cyls or cones:
                bk = classify_holes_from_faces(cyls, cones, disp_nm, disp_nm)
                for k, arr in bk.items():
                    holes_global[k].extend(arr)

            comp_entry = {
                "instance_name": disp_nm,
                "component_name": disp_nm,
                "part_number": normalize_part_name(disp_nm),
                "description": "Corps natif PhysCAD" if not is_mesh else "Maillage PLY importe PhysCAD",
                "folder_path": folder_path,
                "material": mat_name,
                "is_container": False,
                "is_hardware_or_actuator": is_hw,
                "bom_unit_quantity": 1,
                "mass_g": round(mass_g, 2),
                "volume_cm3": round(vol_cm3, 3),
                "center_of_mass_mm": com_b,
                "bounding_box_mm": bb_fmt,
                "bodies": [{
                    "id": bid,
                    "name": disp_nm,
                    "is_visible": True,
                    "volume_cm3": round(vol_cm3, 3),
                    "mass_g": round(mass_g, 2),
                    "center_of_mass_mm": com_b,
                    "bounding_box_mm": bb_fmt,
                    "material": mat_name,
                    "density_g_cm3": mat_rho,
                    "inertia_g_mm2": mp.get("inertia"),
                    "faces_count": int(b.get("faces") or len(ib.get("faces") or [])),
                }],
                "hole_features": [],
                "cylindrical_faces": cyls[:200],
                "conical_faces": cones[:200],
            }
            components_out.append(comp_entry)
            total_mass_g += mass_g
            total_vol_cm3 += vol_cm3
            for i in range(3):
                weighted_com[i] += mass_g * com_b[i]
            if bb_fmt["size"] != [0.0, 0.0, 0.0]:
                all_bboxes.append(bb_fmt)

            bom_k = normalize_part_name(disp_nm)
            bom.setdefault(bom_k, {"component_name": bom_k, "part_number": bom_k, "quantity": 0, "occurrences_count": 0})
            bom[bom_k]["quantity"] += 1
            bom[bom_k]["occurrences_count"] += 1

    global_com = [round(weighted_com[i] / total_mass_g, 3) for i in range(3)] if total_mass_g > 0 else [0.0, 0.0, 0.0]
    phys_bbox = union_bboxes(all_bboxes)
    phys_bbox["physical_height_mm"] = phys_bbox["size"][2]
    doc_display = "{} (PhysCAD)".format(master_name)

    audit_data = {
        "metadata": {
            "document_name": doc_display,
            "timestamp": datetime.now().isoformat(),
            "units": {"length": "mm", "mass": "g", "volume": "cm3", "angle": "deg"},
            "generator": "08_audit_physcad.py",
            "physcad_version": ver,
            "subassembly": args.sub,
        },
        "assembly_summary": {
            "total_mass_g": round(total_mass_g, 2),
            "total_volume_cm3": round(total_vol_cm3, 2),
            "center_of_mass_mm": global_com,
            "bounding_box_mm": phys_bbox,
            "physical_components_bounding_box_mm": phys_bbox,
        },
        "user_parameters": user_params,
        "components": components_out,
        "holes_summary": holes_global,
        "hardware_bom": bom,
    }

    metro_path = os.path.join(aud_dir, "AUDIT_METROLOGIQUE_{}.json".format(sub_label))
    with open(metro_path, "w", encoding="utf-8") as f:
        json.dump(audit_data, f, indent=2, ensure_ascii=False)
    print("\n  OK AUDIT_METROLOGIQUE : {} ({:.2f} kg)".format(metro_path, total_mass_g / 1000.0))

    # Synthese Markdown (specifique Torse vs generique pour autres assemblages)
    if args.sub == "torse":
        synth_md = metrology_markdown.build_markdown_summary(audit_data, sub_label=sub_label, doc_folder_rel=sub_label)
        synth_md = synth_md.replace("extraction CAO Fusion 360", "extraction CAO PhysCAD (v{})".format(ver))
    else:
        synth_md = build_generic_synthese_markdown(audit_data, sub_label=sub_label, doc_name=doc_display, ver=ver, cad_rev=args.cad_rev)
    synth_path = os.path.join(aud_dir, "SYNTHESE_METROLOGIQUE_{}.md".format(sub_label))
    with open(synth_path, "w", encoding="utf-8") as f:
        f.write(synth_md)
    print("  OK SYNTHESE_METROLOGIQUE : {}".format(synth_path))

    # Audit cinematique
    kin_data = build_kinematic_audit(disk_doc, sub_label, master_name)
    kin_path = os.path.join(aud_dir, "AUDIT_CINEMATIQUE_{}.json".format(sub_label))
    with open(kin_path, "w", encoding="utf-8") as f:
        json.dump(kin_data, f, indent=2, ensure_ascii=False)
    print("  OK AUDIT_CINEMATIQUE : {} ({} joints)".format(kin_path, kin_data["summary"]["total_joints"]))

    # Audit alignement
    align_data = build_alignment_audit(audit_data, sub_label, master_name)
    align_path = os.path.join(aud_dir, "AUDIT_ALIGNEMENT_{}.json".format(sub_label))
    with open(align_path, "w", encoding="utf-8") as f:
        json.dump(align_data, f, indent=2, ensure_ascii=False)
    print("  OK AUDIT_ALIGNEMENT : {} (sym {}/{})".format(
        align_path, align_data["summary"]["symmetry_pairs_ok"], align_data["summary"]["symmetry_pairs_checked"]
    ))

    # Comparateur Fusion vs PhysCAD (uniquement si archive Fusion disponible)
    if fusion_audit_dir and os.path.isdir(fusion_audit_dir):
        fus_metro_p = os.path.join(fusion_audit_dir, "AUDIT_METROLOGIQUE_{}.json".format(sub_label))
        fus_kin_p = os.path.join(fusion_audit_dir, "AUDIT_CINEMATIQUE_{}.json".format(sub_label))
        fus_align_p = os.path.join(fusion_audit_dir, "AUDIT_ALIGNEMENT_{}.json".format(sub_label))
        fus_audit = json.load(open(fus_metro_p, encoding="utf-8")) if os.path.exists(fus_metro_p) else None
        fus_kin = json.load(open(fus_kin_p, encoding="utf-8")) if os.path.exists(fus_kin_p) else None
        fus_align = json.load(open(fus_align_p, encoding="utf-8")) if os.path.exists(fus_align_p) else None
        cmp_md = build_comparison_md(audit_data, fus_audit, kin_data, fus_kin, align_data, fus_align, master_mib)
        cmp_path = os.path.join(aud_dir, "COMPARE_Fusion_vs_PhysCAD_{}.md".format(sub_label))
        with open(cmp_path, "w", encoding="utf-8") as f:
            f.write(cmp_md)
        print("  OK COMPARE_Fusion_vs_PhysCAD : {}".format(cmp_path))

    # Captures visuelles Vues_Ensemble (10 PNG)
    if not args.skip_snapshots:
        print("\n=== 4. Captures visuelles Vues_Ensemble (10 PNG) ===")
        capture_assembly_snapshots(client, disk_doc, live_doc, out_dir, preset=preset, phys_bbox=phys_bbox)

    print("\nTERMINE | Total masse : {:.2f} g | BBox Z : {} mm".format(total_mass_g, phys_bbox["physical_height_mm"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
