#!/usr/bin/env python3
"""Tests unitaires pour audit_dbot_security et git_hook_pre_commit."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SECURITY_DIR = Path(__file__).resolve().parent
if str(SECURITY_DIR) not in sys.path:
    sys.path.insert(0, str(SECURITY_DIR))

import audit_dbot_security  # noqa: E402
import git_hook_pre_commit  # noqa: E402


class TestAuditDbotSecurity(unittest.TestCase):
    def test_cve_freshness_missing_fresh_and_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state_path = Path(tmp) / ".last_full_cve_audit.json"
            now = datetime(2026, 11, 28, 18, 0, tzinfo=timezone.utc)

            missing = audit_dbot_security.load_cve_freshness(max_age_days=7, state_path=state_path, now=now)
            self.assertFalse(missing["exists"])
            self.assertTrue(missing["stale"])

            audit_dbot_security._write_json_atomic(
                state_path,
                {
                    "last_run_at": (now - timedelta(days=2)).isoformat(),
                    "sca_passed": True,
                    "cve_count": 0,
                    "vulnerable_packages_count": 0,
                },
            )
            fresh = audit_dbot_security.load_cve_freshness(max_age_days=7, state_path=state_path, now=now)
            self.assertTrue(fresh["exists"])
            self.assertFalse(fresh["stale"])
            self.assertAlmostEqual(fresh["age_days"], 2.0, places=2)

            audit_dbot_security._write_json_atomic(
                state_path,
                {
                    "last_run_at": (now - timedelta(days=9)).isoformat(),
                    "sca_passed": False,
                    "cve_count": 5,
                    "vulnerable_packages_count": 2,
                },
            )
            stale = audit_dbot_security.load_cve_freshness(max_age_days=7, state_path=state_path, now=now)
            self.assertTrue(stale["exists"])
            self.assertTrue(stale["stale"])
            self.assertEqual(stale["cve_count"], 5)

    def test_secret_scanning_handles_ellipsis_and_placeholders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Chaine synthetique construite dynamiquement pour ne pas polluer le code source du test
            fake_openai = "sk-" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
            fake_hf = "hf_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6"
            placeholder_url = "https://user:examplepass@example.com/api"
            doc_ellipsis = 'OPENAI_API_KEY="sk-..."'

            clean_file = root / "clean.py"
            clean_file.write_text(f"{placeholder_url}\n{doc_ellipsis}\n", encoding="utf-8")
            self.assertEqual(audit_dbot_security.run_secret_scanning([clean_file]), "passed")

            leaked_same_line = root / "leak_with_dots.md"
            leaked_same_line.write_text(f'Note ... key="{fake_openai}"\n', encoding="utf-8")
            self.assertEqual(audit_dbot_security.run_secret_scanning([leaked_same_line]), "failed")

            leaked_hf = root / "leak_hf.py"
            leaked_hf.write_text(f'TOKEN = "{fake_hf}"\n', encoding="utf-8")
            self.assertEqual(audit_dbot_security.run_secret_scanning([leaked_hf]), "failed")

    def test_status_label_distinguishes_skipped_passed_warn_and_failed(self) -> None:
        self.assertEqual(audit_dbot_security._format_status_label("passed", fail_hint="x"), "PASSED")
        self.assertIn("SKIPPED", audit_dbot_security._format_status_label("skipped", fail_hint="x"))
        self.assertIn("ATTENTION", audit_dbot_security._format_status_label("warn", fail_hint="x"))
        self.assertIn("ACTION REQUISE", audit_dbot_security._format_status_label("failed", fail_hint="x"))

    def test_collect_bandit_targets_skips_non_python_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            md_file = root / "notes.md"
            py_file = root / "script.py"
            md_file.write_text("# Doc", encoding="utf-8")
            py_file.write_text("x = 1\n", encoding="utf-8")
            targets = audit_dbot_security._collect_bandit_targets([md_file, py_file])
            self.assertEqual(targets, [str(py_file)])

    def test_dependency_manifest_detection_and_cli_skipped_banner(self) -> None:
        self.assertTrue(git_hook_pre_commit._has_dependency_changes(["Code/security/requirements-mac-rag.txt"]))
        self.assertTrue(git_hook_pre_commit._has_dependency_changes(["pyproject.toml"]))
        self.assertFalse(git_hook_pre_commit._has_dependency_changes(["Code/rag/repair_db_sync.py"]))

        with tempfile.TemporaryDirectory() as tmp:
            py_file = Path(tmp) / "ok.py"
            py_file.write_text('"""Ok."""\nVALUE = 42\n', encoding="utf-8")
            res = subprocess.run(
                [
                    sys.executable,
                    str(SECURITY_DIR / "audit_dbot_security.py"),
                    "--skip-sca",
                    "--paths",
                    str(py_file),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
            self.assertIn("SKIPPED", res.stdout)
            self.assertIn("Audit Code Source (SAST)  : PASSED", res.stdout)


if __name__ == "__main__":
    unittest.main()
