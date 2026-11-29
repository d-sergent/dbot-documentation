#!/opt/homebrew/bin/python3.11
"""Tests unitaires isoles pour rag_authority.py et l'exclusion par en-tete archive.

N'ecrit jamais dans lightrag_dbot_db et ne declenche aucun appel LLM.
"""

from __future__ import annotations

import base64
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np

_RAG_DIR = str(Path(__file__).resolve().parent)
if _RAG_DIR not in sys.path:
    sys.path.insert(0, _RAG_DIR)

import ask_rag  # noqa: E402
import rag_authority  # noqa: E402
import rag_chunking  # noqa: E402
import rag_monitor_ui  # noqa: E402
import rag_studio_service  # noqa: E402


def _make_vdb(rows: list[dict], vecs: list[list[float]], dim: int = 4) -> dict:
    mat = np.array(vecs, dtype=np.float32).reshape(-1, dim) if rows else np.empty((0, dim), dtype=np.float32)
    return {
        "embedding_dim": dim,
        "data": rows,
        "matrix": base64.b64encode(np.ascontiguousarray(mat).tobytes()).decode("ascii"),
    }


class TestRagAuthorityAndLifecycle(unittest.TestCase):
    def setUp(self) -> None:
        rag_authority.clear_authority_cache()

    def tearDown(self) -> None:
        rag_authority.clear_authority_cache()

    def test_archived_header_exclusion_in_rag_chunking(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            active = root / "STUDY_Active.md"
            arch_statut = root / "STUDY_Old_Statut.md"
            arch_sup = root / "STUDY_Old_Superseded.md"
            active.write_text("# Etude active\nStatut : en cours\nContenu technique utile.", encoding="utf-8")
            arch_statut.write_text("---\nstatut: archivée\n---\n# Vieille etude\nContenu obsolete.", encoding="utf-8")
            arch_sup.write_text("# Vieille etude 2\nsuperseded_by: FINAL_Torse.md\nContenu obsolete.", encoding="utf-8")

            self.assertFalse(rag_chunking.has_archived_header(active))
            self.assertTrue(rag_chunking.has_archived_header(arch_statut))
            self.assertTrue(rag_chunking.has_archived_header(arch_sup))

            collected = {p.name for p in rag_chunking.collect_docs_files(root)}
            self.assertEqual(collected, {"STUDY_Active.md"})

    def test_authority_reranking_and_cad_drift_badges(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tb = root / "01_Mecanique_et_Chassis" / "Torse_et_Bassin"
            audits = tb / "Audits"
            audits.mkdir(parents=True, exist_ok=True)
            (root / "05_Gestion_Projet").mkdir(parents=True, exist_ok=True)
            (root / "05_Gestion_Projet" / "FINAL_Liste_Achats_BOM.md").write_text("# BOM\n91292A118", encoding="utf-8")
            bom_local = tb / "FINAL_BOM_Torse_et_Waist_D-Bot.md"
            bom_local.write_text("# BOM\n91292A118", encoding="utf-8")

            (audits / "AUDIT_METROLOGIQUE_Torse_et_Bassin.json").write_text(
                json.dumps(
                    {
                        "metadata": {"document_name": "Torse-123 v52", "timestamp": "2026-11-22T22:00:00"},
                        "assembly_summary": {"total_mass_g": 16339.0, "total_mass_kg": 16.34, "bounding_box_mm": {"size": [200, 400, 800], "center_of_mass_mm": [0, 0, 1000]}},
                        "hardware_bom": {"vis": {"component_name": "Vis 91292A118", "part_number": "91292A118", "quantity": 4}},
                        "components": [{"instance_name": "Plastron_Ventral_Torse:1", "component_name": "Plastron_Ventral_Torse", "mass_g": 1979.6}],
                    }
                ),
                encoding="utf-8",
            )

            syn_doc = tb / "SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md"
            dossier_drift = tb / "DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md"
            study_old = tb / "STUDY_Old.md"
            study_new = tb / "STUDY_New.md"

            syn_doc.write_text("# Synthese\nTorse-123 v52 masse 16339 g.", encoding="utf-8")
            dossier_drift.write_text("# Dossier\nTorse-123 v42 masse Plastron_Ventral_Torse 1200 g.", encoding="utf-8")
            study_old.write_text("# Vieille etude\nHypothese depassee.", encoding="utf-8")
            study_new.write_text("# Nouvelle etude\nNouvelle piste validee.", encoding="utf-8")

            now = time.time()
            os.utime(study_old, (now - 86400 * 10, now - 86400 * 10))
            os.utime(syn_doc, (now - 86400 * 3, now - 86400 * 3))
            os.utime(dossier_drift, (now - 86400 * 2, now - 86400 * 2))
            os.utime(bom_local, (now - 86400 * 2, now - 86400 * 2))
            os.utime(study_new, (now - 60, now - 60))

            # Verification resolution directe (y compris cle section virtuelle --sec-)
            auth_syn = rag_authority.resolve_document_authority(
                "01_Mecanique_et_Chassis/Torse_et_Bassin/SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md",
                docs_root=root,
            )
            self.assertEqual(auth_syn["authority_tier"], 0)
            self.assertEqual(auth_syn["freshness_status"], "ACTIF")

            auth_drift = rag_authority.resolve_document_authority(
                "DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2--sec-1-intro--ab12cd.md",
                docs_root=root,
            )
            self.assertEqual(auth_drift["freshness_status"], "DERIVE_CAO")
            self.assertIn("ALERTE DERIVE CAO", auth_drift["authority_badge"])
            self.assertIn("v52", auth_drift["authority_badge"])

            auth_old = rag_authority.resolve_document_authority(
                "01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Old.md",
                docs_root=root,
            )
            self.assertEqual(auth_old["freshness_status"], "ETUDE_SUPPLANTEE")

            auth_new = rag_authority.resolve_document_authority(
                "01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_New.md",
                docs_root=root,
            )
            self.assertEqual(auth_new["freshness_status"], "ETUDE_RECENTE_A_CONSOLIDER")
            self.assertIn("ETUDE RECENTE", auth_new["authority_badge"])

            # Reranking : a score sémantique egal (0.80), Niveau 0 CAO > STUDY_New > Dossier en derive > STUDY_Old
            chunks = [
                {"file_path": "01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Old.md", "rerank_score": 0.80, "content": "old"},
                {"file_path": "01_Mecanique_et_Chassis/Torse_et_Bassin/DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md", "rerank_score": 0.80, "content": "drift"},
                {"file_path": "01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_New.md", "rerank_score": 0.80, "content": "new"},
                {"file_path": "01_Mecanique_et_Chassis/Torse_et_Bassin/SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md", "rerank_score": 0.80, "content": "cao"},
            ]
            ranked = rag_authority.apply_authority_reranking(chunks, docs_root=root)
            ordered_names = [Path(c["file_path"]).name for c in ranked]
            self.assertEqual(
                ordered_names,
                [
                    "SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md",
                    "STUDY_New.md",
                    "DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md",
                    "STUDY_Old.md",
                ],
            )
            formatted = ask_rag._format_search_output("masse torse", "hybrid + authority", ranked)
            self.assertIn("ALERTE DERIVE CAO", formatted)
            self.assertIn("Niveau 0 CAO", formatted)

    def test_vector_searcher_and_chat_context_propagate_authority_badges(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs_root = root / "docs"
            db_path = root / "db"
            docs_root.mkdir(parents=True)
            db_path.mkdir(parents=True)

            f_final = docs_root / "FINAL_Torse.md"
            f_old = docs_root / "STUDY_Old.md"
            f_final.write_text("# Final\nMasse 16.3 kg validee.", encoding="utf-8")
            f_old.write_text("# Old\nMasse 14.0 kg ancienne.", encoding="utf-8")
            now = time.time()
            os.utime(f_old, (now - 86400 * 5, now - 86400 * 5))
            os.utime(f_final, (now - 60, now - 60))

            (db_path / "kv_store_full_docs.json").write_text(
                json.dumps(
                    {
                        "d1": {"content": "---\nFichier: FINAL_Torse.md\n---\nMasse 16.3 kg"},
                        "d2": {"content": "---\nFichier: STUDY_Old.md\n---\nMasse 14.0 kg"},
                    }
                ),
                encoding="utf-8",
            )
            (db_path / "kv_store_text_chunks.json").write_text(
                json.dumps(
                    {
                        "c1": {"content": "---\nFichier: FINAL_Torse.md\n---\nMasse 16.3 kg", "file_path": "FINAL_Torse.md", "full_doc_id": "d1"},
                        "c2": {"content": "---\nFichier: STUDY_Old.md\n---\nMasse 14.0 kg", "file_path": "STUDY_Old.md", "full_doc_id": "d2"},
                    }
                ),
                encoding="utf-8",
            )
            (db_path / "vdb_chunks.json").write_text(
                json.dumps(
                    _make_vdb(
                        [
                            {"__id__": "c1", "full_doc_id": "d1", "file_path": "FINAL_Torse.md"},
                            {"__id__": "c2", "full_doc_id": "d2", "file_path": "STUDY_Old.md"},
                        ],
                        [[0.9, 0.1, 0.0, 0.0], [0.9, 0.1, 0.0, 0.0]],
                    )
                ),
                encoding="utf-8",
            )

            class _FakeEmbed:
                def embed(self, texts):
                    for _ in texts:
                        yield np.array([0.9, 0.1, 0.0, 0.0], dtype=np.float32)

            searcher = rag_monitor_ui._ReadOnlyVectorSearcher(db_path=db_path, docs_root=docs_root)
            searcher._embed_model = _FakeEmbed()
            hits = searcher.search("masse torse", top_k=2, use_reranker=False)
            self.assertEqual(hits[0]["file_path"], "FINAL_Torse.md")
            self.assertEqual(hits[0]["freshness_status"], "ACTIF")
            self.assertEqual(hits[1]["freshness_status"], "ETUDE_SUPPLANTEE")

            ctx = rag_studio_service.build_chat_context(
                query="masse torse",
                context_mode="naive",
                docs_root=docs_root,
                db_path=db_path,
                searcher=searcher,
                top_k=2,
            )
            self.assertEqual(ctx["sources"][0]["freshness_status"], "ACTIF")
            self.assertIn("SUPPLANTEE", ctx["context_text"])


if __name__ == "__main__":
    unittest.main()
