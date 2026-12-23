# -*- coding: utf-8 -*-
"""
geometry_math.py — Conversions rigides 3D et mapping materiaux D-Bot (Fusion -> PhysCAD).

Pure Python stdlib (zero dependance externe).
"""

import math
import re

# Densites apparentes FDM et references D-Bot alignees sur ApplyPA12CFMaterials.py
DBOT_CUSTOM_MATERIALS = [
    ("infill 30%", 0.75, 2.8, 0.35, 45.0, "#2c313a", "PA12-CF FDM Infill 30% Gyroide"),
    ("coque 5mm", 0.70, 2.5, 0.35, 40.0, "#31363f", "PA12-CF FDM Coque 5mm Infill 15%"),
    ("cosmetique", 0.56, 1.9, 0.35, 32.0, "#3a404c", "PA12-CF FDM Cosmetique Infill 15%"),
]

FR_MATERIAL_ALIASES = {
    "acier": ("steel-1018", 7.85, 200.0, 0.30, 250.0, "#8f98a3", "Steel"),
    "acier inox": ("stainless-304", 8.00, 193.0, 0.29, 215.0, "#c8ced4", "Stainless Steel"),
    "acier inoxydable": ("stainless-304", 8.00, 193.0, 0.29, 215.0, "#c8ced4", "Stainless Steel"),
    "aluminium": ("aluminum-6061", 2.70, 69.0, 0.33, 276.0, "#d4d8dd", "Aluminum"),
    "aluminium 6060": ("aluminum-6061", 2.70, 69.0, 0.33, 190.0, "#d4d8dd", "Aluminum 6060"),
    "aluminium 6061": ("aluminum-6061", 2.70, 69.0, 0.33, 276.0, "#d4d8dd", "Aluminum 6061"),
    "aluminium 7075": ("aluminum-7075", 2.81, 71.7, 0.33, 503.0, "#cfd5dc", "Aluminum 7075-T6"),
    "plastique abs": ("abs", 1.04, 2.2, 0.35, 40.0, "#5c6370", "ABS"),
    "laiton": ("brass-360", 8.50, 100.0, 0.34, 200.0, "#d4af37", "Brass"),
    "cuivre": ("copper-110", 8.96, 117.0, 0.34, 70.0, "#b87333", "Copper"),
    "titane": ("titanium-6al4v", 4.43, 114.0, 0.34, 880.0, "#a0a4a8", "Titanium"),
    "tpu": ("tpu-95a", 1.21, 0.05, 0.48, 25.0, "#2b2b2b", "TPU 95A"),
    "tpu 95a": ("tpu-95a", 1.21, 0.05, 0.48, 25.0, "#2b2b2b", "TPU 95A"),
}


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ]


def _norm(v):
    return math.sqrt(_dot(v, v))


def _normalize(v, fallback=(0.0, 0.0, 1.0)):
    n = _norm(v)
    if n < 1e-12:
        return list(fallback)
    return [v[0] / n, v[1] / n, v[2] / n]


def orthonormalize_frame(x_axis, y_axis, z_axis=None):
    """Orthogonalise un repere 3D (Gram-Schmidt) pour obtenir une rotation propre det = +1."""
    x = _normalize(x_axis, (1.0, 0.0, 0.0))
    proj = _dot(y_axis, x)
    y_raw = [y_axis[i] - proj * x[i] for i in range(3)]
    y = _normalize(y_raw, (0.0, 1.0, 0.0))
    z = _cross(x, y)
    if z_axis is not None and _dot(z, z_axis) < 0:
        # Si le repere d'entree etait gauche, evite de retourner silencieusement l'axe
        z = _normalize(z_axis, (0.0, 0.0, 1.0))
    else:
        z = _normalize(z, (0.0, 0.0, 1.0))
    return x, y, z


def rotation_matrix_to_axis_angle(x_axis, y_axis, z_axis):
    """Convertit un repere 3D (colonnes X, Y, Z de R) en (axis_unit, angle_deg).

    Gere proprement les singularites angle ~ 0 deg et angle ~ 180 deg.
    """
    x, y, z = orthonormalize_frame(x_axis, y_axis, z_axis)
    # Matrice R dont les colonnes sont x, y, z
    r00, r01, r02 = x[0], y[0], z[0]
    r10, r11, r12 = x[1], y[1], z[1]
    r20, r21, r22 = x[2], y[2], z[2]

    trace = r00 + r11 + r22
    cos_theta = max(-1.0, min(1.0, (trace - 1.0) * 0.5))
    angle_rad = math.acos(cos_theta)

    if angle_rad < 1e-8:
        return [0.0, 0.0, 1.0], 0.0

    if math.pi - angle_rad < 1e-5:
        # Singularite 180 deg : extraction depuis diag((R + I) / 2)
        ax_sq = max(0.0, (r00 + 1.0) * 0.5)
        ay_sq = max(0.0, (r11 + 1.0) * 0.5)
        az_sq = max(0.0, (r22 + 1.0) * 0.5)
        if ax_sq >= ay_sq and ax_sq >= az_sq:
            ax = math.sqrt(ax_sq)
            ay = ((r01 + r10) * 0.25) / ax if ax > 1e-12 else 0.0
            az = ((r02 + r20) * 0.25) / ax if ax > 1e-12 else 0.0
        elif ay_sq >= az_sq:
            ay = math.sqrt(ay_sq)
            ax = ((r01 + r10) * 0.25) / ay if ay > 1e-12 else 0.0
            az = ((r12 + r21) * 0.25) / ay if ay > 1e-12 else 0.0
        else:
            az = math.sqrt(az_sq)
            ax = ((r02 + r20) * 0.25) / az if az > 1e-12 else 0.0
            ay = ((r12 + r21) * 0.25) / az if az > 1e-12 else 0.0
        return _normalize([ax, ay, az]), 180.0

    denom = 2.0 * math.sin(angle_rad)
    axis = [
        (r21 - r12) / denom,
        (r02 - r20) / denom,
        (r10 - r01) / denom,
    ]
    return _normalize(axis), math.degrees(angle_rad)


def rotate_point_axis_angle(point, axis, angle_deg):
    """Formule de Rodrigues pour tests unitaires et controles."""
    if abs(angle_deg) < 1e-9:
        return list(point)
    k = _normalize(axis)
    theta = math.radians(angle_deg)
    c = math.cos(theta)
    s = math.sin(theta)
    kxp = _cross(k, point)
    kdp = _dot(k, point)
    return [
        point[i] * c + kxp[i] * s + k[i] * kdp * (1.0 - c)
        for i in range(3)
    ]


def apply_rigid_transform(point_mm, x_axis, y_axis, z_axis, origin_mm):
    """Transforme un point local vers le repere monde : p_w = R * p_l + t."""
    return [
        x_axis[i] * point_mm[0] + y_axis[i] * point_mm[1] + z_axis[i] * point_mm[2] + origin_mm[i]
        for i in range(3)
    ]


def distance_mm(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def axis_alignment_abs(a, b):
    """Retourne |cos(angle(a, b))| entre deux vecteurs."""
    na = _normalize(a)
    nb = _normalize(b)
    return abs(_dot(na, nb))


def slug_material_id(name):
    s = re.sub(r"[^a-z0-9]+", "_", (name or "custom").lower()).strip("_")
    return "dbot_{}".format(s[:48] or "custom")


def map_fusion_material(
    material_name,
    density_g_cm3=None,
    youngs_gpa=None,
    poisson_ratio=None,
    yield_mpa=None,
    color_hex=None,
    roughness=None,
):
    """Retourne un dictionnaire pret pour l'outil MCP material_add de PhysCAD."""
    raw = str(material_name or "Unknown").strip()
    low = raw.lower()

    # 1. Materiaux D-Bot PA12-CF calibres FDM
    for needle, def_rho, def_e, def_nu, def_sy, def_col, label in DBOT_CUSTOM_MATERIALS:
        if needle in low:
            rho = float(density_g_cm3) if density_g_cm3 and density_g_cm3 > 0 else def_rho
            return {
                "id": slug_material_id(label),
                "name": raw if raw else label,
                "base": "nylon-pa12",
                "category": "Composite",
                "density": round(rho, 4),
                "youngsModulus": round(float(youngs_gpa) if youngs_gpa else def_e, 4),
                "poissonRatio": round(float(poisson_ratio) if poisson_ratio else def_nu, 4),
                "yieldStrength": round(float(yield_mpa) if yield_mpa else def_sy, 3),
                "color": color_hex or def_col,
                "roughness": round(float(roughness) if roughness is not None else 0.55, 3),
                "note": "Calibre FDM D-Bot (densite apparente)",
            }

    # 2. Materiaux D-Bot specifiques (DBot_MeanWell_*, DBot_TE_*, DBot_Busbar_*, DBot_Sony_Spresense)
    if raw.startswith("DBot_") or raw.startswith("dbot_"):
        rho = float(density_g_cm3) if density_g_cm3 and density_g_cm3 > 0 else 1.5
        return {
            "id": slug_material_id(raw),
            "name": raw,
            "base": "steel-1018",
            "category": "Composite",
            "density": round(rho, 5),
            "color": color_hex or "#4b5563",
            "roughness": round(float(roughness) if roughness is not None else 0.5, 3),
            "note": "Masse equivalente composant achete D-Bot",
        }

    # 3. Traduction FR -> EN courante
    for key in sorted(FR_MATERIAL_ALIASES.keys(), key=len, reverse=True):
        if low == key or low.startswith(key + " ") or key in low:
            base, def_rho, def_e, def_nu, def_sy, def_col, en_label = FR_MATERIAL_ALIASES[key]
            rho = float(density_g_cm3) if density_g_cm3 and density_g_cm3 > 0 else def_rho
            return {
                "id": slug_material_id(raw if key != low else en_label),
                "name": raw if raw != "Unknown" else en_label,
                "base": base,
                "density": round(rho, 4),
                "youngsModulus": round(float(youngs_gpa) if youngs_gpa else def_e, 4),
                "poissonRatio": round(float(poisson_ratio) if poisson_ratio else def_nu, 4),
                "yieldStrength": round(float(yield_mpa) if yield_mpa else def_sy, 3),
                "color": color_hex or def_col,
                "roughness": round(float(roughness) if roughness is not None else 0.4, 3),
            }

    # 4. Generique si densite connue dans Fusion
    rho = float(density_g_cm3) if density_g_cm3 and density_g_cm3 > 0 else 2.70
    spec = {
        "id": slug_material_id(raw),
        "name": raw,
        "density": round(rho, 4),
        "color": color_hex or "#9ca3af",
        "roughness": round(float(roughness) if roughness is not None else 0.45, 3),
    }
    if youngs_gpa:
        spec["youngsModulus"] = round(float(youngs_gpa), 4)
    if poisson_ratio:
        spec["poissonRatio"] = round(float(poisson_ratio), 4)
    if yield_mpa:
        spec["yieldStrength"] = round(float(yield_mpa), 3)
    return spec


DEFAULT_FASTENER_PATTERNS = (
    "90128a214",
    "91812a252",
    "020068",
    "025121",
    "020108",
    "luosi_",
    "92855a313",
)

GENERIC_FASTENER_KEYWORDS = (
    "vis_",
    "vis ",
    "rondelle_",
    "rondelle ",
    "ecrou_",
    "ecrou ",
    "screw",
    "bolt",
    "washer",
    "nut_",
)


def is_heavy_fastener(comp_name, step_bytes=0, patterns=DEFAULT_FASTENER_PATTERNS, size_threshold_bytes=500000):
    """Detecte les vis/rondelles/ecrous filetes volumineux eligibles a la simplification cylindrique."""
    nl = str(comp_name or "").lower()
    if any(pat in nl for pat in patterns):
        return True
    if step_bytes >= size_threshold_bytes and any(kw in nl for kw in GENERIC_FASTENER_KEYWORDS):
        return True
    return False


def compute_simplified_fastener_geom(cinfo):
    """Calcule une geometrie cylindrique ou bague a masse/volume/hauteur exacts depuis le manifeste."""
    bodies = cinfo.get("local_bodies") or []
    mins = [float("inf"), float("inf"), float("inf")]
    maxs = [float("-inf"), float("-inf"), float("-inf")]
    found_bbox = False
    for b in bodies:
        bb = b.get("bbox_mm")
        if not bb:
            continue
        bmin = bb.get("min")
        bmax = bb.get("max")
        if not (isinstance(bmin, list) and isinstance(bmax, list) and len(bmin) == 3 and len(bmax) == 3):
            continue
        found_bbox = True
        for i in range(3):
            mins[i] = min(mins[i], float(bmin[i]))
            maxs[i] = max(maxs[i], float(bmax[i]))

    total_vol = float(cinfo.get("total_volume_mm3") or 0.0)
    if not found_bbox or total_vol <= 0.0:
        return None

    dims = [max(0.0, maxs[i] - mins[i]) for i in range(3)]
    sorted_idx = sorted(range(3), key=lambda i: dims[i])
    min_i, mid_i, max_i = sorted_idx[0], sorted_idx[1], sorted_idx[2]

    # Rondelle : epaisseur (min_i) nettement inferieure au diametre exterieur (mid_i/max_i)
    is_washer = dims[max_i] > 0 and dims[min_i] < 0.5 * dims[mid_i]
    axis_i = min_i if is_washer else max_i
    height = dims[axis_i]
    if height <= 1e-4:
        return None

    other_dims = [dims[i] for i in range(3) if i != axis_i]
    outer_r_bbox = 0.5 * max(other_dims)
    axis_vec = [0.0, 0.0, 0.0]
    axis_vec[axis_i] = 1.0

    # Point de depart (centre de la base le long de axis_i)
    center = [0.5 * (mins[i] + maxs[i]) for i in range(3)]
    origin = list(center)
    origin[axis_i] = mins[axis_i]

    inner_r = 0.0
    if is_washer and outer_r_bbox > 0.5:
        cyl_vol = math.pi * (outer_r_bbox ** 2) * height
        if cyl_vol > total_vol:
            r_in_sq = (outer_r_bbox ** 2) - total_vol / (math.pi * height)
            if r_in_sq > 0.16:  # r_in > 0.4 mm
                outer_r = outer_r_bbox
                inner_r = math.sqrt(r_in_sq)
            else:
                outer_r = math.sqrt(total_vol / (math.pi * height))
        else:
            outer_r = math.sqrt(total_vol / (math.pi * height))
    else:
        outer_r = math.sqrt(total_vol / (math.pi * height))

    return {
        "kind": "ring" if inner_r > 0.0 else "cylinder",
        "origin": [round(v, 5) for v in origin],
        "axis": axis_vec,
        "height_mm": round(height, 5),
        "outer_radius_mm": round(outer_r, 5),
        "inner_radius_mm": round(inner_r, 5),
        "expected_volume_mm3": round(total_vol, 4),
    }


def match_bodies_to_fusion(physcad_bodies, fusion_bodies):
    """Apparie chaque corps PhysCAD (details) au corps Fusion local le plus proche en volume.

    Retourne un dict {physcad_body_id: fusion_body_dict}.
    """
    if not physcad_bodies or not fusion_bodies:
        return {}

    # Si meme nombre de corps et ecarts faibles dans l'ordre, priviligie le meilleur appariement global par volume
    candidates = []
    for pi, pb in enumerate(physcad_bodies):
        pvol = float(pb.get("volume_mm3") or 0.0)
        for fi, fb in enumerate(fusion_bodies):
            fvol = float(fb.get("volume_mm3") or 0.0)
            denom = max(fvol, pvol, 1e-6)
            rel_err = abs(pvol - fvol) / denom
            # Penalite tres faible d'ordre pour departager les corps symetriques identiques
            order_pen = abs(pi - fi) * 1e-6
            candidates.append((rel_err + order_pen, pi, fi))

    candidates.sort(key=lambda item: item[0])
    used_p = set()
    used_f = set()
    mapping = {}
    for _, pi, fi in candidates:
        if pi in used_p or fi in used_f:
            continue
        used_p.add(pi)
        used_f.add(fi)
        bid = physcad_bodies[pi].get("id")
        if bid:
            mapping[bid] = fusion_bodies[fi]
    return mapping
