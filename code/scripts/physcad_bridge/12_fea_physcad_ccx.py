# -*- coding: utf-8 -*-
"""
12_fea_physcad_ccx.py — Pont FEA souverain direct PhysCAD MCP -> Gmsh 4.15.2 -> CalculiX ccx 2.23.

Court-circuite totalement l'interface GUI FreeCAD FEM pour debloquer 100 % du solveur CalculiX :
  - Recettes JSON declaratives avec selecteurs geometriques de faces (zero index fragile)
  - Bibliotheque materiaux D-Bot dont loi orthotrope FDM PA12-CF (*ELASTIC, TYPE=ENGINEERING CONSTANTS)
  - Etudes : statique lineaire / non-lineaire / elastoplastique, modale (*FREQUENCY), flambement (*BUCKLE)
  - Boucle de convergence automatique de maillage C3D10 (h -> h/1.5 -> h/2)
  - Exports : deck .inp, VTK .vtu (ParaView / PyVista), dashboard PNG haute resolution (numpy + PIL), rapport .md

Dependances : stdlib + numpy + PIL + binaires natifs /Applications/FreeCAD.app/Contents/Resources/bin/{gmsh,ccx}.
Zero shell=True, zero secret, zero LaTeX, zero signe dollar.
"""

import argparse
import json
import math
import os
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

GMSH_BIN = "/Applications/FreeCAD.app/Contents/Resources/bin/gmsh"
CCX_BIN = "/Applications/FreeCAD.app/Contents/Resources/bin/ccx"
DEFAULT_STAGING_DIR = os.path.expanduser("~/Documents/PhysCAD/D-Bot/_staging_sovereign_export")

# Unites coherentes mm - N - MPa - tonne (1 t = 1e6 g -> 1 g/cm3 = 1e-9 t/mm3)
MATERIALS = {
    "alu_7075_t651": {
        "label": "Aluminium 7075-T651",
        "type": "isotropic",
        "E": 71700.0,
        "nu": 0.33,
        "rho": 2.81e-9,
        "Re": 505.0,
        "Rm": 570.0,
        "plastic_curve": [(505.0, 0.0), (570.0, 0.08)],
    },
    "alu_6060_t6": {
        "label": "Aluminium 6060-T6",
        "type": "isotropic",
        "E": 69500.0,
        "nu": 0.33,
        "rho": 2.70e-9,
        "Re": 150.0,
        "Rm": 190.0,
        "plastic_curve": [(150.0, 0.0), (190.0, 0.08)],
    },
    "pa12_cf_fdm_orthotropic": {
        "label": "PA12-CF FDM (Orthotrope XY/Z)",
        "type": "orthotropic",
        "E1": 4800.0,
        "E2": 4800.0,
        "E3": 2100.0,
        "nu12": 0.35,
        "nu13": 0.28,
        "nu23": 0.28,
        "G12": 1780.0,
        "G13": 950.0,
        "G23": 950.0,
        "rho": 0.70e-9,
        "Re": 55.0,
        "Re_xy": 55.0,
        "Re_z": 22.0,
    },
    "pa12_cf_fdm_isotropic": {
        "label": "PA12-CF FDM (Isotrope equivalent)",
        "type": "isotropic",
        "E": 3500.0,
        "nu": 0.35,
        "rho": 0.70e-9,
        "Re": 40.0,
        "Rm": 50.0,
    },
    "steel_12_9": {
        "label": "Acier Classe 12.9",
        "type": "isotropic",
        "E": 210000.0,
        "nu": 0.30,
        "rho": 7.85e-9,
        "Re": 1080.0,
        "Rm": 1220.0,
    },
}


def _norm3(v):
    n = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if n < 1e-12:
        raise ValueError("Vecteur nul interdit : {}".format(v))
    return (v[0] / n, v[1] / n, v[2] / n)


def _dot3(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross3(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _dist3(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def export_active_physcad_step(out_step_path, host="127.0.0.1", port=47173):
    """Exporte le premier solide visible de l'onglet actif PhysCAD vers un STEP dans staging."""
    from mcp_client import PhysCADMCPClient

    c = PhysCADMCPClient(host=host, port=port, timeout=60.0)
    c.initialize()
    doc = c.call("document_get", {})
    bodies = [b["id"] for b in (doc.get("bodies") or []) if isinstance(b, dict) and b.get("visible", True)]
    if not bodies:
        raise RuntimeError("Aucun corps visible dans l'onglet actif PhysCAD.")
    os.makedirs(os.path.dirname(out_step_path), exist_ok=True)
    if os.path.exists(out_step_path):
        os.remove(out_step_path)
    c.call("file_exportStep", {"path": out_step_path, "bodies": bodies})
    if not os.path.isfile(out_step_path) or os.path.getsize(out_step_path) == 0:
        raise RuntimeError("Export STEP live vide : {}".format(out_step_path))
    return out_step_path


def mesh_step_c3d10(step_path, work_dir, cl_min=1.4, cl_max=3.5, curvature=12, tag="m0"):
    """Maille un STEP en tetraedres quadratiques C3D10 via Gmsh OpenCASCADE."""
    os.makedirs(work_dir, exist_ok=True)
    geo_path = os.path.join(work_dir, "mesh_{}.geo".format(tag))
    inp_mesh = os.path.join(work_dir, "mesh_{}.inp".format(tag))
    geo_lines = [
        'SetFactory("OpenCASCADE");',
        'Merge "{}";'.format(step_path),
        "Mesh.Algorithm = 6;",
        "Mesh.Algorithm3D = 10;",
        "Mesh.ElementOrder = 2;",
        "Mesh.SecondOrderLinear = 0;",
        "Mesh.Optimize = 1;",
        "Mesh.HighOrderOptimize = 2;",
        "Mesh.CharacteristicLengthMin = {:.4f};".format(float(cl_min)),
        "Mesh.CharacteristicLengthMax = {:.4f};".format(float(cl_max)),
        "Mesh.MeshSizeFromCurvature = {:d};".format(int(curvature)),
        "Mesh.SaveAll = 1;",
        "Mesh.Format = 39;",
        "Mesh 3;",
        'Save "{}";'.format(inp_mesh),
        "",
    ]
    with open(geo_path, "w", encoding="utf-8") as f:
        f.write("\n".join(geo_lines))

    t0 = time.perf_counter()
    res = subprocess.run([GMSH_BIN, "-v", "2", "-", geo_path], capture_output=True, text=True, shell=False, check=False)
    dt = time.perf_counter() - t0
    if res.returncode != 0 or not os.path.isfile(inp_mesh):
        raise RuntimeError("Echec Gmsh (rc={}) :\n{}\n{}".format(res.returncode, (res.stdout or "")[-1200:], (res.stderr or "")[-1200:]))
    nodes, elements = parse_inp_mesh(inp_mesh)
    return nodes, elements, dt


def parse_inp_mesh(inp_mesh):
    """Parse les noeuds et elements tetraedriques quadratiques C3D10 depuis un .inp Gmsh."""
    nodes = {}
    elements = []
    mode = None
    with open(inp_mesh, "r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("**"):
                continue
            if s.startswith("*"):
                low = s.lower()
                if low.startswith("*node"):
                    mode = "node"
                elif low.startswith("*element") and ("c3d10" in low or "t10" in low):
                    mode = "c3d10"
                else:
                    mode = None
                continue
            parts = [p.strip() for p in s.split(",") if p.strip()]
            if mode == "node" and len(parts) >= 4:
                nodes[int(parts[0])] = (float(parts[1]), float(parts[2]), float(parts[3]))
            elif mode == "c3d10" and len(parts) >= 11:
                elements.append((int(parts[0]), [int(p) for p in parts[1:11]]))
    if not nodes or not elements:
        raise RuntimeError("Maillage C3D10 vide dans {}".format(inp_mesh))
    return nodes, elements


def _in_bbox(p, bbox):
    if not bbox:
        return True
    bmin = bbox.get("min") or (-1e30, -1e30, -1e30)
    bmax = bbox.get("max") or (1e30, 1e30, 1e30)
    return (
        bmin[0] <= p[0] <= bmax[0]
        and bmin[1] <= p[1] <= bmax[1]
        and bmin[2] <= p[2] <= bmax[2]
    )


def select_nodes(nodes, selectors):
    """Selectionne les noeuds correspondant a l'union d'une liste de selecteurs geometriques."""
    matched = set()
    for sel in selectors:
        kind = sel.get("kind")
        tol = float(sel.get("tol", 0.08))
        bbox = sel.get("bbox")
        dist_center = sel.get("dist_center")
        dist_max = sel.get("dist_max")

        if kind == "plane":
            pt = sel["point"]
            n = _norm3(sel["normal"])
            r_orig = sel.get("r_axis_origin")
            r_dir = _norm3(sel["r_axis_dir"]) if sel.get("r_axis_dir") else None
            r_min = sel.get("r_min")
            r_max = sel.get("r_max")
            for nid, p in nodes.items():
                if not _in_bbox(p, bbox):
                    continue
                d_plane = (p[0] - pt[0]) * n[0] + (p[1] - pt[1]) * n[1] + (p[2] - pt[2]) * n[2]
                if abs(d_plane) > tol:
                    continue
                if dist_center is not None and dist_max is not None and _dist3(p, dist_center) > float(dist_max):
                    continue
                if r_orig is not None and r_dir is not None and (r_min is not None or r_max is not None):
                    vx, vy, vz = p[0] - r_orig[0], p[1] - r_orig[1], p[2] - r_orig[2]
                    proj = vx * r_dir[0] + vy * r_dir[1] + vz * r_dir[2]
                    px, py, pz = vx - proj * r_dir[0], vy - proj * r_dir[1], vz - proj * r_dir[2]
                    rad = math.sqrt(px * px + py * py + pz * pz)
                    if r_min is not None and rad < float(r_min):
                        continue
                    if r_max is not None and rad > float(r_max):
                        continue
                matched.add(nid)

        elif kind == "cylinder":
            orig = sel["origin"]
            d = _norm3(sel["dir"])
            radius = float(sel["radius"])
            for nid, p in nodes.items():
                if not _in_bbox(p, bbox):
                    continue
                vx, vy, vz = p[0] - orig[0], p[1] - orig[1], p[2] - orig[2]
                proj = vx * d[0] + vy * d[1] + vz * d[2]
                px, py, pz = vx - proj * d[0], vy - proj * d[1], vz - proj * d[2]
                rad = math.sqrt(px * px + py * py + pz * pz)
                if abs(rad - radius) > tol:
                    continue
                if dist_center is not None and dist_max is not None and _dist3(p, dist_center) > float(dist_max):
                    continue
                matched.add(nid)

        elif kind == "box":
            for nid, p in nodes.items():
                if _in_bbox(p, sel):
                    matched.add(nid)
        else:
            raise ValueError("Type de selecteur inconnu : {}".format(kind))
    return sorted(matched)


def compute_nodal_loads(nodes, load_nodes, loads_spec):
    """
    Calcule le dictionnaire {nid: [Fx, Fy, Fz]} combinant forces et moments (en N et N.mm).
    Pour chaque composante de moment M autour de `center`, construit des forces nodales
    statiquement equivalentes exactes (sum(r x F) == M et sum(F) == 0).
    """
    if not load_nodes:
        raise ValueError("Aucun noeud de chargement selectionne.")
    nodal = {nid: [0.0, 0.0, 0.0] for nid in load_nodes}
    n_cnt = float(len(load_nodes))

    for ld in loads_spec:
        kind = ld.get("kind")
        if kind == "force":
            fx, fy, fz = [float(x) for x in ld["vec"]]
            for nid in load_nodes:
                nodal[nid][0] += fx / n_cnt
                nodal[nid][1] += fy / n_cnt
                nodal[nid][2] += fz / n_cnt
        elif kind == "moment":
            mx, my, mz = [float(x) for x in ld["vec"]]
            cx, cy, cz = [float(x) for x in ld["center"]]
            m_vec = (mx, my, mz)
            m_mag = math.sqrt(mx * mx + my * my + mz * mz)
            if m_mag < 1e-12:
                continue
            # Traitement composante par composante pour exactitude vectorielle sur nuage quelconque
            for axis_idx in range(3):
                m_comp = m_vec[axis_idx]
                if abs(m_comp) < 1e-12:
                    continue
                u = [0.0, 0.0, 0.0]
                u[axis_idx] = 1.0
                # Moment centre autour du barycentre effectif du nuage puis compensation couple bras de levier
                r_list = [(nodes[nid][0] - cx, nodes[nid][1] - cy, nodes[nid][2] - cz) for nid in load_nodes]
                mean_r = (
                    sum(r[0] for r in r_list) / n_cnt,
                    sum(r[1] for r in r_list) / n_cnt,
                    sum(r[2] for r in r_list) / n_cnt,
                )
                rc_list = [(r[0] - mean_r[0], r[1] - mean_r[1], r[2] - mean_r[2]) for r in r_list]
                dir_list = [_cross3(u, rc) for rc in rc_list]
                denom = sum(_dot3(d, d) for d in dir_list)
                if denom < 1e-9:
                    raise ValueError("Bras de levier nul pour le moment selon l'axe {}".format(axis_idx))
                scale = m_comp / denom
                for nid, dvec in zip(load_nodes, dir_list):
                    nodal[nid][0] += scale * dvec[0]
                    nodal[nid][1] += scale * dvec[1]
                    nodal[nid][2] += scale * dvec[2]
        elif kind == "gravity":
            continue
        else:
            raise ValueError("Type de chargement inconnu : {}".format(kind))
    return nodal


def _write_material_block(f, mat_key, mat, use_plastic=False):
    f.write("*MATERIAL, NAME={}\n".format(mat_key.upper()))
    if mat["type"] == "orthotropic":
        f.write("*ELASTIC, TYPE=ENGINEERING CONSTANTS\n")
        f.write("{:.1f}, {:.1f}, {:.1f}, {:.4f}, {:.4f}, {:.4f}, {:.1f}, {:.1f}\n".format(
            mat["E1"], mat["E2"], mat["E3"],
            mat["nu12"], mat["nu13"], mat["nu23"],
            mat["G12"], mat["G13"],
        ))
        f.write("{:.1f}\n".format(mat["G23"]))
    else:
        f.write("*ELASTIC\n{:.1f}, {:.4f}\n".format(mat["E"], mat["nu"]))
        if use_plastic and mat.get("plastic_curve"):
            f.write("*PLASTIC\n")
            for sig, eps in mat["plastic_curve"]:
                f.write("{:.2f}, {:.5f}\n".format(sig, eps))
    f.write("*DENSITY\n{:.6e}\n".format(mat["rho"]))
    f.write("*SOLID SECTION, ELSET=EALL, MATERIAL={}\n".format(mat_key.upper()))


def write_ccx_inp(
    deck_base,
    nodes,
    elements,
    fixed_nodes,
    nodal_loads,
    mat_key,
    analysis_type="static",
    gravity=None,
    nlgeom=False,
    use_plastic=False,
    num_modes=6,
    orientation=None,
):
    """Genere un deck CalculiX .inp complet (static | modal | buckle)."""
    if mat_key not in MATERIALS:
        raise ValueError("Materiau inconnu : {}. Choix : {}".format(mat_key, sorted(MATERIALS.keys())))
    mat = MATERIALS[mat_key]
    inp_path = deck_base + ".inp"

    with open(inp_path, "w", encoding="utf-8") as f:
        f.write("** CalculiX ccx 2.23 deck genere par 12_fea_physcad_ccx.py\n")
        f.write("*NODE, NSET=NALL\n")
        for nid in sorted(nodes.keys()):
            x, y, z = nodes[nid]
            f.write("{:d}, {:.8f}, {:.8f}, {:.8f}\n".format(nid, x, y, z))

        f.write("*ELEMENT, TYPE=C3D10, ELSET=EALL\n")
        for eid, conn in elements:
            f.write("{:d}, {}\n".format(eid, ", ".join(str(n) for n in conn)))

        f.write("*NSET, NSET=NFIXED\n")
        for i in range(0, len(fixed_nodes), 12):
            f.write(", ".join(str(n) for n in fixed_nodes[i : i + 12]) + "\n")

        _write_material_block(f, mat_key, mat, use_plastic=use_plastic)

        if mat["type"] == "orthotropic" and orientation:
            ax1 = orientation.get("axis1", [1.0, 0.0, 0.0])
            ax2 = orientation.get("axis2", [0.0, 1.0, 0.0])
            f.write("*ORIENTATION, NAME=FDM_ORI\n")
            f.write("{:.6f}, {:.6f}, {:.6f}, {:.6f}, {:.6f}, {:.6f}\n".format(
                ax1[0], ax1[1], ax1[2], ax2[0], ax2[1], ax2[2]
            ))
            f.write("1, 0.0\n")

        f.write("*BOUNDARY\nNFIXED, 1, 3, 0.0\n")

        if analysis_type == "modal":
            f.write("*STEP\n")
            f.write("*FREQUENCY\n{:d}\n".format(int(num_modes)))
            f.write("*NODE FILE\nU\n")
            f.write("*END STEP\n")
        elif analysis_type == "buckle":
            f.write("*STEP\n")
            f.write("*BUCKLE\n{:d}\n".format(int(num_modes)))
            if nodal_loads:
                f.write("*CLOAD\n")
                for nid, fv in sorted(nodal_loads.items()):
                    for dof in range(3):
                        if abs(fv[dof]) > 1e-12:
                            f.write("{:d}, {:d}, {:.8f}\n".format(nid, dof + 1, fv[dof]))
            f.write("*NODE FILE\nU\n")
            f.write("*EL FILE\nS\n")
            f.write("*END STEP\n")
        else:
            step_hdr = "*STEP, NLGEOM\n" if nlgeom else "*STEP\n"
            f.write(step_hdr)
            f.write("*STATIC\n")
            if use_plastic or nlgeom:
                f.write("0.2, 1.0, 1e-5, 0.5\n")
            if gravity is not None:
                mag, gx, gy, gz = gravity
                f.write("*DLOAD\nEALL, GRAV, {:.6f}, {:.6f}, {:.6f}, {:.6f}\n".format(mag, gx, gy, gz))
            if nodal_loads:
                f.write("*CLOAD\n")
                for nid, fv in sorted(nodal_loads.items()):
                    for dof in range(3):
                        if abs(fv[dof]) > 1e-12:
                            f.write("{:d}, {:d}, {:.8f}\n".format(nid, dof + 1, fv[dof]))
            f.write("*NODE FILE\nU\n")
            f.write("*EL FILE\nS\n")
            f.write("*END STEP\n")
    return inp_path


def run_ccx(deck_base, threads=10):
    """Execute CalculiX ccx en mode natif multi-threads (cwd local pour respecter la limite 127 car. Fortran)."""
    env = dict(os.environ)
    env["OMP_NUM_THREADS"] = str(int(threads))
    work_dir = os.path.dirname(os.path.abspath(deck_base))
    deck_name = os.path.basename(deck_base)
    t0 = time.perf_counter()
    res = subprocess.run([CCX_BIN, "-i", deck_name], cwd=work_dir, capture_output=True, text=True, shell=False, env=env, check=False)
    dt = time.perf_counter() - t0
    frd_path = deck_base + ".frd"
    dat_path = deck_base + ".dat"
    if res.returncode != 0 or not os.path.isfile(frd_path):
        raise RuntimeError("CalculiX ccx echoue (rc={}) :\n{}\n{}".format(
            res.returncode, (res.stdout or "")[-1800:], (res.stderr or "")[-1200:]
        ))
    return frd_path, dat_path, dt


def parse_frd_results(frd_path):
    """Parse U (vecteurs), Von Mises et sigma_zz depuis le dernier pas d'un fichier .frd CalculiX."""
    disp_map = {}
    vm_map = {}
    szz_map = {}
    section = None
    with open(frd_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith(" -4  DISP"):
                section = "disp"
                disp_map = {}
                continue
            if line.startswith(" -4  STRESS"):
                section = "stress"
                vm_map = {}
                szz_map = {}
                continue
            if line.startswith(" -3"):
                section = None
                continue
            if line.startswith(" -1") and section == "disp":
                try:
                    nid = int(line[3:13])
                    ux = float(line[13:25])
                    uy = float(line[25:37])
                    uz = float(line[37:49])
                    disp_map[nid] = (ux, uy, uz)
                except ValueError:
                    pass
            elif line.startswith(" -1") and section == "stress":
                try:
                    nid = int(line[3:13])
                    sxx = float(line[13:25])
                    syy = float(line[25:37])
                    szz = float(line[37:49])
                    sxy = float(line[49:61])
                    syz = float(line[61:73])
                    szx = float(line[73:85])
                    vm = math.sqrt(0.5 * (
                        (sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2
                        + 6.0 * (sxy ** 2 + syz ** 2 + szx ** 2)
                    ))
                    vm_map[nid] = vm
                    szz_map[nid] = szz
                except ValueError:
                    pass

    u_mags = [math.sqrt(u[0] ** 2 + u[1] ** 2 + u[2] ** 2) for u in disp_map.values()]
    vm_vals = sorted(vm_map.values())
    szz_vals = list(szz_map.values())

    def _pct(arr, p):
        if not arr:
            return 0.0
        idx = min(len(arr) - 1, max(0, int(round((p / 100.0) * (len(arr) - 1)))))
        return arr[idx]

    stats = {
        "u_max_mm": max(u_mags) if u_mags else 0.0,
        "vm_peak_mpa": vm_vals[-1] if vm_vals else 0.0,
        "vm_p99_mpa": _pct(vm_vals, 99.0),
        "vm_p95_mpa": _pct(vm_vals, 95.0),
        "vm_p50_mpa": _pct(vm_vals, 50.0),
        "szz_max_tensile_mpa": max([0.0] + szz_vals) if szz_vals else 0.0,
        "szz_min_comp_mpa": min([0.0] + szz_vals) if szz_vals else 0.0,
    }
    return disp_map, vm_map, szz_map, stats


def parse_dat_eigenvalues(dat_path, analysis_type="modal"):
    """Parse les frequences propres Hz (modal) ou facteurs lambda_cr (buckle) depuis .dat."""
    if not os.path.isfile(dat_path):
        return []
    values = []
    in_table = False
    with open(dat_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            low = line.lower()
            if analysis_type == "modal" and "e i g e n v a l u e" in low:
                in_table = True
                continue
            if analysis_type == "buckle" and "b u c k l i n g" in low:
                in_table = True
                continue
            if in_table:
                parts = line.split()
                if len(parts) >= 4:
                    try:
                        mode_no = int(parts[0])
                        if analysis_type == "modal":
                            freq_hz = float(parts[3])
                            values.append({"mode": mode_no, "freq_hz": freq_hz})
                        else:
                            lam = float(parts[1])
                            values.append({"mode": mode_no, "buckling_factor": lam})
                    except ValueError:
                        pass
                elif values and not line.strip():
                    break
    return values


def compute_material_safety(stats, mat):
    """Calcule les facteurs de securite (isotrope ou orthotrope XY + delaminage Z)."""
    re_xy = float(mat.get("Re_xy") or mat.get("Re") or 1.0)
    sf = {
        "sf_peak": re_xy / stats["vm_peak_mpa"] if stats["vm_peak_mpa"] > 0 else 999.0,
        "sf_p99": re_xy / stats["vm_p99_mpa"] if stats["vm_p99_mpa"] > 0 else 999.0,
        "sf_p95": re_xy / stats["vm_p95_mpa"] if stats["vm_p95_mpa"] > 0 else 999.0,
    }
    if mat["type"] == "orthotropic" and mat.get("Re_z"):
        szz_t = max(0.0, float(stats.get("szz_max_tensile_mpa") or 0.0))
        sf["sf_z_interlayer"] = float(mat["Re_z"]) / szz_t if szz_t > 1e-6 else 999.0
    return sf


def export_vtu(vtu_path, nodes, elements, disp_map, vm_map, szz_map):
    """Exporte un fichier VTK XML .vtu (VTK_QUADRATIC_TETRA = 24) ouvrable dans ParaView/PyVista."""
    sorted_nids = sorted(nodes.keys())
    nid_to_idx = {nid: idx for idx, nid in enumerate(sorted_nids)}
    os.makedirs(os.path.dirname(vtu_path), exist_ok=True)
    with open(vtu_path, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0"?>\n')
        f.write('<VTKFile type="UnstructuredGrid" version="0.1" byte_order="LittleEndian">\n')
        f.write('  <UnstructuredGrid>\n')
        f.write('    <Piece NumberOfPoints="{:d}" NumberOfCells="{:d}">\n'.format(len(sorted_nids), len(elements)))
        f.write('      <Points>\n')
        f.write('        <DataArray type="Float32" NumberOfComponents="3" format="ascii">\n')
        for nid in sorted_nids:
            x, y, z = nodes[nid]
            f.write("{:.4f} {:.4f} {:.4f}\n".format(x, y, z))
        f.write('        </DataArray>\n')
        f.write('      </Points>\n')
        f.write('      <Cells>\n')
        f.write('        <DataArray type="Int32" Name="connectivity" format="ascii">\n')
        for _, conn in elements:
            f.write(" ".join(str(nid_to_idx[n]) for n in conn[:10]) + "\n")
        f.write('        </DataArray>\n')
        f.write('        <DataArray type="Int32" Name="offsets" format="ascii">\n')
        f.write(" ".join(str((i + 1) * 10) for i in range(len(elements))) + "\n")
        f.write('        </DataArray>\n')
        f.write('        <DataArray type="UInt8" Name="types" format="ascii">\n')
        f.write(" ".join("24" for _ in range(len(elements))) + "\n")
        f.write('        </DataArray>\n')
        f.write('      </Cells>\n')
        f.write('      <PointData Scalars="VonMises_MPa" Vectors="Displacement">\n')
        f.write('        <DataArray type="Float32" Name="VonMises_MPa" format="ascii">\n')
        f.write(" ".join("{:.4f}".format(vm_map.get(nid, 0.0)) for nid in sorted_nids) + "\n")
        f.write('        </DataArray>\n')
        f.write('        <DataArray type="Float32" Name="Sigma_ZZ_MPa" format="ascii">\n')
        f.write(" ".join("{:.4f}".format(szz_map.get(nid, 0.0)) for nid in sorted_nids) + "\n")
        f.write('        </DataArray>\n')
        f.write('        <DataArray type="Float32" Name="Displacement" NumberOfComponents="3" format="ascii">\n')
        for nid in sorted_nids:
            ux, uy, uz = disp_map.get(nid, (0.0, 0.0, 0.0))
            f.write("{:.6f} {:.6f} {:.6f}\n".format(ux, uy, uz))
        f.write('        </DataArray>\n')
        f.write('      </PointData>\n')
        f.write('    </Piece>\n')
        f.write('  </UnstructuredGrid>\n')
        f.write('</VTKFile>\n')
    return vtu_path


def _extract_skin_triangles(elements):
    """Extrait les triangles de surface (faces de tetraedres n'apparaissant qu'une fois)."""
    face_count = defaultdict(list)
    for _, conn in elements:
        n0, n1, n2, n3 = conn[0], conn[1], conn[2], conn[3]
        for tri in ((n0, n1, n2), (n0, n1, n3), (n1, n2, n3), (n0, n2, n3)):
            key = tuple(sorted(tri))
            face_count[key].append(tri)
    return [tris[0] for tris in face_count.values() if len(tris) == 1]


def _colormap_rgb(t):
    """Palette scientifique lisible (bleu -> cyan -> vert -> jaune -> rouge)."""
    t = max(0.0, min(1.0, float(t)))
    stops = (
        (0.00, (29, 78, 216)),
        (0.25, (6, 182, 212)),
        (0.50, (34, 197, 94)),
        (0.75, (250, 204, 21)),
        (1.00, (239, 68, 68)),
    )
    for i in range(len(stops) - 1):
        t0, c0 = stops[i]
        t1, c1 = stops[i + 1]
        if t <= t1:
            u = (t - t0) / (t1 - t0) if t1 > t0 else 0.0
            return (
                int(c0[0] + u * (c1[0] - c0[0])),
                int(c0[1] + u * (c1[1] - c0[1])),
                int(c0[2] + u * (c1[2] - c0[2])),
            )
    return stops[-1][1]


def _render_mesh_view(img, draw_rect, nodes, skin_tris, field_map, vmax, rot_angles, bg=(15, 23, 42)):
    """Rendu rapide painter-sorted des triangles de peau avec eclairage Lambert + colormap."""
    x0, y0, w, h = draw_rect
    coords = np.array([nodes[nid] for nid in sorted(nodes.keys())], dtype=np.float64)
    nid_list = sorted(nodes.keys())
    nid_to_idx = {nid: i for i, nid in enumerate(nid_list)}
    vals = np.array([field_map.get(nid, 0.0) for nid in nid_list], dtype=np.float64)

    center = coords.mean(axis=0)
    pts = coords - center
    rx, ry = math.radians(rot_angles[0]), math.radians(rot_angles[1])
    cy, sy = math.cos(ry), math.sin(ry)
    cx, sx = math.cos(rx), math.sin(rx)
    # Rotation Y puis X (vue 3D propre)
    rot_y = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]])
    rot_x = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]])
    p_rot = pts @ rot_y.T @ rot_x.T

    span = max(
        float(p_rot[:, 0].max() - p_rot[:, 0].min()),
        float(p_rot[:, 1].max() - p_rot[:, 1].min()),
        1e-6,
    )
    scale = 0.80 * min(w, h) / span
    sx_pts = x0 + w * 0.5 + p_rot[:, 0] * scale
    sy_pts = y0 + h * 0.5 - p_rot[:, 1] * scale
    sz_pts = p_rot[:, 2]

    tri_idx = np.array([[nid_to_idx[a], nid_to_idx[b], nid_to_idx[c]] for (a, b, c) in skin_tris], dtype=np.int32)
    z_avg = sz_pts[tri_idx].mean(axis=1)
    order = np.argsort(z_avg)

    light = np.array([0.35, 0.45, 0.82])
    light /= np.linalg.norm(light)
    v_tri = vals[tri_idx].mean(axis=1)
    v_scale = max(float(vmax), 1e-6)

    p0 = p_rot[tri_idx[:, 0]]
    p1 = p_rot[tri_idx[:, 1]]
    p2 = p_rot[tri_idx[:, 2]]
    normals = np.cross(p1 - p0, p2 - p0)
    nlen = np.linalg.norm(normals, axis=1, keepdims=True)
    normals = np.divide(normals, np.maximum(nlen, 1e-9))
    shade = 0.42 + 0.58 * np.abs(normals @ light)

    draw = ImageDraw.Draw(img)
    for ti in order:
        i0, i1, i2 = tri_idx[ti]
        r, g, b = _colormap_rgb(v_tri[ti] / v_scale)
        sh = float(shade[ti])
        col = (min(255, int(r * sh)), min(255, int(g * sh)), min(255, int(b * sh)))
        draw.polygon([(sx_pts[i0], sy_pts[i0]), (sx_pts[i1], sy_pts[i1]), (sx_pts[i2], sy_pts[i2])], fill=col)


def _load_font(size):
    for p in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"):
        if os.path.isfile(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


def render_fea_dashboard_png(out_png, title, subtitle, nodes, elements, field_map, field_label, vmax, kpis, conv_rows=None, modes=None):
    """Genere un dashboard PNG sombre haute resolution (1800x1050) sans matplotlib."""
    w, h = 1800, 1050
    img = Image.new("RGB", (w, h), (15, 23, 42))
    draw = ImageDraw.Draw(img)
    f_title = _load_font(30)
    f_sub = _load_font(18)
    f_card = _load_font(20)
    f_kpi = _load_font(28)
    f_sm = _load_font(15)

    # Header
    draw.rectangle([28, 22, w - 28, 96], fill=(30, 41, 59), outline=(56, 189, 248), width=2)
    draw.text((52, 34), title, fill=(241, 245, 249), font=f_title)
    draw.text((52, 68), subtitle, fill=(148, 163, 184), font=f_sub)

    # Two 3D mesh panels
    p1 = (28, 114, 770, 610)
    p2 = (816, 114, 770, 610)
    for rect, label in ((p1, "VUE ISOMETRIQUE 3D"), (p2, "VUE AXIALE (FACE STATOR)")):
        draw.rectangle([rect[0], rect[1], rect[0] + rect[2], rect[1] + rect[3]], fill=(20, 29, 47), outline=(71, 85, 105), width=2)
        draw.text((rect[0] + 16, rect[1] + 12), label, fill=(148, 163, 184), font=f_sm)

    skin_tris = _extract_skin_triangles(elements)
    _render_mesh_view(img, (p1[0] + 10, p1[1] + 34, p1[2] - 20, p1[3] - 44), nodes, skin_tris, field_map, vmax, (28, -36))
    _render_mesh_view(img, (p2[0] + 10, p2[1] + 34, p2[2] - 20, p2[3] - 44), nodes, skin_tris, field_map, vmax, (88, 0))

    # Colorbar panel (right)
    cbx0, cby0, cbx1, cby1 = 1608, 114, w - 28, 724
    draw.rectangle([cbx0, cby0, cbx1, cby1], fill=(30, 41, 59), outline=(71, 85, 105), width=2)
    draw.text((cbx0 + 18, cby0 + 14), field_label, fill=(226, 232, 240), font=f_sm)
    bar_x0, bar_x1 = cbx0 + 26, cbx0 + 62
    bar_y0, bar_y1 = cby0 + 54, cby1 - 44
    for y in range(bar_y0, bar_y1):
        t = 1.0 - (y - bar_y0) / max(1.0, float(bar_y1 - bar_y0))
        draw.line([(bar_x0, y), (bar_x1, y)], fill=_colormap_rgb(t))
    draw.rectangle([bar_x0, bar_y0, bar_x1, bar_y1], outline=(226, 232, 240), width=1)
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        yy = int(bar_y1 - frac * (bar_y1 - bar_y0))
        draw.text((bar_x1 + 10, yy - 8), "{:.2f}".format(vmax * frac), fill=(226, 232, 240), font=f_sm)

    # Bottom KPI cards
    kx = 28
    kw = 282
    for label, val, col in kpis[:6]:
        draw.rectangle([kx, 744, kx + kw, 840], fill=(30, 41, 59), outline=col, width=2)
        draw.text((kx + 16, 756), label, fill=(148, 163, 184), font=f_sm)
        draw.text((kx + 16, 784), val, fill=col, font=f_kpi)
        kx += kw + 10

    # Bottom strip: convergence table or modal bars
    draw.rectangle([28, 858, w - 28, h - 22], fill=(30, 41, 59), outline=(71, 85, 105), width=2)
    if modes:
        draw.text((48, 872), "FREQUENCES PROPRES (MODES 1 A {:d})".format(len(modes)), fill=(56, 189, 248), font=f_card)
        max_f = max(m["freq_hz"] for m in modes) or 1.0
        bx = 48
        bw = min(260, (w - 140) // max(1, len(modes)) - 18)
        for m in modes:
            bh = max(8, int(86 * m["freq_hz"] / max_f))
            draw.rectangle([bx, 998 - bh, bx + bw, 998], fill=(14, 165, 233))
            draw.text((bx + 8, 998 - bh - 22), "{:.1f} Hz".format(m["freq_hz"]), fill=(241, 245, 249), font=f_sm)
            draw.text((bx + 8, 1002), "Mode {:d}".format(m["mode"]), fill=(148, 163, 184), font=f_sm)
            bx += bw + 18
    elif conv_rows:
        draw.text((48, 872), "ETUDE DE CONVERGENCE AUTOMATIQUE MAILLAGE C3D10", fill=(56, 189, 248), font=f_card)
        yy = 906
        header = "Niveau | cl_max (mm) | Noeuds  | Elements | |U|_max (mm) | VM Peak (MPa) | VM P99 (MPa) | dU (%) | dP99 (%) | Temps (s)"
        draw.text((48, yy), header, fill=(148, 163, 184), font=f_sm)
        yy += 26
        for row in conv_rows:
            line = "{:<6s} | {:>11.2f} | {:>7d} | {:>8d} | {:>12.5f} | {:>13.2f} | {:>12.2f} | {:>6s} | {:>8s} | {:>9.2f}".format(
                row["tag"], row["cl_max"], row["nodes"], row["elements"],
                row["u_max_mm"], row["vm_peak_mpa"], row["vm_p99_mpa"],
                row["delta_u_str"], row["delta_p99_str"], row["total_s"],
            )
            draw.text((48, yy), line, fill=(241, 245, 249), font=f_sm)
            yy += 24
    else:
        draw.text((48, 895), "Solveur : Gmsh 4.15.2 (C3D10) + CalculiX ccx 2.23 (10 threads M1 Max) — Zero interface GUI FreeCAD", fill=(226, 232, 240), font=f_card)
        draw.text((48, 938), "Exports : .inp (deck CalculiX) | .vtu (ParaView / PyVista) | .json & .md (audit reproductible)", fill=(148, 163, 184), font=f_sub)

    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    img.save(out_png, format="PNG")
    return out_png


def write_fea_markdown(md_path, recipe, final_res, conv_rows, modes):
    """Genere un rapport Markdown propre (zero signe dollar, zero LaTeX)."""
    mat = MATERIALS[recipe["material"]]
    lines = [
        "# Rapport FEA Souverain — {}".format(recipe["name"]),
        "",
        "> Genere automatiquement le `{}` par `12_fea_physcad_ccx.py` (Gmsh `4.15.2` + CalculiX `ccx 2.23`).".format(
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ),
        "> Materiau : **{}** (`{}`) | Type : **`{}`**.".format(mat["label"], mat["type"], recipe.get("analysis_type", "static")),
        "",
        "## 1. Synthese des Resultats",
        "",
    ]
    if recipe.get("analysis_type") == "modal":
        lines.extend([
            "| Mode | Frequence propre (Hz) |",
            "| :---: | :---: |",
        ])
        for m in modes:
            lines.append("| Mode {:d} | **{:.2f} Hz** |".format(m["mode"], m["freq_hz"]))
    else:
        lines.extend([
            "| Indicateur | Valeur |",
            "| :--- | :---: |",
            "| **Maillage C3D10** | `{} noeuds / {} elements` |".format(final_res["nodes"], final_res["elements"]),
            "| **Temps (maillage + solveur)** | **`{:.2f} s`** (`{:.2f} + {:.2f} s`) |".format(
                final_res["total_s"], final_res["mesh_s"], final_res["solve_s"]
            ),
            "| **Fleche max `|U|_max`** | **`{:.5f} mm`** |".format(final_res["u_max_mm"]),
            "| **Von Mises crete / P99 / P95** | **`{:.2f}` / `{:.2f}` / `{:.2f} MPa`** |".format(
                final_res["vm_peak_mpa"], final_res["vm_p99_mpa"], final_res["vm_p95_mpa"]
            ),
            "| **Contrainte axiale Z traction max (`Sigma_zz`)** | **`{:.2f} MPa`** |".format(final_res["szz_max_tensile_mpa"]),
            "| **Facteur de securite (`Sf_peak` / `Sf_P95`)** | **`{:.2f}` / `{:.2f}`** |".format(
                final_res["sf"]["sf_peak"], final_res["sf"]["sf_p95"]
            ),
        ])
        if "sf_z_interlayer" in final_res["sf"]:
            lines.append("| **Delaminage FDM Z (`Sf_z_interlayer`, `Re_z=22 MPa`)** | **`{:.2f}`** |".format(final_res["sf"]["sf_z_interlayer"]))
        if conv_rows:
            lines.extend([
                "",
                "## 2. Convergence de Maillage",
                "",
                "| Niveau | `cl_max` | Noeuds | Elements | `|U|_max` (mm) | VM Peak (MPa) | VM P99 (MPa) | dU (%) | dP99 (%) | Temps |",
                "| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
            ])
            for r in conv_rows:
                lines.append("| `{}` | {:.2f} mm | {} | {} | {:.5f} | {:.2f} | {:.2f} | {} | {} | {:.2f} s |".format(
                    r["tag"], r["cl_max"], r["nodes"], r["elements"], r["u_max_mm"],
                    r["vm_peak_mpa"], r["vm_p99_mpa"], r["delta_u_str"], r["delta_p99_str"], r["total_s"],
                ))
    lines.append("")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return md_path


def run_recipe(recipe, out_dir, convergence=False, physcad_live=False, threads=10):
    os.makedirs(out_dir, exist_ok=True)
    name = recipe["name"]
    mat_key = recipe["material"]
    mat = MATERIALS[mat_key]
    analysis_type = recipe.get("analysis_type", "static")
    step_path = recipe.get("step_path")
    if physcad_live:
        step_path = export_active_physcad_step(os.path.join(DEFAULT_STAGING_DIR, "{}_live.step".format(name)))
    if not step_path or not os.path.isfile(step_path):
        raise FileNotFoundError("STEP introuvable : {}".format(step_path))

    base_cl_min = float(recipe.get("cl_min", 1.4))
    base_cl_max = float(recipe.get("cl_max", 3.5))
    scales = [1.0, 0.67, 0.48] if (convergence and analysis_type == "static") else [1.0]

    conv_rows = []
    prev_u = None
    prev_p99 = None
    last_bundle = None

    for idx, sc in enumerate(scales):
        tag = "L{}".format(idx + 1)
        cl_min = base_cl_min * sc
        cl_max = base_cl_max * sc
        print("[{}] Maillage {} : cl_min={:.2f} mm, cl_max={:.2f} mm...".format(name, tag, cl_min, cl_max))
        nodes, elements, mesh_s = mesh_step_c3d10(step_path, out_dir, cl_min=cl_min, cl_max=cl_max, tag="{}_{}".format(name, tag))
        fixed_nodes = select_nodes(nodes, recipe["fixed_selectors"])
        if not fixed_nodes:
            raise RuntimeError("Aucun noeud FIXED trouve pour {}".format(name))

        nodal_loads = {}
        gravity = None
        if analysis_type != "modal":
            for ld in recipe.get("loads") or []:
                if ld.get("kind") == "gravity":
                    gravity = (float(ld["mag"]), float(ld["dir"][0]), float(ld["dir"][1]), float(ld["dir"][2]))
            non_grav = [ld for ld in (recipe.get("loads") or []) if ld.get("kind") != "gravity"]
            if non_grav:
                load_nodes = select_nodes(nodes, recipe["load_selectors"])
                if not load_nodes:
                    raise RuntimeError("Aucun noeud LOAD trouve pour {}".format(name))
                nodal_loads = compute_nodal_loads(nodes, load_nodes, non_grav)
        else:
            load_nodes = []

        deck_base = os.path.join(out_dir, "{}_{}".format(name, tag))
        write_ccx_inp(
            deck_base, nodes, elements, fixed_nodes, nodal_loads, mat_key,
            analysis_type=analysis_type,
            gravity=gravity,
            nlgeom=bool(recipe.get("nlgeom", False)),
            use_plastic=bool(recipe.get("plastic", False)),
            num_modes=int(recipe.get("num_modes", 6)),
            orientation=recipe.get("orientation"),
        )
        frd_path, dat_path, solve_s = run_ccx(deck_base, threads=threads)
        disp_map, vm_map, szz_map, stats = parse_frd_results(frd_path)
        modes = parse_dat_eigenvalues(dat_path, analysis_type=analysis_type) if analysis_type in ("modal", "buckle") else []
        sf = compute_material_safety(stats, mat)

        du_str = "-"
        dp_str = "-"
        converged = False
        if prev_u is not None and prev_u > 0 and prev_p99 is not None and prev_p99 > 0:
            du = abs(stats["u_max_mm"] - prev_u) / prev_u * 100.0
            dp = abs(stats["vm_p99_mpa"] - prev_p99) / prev_p99 * 100.0
            du_str = "{:.2f}".format(du)
            dp_str = "{:.2f}".format(dp)
            converged = (du < 2.0 and dp < 3.0)

        prev_u = stats["u_max_mm"]
        prev_p99 = stats["vm_p99_mpa"]
        row = {
            "tag": tag,
            "cl_min": round(cl_min, 2),
            "cl_max": round(cl_max, 2),
            "nodes": len(nodes),
            "elements": len(elements),
            "fixed_nodes": len(fixed_nodes),
            "load_nodes": len(load_nodes),
            "mesh_s": round(mesh_s, 2),
            "solve_s": round(solve_s, 2),
            "total_s": round(mesh_s + solve_s, 2),
            "delta_u_str": du_str,
            "delta_p99_str": dp_str,
            "converged": converged,
            "sf": sf,
        }
        row.update(stats)
        conv_rows.append(row)
        last_bundle = (nodes, elements, disp_map, vm_map, szz_map, modes, row)
        print("  -> {} noeuds | {} elem | U={:.5f} mm | VM={:.2f} MPa (P99={:.2f}) | {:.2f} s".format(
            len(nodes), len(elements), stats["u_max_mm"], stats["vm_peak_mpa"], stats["vm_p99_mpa"], row["total_s"]
        ))
        if converged:
            print("  -> CONVERGE ({} < 2 % et {} < 3 %)".format(du_str, dp_str))
            break

    nodes, elements, disp_map, vm_map, szz_map, modes, final_res = last_bundle

    # Export VTU + PNG + JSON + Markdown
    vtu_path = os.path.join(out_dir, "{}.vtu".format(name))
    export_vtu(vtu_path, nodes, elements, disp_map, vm_map, szz_map)

    if analysis_type == "modal":
        u_field = {nid: math.sqrt(u[0] ** 2 + u[1] ** 2 + u[2] ** 2) for nid, u in disp_map.items()}
        vmax = max(u_field.values()) if u_field else 1.0
        field_label = "MODE 1 |U|"
        kpis = [
            ("MODE 1 (f1)", "{:.1f} Hz".format(modes[0]["freq_hz"]) if modes else "-", (56, 189, 248)),
            ("MODE 2 (f2)", "{:.1f} Hz".format(modes[1]["freq_hz"]) if len(modes) > 1 else "-", (56, 189, 248)),
            ("MODE 3 (f3)", "{:.1f} Hz".format(modes[2]["freq_hz"]) if len(modes) > 2 else "-", (34, 197, 94)),
            ("NOEUDS", "{}".format(final_res["nodes"]), (226, 232, 240)),
            ("ELEMENTS C3D10", "{}".format(final_res["elements"]), (226, 232, 240)),
            ("TEMPS TOTAL", "{:.2f} s".format(final_res["total_s"]), (250, 204, 21)),
        ]
        plot_field = u_field
    else:
        vmax = max(final_res["vm_p99_mpa"] * 1.4, final_res["vm_peak_mpa"] * 0.55, 1.0)
        field_label = "VON MISES (MPa)"
        sf_z = final_res["sf"].get("sf_z_interlayer")
        kpis = [
            ("FLECHE MAX", "{:.4f} mm".format(final_res["u_max_mm"]), (56, 189, 248)),
            ("VM CRETE", "{:.2f} MPa".format(final_res["vm_peak_mpa"]), (248, 113, 113)),
            ("VM P99 / P95", "{:.1f} / {:.1f}".format(final_res["vm_p99_mpa"], final_res["vm_p95_mpa"]), (250, 204, 21)),
            ("SF CRETE", "{:.2f}".format(final_res["sf"]["sf_peak"]), (34, 197, 94)),
            ("SF Z FDM" if sf_z is not None else "SF P95", "{:.2f}".format(sf_z if sf_z is not None else final_res["sf"]["sf_p95"]), (34, 197, 94)),
            ("TEMPS TOTAL", "{:.2f} s".format(final_res["total_s"]), (226, 232, 240)),
        ]
        plot_field = vm_map

    png_path = os.path.join(out_dir, "{}.png".format(name))
    render_fea_dashboard_png(
        png_path,
        "D-BOT FEA SOUVERAIN — {}".format(name.upper()),
        "{} | {} | {} noeuds / {} C3D10".format(mat["label"], recipe.get("subtitle", ""), final_res["nodes"], final_res["elements"]),
        nodes, elements, plot_field, field_label, vmax, kpis,
        conv_rows=conv_rows if len(conv_rows) > 1 or analysis_type == "static" else None,
        modes=modes if analysis_type == "modal" else None,
    )

    md_path = write_fea_markdown(os.path.join(out_dir, "FEA_Report_{}.md".format(name)), recipe, final_res, conv_rows, modes)
    json_path = os.path.join(out_dir, "FEA_Report_{}.json".format(name))
    payload = {
        "recipe": recipe,
        "material_info": mat,
        "final": final_res,
        "convergence": conv_rows,
        "modes": modes,
        "outputs": {"vtu": vtu_path, "png": png_path, "md": md_path},
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload


def main():
    parser = argparse.ArgumentParser(description="Pont FEA souverain direct PhysCAD -> Gmsh -> CalculiX ccx.")
    parser.add_argument("--recipe", required=True, help="Chemin vers la recette JSON FEA")
    parser.add_argument("--out-dir", required=True, help="Dossier de sortie des resultats")
    parser.add_argument("--convergence", action="store_true", help="Activer la boucle auto 3 maillages")
    parser.add_argument("--physcad-live", action="store_true", help="Exporter le corps actif depuis PhysCAD MCP")
    parser.add_argument("--threads", type=int, default=10)
    args = parser.parse_args()

    with open(args.recipe, "r", encoding="utf-8") as f:
        recipe = json.load(f)
    res = run_recipe(recipe, args.out_dir, convergence=args.convergence, physcad_live=args.physcad_live, threads=args.threads)
    print("OK FEA:", json.dumps(res["outputs"], indent=2))


if __name__ == "__main__":
    main()
