---
type: reference
title: Architecture Technique du D-Bot Graph RAG
subsystem: rag
status: active
updated: 2026-12-25
depends_on:
  - ./01_Guide_Principal_RAG.md
  - ./STUDY_Etude_Marche_RAG_Open_Source_20261214.md
  - ../../../Code/rag/rag_runtime.py
  - ../../../Code/rag/mcp_lightrag_server.py
  - ../../../Code/rag/migrate_embeddings.py
  - ../../../Code/rag/ask_rag.py
  - ../../../Code/rag/agent_indexing.py
  - ../../../Code/rag/rag_lexical_bm25.py
  - ../../../Code/rag/rag_graph_explorer.py
---

# 🏗️ Architecture Technique du D-Bot RAG

Ce document détaille le fonctionnement "sous le capot" du système pour assurer sa pérennité technique.

![Vue vulgarisée complète du système RAG D-Bot](./media/architecture_globale_rag_dbot_vulgarisee.svg)

---

## 📑 Sommaire

- [1. Pourquoi cette Architecture ?](#1-pourquoi-cette-architecture-)
- [2. Les 3 Couches de Recherche](#2-les-3-couches-de-recherche)
- [3. Le Serveur MCP et le CLI](#3-le-serveur-mcp-et-le-cli)
- [4. Performance et Matériel](#4-performance-et-matériel)
- [5. Logique d'Indexation, OKF, Autorité & Impact](#5-logique-dindexation-okf-autorité--impact)
- [6. Capacités Multimodales & Pistes d'Évolution](#6-capacités-multimodales--pistes-dévolution)

---

## 1. Pourquoi cette Architecture ?

### Le problème du RAG classique pour D-Bot
Un RAG vectoriel classique (Qdrant ou LanceDB seul) répond bien à "qu'est-ce que dit la doc sur les bras ?", mais est **aveugle aux relations de cause à effet** entre documents différents. Si [DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/01_Mecanique_et_Chassis/Torse_et_Bassin/DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md) indique une évolution de masse du torse, et que [STUDY_Calculs_FEA_Bride_Epaule_RS04.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Calculs_FEA_Bride_Epaule_RS04.md) ou [DOSSIER_TECHNIQUE_Calculs_FEA_Torse_et_Bassin.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/01_Mecanique_et_Chassis/Torse_et_Bassin/DOSSIER_TECHNIQUE_Calculs_FEA_Torse_et_Bassin.md) vérifie la tenue mécanique des brides et du waist, un RAG purement vectoriel ne modélise pas cette chaîne de dépendance.

### La solution : LightRAG (Graph RAG)
LightRAG combine deux types de mémoire :
1. **Vectorielle** : Recherche par similarité sémantique.
2. **Graphe de connaissances** : Relations entité → entité.

Lors de l'indexation, le système extrait des **entités** (composants, masses, couples, vitesses...) et leurs **relations** (impacte, limite, requiert, détermine...). Ces relations sont stockées dans un graphe qui permet des analyses d'impact croisées.

```
Exemple de graphe extrait de votre documentation :

[Bras Robot] ──pèse──> [1.2 kg]
[Masse Bras]  ──contribue_à──> [Masse Totale Robot]
[Masse Totale]──détermine──> [Couple Requis Cheville]
[Couple Requis]──limite──> [Vitesse de Course Max]
[Vitesse Course]──contraint──> [Moteur Genou RS06]
```

---

## 2. Les 3 Couches de Recherche

Le système utilise une architecture dite **"Pipeline de Recherche Avancé"** en 3 étapes :

1.  **Couche Sémantique (Vecteurs)** : 
    - Utilise `Qwen/Qwen3-Embedding-0.6B-Q` (`Qdrant/Qwen3-Embedding-0.6B-onnx`, INT8 CPU, fenêtre **`32K` tokens**, `1024d`, `1.12 Go`, repli legacy sur `intfloat/multilingual-e5-large`), téléchargé de façon fiable via `HF_HUB_DISABLE_XET=1`.
    - Applique le formatage asymétrique (`supports_asymmetric=True` : préfixe `Instruct:` lorsque `context == "query"` via `rag_runtime.format_embed_inputs()`), évitant toute troncature sur les chunks `1600` tokens (`100.0 % Pre R@20` / `Post R@5`, `0.854 MRR@10` sur le benchmark D-Bot M1 Max documenté dans [STUDY_Etude_Marche_RAG_Open_Source_20261214.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Annexes/Outils_de_Travail/RAG/STUDY_Etude_Marche_RAG_Open_Source_20261214.md)).
    - Trouve les passages qui partagent le même sens que la question tout en conservant le double stockage attendu par LightRAG (`matrix` float32 dans NanoVectorDB + champ par ligne `"vector"` compressé `Float16 + zlib + Base64` pour `get_vectors_by_ids()`).

2.  **Couche Structurelle (Graphe de Connaissances), Rappel Lexical (`BM25 + RRF`) & `Personalized PageRank` (`P3`)** :
    - Utilise les relations `ENTITY -> RELATION -> ENTITY` extraites par le LLM pour relier des informations entre fichiers différents.
    - Complétée par **`rag_lexical_bm25.py` (`SQLite FTS5` + fusion `RRF`, implémentation `P2`)** : index `lexical_bm25_fts5.sqlite` synchronisé automatiquement sur `(mtime_ns, size)` de `kv_store_text_chunks.json` (`< 5 ms`, `0` LLM), garantissant l'entrée des identifiants alphanumériques exacts (`91292A118`, `0x7005`, `RS-06`, symboles code) dans le pool `<= 20` soumis au reranker.
    - Enrichie pour l'analyse d'impact et les requêtes multi-sauts par **`rag_graph_explorer.py` (`run_personalized_pagerank` / `retrieve_ppr_chunks_from_lightrag`, implémentation `P3`)** : propagation `nx.pagerank` (`alpha=0.85`, `0` LLM, `~183 ms` sur graphe en RAM / `267,6 ms` sur `get_blast_radius` chaud à `3–4` sauts sur `18 080` nœuds / `31 744` arêtes) après résolution `canonical_aliases` et masquage des `stop_hubs` (`entity_aliases.json`), fusionnée par RRF dans `rag_analyze_impact` MCP, `ask_rag.py --ppr` et `/api/graph/blast-radius?ranking=ppr&hops=3..4`.

3.  **Couche de Raffinement (Reranking Local Borné)** :
    - Utilise `BAAI/bge-reranker-v2-m3-int8` (`8192` tokens, multilingue FR/identifiants techniques, repli automatique `BAAI/bge-reranker-base`) via `fastembed` (`TextCrossEncoder`).
    - Trie localement au plus **`20` meilleurs candidats hybrides** (`DEFAULT_RERANK_POOL_SIZE`, `batch_size=1`, `8` threads CPU). Dans `mcp_lightrag_server.py` comme dans `ask_rag.py` (`_build_search_only_param()` et `_bounded_rerank_pool_size()`), le reranking interne non borné de LightRAG est désactivé en `--search-only` / `antigravity` (`enable_rerank=False`) afin de ne jamais évaluer `100+` chunks fusionnés avant sélection.

---

## 3. Le Serveur MCP et le CLI

C'est le "pont" entre le RAG et vos interfaces (Antigravity, Kilo Code, Unsloth Studio, CLI shell).

### Caractéristiques de l'implémentation :
- **Mode Context-Only & Routage Hybride à Deux Vitesses (`Index` vs `QA/Audit`)** : Avec `--search-only` (CLI) ou `llm_mode='antigravity'` (MCP explicite), l'extracteur lexical déterministe (`rag_runtime.extract_lexical_keywords`) injecte `hl_keywords` et `ll_keywords` pour interroger le graphe sans appel LLM (`0 Go` RAM GPU). En mode par défaut (`--provider auto` et MCP `llm_mode='auto'`) :
  - **Indexation** (`index_docs.py`, `rag_index_document`) : **`8` modèles Gemini Free Tier non-lite** -> **`Ollama qwen4:35b-a3b-dflash2-nvfp4`** (`0` crédit `1min.ai`).
  - **QA rapide & Audit rapide** (`ask_rag.py`, `check_integrity.py`, `rag_search`, `rag_analyze_impact`, `rag_audit_integrity`) : **cascade courte Gemini `-lite`** (`3.1-flash-lite` -> `3.5-flash-lite` -> `flash-lite-latest`, `timeout >= 10 s`, retry sans `thinking_config`) -> **`1min.ai` (`mistral-small-2603`)** -> **`Ollama gemma4:26b`** (sinon `qwen4:35b-a3b-dflash2-nvfp4` / Unsloth / OpenRouter, puis repli `antigravity` sous MCP `auto`).
- **Indexation Directe par Agent Antigravity (`rag_prepare_agent_index` + `rag_commit_agent_index` / `agent_indexing.py`)** : permet à Antigravity d'indexer sans appel LLM tiers (`0` Gemini, `0` `1min.ai`, `0` Ollama) en 3 temps : découpage exact Tiktoken (`1600/150`) + routage de thinking (`effort_profile="balanced"` : `flash` sur texte courant, `inherit` sur Niveau 1 / PDF / images VLM, **jamais `extra_high`**), extraction canonique `<|#|>...<|COMPLETE|>` (et lecture visuelle directe des `.png`/`.jpg`), puis linter bloquant et replay déterministe (`ReplayAgentLLM` + résumeur dédupliquant sans LLM) dans le vrai `LightRAG.ainsert()`.
- **Traçabilité `ModelExecutionTracker`** : Chaque retour Python (`ask_rag.py`, `check_integrity.py`, `index_docs.py`) et MCP (`Trace Moteur RAG`) affiche explicitement le fournisseur, le modèle exact utilisé et les bascules éventuelles.
- **Async/Sync Parity** : Le moteur d'embedding est forcé en `async` pour garantir la compatibilité avec la boucle d'événements de LightRAG 1.4+.
- **Failsafe (Mode Naive)** : Si la recherche graphe (`hybrid`/`local`/`global`) échoue ou ne remonte aucun extrait, le moteur bascule automatiquement en recherche vectorielle `naive` + reranking (code de sortie `0`).
- **Cycle de vie mémoire MCP (`mcp_lightrag_server.py` + `agent_indexing.py`)** : Lors d'un changement disque externe ou d'un déchargement d'inactivité (`release_idle_resources()`), `_teardown_rag_instance()` purge d'éventuels drapeaux `storage_updated` obsolètes (`_discard_stale_storage_dirty_flags()`) et appelle impérativement **`finalize_share_data()`** après `finalize_storages()` pour vider `_shared_dicts` / `_init_flags` de LightRAG (empêchant la réécriture d'anciens dictionnaires RAM sur une base mise à jour hors-processus). `RAG_WATCH_FILES` surveille notamment `indexed_files.json`, `kv_store_doc_status.json`, `kv_store_full_docs.json`, `kv_store_llm_response_cache.json`, `vdb_chunks.json` et `graph_chunk_entity_relation.graphml`.
- **Filtrage sélectif `RAG_SKIP_IMAGES`** : Ne filtre que les images raster (`IMAGE_EXTS`), sans jamais masquer les schémas `.svg` XML ni les manuels `.pdf`.

---

## 4. Performance et Matériel
- **CPU** : L'embedding (`Qwen/Qwen3-Embedding-0.6B-Q`, `8` threads ONNX, `batch_size=1`, `~170 ms`/requête après chargement `0.51 s`) et le Reranking (`BAAI/bge-reranker-v2-m3-int8`, `batch_size=1`, `pool=20`) tournent localement sur Apple Silicon (`~13 à 17 s` de bout en bout en `--search-only` / MCP avec reranking ONNX INT8 complet).
- **GPU Unifié (Ollama MLX)** :
  - Indexation graphe & Vision (`OLLAMA_MODEL`) : **`qwen4:35b-a3b-dflash2-nvfp4`** (`~27 Go` VRAM, `think=False`, `num_ctx=16384`), garantissant `0` erreur de délimiteur `<|#|>` LightRAG sur Apple Silicon.
  - QA & Audit rapides (`OLLAMA_QA_MODEL` / `OLLAMA_AUDIT_MODEL`) : **`gemma4:26b`** (`16 Go` disque, `18,28 GiB` VRAM, `1,12 s` moy., `0,43 s` TTFT, `2,55×` plus rapide que l'ancien `qwen3.8:27b-mlx`, avec repli sur `qwen4:35b-a3b-dflash2-nvfp4` s'il est absent). Démarré uniquement en cas de repli cloud et déchargé (`keep_alive=0`) en fin de session gérée.
- **RAM Graphe** : Le graphe en mémoire consomme environ 500 Mo à 1 Go selon la taille de la base.

---

## 5. Logique d'Indexation, OKF, Autorité & Impact

### 1. Logique d'Indexation & Gestion Énergie (`index_docs.py`, `rag_chunking.py`, `rag_power.py`)
- **Découpage & Sections Virtuelles** : chunks de `1600` tokens / chevauchement `150` tokens + découpage virtuel par section `##` (permettant `--incremental-sections` pour ne ré-indexer que la section modifiée).
- **Gleaning adaptatif & Fusion hubs** : `--gleaning-mode adaptive` (`G1` sur Niveau 1/2, PDF et SVG ; `G0` sur standard) et `--summary-mode deterministic` (`0` appel LLM lors des fusions hubs), insérés par lots de `--batch-size 8`.
- **Énergie & Nuit** : anti-veille `caffeinate -i -m -s` actif par défaut, Mode Nuit (`--sleep-after` / `POST /api/power/night-mode`), et tâche planifiée **`Nightly RAG Reindex`** à `00:00 Europe/Paris` (strictement incrémentale `--update --provider auto`).

### 2. Couche OKF (`rag_okf.py`) & Autorité Bi-Temporelle (`rag_authority.py`)
- **Frontmatter YAML OKF** : `type`, `updated`, `cad_version`, `depends_on`, génération déterministe de catalogues `index.md` (`0` LLM, `INDEX.md` manuels protégés), et 3 familles de statuts : `active`, `archived` (exclu du RAG) et `historical` / `frozen` (figé, consultable mais exclu des mises à jour d'impact).
- **Pondération d'Autorité** : `Niveau 0 CAO (+0.08)` > `Niveau 1 Actif (+0.05)` > `Étude récente (+0.03)` > `Historique figé (-0.03 à -0.05)` > `Dérive CAO (-0.04)` > `Étude supplantée (-0.12)`.

### 3. File d'Impact Persistante (`rag_impact_check.py`, `impact_rules.yaml` & Pre-Commit)
- **Mémoire des rafales multi-modifications** : compare `Git` (depuis `baseline_commit` acquitté dans `.rag_impact_state.json`) avec le graphe inversé OKF `depends_on` et `Code/rag/impact_rules.yaml` (`0` LLM, `~1 s`).
- **4 Parades intégrées** : filtre les retouches rédactionnelles (`cosmetic_prose_only`), protège les documents `status: historical` / `frozen`, regroupe par lot (`updated_in_batch`) avec acquittement SHA-256 (`pair` / `source` / `all`), et lève `FEA_REVALIDATION_REQUIRED` sur les changements structurels CAO.
- **Intégration continue** : hook consultatif non bloquant `--staged --warn-only` dans `Code/security/git_hook_pre_commit.py` et carte dédiée dans l'onglet *Parite CAO / BOM / SVG* de `rag_monitor_ui.py` (`GET /api/impact/status`, `POST /api/impact/ack`).

---

## 6. Capacités Multimodales & Pistes d'Évolution
- **Vision Images Raster (Implémentée)** : Analyse technique des `.png`, `.jpg`, `.jpeg`, `.webp` par VLM (cascade Gemini VLM `GEMINI_VLM_CASCADE` puis repli local Ollama `qwen4:35b-a3b-dflash2-nvfp4`) dans `index_docs.py` et `rag_index_document`.
- **Schémas Vectoriels `.svg` (Implémentée)** : Extraction XML structurée sécurisée (`defusedxml`) des balises `<title>`, `<desc>`, `<text>` et `<tspan>` groupées par panneau `<g>`, ignorant `<defs>`, `<style>` et géométrie brute.
- **Migration Vectorielle sans LLM (`migrate_embeddings.py`)** : Ré-encode atomiquement `vdb_chunks.json`, `vdb_entities.json` et `vdb_relationships.json` sous `IndexingFileLock` + `CaffeinateGuard` avec reprise sur checkpoints (tranches de `250` vecteurs) sans appel LLM ni ré-extraction GraphML, en générant à la fois la matrice `float32` et le champ compressé `row["vector"]` (`Float16 + zlib + Base64`, mode rapide `--repair-compressed-vectors` sans recalcul ONNX).
- **Purge & Intégrité du Graphe (Implémentée)** : Suppression synchronisée des reliquats archivés/supprimés avec protection contre les collisions d'homonymes (`README.md`, `__init__.py`) et identifiant canonique `doc-<md5>`.
- **Feuille de route d'évolution SOTA 2026 (`P1`–`P4`)** : **`P1` Implémentée (`2026-12-15`)** via `Qwen/Qwen3-Embedding-0.6B-Q` (`32K` tokens, `1024d`) ; **`P2` Implémentée (`2026-12-16`)** via [rag_lexical_bm25.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_lexical_bm25.py) (`SQLite FTS5` BM25 + RRF dans `ask_rag.py` et `mcp_lightrag_server.py`) ; **`P3` Implémentée (`2026-12-16`)** via [rag_graph_explorer.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_graph_explorer.py) (`Personalized PageRank` multi-sauts sur GraphML avec masquage `stop_hubs`, fusion RRF dans `rag_analyze_impact` MCP / `ask_rag.py --ppr` et `/api/graph/blast-radius?ranking=ppr&hops=3..4`) ; restant à instruire : `P4` repli `MinerU` / `RAG-Anything` pour les PDF complexes (détails dans [STUDY_Etude_Marche_RAG_Open_Source_20261214.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Annexes/Outils_de_Travail/RAG/STUDY_Etude_Marche_RAG_Open_Source_20261214.md)).
