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


if __name__ == "__main__":
    unittest.main()
