#!/opt/homebrew/bin/python3.11
"""Tests unitaires isoles pour rag_quality_audit.py et rag_monitor_ui.py.

N'ecrit jamais dans lightrag_dbot_db et ne declenche aucune indexation reelle.
"""

from __future__ import annotations

import base64
import fcntl
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import networkx as nx
import numpy as np
from fastapi.testclient import TestClient

_RAG_DIR = str(Path(__file__).resolve().parent)
if _RAG_DIR not in sys.path:
    sys.path.insert(0, _RAG_DIR)

import rag_chunking  # noqa: E402
import rag_monitor_ui  # noqa: E402
import rag_quality_audit  # noqa: E402
import repair_db_sync  # noqa: E402


def _make_vdb_payload(rows: list[dict], dim: int = 4) -> dict:
    mat = np.zeros((len(rows), dim), dtype=np.float32)
    for idx in range(len(rows)):
        mat[idx, idx % dim] = 1.0
    return {
        "embedding_dim": dim,
        "data": rows,
        "matrix": base64.b64encode(mat.tobytes()).decode("ascii"),
    }


def _seed_synthetic_workspace(root: Path) -> tuple[Path, Path, Path]:
    docs_root = root / "docs"
    db_path = root / "db"
    log_path = root / "rag_indexing.log"
    docs_root.mkdir(parents=True)
    db_path.mkdir(parents=True)

    # 1. Fichier sain (1600/150, bonnes cotes, bon ancrage)
    good_doc = docs_root / "FINAL_Torse.md"
    good_doc.write_text(
        "# Torse\nEpaisseur 12.0 mm, vis 91292A118, couple 45 Nm, alu 7075-T6, poids 2.4 kg, jeu 0.2 mm.",
        encoding="utf-8",
    )

    # 2. Fichier hallucine + legacy 1200/100 (entites hors sujet)
    bad_doc = docs_root / "STUDY_Bad.md"
    bad_doc.write_text(
        "# Bassin\nMoteur RS-06 couple 36 Nm, roulement RB8016 diametre 80 mm, vis 92290A168.",
        encoding="utf-8",
    )

    # 3. Fichier non indexe sur disque
    missing_doc = docs_root / "DOSSIER_TECHNIQUE_Manquant.md"
    missing_doc.write_text("# Nouveau\nContenu non encore indexe.", encoding="utf-8")

    good_id = "doc-good-1"
    bad_id = "doc-bad-2"
    orphan_id = "doc-orphan-9"

    good_chunk = good_id + "-chunk-000"
    bad_chunk = bad_id + "-chunk-000"

    good_cache_ret = (
        "entity<|#|>Torse<|#|>Component<|#|>Epaisseur 12.0 mm, alu 7075-T6, poids 2.4 kg, jeu 0.2 mm\n"
        "entity<|#|>91292A118<|#|>Hardware<|#|>Vis 91292A118 couple 45 Nm\n"
        "relation<|#|>Torse<|#|>91292A118<|#|>fixation<|#|>Fixation a 45 Nm\n"
        "<|COMPLETE|>"
    )
    bad_cache_ret = (
        "entity<|#|>Tortoise Media<|#|>Org<|#|>London journalism outlet\n"
        "entity<|#|>London<|#|>Place<|#|>City in UK"
    )  # Pas de <|COMPLETE|> + entites non ancrees

    (db_path / "indexed_files.json").write_text(
        json.dumps(
            {
                str(good_doc.resolve()): {"mtime": good_doc.stat().st_mtime + 5, "doc_id": good_id},
                str(bad_doc.resolve()): {"mtime": bad_doc.stat().st_mtime + 5, "doc_id": bad_id},
            }
        ),
        encoding="utf-8",
    )
    (db_path / "kv_store_doc_status.json").write_text(
        json.dumps(
            {
                good_id: {
                    "status": "processed",
                    "file_path": "FINAL_Torse.md",
                    "chunks_list": [good_chunk],
                    "metadata": {"chunk_opts": "size=1600, split_only=False, overlap=150"},
                },
                bad_id: {
                    "status": "processed",
                    "file_path": "STUDY_Bad.md",
                    "chunks_list": [bad_chunk],
                    "metadata": {"chunk_opts": "size=1200, split_only=False, overlap=100"},
                },
                orphan_id: {
                    "status": "processed",
                    "file_path": "Archives/Old_Deleted.md",
                    "chunks_list": [],
                    "metadata": {"chunk_opts": "size=1200, split_only=False, overlap=100"},
                },
            }
        ),
        encoding="utf-8",
    )
    (db_path / "kv_store_full_docs.json").write_text(
        json.dumps(
            {
                good_id: {"content": "---\nFichier: FINAL_Torse.md\n---\n" + good_doc.read_text()},
                bad_id: {"content": "---\nFichier: STUDY_Bad.md\n---\n" + bad_doc.read_text()},
                orphan_id: {"content": "---\nFichier: Archives/Old_Deleted.md\n---\nobsolete"},
            }
        ),
        encoding="utf-8",
    )
    (db_path / "kv_store_full_entities.json").write_text(
        json.dumps(
            {
                good_id: {"entity_names": ["Torse", "91292A118"], "count": 2},
                bad_id: {"entity_names": ["Tortoise Media", "London"], "count": 2},
            }
        ),
        encoding="utf-8",
    )
    (db_path / "kv_store_full_relations.json").write_text(
        json.dumps(
            {
                good_id: {"relation_pairs": [["Torse", "91292A118"]], "count": 1},
            }
        ),
        encoding="utf-8",
    )
    (db_path / "kv_store_text_chunks.json").write_text(
        json.dumps(
            {
                good_chunk: {
                    "tokens": 120,
                    "content": good_doc.read_text(),
                    "file_path": "FINAL_Torse.md",
                    "full_doc_id": good_id,
                    "llm_cache_list": ["k_good_1"],
                },
                bad_chunk: {
                    "tokens": 600,
                    "content": bad_doc.read_text(),
                    "file_path": "STUDY_Bad.md",
                    "full_doc_id": bad_id,
                    "llm_cache_list": ["k_bad_1"],
                },
            }
        ),
        encoding="utf-8",
    )
    (db_path / "kv_store_llm_response_cache.json").write_text(
        json.dumps(
            {
                "k_good_1": {"cache_type": "extract", "return": good_cache_ret, "chunk_id": good_chunk},
                "k_bad_1": {"cache_type": "extract", "return": bad_cache_ret, "chunk_id": bad_chunk},
            }
        ),
        encoding="utf-8",
    )
    vdb_chunks = _make_vdb_payload(
        [
            {"__id__": good_chunk, "full_doc_id": good_id, "file_path": "FINAL_Torse.md"},
            {"__id__": bad_chunk, "full_doc_id": bad_id, "file_path": "STUDY_Bad.md"},
        ]
    )
    (db_path / "vdb_chunks.json").write_text(json.dumps(vdb_chunks), encoding="utf-8")
    (db_path / "vdb_entities.json").write_text(json.dumps(_make_vdb_payload([])), encoding="utf-8")
    (db_path / "vdb_relationships.json").write_text(json.dumps(_make_vdb_payload([])), encoding="utf-8")

    g = nx.Graph()
    g.add_node("Torse", entity_type="Component", source_id=good_chunk, description="Torse D-Bot")
    g.add_node("91292A118", entity_type="Hardware", source_id=good_chunk, description="Vis M4")
    g.add_edge("Torse", "91292A118", keywords="fixation", source_id=good_chunk)
    g.add_node("NoeudIsole", entity_type="Misc", source_id=bad_chunk, description="Orphelin degre 0")
    nx.write_graphml(g, db_path / "graph_chunk_entity_relation.graphml")

    log_path.write_text(
        "[22:19:42] INFO: 🦙 Moteur d'indexation actif : Ollama (qwen3.8:27b-mlx)\n"
        "[22:20:01] INFO: [  1/  5] 📄 FINAL_Torse.md [🦙 Ollama]\n",
        encoding="utf-8",
    )
    return docs_root, db_path, log_path


class TestRagQualityMonitor(unittest.TestCase):
    def test_audit_scoring_detects_missing_hallucinated_and_healthy_docs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docs_root, db_path, log_path = _seed_synthetic_workspace(Path(tmp))
            with patch.object(rag_quality_audit, "_detect_running_index_pids", return_value=[]):
                report = rag_quality_audit.run_full_audit(
                    db_path=db_path, docs_root=docs_root, log_path=log_path
                )

            by_rel = {d["rel_path"]: d for d in report["documents"]}
            self.assertEqual(by_rel["DOSSIER_TECHNIQUE_Manquant.md"]["score"], 0)
            self.assertIn("NOT_INDEXED", by_rel["DOSSIER_TECHNIQUE_Manquant.md"]["reasons"])

            bad = by_rel["STUDY_Bad.md"]
            self.assertEqual(bad["health_status"], "critical")
            self.assertIn("LEGACY_1200_100", bad["reasons"])
            self.assertIn("UNGROUNDED_ENTITIES", bad["reasons"])
            self.assertIn("MISSING_COMPLETE_TAG", bad["reasons"])

            good = by_rel["FINAL_Torse.md"]
            self.assertEqual(good["health_status"], "healthy")
            self.assertGreaterEqual(good["score"], 85)

            self.assertEqual(report["summary"]["orphans_count"], 1)
            self.assertEqual(report["graph_health"]["degree_zero_nodes"], 1)

            html_out = rag_quality_audit.export_static_html_report(report)
            self.assertIn("STUDY_Bad.md", html_out)
            self.assertIn("FINAL_Torse.md", html_out)

    def test_safe_read_json_tolerates_corrupted_transient_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            broken = Path(tmp) / "partial.json"
            broken.write_text('{"incomplete": ', encoding="utf-8")
            data, err = rag_quality_audit._safe_read_json(broken, retries=2, delay_s=0.01)
            self.assertIsNone(data)
            self.assertIsNotNone(err)

    def test_detect_running_index_pids_ignores_schedule_daemon(self) -> None:
        fake_ps = (
            "  83948 /Applications/Antigravity.app/Contents/Resources/bin/language_server multicall schedule "
            'CRON_TZ=Europe/Paris 0 0 * * * agentapi new-conversation -- /opt/homebrew/bin/python3.11 '
            '"/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --provider auto\n'
            "  91234 /opt/homebrew/bin/python3.11 /Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py --provider auto\n"
        )
        fake_res = rag_quality_audit.subprocess.CompletedProcess(args=["ps"], returncode=0, stdout=fake_ps, stderr="")
        with patch.object(rag_quality_audit.subprocess, "run", return_value=fake_res):
            pids = rag_quality_audit._detect_running_index_pids()
            self.assertEqual(pids, [91234])

    def test_fastapi_endpoints_and_lock_protection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs_root, db_path, log_path = _seed_synthetic_workspace(root)
            bench_path = root / "bench.json"
            bench_path.write_text(
                json.dumps(
                    {
                        "benchmark_name": "Test Bench",
                        "data_recipes_qa": [
                            {
                                "id": "q1",
                                "category": "bom",
                                "source_doc": "FINAL_Torse.md",
                                "question": "Quelle vis fixe le torse ?",
                                "numeric_token": "91292A118",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            app = rag_monitor_ui.create_app(
                db_path=db_path,
                docs_root=docs_root,
                log_path=log_path,
                benchmark_path=bench_path,
                audit_md_path=root / "AUDIT_INTEGRITE.md",
            )
            client = TestClient(app)

            with patch.object(rag_quality_audit, "_detect_running_index_pids", return_value=[]):
                home_resp = client.get("/")
                self.assertEqual(home_resp.status_code, 200)
                self.assertIn("btn-open-help", home_resp.text)
                self.assertIn("help-modal", home_resp.text)
                self.assertIn("toggleHelpModal", home_resp.text)
                audit_resp = client.get("/api/audit")
                self.assertEqual(audit_resp.status_code, 200)
                self.assertEqual(audit_resp.json()["summary"]["disk_files_count"], 3)

                det = client.get("/api/file", params={"rel_path": "FINAL_Torse.md"})
                self.assertEqual(det.status_code, 200)
                self.assertEqual(len(det.json()["chunks"]), 1)
                self.assertGreaterEqual(len(det.json()["subgraph"]["nodes"]), 2)

                # Blocage path traversal
                bad_path = client.get("/api/file", params={"rel_path": "../secret.txt"})
                self.assertEqual(bad_path.status_code, 400)

                # Export HTML
                exp = client.get("/api/export/html")
                self.assertEqual(exp.status_code, 200)
                self.assertIn("text/html", exp.headers["content-type"])

            # Simulation d'un verrou .indexing.lock actif -> HTTP 409 sur re-indexation
            lock_file = db_path / ".indexing.lock"
            with lock_file.open("a+", encoding="utf-8") as fh:
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                try:
                    st = client.get("/api/status").json()
                    self.assertTrue(st["indexing_active"])
                    reidx = client.post(
                        "/api/actions/reindex",
                        json={"rel_paths": ["STUDY_Bad.md"], "provider": "ollama"},
                    )
                    self.assertEqual(reidx.status_code, 409)
                finally:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_UN)

    def test_readonly_vector_searcher_and_benchmark_with_stub_embedder(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs_root, db_path, _ = _seed_synthetic_workspace(root)
            bench_path = root / "bench.json"
            bench_path.write_text(
                json.dumps(
                    {
                        "benchmark_name": "Test Bench",
                        "data_recipes_qa": [
                            {
                                "id": "q1",
                                "category": "bom",
                                "source_doc": "FINAL_Torse.md",
                                "question": "vis 91292A118",
                                "numeric_token": "91292A118",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            class _FakeEmbed:
                def embed(self, texts):
                    for _ in texts:
                        yield np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32)

            searcher = rag_monitor_ui._ReadOnlyVectorSearcher(db_path=db_path)
            searcher._embed_model = _FakeEmbed()
            hits = searcher.search("vis 91292A118", top_k=2, use_reranker=False)
            self.assertEqual(hits[0]["file_path"], "FINAL_Torse.md")

            bench_res = rag_monitor_ui._run_benchmark_eval(
                searcher, bench_path, top_k=5, use_reranker=False
            )
            self.assertEqual(bench_res["recall_at_1"], 1.0)
            self.assertEqual(bench_res["numeric_token_hit_rate"], 1.0)

            # Test resolution canonique d'un chunk de section sans en-tete Fichier et rappel lexical rare
            fd = json.loads((db_path / "kv_store_full_docs.json").read_text(encoding="utf-8"))
            tc = json.loads((db_path / "kv_store_text_chunks.json").read_text(encoding="utf-8"))
            vdb_c = json.loads((db_path / "vdb_chunks.json").read_text(encoding="utf-8"))
            fd["doc-sec-bom"] = {"content": "---\nFichier: 05_Gestion_Projet/FINAL_BOM.md\nSection: 1-visserie\n---\nTexte"}
            tc["doc-sec-bom-chunk-000"] = {
                "tokens": 20,
                "content": "Support Batterie Central vis 92290A161 couple 2,2 Nm inox 316.",
                "file_path": "FINAL_BOM--sec-1-visserie--abc123.md",
                "full_doc_id": "doc-sec-bom",
            }
            rows = list(vdb_c["data"]) + [
                {
                    "__id__": "doc-sec-bom-chunk-000",
                    "full_doc_id": "doc-sec-bom",
                    "file_path": "FINAL_BOM--sec-1-visserie--abc123.md",
                }
            ]
            mat = np.zeros((len(rows), 4), dtype=np.float32)
            for idx in range(len(rows) - 1):
                mat[idx, idx % 4] = 1.0
            mat[-1, 1] = 1.0  # orthogonal au vecteur [1, 0, 0, 0] -> sauve uniquement par rappel lexical
            vdb_payload = {
                "embedding_dim": 4,
                "data": rows,
                "matrix": base64.b64encode(mat.tobytes()).decode("ascii"),
            }
            (db_path / "kv_store_full_docs.json").write_text(json.dumps(fd), encoding="utf-8")
            (db_path / "kv_store_text_chunks.json").write_text(json.dumps(tc), encoding="utf-8")
            (db_path / "vdb_chunks.json").write_text(json.dumps(vdb_payload), encoding="utf-8")

            lex_hits = searcher.search("couple serrage Support Batterie Central 92290A161 2,2 Nm", top_k=3, use_reranker=False)
            bom_hit = next((h for h in lex_hits if h["chunk_id"] == "doc-sec-bom-chunk-000"), None)
            self.assertIsNotNone(bom_hit)
            self.assertEqual(bom_hit["file_path"], "05_Gestion_Projet/FINAL_BOM.md")
            self.assertEqual(bom_hit["section_key"], "1-visserie")

    def test_detect_live_status_parses_chunk_progress_and_processing_docs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, db_path, log_path = _seed_synthetic_workspace(root)
            ds = json.loads((db_path / "kv_store_doc_status.json").read_text(encoding="utf-8"))
            ds["doc-proc-1"] = {
                "status": "processing",
                "file_path": "DOSSIER_TECHNIQUE_Bassin_et_Waist_D-Bot.md",
                "chunks_count": 40,
                "metadata": {"process_start_time": 1700000000},
            }
            (db_path / "kv_store_doc_status.json").write_text(json.dumps(ds), encoding="utf-8")
            log_path.write_text(
                "[22:19:42] INFO: 🦙 Moteur d'indexation actif : Ollama (qwen3.8:27b-mlx)\n"
                "[22:20:01] INFO: [  1/  5] 📄 DOSSIER_TECHNIQUE_Bassin_et_Waist_D-Bot.md [🦙 Ollama]\n"
                "[22:21:10] INFO: 🦙 [Ollama #5] gleaning en cours (qwen3.8:27b-mlx, ~14000 car.)...\n"
                "[22:21:25] INFO: Chunk 3 of 40 extracted 19 Ent + 14 Rel doc-proc-1-chunk-002\n",
                encoding="utf-8",
            )
            with patch.object(rag_quality_audit, "_detect_running_index_pids", return_value=[99999]), patch.object(
                rag_quality_audit,
                "_probe_ollama_ps",
                return_value=[{"name": "qwen3.8:27b-mlx", "size_vram_gb": 24.58, "context_length": 16384, "runner": "mlx"}],
            ):
                live = rag_quality_audit.detect_live_indexing_status(db_path=db_path, log_path=log_path)

            self.assertTrue(live["indexing_active"])
            self.assertEqual(live["current_chunk_progress"], "Chunk 3/40 (19 Ent + 14 Rel)")
            self.assertIn("Ollama #5", live["last_ollama_call"])
            self.assertEqual(len(live["processing_docs"]), 1)
            self.assertEqual(live["processing_docs"][0]["chunks_count"], 40)
            self.assertEqual(live["ollama_ps"][0]["name"], "qwen3.8:27b-mlx")

    def test_detect_live_status_filters_unit_test_bursts_from_log(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, db_path, log_path = _seed_synthetic_workspace(root)
            log_path.write_text(
                "[22:16:11] INFO: [  1/49] 📄 DOSSIER_TECHNIQUE_Bassin_et_Waist_D-Bot.md [💎 Gemini]\n"
                "[22:20:44] INFO: 🦙 Moteur d'indexation actif : Ollama (qwen3.8:27b-mlx)\n"
                "[22:53:53] INFO: 🦙 Moteur d'indexation actif : Ollama (gemma4:26b)\n"
                "[22:53:53] INFO: [  1/1] 📄 sample.md\n"
                "[22:53:53] WARNING: TestRagResilience mock line\n",
                encoding="utf-8",
            )
            with patch.object(rag_quality_audit, "_detect_running_index_pids", return_value=[99999]), patch.object(
                rag_quality_audit, "_probe_ollama_ps", return_value=[]
            ):
                live = rag_quality_audit.detect_live_indexing_status(db_path=db_path, log_path=log_path)

            self.assertEqual(live["active_engine"], "Ollama (qwen3.8:27b-mlx)")
            self.assertIn("DOSSIER_TECHNIQUE_Bassin_et_Waist_D-Bot.md", live["current_progress"])
            self.assertEqual(live["last_log_time"], "22:20:44")

    def test_audit_aggregates_virtual_sections_and_respects_normalized_sha(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs_root, db_path, log_path = _seed_synthetic_workspace(root)
            sec_doc = docs_root / "DOSSIER_Sectioned.md"
            sec_text = (
                "# Dossier Sec\n\n"
                "## 📑 Sommaire\n- [1. Intro](#1-intro)\n\n"
                "## 1. Intro\nMoteur RS-04 couple 40 Nm.\n\n"
                "## 2. Cadre\nChassis aluminium 7075-T6 epaisseur 10 mm.\n"
            )
            sec_doc.write_text(sec_text, encoding="utf-8")
            norm_sha = rag_chunking.compute_normalized_sha256(sec_text, ext=".md")

            ds = json.loads((db_path / "kv_store_doc_status.json").read_text(encoding="utf-8"))
            fd = json.loads((db_path / "kv_store_full_docs.json").read_text(encoding="utf-8"))
            fe = json.loads((db_path / "kv_store_full_entities.json").read_text(encoding="utf-8"))
            fr = json.loads((db_path / "kv_store_full_relations.json").read_text(encoding="utf-8"))
            tc = json.loads((db_path / "kv_store_text_chunks.json").read_text(encoding="utf-8"))
            cache = json.loads((db_path / "kv_store_llm_response_cache.json").read_text(encoding="utf-8"))
            idx = json.loads((db_path / "indexed_files.json").read_text(encoding="utf-8"))

            s1_id, s2_id = "doc-sec-1", "doc-sec-2"
            c1, c2 = "doc-sec-1-chunk-000", "doc-sec-2-chunk-000"
            for did, sk, fp, cid, txt, ent in (
                (s1_id, "1-intro", "DOSSIER_Sectioned--sec-1.md", c1, "Moteur RS-04 couple 40 Nm.", "RS-04"),
                (s2_id, "2-cadre", "DOSSIER_Sectioned--sec-2.md", c2, "Chassis aluminium 7075-T6 epaisseur 10 mm.", "7075-T6"),
            ):
                ds[did] = {
                    "status": "processed",
                    "file_path": fp,
                    "chunks_list": [cid],
                    "metadata": {"chunk_opts": "size=1600, overlap=150"},
                }
                fd[did] = {"content": f"---\nFichier: DOSSIER_Sectioned.md\nSection: {sk}\n---\n{txt}"}
                fe[did] = {"entity_names": [ent], "count": 1}
                fr[did] = {"relation_pairs": [[ent, "D-Bot"]], "count": 1}
                tc[cid] = {"tokens": 60, "content": txt, "file_path": fp, "full_doc_id": did, "llm_cache_list": [f"k_{did}"]}
                cache[f"k_{did}"] = {
                    "cache_type": "extract",
                    "chunk_id": cid,
                    "return": f"entity<|#|>D-Bot<|#|>System<|#|>Robot\nentity<|#|>{ent}<|#|>Part<|#|>Spec {txt}\nrelation<|#|>{ent}<|#|>D-Bot<|#|>use<|#|>OK\n<|COMPLETE|>",
                }

            # Simule mtime plus recent sur disque mais meme content_sha256 (edition pure de sommaire)
            idx[str(sec_doc.resolve())] = {
                "mtime": sec_doc.stat().st_mtime - 50,
                "doc_id": s1_id,
                "content_sha256": norm_sha,
                "sections": {
                    "1-intro": {"doc_id": s1_id, "sha256": "a"},
                    "2-cadre": {"doc_id": s2_id, "sha256": "b"},
                },
            }
            vdb_c = _make_vdb_payload(
                [
                    {"__id__": "doc-good-1-chunk-000", "full_doc_id": "doc-good-1", "file_path": "FINAL_Torse.md"},
                    {"__id__": "doc-bad-2-chunk-000", "full_doc_id": "doc-bad-2", "file_path": "STUDY_Bad.md"},
                    {"__id__": c1, "full_doc_id": s1_id, "file_path": "DOSSIER_Sectioned--sec-1.md"},
                    {"__id__": c2, "full_doc_id": s2_id, "file_path": "DOSSIER_Sectioned--sec-2.md"},
                ]
            )
            (db_path / "kv_store_doc_status.json").write_text(json.dumps(ds), encoding="utf-8")
            (db_path / "kv_store_full_docs.json").write_text(json.dumps(fd), encoding="utf-8")
            (db_path / "kv_store_full_entities.json").write_text(json.dumps(fe), encoding="utf-8")
            (db_path / "kv_store_full_relations.json").write_text(json.dumps(fr), encoding="utf-8")
            (db_path / "kv_store_text_chunks.json").write_text(json.dumps(tc), encoding="utf-8")
            (db_path / "kv_store_llm_response_cache.json").write_text(json.dumps(cache), encoding="utf-8")
            (db_path / "indexed_files.json").write_text(json.dumps(idx), encoding="utf-8")
            (db_path / "vdb_chunks.json").write_text(json.dumps(vdb_c), encoding="utf-8")

            with patch.object(rag_quality_audit, "_detect_running_index_pids", return_value=[]):
                report = rag_quality_audit.run_full_audit(
                    db_path=db_path, docs_root=docs_root, log_path=log_path
                )
            by_rel = {d["rel_path"]: d for d in report["documents"]}
            sec_entry = by_rel["DOSSIER_Sectioned.md"]
            self.assertEqual(sec_entry["chunks_count"], 2)
            self.assertEqual(sec_entry["entities_count"], 2)
            self.assertNotIn("DUPLICATE_DOC_IDS", sec_entry["reasons"])
            self.assertNotIn("STALE_MTIME", sec_entry["reasons"])

            detail = rag_quality_audit.inspect_document_detail(
                "DOSSIER_Sectioned.md", db_path=db_path, docs_root=docs_root
            )
            self.assertEqual(len(detail["chunks"]), 2)

    def test_repair_db_sync_full_hygiene_and_compaction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs_root, db_path, _ = _seed_synthetic_workspace(root)
            # Ajoute fichiers exclus sur disque (Code/rag/*.py + test_*.py) + doublon unknown_source + cache orphelin
            excl_py = docs_root / "Code" / "rag" / "index_docs.py"
            excl_py.parent.mkdir(parents=True, exist_ok=True)
            excl_py.write_text("# rag plumbing", encoding="utf-8")

            ds = json.loads((db_path / "kv_store_doc_status.json").read_text(encoding="utf-8"))
            fd = json.loads((db_path / "kv_store_full_docs.json").read_text(encoding="utf-8"))
            tc = json.loads((db_path / "kv_store_text_chunks.json").read_text(encoding="utf-8"))
            cache = json.loads((db_path / "kv_store_llm_response_cache.json").read_text(encoding="utf-8"))
            vdb_c = json.loads((db_path / "vdb_chunks.json").read_text(encoding="utf-8"))

            # Doublon ancien pour FINAL_Torse.md en 'unknown_source' + doc exclu Code/rag/index_docs.py
            ds["doc-good-old"] = {
                "status": "processed",
                "file_path": "unknown_source",
                "chunks_list": ["chunk-old"],
                "metadata": {"chunk_opts": "size=1200, overlap=100"},
            }
            fd["doc-good-old"] = {"content": "---\nFichier: FINAL_Torse.md\n---\nold content"}
            ds["doc-excl-py"] = {
                "status": "processed",
                "file_path": "index_docs.py",
                "chunks_list": ["chunk-excl"],
                "metadata": {"chunk_opts": "size=1600, overlap=150"},
            }
            fd["doc-excl-py"] = {"content": "---\nFichier: Code/rag/index_docs.py\n---\n# rag"}
            tc["chunk-old"] = {"tokens": 10, "content": "old", "file_path": "unknown_source", "full_doc_id": "doc-good-old", "llm_cache_list": ["k_orphan"]}
            tc["chunk-excl"] = {"tokens": 10, "content": "# rag", "file_path": "index_docs.py", "full_doc_id": "doc-excl-py", "llm_cache_list": ["k_excl"]}
            cache["k_orphan"] = {"cache_type": "extract", "chunk_id": "chunk-old", "return": "orphan"}
            cache["k_excl"] = {"cache_type": "extract", "chunk_id": "chunk-excl", "return": "excl"}
            cache["k_unreferenced"] = {"cache_type": "extract", "chunk_id": "chunk-gone", "return": "gone"}

            vdb_c = _make_vdb_payload(
                list(vdb_c["data"])
                + [
                    {"__id__": "chunk-old", "full_doc_id": "doc-good-old", "file_path": "unknown_source"},
                    {"__id__": "chunk-excl", "full_doc_id": "doc-excl-py", "file_path": "index_docs.py"},
                ]
            )
            (db_path / "kv_store_doc_status.json").write_text(json.dumps(ds), encoding="utf-8")
            (db_path / "kv_store_full_docs.json").write_text(json.dumps(fd), encoding="utf-8")
            (db_path / "kv_store_text_chunks.json").write_text(json.dumps(tc), encoding="utf-8")
            (db_path / "kv_store_llm_response_cache.json").write_text(json.dumps(cache), encoding="utf-8")
            (db_path / "vdb_chunks.json").write_text(json.dumps(vdb_c), encoding="utf-8")

            rc = repair_db_sync.run_repair(
                db_path,
                apply=True,
                make_backup=False,
                docs_root=docs_root,
                dedupe_docs=True,
                purge_excluded=True,
                compact_cache=True,
            )
            self.assertEqual(rc, 0)

            ds_after = json.loads((db_path / "kv_store_doc_status.json").read_text(encoding="utf-8"))
            self.assertEqual(set(ds_after.keys()), {"doc-good-1", "doc-bad-2"})
            cache_after = json.loads((db_path / "kv_store_llm_response_cache.json").read_text(encoding="utf-8"))
            self.assertEqual(set(cache_after.keys()), {"k_good_1", "k_bad_1"})
            vdb_after = json.loads((db_path / "vdb_chunks.json").read_text(encoding="utf-8"))
            self.assertEqual(len(vdb_after["data"]), 2)

    def test_repair_db_sync_preserves_and_rehydrates_section_hashes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs_root, db_path, _ = _seed_synthetic_workspace(root)
            sec_rel = "DOSSIER_Test_Sections.md"
            sec_doc = docs_root / sec_rel
            sec_raw = (
                "# Dossier Test\n\n"
                "## 1. Architecture Generale\nContenu architecture detaille pour test.\n\n"
                "## 2. Gamme Usinage\nContenu usinage C500 detaille pour test.\n\n"
                "## 3. Verification Qualite\nContenu qualite detaille pour test.\n"
            )
            sec_doc.write_text(sec_raw, encoding="utf-8")

            sections = rag_chunking.split_markdown_into_virtual_sections(
                sec_raw, sec_rel, min_bytes=10, min_h2=2
            )
            self.assertIsNotNone(sections)
            assert sections is not None and len(sections) == 3

            ds = json.loads((db_path / "kv_store_doc_status.json").read_text(encoding="utf-8"))
            fd = json.loads((db_path / "kv_store_full_docs.json").read_text(encoding="utf-8"))
            tc = json.loads((db_path / "kv_store_text_chunks.json").read_text(encoding="utf-8"))
            idx = json.loads((db_path / "indexed_files.json").read_text(encoding="utf-8"))
            vdb_c = json.loads((db_path / "vdb_chunks.json").read_text(encoding="utf-8"))
            vdb_rows = list(vdb_c["data"])

            for s_idx, s in enumerate(sections):
                did = s["doc_id"]
                cid = f"sec-chunk-{s_idx}"
                fp = f"DOSSIER_Test_Sections--sec-{s['section_key']}.md"
                ds[did] = {
                    "status": "processed",
                    "file_path": fp,
                    "chunks_list": [cid],
                    "metadata": {"chunk_opts": "size=1600, overlap=150"},
                }
                fd[did] = {"content": s["content"]}
                tc[cid] = {
                    "tokens": 20,
                    "content": s["content"],
                    "file_path": fp,
                    "full_doc_id": did,
                    "llm_cache_list": [],
                }
                vdb_rows.append({"__id__": cid, "full_doc_id": did, "file_path": fp})

            # Simule: s0 deja renseigne, s1 vide ("") + titre ecrase par slug, s2 avec sha custom preserve
            s0, s1, s2 = sections[0], sections[1], sections[2]
            fd[s2["doc_id"]] = {"content": f"---\nFichier: {sec_rel}\nSection: {s2['section_key']}\n---"}
            idx[str(sec_doc.resolve())] = {
                "mtime": sec_doc.stat().st_mtime,
                "doc_id": s0["doc_id"],
                "content_sha256": rag_chunking.compute_normalized_sha256(sec_raw, ext=".md"),
                "sections": {
                    s0["section_key"]: {"doc_id": s0["doc_id"], "sha256": s0["content_sha256"], "title": s0["section_title"]},
                    s1["section_key"]: {"doc_id": s1["doc_id"], "sha256": "", "title": s1["section_key"]},
                    s2["section_key"]: {"doc_id": s2["doc_id"], "sha256": "preserved_sha_from_idx", "title": "Titre Existant"},
                },
            }

            (db_path / "kv_store_doc_status.json").write_text(json.dumps(ds), encoding="utf-8")
            (db_path / "kv_store_full_docs.json").write_text(json.dumps(fd), encoding="utf-8")
            (db_path / "kv_store_text_chunks.json").write_text(json.dumps(tc), encoding="utf-8")
            (db_path / "indexed_files.json").write_text(json.dumps(idx), encoding="utf-8")
            (db_path / "vdb_chunks.json").write_text(json.dumps(_make_vdb_payload(vdb_rows)), encoding="utf-8")

            rc = repair_db_sync.run_repair(
                db_path,
                apply=True,
                make_backup=False,
                docs_root=docs_root,
                dedupe_docs=True,
                purge_excluded=False,
                compact_cache=False,
            )
            self.assertEqual(rc, 0)

            idx_after = json.loads((db_path / "indexed_files.json").read_text(encoding="utf-8"))
            secs_after = idx_after[str(sec_doc.resolve())]["sections"]
            self.assertEqual(secs_after[s0["section_key"]]["sha256"], s0["content_sha256"])
            self.assertEqual(secs_after[s0["section_key"]]["title"], s0["section_title"])
            self.assertEqual(secs_after[s1["section_key"]]["sha256"], s1["content_sha256"])
            self.assertEqual(secs_after[s1["section_key"]]["title"], s1["section_title"])
            self.assertEqual(secs_after[s2["section_key"]]["sha256"], "preserved_sha_from_idx")
            self.assertEqual(secs_after[s2["section_key"]]["title"], "Titre Existant")

    def test_v2_monitor_api_storage_sections_reindex_and_hygiene(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs_root, db_path, log_path = _seed_synthetic_workspace(root)
            (docs_root / "notes_reglage.md").write_text("# Notes\nReglage bus CAN 5 Mbps.", encoding="utf-8")
            sec_doc = docs_root / "DOSSIER_Sectioned.md"
            sec_doc.write_text("# Doc Sec\n\n## 1. Intro\nDetail intro.\n\n## 2. Cadre\nDetail cadre.\n", encoding="utf-8")

            ds = json.loads((db_path / "kv_store_doc_status.json").read_text(encoding="utf-8"))
            fd = json.loads((db_path / "kv_store_full_docs.json").read_text(encoding="utf-8"))
            fe = json.loads((db_path / "kv_store_full_entities.json").read_text(encoding="utf-8"))
            fr = json.loads((db_path / "kv_store_full_relations.json").read_text(encoding="utf-8"))
            tc = json.loads((db_path / "kv_store_text_chunks.json").read_text(encoding="utf-8"))
            cache = json.loads((db_path / "kv_store_llm_response_cache.json").read_text(encoding="utf-8"))
            idx = json.loads((db_path / "indexed_files.json").read_text(encoding="utf-8"))
            vdb_c = json.loads((db_path / "vdb_chunks.json").read_text(encoding="utf-8"))

            for did, sk, cid, txt in (
                ("doc-s1", "1-intro", "doc-s1-chunk-000", "Detail intro."),
                ("doc-s2", "2-cadre", "doc-s2-chunk-000", "Detail cadre."),
            ):
                ds[did] = {"status": "processed", "file_path": f"DOSSIER_Sectioned--sec-{sk}.md", "chunks_list": [cid], "metadata": {"chunk_opts": "size=1600, overlap=150"}}
                fd[did] = {"content": f"---\nFichier: DOSSIER_Sectioned.md\nSection: {sk}\n---\n{txt}"}
                fe[did] = {"entity_names": ["D-Bot"], "count": 1}
                fr[did] = {"relation_pairs": [], "count": 0}
                tc[cid] = {"tokens": 30, "content": txt, "file_path": f"DOSSIER_Sectioned--sec-{sk}.md", "full_doc_id": did, "llm_cache_list": []}
            idx[str(sec_doc.resolve())] = {
                "mtime": sec_doc.stat().st_mtime + 10,
                "doc_id": "doc-s1",
                "content_sha256": rag_chunking.compute_normalized_sha256(sec_doc.read_text(encoding="utf-8"), ext=".md"),
                "sections": {"1-intro": {"doc_id": "doc-s1", "sha256": "a"}, "2-cadre": {"doc_id": "doc-s2", "sha256": "b"}},
            }
            vdb_c = _make_vdb_payload(
                list(vdb_c["data"])
                + [
                    {"__id__": "doc-s1-chunk-000", "full_doc_id": "doc-s1", "file_path": "DOSSIER_Sectioned--sec-1-intro.md"},
                    {"__id__": "doc-s2-chunk-000", "full_doc_id": "doc-s2", "file_path": "DOSSIER_Sectioned--sec-2-cadre.md"},
                ]
            )
            (db_path / "kv_store_doc_status.json").write_text(json.dumps(ds), encoding="utf-8")
            (db_path / "kv_store_full_docs.json").write_text(json.dumps(fd), encoding="utf-8")
            (db_path / "kv_store_full_entities.json").write_text(json.dumps(fe), encoding="utf-8")
            (db_path / "kv_store_full_relations.json").write_text(json.dumps(fr), encoding="utf-8")
            (db_path / "kv_store_text_chunks.json").write_text(json.dumps(tc), encoding="utf-8")
            (db_path / "kv_store_llm_response_cache.json").write_text(json.dumps(cache), encoding="utf-8")
            (db_path / "indexed_files.json").write_text(json.dumps(idx), encoding="utf-8")
            (db_path / "vdb_chunks.json").write_text(json.dumps(vdb_c), encoding="utf-8")

            log_path.write_text(
                "[23:10:01] INFO: 🦙 Moteur d'indexation actif : Ollama (qwen3.8:27b-mlx)\n"
                "[23:10:02] INFO: 📦 Insertion lot LightRAG (2 doc(s), gleaning=1 : FINAL_Torse.md, STUDY_Bad.md)...\n"
                "[23:10:09] INFO:   - Résumés de fusion (deterministic): deterministe=3, gemma4=0, force_llm_summary_on_merge=24\n",
                encoding="utf-8",
            )
            live = rag_quality_audit.detect_live_indexing_status(db_path=db_path, log_path=log_path)
            self.assertIn("2 doc(s), gleaning=1", live["current_batch"])
            self.assertIn("deterministic:", live["summary_stats_line"])

            app = rag_monitor_ui.create_app(db_path=db_path, docs_root=docs_root, log_path=log_path)
            client = TestClient(app)
            with patch.object(rag_quality_audit, "_detect_running_index_pids", return_value=[]):
                html_txt = client.get("/").text
                self.assertIn('id="re-gleaning"', html_txt)
                self.assertIn('id="btn-run-hygiene"', html_txt)
                self.assertIn('id="storage-pill"', html_txt)

                audit_json = client.get("/api/audit").json()
                self.assertIn("storage", audit_json)
                self.assertEqual(audit_json["summary"]["sectioned_files_count"], 1)
                self.assertEqual(audit_json["summary"]["virtual_sections_total"], 2)
                by_rel = {d["rel_path"]: d for d in audit_json["documents"]}
                self.assertEqual(by_rel["FINAL_Torse.md"]["gleaning_policy"], 1)
                self.assertEqual(by_rel["notes_reglage.md"]["gleaning_policy"], 0)
                self.assertEqual(by_rel["DOSSIER_Sectioned.md"]["sections_count"], 2)

                det = client.get("/api/file", params={"rel_path": "DOSSIER_Sectioned.md"}).json()
                self.assertEqual([c["section_key"] for c in det["chunks"]], ["1-intro", "2-cadre"])

                bad_reidx = client.post(
                    "/api/actions/reindex",
                    json={"rel_paths": ["FINAL_Torse.md"], "gleaning_mode": "bogus"},
                )
                self.assertEqual(bad_reidx.status_code, 400)

                class _FakeProc:
                    def __init__(self, pid: int = 42424) -> None:
                        self.pid = pid

                with patch.object(rag_monitor_ui.subprocess, "Popen", return_value=_FakeProc()) as popen_mock:
                    ok_reidx = client.post(
                        "/api/actions/reindex",
                        json={
                            "rel_paths": ["FINAL_Torse.md"],
                            "provider": "auto",
                            "summary_mode": "deterministic",
                            "gleaning_mode": "adaptive",
                            "batch_size": 8,
                            "mirror_backup": True,
                        },
                    )
                    self.assertEqual(ok_reidx.status_code, 202)
                    cmd_reidx = popen_mock.call_args[0][0]
                    for arg in ("--provider", "auto", "--summary-mode", "deterministic", "--gleaning-mode", "adaptive", "--batch-size", "8", "--mirror-backup", "--files", "FINAL_Torse.md"):
                        self.assertIn(arg, cmd_reidx)

                    ok_hyg = client.post(
                        "/api/actions/hygiene",
                        json={"full_hygiene": True, "sync_mirror": True, "dry_run": False},
                    )
                    self.assertEqual(ok_hyg.status_code, 202)
                    cmd_hyg = popen_mock.call_args[0][0]
                    self.assertTrue(cmd_hyg[1].endswith("repair_db_sync.py"))
                    for arg in ("--full-hygiene", "--apply", "--no-backup", "--sync-mirror"):
                        self.assertIn(arg, cmd_hyg)

                # Verrou actif -> HTTP 409 sur /api/actions/hygiene aussi
                lock_file = db_path / ".indexing.lock"
                with lock_file.open("a+", encoding="utf-8") as fh:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    try:
                        locked_hyg = client.post("/api/actions/hygiene", json={})
                        self.assertEqual(locked_hyg.status_code, 409)
                    finally:
                        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)

    def test_live_status_reads_progress_json_and_ignores_stale_log(self) -> None:
        import os  # noqa: E402
        import time  # noqa: E402

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, db_path, log_path = _seed_synthetic_workspace(root)
            log_path.write_text(
                "[22:19:42] INFO: [  1/ 49] 📄 OLD_FILE.md [🦙 Ollama]\n",
                encoding="utf-8",
            )
            old_ts = time.time() - 3600
            os.utime(log_path, (old_ts, old_ts))

            (db_path / ".indexing_progress.json").write_text(
                json.dumps(
                    {
                        "phase": "insert",
                        "started_at": time.time() - 45,
                        "total_files": 16,
                        "done_files": 10,
                        "total_units": 20,
                        "done_units": 12,
                        "failed_units": 0,
                        "current_batch_index": 2,
                        "total_batches": 3,
                        "current_batch_gleaning": 0,
                        "current_batch_files": ["A.md", "B.md"],
                        "active_engine": "gemini-3.6-flash",
                    }
                ),
                encoding="utf-8",
            )
            lock_file = db_path / ".indexing.lock"
            with lock_file.open("a+", encoding="utf-8") as fh:
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                try:
                    with patch.object(rag_quality_audit, "_detect_running_index_pids", return_value=[]):
                        live = rag_quality_audit.detect_live_indexing_status(db_path=db_path, log_path=log_path)
                    self.assertTrue(live["indexing_active"])
                    self.assertIsNotNone(live["progress"])
                    self.assertEqual(live["progress"]["pct"], 60.0)
                    self.assertEqual(live["progress"]["done_units"], 12)
                    self.assertEqual(live["active_engine"], "gemini-3.6-flash")
                    self.assertIn("12/20", live["current_progress"])
                    self.assertNotIn("OLD_FILE.md", live["current_progress"])
                finally:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_UN)

    def test_detect_live_indexing_status_computes_granular_chunk_progress_and_eta(self) -> None:
        import time  # noqa: E402

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, db_path, log_path = _seed_synthetic_workspace(root)
            now_ts = time.time()
            started_ts = now_ts - 600.0
            (db_path / "kv_store_doc_status.json").write_text(
                json.dumps(
                    {
                        "doc-1111aaaa": {
                            "status": "processed",
                            "file_path": "Doc1.md",
                            "chunks_count": 5,
                            "metadata": {"process_start_time": started_ts + 20, "process_end_time": started_ts + 140},
                        },
                        "doc-2222bbbb": {
                            "status": "processed",
                            "file_path": "Doc2.md",
                            "chunks_count": 5,
                            "metadata": {"process_start_time": started_ts + 140, "process_end_time": started_ts + 260},
                        },
                        "doc-aaaa1111": {
                            "status": "processing",
                            "file_path": "Doc3.pdf",
                            "chunks_count": 20,
                            "metadata": {"process_start_time": started_ts + 260},
                        },
                    }
                ),
                encoding="utf-8",
            )
            log_path.write_text(
                "\n".join(
                    [
                        "[17:50:00] INFO: Insertion lot LightRAG (4 doc(s), gleaning=1 : a/Doc1.md, b/Doc2.md, c/Doc3.pdf, d/Doc4.md)",
                        "[17:55:10] INFO: Chunk 10 of 20 extracted 8 Ent + 6 Rel doc-aaaa1111-chunk-009",
                        "[17:55:30] INFO: [Ollama #12] extract terminé en 20.0s -> 1500 car.",
                        "[17:55:42] INFO: [Ollama #13] gleaning en cours (qwen3.8:27b-mlx, ~2000 car.)...",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            (db_path / ".indexing_progress.json").write_text(
                json.dumps(
                    {
                        "phase": "insert",
                        "started_at": started_ts,
                        "total_files": 4,
                        "done_files": 0,
                        "total_units": 4,
                        "done_units": 0,
                        "failed_units": 0,
                        "current_batch_index": 1,
                        "total_batches": 1,
                        "current_batch_gleaning": 1,
                        "current_batch_files": ["a/Doc1.md", "b/Doc2.md", "c/Doc3.pdf", "d/Doc4.md"],
                        "active_engine": "Gemini (cascade auto)",
                    }
                ),
                encoding="utf-8",
            )
            lock_file = db_path / ".indexing.lock"
            with lock_file.open("a+", encoding="utf-8") as fh:
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                try:
                    with (
                        patch.object(rag_quality_audit, "_detect_running_index_pids", return_value=[]),
                        patch.object(
                            rag_quality_audit,
                            "_probe_ollama_ps",
                            return_value=[{"name": "qwen3.8:27b-mlx", "size_vram_gb": 36.9, "context_length": 16384}],
                        ),
                    ):
                        live = rag_quality_audit.detect_live_indexing_status(db_path=db_path, log_path=log_path)
                    summary = live["live_summary"]
                    self.assertIsNotNone(summary)
                    self.assertEqual(len(summary["done_docs"]), 2)
                    self.assertEqual(len(summary["active_docs"]), 1)
                    self.assertEqual(len(summary["pending_docs"]), 1)
                    self.assertEqual(summary["active_docs"][0]["done_chunks"], 10)
                    self.assertEqual(summary["active_docs"][0]["total_chunks"], 20)
                    self.assertEqual(summary["effective_done_files"], 2)
                    self.assertGreater(summary["effective_pct"], 50.0)
                    self.assertLess(summary["effective_pct"], 90.0)
                    self.assertEqual(live["progress"]["pct"], summary["effective_pct"])
                    self.assertIsNotNone(summary["eta_s"])
                    self.assertGreater(summary["eta_s"], 0)
                    self.assertTrue(summary["eta_label"].startswith(("~", "<")))
                    self.assertIn("Ollama qwen3.8:27b-mlx", summary["effective_engine"])
                finally:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_UN)

    def test_dashboard_html_contains_structured_live_progress_banner(self) -> None:
        html_src = rag_monitor_ui._build_dashboard_html()
        for token in (
            "live-grid",
            "Restant estime",
            "En cours",
            "Termines",
            "Reste a faire",
            "anciennes versions purgees",
            "btn-force-ollama-selection",
            "Forcer Ollama (selection)",
            "WAS_INDEXING_ACTIVE",
        ):
            self.assertIn(token, html_src)
        self.assertNotIn(chr(36), html_src)

    def test_parse_indexing_log_summary_counts_direct_modes_and_excludes_test_noise(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "rag_indexing.log"
            lines = [
                "[14:00:00] INFO: 🦙 Mode OLLAMA : qwen4:35b-a3b-dflash2-nvfp4 sur http://127.0.0.1:11434 [think=False]",
                "[14:00:00] INFO: 📂 Préparation de 1 fichier(s) [DB: lightrag_dbot_db | Parallélisme: 1]",
                "[14:05:00] INFO: 🔗 Mode UNSLOTH/LOCAL : unsloth/Qwen4-35B-A3B-GGUF sur http://127.0.0.1:8888/v1",
                "[14:06:00] INFO: 💎 Moteur d'indexation actif : Gemini (gemini-4-hydrogen)",
                "[14:07:00] INFO: 🦙 Mode OLLAMA : gemma4:26b sur http://127.0.0.1:11434 [think=False]",
                "[14:07:00] INFO: 📂 Indexation de 1 fichier(s) [DB: db | Parallélisme: 1]",
                "[14:08:00] INFO: 🪙 Mode 1MIN.AI (stateless OpenAI-compat) : gpt-5.6-luna sur https://api.1min.ai/openai/v1",
            ]
            # Ajouter 13 modeles Gemini distincts pour verifier l'absence de troncature a 12
            for idx in range(13):
                lines.append(f"[15:{idx:02d}:00] INFO: 💎 Moteur d'indexation actif : Gemini (gemini-test-{idx})")
            log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

            summary = rag_quality_audit.parse_indexing_log_summary(log_path)
            eng = summary["engine_activations"]
            self.assertEqual(eng.get("Ollama (qwen4:35b-a3b-dflash2-nvfp4)"), 1)
            self.assertEqual(eng.get("Unsloth (unsloth/Qwen4-35B-A3B-GGUF)"), 1)
            self.assertEqual(eng.get("Gemini (gemini-4-hydrogen)"), 1)
            self.assertNotIn("Ollama (gemma4:26b)", eng)
            self.assertNotIn("1min.ai (gpt-5.6-luna)", eng)
            self.assertGreaterEqual(len(eng), 15)

    def test_detect_live_indexing_status_reports_purge_progress_and_planned_files(self) -> None:
        import time  # noqa: E402

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, db_path, log_path = _seed_synthetic_workspace(root)
            now_ts = time.time()
            log_path.write_text("[18:50:00] INFO: Purge [6/15] : RS06User Manual260713.pdf (doc-1)\n", encoding="utf-8")
            lock_file = db_path / ".indexing.lock"
            with lock_file.open("a+", encoding="utf-8") as fh:
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                try:
                    # 1. Purge enrichie avec purge_done/purge_total et planned_files
                    (db_path / ".indexing_progress.json").write_text(
                        json.dumps(
                            {
                                "phase": "purge",
                                "started_at": now_ts - 300.0,
                                "purge_started_at": now_ts - 250.0,
                                "total_files": 2,
                                "prepared_files": 2,
                                "done_files": 0,
                                "total_units": 5,
                                "done_units": 0,
                                "purge_done": 5,
                                "purge_total": 15,
                                "current_purge_label": "Manuels/RS06User Manual260713.pdf",
                                "planned_files": ["Manuels/RS06User Manual260713.pdf", "a/Doc2.md"],
                                "active_engine": "Ollama (qwen3.8:27b-mlx)",
                            }
                        ),
                        encoding="utf-8",
                    )
                    with patch.object(rag_quality_audit, "_detect_running_index_pids", return_value=[]):
                        live = rag_quality_audit.detect_live_indexing_status(db_path=db_path, log_path=log_path)
                    summary = live["live_summary"]
                    self.assertIsNotNone(summary)
                    self.assertGreater(summary["effective_pct"], 2.0)
                    self.assertLessEqual(summary["effective_pct"], 15.0)
                    self.assertEqual(len(summary["active_docs"]), 1)
                    self.assertEqual(summary["active_docs"][0]["stage"], "purge")
                    self.assertEqual(len(summary["pending_docs"]), 2)
                    self.assertTrue(summary["eta_label"].startswith("Purge :"))

                    # 2. Purge legacy sans planned_files ni purge_total -> Reste a faire non nul
                    (db_path / ".indexing_progress.json").write_text(
                        json.dumps(
                            {
                                "phase": "purge",
                                "started_at": now_ts - 120.0,
                                "total_files": 10,
                                "prepared_files": 10,
                                "done_files": 0,
                                "total_units": 26,
                                "done_units": 0,
                                "active_engine": "Ollama (qwen3.8:27b-mlx)",
                            }
                        ),
                        encoding="utf-8",
                    )
                    with patch.object(rag_quality_audit, "_detect_running_index_pids", return_value=[]):
                        legacy = rag_quality_audit.detect_live_indexing_status(db_path=db_path, log_path=log_path)
                    self.assertEqual(legacy["live_summary"]["pending_future_batches"], 10)
                finally:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_UN)

    def test_detect_live_indexing_status_weights_pdf_vs_markdown_sections_fairly(self) -> None:
        import time  # noqa: E402

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, db_path, log_path = _seed_synthetic_workspace(root)
            now_ts = time.time()
            started_ts = now_ts - 7100.0
            work_start = now_ts - 6090.0
            (db_path / "kv_store_doc_status.json").write_text(
                json.dumps(
                    {
                        "doc-svg1": {
                            "status": "processed",
                            "file_path": "svg1.svg",
                            "chunks_count": 2,
                            "metadata": {"process_start_time": work_start, "process_end_time": work_start + 379.0},
                        },
                        "doc-svg2": {
                            "status": "processed",
                            "file_path": "svg2.svg",
                            "chunks_count": 1,
                            "metadata": {"process_start_time": work_start, "process_end_time": work_start + 190.0},
                        },
                        "doc-pdf1": {
                            "status": "processing",
                            "file_path": "RS00CANFDUser Manual260529.pdf",
                            "chunks_count": 88,
                            "metadata": {"process_start_time": work_start},
                        },
                        "doc-pdf2": {
                            "status": "processing",
                            "file_path": "RS06User Manual260713.pdf",
                            "chunks_count": 131,
                            "metadata": {"process_start_time": work_start},
                        },
                        "doc-pdf3": {
                            "status": "processing",
                            "file_path": "RS10PCANFDUser Manual261016.pdf",
                            "chunks_count": 87,
                            "metadata": {"process_start_time": work_start + 569.0},
                        },
                    }
                ),
                encoding="utf-8",
            )
            log_path.write_text(
                "\n".join(
                    [
                        "[20:36:04] INFO: Chunk 51 of 88 extracted 6 Ent + 5 Rel doc-pdf1-chunk-050",
                        "[20:37:04] INFO: Chunk 51 of 131 extracted 9 Ent + 8 Rel doc-pdf2-chunk-050",
                        "[20:38:00] INFO: Chunk 48 of 87 extracted 24 Ent + 26 Rel doc-pdf3-chunk-047",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            lock_file = db_path / ".indexing.lock"
            with lock_file.open("a+", encoding="utf-8") as fh:
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                try:
                    # Cas 1 : format legacy sans current_batch_items / remaining_future_est_chunks
                    (db_path / ".indexing_progress.json").write_text(
                        json.dumps(
                            {
                                "phase": "insert",
                                "started_at": started_ts,
                                "total_files": 10,
                                "prepared_files": 10,
                                "done_files": 0,
                                "total_units": 26,
                                "done_units": 0,
                                "current_batch_index": 1,
                                "total_batches": 5,
                                "current_batch_gleaning": 1,
                                "current_batch_files": [
                                    "Manuels/CANFD/RS00CANFDUser Manual260529.pdf",
                                    "Manuels/RS06User Manual260713.pdf",
                                    "a/svg1.svg",
                                    "b/svg2.svg",
                                    "Manuels/CANFD/RS10PCANFDUser Manual261016.pdf",
                                    "c/AUDIT_Supports_Mobiles_C500_QIDI_Plus4.md",
                                    "c/AUDIT_Supports_Mobiles_C500_QIDI_Plus4.md",
                                    "c/AUDIT_Supports_Mobiles_C500_QIDI_Plus4.md",
                                ],
                                "active_engine": "Ollama (qwen3.8:27b-mlx)",
                            }
                        ),
                        encoding="utf-8",
                    )
                    with patch.object(rag_quality_audit, "_detect_running_index_pids", return_value=[]):
                        live = rag_quality_audit.detect_live_indexing_status(db_path=db_path, log_path=log_path)
                    summary = live["live_summary"]
                    self.assertGreaterEqual(summary["effective_pct"], 35.0)
                    self.assertLessEqual(summary["effective_pct"], 55.0)
                    self.assertGreater(summary["eta_s"], 5000.0)
                    self.assertLess(summary["eta_s"], 10500.0)

                    # Cas 2 : format enrichi avec current_batch_items et remaining_future_est_chunks
                    (db_path / ".indexing_progress.json").write_text(
                        json.dumps(
                            {
                                "phase": "insert",
                                "started_at": started_ts,
                                "total_files": 10,
                                "prepared_files": 10,
                                "done_files": 0,
                                "total_units": 26,
                                "done_units": 0,
                                "current_batch_index": 1,
                                "total_batches": 5,
                                "current_batch_gleaning": 1,
                                "total_est_chunks": 350,
                                "done_est_chunks": 0,
                                "remaining_future_est_chunks": 32,
                                "current_batch_files": [
                                    "Manuels/CANFD/RS00CANFDUser Manual260529.pdf",
                                    "Manuels/RS06User Manual260713.pdf",
                                    "a/svg1.svg",
                                    "b/svg2.svg",
                                    "Manuels/CANFD/RS10PCANFDUser Manual261016.pdf",
                                    "c/AUDIT_Supports_Mobiles_C500_QIDI_Plus4.md",
                                    "c/AUDIT_Supports_Mobiles_C500_QIDI_Plus4.md",
                                    "c/AUDIT_Supports_Mobiles_C500_QIDI_Plus4.md",
                                ],
                                "current_batch_items": [
                                    {"doc_id": "doc-pdf1", "rel_path": "Manuels/CANFD/RS00CANFDUser Manual260529.pdf", "source_key": "RS00CANFDUser Manual260529.pdf", "is_section": False, "est_chunks": 88},
                                    {"doc_id": "doc-pdf2", "rel_path": "Manuels/RS06User Manual260713.pdf", "source_key": "RS06User Manual260713.pdf", "is_section": False, "est_chunks": 131},
                                    {"doc_id": "doc-svg1", "rel_path": "a/svg1.svg", "source_key": "svg1.svg", "is_section": False, "est_chunks": 2},
                                    {"doc_id": "doc-svg2", "rel_path": "b/svg2.svg", "source_key": "svg2.svg", "is_section": False, "est_chunks": 1},
                                    {"doc_id": "doc-pdf3", "rel_path": "Manuels/CANFD/RS10PCANFDUser Manual261016.pdf", "source_key": "RS10PCANFDUser Manual261016.pdf", "is_section": False, "est_chunks": 87},
                                    {"doc_id": "doc-sec1", "rel_path": "c/AUDIT_Supports_Mobiles_C500_QIDI_Plus4.md", "source_key": "c/AUDIT_Supports_Mobiles_C500_QIDI_Plus4.md#s1", "is_section": True, "est_chunks": 2},
                                    {"doc_id": "doc-sec2", "rel_path": "c/AUDIT_Supports_Mobiles_C500_QIDI_Plus4.md", "source_key": "c/AUDIT_Supports_Mobiles_C500_QIDI_Plus4.md#s2", "is_section": True, "est_chunks": 2},
                                    {"doc_id": "doc-sec3", "rel_path": "c/AUDIT_Supports_Mobiles_C500_QIDI_Plus4.md", "source_key": "c/AUDIT_Supports_Mobiles_C500_QIDI_Plus4.md#s3", "is_section": True, "est_chunks": 2},
                                ],
                                "active_engine": "Ollama (qwen3.8:27b-mlx)",
                            }
                        ),
                        encoding="utf-8",
                    )
                    with patch.object(rag_quality_audit, "_detect_running_index_pids", return_value=[]):
                        live2 = rag_quality_audit.detect_live_indexing_status(db_path=db_path, log_path=log_path)
                    sum2 = live2["live_summary"]
                    self.assertGreaterEqual(sum2["effective_pct"], 35.0)
                    self.assertLessEqual(sum2["effective_pct"], 55.0)
                    self.assertGreater(sum2["total_chunks_run_est"], 320)
                finally:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_UN)

    def test_detect_live_indexing_status_uses_batch_clock_for_multi_batch_eta(self) -> None:
        import time  # noqa: E402

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, db_path, log_path = _seed_synthetic_workspace(root)
            now_ts = time.time()
            run_started = now_ts - 5467.0
            batch_started = now_ts - 900.0
            (db_path / "kv_store_doc_status.json").write_text(
                json.dumps(
                    {
                        "doc-b3-1": {
                            "status": "processed",
                            "file_path": "Sec1.md",
                            "chunks_count": 7,
                            "metadata": {"process_start_time": batch_started, "process_end_time": batch_started + 400.0},
                        },
                        "doc-b3-2": {
                            "status": "processing",
                            "file_path": "Sec2.md",
                            "chunks_count": 5,
                            "metadata": {"process_start_time": batch_started + 400.0},
                        },
                    }
                ),
                encoding="utf-8",
            )
            log_path.write_text(
                "[17:34:52] INFO: Chunk 4 of 5 extracted 10 Ent + 12 Rel doc-b3-2-chunk-003\n",
                encoding="utf-8",
            )
            (db_path / ".indexing_progress.json").write_text(
                json.dumps(
                    {
                        "phase": "insert",
                        "started_at": run_started,
                        "updated_at": batch_started,
                        "total_files": 21,
                        "prepared_files": 21,
                        "done_files": 4,
                        "total_units": 39,
                        "done_units": 16,
                        "current_batch_index": 3,
                        "total_batches": 5,
                        "current_batch_gleaning": 1,
                        "total_est_chunks": 87,
                        "done_est_chunks": 36,
                        "batch_est_chunks": 11,
                        "remaining_future_est_chunks": 40,
                        "current_batch_files": ["a/Sec1.md", "b/Sec2.md"],
                        "current_batch_items": [
                            {"doc_id": "doc-b3-1", "rel_path": "a/Sec1.md", "source_key": "s1", "is_section": True, "est_chunks": 7},
                            {"doc_id": "doc-b3-2", "rel_path": "b/Sec2.md", "source_key": "s2", "is_section": True, "est_chunks": 4},
                        ],
                        "active_engine": "Ollama (qwen4:35b-a3b-dflash2-nvfp4)",
                    }
                ),
                encoding="utf-8",
            )
            lock_file = db_path / ".indexing.lock"
            with lock_file.open("a+", encoding="utf-8") as fh:
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                try:
                    with patch.object(rag_quality_audit, "_detect_running_index_pids", return_value=[]):
                        live = rag_quality_audit.detect_live_indexing_status(db_path=db_path, log_path=log_path)
                    summary = live["live_summary"]
                    # Lot 3 a fait 11 chunks en ~900s => ~81.8 s/chunk (et NON 5467/11 = 497 s/chunk)
                    self.assertLess(summary["avg_chunk_s"], 120.0)
                    self.assertGreater(summary["avg_chunk_s"], 50.0)
                    self.assertLess(summary["eta_s"], 5000.0)
                finally:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_UN)

    def test_audit_cad_doc_drift_detects_version_mass_bom_and_svg_drift(self) -> None:
        import os  # noqa: E402
        import time  # noqa: E402

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs_root, db_path, log_path = _seed_synthetic_workspace(root)
            tb_dir = docs_root / "01_Mecanique_et_Chassis" / "Torse_et_Bassin"
            audits_dir = tb_dir / "Audits"
            media_dir = tb_dir / "media"
            gestion_dir = docs_root / "05_Gestion_Projet"
            audits_dir.mkdir(parents=True, exist_ok=True)
            media_dir.mkdir(parents=True, exist_ok=True)
            gestion_dir.mkdir(parents=True, exist_ok=True)

            # SVG plus ancien que le JSON CAO
            old_svg = media_dir / "plan_waist.svg"
            old_svg.write_text("<svg></svg>", encoding="utf-8")
            old_ts = time.time() - 7200
            os.utime(old_svg, (old_ts, old_ts))

            cad_json = {
                "metadata": {"document_name": "Torse-123 v49", "timestamp": "2026-11-20T22:37:03"},
                "assembly_summary": {
                    "total_mass_g": 18390.33,
                    "center_of_mass_mm": [61.1, 8.0, 1128.3],
                    "physical_components_bounding_box_mm": {"size": [242.97, 487.06, 832.95]},
                },
                "components": [
                    {
                        "instance_name": "Waist_Plate_7075:1",
                        "component_name": "Waist_Plate_7075",
                        "is_container": False,
                        "mass_g": 437.09,
                    }
                ],
                "hardware_bom": {
                    "91292A118": {"component_name": "Vis M4x16", "description": "CHC M4x16", "quantity": 2},
                    "91585A374": {"component_name": "Goupille 3x14", "description": "ISO 8734", "quantity": 4},
                },
            }
            (audits_dir / "AUDIT_METROLOGIQUE_Torse_et_Bassin.json").write_text(
                json.dumps(cad_json), encoding="utf-8"
            )

            # Doc aligne
            (tb_dir / "SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md").write_text(
                "# Synthese\nSource: `Torse-123 v49`\nMasse totale : 18390.33 g (18.39 kg)\nWaist_Plate_7075 : 437.09 g\n",
                encoding="utf-8",
            )
            # Doc en derive (v42, ancienne masse Waist_Plate_7075, sans 91585A374)
            (tb_dir / "FINAL_BOM_Torse_et_Waist_D-Bot.md").write_text(
                "# BOM\nSource: `Torse-123 v42`\nTOTAL HAUT DU CORPS : 18 316,38 g\nWaist_Plate_7075 : 433,53 g\nVis : 91292A118\n",
                encoding="utf-8",
            )
            (gestion_dir / "FINAL_Liste_Achats_BOM.md").write_text(
                "# BOM Globale\n91292A118\n91585A374\n",
                encoding="utf-8",
            )

            drift = rag_quality_audit.audit_cad_doc_drift(
                docs_root=docs_root, exports_root=root / "missing_exports"
            )
            self.assertTrue(drift["available"])
            self.assertEqual(drift["status"], "critical")
            by_doc = {d["rel_path"]: d for d in drift["doc_checks"]}
            self.assertEqual(
                by_doc["01_Mecanique_et_Chassis/Torse_et_Bassin/SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md"]["status"],
                "aligned",
            )
            bom_chk = by_doc["01_Mecanique_et_Chassis/Torse_et_Bassin/FINAL_BOM_Torse_et_Waist_D-Bot.md"]
            self.assertEqual(bom_chk["status"], "drift")
            issue_codes = {i["code"] for i in bom_chk["issues"]}
            self.assertIn("CAD_VERSION_DRIFT", issue_codes)
            self.assertIn("PART_MASS_DRIFT", issue_codes)
            missing_refs = [x["ref"] for x in drift["bom_check"]["missing_in_local_bom"]]
            self.assertEqual(missing_refs, ["91585A374"])
            self.assertEqual(drift["svg_freshness"]["svgs_older_than_cad_count"], 1)

            # Verification via run_full_audit et FastAPI /api/cad-drift
            app = rag_monitor_ui.create_app(db_path=db_path, docs_root=docs_root, log_path=log_path)
            client = TestClient(app)
            with patch.object(rag_quality_audit, "_detect_running_index_pids", return_value=[]):
                resp = client.get("/api/cad-drift")
                self.assertEqual(resp.status_code, 200)
                self.assertEqual(resp.json()["cad_summary"]["document_name"], "Torse-123 v49")
                audit_resp = client.get("/api/audit").json()
                self.assertGreaterEqual(audit_resp["summary"]["cad_drift_alerts_count"], 3)

    def test_bitemporal_hierarchy_and_check_integrity_query_builder(self) -> None:
        import os  # noqa: E402
        import time  # noqa: E402
        import check_integrity  # noqa: E402

        with tempfile.TemporaryDirectory() as tmp:
            docs_root = Path(tmp) / "docs"
            mod_dir = docs_root / "01_Mecanique_et_Chassis" / "Torse_et_Bassin"
            mod_dir.mkdir(parents=True, exist_ok=True)

            old_study = mod_dir / "STUDY_Old_Hypothese.md"
            final_doc = mod_dir / "FINAL_Module.md"
            new_study = mod_dir / "STUDY_New_FEA.md"

            old_study.write_text("# Old\n", encoding="utf-8")
            final_doc.write_text("# Final\n", encoding="utf-8")
            new_study.write_text("# New\n", encoding="utf-8")

            now = time.time()
            os.utime(old_study, (now - 86400 * 10, now - 86400 * 10))
            os.utime(final_doc, (now - 86400 * 3, now - 86400 * 3))
            os.utime(new_study, (now, now))

            bt = rag_quality_audit.compute_bitemporal_doc_hierarchy(docs_root)
            self.assertEqual(bt["level1_count"], 1)
            self.assertEqual(bt["level2_study_count"], 2)
            self.assertEqual(bt["level2_superseded_count"], 1)
            self.assertEqual(bt["pending_consolidations_count"], 1)
            self.assertEqual(
                bt["pending_consolidations"][0]["study_rel_path"],
                "01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_New_FEA.md",
            )
            self.assertEqual(
                bt["superseded_studies"][0]["study_rel_path"],
                "01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Old_Hypothese.md",
            )

            eff_q = check_integrity.build_bitemporal_audit_query(
                check_integrity.AUDITS["1. Squelette (Masse & Moteurs)"], bt
            )
            self.assertIn("Cas 1", eff_q)
            self.assertIn("Cas 2", eff_q)
            self.assertIn("Cas 3", eff_q)
            self.assertIn("STUDY_New_FEA.md", eff_q)
            self.assertIn("FINAL_Module.md", eff_q)

    def test_action_legend_code_calibration_and_auto_heal_endpoints(self) -> None:
        import fcntl  # noqa: E402
        from fastapi.testclient import TestClient  # noqa: E402

        # 1. Classification action_kind & protection contre faux --files sur derives CAO/LaTeX
        kind_cad, adv_cad = rag_quality_audit.classify_doc_action(
            ["CAD_VERSION_DRIFT", "PART_MASS_DRIFT"],
            "critical",
            "DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md",
        )
        self.assertEqual(kind_cad, "manual_cad")
        self.assertNotIn("--files", adv_cad)
        self.assertIn("Parite CAO", adv_cad)

        kind_ltx, adv_ltx = rag_quality_audit.classify_doc_action(
            ["DOLLAR_OR_LATEX_ARTIFACT"], "critical", "FINAL_Bras.md"
        )
        self.assertEqual(kind_ltx, "manual_latex")
        self.assertNotIn("--files", adv_ltx)

        kind_upd, _ = rag_quality_audit.classify_doc_action(["NOT_INDEXED"], "standard", "notes.md")
        self.assertEqual(kind_upd, "auto_update")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs_root, db_path, log_path = _seed_synthetic_workspace(root)

            # Ajoute un script Python sain (ne doit PAS etre penalise pour LOW_METRIC_RETENTION / densite)
            sim_py = docs_root / "01_Mecanique_et_Chassis" / "simulate_arm.py"
            sim_py.parent.mkdir(parents=True, exist_ok=True)
            sim_py.write_text("def step(dt=0.01):\n    pos = 12.5\n    return pos * 2.0\n", encoding="utf-8")

            # Ajoute un script Python avec extraction syntaxiquement cassee (doit rester alerte)
            brk_py = docs_root / "Code" / "dbot" / "broken_driver.py"
            brk_py.parent.mkdir(parents=True, exist_ok=True)
            brk_py.write_text("class Driver:\n    baudrate = 5000000\n", encoding="utf-8")

            # Ajoute un doc critique LEGACY_1200_100 et un doc Markdown BROKEN_DELIMITERS
            leg_doc = docs_root / "FINAL_Legacy_Joints.md"
            leg_doc.write_text("# Articulations\nRoulement RB8016 et vis 91292A118.", encoding="utf-8")

            # Ajoute AUDIT_METROLOGIQUE + doc CAO en derive pour tester action_kind == manual_cad en audit complet
            tb_dir = docs_root / "01_Mecanique_et_Chassis" / "Torse_et_Bassin"
            audit_dir = tb_dir / "Audits"
            audit_dir.mkdir(parents=True, exist_ok=True)
            (audit_dir / "AUDIT_METROLOGIQUE_Torse_et_Bassin.json").write_text(
                json.dumps(
                    {
                        "metadata": {"document_name": "Torse-123 v52", "timestamp": "2026-11-28T10:00:00"},
                        "assembly_summary": {
                            "total_mass_g": 18390.33,
                            "center_of_mass_mm": [61.1, 8.0, 1128.3],
                            "physical_components_bounding_box_mm": {"size": [242.97, 487.06, 832.95]},
                        },
                        "components": [
                            {
                                "instance_name": "Waist_Plate_7075:1",
                                "component_name": "Waist_Plate_7075",
                                "is_container": False,
                                "mass_g": 437.09,
                            }
                        ],
                        "hardware_bom": {
                            "91292A118": {"component_name": "Vis M4x16", "description": "CHC M4x16", "quantity": 4},
                        },
                    }
                ),
                encoding="utf-8",
            )
            bom_doc = tb_dir / "FINAL_BOM_Torse_et_Waist_D-Bot.md"
            bom_doc.write_text(
                "# BOM Torse\nSource `Torse-123 v42`\nWaist_Plate_7075 : 433.53 g\n91292A118\n",
                encoding="utf-8",
            )

            # Enregistre sim_py, brk_py, leg_doc et bom_doc dans les stores LightRAG
            ds = json.loads((db_path / "kv_store_doc_status.json").read_text(encoding="utf-8"))
            fd = json.loads((db_path / "kv_store_full_docs.json").read_text(encoding="utf-8"))
            fe = json.loads((db_path / "kv_store_full_entities.json").read_text(encoding="utf-8"))
            fr = json.loads((db_path / "kv_store_full_relations.json").read_text(encoding="utf-8"))
            tc = json.loads((db_path / "kv_store_text_chunks.json").read_text(encoding="utf-8"))
            cache = json.loads((db_path / "kv_store_llm_response_cache.json").read_text(encoding="utf-8"))
            idx = json.loads((db_path / "indexed_files.json").read_text(encoding="utf-8"))
            vdb_c = json.loads((db_path / "vdb_chunks.json").read_text(encoding="utf-8"))

            extra_specs = [
                (
                    "doc-py-ok",
                    "01_Mecanique_et_Chassis/simulate_arm.py",
                    sim_py,
                    "size=1600, overlap=150",
                    "entity<|#|>step<|#|>Function<|#|>Simulation step\n<|COMPLETE|>",
                    ["step"],
                    0,
                ),
                (
                    "doc-py-brk",
                    "Code/dbot/broken_driver.py",
                    brk_py,
                    "size=1600, overlap=150",
                    "entity<|#||>Driver<|#|>Class\n",
                    ["Driver"],
                    0,
                ),
                (
                    "doc-leg-1",
                    "FINAL_Legacy_Joints.md",
                    leg_doc,
                    "size=1200, overlap=100",
                    "entity<|#|>RB8016<|#|>Bearing<|#|>Roulement RB8016 91292A118\n<|COMPLETE|>",
                    ["RB8016", "91292A118"],
                    1,
                ),
                (
                    "doc-cad-1",
                    "01_Mecanique_et_Chassis/Torse_et_Bassin/FINAL_BOM_Torse_et_Waist_D-Bot.md",
                    bom_doc,
                    "size=1600, overlap=150",
                    "entity<|#|>Waist_Plate_7075<|#|>Part<|#|>433.53 g 91292A118\n<|COMPLETE|>",
                    ["Waist_Plate_7075", "91292A118"],
                    1,
                ),
            ]
            vdb_rows = list(vdb_c["data"])
            for did, rel, path_obj, chunk_opts, ret_str, ent_list, rel_cnt in extra_specs:
                cid = did + "-chunk-000"
                ckey = "k_" + did
                txt = path_obj.read_text(encoding="utf-8")
                ds[did] = {
                    "status": "processed",
                    "file_path": rel,
                    "chunks_list": [cid],
                    "metadata": {"chunk_opts": chunk_opts},
                }
                fd[did] = {"content": f"---\nFichier: {rel}\n---\n{txt}"}
                fe[did] = {"entity_names": ent_list, "count": len(ent_list)}
                fr[did] = {"relation_pairs": [["A", "B"]] if rel_cnt else [], "count": rel_cnt}
                tc[cid] = {
                    "tokens": 120,
                    "content": txt,
                    "file_path": rel,
                    "full_doc_id": did,
                    "llm_cache_list": [ckey],
                }
                cache[ckey] = {"cache_type": "extract", "chunk_id": cid, "return": ret_str}
                idx[str(path_obj.resolve())] = {"mtime": path_obj.stat().st_mtime + 10, "doc_id": did}
                vdb_rows.append({"__id__": cid, "full_doc_id": did, "file_path": rel})

            (db_path / "kv_store_doc_status.json").write_text(json.dumps(ds), encoding="utf-8")
            (db_path / "kv_store_full_docs.json").write_text(json.dumps(fd), encoding="utf-8")
            (db_path / "kv_store_full_entities.json").write_text(json.dumps(fe), encoding="utf-8")
            (db_path / "kv_store_full_relations.json").write_text(json.dumps(fr), encoding="utf-8")
            (db_path / "kv_store_text_chunks.json").write_text(json.dumps(tc), encoding="utf-8")
            (db_path / "kv_store_llm_response_cache.json").write_text(json.dumps(cache), encoding="utf-8")
            (db_path / "indexed_files.json").write_text(json.dumps(idx), encoding="utf-8")
            (db_path / "vdb_chunks.json").write_text(json.dumps(_make_vdb_payload(vdb_rows)), encoding="utf-8")

            app = rag_monitor_ui.create_app(db_path=db_path, docs_root=docs_root, log_path=log_path)
            client = TestClient(app)

            with patch.object(rag_quality_audit, "_detect_running_index_pids", return_value=[]):
                html_txt = client.get("/").text
                for marker in (
                    'id="btn-auto-heal"',
                    'id="btn-auto-heal-tab"',
                    'id="re-incremental"',
                    'id="action-legend-panel"',
                    'id="f-action"',
                ):
                    self.assertIn(marker, html_txt)

                audit_json = client.get("/api/audit", params={"refresh": True}).json()
                self.assertGreaterEqual(len(audit_json.get("action_legend") or []), 6)
                action_counts = (audit_json.get("summary") or {}).get("action_counts") or {}
                self.assertGreaterEqual(action_counts.get("manual_cad", 0), 1)
                self.assertGreaterEqual(action_counts.get("auto_update", 0), 1)

                by_rel = {d["rel_path"]: d for d in audit_json["documents"]}
                py_ok = by_rel["01_Mecanique_et_Chassis/simulate_arm.py"]
                self.assertEqual(py_ok["health_status"], "healthy")
                self.assertNotIn("LOW_METRIC_RETENTION", py_ok["reasons"])
                self.assertNotIn("LOW_ENT_DENSITY", py_ok["reasons"])
                self.assertNotIn("LOW_REL_DENSITY", py_ok["reasons"])

                py_brk = by_rel["Code/dbot/broken_driver.py"]
                self.assertIn("BROKEN_DELIMITERS", py_brk["reasons"])
                self.assertEqual(py_brk["action_kind"], "semi_auto_reindex")

                cad_entry = by_rel["01_Mecanique_et_Chassis/Torse_et_Bassin/FINAL_BOM_Torse_et_Waist_D-Bot.md"]
                self.assertEqual(cad_entry["action_kind"], "manual_cad")
                self.assertNotIn("--files", cad_entry["recommended_action"])

                class _FakeProc:
                    def __init__(self, pid: int = 51515) -> None:
                        self.pid = pid

                with patch.object(rag_monitor_ui.subprocess, "Popen", return_value=_FakeProc()) as popen_mock:
                    # /api/actions/reindex incremental True -> --incremental-sections
                    r_inc = client.post(
                        "/api/actions/reindex",
                        json={"rel_paths": ["FINAL_Torse.md"]},
                    )
                    self.assertEqual(r_inc.status_code, 202)
                    self.assertTrue(r_inc.json()["incremental"])
                    self.assertIn("--incremental-sections", popen_mock.call_args[0][0])

                    # /api/actions/reindex incremental False -> pas de --incremental-sections
                    r_full = client.post(
                        "/api/actions/reindex",
                        json={"rel_paths": ["FINAL_Torse.md"], "incremental": False},
                    )
                    self.assertEqual(r_full.status_code, 202)
                    self.assertFalse(r_full.json()["incremental"])
                    self.assertNotIn("--incremental-sections", popen_mock.call_args[0][0])

                    # /api/actions/auto-heal mode=incremental
                    r_heal_inc = client.post("/api/actions/auto-heal", json={"mode": "incremental"})
                    self.assertEqual(r_heal_inc.status_code, 202)
                    cmd_inc = popen_mock.call_args[0][0]
                    self.assertIn("--update", cmd_inc)
                    self.assertIn("--with-hygiene", cmd_inc)
                    self.assertIn("--mirror-backup", cmd_inc)

                    # /api/actions/auto-heal mode=legacy_critical -> cible FINAL_Legacy_Joints.md
                    r_heal_leg = client.post(
                        "/api/actions/auto-heal",
                        json={"mode": "legacy_critical", "provider": "ollama", "mirror_backup": False},
                    )
                    self.assertEqual(r_heal_leg.status_code, 202)
                    cmd_leg = popen_mock.call_args[0][0]
                    self.assertIn("--files", cmd_leg)
                    self.assertIn("FINAL_Legacy_Joints.md", cmd_leg)
                    self.assertNotIn("--incremental-sections", cmd_leg)

                    # /api/actions/auto-heal mode=fix_syntax -> force ollama + --no-cache sur broken_driver.py
                    r_heal_syn = client.post(
                        "/api/actions/auto-heal",
                        json={"mode": "fix_syntax", "provider": "auto", "mirror_backup": False},
                    )
                    self.assertEqual(r_heal_syn.status_code, 202)
                    cmd_syn = popen_mock.call_args[0][0]
                    self.assertEqual(r_heal_syn.json()["provider"], "ollama")
                    self.assertIn("--no-cache", cmd_syn)
                    self.assertIn("Code/dbot/broken_driver.py", cmd_syn)

                # Verrou actif -> HTTP 409 sur /api/actions/auto-heal
                lock_file = db_path / ".indexing.lock"
                with lock_file.open("a+", encoding="utf-8") as fh:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    try:
                        locked = client.post("/api/actions/auto-heal", json={"mode": "incremental"})
                        self.assertEqual(locked.status_code, 409)
                    finally:
                        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)

                # Cas noop (aucun document en chunking LEGACY_1200_100)
                ds_clean = json.loads((db_path / "kv_store_doc_status.json").read_text(encoding="utf-8"))
                for did in ("doc-leg-1", "doc-bad-2"):
                    if did in ds_clean:
                        ds_clean[did]["metadata"]["chunk_opts"] = "size=1600, split_only=False, overlap=150"
                (db_path / "kv_store_doc_status.json").write_text(json.dumps(ds_clean), encoding="utf-8")
                with patch.object(rag_monitor_ui.subprocess, "Popen", return_value=_FakeProc()):
                    r_noop = client.post("/api/actions/auto-heal", json={"mode": "legacy_critical"})
                self.assertEqual(r_noop.status_code, 200)
                self.assertEqual(r_noop.json()["status"], "noop")

    def test_antigravity_dispatch_prompt_api_and_endpoint(self) -> None:
        import os
        import rag_studio_service  # noqa: E402

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs_root, db_path, log_path = _seed_synthetic_workspace(root)
            bom_rel = "05_Gestion_Projet/FINAL_Liste_Achats_BOM.md"
            bom_file = docs_root / bom_rel
            bom_file.parent.mkdir(parents=True, exist_ok=True)
            bom_file.write_text("# BOM\n- 91292A118\n", encoding="utf-8")

            torse_rel = "01_Mecanique_et_Chassis/Torse_et_Bassin/FINAL_BOM_Torse_et_Waist_D-Bot.md"
            torse_file = docs_root / torse_rel
            torse_file.parent.mkdir(parents=True, exist_ok=True)
            torse_file.write_text("# BOM Torse v42\nFormule $x=1$\n", encoding="utf-8")

            fake_report = {
                "documents": [
                    {
                        "rel_path": torse_rel,
                        "action_kind": "manual_cad",
                        "reasons": ["CAD_VERSION_DRIFT", "PART_MASS_DRIFT"],
                    },
                    {
                        "rel_path": bom_rel,
                        "action_kind": "manual_cad",
                        "reasons": ["CAD_BOM_MISSING_REF"],
                    },
                ],
                "cad_drift": {
                    "available": True,
                    "cad_json_rel": "01_Mecanique_et_Chassis/Torse_et_Bassin/Audits/AUDIT_METROLOGIQUE_Torse_et_Bassin.json",
                    "cad_summary": {
                        "document_name": "Torse-123 v54_assainissement v3",
                        "total_mass_g": 16338.24,
                        "total_mass_kg": 16.34,
                    },
                    "alerts": [
                        {
                            "code": "CAD_VERSION_DRIFT",
                            "target_file": torse_rel,
                            "message": "Version CAO mentionnee Torse-123 v42 vs v54_assainissement v3",
                        },
                        {
                            "code": "CAD_BOM_MISSING_REF",
                            "target_file": bom_rel,
                            "message": "2 refs manquantes : 91585A374, 92125A128 (cout $10)",
                        },
                    ],
                    "bom_check": {
                        "local_bom_rel": torse_rel,
                        "global_bom_rel": bom_rel,
                        "missing_in_local_bom": [],
                        "missing_in_global_bom": [
                            {
                                "ref": "91585A374",
                                "quantity": 4,
                                "component_name": "Goupille ISO 8734",
                            }
                        ],
                    },
                    "bitemporal_hierarchy": {"pending_consolidations": []},
                },
            }

            # 1. Construction single et manual_all + zero dollar + rejet traversal
            res_single = rag_studio_service.build_antigravity_dispatch_prompt(
                report=fake_report,
                rel_paths=[bom_rel],
                scope="single",
                docs_root=docs_root,
            )
            self.assertEqual(res_single["targets"], [bom_rel])
            self.assertIn("91585A374", res_single["prompt"])
            self.assertNotIn("$", res_single["prompt"])

            res_all = rag_studio_service.build_antigravity_dispatch_prompt(
                report=fake_report,
                scope="manual_all",
                docs_root=docs_root,
            )
            self.assertEqual(set(res_all["targets"]), {torse_rel, bom_rel})
            self.assertIn("Torse-123 v54_assainissement v3", res_all["prompt"])
            self.assertNotIn("$", res_all["prompt"])

            with self.assertRaises(ValueError):
                rag_studio_service.build_antigravity_dispatch_prompt(
                    report=fake_report,
                    rel_paths=["../etc/passwd"],
                    scope="single",
                    docs_root=docs_root,
                )

            # 2. dispatch_to_antigravity sans variables -> repli presse-papiers
            with patch.dict(os.environ, {}, clear=True):
                d_no_env = rag_studio_service.dispatch_to_antigravity(
                    title="Test", prompt="Contenu", launch=True
                )
            self.assertFalse(d_no_env["dispatched"])
            self.assertEqual(d_no_env["mode"], "clipboard_fallback")

            # 3. Adresse non locale -> rejet SSRF propre sans appel reseau
            with patch.dict(
                os.environ,
                {"ANTIGRAVITY_LS_ADDRESS": "example.com:80", "ANTIGRAVITY_CSRF_TOKEN": "tok"},
                clear=True,
            ):
                with patch.object(rag_studio_service.http.client, "HTTPConnection") as conn_cls:
                    d_ssrf = rag_studio_service.dispatch_to_antigravity(
                        title="Test", prompt="Contenu", launch=True
                    )
            conn_cls.assert_not_called()
            self.assertFalse(d_ssrf["dispatched"])
            self.assertEqual(d_ssrf["mode"], "clipboard_fallback")

            # 4. API locale valide -> POST ConversationService/CreateConversation
            captured: dict = {}

            class _FakeResp:
                status = 200

                def read(self) -> bytes:
                    return json.dumps({"conversation": {"id": "conv-abc-123"}}).encode("utf-8")

            class _FakeConn:
                def __init__(self, host: str, port: int, timeout: float = 10.0) -> None:
                    captured["host"] = host
                    captured["port"] = port

                def request(self, method: str, path: str, body=None, headers=None) -> None:
                    captured["method"] = method
                    captured["path"] = path
                    captured["headers"] = dict(headers or {})
                    captured["body"] = json.loads(body.decode("utf-8"))

                def getresponse(self) -> _FakeResp:
                    return _FakeResp()

                def close(self) -> None:
                    captured["closed"] = True

            with patch.dict(
                os.environ,
                {
                    "ANTIGRAVITY_LS_ADDRESS": "127.0.0.1:43210",
                    "ANTIGRAVITY_CSRF_TOKEN": "tok-test",
                    "ANTIGRAVITY_PROJECT_ID": "proj-1",
                },
                clear=True,
            ):
                with patch.object(rag_studio_service.http.client, "HTTPConnection", _FakeConn):
                    d_ok = rag_studio_service.dispatch_to_antigravity(
                        title="Sync CAO", prompt="Ordre de mission", model="pro", launch=True
                    )
            self.assertTrue(d_ok["dispatched"])
            self.assertEqual(d_ok["mode"], "api_direct")
            self.assertEqual(d_ok["conversation_id"], "conv-abc-123")
            self.assertEqual(captured["host"], "127.0.0.1")
            self.assertEqual(captured["port"], 43210)
            self.assertEqual(captured["path"], "/product.v1.ConversationService/CreateConversation")
            self.assertEqual(captured["headers"]["x-antigravity-csrf-token"], "tok-test")
            self.assertEqual(captured["body"]["projectId"], "proj-1")

            # 5. Route FastAPI POST /api/antigravity/dispatch + bouton UI HTML
            with patch.object(rag_monitor_ui, "run_full_audit", return_value=fake_report):
                app = rag_monitor_ui.create_app(db_path=db_path, docs_root=docs_root, log_path=log_path)
                client = TestClient(app)

                r_html = client.get("/")
                self.assertEqual(r_html.status_code, 200)
                self.assertIn("sendToAntigravity", r_html.text)
                self.assertIn("Envoyer a Antigravity", r_html.text)

                with patch.dict(os.environ, {}, clear=True):
                    r_single = client.post(
                        "/api/antigravity/dispatch",
                        json={"scope": "single", "rel_paths": [bom_rel], "launch": False},
                    )
                    self.assertEqual(r_single.status_code, 200)
                    j_single = r_single.json()
                    self.assertEqual(j_single["mode"], "clipboard_fallback")
                    self.assertEqual(j_single["targets"], [bom_rel])
                    self.assertNotIn("$", j_single["prompt"])

                    r_all = client.post(
                        "/api/antigravity/dispatch",
                        json={"scope": "manual_all", "launch": False},
                    )
                    self.assertEqual(r_all.status_code, 200)
                    j_all = r_all.json()
                    self.assertEqual(set(j_all["targets"]), {torse_rel, bom_rel})

                r_bad = client.post(
                    "/api/antigravity/dispatch",
                    json={"scope": "single", "rel_paths": ["../secret.md"], "launch": False},
                )
                self.assertEqual(r_bad.status_code, 400)

    def test_cad_branch_version_matching_and_subsystem_mass_filter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cad_snap = {
                "document_name": "Torse-123 v54_assainissement v3",
                "cad_version_num": 54,
                "total_mass_g": 16338.24,
                "total_mass_kg": 16.34,
                "key_parts": [],
            }

            # 1. Branche exacte cad_source + cad_version + masse bras 12788 g -> aucun faux positif
            ok_doc = root / "STUDY_Ok.md"
            ok_doc.write_text(
                "---\n"
                "type: study\n"
                "title: Test Branche\n"
                "subsystem: Torse_et_Bassin\n"
                "status: active\n"
                "cad_source: Torse-123 v54_assainissement\n"
                "cad_version: v3\n"
                "updated: 2026-12-06\n"
                "---\n\n"
                "Masse totale certifiee d'un bras complet = 6 394 g, soit 12 788 g pour la paire.\n",
                encoding="utf-8",
            )
            res_ok = rag_quality_audit._check_doc_against_cad("STUDY_Ok.md", ok_doc, cad_snap)
            self.assertEqual(res_ok["status"], "aligned")
            self.assertEqual(res_ok["issues"], [])

            # 2. Version de branche inferieure (v2 vs v3) -> vraie derive signalee
            old_branch = root / "STUDY_OldBranch.md"
            old_branch.write_text(
                "---\n"
                "type: study\n"
                "title: Test Old Branche\n"
                "subsystem: Torse_et_Bassin\n"
                "status: active\n"
                "cad_source: Torse-123 v54_assainissement\n"
                "cad_version: v2\n"
                "updated: 2026-12-05\n"
                "---\n\n"
                "Masse totale Torse + Bassin = 16338.24 g.\n",
                encoding="utf-8",
            )
            res_old = rag_quality_audit._check_doc_against_cad("STUDY_OldBranch.md", old_branch, cad_snap)
            self.assertEqual(res_old["status"], "drift")
            self.assertEqual([i["code"] for i in res_old["issues"]], ["CAD_VERSION_DRIFT"])

            # 3. Format reel sur disque : cad_source: Torse-123 + cad_version: v54_assainissement v3 + ligne M_upper 20,27 kg
            import rag_okf  # noqa: E402

            disk_doc = root / "STUDY_DiskFmt.md"
            disk_doc.write_text(
                "---\n"
                "type: study\n"
                "title: Test Disk Format\n"
                "subsystem: Torse_et_Bassin\n"
                "status: active\n"
                "cad_source: Torse-123\n"
                "cad_version: v54_assainissement v3\n"
                "updated: 2026-12-06\n"
                "---\n\n"
                "| **SOUS-TOTAL HAUT DU CORPS (`M_upper` sur Waist Yaw)** | **14 RobStride + 16 Feetech + Torse + Bras + Tete + Batteries** | **`20,27 kg`** |\n"
                "| **MASSE TOTALE ROBOT D-BOT V1.0 (1-DoF Waist Yaw)** | **27 RobStride (`22,32 kg`) + 16 Feetech (`0,96 kg`) + Structure/Energie (`16,75 kg`)** | **`40,03 kg`** |\n",
                encoding="utf-8",
            )
            fm_disk = rag_okf.parse_okf_frontmatter(disk_doc)
            self.assertEqual(fm_disk["cad_version"], "v54")
            self.assertEqual(fm_disk["cad_version_num"], 54)
            res_disk = rag_quality_audit._check_doc_against_cad("STUDY_DiskFmt.md", disk_doc, cad_snap)
            self.assertEqual(res_disk["status"], "aligned")
            self.assertEqual(res_disk["issues"], [])

            disk_old = root / "STUDY_DiskOld.md"
            disk_old.write_text(
                "---\n"
                "type: study\n"
                "title: Test Disk Old Branch\n"
                "subsystem: Torse_et_Bassin\n"
                "status: active\n"
                "cad_source: Torse-123\n"
                "cad_version: v54_assainissement v2\n"
                "updated: 2026-12-05\n"
                "---\n\n"
                "Masse totale Torse + Bassin = 16338.24 g.\n",
                encoding="utf-8",
            )
            res_disk_old = rag_quality_audit._check_doc_against_cad("STUDY_DiskOld.md", disk_old, cad_snap)
            self.assertEqual(res_disk_old["status"], "drift")
            self.assertEqual([i["code"] for i in res_disk_old["issues"]], ["CAD_VERSION_DRIFT"])

    def test_graphml_metric_retention_and_svg_priority_without_llm_cache(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs_root, db_path, log_path = _seed_synthetic_workspace(root)

            # Ajouter un document Markdown sain sans aucune entree cache LLM,
            # mais dont les valeurs chiffrees sont bien dans les descriptions GraphML.
            doc_nocache = docs_root / "FINAL_Actionneurs_RS04.md"
            doc_nocache.write_text(
                "# Actionneurs\n"
                "Le moteur RS-04 delivre 40 Nm nominal et 120 Nm crete, fixation 91292A118, 15.87 kg, Ø 80 mm.\n"
                + ("Details techniques mecaniques et couples RS-04. " * 20),
                encoding="utf-8",
            )
            # Ajouter un SVG citant une ancienne version CAO v42 face a v54
            torse_media = docs_root / "01_Mecanique_et_Chassis" / "Torse_et_Bassin" / "media"
            audits_dir = docs_root / "01_Mecanique_et_Chassis" / "Torse_et_Bassin" / "Audits"
            torse_media.mkdir(parents=True, exist_ok=True)
            audits_dir.mkdir(parents=True, exist_ok=True)
            (audits_dir / "AUDIT_METROLOGIQUE_Torse_et_Bassin.json").write_text(
                json.dumps(
                    {
                        "metadata": {"document_name": "Torse-123 v54", "timestamp": "2026-12-10T10:00:00"},
                        "assembly_summary": {"total_mass_g": 15870.0, "center_of_mass_mm": [0, 0, 0]},
                        "components": [],
                        "hardware_bom": {},
                    }
                ),
                encoding="utf-8",
            )
            svg_old = torse_media / "schema_waist_v42.svg"
            svg_old.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg"><text>Waist Torse-123 v42 80 mm</text></svg>',
                encoding="utf-8",
            )

            ds = json.loads((db_path / "kv_store_doc_status.json").read_text(encoding="utf-8"))
            fd = json.loads((db_path / "kv_store_full_docs.json").read_text(encoding="utf-8"))
            fe = json.loads((db_path / "kv_store_full_entities.json").read_text(encoding="utf-8"))
            fr = json.loads((db_path / "kv_store_full_relations.json").read_text(encoding="utf-8"))
            tc = json.loads((db_path / "kv_store_text_chunks.json").read_text(encoding="utf-8"))
            idx = json.loads((db_path / "indexed_files.json").read_text(encoding="utf-8"))
            vdb_c = json.loads((db_path / "vdb_chunks.json").read_text(encoding="utf-8"))
            vdb_rows = list(vdb_c["data"])

            for did, rel, p_obj, ents, rels in [
                (
                    "doc-nc-1",
                    "FINAL_Actionneurs_RS04.md",
                    doc_nocache,
                    ["RS-04", "91292A118"],
                    [["RS-04", "91292A118"]],
                ),
                (
                    "doc-svg-1",
                    "01_Mecanique_et_Chassis/Torse_et_Bassin/media/schema_waist_v42.svg",
                    svg_old,
                    ["Waist", "Torse-123"],
                    [["Waist", "Torse-123"]],
                ),
            ]:
                cid = did + "-chunk-0"
                txt = p_obj.read_text(encoding="utf-8")
                ds[did] = {
                    "status": "processed",
                    "file_path": rel,
                    "chunks_list": [cid],
                    "metadata": {"chunk_opts": "size=1600, overlap=150"},
                }
                fd[did] = {"content": txt}
                fe[did] = {"entity_names": ents, "count": len(ents)}
                fr[did] = {"relation_pairs": rels, "count": len(rels)}
                tc[cid] = {
                    "tokens": 180,
                    "content": txt,
                    "file_path": rel,
                    "full_doc_id": did,
                    "llm_cache_list": [],
                }
                idx[str(p_obj.resolve())] = {"mtime": p_obj.stat().st_mtime + 10, "doc_id": did}
                vdb_rows.append({"__id__": cid, "full_doc_id": did, "file_path": rel})

            (db_path / "kv_store_doc_status.json").write_text(json.dumps(ds), encoding="utf-8")
            (db_path / "kv_store_full_docs.json").write_text(json.dumps(fd), encoding="utf-8")
            (db_path / "kv_store_full_entities.json").write_text(json.dumps(fe), encoding="utf-8")
            (db_path / "kv_store_full_relations.json").write_text(json.dumps(fr), encoding="utf-8")
            (db_path / "kv_store_text_chunks.json").write_text(json.dumps(tc), encoding="utf-8")
            (db_path / "indexed_files.json").write_text(json.dumps(idx), encoding="utf-8")
            (db_path / "vdb_chunks.json").write_text(json.dumps(_make_vdb_payload(vdb_rows)), encoding="utf-8")

            g = nx.read_graphml(db_path / "graph_chunk_entity_relation.graphml")
            g.add_node(
                "RS-04",
                entity_type="Actuator",
                description="Actionneur 40 Nm nominal et 120 Nm crete sur 15.87 kg et 80 mm",
            )
            g.add_node("91292A118", entity_type="Hardware", description="Vis CHC M4x16")
            g.add_edge("RS-04", "91292A118", keywords="fixation", description="Visserie 91292A118")
            g.add_node("Waist", entity_type="Subsystem", description="Waist Torse-123 v42 80 mm")
            g.add_node("Torse-123", entity_type="Assembly", description="Assemblage v42")
            g.add_edge("Waist", "Torse-123", keywords="appartient", description="Sous-ensemble Waist 80 mm")
            nx.write_graphml(g, db_path / "graph_chunk_entity_relation.graphml")

            with patch.object(rag_quality_audit, "_detect_running_index_pids", return_value=[]):
                rep = rag_quality_audit.run_full_audit(
                    db_path=db_path, docs_root=docs_root, log_path=log_path
                )
            by_rel = {d["rel_path"]: d for d in rep["documents"]}
            nc = by_rel["FINAL_Actionneurs_RS04.md"]
            self.assertEqual(nc["health_status"], "healthy")
            self.assertNotIn("LOW_METRIC_RETENTION", nc["reasons"])
            self.assertNotIn("NO_CACHE_TRACE", nc["reasons"])
            self.assertGreaterEqual(float(nc["metric_retention"] or 0.0), 0.9)

            svg_doc = by_rel["01_Mecanique_et_Chassis/Torse_et_Bassin/media/schema_waist_v42.svg"]
            self.assertEqual(svg_doc["priority"], "svg")
            self.assertEqual(svg_doc["health_status"], "warning")
            self.assertIn("SVG_CAD_VERSION_DRIFT", svg_doc["reasons"])
            self.assertEqual(svg_doc["action_kind"], "manual_cad")

    def test_microchunk_and_dense_pass1_empty_gleaning_noise_filters(self) -> None:
        self.assertTrue(
            rag_quality_audit._is_benign_empty_microchunk_extract("## Motor specification", "<|COMPLETE|>")
        )
        self.assertTrue(
            rag_quality_audit._is_benign_empty_microchunk_extract(
                "## 4.1. Communication protocol", "output\n<|COMPLETE|>"
            )
        )
        self.assertTrue(
            rag_quality_audit._is_benign_empty_microchunk_extract(
                "## 📑 Sommaire\n\n- [**1. Vue**](#1-vue)\n1. [Details](#details)\n\n---",
                "<|COMPLETE|>",
            )
        )
        self.assertFalse(
            rag_quality_audit._is_benign_empty_microchunk_extract(
                "## 📑 Sommaire\n\n- [**1. Vue**](#1-vue)\nCouple RS-04 = 120 Nm nominal et masse torse complete = 15.87 kg sur bus CAN.",
                "<|COMPLETE|>",
            )
        )
        self.assertFalse(
            rag_quality_audit._is_benign_empty_microchunk_extract("x" * 120, "<|COMPLETE|>")
        )
        self.assertFalse(
            rag_quality_audit._is_benign_empty_microchunk_extract("## Title", "invalid junk\n<|COMPLETE|>")
        )

        # Verifie via _score_document qu'un doc critique avec passe 1 dense et propre ne leve pas EMPTY_GLEANING_HIGH
        # tandis qu'un doc critique avec passe 1 pauvre continue de lever EMPTY_GLEANING_HIGH.
        doc_dense_id = "doc-dense"
        doc_sparse_id = "doc-sparse"
        dense_p1 = (
            "entity<|#|>RS-06<|#|>Artifact<|#|>Actionneur "
            + ("couple nominal 11 Nm et bus CAN " * 48)
            + "\n<|COMPLETE|>"
        )
        sparse_p1 = "entity<|#|>RS-06<|#|>Artifact<|#|>Actionneur.\n<|COMPLETE|>"
        tc_map = {}
        cache_map = {}
        for prefix, p1_txt in ((doc_dense_id, dense_p1), (doc_sparse_id, sparse_p1)):
            cids = []
            for idx in range(4):
                cid = f"{prefix}-c{idx}"
                cids.append(cid)
                k1, k2 = f"{cid}-k1", f"{cid}-k2"
                tc_map[cid] = {
                    "content": "Actionneur RS-06 avec couple nominal 11 Nm.",
                    "tokens": 200,
                    "chunk_order_index": idx,
                    "full_doc_id": prefix,
                    "llm_cache_list": [k1, k2],
                }
                cache_map[k1] = {"cache_type": "extract", "return": p1_txt}
                cache_map[k2] = {"cache_type": "extract", "return": "<|COMPLETE|>"}
        ds_entry = {"status": "processed", "chunks_count": 4, "chunks_list": [f"{doc_dense_id}-c{i}" for i in range(4)]}
        fe_entry = {"entity_names": ["RS-06"]}
        fr_entry = {"relation_pairs": [["RS-06", "CAN"]]}
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            dense_path = tmp_root / "FINAL_Dense_Test.md"
            dense_path.write_text("Actionneur RS-06.", encoding="utf-8")
            dense_res = rag_quality_audit._score_document(
                rel_path="FINAL_Dense_Test.md",
                abs_path=dense_path,
                doc_id=doc_dense_id,
                d_data=ds_entry,
                fd_entry={"content": "[Section: intro]\nActionneur RS-06."},
                idx_entry=None,
                duplicate_ids=[],
                fe_map={doc_dense_id: fe_entry},
                fr_map={doc_dense_id: fr_entry},
                tc_map=tc_map,
                cache_map=cache_map,
                vdb_chunk_ids={f"{doc_dense_id}-c{i}" for i in range(4)},
                docs_root=tmp_root,
                ds_map={doc_dense_id: ds_entry},
                fd_map={doc_dense_id: {"content": "[Section: intro]\nActionneur RS-06."}},
                graph=None,
            )
            self.assertNotIn("EMPTY_GLEANING_HIGH", dense_res["reasons"])

            sparse_path = tmp_root / "FINAL_Sparse_Test.md"
            sparse_path.write_text("Actionneur RS-06.", encoding="utf-8")
            sparse_ds = {"status": "processed", "chunks_count": 4, "chunks_list": [f"{doc_sparse_id}-c{i}" for i in range(4)]}
            sparse_res = rag_quality_audit._score_document(
                rel_path="FINAL_Sparse_Test.md",
                abs_path=sparse_path,
                doc_id=doc_sparse_id,
                d_data=sparse_ds,
                fd_entry={"content": "[Section: intro]\nActionneur RS-06."},
                idx_entry=None,
                duplicate_ids=[],
                fe_map={doc_sparse_id: fe_entry},
                fr_map={doc_sparse_id: fr_entry},
                tc_map=tc_map,
                cache_map=cache_map,
                vdb_chunk_ids={f"{doc_sparse_id}-c{i}" for i in range(4)},
                docs_root=tmp_root,
                ds_map={doc_sparse_id: sparse_ds},
                fd_map={doc_sparse_id: {"content": "[Section: intro]\nActionneur RS-06."}},
                graph=None,
            )
            self.assertIn("EMPTY_GLEANING_HIGH", sparse_res["reasons"])

    def test_physcad_primary_cad_sources_and_api_validation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            parent = Path(td)
            docs_root = parent / "Documentation"
            (docs_root / "01_Mecanique_et_Chassis" / "Torse_et_Bassin" / "Audits").mkdir(parents=True)
            (docs_root / "01_Mecanique_et_Chassis" / "Torse_et_Bassin" / "Audits" / "AUDIT_METROLOGIQUE_Torse_et_Bassin.json").write_text(
                json.dumps({"metadata": {"document_name": "Torse-123 v54_ref"}, "assembly_summary": {"total_mass_g": 18111.96}, "components": [], "hardware_bom": {}}),
                encoding="utf-8",
            )
            # Repli Fusion tant que Exports_CAO_DBot_PhysCAD est absent
            fb = rag_quality_audit.resolve_primary_cad_sources(docs_root)
            self.assertEqual(fb["cad_engine"], "fusion")
            drift_fb = rag_quality_audit.audit_cad_doc_drift(docs_root=docs_root)
            self.assertEqual(drift_fb["cad_engine"], "fusion")
            self.assertEqual(drift_fb["cad_summary"]["cad_version_num"], 54)

            # Activation automatique PhysCAD des que Exports_CAO_DBot_PhysCAD est present
            ps_root = parent / "Exports_CAO_DBot_PhysCAD"
            (ps_root / "01_Torse_et_Bassin" / "Audits").mkdir(parents=True)
            (ps_root / "_Archives_Jalons").mkdir(parents=True)
            (ps_root / "Bibliotheque_Composants_STEP").mkdir(parents=True)
            (ps_root / "01_Torse_et_Bassin" / "DBot_Torse_et_Bassin_Souverain.FCStd").write_bytes(b"FCSTD" * 1024)
            (ps_root / "01_Torse_et_Bassin" / "Audits" / "AUDIT_METROLOGIQUE_Torse_et_Bassin.json").write_text(
                json.dumps(
                    {
                        "metadata": {"document_name": "Torse_Full_All_Master (PhysCAD)", "physcad_version": "0.9.47"},
                        "assembly_summary": {"total_mass_g": 17771.12, "center_of_mass_mm": [61.25, 8.32, 1120.98]},
                        "components": [
                            {
                                "instance_name": "Waist_Plate_7075",
                                "component_name": "Waist_Plate_7075",
                                "mass_g": 432.8,
                                "bodies": [{"name": "body", "inertia": {"ixx": 1.0}}, {"name": "no_i"}],
                            }
                        ],
                        "hardware_bom": {},
                    }
                ),
                encoding="utf-8",
            )
            (ps_root / "_Archives_Jalons" / "VERSIONS.json").write_text(
                json.dumps(
                    [
                        {
                            "date": "2026-12-26 20:30:00",
                            "sub": "torse",
                            "rev": "v57",
                            "physcad_version": "0.9.47",
                            "mass_g": 17771.12,
                            "restic_id": "d2f49f18abcdef0123456789",
                            "zip_file": "v57.zip",
                            "zip_size_mib": 114.06,
                        }
                    ]
                ),
                encoding="utf-8",
            )
            (ps_root / "Bibliotheque_Composants_STEP" / "dbot_cad_manifest.json").write_text(
                json.dumps({"components": [{"id": "a"}], "occurrences": [{"id": "o1"}], "joints": [{"id": "j1"}]}),
                encoding="utf-8",
            )

            ps = rag_quality_audit.resolve_primary_cad_sources(docs_root)
            self.assertEqual(ps["cad_engine"], "physcad")
            drift_ps = rag_quality_audit.audit_cad_doc_drift(docs_root=docs_root)
            self.assertEqual(drift_ps["cad_engine"], "physcad")
            cs = drift_ps["cad_summary"]
            self.assertEqual(cs["cad_version_num"], 57)
            self.assertEqual(cs["total_mass_g"], 17771.12)
            self.assertEqual(cs["urdf_inertia_count"], 1)
            self.assertEqual(cs["total_bodies_count"], 2)
            self.assertTrue(cs["freecad_sovereign"]["exists"])
            self.assertEqual(cs["latest_snapshot"]["restic_id_short"], "d2f49f18")
            self.assertEqual(cs["manifest_summary"]["unique_steps"], 1)

            # Validation stricte des endpoints FastAPI PhysCAD
            app = rag_monitor_ui.create_app(db_path=parent / "db", docs_root=docs_root)
            client = TestClient(app)
            self.assertEqual(client.post("/api/cad/physcad/run", json={"action": "rm_rf"}).status_code, 400)
            self.assertEqual(
                client.post("/api/cad/physcad/run", json={"action": "snapshot", "rev": "v58;rm -rf /"}).status_code,
                400,
            )
            with patch.object(
                rag_monitor_ui,
                "capture_physcad_live_view",
                return_value={"image_b64": "AAAA", "data_uri": "data:image/png;base64,AAAA", "active_doc": "Master", "label": "PhysCAD live : Master"},
            ):
                resp_cap = client.post("/api/vlm/physcad-capture")
                self.assertEqual(resp_cap.status_code, 200)
                self.assertEqual(resp_cap.json()["active_doc"], "Master")


if __name__ == "__main__":
    unittest.main()
