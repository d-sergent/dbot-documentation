---
type: study
title: Architecture IA Locale, LightRAG & Modèles Atelier (Mac M1 Max 64 Go)
subsystem: Intelligence_et_Logiciel
status: archived
superseded_by: ./FINAL_CONSOLIDE_03_Intelligence_et_Logiciel.md
updated: 2026-12-13
depends_on:
  - ./FINAL_CONSOLIDE_03_Intelligence_et_Logiciel.md
---

# Spécifications : Architecture IA Locale & Optimisation D-Bot (Atelier Mac)

> [!NOTE]
> Document mis à jour le **12 décembre 2026** sur la configuration réelle vérifiée dans [rag_runtime.py](../Code/rag/rag_runtime.py) et [.kilo/kilo.jsonc](../.kilo/kilo.jsonc) sur **MacBook Pro M1 Max (`64 Go`)**. L'ancien socle `LM Studio / DeepSeek-R1 / Khoj / Qdrant` a été remplacé par le pipeline **LightRAG (`dbot-rag`)**, **Ollama MLX** (simplifié au duo `qwen4:35b-a3b-nvfp4` + `gemma4:26b`), **Unsloth Studio** et le repli **1min.ai**.  
> Référence opérationnelle détaillée : [00_GUIDE_IA_Locale_M1Max_64Go.md](../Annexes/Outils_de_Travail/IA_sur_Mac_M1_Pro_Max_64Go/00_GUIDE_IA_Locale_M1Max_64Go.md).

---

## 📑 Sommaire

- [**1. Organisation Documentaire & Stack LightRAG (`dbot-rag`)**](#1-organisation-documentaire--stack-lightrag-dbot-rag)
- [**2. Stratégie des Modèles & Moteurs Actifs**](#2-stratégie-des-modèles--moteurs-actifs)
- [**3. Workflow d'Exécution & Règles d'Hygiène**](#3-workflow-dexécution--règles-dhygiène)

---

## 1. Organisation Documentaire & Stack LightRAG (`dbot-rag`)

La base documentaire du projet D-Bot suit une hiérarchie stricte destinée à garantir la fraîcheur des réponses RAG :

- **`00_Architecture_Centrale/`** : synthèses consolidées, dimensions et leviers mécaniques.
- **`01_` à `04_`** : dossiers thématiques (`FINAL_` / `DOSSIER_TECHNIQUE_` = vérité Niveau 1 ; `STUDY_` / `AUDIT_` = études et audits Niveau 2).
- **`Archives/` et `00_Archives_Recherche/`** : exclus automatiquement de l'indexation LightRAG via `EXCLUDE_DIRS`.

### Configuration Réelle de Production (`Code/rag/rag_runtime.py`)
- **Base LightRAG active (SSD local rapide)** : `/Users/Shared/dbot_rag_local/lightrag_dbot_db` (le chemin `/Users/Shared/Mon Google Drive Physique/lightrag_dbot_db` sert uniquement de miroir de sauvegarde).
- **Embeddings vectoriels** : **`intfloat/multilingual-e5-large`** (FastEmbed ONNX local, cache dans `Code/rag/models_cache/`).
- **Reranking cross-encoder** : **`BAAI/bge-reranker-base`** (`TextCrossEncoder` local).
- **Moteur d'indexation** : [index_docs.py](../Code/rag/index_docs.py) (`--provider auto` ; exécution réservée à l'automation nocturne `Nightly RAG Reindex` à `00:00 Europe/Paris` ou aux outils agent `rag_prepare_agent_index` / `rag_commit_agent_index`).
- **Serveur MCP** : [mcp_lightrag_server.py](../Code/rag/mcp_lightrag_server.py), configuré dans [kilo.jsonc](../.kilo/kilo.jsonc) (`dbot-rag`, modes `antigravity` sans LLM, `auto`, `internal`).

---

## 2. Stratégie des Modèles & Moteurs Actifs

Plusieurs moteurs complémentaires couvrent l'indexation, le raisonnement et l'audit Vision CAO sur M1 Max (`64 Go`) sans swap SSD :

1. **Ollama MLX (`http://127.0.0.1:11434`)** :
   - **Indexation LightRAG par défaut & code lourd** : **`qwen4:35b-a3b-nvfp4`** (`DEFAULT_OLLAMA_INDEX_MODEL`, `24 Go` RAM active en `ollama ps`).
   - **QA, synthèse rapide, commits & agent `fast` Kilo** : **`gemma4:26b`** (`DEFAULT_OLLAMA_QA_MODEL`, `16 Go` RAM active).
   - *(Modèles `qwen3.8:27b-*`, `qwen3.5:9b-*` et `flint-1.1:40b-a2b-nvfp4` retirés le `2026-12-12` après benchmarks comparatifs — voir [00_GUIDE_IA_Locale_M1Max_64Go.md](../Annexes/Outils_de_Travail/IA_sur_Mac_M1_Pro_Max_64Go/00_GUIDE_IA_Locale_M1Max_64Go.md)).*
2. **Unsloth Studio (`http://127.0.0.1:8888/v1`)** :
   - **`unsloth/Qwen4-35B-A3B-GGUF`** : dédié aux agents, au QA et à l'audit **Vision CAO** *(NO-GO en indexation LightRAG GGUF — utiliser Ollama MLX pour l'indexation)*.
3. **Passerelle 1min.ai / Gemini** :
   - **`mistral-small-2603` / `mistral-small-latest`** (`1min.ai`) et cascade **Gemini** pour les synthèses et arbitrages cloud.

---

## 3. Workflow d'Exécution & Règles d'Hygiène

1. **Interrogation locale zéro RAM LLM (`llm_mode="antigravity"` / `--search-only`)** : l'agent interroge `rag_search`, `rag_get_context` et `rag_analyze_impact` pour extraire les cotes, références McMaster-Carr et calculs RDM exacts sans charger de modèle de `18 - 27 Go` en mémoire.
2. **Audit Vision CAO local** : analyse des planches [Visual_Snapshots](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Exports_CAO_DBot/01_Torse_et_Bassin/Visual_Snapshots) pour calibrer les plans vectoriels SVG et vérifier l'usinage C500.
3. **Écosystème MCP Atelier** : MCP `dbot-rag`, MCP `fusion` (`:27182`), et MCP `freecad` (`neka-nat/freecad-mcp` sur `/Applications/FreeCAD.app` `1.1.3`).
4. **Sécurité DevSecOps** : validation systématique de `Code/` via `Code/security/audit_dbot_security.py` (Bandit + scan secrets + fraîcheur CVE hebdomadaire).
