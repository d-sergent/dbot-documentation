#!/opt/homebrew/bin/python3.11
"""Tests unitaires isoles pour rag_graph_explorer.py, merge-aliases et routes Studio Graphe.

N'ecrit jamais dans lightrag_dbot_db et ne declenche aucun appel LLM ni telechargement.
"""

from __future__ import annotations

import base64
import fcntl
import hashlib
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

import rag_graph_explorer  # noqa: E402
import rag_monitor_ui  # noqa: E402
import rag_quality_audit  # noqa: E402
import repair_db_sync  # noqa: E402


def _mdhash(txt: str, prefix: str) -> str:
    return prefix + hashlib.md5(txt.encode("utf-8"), usedforsecurity=False).hexdigest()


def _make_vdb(rows: list[dict], vectors: list[list[float]], dim: int = 4) -> dict:
    mat = np.array(vectors, dtype=np.float32).reshape(-1, dim) if rows else np.empty((0, dim), dtype=np.float32)
    return {
        "embedding_dim": dim,
        "data": rows,
        "matrix": base64.b64encode(np.ascontiguousarray(mat).tobytes()).decode("ascii"),
    }


def _seed_graph_workspace(root: Path) -> tuple[Path, Path, Path, Path]:
    docs_root = root / "docs"
    db_path = root / "db"
    log_path = root / "rag_indexing.log"
    aliases_path = root / "entity_aliases.json"
    docs_root.mkdir(parents=True)
    db_path.mkdir(parents=True)

    f1 = docs_root / "01_Mecanique_et_Chassis" / "FINAL_Torse.md"
    f2 = docs_root / "02_Electronique_et_Energie" / "STUDY_Bus_CAN.md"
    f1.parent.mkdir(parents=True, exist_ok=True)
    f2.parent.mkdir(parents=True, exist_ok=True)
    f1.write_text("# Torse\nMoteur RS-04 et Waist_Plate_7075.", encoding="utf-8")
    f2.write_text("# Bus\nRobStride RS-04 sur Bus CAN-FD.", encoding="utf-8")

    aliases_path.write_text(
        json.dumps(
            {
                "canonical_aliases": {
                    "RobStride RS-04": "RS-04",
                    "Moteur RS-04": "RS-04",
                },
                "protected_entities": [
                    "RS-04 Knee",
                    "Bride_Retenue_RB8016_L",
                ],
                "stop_hubs": ["D-Bot", "Moteur"],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    c1 = "doc-1-chunk-000"
    c2 = "doc-2-chunk-000"

    (db_path / "kv_store_doc_status.json").write_text(
        json.dumps(
            {
                "doc-1": {"status": "processed", "file_path": "01_Mecanique_et_Chassis--FINAL_Torse.md", "chunks_list": [c1]},
                "doc-2": {"status": "processed", "file_path": "02_Electronique_et_Energie--STUDY_Bus_CAN.md", "chunks_list": [c2]},
            }
        ),
        encoding="utf-8",
    )
    (db_path / "kv_store_full_docs.json").write_text(
        json.dumps(
            {
                "doc-1": {"content": "---\nFichier: 01_Mecanique_et_Chassis/FINAL_Torse.md\n---\nTorse"},
                "doc-2": {"content": "---\nFichier: 02_Electronique_et_Energie/STUDY_Bus_CAN.md\n---\nBus"},
            }
        ),
        encoding="utf-8",
    )
    (db_path / "kv_store_text_chunks.json").write_text(
        json.dumps(
            {
                c1: {"tokens": 50, "content": "Moteur RS-04 et Waist_Plate_7075", "file_path": "FINAL_Torse.md", "full_doc_id": "doc-1"},
                c2: {"tokens": 50, "content": "RobStride RS-04 sur Bus CAN-FD", "file_path": "STUDY_Bus_CAN.md", "full_doc_id": "doc-2"},
            }
        ),
        encoding="utf-8",
    )
    (db_path / "vdb_chunks.json").write_text(
        json.dumps(
            _make_vdb(
                [
                    {"__id__": c1, "full_doc_id": "doc-1", "file_path": "FINAL_Torse.md"},
                    {"__id__": c2, "full_doc_id": "doc-2", "file_path": "STUDY_Bus_CAN.md"},
                ],
                [[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]],
            )
        ),
        encoding="utf-8",
    )

    g = nx.Graph()
    nodes_spec = [
        ("RS-04", "artifact", "Actionneur epaule RS-04", c1, "01_Mecanique_et_Chassis--FINAL_Torse.md"),
        ("RobStride RS-04", "artifact", "Actionneur QDD RobStride RS-04", c2, "02_Electronique_et_Energie--STUDY_Bus_CAN.md"),
        ("Waist_Plate_7075", "artifact", "Plaque Waist en 7075-T6", c1, "01_Mecanique_et_Chassis--FINAL_Torse.md"),
        ("Waist Plate 7075", "artifact", "Plaque Waist Alu", c2, "02_Electronique_et_Energie--STUDY_Bus_CAN.md"),
        ("CAN-FD", "concept", "Bus CAN-FD 5 Mbps", c2, "02_Electronique_et_Energie--STUDY_Bus_CAN.md"),
        ("Bride_Epaule", "artifact", "Bride aluminium", c1, "01_Mecanique_et_Chassis--FINAL_Torse.md"),
        ("RS-04 Knee", "artifact", "Articulation genou", c1, "01_Mecanique_et_Chassis--FINAL_Torse.md"),
        ("D-Bot", "artifact", "Robot D-Bot complet", c1, "01_Mecanique_et_Chassis--FINAL_Torse.md"),
        ("Alu 7075-T6", "material", "Alliage aluminium", c1, "01_Mecanique_et_Chassis--FINAL_Torse.md"),
        ("Couple 120 Nm", "data", "Couple crete", c2, "02_Electronique_et_Energie--STUDY_Bus_CAN.md"),
        ("Roulement RB8016", "artifact", "Roulement croise", c1, "01_Mecanique_et_Chassis--FINAL_Torse.md"),
        ("RB8016", "artifact", "Reference RB8016", c2, "02_Electronique_et_Energie--STUDY_Bus_CAN.md"),
    ]
    for nid, etype, desc, src, fp in nodes_spec:
        g.add_node(nid, entity_id=nid, entity_type=etype, description=desc, source_id=src, file_path=fp, created_at="100")

    edges_spec = [
        ("RS-04", "Bride_Epaule", "1.0", "mounts_on", "RS-04 monte sur Bride_Epaule", c1, "01_Mecanique_et_Chassis--FINAL_Torse.md"),
        ("RS-04", "RobStride RS-04", "1.0", "alias_of", "Meme moteur", c2, "02_Electronique_et_Energie--STUDY_Bus_CAN.md"),
        ("RobStride RS-04", "CAN-FD", "2.0", "communicates_via", "Bus CAN-FD 5 Mbps", c2, "02_Electronique_et_Energie--STUDY_Bus_CAN.md"),
        ("RobStride RS-04", "Couple 120 Nm", "1.0", "has_spec", "120 Nm", c2, "02_Electronique_et_Energie--STUDY_Bus_CAN.md"),
        ("Waist_Plate_7075", "Bride_Epaule", "1.0", "supports", "Support", c1, "01_Mecanique_et_Chassis--FINAL_Torse.md"),
        ("Waist Plate 7075", "Alu 7075-T6", "1.0", "made_of", "7075-T6", c2, "02_Electronique_et_Energie--STUDY_Bus_CAN.md"),
        ("RS-04", "D-Bot", "1.0", "part_of", "Hub generique", c1, "01_Mecanique_et_Chassis--FINAL_Torse.md"),
        ("CAN-FD", "D-Bot", "1.0", "part_of", "Hub generique", c2, "02_Electronique_et_Energie--STUDY_Bus_CAN.md"),
        ("RS-04 Knee", "Bride_Epaule", "1.0", "near", "Protege", c1, "01_Mecanique_et_Chassis--FINAL_Torse.md"),
        ("RB8016", "Waist_Plate_7075", "1.0", "mounts_in", "Logement RB8016", c2, "02_Electronique_et_Energie--STUDY_Bus_CAN.md"),
    ]
    for u, v, w, kw, desc, src, fp in edges_spec:
        g.add_edge(u, v, weight=w, keywords=kw, description=desc, source_id=src, file_path=fp, created_at="100")

    nx.write_graphml(g, db_path / "graph_chunk_entity_relation.graphml")

    # VDB entities (dim=4 pour tests rapides; RB8016 & Roulement RB8016 ont vecteurs tres proches > 0.98)
    ent_rows = []
    ent_vecs = []
    vec_lookup = {
        "RS-04": [0.95, 0.2, 0.0, 0.0],
        "RobStride RS-04": [0.94, 0.22, 0.0, 0.0],
        "RB8016": [0.0, 0.0, 0.99, 0.14],
        "Roulement RB8016": [0.0, 0.0, 0.98, 0.19],
    }
    for idx, (nid, _, desc, src, fp) in enumerate(nodes_spec):
        ent_rows.append(
            {
                "__id__": _mdhash(nid, "ent-"),
                "entity_name": nid,
                "content": f"{nid}\n{desc}",
                "source_id": src,
                "file_path": fp,
            }
        )
        v = vec_lookup.get(nid)
        if v is None:
            v = [0.0, 0.0, 0.0, 0.0]
            v[idx % 4] = 1.0
        ent_vecs.append(v)
    (db_path / "vdb_entities.json").write_text(json.dumps(_make_vdb(ent_rows, ent_vecs)), encoding="utf-8")

    rel_rows = []
    rel_vecs = []
    for idx, (u, v, _, kw, desc, src, fp) in enumerate(edges_spec):
        a, b = sorted((u, v))
        rel_rows.append(
            {
                "__id__": _mdhash(a + b, "rel-"),
                "src_id": a,
                "tgt_id": b,
                "content": f"{kw}\t{a}\n{b}\n{desc}",
                "source_id": src,
                "file_path": fp,
            }
        )
        vec = [0.0, 0.0, 0.0, 0.0]
        vec[idx % 4] = 1.0
        rel_vecs.append(vec)
    (db_path / "vdb_relationships.json").write_text(json.dumps(_make_vdb(rel_rows, rel_vecs)), encoding="utf-8")

    (db_path / "kv_store_entity_chunks.json").write_text(
        json.dumps(
            {
                nid: {"chunk_ids": [src], "count": 1, "_id": nid}
                for nid, _, _, src, _ in nodes_spec
            }
        ),
        encoding="utf-8",
    )
    (db_path / "kv_store_relation_chunks.json").write_text(
        json.dumps(
            {
                f"{sorted((u, v))[0]}<SEP>{sorted((u, v))[1]}": {
                    "chunk_ids": [src],
                    "count": 1,
                    "_id": f"{sorted((u, v))[0]}<SEP>{sorted((u, v))[1]}",
                }
                for u, v, _, _, _, src, _ in edges_spec
            }
        ),
        encoding="utf-8",
    )
    (db_path / "kv_store_full_entities.json").write_text(
        json.dumps(
            {
                "doc-1": {"entity_names": ["RS-04", "Waist_Plate_7075", "Bride_Epaule"], "count": 3},
                "doc-2": {"entity_names": ["RobStride RS-04", "Waist Plate 7075", "CAN-FD"], "count": 3},
            }
        ),
        encoding="utf-8",
    )
    (db_path / "kv_store_full_relations.json").write_text(
        json.dumps(
            {
                "doc-1": {"relation_pairs": [["Bride_Epaule", "RS-04"]], "count": 1},
                "doc-2": {"relation_pairs": [["CAN-FD", "RobStride RS-04"], ["RS-04", "RobStride RS-04"]], "count": 2},
            }
        ),
        encoding="utf-8",
    )
    log_path.write_text("", encoding="utf-8")
    return docs_root, db_path, log_path, aliases_path


class TestRagGraphExplorerAndMerge(unittest.TestCase):
    def test_normalization_doc_levels_and_alias_validation(self) -> None:
        self.assertEqual(rag_graph_explorer.normalize_entity_key("Waist_Plate_7075"), "waistplate7075")
        self.assertEqual(rag_graph_explorer.normalize_entity_key("Torse-123 V42"), "torse123v42")
        self.assertEqual(rag_graph_explorer.normalize_entity_key("<D-Bot|>"), "dbot")

        self.assertEqual(rag_graph_explorer.classify_doc_level("01_Mecanique_et_Chassis/FINAL_BOM.md"), "level1")
        self.assertEqual(rag_graph_explorer.classify_doc_level("01_Mecanique_et_Chassis/STUDY_FEA.md"), "level2")
        self.assertEqual(rag_graph_explorer.classify_doc_level("Manuels/RS04.pdf"), "pdf")
        self.assertEqual(rag_graph_explorer.classify_doc_level("media/plan.svg"), "svg")

        with tempfile.TemporaryDirectory() as tmp:
            ap = Path(tmp) / "aliases.json"
            # Rejette cycle
            with self.assertRaises(ValueError):
                rag_graph_explorer.save_entity_aliases(
                    {"canonical_aliases": {"A": "B", "B": "A"}, "protected_entities": []},
                    ap,
                )
            # Rejette source protegee
            with self.assertRaises(ValueError):
                rag_graph_explorer.save_entity_aliases(
                    {"canonical_aliases": {"RS-04 Knee": "RS-04"}, "protected_entities": ["RS-04 Knee"]},
                    ap,
                )
            # Aplatit chaine C -> B -> A en C -> A
            saved = rag_graph_explorer.save_entity_aliases(
                {"canonical_aliases": {"C": "B", "B": "A"}, "protected_entities": []},
                ap,
            )
            self.assertEqual(saved["canonical_aliases"], {"B": "A", "C": "A"})

    def test_graph_explorer_blast_radius_path_duplicates_and_compare(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, db_path, _, aliases_path = _seed_graph_workspace(Path(tmp))
            svc = rag_graph_explorer.GraphExplorerService(db_path=db_path, aliases_path=aliases_path)

            # Autocomplete
            hits = svc.search_entities("waist", limit=10)
            hit_ids = {h["id"] for h in hits}
            self.assertIn("Waist_Plate_7075", hit_ids)
            self.assertIn("Waist Plate 7075", hit_ids)

            # Blast radius avec variantes & super-hubs masques
            br = svc.get_blast_radius("Waist_Plate_7075", hops=1, hide_stop_hubs=True, include_variants=True)
            node_ids = {n["id"] for n in br["nodes"]}
            self.assertIn("Waist Plate 7075", br["summary"]["variants_included"])
            self.assertIn("Alu 7075-T6", node_ids)
            self.assertGreaterEqual(br["summary"]["recovered_via_variants_count"], 1)
            self.assertNotIn("D-Bot", node_ids)

            # Shortest path : evite D-Bot quand hide_stop_hubs=True (RS-04 -> RobStride RS-04 -> CAN-FD)
            sp = svc.get_shortest_path("RS-04", "CAN-FD", hide_stop_hubs=True)
            self.assertTrue(sp["found"])
            self.assertFalse(sp["used_stop_hubs_fallback"])
            self.assertEqual(sp["length"], 2)
            self.assertEqual(sp["paths"][0], ["RS-04", "RobStride RS-04", "CAN-FD"])

            # Macro domain graph
            macro = svc.get_macro_domain_graph()
            dom_ids = {n["id"] for n in macro["nodes"]}
            self.assertIn("01_Mecanique_et_Chassis", dom_ids)
            self.assertIn("02_Electronique_et_Energie", dom_ids)

            # Fragmentation clusters (syntactic + semantic VDB)
            dups = svc.list_fragmentation_clusters(mode="all", min_exclusive=1, semantic_threshold=0.90)
            keys = {c["key"] for c in dups["clusters"]}
            self.assertIn("waistplate7075", keys)
            self.assertTrue(any(c["kind"] == "semantic" for c in dups["clusters"]))

            # Side-by-side compare
            cmp_res = svc.compare_entities(["RS-04", "RobStride RS-04"])
            roles = {n["id"]: n["role"] for n in cmp_res["nodes"]}
            self.assertEqual(roles["RS-04"], "root")
            self.assertEqual(roles["RobStride RS-04"], "root")
            self.assertEqual(roles["CAN-FD"], "exclusive")

    def test_merge_graph_entities_updates_all_7_stores_and_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, db_path, _, aliases_path = _seed_graph_workspace(root)

            # Dry run ne modifie rien
            dry = repair_db_sync.merge_graph_entities(
                db_path,
                include_syntactic=True,
                aliases_path=aliases_path,
                apply=False,
                reembed=False,
            )
            self.assertFalse(dry["apply"])
            self.assertGreaterEqual(dry["total_aliases"], 2)
            g_before = nx.read_graphml(db_path / "graph_chunk_entity_relation.graphml")
            self.assertIn("RobStride RS-04", g_before)
            self.assertIn("Waist Plate 7075", g_before)

            # Apply synchronise les 7 stores
            res = repair_db_sync.merge_graph_entities(
                db_path,
                include_syntactic=True,
                aliases_path=aliases_path,
                apply=True,
                reembed=False,
            )
            self.assertTrue(res["validation"]["ok"])
            self.assertGreaterEqual(res["graphml"]["self_loops_removed"], 1)

            g_after = nx.read_graphml(db_path / "graph_chunk_entity_relation.graphml")
            self.assertNotIn("RobStride RS-04", g_after)
            self.assertNotIn("Waist Plate 7075", g_after)
            # RS-04 Knee est protege -> intact
            self.assertIn("RS-04 Knee", g_after)
            # RS-04 est desormais relie directement a CAN-FD et Couple 120 Nm
            self.assertTrue(g_after.has_edge("RS-04", "CAN-FD"))
            self.assertTrue(g_after.has_edge("RS-04", "Couple 120 Nm"))
            # Waist_Plate_7075 a recupere Alu 7075-T6
            self.assertTrue(g_after.has_edge("Waist_Plate_7075", "Alu 7075-T6"))

            # Verification GraphML : aucun poids en str, aucun created_at en str (previent float + str dans LightRAG)
            for _, ndata in g_after.nodes(data=True):
                self.assertIs(type(ndata.get("created_at")), int)
            for _, _, edata in g_after.edges(data=True):
                self.assertIs(type(edata.get("weight")), float)
                self.assertIs(type(edata.get("created_at")), int)

            # Verification VDB shapes & IDs
            ve = json.loads((db_path / "vdb_entities.json").read_text(encoding="utf-8"))
            ve_mat = np.frombuffer(base64.b64decode(ve["matrix"]), dtype=np.float32).reshape(-1, ve["embedding_dim"])
            self.assertEqual(len(ve["data"]), ve_mat.shape[0])
            ve_names = {r["entity_name"] for r in ve["data"]}
            self.assertNotIn("RobStride RS-04", ve_names)
            self.assertIn("RS-04", ve_names)

            vr = json.loads((db_path / "vdb_relationships.json").read_text(encoding="utf-8"))
            vr_mat = np.frombuffer(base64.b64decode(vr["matrix"]), dtype=np.float32).reshape(-1, vr["embedding_dim"])
            self.assertEqual(len(vr["data"]), vr_mat.shape[0])
            for r in vr["data"]:
                self.assertNotEqual(r["src_id"], r["tgt_id"])
                self.assertEqual(r["__id__"], _mdhash("".join(sorted((r["src_id"], r["tgt_id"]))), "rel-"))

            # Verification KV stores
            ec = json.loads((db_path / "kv_store_entity_chunks.json").read_text(encoding="utf-8"))
            self.assertNotIn("RobStride RS-04", ec)
            self.assertEqual(ec["RS-04"]["count"], 2)

            rc = json.loads((db_path / "kv_store_relation_chunks.json").read_text(encoding="utf-8"))
            self.assertNotIn("RS-04<SEP>RobStride RS-04", rc)
            self.assertIn("CAN-FD<SEP>RS-04", rc)

            fe = json.loads((db_path / "kv_store_full_entities.json").read_text(encoding="utf-8"))
            self.assertIn("RS-04", fe["doc-2"]["entity_names"])
            self.assertNotIn("RobStride RS-04", fe["doc-2"]["entity_names"])

            fr = json.loads((db_path / "kv_store_full_relations.json").read_text(encoding="utf-8"))
            self.assertEqual(fr["doc-2"]["relation_pairs"], [["CAN-FD", "RS-04"]])

            # Idempotence au second passage
            res2 = repair_db_sync.merge_graph_entities(
                db_path,
                include_syntactic=True,
                aliases_path=aliases_path,
                apply=True,
                reembed=False,
            )
            self.assertEqual(res2["total_aliases"], 0)

    def test_fastapi_graph_studio_endpoints_and_lock_protection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs_root, db_path, log_path, aliases_path = _seed_graph_workspace(root)

            app = rag_monitor_ui.create_app(db_path=db_path, docs_root=docs_root, log_path=log_path)
            client = TestClient(app)

            with patch.object(rag_quality_audit, "_detect_running_index_pids", return_value=[]):
                html_txt = client.get("/").text
                self.assertIn('id="graph-explorer-canvas"', html_txt)
                self.assertIn('id="gs-mode-blast"', html_txt)
                self.assertIn("runBlastRadius", html_txt)

                srch = client.get("/api/graph/search", params={"q": "RS-04"})
                self.assertEqual(srch.status_code, 200)
                self.assertTrue(any(it["id"] == "RS-04" for it in srch.json()["items"]))

                br = client.get("/api/graph/blast-radius", params={"entity": "Waist_Plate_7075", "hops": 1})
                self.assertEqual(br.status_code, 200)
                self.assertIn("Waist Plate 7075", br.json()["summary"]["variants_included"])

                missing = client.get("/api/graph/blast-radius", params={"entity": "ENTITE_INEXISTANTE_XYZ"})
                self.assertEqual(missing.status_code, 404)

                sp = client.get("/api/graph/path", params={"source": "RS-04", "target": "CAN-FD"})
                self.assertEqual(sp.status_code, 200)
                self.assertTrue(sp.json()["found"])

                macro = client.get("/api/graph/macro")
                self.assertEqual(macro.status_code, 200)
                self.assertGreaterEqual(len(macro.json()["nodes"]), 2)

                dups = client.get("/api/graph/duplicates", params={"mode": "syntactic", "min_exclusive": 1})
                self.assertEqual(dups.status_code, 200)
                self.assertGreaterEqual(dups.json()["total_clusters"], 1)

                cmp_resp = client.post("/api/graph/compare", json={"entities": ["RS-04", "RobStride RS-04"]})
                self.assertEqual(cmp_resp.status_code, 200)
                self.assertIn("jaccard_similarity", cmp_resp.json())

                dry_merge = client.post("/api/actions/merge-aliases", json={"dry_run": True, "include_syntactic": True})
                self.assertEqual(dry_merge.status_code, 200)
                self.assertFalse(dry_merge.json()["apply"])

                class _FakeProc:
                    def __init__(self, pid: int = 51515) -> None:
                        self.pid = pid

                with patch.object(rag_monitor_ui.subprocess, "Popen", return_value=_FakeProc()) as popen_mock:
                    apply_resp = client.post(
                        "/api/actions/merge-aliases",
                        json={"dry_run": False, "include_syntactic": True, "sync_mirror": True, "make_backup": True},
                    )
                    self.assertEqual(apply_resp.status_code, 202)
                    cmd = popen_mock.call_args[0][0]
                    self.assertIn("--merge-aliases", cmd)
                    self.assertIn("--apply", cmd)
                    self.assertIn("--sync-mirror", cmd)
                    self.assertNotIn("--no-backup", cmd)

            # Verrou actif -> HTTP 409 sur /api/actions/merge-aliases (apply)
            lock_file = db_path / ".indexing.lock"
            with lock_file.open("a+", encoding="utf-8") as fh:
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                try:
                    locked = client.post("/api/actions/merge-aliases", json={"dry_run": False})
                    self.assertEqual(locked.status_code, 409)
                finally:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_UN)

    def test_personalized_pagerank_multihop_convergence_and_chunk_fusion(self) -> None:
        import networkx as nx  # noqa: E402
        import rag_lexical_bm25  # noqa: E402

        g = nx.Graph()
        g.add_edges_from([
            ("Masse Bras", "Couple RS-04"),
            ("Couple RS-04", "Courant Moteur"),
            ("Courant Moteur", "Batterie 48V"),
            ("Masse Bras", "Chopper 58V"),
            ("Chopper 58V", "Batterie 48V"),
            ("Masse Bras", "Noeud Isole Annexe"),
            ("Masse Bras", "D-Bot"),
            ("D-Bot", "Webcam USB"),
        ])

        ppr_ranked = dict(
            rag_graph_explorer.run_personalized_pagerank(
                g,
                ["Masse Bras"],
                stop_hubs={"D-Bot"},
                max_nodes=20,
            )
        )
        self.assertNotIn("D-Bot", ppr_ranked)
        self.assertNotIn("Webcam USB", ppr_ranked)
        self.assertIn("Batterie 48V", ppr_ranked)
        self.assertGreater(ppr_ranked["Batterie 48V"], ppr_ranked["Noeud Isole Annexe"])

        class _Box:
            def __init__(self, **kw) -> None:
                self.__dict__.update(kw)

        ec_map = {
            "Batterie 48V": {"chunk_ids": ["chunk-bat"]},
            "Couple RS-04": {"chunk_ids": ["chunk-rs04"]},
        }
        tc_map = {
            "chunk-bat": {"file_path": "02_Electronique_et_Energie/FINAL_Alim.md", "full_doc_id": "d1", "content": "Batterie 48V BMS 100A."},
            "chunk-rs04": {"file_path": "01_Mecanique_et_Chassis/STUDY_RS04.md", "full_doc_id": "d2", "content": "Couple RS-04 en pic."},
        }
        fake_rag = _Box(
            chunk_entity_relation_graph=_Box(_graph=g),
            entity_chunks=_Box(_data=ec_map),
            text_chunks=_Box(_data=tc_map),
        )
        ppr_chunks = rag_graph_explorer.retrieve_ppr_chunks_from_lightrag(
            fake_rag,
            "Impact augmentation masse bras",
            limit=10,
        )
        chunk_ids = {c["chunk_id"] for c in ppr_chunks}
        self.assertIn("chunk-bat", chunk_ids)

        fused, injected = rag_lexical_bm25.rrf_fuse_chunks(
            [{"chunk_id": "dense-0", "file_path": "a.md", "content": "resume bras"}],
            [],
            extra_ranked_lists=[("ppr", ppr_chunks, 0.90)],
            pool_limit=10,
        )
        self.assertGreaterEqual(injected, 1)
        self.assertTrue(any("ppr" in c.get("retrieval_sources", []) for c in fused))

        with tempfile.TemporaryDirectory() as tmp:
            _, db_path, _, aliases_path = _seed_graph_workspace(Path(tmp))
            svc = rag_graph_explorer.GraphExplorerService(db_path=db_path, aliases_path=aliases_path)
            br_ppr = svc.get_blast_radius("RS-04", hops=3, ranking="ppr", hide_stop_hubs=True)
            self.assertEqual(br_ppr["ranking"], "ppr")
            self.assertEqual(br_ppr["summary"]["ranking"], "ppr")
            self.assertTrue(all("ppr_score" in n for n in br_ppr["nodes"]))
            self.assertNotIn("D-Bot", {n["id"] for n in br_ppr["nodes"]})


if __name__ == "__main__":
    unittest.main()
