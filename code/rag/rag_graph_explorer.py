#!/opt/homebrew/bin/python3.11
"""Moteur d'exploration interactive du graphe LightRAG et registre d'alias D-Bot.

Fonctionne strictement en lecture seule sur la base LightRAG (GraphML + KV +
chargement paresseux de vdb_entities.json pour le clustering semantique).
Totalement sur en parallele d'une indexation active (.indexing.lock).
"""

from __future__ import annotations

import base64
import json
import os
import re
import sys
import tempfile
import threading
import unicodedata
from collections import Counter, defaultdict, deque
from pathlib import Path
from typing import Any, Iterable, Mapping

import networkx as nx
import numpy as np

_RAG_DIR = str(Path(__file__).resolve().parent)
if _RAG_DIR not in sys.path:
    sys.path.insert(0, _RAG_DIR)

from agent_indexing import compute_rag_disk_stamp  # noqa: E402
from rag_okf import extract_okf_dependency_edges  # noqa: E402
from rag_quality_audit import _safe_read_graphml, _safe_read_json  # noqa: E402
from source_key_utils import canonical_source_name, extract_rel_path  # noqa: E402

SEP = "<SEP>"
DEFAULT_ALIASES_PATH = Path(__file__).resolve().parent / "entity_aliases.json"

_DEFAULT_STOP_HUBS = (
    "D-Bot",
    "Moteur",
    "Motor",
    "Fusion 360",
    "PhysCAD",
    "FreeCAD",
    "Ollama",
    "LightRAG",
)

_LEVEL1_PREFIXES = (
    "FINAL_",
    "DOSSIER_TECHNIQUE_",
    "GUIDE_COMPLET_",
    "SYNTHESE_METROLOGIQUE_",
)
_LEVEL2_PREFIXES = ("STUDY_", "AUDIT_")
_CODE_EXTS = frozenset({".py", ".h", ".hpp", ".c", ".cpp", ".rs", ".json", ".yaml", ".yml", ".sh"})
_TAG_RESIDUE_RE = re.compile(r"[<>|]+")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")
_PPR_TOKEN_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.\-/:]*|[^\W_]{3,}", re.UNICODE)
DEFAULT_PPR_ALPHA = 0.85
DEFAULT_IMAGE_EXTS = frozenset({".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tiff"})
_PPR_STOPWORDS = frozenset({
    "impact", "quel", "quelle", "quels", "quelles", "si", "avec", "sans", "dans",
    "pour", "sur", "sous", "entre", "vers", "depuis", "comment", "pourquoi",
    "changer", "change", "changement", "modifier", "modification", "ajoute",
    "ajouter", "augmentation", "augmenter", "reduction", "reduire", "robot",
    "d-bot", "bot", "composant", "composants", "systeme", "sous-systeme",
    "the", "and", "for", "with", "from", "what", "how", "why",
})

_DOC_LEVEL_PRIORITY = {
    "level1": 0,
    "pdf": 1,
    "svg": 2,
    "level2": 3,
    "code": 4,
    "other": 5,
}

_KNOWN_DOMAINS = (
    "00_Architecture_Centrale",
    "01_Mecanique_et_Chassis",
    "02_Electronique_et_Energie",
    "03_Logiciel_et_IA",
    "04_Integration_et_Tests",
    "05_Gestion_Projet",
    "Annexes",
    "Code",
    "Manuels",
)


def normalize_entity_key(name: str) -> str:
    """Normalise un identifiant d'entite (accents, casse, balises residuelles, ponctuation)."""
    raw = str(name or "").strip()
    cleaned = _TAG_RESIDUE_RE.sub("", raw)
    nfd = unicodedata.normalize("NFKD", cleaned)
    folded = "".join(ch for ch in nfd if not unicodedata.combining(ch)).lower()
    return _NON_ALNUM_RE.sub("", folded)


def classify_doc_level(file_path: str) -> str:
    """Classe un chemin documentaire selon la hierarchie de verite terrain D-Bot."""
    fp = str(file_path or "").strip()
    if not fp or fp == "unknown_source":
        return "other"
    base = os.path.basename(fp)
    upper = base.upper()
    ext = Path(base).suffix.lower()
    if ext == ".pdf":
        return "pdf"
    if ext == ".svg":
        return "svg"
    if upper.startswith(_LEVEL1_PREFIXES):
        return "level1"
    if upper.startswith(_LEVEL2_PREFIXES):
        return "level2"
    if ext in _CODE_EXTS:
        return "code"
    return "other"


def classify_domain(file_path: str) -> str:
    """Rattache un chemin source a un grand domaine documentaire D-Bot."""
    fp = str(file_path or "").replace("\\", "/").strip()
    if not fp or fp == "unknown_source":
        return "Autres"
    norm_fp = fp.replace("--", "/")
    for dom in _KNOWN_DOMAINS:
        if norm_fp.startswith(f"{dom}/") or f"/{dom}/" in norm_fp or norm_fp == dom:
            return dom
    if norm_fp.startswith("root/"):
        return "00_Architecture_Centrale"
    return "Autres"


def _split_sep_unique(raw: str | None) -> list[str]:
    if not raw:
        return []
    seen: set[str] = set()
    out: list[str] = []
    for part in str(raw).split(SEP):
        val = part.strip()
        if val and val not in seen:
            seen.add(val)
            out.append(val)
    return out


def _flatten_alias_map(
    raw_aliases: dict[str, str],
    protected: set[str],
) -> dict[str, str]:
    """Valide, bloque les cycles/proteges et aplatit les chaines C -> B -> A en C -> A."""
    cleaned: dict[str, str] = {}
    for src_raw, tgt_raw in (raw_aliases or {}).items():
        src = str(src_raw or "").strip()
        tgt = str(tgt_raw or "").strip()
        if not src or not tgt or src == tgt:
            continue
        if src in protected:
            raise ValueError(
                f"L'entite '{src}' est protegee (protected_entities) et ne peut pas etre fusionnee."
            )
        cleaned[src] = tgt

    flattened: dict[str, str] = {}
    for src in cleaned:
        cur = src
        visited: set[str] = {cur}
        while cur in cleaned:
            nxt = cleaned[cur]
            if nxt == src or nxt in visited:
                raise ValueError(f"Cycle d'alias detecte impliquant '{src}' -> '{nxt}'.")
            visited.add(nxt)
            cur = nxt
        if cur != src:
            flattened[src] = cur
    return flattened


def load_entity_aliases(path: Path | None = None) -> dict[str, Any]:
    """Charge et normalise entity_aliases.json sans erreur si le fichier est absent."""
    target = Path(path) if path else DEFAULT_ALIASES_PATH
    if not target.is_file():
        return {
            "canonical_aliases": {},
            "protected_entities": [],
            "stop_hubs": list(_DEFAULT_STOP_HUBS),
        }
    raw = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Format JSON invalide dans {target}")
    protected = sorted({str(x).strip() for x in (raw.get("protected_entities") or []) if str(x).strip()})
    stop_hubs = list(dict.fromkeys(str(x).strip() for x in (raw.get("stop_hubs") or list(_DEFAULT_STOP_HUBS)) if str(x).strip()))
    aliases = _flatten_alias_map(raw.get("canonical_aliases") or {}, set(protected))
    return {
        "canonical_aliases": aliases,
        "protected_entities": protected,
        "stop_hubs": stop_hubs,
    }


def save_entity_aliases(payload: dict[str, Any], path: Path | None = None) -> dict[str, Any]:
    """Valide et sauvegarde atomiquement entity_aliases.json."""
    target = Path(path) if path else DEFAULT_ALIASES_PATH
    protected = sorted({str(x).strip() for x in (payload.get("protected_entities") or []) if str(x).strip()})
    stop_hubs = list(dict.fromkeys(str(x).strip() for x in (payload.get("stop_hubs") or list(_DEFAULT_STOP_HUBS)) if str(x).strip()))
    aliases = _flatten_alias_map(payload.get("canonical_aliases") or {}, set(protected))
    normalized = {
        "canonical_aliases": dict(sorted(aliases.items(), key=lambda kv: kv[0].lower())),
        "protected_entities": protected,
        "stop_hubs": stop_hubs,
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.", dir=str(target.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(normalized, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        tmp_path.replace(target)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise
    return normalized


def pick_canonical_name(
    variants_with_deg: list[tuple[str, int]],
    preferred_targets: set[str] | None = None,
) -> str:
    """Choisit le nom canonique optimal parmi des variantes syntaxiques."""
    pref = preferred_targets or set()

    def _rank(item: tuple[str, int]) -> tuple[int, int, int, int, int, str]:
        name, deg = item
        is_pref = 1 if name in pref else 0
        is_clean = 1 if not _TAG_RESIDUE_RE.search(name) else 0
        has_mixed = 1 if (any(c.islower() for c in name) and any(c.isupper() for c in name)) else 0
        has_dash = 1 if ("-" in name or " " in name) else 0
        return (is_pref, is_clean, int(deg), has_mixed, has_dash, name)

    return max(variants_with_deg, key=_rank)[0]


def _build_chunk_to_rel_map(db_path: Path) -> dict[str, str]:
    """Construit une table chunk_id -> chemin relatif canonique depuis les KV stores."""
    fd_raw, _ = _safe_read_json(db_path / "kv_store_full_docs.json")
    tc_raw, _ = _safe_read_json(db_path / "kv_store_text_chunks.json")
    fd_map = fd_raw if isinstance(fd_raw, dict) else {}
    tc_map = tc_raw if isinstance(tc_raw, dict) else {}

    doc_rel: dict[str, str] = {}
    for did, row in fd_map.items():
        if not isinstance(row, dict):
            continue
        rel = extract_rel_path(str(row.get("content") or ""))
        if rel:
            doc_rel[str(did)] = rel

    chunk_rel: dict[str, str] = {}
    for cid, row in tc_map.items():
        if not isinstance(row, dict):
            continue
        did = str(row.get("full_doc_id") or "")
        fp = str(row.get("file_path") or "").strip()
        rel = doc_rel.get(did)
        if not rel and fp and fp != "unknown_source":
            rel = fp.replace("--", "/") if "--" in fp else fp
        if rel:
            chunk_rel[str(cid)] = rel
    return chunk_rel


def _resolve_paths_for_attrs(
    attrs: dict[str, Any],
    chunk_rel_map: dict[str, str],
) -> list[str]:
    """Resout les chemins relatifs associes a un noeud ou une arete GraphML."""
    out: list[str] = []
    seen: set[str] = set()
    for cid in _split_sep_unique(attrs.get("source_id")):
        rel = chunk_rel_map.get(cid)
        if rel and rel not in seen:
            seen.add(rel)
            out.append(rel)
    if out:
        return out
    for raw_fp in _split_sep_unique(attrs.get("file_path")):
        if raw_fp == "unknown_source":
            continue
        norm = raw_fp.replace("--", "/") if ("--" in raw_fp and "/" not in raw_fp) else canonical_source_name(raw_fp)
        if norm and norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out


class GraphExplorerService:
    """Service lecture seule en memoire pour l'exploration interactive du graphe LightRAG."""

    def __init__(
        self,
        db_path: Path,
        aliases_path: Path | None = None,
        docs_root: Path | None = None,
    ) -> None:
        self.db_path = Path(db_path)
        self.aliases_path = Path(aliases_path) if aliases_path else DEFAULT_ALIASES_PATH
        self.docs_root = Path(docs_root) if docs_root else None
        self._lock = threading.Lock()
        self._stamp: tuple | None = None
        self._graph: nx.Graph | None = None
        self._chunk_rel_map: dict[str, str] = {}
        self._norm_groups: dict[str, list[str]] = {}
        self._vdb_stamp: tuple | None = None
        self._vdb_names: list[str] = []
        self._vdb_matrix: np.ndarray | None = None

    def _ensure_graph_loaded(self) -> nx.Graph:
        cur_stamp = compute_rag_disk_stamp(self.db_path)
        with self._lock:
            if self._graph is not None and cur_stamp == self._stamp:
                return self._graph

        graph_path = self.db_path / "graph_chunk_entity_relation.graphml"
        graph, err = _safe_read_graphml(graph_path)
        if graph is None:
            graph = nx.Graph()
            if err and graph_path.exists():
                raise RuntimeError(err)

        undirected = graph.to_undirected() if graph.is_directed() else graph
        chunk_rel = _build_chunk_to_rel_map(self.db_path)

        norm_groups: dict[str, list[str]] = defaultdict(list)
        for nid in undirected.nodes():
            nk = normalize_entity_key(str(nid))
            if len(nk) >= 3:
                norm_groups[nk].append(str(nid))

        with self._lock:
            self._graph = undirected
            self._chunk_rel_map = chunk_rel
            self._norm_groups = dict(norm_groups)
            self._stamp = cur_stamp
            return self._graph

    def _ensure_vdb_entities_loaded(self) -> tuple[list[str], np.ndarray]:
        """Charge paresseusement vdb_entities.json (uniquement pour le scan semantique)."""
        cur_stamp = compute_rag_disk_stamp(self.db_path)
        with self._lock:
            if self._vdb_matrix is not None and cur_stamp == self._vdb_stamp:
                return self._vdb_names, self._vdb_matrix

        vdb_raw, err = _safe_read_json(self.db_path / "vdb_entities.json")
        if not isinstance(vdb_raw, dict):
            return [], np.empty((0, 0), dtype=np.float32)

        dim = int(vdb_raw.get("embedding_dim") or 0)
        rows = list(vdb_raw.get("data") or [])
        mat_b64 = str(vdb_raw.get("matrix") or "")
        if not rows or not mat_b64 or dim <= 0:
            names: list[str] = []
            norm_mat = np.empty((0, max(0, dim)), dtype=np.float32)
        else:
            mat = np.frombuffer(base64.b64decode(mat_b64), dtype=np.float32).reshape(-1, dim)
            if len(rows) != mat.shape[0]:
                raise RuntimeError("Incoherence matrice dans vdb_entities.json")
            norms = np.linalg.norm(mat, axis=1, keepdims=True)
            norms = np.where(norms == 0.0, 1.0, norms)
            norm_mat = (mat / norms).astype(np.float32, copy=False)
            names = [str(r.get("entity_name") or "") for r in rows]

        with self._lock:
            self._vdb_names = names
            self._vdb_matrix = norm_mat
            self._vdb_stamp = cur_stamp
            return self._vdb_names, self._vdb_matrix

    def _resolve_node_name(self, graph: nx.Graph, raw_name: str) -> str:
        q = str(raw_name or "").strip()
        if not q:
            raise ValueError("Nom d'entite vide.")
        if q in graph:
            return q
        low = q.lower()
        ci_matches = [str(n) for n in graph.nodes() if str(n).lower() == low]
        if ci_matches:
            return max(ci_matches, key=lambda n: graph.degree(n))
        nk = normalize_entity_key(q)
        if len(nk) >= 3 and nk in self._norm_groups:
            cands = [n for n in self._norm_groups[nk] if n in graph]
            if cands:
                return max(cands, key=lambda n: graph.degree(n))
        raise ValueError(f"Entite introuvable dans le graphe : {raw_name}")

    def _node_payload(
        self,
        graph: nx.Graph,
        node_id: str,
        *,
        hop: int = 0,
        is_seed: bool = False,
        is_variant: bool = False,
        variant_only: bool = False,
        role: str = "",
        owner_idx: int | None = None,
    ) -> dict[str, Any]:
        attrs = dict(graph.nodes[node_id])
        fps = _resolve_paths_for_attrs(attrs, self._chunk_rel_map)
        levels = sorted({classify_doc_level(fp) for fp in fps}, key=lambda lv: _DOC_LEVEL_PRIORITY.get(lv, 9))
        descs = _split_sep_unique(attrs.get("description"))
        return {
            "id": node_id,
            "entity_type": str(attrs.get("entity_type") or "UNKNOWN"),
            "degree": int(graph.degree(node_id)),
            "hop": int(hop),
            "is_seed": bool(is_seed),
            "is_variant": bool(is_variant),
            "variant_only": bool(variant_only),
            "role": role,
            "owner_idx": owner_idx,
            "description": " | ".join(descs),
            "file_paths": fps,
            "doc_levels": levels,
            "domain": classify_domain(fps[0]) if fps else "Autres",
        }

    def _edge_payload(
        self,
        graph: nx.Graph,
        u: str,
        v: str,
        *,
        via_variant: bool = False,
    ) -> dict[str, Any]:
        attrs = dict(graph.get_edge_data(u, v) or {})
        fps = _resolve_paths_for_attrs(attrs, self._chunk_rel_map)
        levels = sorted({classify_doc_level(fp) for fp in fps}, key=lambda lv: _DOC_LEVEL_PRIORITY.get(lv, 9))
        try:
            weight = float(attrs.get("weight") or 1.0)
        except (TypeError, ValueError):
            weight = 1.0
        descs = _split_sep_unique(attrs.get("description"))
        return {
            "source": u,
            "target": v,
            "weight": round(weight, 2),
            "keywords": str(attrs.get("keywords") or ""),
            "description": " | ".join(descs),
            "file_paths": fps,
            "doc_levels": levels,
            "via_variant": bool(via_variant),
        }

    def _collect_stop_hubs_and_variants(
        self,
        graph: nx.Graph,
        seed: str,
        *,
        hide_stop_hubs: bool = True,
        include_variants: bool = True,
        extra_stop_hubs: Iterable[str] | None = None,
    ) -> tuple[set[str], set[str]]:
        aliases_cfg = load_entity_aliases(self.aliases_path)
        stop_set: set[str] = set()
        if hide_stop_hubs:
            stop_set.update(aliases_cfg.get("stop_hubs") or [])
            if extra_stop_hubs:
                stop_set.update(str(x).strip() for x in extra_stop_hubs if str(x).strip())

        protected = set(aliases_cfg.get("protected_entities") or [])
        canon_map = dict(aliases_cfg.get("canonical_aliases") or {})
        variants: set[str] = set()
        if include_variants:
            seed_canon = canon_map.get(seed, seed)
            seed_nk = normalize_entity_key(seed)
            if seed not in protected and len(seed_nk) >= 3:
                for cand in self._norm_groups.get(seed_nk, []):
                    if cand != seed and cand in graph and cand not in protected:
                        variants.add(cand)
            for src, tgt in canon_map.items():
                if (tgt == seed_canon or src == seed_canon) and src in graph and src != seed and src not in protected:
                    variants.add(src)
                if tgt in graph and tgt == seed_canon and tgt != seed and tgt not in protected:
                    variants.add(tgt)
        return stop_set, variants

    def search_entities(self, query: str, limit: int = 25) -> list[dict[str, Any]]:
        """Recherche rapide d'entites par sous-chaine ou cle normalisee, triee par pertinence."""
        graph = self._ensure_graph_loaded()
        q = str(query or "").strip()
        q_low = q.lower()
        q_norm = normalize_entity_key(q)
        lim = max(1, min(100, int(limit)))

        scored: list[tuple[int, int, str, str]] = []
        for nid in graph.nodes():
            name = str(nid)
            deg = int(graph.degree(nid))
            if not q:
                scored.append((0, deg, name, str(graph.nodes[nid].get("entity_type") or "UNKNOWN")))
                continue
            low = name.lower()
            nk = normalize_entity_key(name)
            tier = -1
            if low == q_low or (q_norm and nk == q_norm):
                tier = 4
            elif low.startswith(q_low) or (q_norm and nk.startswith(q_norm)):
                tier = 3
            elif q_low in low:
                tier = 2
            elif q_norm and len(q_norm) >= 2 and q_norm in nk:
                tier = 1
            if tier >= 0:
                scored.append((tier, deg, name, str(graph.nodes[nid].get("entity_type") or "UNKNOWN")))

        scored.sort(key=lambda it: (it[0], it[1], -len(it[2])), reverse=True)
        return [
            {"id": name, "degree": deg, "entity_type": etype}
            for _, deg, name, etype in scored[:lim]
        ]

    def get_blast_radius(
        self,
        entity: str,
        *,
        hops: int = 1,
        max_nodes: int = 120,
        hide_stop_hubs: bool = True,
        include_variants: bool = True,
        doc_levels: list[str] | None = None,
        entity_types: list[str] | None = None,
        extra_stop_hubs: list[str] | None = None,
        ranking: str = "bfs",
        alpha: float = DEFAULT_PPR_ALPHA,
    ) -> dict[str, Any]:
        """Calcule le Blast Radius multi-sauts (BFS 1-2 ou Personalized PageRank 3-4)."""
        graph = self._ensure_graph_loaded()
        seed = self._resolve_node_name(graph, entity)
        req_hops = max(1, int(hops))
        rank_mode = "ppr" if (str(ranking).strip().lower() == "ppr" or req_hops >= 3) else "bfs"
        max_hops = min(4, max(3, req_hops)) if rank_mode == "ppr" else (2 if req_hops >= 2 else 1)
        cap = max(10, min(400, int(max_nodes)))

        stop_set, variants = self._collect_stop_hubs_and_variants(
            graph,
            seed,
            hide_stop_hubs=hide_stop_hubs,
            include_variants=include_variants,
            extra_stop_hubs=extra_stop_hubs,
        )

        def _bfs(start_nodes: set[str]) -> tuple[dict[str, int], set[str]]:
            dist: dict[str, int] = {}
            q: deque[str] = deque()
            for sn in sorted(start_nodes):
                if sn in graph:
                    dist[sn] = 0
                    q.append(sn)
            hidden_stops: set[str] = set()
            while q:
                cur = q.popleft()
                cur_d = dist[cur]
                if cur_d >= max_hops:
                    continue
                # Si la cible demandee est elle-meme un stop-hub, on autorise le saut 0 -> 1 uniquement
                for nbr in graph.neighbors(cur):
                    if nbr in stop_set and nbr not in start_nodes:
                        hidden_stops.add(nbr)
                        continue
                    if nbr not in dist:
                        dist[nbr] = cur_d + 1
                        q.append(nbr)
            return dist, hidden_stops

        primary_dist, _ = _bfs({seed})
        all_starts = {seed} | variants
        full_dist, hidden_stops = _bfs(all_starts)

        ppr_scores: dict[str, float] = {}
        if rank_mode == "ppr":
            ppr_scores = dict(
                run_personalized_pagerank(
                    graph,
                    all_starts,
                    stop_hubs=stop_set,
                    alpha=float(alpha),
                    max_nodes=max(cap * 2, 160),
                    exclude_seeds=False,
                )
            )
            candidate_ids = set(full_dist.keys()) | set(ppr_scores.keys())
        else:
            candidate_ids = set(full_dist.keys())

        allowed_levels = {lv.strip().lower() for lv in (doc_levels or []) if lv and lv.strip()}
        allowed_types = {et.strip().lower() for et in (entity_types or []) if et and et.strip()}

        raw_nodes: list[dict[str, Any]] = []
        for nid in candidate_ids:
            is_seed = nid == seed
            is_var = nid in variants
            var_only = nid not in primary_dist
            hop_val = full_dist.get(nid, max_hops + 1)
            npayload = self._node_payload(
                graph,
                nid,
                hop=hop_val,
                is_seed=is_seed,
                is_variant=is_var,
                variant_only=var_only,
            )
            if ppr_scores:
                npayload["ppr_score"] = round(float(ppr_scores.get(nid, 0.0)), 6)
            if not is_seed and not is_var:
                if allowed_levels and not (allowed_levels & set(npayload["doc_levels"])):
                    continue
                if allowed_types and npayload["entity_type"].lower() not in allowed_types:
                    continue
            raw_nodes.append(npayload)

        if rank_mode == "ppr":
            raw_nodes.sort(
                key=lambda n: (
                    0 if n["is_seed"] else (1 if n["is_variant"] else 2),
                    -float(n.get("ppr_score", 0.0)),
                    n["hop"],
                    -n["degree"],
                    n["id"],
                )
            )
        else:
            raw_nodes.sort(
                key=lambda n: (
                    0 if n["is_seed"] else (1 if n["is_variant"] else 2),
                    n["hop"],
                    -n["degree"],
                    n["id"],
                )
            )
        truncated = len(raw_nodes) > cap
        kept_nodes = raw_nodes[:cap]
        kept_ids = {n["id"] for n in kept_nodes}

        edges_out: list[dict[str, Any]] = []
        for u, v in graph.subgraph(kept_ids).edges():
            if u == v:
                continue
            via_var = (u not in primary_dist) or (v not in primary_dist) or (u in variants) or (v in variants)
            ep = self._edge_payload(graph, str(u), str(v), via_variant=via_var)
            if allowed_levels and ep["doc_levels"] and not (allowed_levels & set(ep["doc_levels"])):
                if not ((u in all_starts) and (v in all_starts)):
                    continue
            edges_out.append(ep)

        # Agregation des documents touches tries par niveau de verite terrain
        file_hits: Counter[str] = Counter()
        for n in kept_nodes:
            for fp in n["file_paths"]:
                file_hits[fp] += 1
        for e in edges_out:
            for fp in e["file_paths"]:
                file_hits[fp] += 1

        impacted_files = [
            {
                "file_path": fp,
                "level": classify_doc_level(fp),
                "hits": hits,
            }
            for fp, hits in file_hits.items()
        ]
        impacted_files.sort(
            key=lambda it: (_DOC_LEVEL_PRIORITY.get(it["level"], 9), -it["hits"], it["file_path"])
        )

        recovered_via_variants = sum(1 for n in kept_nodes if n["variant_only"] and not n["is_variant"])
        return {
            "seed": seed,
            "hops": max_hops,
            "ranking": rank_mode,
            "nodes": kept_nodes,
            "edges": edges_out,
            "impacted_files": impacted_files,
            "summary": {
                "seed": seed,
                "seed_degree": int(graph.degree(seed)),
                "ranking": rank_mode,
                "variants_included": sorted(variants),
                "total_impacted_nodes": len(kept_nodes),
                "total_impacted_edges": len(edges_out),
                "recovered_via_variants_count": recovered_via_variants,
                "truncated": truncated,
                "total_untruncated_nodes": len(raw_nodes),
                "stop_hubs_hidden": sorted(hidden_stops),
            },
        }

    def get_shortest_path(
        self,
        source: str,
        target: str,
        *,
        hide_stop_hubs: bool = True,
        max_paths: int = 3,
    ) -> dict[str, Any]:
        """Trouve les plus courts chemins entre deux entites et les documents ponts."""
        graph = self._ensure_graph_loaded()
        src = self._resolve_node_name(graph, source)
        tgt = self._resolve_node_name(graph, target)
        if src == tgt:
            return {
                "found": True,
                "source": src,
                "target": tgt,
                "length": 0,
                "paths": [[src]],
                "nodes": [self._node_payload(graph, src, hop=0, is_seed=True)],
                "edges": [],
                "bridging_files": [],
                "used_stop_hubs_fallback": False,
            }

        aliases_cfg = load_entity_aliases(self.aliases_path)
        stop_set = set(aliases_cfg.get("stop_hubs") or []) if hide_stop_hubs else set()
        stop_set.discard(src)
        stop_set.discard(tgt)

        sub_nodes = [n for n in graph.nodes() if n not in stop_set]
        sub_g = graph.subgraph(sub_nodes)
        used_fallback = False

        paths: list[list[str]] = []
        try:
            gen = nx.all_shortest_paths(sub_g, src, tgt)
            for p in gen:
                paths.append([str(x) for x in p])
                if len(paths) >= max(1, min(6, int(max_paths))):
                    break
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            paths = []

        if not paths and stop_set:
            used_fallback = True
            try:
                gen = nx.all_shortest_paths(graph, src, tgt)
                for p in gen:
                    paths.append([str(x) for x in p])
                    if len(paths) >= max(1, min(6, int(max_paths))):
                        break
            except (nx.NetworkXNoPath, nx.NodeNotFound):
                paths = []

        if not paths:
            return {
                "found": False,
                "source": src,
                "target": tgt,
                "length": None,
                "paths": [],
                "nodes": [
                    self._node_payload(graph, src, hop=0, is_seed=True),
                    self._node_payload(graph, tgt, hop=0, is_seed=True),
                ],
                "edges": [],
                "bridging_files": [],
                "used_stop_hubs_fallback": used_fallback,
            }

        node_hops: dict[str, int] = {}
        edge_pairs: set[tuple[str, str]] = set()
        for path in paths:
            for idx, nid in enumerate(path):
                if nid not in node_hops or idx < node_hops[nid]:
                    node_hops[nid] = idx
            for i in range(len(path) - 1):
                a, b = sorted((path[i], path[i + 1]))
                edge_pairs.add((a, b))

        nodes_out = [
            self._node_payload(
                graph,
                nid,
                hop=hp,
                is_seed=(nid in (src, tgt)),
            )
            for nid, hp in sorted(node_hops.items(), key=lambda it: (it[1], it[0]))
        ]
        edges_out = [
            self._edge_payload(graph, u, v)
            for u, v in sorted(edge_pairs)
            if graph.has_edge(u, v)
        ]
        file_hits: Counter[str] = Counter()
        for e in edges_out:
            for fp in e["file_paths"]:
                file_hits[fp] += 1
        bridging_files = [
            {"file_path": fp, "level": classify_doc_level(fp), "hits": cnt}
            for fp, cnt in file_hits.items()
        ]
        bridging_files.sort(
            key=lambda it: (_DOC_LEVEL_PRIORITY.get(it["level"], 9), -it["hits"], it["file_path"])
        )

        return {
            "found": True,
            "source": src,
            "target": tgt,
            "length": len(paths[0]) - 1,
            "paths": paths,
            "nodes": nodes_out,
            "edges": edges_out,
            "bridging_files": bridging_files,
            "used_stop_hubs_fallback": used_fallback,
        }

    def list_fragmentation_clusters(
        self,
        *,
        mode: str = "all",
        min_exclusive: int = 1,
        limit: int = 60,
        semantic_threshold: float = 0.91,
    ) -> dict[str, Any]:
        """Detecte et classe les clusters de fragmentation syntaxique (Etage 1) et semantique (Etage 2)."""
        graph = self._ensure_graph_loaded()
        aliases_cfg = load_entity_aliases(self.aliases_path)
        protected = set(aliases_cfg.get("protected_entities") or [])
        canon_map = dict(aliases_cfg.get("canonical_aliases") or {})
        stop_hubs = set(aliases_cfg.get("stop_hubs") or [])
        preferred_targets = set(canon_map.values())

        mode_clean = (mode or "all").strip().lower()
        lim = max(5, min(200, int(limit)))
        min_excl = max(0, int(min_exclusive))

        clusters: list[dict[str, Any]] = []
        same_syn_key: dict[str, str] = {}

        if mode_clean in ("all", "syntactic"):
            for nk, members in self._norm_groups.items():
                eligible = [m for m in members if m in graph and m not in protected]
                if len(eligible) < 2:
                    continue
                for m in eligible:
                    same_syn_key[m] = nk
                with_deg = sorted([(m, int(graph.degree(m))) for m in eligible], key=lambda x: -x[1])
                canonical = pick_canonical_name(with_deg, preferred_targets=preferred_targets)
                canon_nbrs = set(graph.neighbors(canonical))
                other_nbrs: set[str] = set()
                for m, _ in with_deg:
                    if m != canonical:
                        other_nbrs.update(graph.neighbors(m))
                exclusive = other_nbrs - canon_nbrs - set(eligible)
                shared = canon_nbrs & other_nbrs
                if len(exclusive) < min_excl:
                    continue
                clusters.append(
                    {
                        "kind": "syntactic",
                        "key": nk,
                        "canonical": canonical,
                        "variants": [
                            {
                                "id": m,
                                "degree": d,
                                "in_aliases": (m in canon_map),
                            }
                            for m, d in with_deg
                        ],
                        "exclusive_neighbors_lost": len(exclusive),
                        "shared_neighbors_count": len(shared),
                        "total_degree": sum(d for _, d in with_deg),
                        "similarity": 1.0,
                    }
                )

        if mode_clean in ("all", "semantic"):
            names, norm_mat = self._ensure_vdb_entities_loaded()
            if len(names) >= 2 and norm_mat.shape[0] == len(names):
                name_to_idx: dict[str, int] = {}
                for idx, nm in enumerate(names):
                    if nm and nm in graph and nm not in name_to_idx:
                        name_to_idx[nm] = idx

                # Evalue les 700 entites les plus connectees (hors stop_hubs et proteges)
                top_candidates = [
                    str(n)
                    for n, deg in sorted(graph.degree(), key=lambda x: -x[1])
                    if deg >= 2
                    and str(n) in name_to_idx
                    and str(n) not in protected
                    and str(n) not in stop_hubs
                    and len(normalize_entity_key(str(n))) >= 3
                ][:700]

                if top_candidates:
                    cand_indices = [name_to_idx[c] for c in top_candidates]
                    cand_mat = norm_mat[cand_indices]
                    sims = cand_mat @ norm_mat.T
                    seen_pairs: set[tuple[str, str]] = set()
                    thresh = float(semantic_threshold)

                    for row_i, src_name in enumerate(top_candidates):
                        row_sims = sims[row_i]
                        hits = np.where(row_sims >= thresh)[0]
                        src_nk = normalize_entity_key(src_name)
                        src_nbrs = set(graph.neighbors(src_name))
                        for col_j in hits:
                            tgt_name = names[int(col_j)]
                            if (
                                not tgt_name
                                or tgt_name == src_name
                                or tgt_name not in graph
                                or tgt_name in protected
                                or tgt_name in stop_hubs
                            ):
                                continue
                            tgt_nk = normalize_entity_key(tgt_name)
                            if len(tgt_nk) < 3 or src_nk == tgt_nk:
                                continue
                            pair_key = tuple(sorted((src_name, tgt_name)))
                            if pair_key in seen_pairs:
                                continue
                            seen_pairs.add(pair_key)

                            tgt_nbrs = set(graph.neighbors(tgt_name))
                            d_src = int(graph.degree(src_name))
                            d_tgt = int(graph.degree(tgt_name))
                            canon, other = (src_name, tgt_name) if d_src >= d_tgt else (tgt_name, src_name)
                            c_nbrs = src_nbrs if canon == src_name else tgt_nbrs
                            o_nbrs = tgt_nbrs if canon == src_name else src_nbrs
                            exclusive = o_nbrs - c_nbrs - {canon, other}
                            shared = c_nbrs & o_nbrs
                            if len(exclusive) < min_excl:
                                continue
                            score_sim = round(float(row_sims[int(col_j)]), 4)
                            clusters.append(
                                {
                                    "kind": "semantic",
                                    "key": f"{canon} ~ {other}",
                                    "canonical": canon,
                                    "variants": [
                                        {"id": canon, "degree": max(d_src, d_tgt), "in_aliases": (canon in canon_map)},
                                        {"id": other, "degree": min(d_src, d_tgt), "in_aliases": (other in canon_map)},
                                    ],
                                    "exclusive_neighbors_lost": len(exclusive),
                                    "shared_neighbors_count": len(shared),
                                    "total_degree": d_src + d_tgt,
                                    "similarity": score_sim,
                                }
                            )

        clusters.sort(
            key=lambda c: (
                c["exclusive_neighbors_lost"],
                c["shared_neighbors_count"],
                c["total_degree"],
            ),
            reverse=True,
        )

        configured_pending = sum(
            1 for src in canon_map if src in graph and src not in protected
        )
        syntactic_total = sum(1 for c in clusters if c["kind"] == "syntactic")
        semantic_total = sum(1 for c in clusters if c["kind"] == "semantic")

        return {
            "mode": mode_clean,
            "total_clusters": len(clusters),
            "syntactic_clusters_count": syntactic_total,
            "semantic_clusters_count": semantic_total,
            "configured_aliases_count": len(canon_map),
            "configured_aliases_pending": configured_pending,
            "clusters": clusters[:lim],
        }

    def compare_entities(
        self,
        entities: list[str],
        *,
        max_neighbors_per_side: int = 45,
    ) -> dict[str, Any]:
        """Compare 2 a 5 entites cote a cote en separant voisins partages et voisins exclusifs."""
        graph = self._ensure_graph_loaded()
        aliases_cfg = load_entity_aliases(self.aliases_path)
        protected = set(aliases_cfg.get("protected_entities") or [])
        cap = max(10, min(120, int(max_neighbors_per_side)))

        resolved: list[str] = []
        seen: set[str] = set()
        for raw in entities:
            nid = self._resolve_node_name(graph, raw)
            if nid not in seen:
                seen.add(nid)
                resolved.append(nid)
        if len(resolved) < 2:
            raise ValueError("Fournissez au moins 2 entites distinctes a comparer.")

        nbr_sets = [set(graph.neighbors(nid)) - seen for nid in resolved]
        owner_map: dict[str, list[int]] = defaultdict(list)
        for idx, nset in enumerate(nbr_sets):
            for nbr in nset:
                owner_map[nbr].append(idx)

        shared_ids = [nbr for nbr, owners in owner_map.items() if len(owners) >= 2]
        shared_ids.sort(key=lambda n: (-len(owner_map[n]), -graph.degree(n), n))
        shared_ids = shared_ids[:cap]

        exclusive_ids_by_idx: dict[int, list[str]] = {i: [] for i in range(len(resolved))}
        for nbr, owners in owner_map.items():
            if len(owners) == 1:
                exclusive_ids_by_idx[owners[0]].append(nbr)
        for i in exclusive_ids_by_idx:
            exclusive_ids_by_idx[i].sort(key=lambda n: (-graph.degree(n), n))
            exclusive_ids_by_idx[i] = exclusive_ids_by_idx[i][:cap]

        nodes_out: list[dict[str, Any]] = []
        for idx, nid in enumerate(resolved):
            nodes_out.append(
                self._node_payload(graph, nid, hop=0, is_seed=True, role="root", owner_idx=idx)
            )
        for nbr in shared_ids:
            nodes_out.append(
                self._node_payload(graph, nbr, hop=1, role="shared", owner_idx=None)
            )
        for idx, excl_list in exclusive_ids_by_idx.items():
            for nbr in excl_list:
                nodes_out.append(
                    self._node_payload(graph, nbr, hop=1, role="exclusive", owner_idx=idx)
                )

        kept_ids = {n["id"] for n in nodes_out}
        edges_out = [
            self._edge_payload(graph, str(u), str(v))
            for u, v in graph.subgraph(kept_ids).edges()
            if u != v
        ]

        union_all = set().union(*nbr_sets)
        shared_all = [nbr for nbr, owners in owner_map.items() if len(owners) >= 2]
        jaccard = round(len(shared_all) / len(union_all), 4) if union_all else 0.0

        return {
            "entities": [
                {
                    "id": nid,
                    "degree": int(graph.degree(nid)),
                    "protected": nid in protected,
                    "exclusive_neighbors_count": sum(1 for nbr, owners in owner_map.items() if owners == [idx]),
                    "entity_type": str(graph.nodes[nid].get("entity_type") or "UNKNOWN"),
                }
                for idx, nid in enumerate(resolved)
            ],
            "shared_neighbors_count": len(shared_all),
            "jaccard_similarity": jaccard,
            "nodes": nodes_out,
            "edges": edges_out,
        }

    def get_macro_domain_graph(self) -> dict[str, Any]:
        """Agrege le graphe complet par grand domaine D-Bot (~10 super-noeuds)."""
        graph = self._ensure_graph_loaded()
        node_domain: dict[str, str] = {}
        dom_counts: Counter[str] = Counter()
        dom_deg_sum: Counter[str] = Counter()

        for nid, attrs in graph.nodes(data=True):
            fps = _resolve_paths_for_attrs(dict(attrs), self._chunk_rel_map)
            dom = classify_domain(fps[0]) if fps else "Autres"
            node_domain[str(nid)] = dom
            dom_counts[dom] += 1
            dom_deg_sum[dom] += int(graph.degree(nid))

        edge_weights: Counter[tuple[str, str]] = Counter()
        internal_edges: Counter[str] = Counter()
        for u, v in graph.edges():
            du = node_domain.get(str(u), "Autres")
            dv = node_domain.get(str(v), "Autres")
            if du == dv:
                internal_edges[du] += 1
            else:
                a, b = sorted((du, dv))
                edge_weights[(a, b)] += 1

        nodes_out = [
            {
                "id": dom,
                "entity_type": "domain",
                "degree": int(dom_counts[dom]),
                "nodes_count": int(dom_counts[dom]),
                "internal_edges": int(internal_edges[dom]),
                "hop": 0,
                "is_seed": False,
                "description": f"Domaine {dom} : {dom_counts[dom]} entites, {internal_edges[dom]} liens internes.",
                "file_paths": [],
                "doc_levels": [],
                "domain": dom,
            }
            for dom, _ in dom_counts.most_common()
        ]
        edges_out = [
            {
                "source": a,
                "target": b,
                "weight": int(cnt),
                "keywords": f"{cnt} liens inter-domaines",
                "description": f"{cnt} relations reliant {a} et {b}.",
                "file_paths": [],
                "doc_levels": [],
                "via_variant": False,
            }
            for (a, b), cnt in edge_weights.most_common()
        ]

        okf_edges: list[dict[str, Any]] = []
        if self.docs_root is not None and self.docs_root.is_dir():
            okf_edges = extract_okf_dependency_edges(self.docs_root)
            existing_node_ids = {n["id"] for n in nodes_out}
            okf_pair_groups: dict[tuple[str, str], list[str]] = defaultdict(list)
            for oe in okf_edges:
                du = classify_domain(oe["source_rel"])
                dv = classify_domain(oe["target_rel"])
                for missing_dom in (du, dv):
                    if missing_dom not in existing_node_ids:
                        existing_node_ids.add(missing_dom)
                        nodes_out.append(
                            {
                                "id": missing_dom,
                                "entity_type": "domain",
                                "degree": 1,
                                "nodes_count": 0,
                                "internal_edges": 0,
                                "hop": 0,
                                "is_seed": False,
                                "description": f"Domaine OKF {missing_dom} (dependances certifiees).",
                                "file_paths": [],
                                "doc_levels": [],
                                "domain": missing_dom,
                            }
                        )
                if du != dv:
                    a, b = sorted((du, dv))
                    okf_pair_groups[(a, b)].append(f"{oe['source_name']} -> {oe['target_name']}")

            for (a, b), pairs in sorted(okf_pair_groups.items()):
                edges_out.append(
                    {
                        "source": a,
                        "target": b,
                        "weight": len(pairs),
                        "keywords": "OKF depends_on (certifie)",
                        "description": f"Liens OKF depends_on certifies ({len(pairs)}): " + ", ".join(pairs[:6]),
                        "file_paths": [],
                        "doc_levels": ["level1"],
                        "via_variant": False,
                        "certified_okf": True,
                        "okf_pairs": pairs,
                    }
                )

        return {
            "total_graph_nodes": graph.number_of_nodes(),
            "total_graph_edges": graph.number_of_edges(),
            "okf_edges_count": len(okf_edges),
            "okf_dependency_edges": okf_edges,
            "nodes": nodes_out,
            "edges": edges_out,
        }

    def get_aliases_state(self) -> dict[str, Any]:
        """Retourne le contenu courant de entity_aliases.json et les compteurs actifs."""
        cfg = load_entity_aliases(self.aliases_path)
        graph = self._ensure_graph_loaded()
        active_sources = [
            {"source": src, "target": tgt, "source_in_graph": src in graph, "target_in_graph": tgt in graph}
            for src, tgt in cfg["canonical_aliases"].items()
        ]
        return {
            **cfg,
            "active_rules": active_sources,
            "aliases_path": str(self.aliases_path),
        }

    def update_aliases(self, *, action: str, source: str, target: str | None = None) -> dict[str, Any]:
        """Met a jour atomiquement entity_aliases.json (ajout/retrait alias, protection, stop_hub)."""
        cfg = load_entity_aliases(self.aliases_path)
        aliases = dict(cfg["canonical_aliases"])
        protected = set(cfg["protected_entities"])
        stop_hubs = list(cfg["stop_hubs"])

        src = str(source or "").strip()
        tgt = str(target or "").strip() if target is not None else ""
        if not src:
            raise ValueError("Champ 'source' requis.")

        if action == "add_alias":
            if not tgt or src == tgt:
                raise ValueError("Cible 'target' valide et distincte requise pour add_alias.")
            if src in protected:
                raise ValueError(f"'{src}' est protege : retirez la protection avant de le fusionner.")
            aliases[src] = tgt
        elif action == "remove_alias":
            aliases.pop(src, None)
        elif action == "protect":
            aliases.pop(src, None)
            protected.add(src)
        elif action == "unprotect":
            protected.discard(src)
        elif action == "add_stop_hub":
            if src not in stop_hubs:
                stop_hubs.append(src)
        elif action == "remove_stop_hub":
            stop_hubs = [h for h in stop_hubs if h != src]
        else:
            raise ValueError(f"Action alias inconnue : {action}")

        saved = save_entity_aliases(
            {
                "canonical_aliases": aliases,
                "protected_entities": sorted(protected),
                "stop_hubs": stop_hubs,
            },
            self.aliases_path,
        )
        return {**saved, "aliases_path": str(self.aliases_path)}


def run_personalized_pagerank(
    graph: nx.Graph,
    seed_entities: Iterable[str],
    *,
    stop_hubs: Iterable[str] = (),
    alpha: float = DEFAULT_PPR_ALPHA,
    max_nodes: int = 80,
    max_iter: int = 40,
    tol: float = 1e-5,
    exclude_seeds: bool = False,
) -> list[tuple[str, float]]:
    """Calcule Personalized PageRank (P3) sur NetworkX en masquant les stop_hubs."""
    if graph is None or graph.number_of_nodes() == 0:
        return []

    raw_seeds = [str(s) for s in seed_entities if str(s) in graph]
    if not raw_seeds:
        return []

    active_seeds = set(raw_seeds)
    stop_set = {str(h) for h in stop_hubs if h}
    masked_stops = stop_set - active_seeds
    if masked_stops:
        sub_nodes = [n for n in graph.nodes() if n not in masked_stops]
        sub_graph = graph.subgraph(sub_nodes)
    else:
        sub_graph = graph

    if sub_graph.number_of_nodes() == 0:
        return []

    pers = {s: 1.0 / float(len(active_seeds)) for s in active_seeds}
    if sub_graph.number_of_edges() == 0:
        ranked = [(s, float(w)) for s, w in pers.items()]
    else:
        try:
            raw_scores = nx.pagerank(
                sub_graph,
                alpha=max(0.05, min(0.99, float(alpha))),
                personalization=pers,
                max_iter=max(10, int(max_iter)),
                tol=float(tol),
                weight=None,
            )
        except Exception:
            raw_scores = pers
        ranked = [
            (str(nid), float(sc))
            for nid, sc in raw_scores.items()
            if float(sc) > 0.0 and (not exclude_seeds or str(nid) not in active_seeds)
        ]

    ranked.sort(key=lambda kv: (-kv[1], kv[0]))
    return ranked[: max(1, int(max_nodes))]


def select_ppr_seed_entities(
    graph: nx.Graph,
    query: str,
    *,
    explicit_seeds: Iterable[str] | None = None,
    aliases_cfg: Mapping[str, Any] | None = None,
    stop_hubs: Iterable[str] = (),
    limit: int = 8,
) -> list[str]:
    """Selectionne les entites graines du GraphML correspondant a un scenario/requete."""
    if graph is None or graph.number_of_nodes() == 0:
        return []

    cfg = dict(aliases_cfg) if aliases_cfg is not None else load_entity_aliases(DEFAULT_ALIASES_PATH)
    stop_set = {str(h).lower() for h in (stop_hubs or ())} | {
        str(h).lower() for h in (cfg.get("stop_hubs") or [])
    }
    canon_map = dict(cfg.get("canonical_aliases") or {})

    query_str = str(query or "").strip()
    tokens: list[str] = []
    seen_tok: set[str] = set()
    if explicit_seeds:
        for item in explicit_seeds:
            t = str(item or "").strip()
            if len(t) >= 2 and t.lower() not in seen_tok and t.lower() not in _PPR_STOPWORDS:
                seen_tok.add(t.lower())
                tokens.append(t)
    for m in _PPR_TOKEN_RE.finditer(query_str):
        t = m.group(0).strip(".,:/-")
        tl = t.lower()
        if len(t) >= 2 and tl not in seen_tok and tl not in _PPR_STOPWORDS:
            seen_tok.add(tl)
            tokens.append(t)

    if not tokens:
        return []

    node_list = [str(n) for n in graph.nodes()]
    scored: list[tuple[int, int, str]] = []
    for node in node_list:
        nl = node.lower()
        if nl in stop_set:
            continue
        match_score = 0
        for tok in tokens:
            tl = tok.lower()
            if nl == tl:
                match_score += 120
            elif len(tl) >= 4 and tl in nl:
                match_score += 40
            elif len(nl) >= 4 and nl in query_str.lower():
                match_score += 35
        if match_score > 0:
            deg = int(graph.degree(node))
            scored.append((match_score, deg, node))

    scored.sort(key=lambda row: (-row[0], -row[1], len(row[2]), row[2]))
    chosen: list[str] = []
    chosen_set: set[str] = set()
    cap = max(1, int(limit))
    for _, _, node in scored:
        if node not in chosen_set:
            chosen.append(node)
            chosen_set.add(node)
            canon = canon_map.get(node)
            if canon and canon in graph and canon not in chosen_set and canon.lower() not in stop_set:
                chosen.append(canon)
                chosen_set.add(canon)
        if len(chosen) >= cap:
            break
    return chosen[:cap]


def _extract_chunk_ids(entry: object) -> list[str]:
    if isinstance(entry, dict):
        raw = entry.get("chunk_ids")
        if isinstance(raw, list):
            return [str(cid) for cid in raw if cid]
    if isinstance(entry, list):
        return [str(cid) for cid in entry if cid]
    return []


def retrieve_ppr_impact_chunks(
    query: str,
    graph: nx.Graph,
    entity_chunks_map: Mapping[str, Any] | None,
    text_chunks_map: Mapping[str, Any] | None,
    *,
    seed_entities: Iterable[str] | None = None,
    aliases_cfg: Mapping[str, Any] | None = None,
    stop_hubs: Iterable[str] = (),
    limit: int = 20,
    alpha: float = DEFAULT_PPR_ALPHA,
    skip_images: bool = True,
    image_exts: Iterable[str] = DEFAULT_IMAGE_EXTS,
) -> list[dict[str, Any]]:
    """Remonte les chunks pertinents via Personalized PageRank multi-sauts (P3)."""
    if (
        graph is None
        or graph.number_of_nodes() == 0
        or entity_chunks_map is None
        or text_chunks_map is None
    ):
        return []

    cfg = dict(aliases_cfg) if aliases_cfg is not None else load_entity_aliases(DEFAULT_ALIASES_PATH)
    effective_stops = set(cfg.get("stop_hubs") or []) | set(stop_hubs or ()) | {"D-Bot V1", "D-Bot V1.x", "RobStride"}

    seeds = select_ppr_seed_entities(
        graph,
        query,
        explicit_seeds=seed_entities,
        aliases_cfg=cfg,
        stop_hubs=effective_stops,
        limit=8,
    )
    if not seeds:
        return []

    seed_set = set(seeds)
    ppr_entities = run_personalized_pagerank(
        graph,
        seeds,
        stop_hubs=effective_stops,
        alpha=alpha,
        max_nodes=60,
        exclude_seeds=False,
    )
    if not ppr_entities:
        return []

    exts = frozenset(ext.lower() for ext in image_exts) if skip_images else frozenset()
    chunk_scores: defaultdict[str, float] = defaultdict(float)
    chunk_sources: defaultdict[str, list[str]] = defaultdict(list)

    for entity_id, ent_score in ppr_entities:
        ec_entry = entity_chunks_map.get(entity_id)
        chunk_ids = _extract_chunk_ids(ec_entry)
        if not chunk_ids:
            continue
        # Favorise legerement la decouverte multi-sauts par rapport au seul noeud graine
        hop_mult = 0.7 if entity_id in seed_set else 1.0
        contrib = float(ent_score) * hop_mult / float(max(1, len(chunk_ids[:8])))
        for cid in chunk_ids[:8]:
            chunk_scores[cid] += contrib
            if entity_id not in chunk_sources[cid] and len(chunk_sources[cid]) < 4:
                chunk_sources[cid].append(entity_id)

    results: list[dict[str, Any]] = []
    for cid, ppr_val in chunk_scores.items():
        tc = text_chunks_map.get(cid)
        if not isinstance(tc, Mapping):
            continue
        content = str(tc.get("content") or "")
        if not content.strip():
            continue
        file_path = str(tc.get("file_path") or "source_inconnue")
        if exts and os.path.splitext(file_path)[1].lower() in exts:
            continue
        lvl_rank = -_DOC_LEVEL_PRIORITY.get(classify_doc_level(file_path), 9)
        results.append(
            {
                "chunk_id": str(cid),
                "id": str(cid),
                "content": content,
                "file_path": file_path,
                "full_doc_id": str(tc.get("full_doc_id") or ""),
                "ppr_score": round(float(ppr_val), 6),
                "ppr_entities": chunk_sources.get(cid, []),
                "exact_hits": 0,
                "_lvl_rank": lvl_rank,
            }
        )

    results.sort(key=lambda item: (item["ppr_score"], item.pop("_lvl_rank", 0)), reverse=True)
    for item in results:
        item.pop("_lvl_rank", None)
    return results[: max(1, int(limit))]


def retrieve_ppr_chunks_from_lightrag(
    rag: Any,
    query: str,
    *,
    limit: int = 20,
    alpha: float = DEFAULT_PPR_ALPHA,
    skip_images: bool = True,
    image_exts: Iterable[str] = DEFAULT_IMAGE_EXTS,
    seed_entities: Iterable[str] | None = None,
) -> list[dict[str, Any]]:
    """Extrait sans IO disque des chunks multi-sauts via le graphe NetworkX deja charge par LightRAG."""
    try:
        graph_storage = getattr(rag, "chunk_entity_relation_graph", None)
        graph = getattr(graph_storage, "_graph", None)
        ec_map = getattr(getattr(rag, "entity_chunks", None), "_data", None)
        tc_map = getattr(getattr(rag, "text_chunks", None), "_data", None)
        if graph is None or ec_map is None or tc_map is None:
            return []
        return retrieve_ppr_impact_chunks(
            query,
            graph,
            ec_map,
            tc_map,
            seed_entities=seed_entities,
            limit=limit,
            alpha=alpha,
            skip_images=skip_images,
            image_exts=image_exts,
        )
    except Exception:
        return []
