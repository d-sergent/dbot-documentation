#!/opt/homebrew/bin/python3.11
"""Tests unitaires pour le support asymetrique Qwen3-Embedding et migrate_embeddings.py."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from nano_vectordb import NanoVectorDB
from nano_vectordb.dbs import f_VECTOR

_RAG_DIR = os.path.dirname(os.path.abspath(__file__))
if _RAG_DIR not in sys.path:
    sys.path.insert(0, _RAG_DIR)

import migrate_embeddings  # noqa: E402
import rag_runtime  # noqa: E402


class TestEmbeddingMigration(unittest.TestCase):
    def test_format_embed_inputs_asymmetric_qwen3(self) -> None:
        with patch.dict(os.environ, {"RAG_EMBED_MODEL": "Qwen/Qwen3-Embedding-0.6B-Q"}):
            q_out = rag_runtime.format_embed_inputs(["Couple RS-04 ?"], context="query")
            d_out = rag_runtime.format_embed_inputs(["Chunk texte"], context="document")
            n_out = rag_runtime.format_embed_inputs(["Chunk brut"])
        self.assertEqual(len(q_out), 1)
        self.assertTrue(q_out[0].startswith("Instruct: "))
        self.assertIn("\nQuery:Couple RS-04 ?", q_out[0])
        self.assertEqual(d_out, ["Chunk texte"])
        self.assertEqual(n_out, ["Chunk brut"])

    def test_format_embed_inputs_non_qwen_passthrough(self) -> None:
        out = rag_runtime.format_embed_inputs(
            ["Couple RS-04 ?"],
            context="query",
            model_name="intfloat/multilingual-e5-large",
        )
        self.assertEqual(out, ["Couple RS-04 ?"])

    def test_build_embed_model_fallback_to_legacy(self) -> None:
        calls: list[str] = []

        class _FlakyEmbed:
            def __init__(self, model_name, cache_dir=None, threads=None):
                calls.append(model_name)
                if model_name == rag_runtime.DEFAULT_EMBED_MODEL:
                    raise RuntimeError("offline cache miss")

        with tempfile.TemporaryDirectory() as tmp_dir:
            with patch.dict(os.environ, {}, clear=False):
                os.environ.pop("RAG_EMBED_MODEL", None)
                with patch.object(rag_runtime, "_EmbeddingImpl", _FlakyEmbed):
                    model = rag_runtime.build_embed_model(str(Path(tmp_dir) / "fake_cache"), threads=4)
        self.assertIsNotNone(model)
        self.assertEqual(calls, [rag_runtime.DEFAULT_EMBED_MODEL, rag_runtime.LEGACY_FALLBACK_EMBED_MODEL])

    def test_migrate_embeddings_dry_run_and_apply_with_resume(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            db_dir = root / "db"
            ckpt_dir = root / "ckpt"
            db_dir.mkdir(parents=True, exist_ok=True)

            dim = 4
            for fn, items in (
                (
                    "vdb_chunks.json",
                    [
                        {"__id__": "c1", "content": "chunk un", f_VECTOR: np.array([1, 0, 0, 0], dtype=np.float32)},
                        {"__id__": "c2", "content": "chunk deux", f_VECTOR: np.array([0, 1, 0, 0], dtype=np.float32)},
                        {"__id__": "c3", "content": "chunk trois", f_VECTOR: np.array([0, 0, 1, 0], dtype=np.float32)},
                    ],
                ),
                (
                    "vdb_entities.json",
                    [{"__id__": "e1", "entity_name": "RS-04", "content": "RS-04\nMoteur", f_VECTOR: np.array([1, 0, 0, 0], dtype=np.float32)}],
                ),
                (
                    "vdb_relationships.json",
                    [{"__id__": "r1", "src_id": "A", "tgt_id": "B", "content": "A -> B", f_VECTOR: np.array([0, 0, 0, 1], dtype=np.float32)}],
                ),
            ):
                nvd = NanoVectorDB(embedding_dim=dim, metric="cosine", storage_file=str(db_dir / fn))
                nvd.upsert(items)
                nvd.save()

            class _FakeQwenEmbed:
                model_name = "Qwen/Qwen3-Embedding-0.6B-Q"

                def embed(self, texts, batch_size=1):
                    out = []
                    for t in texts:
                        v = np.array([float(len(t)), 1.0, 2.0, 3.0], dtype=np.float32)
                        out.append(v / np.linalg.norm(v))
                    return out

            with patch.object(migrate_embeddings, "build_embed_model", return_value=_FakeQwenEmbed()):
                dry = migrate_embeddings.run_embedding_migration(
                    db_path=db_dir,
                    ckpt_dir=ckpt_dir,
                    apply=False,
                    embedding_dim=dim,
                    log_path=None,
                )
                self.assertFalse(dry["applied"])
                self.assertEqual(dry["counts"]["vdb_chunks.json"], 3)

                res = migrate_embeddings.run_embedding_migration(
                    db_path=db_dir,
                    ckpt_dir=ckpt_dir,
                    apply=True,
                    make_backup=True,
                    sync_mirror=False,
                    save_every=2,
                    embedding_dim=dim,
                    log_path=None,
                )
                self.assertTrue(res["applied"])
                self.assertTrue(Path(res["backup_dir"]).is_dir())

                # Verify updated NanoVectorDB vectors match new model and preserve compressed row["vector"]
                nvd_after = NanoVectorDB(embedding_dim=dim, metric="cosine", storage_file=str(db_dir / "vdb_chunks.json"))
                self.assertEqual(len(nvd_after), 3)
                q_vec = np.array([float(len("chunk deux")), 1.0, 2.0, 3.0], dtype=np.float32)
                q_vec /= np.linalg.norm(q_vec)
                hits = nvd_after.query(q_vec, top_k=1)
                self.assertEqual(hits[0]["__id__"], "c2")
                self.assertAlmostEqual(float(hits[0]["__metrics__"]), 1.0, places=5)

                import base64, json, zlib  # noqa: E402
                chunks_raw = json.loads((db_dir / "vdb_chunks.json").read_text(encoding="utf-8"))
                for row in chunks_raw["data"]:
                    self.assertIn("vector", row)
                    arr_f16 = np.frombuffer(
                        zlib.decompress(base64.b64decode(row["vector"])), dtype=np.float16
                    ).astype(np.float32)
                    self.assertEqual(arr_f16.shape, (dim,))
                    row.pop("vector", None)
                (db_dir / "vdb_chunks.json").write_text(json.dumps(chunks_raw), encoding="utf-8")

                repaired = migrate_embeddings.repair_compressed_vectors(db_path=db_dir, embedding_dim=dim, log_path=None)
                self.assertEqual(repaired["vdb_chunks.json"], 3)
                chunks_repaired = json.loads((db_dir / "vdb_chunks.json").read_text(encoding="utf-8"))
                self.assertTrue(all("vector" in r for r in chunks_repaired["data"]))

    def test_main_sleep_after_calls_trigger(self) -> None:
        slept: list[bool] = []
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_dir = Path(tmp_dir) / "db"
            db_dir.mkdir(parents=True, exist_ok=True)
            with patch.object(migrate_embeddings, "run_embedding_migration", return_value={"applied": True}), \
                 patch.object(migrate_embeddings, "CaffeinateGuard") as mock_guard:
                mock_guard.return_value.active = True
                rc = migrate_embeddings.main(
                    ["--db-path", str(db_dir), "--apply", "--sleep-after", "--sleep-grace-seconds", "0"],
                    sleep_fn=lambda: (slept.append(True) or (True, "ok")),
                    sleep_delay_fn=lambda _: None,
                )
        self.assertEqual(rc, 0)
        self.assertEqual(slept, [True])


if __name__ == "__main__":
    unittest.main()
