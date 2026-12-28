#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests unitaires pour 13_bench_llm_physcad_mcp.py (sans Ollama ni PhysCAD)."""

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

SPEC = importlib.util.spec_from_file_location(
    "bench_llm_physcad_mcp",
    SCRIPT_DIR / "13_bench_llm_physcad_mcp.py",
)
BENCH = importlib.util.module_from_spec(SPEC)
assert SPEC is not None and SPEC.loader is not None
SPEC.loader.exec_module(BENCH)


class FakeClient:
    def __init__(self):
        self.calls = []
        self.active = "t_bench"

    def list_tools(self):
        names = list(BENCH.PROFILES["design"]) + ["document_save", "tab_switch", "app_quit", "model_loft"]
        return [
            {"name": n, "description": "desc " + n, "inputSchema": {"type": "object", "properties": {}}}
            for n in dict.fromkeys(names)
        ]

    def call(self, name, args=None):
        self.calls.append((name, args))
        if name == "tab_list":
            return {"active": self.active, "tabs": [{"id": "t1"}, {"id": "t_bench"}]}
        return {"ok": True, "name": name}


class TestBenchLlmPhysCAD(unittest.TestCase):
    def test_t1_analytical_volume_and_oracle_pass(self):
        self.assertAlmostEqual(BENCH.T1_EXPECTED_VOLUME_MM3, 28806.106, places=2)
        metrics = {
            "valid": True,
            "volume_mm3": 28806.11,
            "dims_sorted": [8.0, 50.0, 80.0],
        }
        verdict = BENCH.evaluate_t1_oracle(body_count=1, metrics=metrics, timeline_error_count=0)
        self.assertTrue(verdict["pass"])
        self.assertTrue(verdict["bbox_ok"])
        self.assertTrue(verdict["vol_ok"])

    def test_t1_oracle_fail_cases(self):
        bad_vol = {"valid": True, "volume_mm3": 32000.0, "dims_sorted": [8.0, 50.0, 80.0]}
        self.assertFalse(BENCH.evaluate_t1_oracle(1, bad_vol, 0)["pass"])

        bad_bbox = {"valid": True, "volume_mm3": 28806.11, "dims_sorted": [8.0, 48.0, 80.0]}
        self.assertFalse(BENCH.evaluate_t1_oracle(1, bad_bbox, 0)["pass"])

        bad_valid = {"valid": False, "volume_mm3": 28806.11, "dims_sorted": [8.0, 50.0, 80.0]}
        self.assertFalse(BENCH.evaluate_t1_oracle(1, bad_valid, 0)["pass"])

        ok_metrics = {"valid": True, "volume_mm3": 28806.11, "dims_sorted": [8.0, 50.0, 80.0]}
        self.assertFalse(BENCH.evaluate_t1_oracle(1, ok_metrics, 1)["pass"])
        self.assertFalse(BENCH.evaluate_t1_oracle(2, ok_metrics, 0)["pass"])

        err_cnt, err_list = BENCH.count_timeline_errors({"timeline": [{"id": "f3", "name": "Hole 1", "state": "error"}]})
        self.assertEqual(err_cnt, 1)
        self.assertIn("Hole 1", err_list[0])

    def test_forbidden_tools_filtered_and_blocked(self):
        fc = FakeClient()
        guard = BENCH.BenchSessionGuard(fc)
        guard.init_catalog()
        guard.protected_tabs = {"t1"}
        guard.bench_tab_id = "t_bench"

        exposed = {t["name"] for t in guard.filtered_tools}
        for bad in BENCH.FORBIDDEN_LLM_TOOLS:
            self.assertNotIn(bad, exposed)

        with tempfile.TemporaryDirectory() as tmp:
            txt, is_err, _ = guard.execute_llm_tool("document_save", {}, Path(tmp), "p")
            self.assertTrue(is_err)
            self.assertIn("interdit", txt)

            txt2, is_err2, _ = guard.execute_llm_tool(
                "proxy_call_tool",
                {"name": "document_open", "arguments": {"path": str(Path(tmp) / "x.physcad")}},
                Path(tmp),
                "p",
            )
            self.assertTrue(is_err2)
            self.assertIn("interdit", txt2)

            txt3, is_err3, _ = guard.execute_llm_tool(
                "proxy_call_tool",
                {"name": "model_loft", "arguments": {}},
                Path(tmp),
                "p",
            )
            self.assertFalse(is_err3)
            self.assertTrue(json.loads(txt3)["ok"])

            # Tab guard violation check
            fc.active = "t1"
            with self.assertRaises(RuntimeError):
                guard.execute_llm_tool("inspect_body", {"body": "b1"}, Path(tmp), "p")

    def test_openai_tool_conversion(self):
        tools = [{"name": "model_box", "description": "Create box", "inputSchema": {"type": "object", "properties": {}}}]
        conv = BENCH.mcp_tools_to_openai_tools(tools)
        self.assertEqual(len(conv), 1)
        self.assertEqual(conv[0]["type"], "function")
        self.assertEqual(conv[0]["function"]["name"], "model_box")
        self.assertIn("parameters", conv[0]["function"])

    def test_parse_model_spec(self):
        o = BENCH.parse_model_spec("ollama/qwen4:35b-a3b-kilo@xhigh")
        self.assertEqual(o["provider"], "ollama")
        self.assertEqual(o["model"], "qwen4:35b-a3b-kilo")
        self.assertEqual(o["effort"], "xhigh")

        u = BENCH.parse_model_spec("unsloth/Qwen4-35B-A3B-GGUF@high")
        self.assertEqual(u["provider"], "unsloth")
        self.assertEqual(u["model"], "unsloth/Qwen4-35B-A3B-GGUF")
        self.assertEqual(u["effort"], "high")

    def test_load_env_file_and_sha_verify(self):
        with tempfile.TemporaryDirectory() as tmp:
            envp = Path(tmp) / ".env"
            envp.write_text("# comment\nUNSLOTH_API_KEY='demo_key'\nUNSLOTH_BASE_URL=http://127.0.0.1:8888/v1\n", encoding="utf-8")
            vals = BENCH.load_env_file(envp)
            self.assertEqual(vals["UNSLOTH_API_KEY"], "demo_key")
            self.assertEqual(vals["UNSLOTH_BASE_URL"], "http://127.0.0.1:8888/v1")

            f1 = Path(tmp) / "a.bin"
            f1.write_bytes(b"hello")
            snap = BENCH.snapshot_source_hashes([f1])
            ok1, diffs1 = BENCH.verify_source_hashes(snap)
            self.assertTrue(ok1)
            self.assertEqual(diffs1, [])
            f1.write_bytes(b"hell0")
            ok2, diffs2 = BENCH.verify_source_hashes(snap)
            self.assertFalse(ok2)
            self.assertEqual(len(diffs2), 1)

    def test_report_markdown_clean_ascii(self):
        meta = {
            "timestamp": "2026-12-27T17:00:00",
            "physcad_version": "0.9.48",
            "physcad_port": 47173,
            "preset": "calibration",
            "integrity_ok": True,
            "integrity_diffs": [],
        }
        rows = [{
            "model_spec": "ollama/qwen4:35b-a3b-kilo@high",
            "task": "T1",
            "pass": True,
            "t_total_s": 42.5,
            "t_llm_s": 40.0,
            "t_mcp_s": 2.5,
            "cold_start_s": 12.0,
            "turns": 6,
            "mcp_calls": 8,
            "mcp_errors": 0,
            "oracle": {"volume_mm3": 28806.11, "vol_err_pct": 0.0, "bbox_ok": True, "timeline_errors": 0, "reasons": []},
            "png_path": "reports/sample.png",
        }]
        md = BENCH.render_report_markdown(meta, rows)
        self.assertIn("PASS", md)
        self.assertIn("Synthese & Classement Par Modele", md)
        self.assertNotIn("$", md)
        self.assertNotIn("\\text", md)

    def test_t2_oracle_6mm_plate(self):
        base = {"valid": True, "volume_mm3": 154022.57, "bbox": {"min": [-38.65, -77.84, 1030.06], "max": [137.44, 95.18, 1039.06], "size": [176.09, 173.03, 9.0]}}
        # Expected removed: 2 * pi * (1.65^2) * 6.0 = 102.6358 mm^3
        good = {"valid": True, "volume_mm3": 154022.57 - 102.64, "bbox": dict(base["bbox"])}
        v_good = BENCH.evaluate_t2_oracle(base, good, 0)
        self.assertTrue(v_good["pass"])
        self.assertAlmostEqual(v_good["expected_removed_mm3"], 102.64, places=1)

        bad_depth = {"valid": True, "volume_mm3": 154022.57 - 153.95, "bbox": dict(base["bbox"])}
        self.assertFalse(BENCH.evaluate_t2_oracle(base, bad_depth, 0)["pass"])

    def test_t3_oracle_multibody(self):
        base = {"valid": True, "volume_mm3": 51991.66, "bbox": {"min": [-40.5, -56.5, 1147.4], "max": [-9.8, 73.9, 1263.4], "size": [30.7, 130.4, 116.0]}}
        good = {"valid": True, "volume_mm3": 51920.0, "bbox": dict(base["bbox"])}
        self.assertTrue(BENCH.evaluate_t3_oracle(base, good, 0, base_body_count=5, cur_body_count=5)["pass"])
        self.assertFalse(BENCH.evaluate_t3_oracle(base, good, 0, base_body_count=5, cur_body_count=4)["pass"])
        tiny = {"valid": True, "volume_mm3": 51988.0, "bbox": dict(base["bbox"])}
        self.assertFalse(BENCH.evaluate_t3_oracle(base, tiny, 0, base_body_count=5, cur_body_count=5)["pass"])
        self.assertEqual(BENCH.select_target_body_id([{"id": "f11"}, {"id": "f1"}], "f1"), "f1")

    def test_full_models_ollama_grouped_before_unsloth(self):
        args = BENCH.parse_args(["--preset", "full", "--include-gemma"])
        specs = BENCH.build_model_specs(args)
        self.assertEqual(len(specs), 8)
        self.assertIn("ollama/gemma4:26b-kilo@low", specs)
        self.assertIn("unsloth/Qwen4-35B-A3B-GGUF@xhigh", specs)
        first_unsloth = next(i for i, s in enumerate(specs) if s.startswith("unsloth/"))
        for s in specs[:first_unsloth]:
            self.assertTrue(s.startswith("ollama/"))
        for s in specs[first_unsloth:]:
            self.assertTrue(s.startswith("unsloth/"))


if __name__ == "__main__":
    unittest.main()
