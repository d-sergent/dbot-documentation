# -*- coding: utf-8 -*-
"""Tests unitaires stdlib pour geometry_math.py et mcp_client.py."""

import math
import os
import sys
import unittest

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from geometry_math import (
    apply_rigid_transform,
    compute_simplified_fastener_geom,
    is_heavy_fastener,
    map_fusion_material,
    match_bodies_to_fusion,
    rotate_point_axis_angle,
    rotation_matrix_to_axis_angle,
)
from mcp_client import PhysCADMCPError, extract_tool_payload, parse_mcp_response
import importlib.util

_org_spec = importlib.util.spec_from_file_location("org_browser", os.path.join(SCRIPT_DIR, "04_organize_browser.py"))
_org_mod = importlib.util.module_from_spec(_org_spec)
_org_spec.loader.exec_module(_org_mod)

_ren_spec = importlib.util.spec_from_file_location("ren_clean", os.path.join(SCRIPT_DIR, "05_rename_clean.py"))
_ren_mod = importlib.util.module_from_spec(_ren_spec)
_ren_spec.loader.exec_module(_ren_mod)

_aud_spec = importlib.util.spec_from_file_location("aud_physcad", os.path.join(SCRIPT_DIR, "08_audit_physcad.py"))
_aud_mod = importlib.util.module_from_spec(_aud_spec)
_aud_spec.loader.exec_module(_aud_mod)

_exp_spec = importlib.util.spec_from_file_location("exp_sovereign", os.path.join(SCRIPT_DIR, "09_export_sovereign_physcad.py"))
_exp_mod = importlib.util.module_from_spec(_exp_spec)
_exp_spec.loader.exec_module(_exp_mod)

_snap_spec = importlib.util.spec_from_file_location("snap_physcad", os.path.join(SCRIPT_DIR, "11_snapshot_physcad.py"))
_snap_mod = importlib.util.module_from_spec(_snap_spec)
_snap_spec.loader.exec_module(_snap_mod)

_fea_spec = importlib.util.spec_from_file_location("fea_ccx", os.path.join(SCRIPT_DIR, "12_fea_physcad_ccx.py"))
_fea_mod = importlib.util.module_from_spec(_fea_spec)
_fea_spec.loader.exec_module(_fea_mod)


class TestGeometryMath(unittest.TestCase):
    def _assert_frame_roundtrip(self, x_ax, y_ax, z_ax, pts=None):
        axis, angle_deg = rotation_matrix_to_axis_angle(x_ax, y_ax, z_ax)
        test_pts = pts or [[1.0, 0.0, 0.0], [0.0, 2.5, 0.0], [0.0, 0.0, -3.2], [12.3, -4.5, 6.7]]
        for p in test_pts:
            expected = apply_rigid_transform(p, x_ax, y_ax, z_ax, [0.0, 0.0, 0.0])
            got = rotate_point_axis_angle(p, axis, angle_deg)
            for i in range(3):
                self.assertAlmostEqual(got[i], expected[i], places=5, msg="mismatch on {} -> {}".format(p, axis))

    def test_identity(self):
        axis, angle = rotation_matrix_to_axis_angle([1, 0, 0], [0, 1, 0], [0, 0, 1])
        self.assertEqual(angle, 0.0)
        self.assertEqual(len(axis), 3)

    def test_90_deg_axes(self):
        self._assert_frame_roundtrip([0, 1, 0], [-1, 0, 0], [0, 0, 1])  # +90 Z
        self._assert_frame_roundtrip([1, 0, 0], [0, 0, 1], [0, -1, 0])  # +90 X
        self._assert_frame_roundtrip([0, 0, -1], [0, 1, 0], [1, 0, 0])  # +90 Y

    def test_180_deg_singularities(self):
        self._assert_frame_roundtrip([1, 0, 0], [0, -1, 0], [0, 0, -1])  # 180 X
        self._assert_frame_roundtrip([-1, 0, 0], [0, 1, 0], [0, 0, -1])  # 180 Y
        self._assert_frame_roundtrip([-1, 0, 0], [0, -1, 0], [0, 0, 1])  # 180 Z
        # 180 deg autour de (1, 1, 0)/sqrt(2)
        self._assert_frame_roundtrip([0, 1, 0], [1, 0, 0], [0, 0, -1])

    def test_arbitrary_37_deg(self):
        th = math.radians(37.0)
        k = [1.0 / math.sqrt(3.0), -1.0 / math.sqrt(3.0), 1.0 / math.sqrt(3.0)]
        x_ax = rotate_point_axis_angle([1, 0, 0], k, math.degrees(th))
        y_ax = rotate_point_axis_angle([0, 1, 0], k, math.degrees(th))
        z_ax = rotate_point_axis_angle([0, 0, 1], k, math.degrees(th))
        self._assert_frame_roundtrip(x_ax, y_ax, z_ax)

    def test_material_mapping_fr_and_dbot(self):
        steel = map_fusion_material("Acier")
        self.assertEqual(steel["base"], "steel-1018")
        self.assertAlmostEqual(steel["density"], 7.85)

        alu = map_fusion_material("Aluminium 7075", density_g_cm3=2.81)
        self.assertEqual(alu["base"], "aluminum-7075")
        self.assertAlmostEqual(alu["density"], 2.81)

        pa12 = map_fusion_material("PA12-CF (Coque 5mm Infill 15% Gyroide)", density_g_cm3=0.70)
        self.assertEqual(pa12["category"], "Composite")
        self.assertAlmostEqual(pa12["density"], 0.70)

        bought = map_fusion_material("DBot_MeanWell_RSD60L12", density_g_cm3=1.536)
        self.assertEqual(bought["category"], "Composite")
        self.assertAlmostEqual(bought["density"], 1.536)

    def test_heavy_fastener_detection(self):
        self.assertTrue(is_heavy_fastener("Vis_CHC_M4x16_90128A214", step_bytes=100))
        self.assertTrue(is_heavy_fastener("Rondelle_Nord-Lock_M4_91812A252", step_bytes=100))
        self.assertTrue(is_heavy_fastener("1_2_05_020068_1_1", step_bytes=100))
        self.assertTrue(is_heavy_fastener("Vis_Speciale_M5x20", step_bytes=800000))
        self.assertFalse(is_heavy_fastener("Vis_Legere_M3", step_bytes=50000))
        self.assertFalse(is_heavy_fastener("Plastron_Ventral_Torse", step_bytes=10000000))

    def test_simplified_fastener_geom_screw_and_washer(self):
        screw = {
            "total_volume_mm3": 255.2264,
            "local_bodies": [{
                "bbox_mm": {"min": [-3.5, -3.5, -8.0], "max": [3.5, 3.5, 8.0]},
            }],
        }
        gs = compute_simplified_fastener_geom(screw)
        self.assertEqual(gs["kind"], "cylinder")
        self.assertEqual(gs["axis"], [0.0, 0.0, 1.0])
        self.assertAlmostEqual(gs["height_mm"], 16.0, places=4)
        vol_s = math.pi * (gs["outer_radius_mm"] ** 2) * gs["height_mm"]
        self.assertAlmostEqual(vol_s, 255.2264, places=1)

        washer = {
            "total_volume_mm3": 64.889,
            "local_bodies": [
                {"bbox_mm": {"min": [-3.7973, -3.7972, -0.1213], "max": [3.7973, 3.7972, 1.042]}},
                {"bbox_mm": {"min": [-3.7973, -3.7972, -1.165], "max": [3.7973, 3.7972, -0.0017]}},
            ],
        }
        gw = compute_simplified_fastener_geom(washer)
        self.assertEqual(gw["kind"], "ring")
        self.assertEqual(gw["axis"], [0.0, 0.0, 1.0])
        self.assertAlmostEqual(gw["height_mm"], 2.207, places=3)
        vol_w = math.pi * (gw["outer_radius_mm"] ** 2 - gw["inner_radius_mm"] ** 2) * gw["height_mm"]
        self.assertAlmostEqual(vol_w, 64.889, places=1)

    def test_match_bodies_to_fusion_reordered(self):
        fusion_bodies = [
            {"name": "Torse_Haut_C2", "volume_mm3": 484503.72, "is_visible": True},
            {"name": "Torse droit", "volume_mm3": 120000.0, "is_visible": False},
            {"name": "ceinture", "volume_mm3": 16124.35, "is_visible": True},
        ]
        physcad_bodies = [
            {"id": "f1.0", "volume_mm3": 16123.25},
            {"id": "f1.1", "volume_mm3": 489624.16},
            {"id": "f1.2", "volume_mm3": 120010.0},
        ]
        m = match_bodies_to_fusion(physcad_bodies, fusion_bodies)
        self.assertEqual(m["f1.0"]["name"], "ceinture")
        self.assertEqual(m["f1.1"]["name"], "Torse_Haut_C2")
        self.assertEqual(m["f1.2"]["name"], "Torse droit")
        self.assertFalse(m["f1.2"]["is_visible"])


class TestMCPParsing(unittest.TestCase):
    def test_direct_json(self):
        raw = '{"jsonrpc":"2.0","id":1,"result":{"content":[{"type":"text","text":"{\\"version\\": \\"0.9.45\\"}"}]}}'
        rpc = parse_mcp_response("application/json", raw)
        payload = extract_tool_payload(rpc)
        self.assertEqual(payload, {"version": "0.9.45"})

    def test_sse_stream(self):
        raw = 'event: message\ndata: {"jsonrpc":"2.0","id":2,"result":{"content":[{"type":"text","text":"{\\"ok\\": true}"}]}}\n\n'
        rpc = parse_mcp_response("text/event-stream", raw)
        self.assertEqual(extract_tool_payload(rpc), {"ok": True})

    def test_json_with_data_substring(self):
        # Verifie qu'un JSON pur contenant la chaine "data:" n'est pas pris pour du SSE
        raw = '{"jsonrpc":"2.0","id":3,"result":{"content":[{"type":"text","text":"desc has data: inside"}]}}'
        rpc = parse_mcp_response("application/json", raw)
        self.assertEqual(extract_tool_payload(rpc), "desc has data: inside")

    def test_error_raises(self):
        raw = {"jsonrpc": "2.0", "id": 4, "result": {"isError": True, "content": [{"type": "text", "text": "bad arg"}]}}
        with self.assertRaises(PhysCADMCPError):
            extract_tool_payload(raw)


class TestBrowserOrganizer(unittest.TestCase):
    def test_plan_and_apply_idempotent(self):
        manifest = {
            "occurrences": [
                {"full_path": "Plastron_Ventral_Torse:1", "instance_name": "Plastron_Ventral_Torse:1", "parent_path": "Root", "world_com_mm": [0, 0, 1200]},
                {"full_path": "Vis_M4:1", "instance_name": "Vis CHC M4x16 [90128A214]:1", "parent_path": "Root", "world_com_mm": [0, 0, 1205]},
                {"full_path": "RS04 droit:1+Vis_R:1", "instance_name": "1_2_05_020068_1:1", "parent_path": "RS04 droit:1", "world_com_mm": [0, 0, 0]},
                {"full_path": "Vis_Orpheline:1", "instance_name": "Vis CHC M5x20 [92290A242]:1", "parent_path": "Root", "world_com_mm": [500, 500, 500]},
            ],
            "joints": [{"occ_one": "Vis_M4:1", "occ_two": "Plastron_Ventral_Torse:1"}],
            "rigid_groups": [],
        }
        plan = _org_mod.build_folder_plan(manifest)
        self.assertEqual(plan["Plastron_Ventral_Torse:1"], ("01_Carenages_et_Plastron", None))
        self.assertEqual(plan["Vis_M4:1"], ("01_Carenages_et_Plastron", "Visserie"))
        self.assertEqual(plan["RS04 droit:1+Vis_R:1"], ("04_Epaules_RS04_Droit", "Visserie"))
        self.assertEqual(plan["Vis_Orpheline:1"], ("99_Visserie_Non_Rattachee", "M5"))

        doc = {
            "nextId": 20,
            "components": [
                {"id": "root", "name": "Master", "parent": None, "visible": True},
                {"id": "c0", "name": "Component 1", "parent": "root", "visible": True},
                {"id": "c2", "name": "Plastron", "parent": "root", "visible": True},
                {"id": "c3", "name": "Vis_M4", "parent": "root", "visible": True},
                {"id": "c4", "name": "Vis_R", "parent": "root", "visible": True},
                {"id": "c5", "name": "Vis_Orpheline", "parent": "root", "visible": True},
                {"id": "c9", "name": "OrphanEmpty", "parent": "root", "visible": True},
            ],
            "features": [{"id": "f2", "component": "c2"}, {"id": "f3", "component": "c3"}, {"id": "f4", "component": "c4"}, {"id": "f5", "component": "c5"}],
            "featureGroups": [],
        }
        state = {
            "occurrences": {
                "Plastron_Ventral_Torse:1": {"comps": ["c2"]},
                "Vis_M4:1": {"comps": ["c3"]},
                "RS04 droit:1+Vis_R:1": {"comps": ["c4"]},
                "Vis_Orpheline:1": {"comps": ["c5"]},
            }
        }
        res1 = _org_mod.apply_plan_to_doc(doc, state, plan, remove_orphans=True)
        self.assertEqual(res1["moved"], 4)
        self.assertEqual(res1["missing"], 0)
        self.assertEqual(res1["removed_orphans"], ["c9"])
        folders_1 = [c for c in doc["components"] if c.get("folder")]
        res2 = _org_mod.apply_plan_to_doc(doc, state, plan, remove_orphans=True)
        folders_2 = [c for c in doc["components"] if c.get("folder")]
        self.assertEqual(len(folders_1), len(folders_2))
        self.assertEqual(res2["removed_orphans"], [])

    def test_rename_clean_and_motor_fold(self):
        self.assertEqual(
            _ren_mod.clean_display_name("Bride Epaule(Symétrie miroir)"),
            "Bride Epaule (Miroir)",
        )
        self.assertEqual(
            _ren_mod.clean_display_name("Vis CHC M4x25 [91292A122]"),
            "Vis CHC M4x25 [91292A122]",
        )
        self.assertEqual(
            _ren_mod.clean_display_name("1_2_05_025121_1 (1)(Symétrie miroir)(Symétrie miroir)"),
            "1_2_05_025121_1 (1) (Miroir x2)",
        )
        self.assertEqual(_ren_mod.motor_subfolder_name({"parent_path": "EL05:1+sub"}), "Moteur_EL05")
        self.assertEqual(_ren_mod.motor_subfolder_name({"parent_path": "RS04 droit:1+sub"}), "Moteur_RS04")
        self.assertEqual(_ren_mod.motor_subfolder_name({"parent_path": "Bassin_Pelvis [ASV1_200]:1+RS06 v1:1"}), "Moteur_RS06")
        self.assertIsNone(_ren_mod.motor_subfolder_name({"parent_path": "Root"}))


class TestAuditAndSovereignExport(unittest.TestCase):
    def test_compose_moves_to_mat4(self):
        moves = [
            {"rotate": {"center": [0.0, 0.0, 0.0], "axis": [0.0, 0.0, 1.0], "angle": 90.0}, "translate": [0.0, 0.0, 0.0]},
            {"translate": [10.0, 20.0, 30.0]},
        ]
        m = _aud_mod.compose_moves_to_mat4(moves)
        orig, x_ax, y_ax, z_ax = _aud_mod.mat4_to_frame(m)
        p = apply_rigid_transform([1.0, 0.0, 0.0], x_ax, y_ax, z_ax, orig)
        for got, exp in zip(p, [10.0, 21.0, 30.0]):
            self.assertAlmostEqual(got, exp, places=5)

        # Rotation autour d'un centre decale
        moves_c = [
            {"rotate": {"center": [5.0, 0.0, 0.0], "axis": [0.0, 0.0, 1.0], "angle": 180.0}},
        ]
        mc = _aud_mod.compose_moves_to_mat4(moves_c)
        oc, xc, yc, zc = _aud_mod.mat4_to_frame(mc)
        pc = apply_rigid_transform([6.0, 0.0, 2.0], xc, yc, zc, oc)
        for got, exp in zip(pc, [4.0, 0.0, 2.0]):
            self.assertAlmostEqual(got, exp, places=5)

    def test_classify_holes_from_faces(self):
        cyls = [
            {"diameter_mm": 3.0, "origin_global_mm": [0, 0, 0], "axis": [0, 0, 1], "is_hole": True},
            {"diameter_mm": 4.5, "origin_global_mm": [1, 0, 0], "axis": [0, 0, 1], "is_hole": True},
            {"diameter_mm": 5.5, "origin_global_mm": [2, 0, 0], "axis": [0, 0, 1], "is_hole": True},
            {"diameter_mm": 120.0, "origin_global_mm": [3, 0, 0], "axis": [0, 0, 1], "is_hole": True},
            {"diameter_mm": 4.5, "origin_global_mm": [4, 0, 0], "axis": [0, 0, 1], "is_hole": False},
        ]
        cones = [
            {"full_angle_deg": 90.0, "origin_global_mm": [0, 1, 0], "axis": [0, 0, 1]},
            {"full_angle_deg": 60.0, "origin_global_mm": [0, 2, 0], "axis": [0, 0, 1]},
        ]
        bk = _aud_mod.classify_holes_from_faces(cyls, cones, "Waist_Plate", "Waist_Plate:1")
        self.assertEqual(len(bk["dowel_pins_dia_3mm"]), 1)
        self.assertEqual(len(bk["clearance_holes_m4_dia_4_5mm"]), 1)
        self.assertEqual(len(bk["clearance_holes_m5_dia_5_5mm"]), 1)
        self.assertEqual(len(bk["large_bores"]), 1)
        self.assertEqual(len(bk["countersinks_90deg_fhc_m4"]), 1)

    def test_purge_orphans(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            for fn in ("keep.step", "orphan.step", "old.stp", "dbot_cad_manifest.json"):
                with open(os.path.join(td, fn), "w", encoding="utf-8") as f:
                    f.write("x")
            purged = _exp_mod.purge_orphans(td, {"keep.step"})
            self.assertEqual(sorted(purged), ["old.stp", "orphan.step"])
            remaining = sorted(os.listdir(td))
            self.assertEqual(remaining, ["dbot_cad_manifest.json", "keep.step"])


class TestSnapshotVersioning(unittest.TestCase):
    def test_should_exclude_relpath(self):
        self.assertTrue(_snap_mod.should_exclude_relpath(".DS_Store"))
        self.assertTrue(_snap_mod.should_exclude_relpath("parts/.DS_Store"))
        self.assertTrue(_snap_mod.should_exclude_relpath("Torse_Full_All_Master.physcad.bak"))
        self.assertTrue(_snap_mod.should_exclude_relpath("Torse_Full_All_Master.physcad.bak_before_c1_fix"))
        self.assertTrue(_snap_mod.should_exclude_relpath(".Torse_Full_All_Master.physcad.autosave.2"))
        self.assertTrue(_snap_mod.should_exclude_relpath("root_archive/foo.step"))
        self.assertTrue(_snap_mod.should_exclude_relpath("x.tmp"))
        self.assertFalse(_snap_mod.should_exclude_relpath("Torse_Full_All_Master.physcad"))
        self.assertFalse(_snap_mod.should_exclude_relpath("parts/Waist_Plate.physcad"))
        self.assertFalse(_snap_mod.should_exclude_relpath("manifest_fusion.json"))

    def test_detect_physcad_version(self):
        import plistlib
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            contents = os.path.join(td, "Contents")
            os.makedirs(contents)
            with open(os.path.join(contents, "Info.plist"), "wb") as f:
                plistlib.dump({"CFBundleShortVersionString": "0.9.47"}, f)
            self.assertEqual(_snap_mod.detect_physcad_version(td), "0.9.47")
            self.assertEqual(_snap_mod.detect_physcad_version(os.path.join(td, "missing.app")), "unknown")

    def test_create_milestone_zip_and_registry(self):
        import json
        import tempfile
        import zipfile
        with tempfile.TemporaryDirectory() as td:
            src = os.path.join(td, "Torse_Full_All")
            lib = os.path.join(td, "_Bibliotheque_Moteurs_RobStride")
            parts = os.path.join(src, "parts")
            os.makedirs(parts)
            os.makedirs(lib)
            with open(os.path.join(src, "Torse_Full_All_Master.physcad"), "w", encoding="utf-8") as f:
                f.write("{}")
            with open(os.path.join(src, "Torse_Full_All_Master.physcad.bak"), "w", encoding="utf-8") as f:
                f.write("{}")
            with open(os.path.join(src, "manifest_fusion.json"), "w", encoding="utf-8") as f:
                f.write("{}")
            with open(os.path.join(parts, "Waist.physcad"), "w", encoding="utf-8") as f:
                f.write("{}")
            with open(os.path.join(parts, "Waist.physcad.bak_old"), "w", encoding="utf-8") as f:
                f.write("{}")
            with open(os.path.join(lib, "RS04.physcad"), "w", encoding="utf-8") as f:
                f.write("{}")

            out_zip = os.path.join(td, "archives", "snap.zip")
            size_mib, sha256, fcount = _snap_mod.create_milestone_zip(src, lib, "Torse_Full_All_Master.physcad", out_zip)
            self.assertGreaterEqual(size_mib, 0.0)
            self.assertEqual(len(sha256), 64)
            self.assertEqual(fcount, 4)
            with zipfile.ZipFile(out_zip, "r") as zf:
                names = sorted(zf.namelist())
                self.assertEqual(
                    names,
                    [
                        "Torse_Full_All/Torse_Full_All_Master.physcad",
                        "Torse_Full_All/manifest_fusion.json",
                        "Torse_Full_All/parts/Waist.physcad",
                        "_Bibliotheque_Moteurs_RobStride/RS04.physcad",
                    ],
                )

            jp, mp = _snap_mod.update_versions_registry(
                os.path.join(td, "archives"),
                {
                    "date": "2026-12-26 09:30:00",
                    "sub": "torse",
                    "rev": "v55",
                    "physcad_version": "0.9.47",
                    "mass_g": 18129.03,
                    "restic_id": "9da133fa1234",
                    "zip_file": "snap.zip",
                    "zip_size_mib": 1.23,
                    "zip_sha256": sha256,
                    "note": "test | note",
                },
            )
            self.assertTrue(os.path.isfile(jp))
            self.assertTrue(os.path.isfile(mp))
            with open(jp, "r", encoding="utf-8") as f:
                recs = json.load(f)
            self.assertEqual(len(recs), 1)
            with open(mp, "r", encoding="utf-8") as f:
                md = f.read()
            self.assertIn("`v55`", md)
            self.assertIn("9da133fa", md)
            self.assertIn("test / note", md)


class TestSovereignFEACCX(unittest.TestCase):
    def test_compute_nodal_loads_moment_equilibrium(self):
        nodes = {
            1: (10.0, 0.0, 0.0),
            2: (-10.0, 0.0, 0.0),
            3: (0.0, 0.0, 10.0),
            4: (0.0, 0.0, -10.0),
        }
        loads = [
            {"kind": "moment", "vec": [0.0, 1000.0, 0.0], "center": [0.0, 0.0, 0.0]},
            {"kind": "force", "vec": [0.0, -40.0, 0.0]},
        ]
        nodal = _fea_mod.compute_nodal_loads(nodes, [1, 2, 3, 4], loads)
        fx = sum(v[0] for v in nodal.values())
        fy = sum(v[1] for v in nodal.values())
        fz = sum(v[2] for v in nodal.values())
        self.assertAlmostEqual(fx, 0.0, places=6)
        self.assertAlmostEqual(fy, -40.0, places=6)
        self.assertAlmostEqual(fz, 0.0, places=6)
        my = sum(nodes[n][2] * nodal[n][0] - nodes[n][0] * nodal[n][2] for n in nodal)
        self.assertAlmostEqual(my, 1000.0, places=5)

    def test_write_ccx_inp_orthotropic_modal_and_buckle(self):
        import tempfile
        nodes = {i: (float(i), 0.0, 0.0) for i in range(1, 11)}
        elems = [(1, list(range(1, 11)))]
        with tempfile.TemporaryDirectory() as td:
            p_ortho = _fea_mod.write_ccx_inp(
                os.path.join(td, "ortho"), nodes, elems, [1], {2: [0.0, -10.0, 0.0]},
                "pa12_cf_fdm_orthotropic", analysis_type="static",
            )
            txt = open(p_ortho, encoding="utf-8").read()
            self.assertIn("*ELASTIC, TYPE=ENGINEERING CONSTANTS", txt)
            self.assertIn("4800.0, 4800.0, 2100.0", txt)

            p_modal = _fea_mod.write_ccx_inp(
                os.path.join(td, "modal"), nodes, elems, [1], {},
                "alu_7075_t651", analysis_type="modal", num_modes=4,
            )
            txt_m = open(p_modal, encoding="utf-8").read()
            self.assertIn("*FREQUENCY\n4", txt_m)

            p_buck = _fea_mod.write_ccx_inp(
                os.path.join(td, "buck"), nodes, elems, [1], {2: [0.0, -1.0, 0.0]},
                "alu_7075_t651", analysis_type="buckle", num_modes=3,
            )
            txt_b = open(p_buck, encoding="utf-8").read()
            self.assertIn("*BUCKLE\n3", txt_b)

    def test_parse_frd_and_export_vtu(self):
        import tempfile
        frd_sample = "\n".join([
            " -4  DISP        4    1",
            " -1         1 0.00000E+00 3.00000E-02 4.00000E-02",
            " -3",
            " -4  STRESS      6    1",
            " -1         1 1.00000E+02 0.00000E+00 0.00000E+00 0.00000E+00 0.00000E+00 0.00000E+00",
            " -3",
        ]) + "\n"
        with tempfile.TemporaryDirectory() as td:
            fp = os.path.join(td, "test.frd")
            open(fp, "w", encoding="utf-8").write(frd_sample)
            dmap, vmap, smap, stats = _fea_mod.parse_frd_results(fp)
            self.assertAlmostEqual(stats["u_max_mm"], 0.05, places=6)
            self.assertAlmostEqual(stats["vm_peak_mpa"], 100.0, places=4)
            self.assertIn(1, dmap)
            nodes = {i: (float(i), 0.0, 0.0) for i in range(1, 11)}
            elems = [(1, list(range(1, 11)))]
            vp = _fea_mod.export_vtu(os.path.join(td, "out.vtu"), nodes, elems, dmap, vmap, smap)
            vtxt = open(vp, encoding="utf-8").read()
            self.assertIn('UnstructuredGrid', vtxt)
            self.assertIn('VonMises_MPa', vtxt)
            self.assertIn('Sigma_ZZ_MPa', vtxt)

    def test_multi_assembly_tete_preset_and_snapshot_extra_libs(self):
        import tempfile
        import zipfile
        self.assertIn("tete", _snap_mod.SUBASSEMBLY_DEFAULTS)
        self.assertIn("_Bibliotheque_Capteurs", _snap_mod.SUBASSEMBLY_DEFAULTS["tete"]["extra_libs"])
        self.assertIn("_Bibliotheque_Interfaces", _snap_mod.SUBASSEMBLY_DEFAULTS["tete"]["extra_libs"])
        self.assertIn("_Bibliotheque_Interfaces", _snap_mod.SUBASSEMBLY_DEFAULTS["torse"]["extra_libs"])
        with tempfile.TemporaryDirectory() as td:
            src = os.path.join(td, "Tete_Cou")
            lib_m = os.path.join(td, "_Bibliotheque_Moteurs_RobStride")
            lib_c = os.path.join(td, "_Bibliotheque_Capteurs")
            os.makedirs(src, exist_ok=True)
            os.makedirs(lib_m, exist_ok=True)
            os.makedirs(lib_c, exist_ok=True)
            with open(os.path.join(src, "Tete_Cou_Master.physcad"), "w", encoding="utf-8") as f:
                f.write("{}")
            with open(os.path.join(src, "Coque_Avant_H2_PA12CF.stl"), "wb") as f:
                f.write(b"STL")
            with open(os.path.join(src, "Coque_Avant_H2_PA12CF.ply"), "wb") as f:
                f.write(b"PLY")
            with open(os.path.join(src, "Tete_Cou_Master.physcad.bak"), "w", encoding="utf-8") as f:
                f.write("{}")
            with open(os.path.join(lib_m, "EL05_RobStride.physcad"), "w", encoding="utf-8") as f:
                f.write("{}")
            with open(os.path.join(lib_c, "OAK_D_Pro_Simple.physcad"), "w", encoding="utf-8") as f:
                f.write("{}")
            out_zip = os.path.join(td, "tete_v1.zip")
            _, _, fcount = _snap_mod.create_milestone_zip(
                src, lib_m, "Tete_Cou_Master.physcad", out_zip, extra_lib_dirs=[lib_c]
            )
            self.assertEqual(fcount, 5)
            with zipfile.ZipFile(out_zip, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("Tete_Cou/Tete_Cou_Master.physcad", names)
                self.assertIn("Tete_Cou/Coque_Avant_H2_PA12CF.stl", names)
                self.assertIn("Tete_Cou/Coque_Avant_H2_PA12CF.ply", names)
                self.assertIn("_Bibliotheque_Capteurs/OAK_D_Pro_Simple.physcad", names)
                self.assertNotIn("Tete_Cou/Tete_Cou_Master.physcad.bak", names)

    def test_audit_native_visibility_and_exclusion(self):
        by_comp = {
            "root": {"id": "root", "name": "Master", "parent": None, "visible": True},
            "c_hide": {"id": "c_hide", "name": "ParentHidden", "parent": "root", "visible": False},
            "c_child": {"id": "c_child", "name": "ChildVis", "parent": "c_hide", "visible": True},
            "c_ok": {"id": "c_ok", "name": "OkComp", "parent": "root", "visible": True},
        }
        self.assertFalse(_aud_mod.is_component_tree_visible("c_child", by_comp))
        self.assertTrue(_aud_mod.is_component_tree_visible("c_ok", by_comp))
        self.assertTrue(_aud_mod.is_excluded_virtual_body("05_Keepout_HP_5W", "Body 5"))
        self.assertTrue(_aud_mod.is_excluded_virtual_body("H2_head_yaw_108_local", "x"))
        self.assertFalse(_aud_mod.is_excluded_virtual_body("04_Berceau", "Platine_OAKD_VESA_7075"))


if __name__ == "__main__":
    unittest.main()
