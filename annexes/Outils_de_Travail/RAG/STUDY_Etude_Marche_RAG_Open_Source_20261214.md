---
type: study
title: Étude de Marché RAG Open Source 2026 & Propositions d'Évolution D-Bot
subsystem: rag
status: active
updated: 2026-12-16
depends_on:
  - ./04_Architecture_Technique.md
  - ./STUDY_Benchmarks_Indexation_RAG_20261121.md
  - ../../../Code/rag/rag_runtime.py
  - ../../../Code/rag/index_docs.py
  - ../../../Code/rag/migrate_embeddings.py
  - ../../../Code/rag/mcp_lightrag_server.py
  - ../../../Code/rag/ask_rag.py
  - ../../../Code/rag/rag_lexical_bm25.py
  - ../../../Code/rag/rag_graph_explorer.py
---

# Étude de Marché RAG Open Source 2026 & Propositions d'Évolution D-Bot

> **Statut** : Étude comparative active (`Niveau 2 — STUDY`)  
> **Date d'analyse** : `2026-12-14`  
> **Périmètre** : Positionnement de l'architecture **D-Bot Graph RAG** (`Code/rag/`) face à l'état de l'art open source fin 2026 (moteurs GraphRAG, plateformes locales MCP, parsing multimodal, embeddings et rerankers), et feuille de route d'évolution incrémentale sans refonte destructive.

---

## 📑 Sommaire

- [1. Cahier des Charges et Besoins Spécifiques de D-Bot](#1-cahier-des-charges-et-besoins-spécifiques-de-d-bot)
- [2. État de l'Art Open Source Fin 2026](#2-état-de-lart-open-source-fin-2026)
  - [2.1 Moteurs GraphRAG](#21-moteurs-graphrag)
  - [2.2 Plateformes Complètes et Moteurs Locaux IDE](#22-plateformes-complètes-et-moteurs-locaux-ide)
  - [2.3 Briques Unitaires SOTA 2026](#23-briques-unitaires-sota-2026)
- [3. Comparatif Direct D-Bot RAG vs État de l'Art](#3-comparatif-direct-d-bot-rag-vs-état-de-lart)
- [4. Diagnostic Sans Concession](#4-diagnostic-sans-concession)
  - [4.1 Avantages Uniques de Notre Architecture](#41-avantages-uniques-de-notre-architecture)
  - [4.2 Limites Actuelles Face au Marché 2026](#42-limites-actuelles-face-au-marché-2026)
- [5. Propositions Concrètes d'Évolution](#5-propositions-concrètes-dévolution)
- [6. Synthèse et Arbitrage Stratégique](#6-synthèse-et-arbitrage-stratégique)
- [7. Benchmark Empirique d'Embeddings sur M1 Max](#7-benchmark-empirique-dembeddings-sur-m1-max)

---

## 1. Cahier des Charges et Besoins Spécifiques de D-Bot

Un RAG générique orienté « recherche dans des PDF d'entreprise » ne couvre pas les contraintes d'ingénierie robotique de D-Bot (~425 fichiers actifs sur station MacBook Pro M1 Max `64 Go`). Le moteur documentaire doit satisfaire simultanément 6 exigences :

1. **Raisonnement multi-sauts inter-documents** : relier une variation de masse CAO (`Torse-123 v54`), un couple moteur (`RS-04`, `RS-06`), un bus (`CAN-FD`, registres `0x7005`) et une nomenclature McMaster-Carr (`91292A118`).
2. **Précision lexicale exacte sur identifiants alphanumériques** : éviter toute confusion entre `RS-04` et `RS-05`, préserver les cotes millimétriques, tolérances `H7` et codes à 9 caractères.
3. **Gouvernance documentaire et vérité terrain bi-temporelle** : hiérarchiser `Niveau 0 CAO` (`SYNTHESE_METROLOGIQUE_`) > `Niveau 1 Actif` (`FINAL_`, `DOSSIER_TECHNIQUE_`) > `STUDY_` récente > `STUDY_` supplantée / `historical` / `archived`, et signaler les dérives `cad_version`.
4. **Incrémentalité fine à coût nul ou quasi nul** : absorber des éditions en rafale sans ré-indexer un document entier lorsqu'une seule section `##` change, tout en traquant les impacts aval.
5. **Multimodalité hétérogène** : Markdown FR, code source (Python, C++, Rust), manuels PDF constructeurs (tableaux denses), schémas vectoriels `.svg` et captures CAO `.png`.
6. **Exploitation IDE via MCP sans saturation mémoire** : exposer `dbot-rag` à Antigravity et Kilo Code avec un mode lecture pure à `0 Go` de RAM GPU (`--search-only` / `llm_mode="antigravity"`), laissant la mémoire unifiée disponible pour Fusion 360, MuJoCo et les modèles locaux (`qwen4:35b-a3b-nvfp4`, `gemma4:26b`).

---

## 2. État de l'Art Open Source Fin 2026

### 2.1 Moteurs GraphRAG

| Solution | Architecture centrale | Forces majeures | Limites face aux besoins D-Bot |
| :--- | :--- | :--- | :--- |
| **LightRAG** *(HKUDS — notre socle)* | Graphe entités/relations + vecteurs en recherche duale (`local` / `global` / `hybrid`), API `ainsert` incrémentale | Excellent compromis coût/latence/qualité sur *GraphRAG-Bench*, mises à jour incrémentales natives, écosystème très actif | Moins performant que HippoRAG 2 sur les chaînes à 3–4 sauts ; aucune gouvernance OKF ni contrôle CAO natif |
| **Microsoft GraphRAG** & **LazyGraphRAG** | GraphRAG v1 : clustering Leiden + résumés hiérarchiques ; LazyGraphRAG : graphes statistiques à l'indexation et calcul LLM différé à la requête | Référence absolue sur les synthèses thématiques macro de corpus entiers | GraphRAG v1 est en maintenance et très coûteux à ré-indexer ; LazyGraphRAG reporte le coût et la latence sur chaque requête |
| **HippoRAG 2** *(OSU NLP)* | Graphe de connaissances + **Personalized PageRank (PPR)** inspiré de la mémoire hippocampique | État de l'art open source sur le multi-hop profond (MuSiQue, HotpotQA) sans génération lourde de rapports de communautés | Moins adapté tel quel à l'ingestion incrémentale par section `##` et aux formats mixtes SVG/code |
| **FastGraphRAG** *(CircleMind)* | Graphe léger + algorithmes PPR à l'inférence | Rapide, modulaire et simple à embarquer en Python | Trop minimaliste (pas d'UI, pas de parsing avancé, très dépendant du schéma d'entités) |
| **Graphiti** *(Zep)* | Graphe de connaissances **bi-temporel** natif (`t_valid` / `t_invalid`) pour mémoire d'agents | Latence `< 300 ms`, gestion native de l'invalidation temporelle des faits | Conçu pour la mémoire épisodique/conversationnelle en continu plutôt que pour des dossiers CAO/BOM statiques |
| **Cognee** | Pipeline ECL piloté par ontologies typées (OWL / schémas stricts) + vecteurs (LanceDB / Qdrant) | Contrôle déterministe du schéma et traçabilité réglementaire forte | Coût de maintenance élevé des ontologies sur un projet R&D qui évolue vite |
| **HyperGraphRAG** | Hyperarêtes reliant `n >= 2` entités simultanément (au-delà des arêtes binaires `A -> B`) | Capture fidèlement des règles multi-contraintes (moteur + tension + température + charge) | Encore jeune / académique pour un outillage quotidien d'atelier |

### 2.2 Plateformes Complètes et Moteurs Locaux IDE

| Solution | Positionnement | Forces | Limites pour D-Bot |
| :--- | :--- | :--- | :--- |
| **QMD** *(Tobi Lütke)* | Moteur local-first dédié au **Markdown + MCP** (SQLite `FTS5` BM25 + `sqlite-vec` + RRF + reranker LLM local + expansion HyDE) | Zéro Docker, fichier SQLite unique, excelle sur les identifiants exacts via BM25 + intégration MCP très légère | Aucun graphe de connaissances, aucune analyse d'impact inter-fichiers, pas de PDF/SVG/VLM |
| **PageIndex** *(VectifyAI)* | **RAG sans vecteurs** construit sur un arbre hiérarchique du document navigué par raisonnement LLM | Scores record sur documents techniques/financiers longs sans erreur de découpage | Appels LLM itératifs à chaque requête (coût/latence incompatibles avec une recherche `0 Go` RAM) |
| **RAGFlow** *(Infiniflow)* | Plateforme tout-en-un Docker avec analyse de mise en page profonde, OCR et extraction de tableaux | Interface visuelle complète, référence pour les PDF scannés et tableaux complexes | Monolithe Docker lourd (`>= 2–4 Go` VM sur macOS), difficile à coupler à une parité CAO JSON ou à des hooks Git |
| **Onyx** *(ex-Danswer)* | Moteur de recherche d'entreprise (connecteurs Slack, Drive, Jira, ACL, BM25 + vecteurs + reranking) | Connecteurs SaaS et gestion des permissions prêts à l'emploi | Surdimensionné pour un poste solo M1 Max, sans graphe ni gouvernance CAO |
| **Kotaemon** | Interface locale de QA documentaire avec citations visuelles | Très propre pour la lecture PDF et l'inspection des sources | Orienté consultation humaine plutôt que pilotage d'ingénierie / MCP IDE |

### 2.3 Briques Unitaires SOTA 2026

- **Parsing PDF** : **Docling** (IBM, licence MIT, CPU-friendly — utilisé dans D-Bot) reste la valeur sûre en licence permissive. **MinerU** (OpenDataLab) domine sur les PDF scientifiques denses, équations et tableaux complexes (optimisé GPU), tandis que **Marker** privilégie le débit brut.
- **Multimodal sur LightRAG** : **RAG-Anything** (HKUDS) se greffe directement par-dessus le cœur LightRAG pour traiter tableaux, formules et figures dans le graphe.
- **Modèles d'Embedding** : **`intfloat/multilingual-e5-large`** (`512` tokens max, dense seul) est aujourd'hui dépassé par **`BAAI/bge-m3`** (`8192` tokens, **dense + sparse lexical + multi-vecteur ColBERT**) et **`Qwen3-Embedding` (`0.6B` / `4B` / `8B`)** (`32K` tokens, référence MTEB sur le code et le multilingue).
- **Modèles de Reranking** : **`BAAI/bge-reranker-v2-m3`** (`8192` tokens, déjà déployé en `int8` dans D-Bot depuis le `13/12/2026`) demeure le meilleur compromis vitesse/précision CPU ; **`Qwen3-Reranker` (`0.6B` / `4B` / `8B`)** (`32K` tokens) va plus loin sur le raisonnement complexe et le code, au prix d'une inférence LLM plus coûteuse.
- **Bases vectorielles** : **Qdrant** (Rust) s'est imposé comme standard modulaire pour combiner recherche dense + sparse (BM25/SPLADE) + filtrage strict sur métadonnées (`subsystem`, `status`, `niveau`).

---

## 3. Comparatif Direct D-Bot RAG vs État de l'Art

| Critère clé D-Bot | Notre stack actuelle (`Code/rag/`) | QMD (Local Markdown MCP) | HippoRAG 2 | RAGFlow / Onyx | Microsoft LazyGraphRAG |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Graphe multi-sauts inter-docs** | **Oui** (LightRAG 1.4+ / GraphML) | Non (chunks plats) | **Excellent** (PPR) | Limité / optionnel | Oui (statistique + requête) |
| **Recherche exacte identifiants (`91292A118`, `0x7005`)** | **Moyen** (dense seul + mots-clés `hl`/`ll`, sans BM25 natif) | **Excellent** (`FTS5` BM25 + RRF) | Bon | **Excellent** (BM25 + dense) | Moyen |
| **Incrémental fin (par section `##`)** | **Excellent** (`--incremental-sections`, SHA-256 normalisé) | Bon (par fichier) | Moyen | Moyen (par document) | Bon (indexation légère) |
| **Autorité temporelle & dérive CAO** | **Unique** ([rag_okf.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_okf.py), [rag_authority.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_authority.py), `audit_cad_doc_drift`) | Non | Non | Non | Non |
| **Propagation d'impact & Pre-commit** | **Unique** ([rag_impact_check.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_impact_check.py), `impact_rules.yaml`) | Non | Non | Non | Non |
| **Multimodal (PDF + SVG XML + VLM PNG)** | **Très bon** (Docling caché + `defusedxml` SVG + VLM) | Markdown seul | Texte seul | **Excellent** (PDF/OCR/tableaux) | Texte seul |
| **Reranking long contexte (`1600` tok)** | **Très bon** (`bge-reranker-v2-m3-int8`, `8192` tok, `R@5 = 1.00`) | Bon (`0.6B` LLM rerank) | N/A (PPR) | Bon | N/A |
| **Empreinte RAM recherche MCP (`0 Go` GPU)** | **Oui** (`--search-only` / `antigravity`) | **Oui** (`~1 Go` GGUF) | Oui | Lourd (Docker + ES/Infinity) | Non (LLM requis en requête) |
| **Indexation directe par agent IDE (`0` API tierce)** | **Unique** (`rag_prepare_agent_index` / `rag_commit_agent_index`) | N/A (sans graphe) | Non | Non | Non |

---

## 4. Diagnostic Sans Concession

### 4.1 Avantages Uniques de Notre Architecture

Aucun framework open source clé-en-main ne couvre la couche d'ingénierie métier développée autour de LightRAG dans `Code/rag/` :

- **Gouvernance OKF et autorité bi-temporelle** : classement hiérarchique des sources (`Niveau 0 CAO` > `Niveau 1 Actif` > `STUDY_` récente > `STUDY_` supplantée / `historical`) et détection temps réel de dérive `CAO JSON <-> Markdown / BOM / SVG` via [rag_quality_audit.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_quality_audit.py).
- **File d'impact persistante** : suivi Git depuis le dernier jalon acquitté combiné au graphe inversé `depends_on` et aux règles métier (`impact_rules.yaml`), avec filtrage des retouches cosmétiques et alerte `FEA_REVALIDATION_REQUIRED` dans [rag_impact_check.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_impact_check.py).
- **Chunking et extraction adaptés au génie mécanique** : sections virtuelles `##`, répétition des en-têtes sur les grands tableaux Markdown découpés, et parseur XML `defusedxml` pour indexer les schémas `.svg` par panneau `<g>` dans [rag_chunking.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_chunking.py).
- **Souveraineté et maîtrise des coûts** : cascade hybride `Gemini` / `1min.ai` / `Ollama` (`qwen4:35b-a3b-nvfp4` à l'indexation, `gemma4:26b` en QA), indexation directe sans LLM tiers via [agent_indexing.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/agent_indexing.py), et cockpit local [rag_monitor_ui.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_monitor_ui.py).

### 4.2 Limites Actuelles Face au Marché 2026

1. **Goulot d'étranglement sur la fenêtre d'embedding (`512` vs `1600` tokens) — `[RÉSOLU le 2026-12-15 / P1]`** :
   - Au `2026-12-14`, [rag_runtime.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_runtime.py) utilisait par défaut `intfloat/multilingual-e5-large` (`512` tokens) face à des chunks de `1600` tokens (`max_token_size=8192`), tronquant silencieusement `40,6 %` des chunks actifs (`1 383 / 3 403`).
   - **Réalisé le `2026-12-15`** : `DEFAULT_EMBED_MODEL = "Qwen/Qwen3-Embedding-0.6B-Q"` (`32K` tokens, `1024d`, `1,12 Go`, asymétrique `Instruct:` pour `context=="query"`, téléchargement fiable via `HF_HUB_DISABLE_XET=1`, repli automatique `intfloat/multilingual-e5-large`), accompagné de la migration complète des `3` VDB via [migrate_embeddings.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/migrate_embeddings.py) (`0` appel LLM) avec double persistance `matrix` float32 + `row["vector"]` compressé et reranking borné à `pool=20` dans `mcp_lightrag_server.py` et `ask_rag.py`.
2. **Absence d'index lexical BM25 ou sparse natif — `[RÉSOLU le 2026-12-16 / P2]`** :
   - Au `2026-12-14`, le rappel initial reposait uniquement sur du vectoriel dense (`NanoVectorDB`) et `hl_keywords` / `ll_keywords`.
   - **Réalisé le `2026-12-16`** : [rag_lexical_bm25.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_lexical_bm25.py) maintient `lexical_bm25_fts5.sqlite` (SQLite `FTS5` BM25 auto-synchronisé, `< 5 ms`, `0` LLM) et fusionne par **RRF** les identifiants exacts (`91292A118`, `0x7005`, `CRBH8016`, `RS-06`, `_teardown_rag_instance`) dans le pool `<= 20` de [ask_rag.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/ask_rag.py) et [mcp_lightrag_server.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/mcp_lightrag_server.py).
3. **Multi-hop profond limité à 1–2 sauts dans GraphML — `[RÉSOLU le 2026-12-16 / P3]`** :
   - Au `2026-12-14`, LightRAG explorait efficacement le voisinage direct (1–2 sauts), sans propagation pondérée de type **Personalized PageRank (PPR)** sur l'ensemble du graphe pour les chaînes causales à 3–4 sauts.
   - **Réalisé le `2026-12-16`** : [rag_graph_explorer.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_graph_explorer.py) exécute `run_personalized_pagerank()` (`alpha=0.85`, résolution `canonical_aliases`, masquage des `stop_hubs` de [entity_aliases.json](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/entity_aliases.json), `~183 ms` en RAM / `267,6 ms` sur `get_blast_radius` chaud à `3` sauts sur `18 080` nœuds et `31 744` arêtes) et fusionne les chunks classés par PPR en **RRF** (`retrieve_ppr_chunks_from_lightrag`) directement dans `rag_analyze_impact` (MCP), `ask_rag.py --ppr` (`48,9 s` bout-en-bout `--search-only --mode global --ppr` avec reranking) et `/api/graph/blast-radius?ranking=ppr&hops=3..4`.
4. **Cas limites PDF complexes** :
   - Docling couvre proprement le corpus courant, mais certains manuels constructeurs très denses peuvent bloquer (`RS01User Manual260713.pdf` consigné `STUCK_PROCESSING` dans [ROADMAP_STRATEGIQUE_V1.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/05_Gestion_Projet/ROADMAP_STRATEGIQUE_V1.md#L44)), là où **MinerU** ou **RAG-Anything** traitent plus finement les mises en page multi-colonnes.

---

## 5. Propositions Concrètes d'Évolution

| Priorité | Évolution proposée | Gain attendu | Impact / Coût de migration |
| :---: | :--- | :--- | :--- |
| **P1 ✅** | **Remplacer `intfloat/multilingual-e5-large` (`512` tok) par `Qwen/Qwen3-Embedding-0.6B-Q` (`32K` tok)** *(Implémentée le `2026-12-15`)* | Supprime la troncature silencieuse sur les chunks `1600` tokens (`100,0 % Pre R@20` et `Post R@5`, `+14,3 pts Post R@1`) ; aligne la fenêtre d'embedding sur `bge-reranker-v2-m3-int8` | **Réalisé (`0` appel LLM)** : `3` VDB ré-encodés en `3 h 21 min` via [migrate_embeddings.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/migrate_embeddings.py) (`--repair-compressed-vectors` inclus) + `finalize_share_data()` dans `mcp_lightrag_server.py` |
| **P2 ✅** | **Ajouter un index lexical `SQLite FTS5` (BM25) + fusion RRF en amont du reranker** *(Implémentée le `2026-12-16`)* | Rappel exact quasi instantané (`0,4–4,3 ms`) sur références `91292A118`, `0x7005`, `CRBH8016`, `RS-06` et symboles code à `0` LLM et `0 Go` GPU | **Réalisé** : [rag_lexical_bm25.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_lexical_bm25.py) + câblage dans `ask_rag.py` et `mcp_lightrag_server.py` (`lexical_bm25_fts5.sqlite`) |
| **P3 ✅** | **Ajouter un scoring Personalized PageRank (PPR) dans [rag_graph_explorer.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_graph_explorer.py) / `rag_analyze_impact`** *(Implémentée le `2026-12-16`)* | Récupère l'atout multi-hop 3–4 sauts de **HippoRAG 2** directement sur GraphML (`~183 ms` RAM / `267,6 ms` chaud sur `18 080` nœuds, masquage `stop_hubs`) sans LLM ni GPU | **Réalisé** : `run_personalized_pagerank` + `retrieve_ppr_chunks_from_lightrag` fusionnés RRF dans `rag_analyze_impact` (MCP), `ask_rag.py --ppr` et `/api/graph/blast-radius?ranking=ppr&hops=3..4` |
| **P4** | **Repli optionnel `MinerU` / `RAG-Anything` sur PDF récalcitrants (`STUCK_PROCESSING`)** | Débloque l'ingestion propre des notices PDF à tableaux complexes sans alourdir le flux nominal Docling | **Ciblé** : invoqué uniquement à la demande via `uvx` ou en repli sur les PDF en échec Docling |

---

## 6. Synthèse et Arbitrage Stratégique

- **Verdict migration** : **NO-GO sur un remplacement de LightRAG** par Microsoft GraphRAG/LazyGraphRAG, RAGFlow, Onyx, Cognee ou QMD. Aucun outil du marché ne remplace notre socle de gouvernance (`OKF`, bi-temporalité `Niveau 1 > Niveau 2`, parité `CAO JSON <-> BOM/SVG`, `rag_impact_check.py`, section-level incremental et agent indexing).
- **Verdict évolution** : **GO sur la modernisation incrémentale en 3 étapes** : **`P1` réalisée le `2026-12-15`** (`Qwen/Qwen3-Embedding-0.6B-Q` `32K` + migration VDB hors-ligne), **`P2` réalisée le `2026-12-16`** (`SQLite FTS5` BM25 + RRF via `rag_lexical_bm25.py`) et **`P3` réalisée le `2026-12-16`** (PPR sur GraphML via `rag_graph_explorer.py` dans `rag_analyze_impact` et `ask_rag.py --ppr`). Reste optionnel : `P4` (`MinerU`/`RAG-Anything` en repli PDF) et évaluation comparative sur [BENCHMARK_QA_DBOT_120.json](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Annexes/Outils_de_Travail/RAG/BENCHMARK_QA_DBOT_120.json) (`R@1`, `R@5`, `MRR` et latence CPU sur M1 Max).

---

## 7. Benchmark Empirique d'Embeddings sur M1 Max

Un banc comparatif hors-ligne (`0` appel LLM, `threads=8`, `batch_size=1` ONNX CPU, `HF_HUB_DISABLE_XET=1`) a été exécuté le `2026-12-14` sur **`28` requêtes D-Bot stratifiées** (`21` requêtes ciblant des faits situés au-delà des `512` premiers tokens + `7` requêtes courtes `<= 512` tokens, couvrant FEA, BOM McMaster-Carr, code Python, `.svg` et manuels PDF anglais) face à **`150` chunks réels** issus de `kv_store_text_chunks.json` (incluant distracteurs intra-document et cross-document), avec évaluation avant et après le reranker de production `BAAI/bge-reranker-v2-m3-int8` (`pool=20`).

*(Sur les `3 403` chunks actifs en production, **`1 383` (`40,6 %`) dépassent `512` tokens** et `874` (`25,7 %`) dépassent `1000` tokens, jusqu'à `1602` tokens max.)*

| Modèle (`fastembed` ONNX CPU) | Fenêtre / Dim / Poids | Chargement | Latence Q | Débit Doc (`est. 3403 ch`) | Pre `R@1` | Pre `R@5` | Pre `R@20` | Pre `MRR@10` | Long `> 512` `R@5` / `R@20` | Post `R@1` | Post `R@5` | Post `MRR@10` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `intfloat/multilingual-e5-large` *(prod brut)* | `512` / `1024d` / `2,24 Go` | `0,95 s` | `45,8 ms` | `2,28 ch/s` (`24,8 min`) | `46,4 %` | `57,1 %` | `82,1 %` | `0,520` | `47,6 %` / `81,0 %` | `60,7 %` | `82,1 %` | `0,684` |
| `intfloat/multilingual-e5-large` *(`query:`/`passage:`)* | `512` / `1024d` / `2,24 Go` | `0,93 s` | `47,5 ms` | `2,30 ch/s` (`24,6 min`) | `42,9 %` | `67,9 %` | `78,6 %` | `0,515` | `61,9 %` / `76,2 %` | `53,6 %` | `75,0 %` | `0,620` |
| **`Qwen/Qwen3-Embedding-0.6B-Q`** *(INT8, `Instruct:`)* | `32K` / `1024d` / **`1,12 Go`** | **`0,51 s`** | `169,7 ms` | `0,46 ch/s` (`122,6 min`) | **`53,6 %`** | **`85,7 %`** | **`100,0 %`** | **`0,698`** | **`81,0 %` / `100,0 %`** | **`75,0 %`** | **`100,0 %`** | **`0,854`** |
| `google/embeddinggemma-300m` *(`task:`/`title:`)* | `2048` / `768d` / `1,24 Go` | `0,71 s` | **`22,4 ms`** | **`1,20 ch/s`** (`47,5 min`) | `46,4 %` | `82,1 %` | `96,4 %` | `0,618` | `81,0 %` / `95,2 %` | `71,4 %` | `96,4 %` | `0,818` |
| `jinaai/jina-embeddings-v3` *(`query_embed`/`passage_embed`)* | `8192` / `1024d` / `2,29 Go` | `0,49 s` | `170,4 ms` | `0,59 ch/s` (`96,6 min`) | `50,0 %` | `82,1 %` | `96,4 %` | `0,635` | `81,0 %` / `95,2 %` | `71,4 %` | `96,4 %` | `0,809` |

### Enseignements clés du banc
- **Preuve du goulot `512` tokens** : `intfloat/multilingual-e5-large` chute de `71,4 %` (`R@1` sur `<= 512` tokens) à `38,1 %` sur les faits situés après `512` tokens, et `19 %` des chunks longs n'entrent même pas dans le top-20 soumis au reranker (plafonnant `Post R@5` à `82,1 %`).
- **Vainqueur incontesté : `Qwen/Qwen3-Embedding-0.6B-Q`** :
  - Atteint **`100,0 %` de `R@20` brut** et **`100,0 %` de `R@5` post-reranking (`28/28` requêtes)**, avec **`Post R@1 = 75,0 %`** (`+14,3 pts`) et **`MRR@10 = 0,854`** (`+0,170`).
  - Conserve **`dim = 1024`**, pèse **`1,12 Go`** (2× plus léger qu'`e5-large`), utilise la licence permissive **Apache-2.0**, et ajoute seulement `~170 ms` par requête (`0 Go` RAM GPU).
  - *Contrepartie opérationnelle* : le ré-encodage complet ponctuel des `3 403` chunks existants sur CPU prendrait `~2 h` (`0,46 ch/s`), puis `~2–4 s/chunk` en incrémental quotidien.
- **Alternative rapide : `google/embeddinggemma-300m`** (`1,20 ch/s`, `22,4 ms`/requête, `96,4 %` `Post R@5`), mais impose un changement de dimension (`1024 -> 768`) et rate `1/28` requête dès le rappel initial.
- **Note technique téléchargement HuggingFace** : `huggingface_hub` avec `hf_xet` actif s'est bloqué à `0 %` sur `Qdrant/Qwen3-Embedding-0.6B-onnx` ; l'export `HF_HUB_DISABLE_XET=1` contourne proprement ce blocage (`~20–35 Mo/s`).
