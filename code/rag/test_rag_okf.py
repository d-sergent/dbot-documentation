#!/opt/homebrew/bin/python3.11
"""Tests unitaires de la couche hybride OKF (Open Knowledge Format) + LightRAG."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

RAG_DIR = Path(__file__).resolve().parent
if str(RAG_DIR) not in sys.path:
    sys.path.insert(0, str(RAG_DIR))

from fastapi.testclient import TestClient  # noqa: E402

import rag_monitor_ui  # noqa: E402
from rag_authority import clear_authority_cache, resolve_document_authority  # noqa: E402
from rag_chunking import (  # noqa: E402
    collect_docs_files,
    has_archived_header,
    is_path_excluded,
)
from rag_graph_explorer import GraphExplorerService  # noqa: E402
from rag_okf import (  # noqa: E402
    OKF_GENERATED_MARKER,
    archive_markdown_with_okf,
    build_prefilled_okf_template,
    generate_okf_indexes,
    is_okf_auto_index_file,
    parse_okf_frontmatter,
    validate_okf_corpus,
)
from rag_quality_audit import audit_cad_doc_drift  # noqa: E402
from rag_studio_service import build_chat_context  # noqa: E402


class TestRagOkf(unittest.TestCase):
    def setUp(self) -> None:
        clear_authority_cache()

    def tearDown(self) -> None:
        clear_authority_cache()

    def test_parse_okf_frontmatter_canonical_and_legacy_french(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)

            # 1. Frontmatter canonique OKF avec superseded_by vide
            canon = tmp / "DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md"
            canon.write_text(
                "---\n"
                "type: dossier_technique\n"
                "title: Torse Complet D-Bot V2\n"
                "subsystem: Torse_et_Bassin\n"
                "status: active\n"
                'superseded_by: ""\n'
                "cad_source: Torse-123\n"
                "cad_version: v52\n"
                "updated: 2026-11-29\n"
                "depends_on:\n"
                "  - ./SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md\n"
                "---\n"
                "# Torse Complet\n"
                + ("Detail technique " * 40),
                encoding="utf-8",
            )
            fm_c = parse_okf_frontmatter(canon)
            self.assertTrue(fm_c["has_frontmatter"])
            self.assertEqual(fm_c["parse_error"], "")
            self.assertEqual(fm_c["type"], "dossier_technique")
            self.assertEqual(fm_c["status"], "active")
            self.assertEqual(fm_c["superseded_by"], "")
            self.assertFalse(fm_c["is_archived"])
            self.assertFalse(has_archived_header(canon))
            self.assertEqual(fm_c["cad_version"], "v52")
            self.assertEqual(fm_c["cad_version_num"], 52)
            self.assertEqual(fm_c["updated"], "2026-11-29")
            self.assertEqual(fm_c["depends_on"], ["./SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md"])

            # 2. Frontmatter legacy francais + deux-points non quotes
            legacy = tmp / "STUDY_Densites_Apparentes_FDM_PA12-CF_Torse_et_Bassin.md"
            legacy.write_text(
                "---\n"
                "Type: Etude d'Ingenierie Mecanique\n"
                "Description: Analyse FDM: calibration PA12-CF\n"
                "Date: 13 Novembre 2026 (Realigne sur Torse-123 v42)\n"
                "Modele CAO de reference: Autodesk Fusion 360 Torse-123 v42\n"
                "Documents associes: SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md, FINAL_BOM_Torse_et_Waist_D-Bot.md\n"
                "---\n"
                "# Etude FDM\n"
                + ("Contenu densite " * 40),
                encoding="utf-8",
            )
            fm_l = parse_okf_frontmatter(legacy)
            self.assertTrue(fm_l["has_frontmatter"])
            self.assertEqual(fm_l["parse_error"], "")
            self.assertEqual(fm_l["type"], "study")
            self.assertEqual(fm_l["updated"], "2026-11-13")
            self.assertEqual(fm_l["cad_version"], "v42")
            self.assertEqual(fm_l["cad_version_num"], 42)
            self.assertEqual(len(fm_l["depends_on"]), 2)
            self.assertFalse(fm_l["is_archived"])

    def test_okf_auto_index_exclusion_preserves_manual_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            arch_dir = root / "00_Architecture_Centrale"
            meca_dir = root / "01_Mecanique_et_Chassis"
            arch_dir.mkdir()
            meca_dir.mkdir()

            manual_idx = arch_dir / "INDEX.md"
            manual_idx.write_text(
                "# Index Manuel D-Bot\n" + ("Lien technique architecture " * 25),
                encoding="utf-8",
            )
            auto_root_idx = root / "index.md"
            auto_root_idx.write_text(
                "---\n"
                'okf_version: "0.3"\n'
                "type: index\n"
                "---\n"
                f"{OKF_GENERATED_MARKER}\n"
                "# Catalogue OKF\n"
                + ("Entree catalogue " * 25),
                encoding="utf-8",
            )
            auto_nested_idx = meca_dir / "index.md"
            auto_nested_idx.write_text(
                f"{OKF_GENERATED_MARKER}\n"
                "# Mecanique\n"
                + ("Section mecanique " * 25),
                encoding="utf-8",
            )

            self.assertFalse(is_okf_auto_index_file(manual_idx))
            self.assertTrue(is_okf_auto_index_file(auto_root_idx))
            self.assertTrue(is_okf_auto_index_file(auto_nested_idx))

            self.assertFalse(is_path_excluded(manual_idx, root))
            self.assertTrue(is_path_excluded(auto_root_idx, root))
            self.assertTrue(is_path_excluded(auto_nested_idx, root))

            collected = collect_docs_files(root)
            self.assertIn(manual_idx.resolve(), [p.resolve() for p in collected])
            self.assertNotIn(auto_root_idx.resolve(), [p.resolve() for p in collected])
            self.assertNotIn(auto_nested_idx.resolve(), [p.resolve() for p in collected])

    def test_okf_cad_version_and_updated_date_override_in_audit_and_authority(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            torse_dir = root / "01_Mecanique_et_Chassis" / "Torse_et_Bassin"
            tete_dir = root / "01_Mecanique_et_Chassis" / "Tete_et_Cou"
            audits_dir = torse_dir / "Audits"
            torse_dir.mkdir(parents=True)
            tete_dir.mkdir(parents=True)
            audits_dir.mkdir()
            (root / "05_Gestion_Projet").mkdir()

            (audits_dir / "AUDIT_METROLOGIQUE_Torse_et_Bassin.json").write_text(
                json.dumps(
                    {
                        "metadata": {
                            "document_name": "Torse-123 v52",
                            "timestamp": "2026-11-22T10:00:00Z",
                        },
                        "assembly_summary": {
                            "total_mass_g": 17623.0,
                            "total_occurrences_evaluated": 120,
                            "physical_size_mm": [400, 300, 500],
                            "center_of_mass_mm": [0, 0, 200],
                        },
                        "hardware_bom": {},
                        "components": {},
                    }
                ),
                encoding="utf-8",
            )

            # Dossier A : frontmatter cad_version: v52 protege contre historique "v42" dans le corps
            doc_aligned = torse_dir / "DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md"
            doc_aligned.write_text(
                "---\n"
                "type: dossier_technique\n"
                "cad_source: Torse-123\n"
                "cad_version: v52\n"
                "updated: 2026-11-29\n"
                "---\n"
                "# Torse V2\n"
                "Historique migration : ancien etat Torse-123 v42 avant passage v52.\n"
                + ("Masse certifiee validee. " * 25),
                encoding="utf-8",
            )

            # Dossier B : frontmatter cad_version: v42 -> doit declencher CAD_VERSION_DRIFT
            doc_drift = torse_dir / "DOSSIER_TECHNIQUE_Bassin_et_Waist_D-Bot.md"
            doc_drift.write_text(
                "---\n"
                "type: dossier_technique\n"
                "cad_source: Torse-123\n"
                "cad_version: v42\n"
                "updated: 2026-11-10\n"
                "---\n"
                "# Bassin & Waist\n"
                + ("Architecture bassin PA12-CF. " * 25),
                encoding="utf-8",
            )

            # Immunite mtime Google Drive : FINAL_ plus recent sur disque (mtime=now) mais updated=2026-11-01
            # vs STUDY_ plus ancien sur disque (mtime=now-10j) mais updated=2026-11-28
            final_tete = tete_dir / "FINAL_CONSOLIDE_Tete_et_Cou.md"
            final_tete.write_text(
                "---\n"
                "type: final\n"
                "updated: 2026-11-01\n"
                "---\n"
                "# Final Tete\n"
                + ("Cou D-Bot consolide. " * 25),
                encoding="utf-8",
            )
            study_tete = tete_dir / "STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md"
            study_tete.write_text(
                "---\n"
                "type: study\n"
                "updated: 2026-11-28\n"
                "---\n"
                "# Etude Stabilisation Tete\n"
                + ("Analyse stabilisation allegee. " * 25),
                encoding="utf-8",
            )
            now = time.time()
            os.utime(final_tete, (now, now))
            os.utime(study_tete, (now - 86400 * 10, now - 86400 * 10))

            drift = audit_cad_doc_drift(docs_root=root)
            by_rel = {d["rel_path"]: d for d in drift["doc_checks"]}
            self.assertEqual(
                by_rel["01_Mecanique_et_Chassis/Torse_et_Bassin/DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md"]["status"],
                "aligned",
            )
            self.assertEqual(
                by_rel["01_Mecanique_et_Chassis/Torse_et_Bassin/DOSSIER_TECHNIQUE_Bassin_et_Waist_D-Bot.md"]["status"],
                "drift",
            )

            auth_aligned = resolve_document_authority(
                "01_Mecanique_et_Chassis/Torse_et_Bassin/DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md",
                docs_root=root,
            )
            self.assertEqual(auth_aligned["freshness_status"], "ACTIF")
            self.assertEqual(auth_aligned["okf_cad_version"], "v52")

            auth_drift = resolve_document_authority(
                "01_Mecanique_et_Chassis/Torse_et_Bassin/DOSSIER_TECHNIQUE_Bassin_et_Waist_D-Bot.md",
                docs_root=root,
            )
            self.assertEqual(auth_drift["freshness_status"], "DERIVE_CAO")

            auth_study = resolve_document_authority(
                "01_Mecanique_et_Chassis/Tete_et_Cou/STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md",
                docs_root=root,
            )
            self.assertEqual(auth_study["freshness_status"], "ETUDE_RECENTE_A_CONSOLIDER")
            self.assertEqual(auth_study["doc_date"], "2026-11-28")
            self.assertIn("ETUDE RECENTE (+27 j", auth_study["authority_badge"])

    def test_generate_okf_indexes_respects_spec_and_skips_manual_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            arch_dir = root / "00_Architecture_Centrale"
            torse_dir = root / "01_Mecanique_et_Chassis" / "Torse_et_Bassin"
            arch_dir.mkdir()
            torse_dir.mkdir(parents=True)

            manual_text = "# Index Manuel D-Bot\nContenu manuel a preserver absolument.\n" + ("Ligne " * 50)
            manual_idx = arch_dir / "INDEX.md"
            manual_idx.write_text(manual_text, encoding="utf-8")

            doc = torse_dir / "DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md"
            doc.write_text(
                "---\n"
                "type: dossier_technique\n"
                "title: Torse V2\n"
                "status: active\n"
                "updated: 2026-11-29\n"
                "depends_on:\n"
                "  - ./INEXISTANT.md\n"
                "---\n"
                "# Torse V2\n"
                + ("Spec torse " * 35),
                encoding="utf-8",
            )

            audit_res = validate_okf_corpus(root)
            self.assertEqual(audit_res["with_frontmatter"], 1)
            self.assertEqual(len(audit_res["broken_depends_on"]), 1)
            self.assertEqual(audit_res["broken_depends_on"][0]["depends_on"], "./INEXISTANT.md")

            gen_res = generate_okf_indexes(root, write=True)
            self.assertIn("00_Architecture_Centrale/INDEX.md", gen_res["skipped_manual"])
            self.assertEqual(manual_idx.read_text(encoding="utf-8"), manual_text)

            root_idx = root / "index.md"
            nested_idx = root / "01_Mecanique_et_Chassis" / "index.md"
            self.assertTrue(root_idx.is_file())
            self.assertTrue(nested_idx.is_file())

            root_txt = root_idx.read_text(encoding="utf-8")
            self.assertTrue(root_txt.startswith("---\n"))
            self.assertIn('okf_version: "0.3"', root_txt)
            self.assertIn(OKF_GENERATED_MARKER, root_txt)
            self.assertIn("INDEX.md", root_txt)

            # Regle stricte Google Cloud OKF : les index.md imbriques ne doivent pas avoir de frontmatter YAML
            nested_txt = nested_idx.read_text(encoding="utf-8")
            self.assertFalse(nested_txt.lstrip().startswith("---"))
            self.assertTrue(nested_txt.startswith(OKF_GENERATED_MARKER))
            self.assertIn("DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md", nested_txt)

    def test_prefilled_template_and_archive_markdown_preserves_body(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            torse_dir = root / "01_Mecanique_et_Chassis" / "Torse_et_Bassin"
            audits_dir = torse_dir / "Audits"
            code_dir = root / "Code" / "rag"
            arch_dir = root / "Archives"
            torse_dir.mkdir(parents=True)
            audits_dir.mkdir()
            code_dir.mkdir(parents=True)
            arch_dir.mkdir()

            (audits_dir / "AUDIT_METROLOGIQUE_Torse_et_Bassin.json").write_text(
                json.dumps({"metadata": {"document_name": "Torse-123 v52"}}),
                encoding="utf-8",
            )
            (torse_dir / "SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md").write_text(
                "# Synthese CAO\n" + ("Masse certifiee. " * 30),
                encoding="utf-8",
            )

            body_plain = "# Etude Test Torse\n\nParagraphe technique exact a conserver intact.\n" + ("Ligne " * 30)
            study_no_fm = torse_dir / "STUDY_Ancienne_Etude.md"
            study_no_fm.write_text(body_plain, encoding="utf-8")

            # 1. Pre-remplissage template detecte Torse-123 v52 + SYNTHESE_METROLOGIQUE sibling
            tpl = build_prefilled_okf_template(
                "01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Ancienne_Etude.md", root
            )
            self.assertFalse(tpl["has_frontmatter"])
            self.assertEqual(tpl["metadata"]["cad_version"], "v52")
            self.assertIn("./SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md", tpl["metadata"]["depends_on"])
            self.assertIn("cad_version: v52", tpl["yaml_block"])

            # 2. Archivage dry_run ne modifie pas le disque, puis apply ajoute frontmatter en conservant 100 % du corps
            prev = archive_markdown_with_okf(
                "01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Ancienne_Etude.md",
                root,
                superseded_by="DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md",
                dry_run=True,
            )
            self.assertFalse(prev["written"])
            self.assertEqual(study_no_fm.read_text(encoding="utf-8"), body_plain)

            applied = archive_markdown_with_okf(
                "01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Ancienne_Etude.md",
                root,
                superseded_by="DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md",
                dry_run=False,
            )
            self.assertTrue(applied["written"])
            written_txt = study_no_fm.read_text(encoding="utf-8")
            self.assertTrue(written_txt.endswith(body_plain))
            self.assertTrue(has_archived_header(study_no_fm))
            fm_after = parse_okf_frontmatter(study_no_fm)
            self.assertEqual(fm_after["status"], "archived")
            self.assertEqual(fm_after["superseded_by"], "DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md")

            # 3. Mise a jour d'un frontmatter existant preserve les tags et le corps
            study_with_fm = torse_dir / "STUDY_Avec_FM.md"
            body_fm = "\n# Etude Existante\nContenu exact 2.\n" + ("Spec " * 30)
            study_with_fm.write_text(
                "---\n"
                "type: study\n"
                "cad_source: Torse-123\n"
                "tags:\n"
                "  - fdm\n"
                "  - pa12\n"
                "---\n"
                + body_fm,
                encoding="utf-8",
            )
            archive_markdown_with_okf(
                "01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Avec_FM.md",
                root,
                superseded_by="FINAL_Torse.md",
                dry_run=False,
            )
            txt2 = study_with_fm.read_text(encoding="utf-8")
            self.assertTrue(txt2.endswith(body_fm))
            fm2 = parse_okf_frontmatter(study_with_fm)
            self.assertEqual(fm2["tags"], ["fdm", "pa12"])
            self.assertEqual(fm2["status"], "archived")

            # 4. Garde-fous chemins interdits
            (code_dir / "note.md").write_text("# Code\n", encoding="utf-8")
            (arch_dir / "old.md").write_text("# Old\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                archive_markdown_with_okf("../escape.md", root, dry_run=True)
            with self.assertRaises(ValueError):
                archive_markdown_with_okf("Code/rag/note.md", root, dry_run=True)
            with self.assertRaises(ValueError):
                archive_markdown_with_okf("Archives/old.md", root, dry_run=True)

    def test_okf_chat_catalog_context_and_graph_certified_edges(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            docs = tmp / "docs"
            db = tmp / "db"
            meca = docs / "01_Mecanique_et_Chassis" / "Torse_et_Bassin"
            elec = docs / "02_Electronique_et_Energie"
            meca.mkdir(parents=True)
            elec.mkdir(parents=True)
            db.mkdir()

            (db / "graph_chunk_entity_relation.graphml").write_text(
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<graphml xmlns="http://graphml.graphdrawing.org/xmlns">\n'
                '  <graph edgedefault="undirected">\n'
                '    <node id="RS-04"/>\n'
                '  </graph>\n'
                "</graphml>\n",
                encoding="utf-8",
            )
            (elec / "FINAL_Bus_CAN_48V.md").write_text(
                "# Bus CAN 48V\n" + ("Alimentation 48V " * 30),
                encoding="utf-8",
            )
            (meca / "DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md").write_text(
                "---\n"
                "type: dossier_technique\n"
                "status: active\n"
                "depends_on:\n"
                "  - ../../02_Electronique_et_Energie/FINAL_Bus_CAN_48V.md\n"
                "---\n"
                "# Torse V2\n" + ("Chassis torse RS-04 " * 30),
                encoding="utf-8",
            )

            # 1. Mode Catalogue OKF fonctionne meme sans aucun index.md ecrit sur disque
            chat_ctx = build_chat_context(
                query="Ou se trouve la documentation du torse et moteur RS-04 ?",
                context_mode="okf",
                docs_root=docs,
                db_path=db,
                searcher=None,
            )
            self.assertIn("01_Mecanique_et_Chassis/index.md", chat_ctx["context_text"])
            self.assertTrue(
                any(s["authority_badge"] == "Catalogue OKF" for s in chat_ctx["sources"])
            )

            # 2. Macro graph superpose les arretes certifiees depends_on inter-domaines
            ge = GraphExplorerService(db_path=db, docs_root=docs)
            macro = ge.get_macro_domain_graph()
            self.assertEqual(macro["okf_edges_count"], 1)
            cert_edges = [e for e in macro["edges"] if e.get("certified_okf")]
            self.assertEqual(len(cert_edges), 1)
            self.assertEqual(
                {cert_edges[0]["source"], cert_edges[0]["target"]},
                {"01_Mecanique_et_Chassis", "02_Electronique_et_Energie"},
            )

    def test_monitor_ui_okf_endpoints_and_lock_guards(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            db = tmp / "db"
            docs = tmp / "docs"
            log = tmp / "rag_indexing.log"
            db.mkdir()
            arch = docs / "00_Architecture_Centrale"
            meca = docs / "01_Mecanique_et_Chassis"
            arch.mkdir(parents=True)
            meca.mkdir(parents=True)

            manual_text = "# Index Manuel\n" + ("Architecture centrale " * 25)
            (arch / "INDEX.md").write_text(manual_text, encoding="utf-8")
            study = meca / "STUDY_Test_Archive.md"
            study_body = "# Etude Archivable\n\nContenu technique intact.\n" + ("Mot " * 40)
            study.write_text(study_body, encoding="utf-8")

            locked_state = {"val": False}

            with (
                patch(
                    "rag_monitor_ui.detect_live_indexing_status",
                    side_effect=lambda **kw: {"indexing_active": locked_state["val"]},
                ),
                patch(
                    "rag_monitor_ui.is_indexing_lock_active",
                    side_effect=lambda *_a, **_kw: locked_state["val"],
                ),
            ):
                app = rag_monitor_ui.create_app(db_path=db, docs_root=docs, log_path=log)
                client = TestClient(app)

                home = client.get("/")
                self.assertEqual(home.status_code, 200)
                self.assertIn("cad-okf-box", home.text)
                self.assertIn("btn-okf-generate", home.text)
                self.assertIn("Catalogue OKF", home.text)
                self.assertIn("depends_on", home.text)

                st = client.get("/api/okf/status")
                self.assertEqual(st.status_code, 200)
                self.assertIn("00_Architecture_Centrale/INDEX.md", st.json()["index_plan"]["skipped_manual"])

                tpl = client.get(
                    "/api/okf/template",
                    params={"rel_path": "01_Mecanique_et_Chassis/STUDY_Test_Archive.md"},
                )
                self.assertEqual(tpl.status_code, 200)
                self.assertIn("type: study", tpl.json()["yaml_block"])

                bad_tpl = client.get("/api/okf/template", params={"rel_path": "../secret.md"})
                self.assertEqual(bad_tpl.status_code, 400)

                f_info = client.get(
                    "/api/file",
                    params={"rel_path": "01_Mecanique_et_Chassis/STUDY_Test_Archive.md"},
                )
                self.assertEqual(f_info.status_code, 200)
                self.assertIn("okf", f_info.json())

                # Verrou actif -> ecritures OKF bloquees (HTTP 409) mais dry-run autorise
                locked_state["val"] = True
                dry_gen = client.post("/api/okf/generate-indexes", json={"apply": False})
                self.assertEqual(dry_gen.status_code, 200)
                lock_gen = client.post("/api/okf/generate-indexes", json={"apply": True})
                self.assertEqual(lock_gen.status_code, 409)
                lock_arch = client.post(
                    "/api/okf/archive-doc",
                    json={"rel_path": "01_Mecanique_et_Chassis/STUDY_Test_Archive.md", "dry_run": False},
                )
                self.assertEqual(lock_arch.status_code, 409)

                # Deverrouille -> ecriture OKF validee et corps conserve
                locked_state["val"] = False
                ok_gen = client.post("/api/okf/generate-indexes", json={"apply": True})
                self.assertEqual(ok_gen.status_code, 200)
                self.assertIn("01_Mecanique_et_Chassis/index.md", ok_gen.json()["written_files"])
                self.assertEqual((arch / "INDEX.md").read_text(encoding="utf-8"), manual_text)

                ok_arch = client.post(
                    "/api/okf/archive-doc",
                    json={
                        "rel_path": "01_Mecanique_et_Chassis/STUDY_Test_Archive.md",
                        "superseded_by": "FINAL_Test.md",
                        "dry_run": False,
                    },
                )
                self.assertEqual(ok_arch.status_code, 200)
                self.assertTrue(ok_arch.json()["written"])
                self.assertTrue(study.read_text(encoding="utf-8").endswith(study_body))
                self.assertTrue(has_archived_header(study))

    def test_metrology_markdown_emits_valid_okf_frontmatter(self) -> None:
        audit_t_dir = RAG_DIR.parent / "scripts" / "fusion360" / "AuditTorse"
        if str(audit_t_dir) not in sys.path:
            sys.path.insert(0, str(audit_t_dir))
        from metrology_markdown import build_markdown_summary  # noqa: E402

        sample_data = {
            "metadata": {
                "document_name": "Torse-123 v53",
                "timestamp": "2026-12-01T09:15:00",
            },
            "assembly_summary": {
                "total_mass_g": 16400.0,
                "center_of_mass_mm": [62.0, 8.0, 1127.0],
            },
            "components": [],
            "holes_summary": {},
            "hardware_bom": {},
        }
        md_out = build_markdown_summary(
            sample_data,
            sub_label="Torse_et_Bassin",
            doc_folder_rel="Torse_et_Bassin",
        )
        fm = parse_okf_frontmatter(md_out)
        self.assertTrue(fm["has_frontmatter"])
        self.assertEqual(fm["parse_error"], "")
        self.assertEqual(fm["type"], "synthese_cao")
        self.assertEqual(fm["subsystem"], "Torse_et_Bassin")
        self.assertEqual(fm["status"], "active")
        self.assertFalse(fm["is_archived"])
        self.assertEqual(fm["cad_source"], "Torse-123")
        self.assertEqual(fm["cad_version"], "v53")
        self.assertEqual(fm["updated"], "2026-12-01")
        self.assertEqual(fm["depends_on"], ["./Audits/AUDIT_METROLOGIQUE_Torse_et_Bassin.json"])

    def test_svg_extraction_filters_freecad_and_iso_grid_noise(self) -> None:
        from rag_chunking import extract_svg_text  # noqa: E402

        with tempfile.TemporaryDirectory() as tmpdir:
            svg_path = Path(tmpdir) / "plan_test.svg"
            svg_path.write_text(
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<svg xmlns="http://www.w3.org/2000/svg">\n'
                "  <title>FreeCAD SVG Export</title>\n"
                "  <desc>Drawing page: Page_Drafting exported from FreeCAD document: Test_Waist</desc>\n"
                '  <g id="freecad-geom">\n'
                "    <title>b'Shape001'</title>\n"
                "    <title>Polyline002</title>\n"
                "    <title>Drawing sheet ISO 5457 - A3T - Advanced</title>\n"
                "  </g>\n"
                '  <g id="iso-border">\n'
                "    <text>1</text><text>2</text><text>3</text><text>4</text>\n"
                "    <text>A</text><text>B</text><text>C</text><text>D</text>\n"
                "    <text>Owner:</text><text>Drawing number:</text>\n"
                "  </g>\n"
                '  <g id="real-tech">\n'
                "    <title>Alesage Principal</title>\n"
                "    <text>Waist_Plate_7075</text>\n"
                "    <text>Alesage central Ø 80,00 mm H7</text>\n"
                "  </g>\n"
                "</svg>\n",
                encoding="utf-8",
            )
            extracted = extract_svg_text(svg_path)
            self.assertNotIn("FreeCAD SVG Export", extracted)
            self.assertNotIn("Shape001", extracted)
            self.assertNotIn("Polyline002", extracted)
            self.assertNotIn("Drawing sheet ISO 5457", extracted)
            self.assertNotIn("Drawing page:", extracted)
            self.assertNotIn("Owner:", extracted)
            self.assertNotIn("Drawing number:", extracted)
            for border_line in ("1", "2", "3", "4", "A", "B", "C", "D"):
                self.assertNotIn(border_line, extracted.splitlines())
            self.assertIn("Sous-section : Alesage Principal", extracted)
            self.assertIn("Waist_Plate_7075", extracted)
            self.assertIn("Alesage central Ø 80,00 mm H7", extracted)

    def test_is_path_excluded_skips_textless_svg_icons(self) -> None:
        from rag_chunking import is_path_excluded  # noqa: E402

        with tempfile.TemporaryDirectory() as tmpdir:
            icon_svg = Path(tmpdir) / "icon.svg"
            icon_svg.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20">'
                '<polygon points="10,2 17,6 10,10 3,6" fill="#3b82f6"/>'
                "</svg>\n",
                encoding="utf-8",
            )
            tech_svg = Path(tmpdir) / "schema_tech.svg"
            tech_svg.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg">'
                "<text>Bride Epaule RS-04</text>"
                "</svg>\n",
                encoding="utf-8",
            )
            self.assertTrue(is_path_excluded(icon_svg, Path(tmpdir)))
            self.assertFalse(is_path_excluded(tech_svg, Path(tmpdir)))

    def test_svg_cad_version_drift_audit_and_authority_tiers(self) -> None:
        import json  # noqa: E402
        import os  # noqa: E402
        import time  # noqa: E402
        import rag_authority  # noqa: E402
        import rag_quality_audit  # noqa: E402

        rag_authority.clear_authority_cache()
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                docs = Path(tmpdir) / "docs"
                torse = docs / "01_Mecanique_et_Chassis" / "Torse_et_Bassin"
                audits = torse / "Audits"
                media = torse / "media"
                rag_media = docs / "Annexes" / "Outils_de_Travail" / "RAG" / "media"
                for d in (audits, media, rag_media):
                    d.mkdir(parents=True, exist_ok=True)

                cad_json = audits / "AUDIT_METROLOGIQUE_Torse_et_Bassin.json"
                cad_json.write_text(
                    json.dumps(
                        {
                            "metadata": {"document_name": "Torse-123 v54", "timestamp": "2026-12-10T10:00:00"},
                            "assembly_summary": {"total_mass_g": 15870.0, "center_of_mass_mm": [0, 0, 0]},
                            "components": [],
                            "holes_summary": {},
                            "hardware_bom": {},
                        }
                    ),
                    encoding="utf-8",
                )

                svg_v42 = media / "architecture_bassin_v42.svg"
                svg_v42.write_text(
                    '<svg xmlns="http://www.w3.org/2000/svg"><text>Torse-123 v42 bilan masse</text></svg>',
                    encoding="utf-8",
                )
                svg_v87 = media / "fea_bride_epaule.svg"
                svg_v87.write_text(
                    '<svg xmlns="http://www.w3.org/2000/svg"><text>Bride Epaule v87 V1.5</text></svg>',
                    encoding="utf-8",
                )
                svg_rag = rag_media / "architecture_rag.svg"
                svg_rag.write_text(
                    '<svg xmlns="http://www.w3.org/2000/svg"><text>Pipeline LightRAG BM25</text></svg>',
                    encoding="utf-8",
                )

                now = time.time()
                os.utime(cad_json, (now, now))
                os.utime(svg_rag, (now + 10, now + 10))
                os.utime(svg_v42, (now - 7200, now - 7200))
                os.utime(svg_v87, (now - 7200, now - 7200))

                drift = rag_quality_audit.audit_cad_doc_drift(
                    docs_root=docs, exports_root=Path(tmpdir) / "no_exports"
                )
                sf = drift["svg_freshness"]
                self.assertEqual(sf["svgs_version_drift_count"], 1)
                self.assertEqual(sf["svgs_version_drift"][0]["file_name"], "architecture_bassin_v42.svg")
                self.assertEqual(sf["svgs_older_than_cad_count"], 2)
                self.assertTrue(any(a["code"] == "SVG_CAD_VERSION_DRIFT" for a in drift["alerts"]))

                auth_v42 = rag_authority.resolve_document_authority(
                    "01_Mecanique_et_Chassis/Torse_et_Bassin/media/architecture_bassin_v42.svg",
                    docs_root=docs,
                )
                self.assertEqual(auth_v42["authority_tier"], 4)
                self.assertEqual(auth_v42["authority_label"], "Schema SVG")
                self.assertEqual(auth_v42["freshness_status"], "DERIVE_CAO")
                self.assertEqual(auth_v42["authority_delta"], -0.10)
                self.assertIn("ALERTE DERIVE CAO", auth_v42["authority_badge"])

                auth_v87 = rag_authority.resolve_document_authority(
                    "01_Mecanique_et_Chassis/Torse_et_Bassin/media/fea_bride_epaule.svg",
                    docs_root=docs,
                )
                self.assertEqual(auth_v87["authority_tier"], 4)
                self.assertEqual(auth_v87["freshness_status"], "SCHEMA_ANTERIEUR_CAO")
                self.assertEqual(auth_v87["authority_delta"], -0.07)
                self.assertIn("SCHEMA ANTERIEUR CAO", auth_v87["authority_badge"])

                auth_rag = rag_authority.resolve_document_authority(
                    "Annexes/Outils_de_Travail/RAG/media/architecture_rag.svg",
                    docs_root=docs,
                )
                self.assertEqual(auth_rag["authority_tier"], 4)
                self.assertEqual(auth_rag["freshness_status"], "ACTIF")
                self.assertEqual(auth_rag["authority_delta"], -0.05)
        finally:
            rag_authority.clear_authority_cache()

    def test_okf_03_strict_path_resolution_and_license(self) -> None:
        from rag_okf import _resolve_depends_on_target  # noqa: E402

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            meca = root / "01_Mecanique"
            elec = root / "02_Electronique"
            meca.mkdir(parents=True)
            elec.mkdir(parents=True)

            doc_a = meca / "DocA.md"
            sibling = meca / "Sibling.md"
            power = elec / "Power.md"
            sibling.write_text("# Sibling\n", encoding="utf-8")
            power.write_text("# Power\n", encoding="utf-8")
            doc_a.write_text(
                "---\n"
                "type: dossier_technique\n"
                "title: Doc A\n"
                "license: MIT\n"
                "status: active\n"
                "depends_on:\n"
                "  - /02_Electronique/Power.md\n"
                "  - Sibling.md\n"
                "  - ./Sibling.md\n"
                "  - ../02_Electronique/Power.md\n"
                "  - 02_Electronique/Power.md\n"
                "---\n"
                "# Doc A\n",
                encoding="utf-8",
            )

            fm = parse_okf_frontmatter(doc_a)
            self.assertEqual(fm["license"], "MIT")

            self.assertEqual(_resolve_depends_on_target(doc_a, root, "/02_Electronique/Power.md"), power.resolve())
            self.assertIsNone(_resolve_depends_on_target(doc_a, root, "/../../etc/passwd"))
            self.assertEqual(_resolve_depends_on_target(doc_a, root, "Sibling.md"), sibling.resolve())
            self.assertEqual(_resolve_depends_on_target(doc_a, root, "./Sibling.md"), sibling.resolve())
            self.assertEqual(_resolve_depends_on_target(doc_a, root, "../02_Electronique/Power.md"), power.resolve())
            # Regle stricte OKF 0.3 : chemin nu non prefixe par '/' ne retombe plus sur docs_root
            self.assertIsNone(_resolve_depends_on_target(doc_a, root, "02_Electronique/Power.md"))

            audit = validate_okf_corpus(root)
            self.assertEqual(len(audit["broken_depends_on"]), 1)
            self.assertEqual(audit["broken_depends_on"][0]["depends_on"], "02_Electronique/Power.md")

            synthese_fm = parse_okf_frontmatter(
                "---\n"
                "type: synthese_cao\n"
                "cad_source: Torse-123 v54_assainissement\n"
                "cad_version: v13\n"
                "---\n# Synthese\n"
            )
            self.assertEqual(synthese_fm["cad_version"], "v54")
            self.assertEqual(synthese_fm["cad_version_num"], 54)
            self.assertEqual(synthese_fm["cad_version_raw"], "v13")


if __name__ == "__main__":
    unittest.main()
