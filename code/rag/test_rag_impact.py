#!/opt/homebrew/bin/python3.11
"""Tests unitaires isoles pour la propagation d'impact D-Bot (Paliers 1 & 2)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

_RAG_DIR = str(Path(__file__).resolve().parent)
if _RAG_DIR not in sys.path:
    sys.path.insert(0, _RAG_DIR)

import rag_authority  # noqa: E402
import rag_impact_check  # noqa: E402
import rag_monitor_ui  # noqa: E402
import rag_okf  # noqa: E402


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    git_bin = shutil.which("git") or "/usr/bin/git"
    return subprocess.run(
        [git_bin, "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    )


def _init_git_repo(repo: Path) -> None:
    _git(repo, "init")
    _git(repo, "config", "user.email", "test@dbot.local")
    _git(repo, "config", "user.name", "DBot Tester")


class TestRagImpact(unittest.TestCase):
    def setUp(self) -> None:
        rag_authority.clear_authority_cache()

    def tearDown(self) -> None:
        rag_authority.clear_authority_cache()

    def test_okf_historical_status_and_authority_badge(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "docs"
            sub = root / "Annexes" / "RAG"
            sub.mkdir(parents=True)
            hist_md = sub / "STUDY_Benchmarks_20261121.md"
            hist_md.write_text(
                "---\n"
                "type: study\n"
                "title: Benchmark historique\n"
                "status: historical\n"
                "updated: 2026-11-21\n"
                "---\n\n"
                "# Benchmark\n\nContenu fige.\n",
                encoding="utf-8",
            )
            fm = rag_okf.parse_okf_frontmatter(hist_md)
            self.assertTrue(fm["has_frontmatter"])
            self.assertTrue(fm["is_historical"])
            self.assertFalse(fm["is_archived"])

            audit = rag_okf.validate_okf_corpus(root)
            self.assertEqual(len(audit["historical_by_frontmatter"]), 1)
            self.assertEqual(len(audit["archived_by_frontmatter"]), 0)

            auth = rag_authority.DocumentAuthorityIndex(root)
            meta = auth.resolve("Annexes/RAG/STUDY_Benchmarks_20261121.md")
            self.assertEqual(meta["freshness_status"], "HISTORICAL")
            self.assertIn("HISTORIQUE FIGE", meta["authority_badge"])
            self.assertTrue(meta["okf_is_historical"])

    def test_parade1_cosmetic_vs_structural_diff(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rules_cfg = {"structural_exclusions": ["Archives/**"], "rules": []}

            cosmetic_diff = (
                "diff --git a/doc.md b/doc.md\n"
                "--- a/doc.md\n"
                "+++ b/doc.md\n"
                "@@ -10 +10 @@\n"
                "-Ceci est une phrase sans faute d ortographe.\n"
                "+Ceci est une phrase sans faute d'orthographe.\n"
            )
            ok_cosmetic, reasons_cos = rag_impact_check.classify_change_structural(
                root, "01_Mecanique/DOSSIER_A.md", cosmetic_diff, rules_cfg
            )
            self.assertFalse(ok_cosmetic)
            self.assertEqual(reasons_cos, ["cosmetic_prose_only"])

            num_diff = (
                "diff --git a/doc.md b/doc.md\n"
                "+++ b/doc.md\n"
                "+Masse torse : 15,87 kg\n"
            )
            ok_num, reasons_num = rag_impact_check.classify_change_structural(
                root, "01_Mecanique/DOSSIER_A.md", num_diff, rules_cfg
            )
            self.assertTrue(ok_num)
            self.assertIn("numeric_or_spec", reasons_num)

            fm_diff = "--- a/doc.md\n+++ b/doc.md\n-cad_version: v53\n+cad_version: v54\n"
            ok_fm, reasons_fm = rag_impact_check.classify_change_structural(
                root, "01_Mecanique/DOSSIER_A.md", fm_diff, rules_cfg
            )
            self.assertTrue(ok_fm)
            self.assertIn("frontmatter_meta", reasons_fm)

            tbl_diff = "+++ b/doc.md\n+| Piece | 12 mm | 150 g |\n"
            ok_tbl, reasons_tbl = rag_impact_check.classify_change_structural(
                root, "01_Mecanique/DOSSIER_A.md", tbl_diff, rules_cfg
            )
            self.assertTrue(ok_tbl)
            self.assertIn("table_row", reasons_tbl)

    def test_burst_multi_commits_historical_exclusion_batch_and_ack(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            _init_git_repo(root)

            (root / "Code" / "rag").mkdir(parents=True)
            (root / "01_Mecanique_et_Chassis" / "Torse_et_Bassin" / "Audits").mkdir(parents=True)
            (root / "05_Gestion_Projet").mkdir(parents=True)
            (root / "Annexes" / "RAG").mkdir(parents=True)

            rules_path = root / "Code" / "rag" / "impact_rules.yaml"
            rules_path.write_text(
                "version: 1\n"
                "structural_exclusions:\n"
                "  - 'Archives/**'\n"
                "rules:\n"
                "  - id: cad_torse\n"
                "    label: 'CAO Torse'\n"
                "    category: mechanical_cad\n"
                "    severity: high\n"
                "    triggers_fea_check: true\n"
                "    source_globs:\n"
                "      - '01_Mecanique_et_Chassis/Torse_et_Bassin/Audits/AUDIT_METROLOGIQUE_Torse_et_Bassin.json'\n"
                "    target_globs:\n"
                "      - '05_Gestion_Projet/FINAL_Liste_Achats_BOM.md'\n"
                "      - '05_Gestion_Projet/ROADMAP_STRATEGIQUE_V1.md'\n"
                "    notes: 'Revalider FEA torse'\n",
                encoding="utf-8",
            )

            cad_json = root / "01_Mecanique_et_Chassis" / "Torse_et_Bassin" / "Audits" / "AUDIT_METROLOGIQUE_Torse_et_Bassin.json"
            cad_json.write_text(json.dumps({"cad_version": "v54", "mass_kg": 15.87}), encoding="utf-8")

            src_elec = root / "02_Electronique_et_Energie_FINAL.md"
            src_elec.write_text(
                "---\ntype: final\ntitle: Energie\nstatus: active\nupdated: 2026-12-01\n---\n\nTension : 48 V.\n",
                encoding="utf-8",
            )

            bom_md = root / "05_Gestion_Projet" / "FINAL_Liste_Achats_BOM.md"
            bom_md.write_text(
                "---\n"
                "type: bom\n"
                "title: BOM Globale\n"
                "status: active\n"
                "updated: 2026-12-01\n"
                "depends_on:\n"
                "  - /02_Electronique_et_Energie_FINAL.md\n"
                "---\n\nMasse : 15,87 kg\n",
                encoding="utf-8",
            )

            roadmap_md = root / "05_Gestion_Projet" / "ROADMAP_STRATEGIQUE_V1.md"
            roadmap_md.write_text("# Roadmap\n\n- [ ] Test\n", encoding="utf-8")

            hist_doc = root / "Annexes" / "RAG" / "STUDY_Benchmark_Old.md"
            hist_doc.write_text(
                "---\n"
                "type: study\n"
                "title: Benchmark fige\n"
                "status: frozen\n"
                "updated: 2026-11-21\n"
                "depends_on:\n"
                "  - /02_Electronique_et_Energie_FINAL.md\n"
                "---\n\nAncienne mesure.\n",
                encoding="utf-8",
            )

            _git(root, "add", ".")
            _git(root, "commit", "-m", "baseline")
            baseline_head = rag_impact_check.get_git_head(root)

            state_path = root / ".rag_impact_state.json"
            rag_impact_check.save_impact_state(
                state_path,
                {"version": 1, "baseline_commit": baseline_head, "acknowledged_items": {}, "acknowledged_sources": {}},
            )

            # Rafale : commit 1 (CAO JSON) + commit 2 (Electronique) + modif non commitee sur Roadmap (updated_in_batch)
            cad_json.write_text(json.dumps({"cad_version": "v55", "mass_kg": 16.40}), encoding="utf-8")
            _git(root, "add", str(cad_json))
            _git(root, "commit", "-m", "burst 1 cad")

            src_elec.write_text(
                "---\ntype: final\ntitle: Energie\nstatus: active\nupdated: 2026-12-13\n---\n\nTension : 50 V.\n",
                encoding="utf-8",
            )
            _git(root, "add", str(src_elec))
            _git(root, "commit", "-m", "burst 2 elec")

            # Roadmap co-modifiee dans le meme lot -> doit passer en updated_in_batch
            roadmap_md.write_text("# Roadmap\n\n- [ ] Masse 16,40 kg mise a jour\n", encoding="utf-8")

            report = rag_impact_check.compute_impact_report(
                root,
                rules_path=rules_path,
                state_path=state_path,
            )
            self.assertEqual(report["pending_targets"], 1)
            self.assertEqual(report["updated_in_batch_targets"], 1)
            self.assertEqual(len(report["fea_revalidation_targets"]), 1)
            self.assertEqual(report["fea_revalidation_targets"][0]["flag"], "FEA_REVALIDATION_REQUIRED")
            self.assertNotIn("$", report["brief_text"])

            by_rel = {item["rel_path"]: item for item in report["impacted_targets"]}
            self.assertEqual(by_rel["05_Gestion_Projet/FINAL_Liste_Achats_BOM.md"]["status"], "pending")
            self.assertEqual(
                set(by_rel["05_Gestion_Projet/FINAL_Liste_Achats_BOM.md"]["via_sources"]),
                {
                    "01_Mecanique_et_Chassis/Torse_et_Bassin/Audits/AUDIT_METROLOGIQUE_Torse_et_Bassin.json",
                    "02_Electronique_et_Energie_FINAL.md",
                },
            )
            self.assertEqual(by_rel["05_Gestion_Projet/ROADMAP_STRATEGIQUE_V1.md"]["status"], "updated_in_batch")

            # Parade n° 2 : le doc historical/frozen est exclu et trace dans excluded_historical
            hist_rels = {item["rel_path"] for item in report["excluded_historical"]}
            self.assertIn("Annexes/RAG/STUDY_Benchmark_Old.md", hist_rels)
            self.assertNotIn("Annexes/RAG/STUDY_Benchmark_Old.md", by_rel)

            # Acquittement par paire (ne bloque pas si la source rechange plus tard !)
            ack_one = rag_impact_check.acknowledge_impact(
                root,
                scope="pair",
                source_rel_path="02_Electronique_et_Energie_FINAL.md",
                target_rel_path="05_Gestion_Projet/FINAL_Liste_Achats_BOM.md",
                reason="verifie_ok",
                state_path=state_path,
                rules_path=rules_path,
            )
            # La source CAO impacte encore BOM -> toujours pending
            self.assertEqual(ack_one["pending_targets"], 1)

            # Acquittement global
            ack_all = rag_impact_check.acknowledge_impact(
                root,
                scope="all",
                reason="lot_traite",
                state_path=state_path,
                rules_path=rules_path,
            )
            self.assertEqual(ack_all["pending_targets"], 0)
            self.assertEqual(ack_all["fea_revalidation_targets"], [])

            # Re-modification de la source electronique -> doit reactiver l'impact !
            src_elec.write_text(
                "---\ntype: final\ntitle: Energie\nstatus: active\nupdated: 2026-12-14\n---\n\nTension : 54 V.\n",
                encoding="utf-8",
            )
            _git(root, "add", str(src_elec))
            _git(root, "commit", "-m", "burst 3 elec")
            reopened = rag_impact_check.compute_impact_report(
                root,
                rules_path=rules_path,
                state_path=state_path,
            )
            self.assertEqual(reopened["pending_targets"], 1)

    def test_monitor_api_impact_endpoints_safe_under_indexing_lock(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_dir = root / "db"
            docs_dir = root / "docs"
            db_dir.mkdir()
            docs_dir.mkdir()
            (db_dir / ".indexing.lock").write_text("active", encoding="utf-8")

            _init_git_repo(docs_dir)
            src = docs_dir / "Source.md"
            src.write_text("---\ntype: final\nstatus: active\n---\n\nMasse : 10 kg\n", encoding="utf-8")
            tgt = docs_dir / "Cible.md"
            tgt.write_text(
                "---\ntype: dossier_technique\nstatus: active\ndepends_on:\n  - Source.md\n---\n\nInit.\n",
                encoding="utf-8",
            )
            _git(docs_dir, "add", ".")
            _git(docs_dir, "commit", "-m", "init")

            src.write_text("---\ntype: final\nstatus: active\n---\n\nMasse : 12 kg\n", encoding="utf-8")

            app = rag_monitor_ui.create_app(
                db_path=db_dir,
                docs_root=docs_dir,
                log_path=root / "rag.log",
                benchmark_path=root / "bench.json",
                audit_md_path=root / "audit.md",
            )
            client = TestClient(app)

            r_status = client.get("/api/impact/status")
            self.assertEqual(r_status.status_code, 200)
            payload = r_status.json()
            self.assertEqual(payload["pending_targets"], 1)
            self.assertEqual(payload["impacted_targets"][0]["rel_path"], "Cible.md")

            # L'acquittement doit fonctionner meme avec .indexing.lock actif (ecrit uniquement .rag_impact_state.json)
            r_ack = client.post(
                "/api/impact/ack",
                json={
                    "scope": "pair",
                    "source_rel_path": "Source.md",
                    "target_rel_path": "Cible.md",
                    "reason": "reviewed",
                },
            )
            self.assertEqual(r_ack.status_code, 200)
            self.assertEqual(r_ack.json()["pending_targets"], 0)

            r_bad = client.post(
                "/api/impact/ack",
                json={
                    "scope": "pair",
                    "source_rel_path": "../secret.md",
                    "target_rel_path": "Cible.md",
                    "reason": "hack",
                },
            )
            self.assertEqual(r_bad.status_code, 400)

    def test_okf_repair_broken_depends_on_unambiguous_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "docs"
            elec = root / "02_Electronique"
            sub = elec / "Power"
            sub.mkdir(parents=True)
            (root / "DupA").mkdir(parents=True)
            (root / "DupB").mkdir(parents=True)

            target1 = elec / "FINAL_CONSOLIDE.md"
            target1.write_text("# Consolide\n", encoding="utf-8")
            target2 = sub / "FINAL_Distribution.md"
            target2.write_text("# Distrib\n", encoding="utf-8")
            unique_doc = root / "DupA" / "UNIQUE_Spec.md"
            unique_doc.write_text("# Unique\n", encoding="utf-8")
            # Homonyme ambigu dans deux dossiers
            (root / "DupA" / "COMMON.md").write_text("# A\n", encoding="utf-8")
            (root / "DupB" / "COMMON.md").write_text("# B\n", encoding="utf-8")

            bilan = elec / "FINAL_Bilan.md"
            original_body = "\n# Bilan Tensions\n\nCorps intact 48 V.\n"
            bilan.write_text(
                "---\n"
                "type: spec\n"
                "status: active\n"
                "updated: 2026-12-06\n"
                "depends_on:\n"
                "  - ../FINAL_CONSOLIDE.md\n"
                "  - ../Power/FINAL_Distribution.md\n"
                "  - MISSING_DIR/UNIQUE_Spec.md\n"
                "  - BAD/COMMON.md\n"
                "---" + original_body,
                encoding="utf-8",
            )

            res = rag_okf.repair_broken_okf_depends_on(root, write=True)
            self.assertEqual(len(res["repaired"]), 3)
            self.assertEqual(len(res["unresolved"]), 1)
            self.assertEqual(res["unresolved"][0]["depends_on"], "BAD/COMMON.md")

            new_txt = bilan.read_text(encoding="utf-8")
            self.assertTrue(new_txt.endswith(original_body))
            self.assertIn("- ./FINAL_CONSOLIDE.md", new_txt)
            self.assertIn("- ./Power/FINAL_Distribution.md", new_txt)
            self.assertIn("- ../DupA/UNIQUE_Spec.md", new_txt)

    def test_monitor_api_okf_maintain_and_impact_dispatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_dir = root / "db"
            db_dir.mkdir()
            ws = root / "ws"
            elec = ws / "02_Electronique"
            elec.mkdir(parents=True)
            _init_git_repo(ws)
            s_md = elec / "Source.md"
            s_md.write_text("---\ntype: final\nstatus: active\n---\n\nTension : 48 V.\n", encoding="utf-8")
            c_md = elec / "Bilan.md"
            c_md.write_text(
                "---\ntype: final\nstatus: active\ndepends_on:\n  - ../Source.md\n---\n\nTexte.\n",
                encoding="utf-8",
            )
            c2_md = elec / "Consolide.md"
            c2_md.write_text(
                "---\ntype: final\nstatus: active\ndepends_on:\n  - ./Source.md\n---\n\nTexte 2.\n",
                encoding="utf-8",
            )
            _git(ws, "add", ".")
            _git(ws, "commit", "-m", "init")
            s_md.write_text("---\ntype: final\nstatus: active\n---\n\nTension : 52 V.\n", encoding="utf-8")

            app = rag_monitor_ui.create_app(
                db_path=db_dir,
                docs_root=ws,
                log_path=root / "rag.log",
                benchmark_path=root / "bench.json",
                audit_md_path=root / "audit.md",
            )
            client = TestClient(app)

            r_maint = client.post("/api/okf/maintain")
            self.assertEqual(r_maint.status_code, 200)
            maint_json = r_maint.json()
            self.assertEqual(len(maint_json["repaired"]), 1)
            self.assertEqual(maint_json["repaired"][0]["new_ref"], "./Source.md")
            self.assertEqual(rag_okf.validate_okf_corpus(ws)["broken_depends_on"], [])

            captured: dict[str, object] = {}

            def _fake_dispatch(**kwargs):
                captured.update(kwargs)
                return {
                    "dispatched": True,
                    "mode": "api",
                    "api_available": True,
                    "conversation_id": "conv-impact-1",
                    "title": kwargs["title"],
                    "prompt": kwargs["prompt"],
                    "message": "OK",
                }

            with patch.object(rag_monitor_ui, "dispatch_to_antigravity", side_effect=_fake_dispatch):
                r_disp = client.post(
                    "/api/antigravity/dispatch",
                    json={"scope": "impact_all", "rel_paths": [], "launch": True, "model": "pro"},
                )
            self.assertEqual(r_disp.status_code, 200)
            disp_json = r_disp.json()
            self.assertTrue(disp_json["dispatched"])
            self.assertEqual(disp_json["targets"], ["02_Electronique/Consolide.md"])
            self.assertIn("02_Electronique/Consolide.md", str(captured.get("prompt") or ""))

    def test_monitor_auto_heal_repairs_broken_okf_links(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_dir = root / "db"
            docs_dir = root / "docs"
            elec = docs_dir / "02_Elec"
            db_dir.mkdir()
            elec.mkdir(parents=True)

            (elec / "Parent.md").write_text("---\ntype: final\nstatus: active\n---\n\nOK\n", encoding="utf-8")
            (elec / "Child.md").write_text(
                "---\ntype: final\nstatus: active\ndepends_on:\n  - ../Parent.md\n---\n\nChild\n",
                encoding="utf-8",
            )

            app = rag_monitor_ui.create_app(
                db_path=db_dir,
                docs_root=docs_dir,
                log_path=root / "rag.log",
                benchmark_path=root / "bench.json",
                audit_md_path=root / "audit.md",
            )
            client = TestClient(app)

            clean_report = {
                "documents": [],
                "summary": {"orphans_count": 0},
                "cad_drift": {"svg_freshness": {"stale_manifest_pngs": []}},
            }
            with patch.object(rag_monitor_ui, "run_full_audit", return_value=clean_report):
                r_heal = client.post("/api/actions/auto-heal", json={"mode": "incremental"})

            self.assertEqual(r_heal.status_code, 200)
            payload = r_heal.json()
            self.assertEqual(payload["status"], "okf_repaired")
            self.assertEqual(payload["repaired_links"], 1)
            self.assertEqual(rag_okf.validate_okf_corpus(docs_dir)["broken_depends_on"], [])


if __name__ == "__main__":
    unittest.main()
