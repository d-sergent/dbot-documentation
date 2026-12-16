#!/opt/homebrew/bin/python3.11
"""Tests unitaires offline pour l'index lexical SQLite FTS5 (BM25) et la fusion RRF (P2)."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

_RAG_DIR = str(Path(__file__).resolve().parent)
if _RAG_DIR not in sys.path:
    sys.path.insert(0, _RAG_DIR)

import agent_indexing  # noqa: E402
import rag_lexical_bm25  # noqa: E402


class TestRagLexicalBm25(unittest.TestCase):
    def test_extract_fts5_query_terms_handles_identifiers_and_reserved_words(self) -> None:
        clauses, literals = rag_lexical_bm25.extract_fts5_query_terms(
            'Quelle vis 91292A118 pour RS-06 OR "PA12-CF" registre 0x7005 NOT _teardown_rag_instance ?'
        )
        self.assertTrue(any("91292A118" in c for c in clauses))
        self.assertTrue(any("RS-06" in c for c in clauses))
        self.assertTrue(any("0x7005" in c for c in clauses))
        self.assertTrue(any("_teardown_rag_instance" in c for c in clauses))
        self.assertNotIn('"OR"', clauses)
        self.assertNotIn('"NOT"', clauses)
        self.assertIn("91292a118", literals)
        self.assertIn("rs-06", literals)
        self.assertIn("0x7005", literals)
        self.assertIn("_teardown_rag_instance", literals)

    def test_ensure_search_and_incremental_rebuild(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_dir = Path(tmp_dir)
            chunks_file = db_dir / "kv_store_text_chunks.json"
            payload = {
                "c1": {
                    "file_path": "01_Mecanique_et_Chassis/Torse_et_Bassin/FINAL_BOM.md",
                    "full_doc_id": "d1",
                    "content": "| Vis CHC | M4x16 Inox A4 | 91292A118 | Fixation bride RS-04 |",
                },
                "c2": {
                    "file_path": "01_Mecanique_et_Chassis/Torse_et_Bassin/DOSSIER_TECHNIQUE.md",
                    "full_doc_id": "d2",
                    "content": "Actionneur Waist Yaw RS-06 couple maximal 36 Nm et roulement RB8016.",
                },
                "c3": {
                    "file_path": "Code/dbot/motors/driver.py",
                    "full_doc_id": "d3",
                    "content": "Registre CAN-FD 0x7005 definissant le mode MIT sur bus moteur.",
                },
                "img1": {
                    "file_path": "media/photo_atelier.png",
                    "full_doc_id": "d4",
                    "content": "Image capture de la vis 91292A118 sur l'etabli.",
                },
            }
            chunks_file.write_text(json.dumps(payload), encoding="utf-8")

            # Verrou actif sans sqlite preexistant -> ne touche rien
            lock = agent_indexing.IndexingFileLock(db_dir).acquire()
            try:
                self.assertIsNone(rag_lexical_bm25.ensure_bm25_index(db_dir))
            finally:
                lock.release()

            sqlite_path = rag_lexical_bm25.ensure_bm25_index(db_dir)
            self.assertIsNotNone(sqlite_path)
            assert sqlite_path is not None
            first_mtime = sqlite_path.stat().st_mtime_ns

            # Second appel sans changement -> stat cache hit (aucune reconstruction)
            sqlite_path_2 = rag_lexical_bm25.ensure_bm25_index(db_dir)
            self.assertEqual(sqlite_path_2, sqlite_path)
            self.assertEqual(sqlite_path.stat().st_mtime_ns, first_mtime)

            hits_bolt = rag_lexical_bm25.search_bm25_chunks(db_dir, "Quelle reference 91292A118 ?")
            self.assertTrue(hits_bolt)
            self.assertIn(hits_bolt[0]["chunk_id"], {"c1", "img1"})

            hits_rs06 = rag_lexical_bm25.search_bm25_chunks(db_dir, "couple RS-06")
            self.assertEqual(hits_rs06[0]["chunk_id"], "c2")

            hits_reg = rag_lexical_bm25.search_bm25_chunks(db_dir, "registre 0x7005")
            self.assertEqual(hits_reg[0]["chunk_id"], "c3")

            # Mise a jour du fichier chunks -> reconstruction automatique
            payload["c4"] = {
                "file_path": "Code/rag/mcp_lightrag_server.py",
                "full_doc_id": "d5",
                "content": "Fonction _teardown_rag_instance reinitialisant shared_storage.",
            }
            chunks_file.write_text(json.dumps(payload), encoding="utf-8")
            hits_fn = rag_lexical_bm25.search_bm25_chunks(db_dir, "_teardown_rag_instance")
            self.assertEqual(hits_fn[0]["chunk_id"], "c4")

            # Fusion RRF + filtrage image
            primary = [{"chunk_id": f"dense-{i}", "file_path": f"doc_{i}.md", "content": f"texte {i}"} for i in range(18)]
            fused, injected = rag_lexical_bm25.merge_rag_and_bm25_chunks(
                db_dir,
                "reference 91292A118",
                primary,
                pool_limit=20,
                skip_images=True,
            )
            self.assertLessEqual(len(fused), 20)
            self.assertGreaterEqual(injected, 1)
            fused_ids = {c.get("chunk_id") for c in fused}
            self.assertIn("c1", fused_ids)
            self.assertNotIn("img1", fused_ids)

            with patch.dict(os.environ, {"RAG_ENABLE_BM25": "0"}):
                unmodified, inj_off = rag_lexical_bm25.merge_rag_and_bm25_chunks(
                    db_dir, "91292A118", primary, pool_limit=20
                )
                self.assertEqual(inj_off, 0)
                self.assertEqual(len(unmodified), len(primary))

    def test_rrf_caps_svg_chunks_in_pool_and_backfills_when_needed(self) -> None:
        svg_hits = [
            {
                "chunk_id": f"svg-{i}",
                "file_path": f"01_Mecanique_et_Chassis/Torse_et_Bassin/media/plan_{i}.svg",
                "content": f"Waist_Plate_7075 schema {i}",
                "exact_hits": 2,
            }
            for i in range(6)
        ]
        md_hits = [
            {
                "chunk_id": f"md-{i}",
                "file_path": f"01_Mecanique_et_Chassis/Torse_et_Bassin/DOSSIER_{i}.md",
                "content": f"Waist_Plate_7075 spec {i}",
                "exact_hits": 1,
            }
            for i in range(15)
        ]
        fused, _ = rag_lexical_bm25.rrf_fuse_chunks(
            md_hits[:4],
            svg_hits + md_hits[4:],
            pool_limit=10,
            max_svg_in_pool=2,
        )
        self.assertEqual(len(fused), 10)
        svg_in_fused = [c for c in fused if str(c.get("file_path") or "").endswith(".svg")]
        md_in_fused = [c for c in fused if str(c.get("file_path") or "").endswith(".md")]
        self.assertEqual(len(svg_in_fused), 2)
        self.assertEqual(len(md_in_fused), 8)

        # Backfill si peu de documents non-SVG existent dans le pool
        backfilled, _ = rag_lexical_bm25.rrf_fuse_chunks(
            [md_hits[0]],
            svg_hits[:4],
            pool_limit=5,
            max_svg_in_pool=2,
        )
        self.assertEqual(len(backfilled), 5)


if __name__ == "__main__":
    unittest.main()
