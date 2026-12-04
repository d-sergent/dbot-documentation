#!/usr/bin/env python3.11
"""Extract Unitree H2 head, neck, and upper torso meshes from USD/USDZ to 1:1 mm STL and OBJ."""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import struct
import subprocess
import tempfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

TARGET_LINKS = ("torso_link", "head_pitch_link", "head_yaw_link")
USD_DEFAULT_OP_ORDER = ("xformOp:translate", "xformOp:orient", "xformOp:scale")

Point3 = tuple[float, float, float]
QuatWXYZ = tuple[float, float, float, float]
Triangle = tuple[Point3, Point3, Point3]


@dataclass
class XformSpec:
    """Local USD transform operations for a prim."""

    translate: Point3 = (0.0, 0.0, 0.0)
    orient: QuatWXYZ = (1.0, 0.0, 0.0, 0.0)
    scale: Point3 = (1.0, 1.0, 1.0)
    op_order: list[str] = field(default_factory=lambda: list(USD_DEFAULT_OP_ORDER))


@dataclass
class MeshData:
    """Raw USD mesh geometry in meters."""

    points_m: list[Point3] = field(default_factory=list)
    face_counts: list[int] = field(default_factory=list)
    face_indices: list[int] = field(default_factory=list)
    orientation: str = "rightHanded"


def _parse_tuple_floats(rhs: str, expected_len: int) -> tuple[float, ...]:
    inner = rhs.strip()
    if inner.startswith("(") and inner.endswith(")"):
        inner = inner[1:-1]
    vals = tuple(float(part.strip()) for part in inner.split(",") if part.strip())
    if len(vals) != expected_len:
        raise ValueError(f"Expected {expected_len} floats, got {len(vals)} in {rhs!r}")
    return vals


def _parse_point_array(rhs: str) -> list[Point3]:
    pts: list[Point3] = []
    for match in re.finditer(r"\(([^)]+)\)", rhs):
        parts = match.group(1).split(",")
        if len(parts) != 3:
            raise ValueError(f"Invalid 3D point tuple: {match.group(0)!r}")
        pts.append((float(parts[0]), float(parts[1]), float(parts[2])))
    return pts


def _parse_int_array(rhs: str) -> list[int]:
    stripped = rhs.strip()
    if "[" in stripped and "]" in stripped:
        stripped = stripped.split("[", 1)[1].rsplit("]", 1)[0]
    return [int(tok) for tok in stripped.split(",") if tok.strip()]


def _parse_token_array(rhs: str) -> list[str]:
    return re.findall(r'"([^"]+)"', rhs)


def _quat_rotate(q: QuatWXYZ, v: Point3) -> Point3:
    w, qx, qy, qz = q
    vx, vy, vz = v
    # Rotate vector v by unit quaternion q = (w, qx, qy, qz)
    tx = 2.0 * (qy * vz - qz * vy)
    ty = 2.0 * (qz * vx - qx * vz)
    tz = 2.0 * (qx * vy - qy * vx)
    rx = vx + w * tx + (qy * tz - qz * ty)
    ry = vy + w * ty + (qz * tx - qx * tz)
    rz = vz + w * tz + (qx * ty - qy * tx)
    return (rx, ry, rz)


def apply_xform(points: Iterable[Point3], xform: XformSpec) -> list[Point3]:
    """Apply USD xformOps in right-to-left xformOpOrder to an iterable of 3D points."""
    ops = list(reversed(xform.op_order)) if xform.op_order else list(reversed(USD_DEFAULT_OP_ORDER))
    out: list[Point3] = []
    sx, sy, sz = xform.scale
    tx, ty, tz = xform.translate
    for px, py, pz in points:
        x, y, z = px, py, pz
        for op in ops:
            if op == "xformOp:scale":
                x, y, z = x * sx, y * sy, z * sz
            elif op == "xformOp:orient":
                x, y, z = _quat_rotate(xform.orient, (x, y, z))
            elif op == "xformOp:translate":
                x, y, z = x + tx, y + ty, z + tz
        out.append((x, y, z))
    return out


def scale_mm(points_m: Iterable[Point3]) -> list[Point3]:
    """Convert points from meters to millimeters."""
    return [(x * 1000.0, y * 1000.0, z * 1000.0) for x, y, z in points_m]


def translate_points(points: Iterable[Point3], delta: Point3) -> list[Point3]:
    """Translate points by a 3D delta vector."""
    dx, dy, dz = delta
    return [(x + dx, y + dy, z + dz) for x, y, z in points]


def triangulate_mesh(points: list[Point3], mesh: MeshData) -> list[Triangle]:
    """Convert USD faceVertexCounts/Indices into triangles with consistent CCW winding."""
    tris: list[Triangle] = []
    flip = mesh.orientation == "leftHanded"
    idx_cursor = 0
    for count in mesh.face_counts:
        if count < 3:
            idx_cursor += count
            continue
        face = mesh.face_indices[idx_cursor : idx_cursor + count]
        idx_cursor += count
        p0 = points[face[0]]
        for k in range(1, count - 1):
            p1 = points[face[k]]
            p2 = points[face[k + 1]]
            if flip:
                tris.append((p0, p2, p1))
            else:
                tris.append((p0, p1, p2))
    return tris


def filter_upper_triangles(tris: list[Triangle], z_min_mm: float) -> list[Triangle]:
    """Keep triangles that reach or exceed z_min_mm in local Z-up coordinates."""
    return [tri for tri in tris if max(tri[0][2], tri[1][2], tri[2][2]) >= z_min_mm]


def compute_bbox(tris: Iterable[Triangle]) -> dict[str, list[float]]:
    """Compute axis-aligned bounding box and dimensions in mm."""
    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    for v0, v1, v2 in tris:
        for x, y, z in (v0, v1, v2):
            xs.append(x)
            ys.append(y)
            zs.append(z)
    if not xs:
        return {"min_mm": [0.0, 0.0, 0.0], "max_mm": [0.0, 0.0, 0.0], "size_mm": [0.0, 0.0, 0.0]}
    min_v = [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)]
    max_v = [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]
    size_v = [round(max_v[i] - min_v[i], 3) for i in range(3)]
    return {"min_mm": min_v, "max_mm": max_v, "size_mm": size_v}


def _triangle_normal(v0: Point3, v1: Point3, v2: Point3) -> Point3:
    ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
    vx, vy, vz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    norm = math.sqrt(nx * nx + ny * ny + nz * nz)
    if norm <= 1e-12:
        return (0.0, 0.0, 0.0)
    return (nx / norm, ny / norm, nz / norm)


def write_binary_stl(path: Path, triangles: list[Triangle], label: str) -> None:
    """Write a binary STL file in millimeters."""
    header_bytes = f"D-Bot Unitree H2 Benchmark | {label} | Units: mm".encode("ascii", "ignore")[:80]
    header_bytes = header_bytes.ljust(80, b"\x00")
    with path.open("wb") as fh:
        fh.write(header_bytes)
        fh.write(struct.pack("<I", len(triangles)))
        for v0, v1, v2 in triangles:
            nx, ny, nz = _triangle_normal(v0, v1, v2)
            fh.write(
                struct.pack(
                    "<12fH",
                    nx, ny, nz,
                    v0[0], v0[1], v0[2],
                    v1[0], v1[1], v1[2],
                    v2[0], v2[1], v2[2],
                    0,
                )
            )


def write_wavefront_obj(path: Path, objects: list[tuple[str, list[Triangle]]]) -> int:
    """Write a deduplicated Wavefront OBJ file with named objects in millimeters."""
    vertex_map: dict[Point3, int] = {}
    unique_vertices: list[Point3] = []
    object_faces: list[tuple[str, list[tuple[int, int, int]]]] = []

    for obj_name, tris in objects:
        faces: list[tuple[int, int, int]] = []
        for tri in tris:
            face_idx: list[int] = []
            for x, y, z in tri:
                key = (round(x, 5), round(y, 5), round(z, 5))
                vid = vertex_map.get(key)
                if vid is None:
                    vid = len(unique_vertices) + 1
                    vertex_map[key] = vid
                    unique_vertices.append((x, y, z))
                face_idx.append(vid)
            faces.append((face_idx[0], face_idx[1], face_idx[2]))
        object_faces.append((obj_name, faces))

    with path.open("w", encoding="utf-8") as fh:
        fh.write("# D-Bot Benchmark Unitree H2\n")
        fh.write("# Units: millimeters (mm), Z-up, Front: +X\n")
        for vx, vy, vz in unique_vertices:
            fh.write(f"v {vx:.6f} {vy:.6f} {vz:.6f}\n")
        for obj_name, faces in object_faces:
            fh.write(f"o {obj_name}\n")
            for i0, i1, i2 in faces:
                fh.write(f"f {i0} {i1} {i2}\n")

    return len(unique_vertices)


def resolve_usd_source(input_path: Path, tmp_dir: Path) -> Path:
    """Return a readable .usd path, extracting *_base.usd safely if input is .usdz."""
    if input_path.suffix.lower() != ".usdz":
        return input_path

    with zipfile.ZipFile(input_path, "r") as zf:
        candidates = [name for name in zf.namelist() if name.endswith("_base.usd")]
        if not candidates:
            candidates = [name for name in zf.namelist() if name.endswith((".usd", ".usdc"))]
        if not candidates:
            raise FileNotFoundError(f"No USD layer found inside archive: {input_path}")
        target_member = sorted(candidates)[0]
        member_path = Path(target_member)
        if member_path.is_absolute() or ".." in member_path.parts:
            raise ValueError(f"Unsafe zip member path rejected: {target_member}")
        extracted = tmp_dir / member_path
        extracted.parent.mkdir(parents=True, exist_ok=True)
        with zf.open(target_member, "r") as src, extracted.open("wb") as dst:
            shutil.copyfileobj(src, dst)
        return extracted


def parse_usd_geometry(usd_path: Path) -> tuple[dict[str, XformSpec], dict[str, XformSpec], dict[str, MeshData]]:
    """Stream USDA output from /usr/bin/usdcat and extract link transforms and target meshes."""
    usdcat_bin = shutil.which("usdcat") or "/usr/bin/usdcat"
    if not Path(usdcat_bin).is_file():
        raise FileNotFoundError(f"usdcat executable not found at {usdcat_bin}")

    link_xforms: dict[str, XformSpec] = {name: XformSpec() for name in TARGET_LINKS}
    visual_xforms: dict[str, XformSpec] = {name: XformSpec() for name in TARGET_LINKS}
    meshes: dict[str, MeshData] = {name: MeshData() for name in TARGET_LINKS}

    wanted_link_paths = {f"H2/{name}": name for name in TARGET_LINKS}
    wanted_vis_paths = {f"visuals/{name}/{name}": name for name in TARGET_LINKS}
    wanted_mesh_paths = {f"meshes/{name}/mesh": name for name in TARGET_LINKS}

    proc = subprocess.Popen(
        [usdcat_bin, str(usd_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        shell=False,
    )
    if proc.stdout is None:
        raise RuntimeError("Failed to open stdout from usdcat")

    # Stack entries: [prim_name, enter_brace_depth, opened]
    stack: list[list[object]] = []
    brace_depth = 0
    prim_re = re.compile(r'^(def|over)\s+(?:[A-Za-z0-9_]+\s+)?"([^"]+)"')

    for line in proc.stdout:
        stripped = line.strip()
        match = prim_re.match(stripped)
        if match:
            stack.append([match.group(2), brace_depth, False])

        opens = line.count("{")
        closes = line.count("}")
        if opens:
            brace_depth += opens
            for frame in stack:
                if not frame[2] and brace_depth > int(frame[1]):
                    frame[2] = True

        full_path = "/".join(str(frame[0]) for frame in stack)

        if full_path in wanted_link_paths or full_path in wanted_vis_paths:
            xform = link_xforms[wanted_link_paths[full_path]] if full_path in wanted_link_paths else visual_xforms[wanted_vis_paths[full_path]]
            if "=" in stripped:
                lhs, rhs = stripped.split("=", 1)
                if "xformOp:translate" in lhs:
                    t = _parse_tuple_floats(rhs, 3)
                    xform.translate = (t[0], t[1], t[2])
                elif "xformOp:orient" in lhs:
                    q = _parse_tuple_floats(rhs, 4)
                    xform.orient = (q[0], q[1], q[2], q[3])
                elif "xformOp:scale" in lhs:
                    sc = _parse_tuple_floats(rhs, 3)
                    xform.scale = (sc[0], sc[1], sc[2])
                elif "xformOpOrder" in lhs:
                    xform.op_order = _parse_token_array(rhs)

        elif full_path in wanted_mesh_paths and "=" in stripped:
            mesh = meshes[wanted_mesh_paths[full_path]]
            lhs, rhs = stripped.split("=", 1)
            if "point3f[] points" in lhs:
                mesh.points_m = _parse_point_array(rhs)
            elif "int[] faceVertexCounts" in lhs:
                mesh.face_counts = _parse_int_array(rhs)
            elif "int[] faceVertexIndices" in lhs:
                mesh.face_indices = _parse_int_array(rhs)
            elif "uniform token orientation" in lhs:
                tokens = _parse_token_array(rhs)
                if tokens:
                    mesh.orientation = tokens[0]

        if closes:
            brace_depth -= closes
            while stack and bool(stack[-1][2]) and brace_depth <= int(stack[-1][1]):
                stack.pop()

    stderr_txt = proc.stderr.read() if proc.stderr else ""
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"usdcat failed with code {ret}: {stderr_txt.strip()}")

    return link_xforms, visual_xforms, meshes


def export_h2_meshes(input_path: Path, output_dir: Path, upper_torso_z_min_mm: float) -> dict[str, object]:
    """Extract and export H2 meshes in 1:1 millimeters (STL and OBJ)."""
    if not input_path.is_file():
        raise FileNotFoundError(f"Input USD/USDZ file not found: {input_path}")

    output_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        usd_file = resolve_usd_source(input_path, Path(td))
        link_xforms, visual_xforms, meshes = parse_usd_geometry(usd_file)

    local_tris_mm: dict[str, list[Triangle]] = {}
    for link in TARGET_LINKS:
        mesh = meshes[link]
        if not mesh.points_m or not mesh.face_counts:
            raise RuntimeError(f"Missing geometry for {link} in {input_path}")
        transformed_m = apply_xform(mesh.points_m, visual_xforms[link])
        pts_mm = scale_mm(transformed_m)
        local_tris_mm[link] = triangulate_mesh(pts_mm, mesh)

    upper_torso_tris = filter_upper_triangles(local_tris_mm["torso_link"], upper_torso_z_min_mm)

    # Compute world origins (in mm) relative to head_pitch_joint = (0, 0, 0)
    pitch_world_m = link_xforms["head_pitch_link"].translate
    yaw_world_m = link_xforms["head_yaw_link"].translate
    torso_world_m = link_xforms["torso_link"].translate

    yaw_rel_mm: Point3 = tuple((yaw_world_m[i] - pitch_world_m[i]) * 1000.0 for i in range(3))  # type: ignore[assignment]
    torso_rel_mm: Point3 = tuple((torso_world_m[i] - pitch_world_m[i]) * 1000.0 for i in range(3))  # type: ignore[assignment]

    yaw_in_pitch_tris = [
        (
            translate_points([tri[0]], yaw_rel_mm)[0],
            translate_points([tri[1]], yaw_rel_mm)[0],
            translate_points([tri[2]], yaw_rel_mm)[0],
        )
        for tri in local_tris_mm["head_yaw_link"]
    ]
    torso_upper_in_pitch_tris = [
        (
            translate_points([tri[0]], torso_rel_mm)[0],
            translate_points([tri[1]], torso_rel_mm)[0],
            translate_points([tri[2]], torso_rel_mm)[0],
        )
        for tri in upper_torso_tris
    ]

    exports: list[tuple[str, list[tuple[str, list[Triangle]]], str]] = [
        ("head_yaw_link_mm", [("head_yaw_link", local_tris_mm["head_yaw_link"])], "local head_yaw_joint = (0,0,0)"),
        ("head_pitch_link_mm", [("head_pitch_link", local_tris_mm["head_pitch_link"])], "local head_pitch_joint = (0,0,0)"),
        ("torso_link_mm", [("torso_link", local_tris_mm["torso_link"])], "local torso_link = (0,0,0), Z-up"),
        ("torso_upper_mm", [("torso_upper", upper_torso_tris)], f"local torso_link, z >= {upper_torso_z_min_mm:.1f} mm"),
        (
            "H2_head_neck_assembled_mm",
            [
                ("head_pitch_link", local_tris_mm["head_pitch_link"]),
                ("head_yaw_link", yaw_in_pitch_tris),
            ],
            "assembled around head_pitch_joint = (0,0,0)",
        ),
        (
            "H2_head_neck_upper_torso_assembled_mm",
            [
                ("torso_upper", torso_upper_in_pitch_tris),
                ("head_pitch_link", local_tris_mm["head_pitch_link"]),
                ("head_yaw_link", yaw_in_pitch_tris),
            ],
            "assembled around head_pitch_joint = (0,0,0)",
        ),
    ]

    summary_items: dict[str, object] = {}
    for stem, obj_groups, frame_desc in exports:
        all_tris = [tri for _, group_tris in obj_groups for tri in group_tris]
        stl_path = output_dir / f"{stem}.stl"
        obj_path = output_dir / f"{stem}.obj"
        write_binary_stl(stl_path, all_tris, stem)
        unique_verts = write_wavefront_obj(obj_path, obj_groups)
        summary_items[stem] = {
            "reference_frame": frame_desc,
            "triangles": len(all_tris),
            "unique_obj_vertices": unique_verts,
            "bbox": compute_bbox(all_tris),
            "stl_bytes": stl_path.stat().st_size,
            "obj_bytes": obj_path.stat().st_size,
        }

    report = {
        "source_file": str(input_path),
        "output_dir": str(output_dir),
        "units": "millimeters",
        "axes": "Z-up, Front +X",
        "upper_torso_z_min_mm": upper_torso_z_min_mm,
        "joint_offsets_rel_head_pitch_mm": {
            "head_yaw_joint_mm": [round(v, 4) for v in yaw_rel_mm],
            "torso_link_mm": [round(v, 4) for v in torso_rel_mm],
        },
        "exports": summary_items,
    }
    summary_path = output_dir / "metrology_summary.json"
    summary_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


def main() -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Extract Unitree H2 head/neck/torso meshes to 1:1 mm STL & OBJ.")
    parser.add_argument("--input", required=True, type=Path, help="Path to source .usd or .usdz file.")
    parser.add_argument("--output-dir", required=True, type=Path, help="Output directory for .stl/.obj files.")
    parser.add_argument(
        "--upper-torso-z-min",
        type=float,
        default=280.0,
        help="Minimum local Z (mm) to keep triangles in torso_upper_mm (default: 280.0).",
    )
    args = parser.parse_args()

    report = export_h2_meshes(args.input.expanduser().resolve(), args.output_dir.expanduser().resolve(), args.upper_torso_z_min)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
