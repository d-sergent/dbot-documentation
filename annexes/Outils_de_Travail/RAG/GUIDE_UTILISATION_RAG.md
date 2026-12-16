---
type: guide
title: '📖 Guide d''Utilisation : Système RAG & Audit D-Bot'
subsystem: RAG
status: archived
superseded_by: ./01_Guide_Principal_RAG.md
updated: '2026-12-13'
depends_on: []
---

# 📖 Guide d'Utilisation : Système RAG & Audit D-Bot

Ce document explique comment maintenir et utiliser le système de Mémoire Graph-RAG du projet D-Bot (`Gemini Free Tier` prioritaire par défaut -> repli local spécialisé par tâche + traçabilité explicite du modèle utilisé).

## 📑 Sommaire

- [1. Indexation des Documents](#1-indexation-des-documents)
- [2. Audit d'Intégrité](#2-audit-dintégrité)
- [3. Interrogation de la base (`ask_rag.py` & `rag`)](#3-interrogation-de-la-base-ask_ragpy--rag)
- [4. Intégration Antigravity, Kilo & MCP (`dbot-rag`)](#4-intégration-antigravity-kilo--mcp-dbot-rag)
- [5. Maintenance, Traces Modèles & Logs](#5-maintenance-traces-modèles--logs)
- [6. Diagnostic et Maintenance](#6-diagnostic-et-maintenance)

![Vue vulgarisée complète du système RAG D-Bot](./media/architecture_globale_rag_dbot_vulgarisee.svg)

## 1. Indexation des Documents

Le système scanne l'intégralité du dossier `Documentation/` pour extraire les entités et relations entre les composants (`chunks 1600/150`, sections virtuelles `##`, `--gleaning-mode adaptive`, `--summary-mode deterministic`, `--batch-size 8`, anti-veille `caffeinate -i -m -s` actif par défaut + Mode Nuit `--sleep-after`, tâche planifiée `Nightly RAG Reindex` à `00:00 Europe/Paris` strictement incrémentale).

### Lancement automatique (`--provider auto`, défaut) : Cascade Gemini Free Tier (non-lite) -> Repli Local `qwen4:35b-a3b-nvfp4` (`0` crédit payant)
Tente d'abord les **`8` modèles Gemini Free Tier non-lite** (`gemini-3.8-flash` -> `gemini-4-hydrogen` -> `gemini-3.6-flash` -> `gemini-3-flash-preview` -> `gemini-flash-latest` -> `gemini-2.5-flash` -> `gemini-3.7-flash` -> `gemini-3.5-flash` ; VLM `GEMINI_VLM_CASCADE`), puis bascule directement sur **Ollama local `qwen4:35b-a3b-nvfp4`** (`think=False`, démarré à la demande et arrêté en fin de lot ; **`0` crédit payant**, référence qualité sans troncature `4096` tokens ni sous-extraction `-lite`, basée sur la méthodologie historique [STUDY_Benchmarks_Indexation_RAG_20261121.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Annexes/Outils_de_Travail/RAG/STUDY_Benchmarks_Indexation_RAG_20261121.md)). L'option `--with-1minai` (ou `RAG_AUTO_1MINAI=true` dans `.env`) permet si souhaité d'insérer 1min.ai en palier intermédiaire :
```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --update --with-hygiene --provider auto
```

Pour ne ré-indexer qu'un fichier ciblé en ne recalculant **que les sections `##` modifiées** (option activée par défaut dans RAG UI via `Incremental (sections)`) :
```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --files "chemin/du/fichier.md" --incremental-sections --provider auto
```

### Lancement via Ollama 100 % local (`qwen4:35b-a3b-nvfp4` — Texte, Vision & SVG XML)
Pour une indexation **100 % locale sans limite de quota**, utilisant `qwen4:35b-a3b-nvfp4` (`think=False`, `num_ctx=16384`, runner MLX GPU — `0` erreur de délimiteur `<|#|>`) pour les textes, les schémas `.svg` (extracteur XML `defusedxml`) et les images `.png`/`.jpg` :
```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --update --provider ollama
```

*Variables optionnelles : `OLLAMA_BASE_URL` (défaut `http://127.0.0.1:11434`), `OLLAMA_MODEL` (défaut `qwen4:35b-a3b-nvfp4`), `OLLAMA_QA_MODEL` (défaut `gemma4:26b`), `OLLAMA_NUM_CTX` (`16384`), `OLLAMA_VLM_NUM_CTX` (`8192`), `GEMINI_HTTP_TIMEOUT_S` (`60`, min `10`), `GEMINI_QA_TIMEOUT_S` (`15`, min `10`), `RAG_RERANK_MODEL` (défaut `BAAI/bge-reranker-v2-m3-int8`, `RAG_RERANK_THREADS=8`, `RAG_RERANK_POOL_SIZE=20`).*

### Lancement via Cloud Gemini seul (Cascade)
Pour une indexation utilisant uniquement l'API Google Gemini avec bascule automatique Free Tier :
```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --update --provider gemini --thinking-level low
```

### Lancement via Cloud (Mode Round-Robin Optimisé)
Pour une indexation gratuite utilisant Gemini et OpenRouter avec gestion automatique des quotas :
```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --update --provider online
```

### Lancement via OpenRouter Seul
Pour forcer l'indexation via un modèle spécifique sur OpenRouter :
```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --update --provider openrouter --model nvidia/nemotron-3-super-120b-a12b:free
```

### Lancement via 1min.ai (`--provider 1minai` explicite, crédits 1min.ai)
Utilise la passerelle *stateless* `https://api.1min.ai/openai/v1` (`ONEMINAI_API_KEY` dans `.env`) avec suivi exact des tokens consommés (`in`/`out`). `--provider auto` ne touche jamais vos crédits 1min.ai :
```bash
# Lister les modeles actifs sur votre compte (0 credit depense)
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/check_1minai.py"

# Indexer via 1min.ai (defaut mistral-small-latest ~0.480 cr/tok, ou --model mistral-small-2603 / qwen3.7-flash / gpt-6-luna)
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --update --provider 1minai
```

### Lancement via Unsloth Studio (Local port 8888 — QA / Vision uniquement)
Pour utiliser le serveur OpenAI-compatible Unsloth Studio (`unsloth/Qwen4-35B-A3B-GGUF`, réservé aux agents/QA/Vision et `NO-GO` en indexation LightRAG — utiliser Ollama `qwen4:35b-a3b-nvfp4` pour indexer) :
```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --update --provider ollama
```

> [!IMPORTANT]
> **Optimisation Ressources :** Sur Mac M1 Max (`64 Go`), ne gardez qu'un seul gros modèle chargé à la fois (`qwen4:35b-a3b-nvfp4` `~27 Go` VRAM pour l'indexation/audit ; `gemma4:26b` = `18,28 GiB` VRAM pour le QA rapide). Ne jamais utiliser `gemma4:26b` pour indexer LightRAG (`-67,4 %` d'arêtes).

### Indexation directe par Antigravity (`0` LLM tiers — MCP & CLI)
Pour indexer des mises à jour sans solliciter Gemini, `1min.ai` ni Ollama, le module [`agent_indexing.py`](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/agent_indexing.py) expose un pipeline 3 temps (**Prepare -> Extraction Antigravity -> Replay `LightRAG.ainsert()`**) via les outils MCP `rag_prepare_agent_index` / `rag_commit_agent_index` (compétence [`dbot-rag-agent-index`](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/.agents/skills/dbot-rag-agent-index/SKILL.md)) ou la CLI :
- **Politique de thinking optimale (`--effort-profile balanced`, défaut)** : attribue automatiquement **`flash`** (`effort=low`, 1 passe directe sans sur-réflexion) aux chunks courants (Markdown, Python, SVG XML) et réserve **`inherit`** (`effort=medium`, jamais `extra_high`) aux dossiers Niveau 1 (`FINAL_`, `DOSSIER_TECHNIQUE_`, `STUDY_`, tableaux denses), PDF et images VLM (`.png`/`.jpg`).
```bash
# Préparer un lot (profil balanced par défaut, ou --effort-profile fast / thorough)
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --prepare-agent --effort-profile balanced --files "Code/rag/README.md"

# Valider et committer dans LightRAG après extraction agent (0 appel LLM tiers)
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --commit-agent "<job_id>"
```

### Indexation unitaire rapide via MCP CLI (`rag --index`)
Pour indexer immédiatement un fichier modifié (`.md`, `.py`, `.pdf`, `.svg`, image) via la cascade `auto` (Gemini -> `qwen4:35b-a3b-nvfp4`) ou `--provider ollama` :
```bash
rag --index "01_Mecanique_et_Chassis/Torse_et_Bassin/FINAL_BOM_Torse_et_Waist_D-Bot.md"
```

## 2. Audit d'Intégrité

### Lancement de l'Audit d'Intégrité (`check_integrity.py` — Filtrage Bi-Temporel)
L'audit interroge le graphe en mode `global` pour détecter les contradictions techniques entre les documents tout en appliquant la **hiérarchie bi-temporelle `Niveau 1 > Niveau 2`** (`compute_bitemporal_doc_hierarchy` / `build_bitemporal_audit_query`) : les études `STUDY_` antérieures à un document `FINAL_` / `DOSSIER_TECHNIQUE_` (`t_invalid`) sont ignorées automatiquement pour éviter les faux positifs, tandis que les contradictions `Niveau 1 vs Niveau 1` et les études `STUDY_` plus récentes à consolider sont signalées en priorité. Par défaut (`--provider auto`), il suit la cascade rapide **Gemini Free Tier `-lite` -> `1min.ai` (`mistral-small-2603`) -> Ollama `gemma4:26b`** (sinon `qwen4:35b-a3b-nvfp4` / Unsloth), tout en inscrivant le modèle réel utilisé dans l'en-tête du rapport :

```bash
# Audit automatique rapide (Gemini -lite -> 1min.ai mistral-small-2603 -> Ollama gemma4:26b)
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/check_integrity.py"

# Audit 100 % local via Ollama (gemma4:26b par defaut, ou --model qwen4:35b-a3b-nvfp4)
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/check_integrity.py" --provider ollama
```

### Contrôle Qualité Temps Réel, Auto-Heal & Cockpit Web (`rag_quality_audit.py` & `rag_monitor_ui.py`)
En complément de l'audit LLM, un contrôleur **100 % déterministe et lecture seule (`0` LLM, `0 Go` VRAM)** vérifie en temps réel la santé de la base LightRAG (avec seuils calibrés pour le code `.py`/config), classe chaque anomalie (`ACTION_LEGEND` / `action_kind`) et contrôle la parité entre le dernier export Fusion 360 (`AUDIT_METROLOGIQUE_Torse_et_Bassin.json`), les dossiers techniques, la BOM McMaster-Carr, la fraîcheur des schémas `.svg` et les études `STUDY_` en attente de consolidation (`CAD_VERSION_DRIFT`, `PART_MASS_DRIFT`, `CAD_BOM_MISSING_REF`, `STALE_VISUAL_SNAPSHOT`) :

```bash
# Audit qualite CLI temps reel (0 LLM)
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/rag_quality_audit.py" --top 10

# Cockpit Web FastAPI (http://127.0.0.1:8765 — Auto-Heal RAG 1 clic, Legende d'actions, Parite CAO / BOM / SVG)
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/rag_monitor_ui.py" --port 8765
```

- **Bouton `Auto-Heal RAG (1 clic)`** (`POST /api/actions/auto-heal`, mode `incremental`) : lance `--update --with-hygiene --mirror-backup` pour corriger automatiquement `NOT_INDEXED`, `STALE_MTIME`, `STALE_VISUAL_SNAPSHOT` et doublons/orphelins sans recalculer les sections déjà saines.
- **Files ciblées `Moderniser Critiques` / `Corriger Syntaxe`** : mettent à niveau par lots les documents critiques restés en `LEGACY_1200_100` ou les erreurs `BROKEN_DELIMITERS` / `SYNTAX_ERRORS_EXTRACT` via Ollama `--no-cache`.
- **Panneau `Index & Légende des Anomalies`** : rappelle directement dans RAG UI que `CAD_*_DRIFT` et `DOLLAR_OR_LATEX_ARTIFACT` demandent une mise à jour du fichier `.md` / BOM source avant de relancer `Auto-Heal RAG`.

**Résultats générés :**
- `Annexes/Outils_de_Travail/RAG/AUDIT_INTEGRITE.md` : Rapport d'audit complet (inclut `> **Moteur réel utilisé** : ...`)
- `Annexes/Outils_de_Travail/RAG/AUDIT_QUESTION_REPONSE.json` : Questions structurées avec IDs

### Structure du fichier AUDIT_QUESTION_REPONSE.json
Le fichier JSON contient une structure claire avec :
```json
[
  {
    "id": 1,
    "section": "Nom de la section",
    "question": "Texte de la question",
    "answer": "Réponse à remplir"
  }
]
```

### Workflow de Résolution des Anomalies
Plutôt que de chercher et corriger les incohérences vous-même, nous avons mis en place un flux de travail "Human-in-the-loop" avec structure JSON.

**Nouveau workflow :**

1. **Générer l'audit :**
   ```bash
   /opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/check_integrity.py"
   ```
   -> Crée `AUDIT_INTEGRITE.md` et `AUDIT_QUESTION_REPONSE.json`

2. **Remplir les réponses :**
   - Éditer le fichier `AUDIT_QUESTION_REPONSE.json`
   - Remplir le champ `"answer"` pour chaque question
   - Le nombre de questions évolue automatiquement selon l'audit

3. **Générer le prompt de correction :**
   ```bash
   /opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/resolve_audit.py"
   ```
   -> Lit `AUDIT_QUESTION_REPONSE.json` avec questions + réponses
   -> Génère `PROMPT_CORRECTION.md`
   -> Affiche le prompt prêt à être utilisé

4. **Collez le prompt dans l'interface de l'IA de votre choix :**
   - **Antigravity** : Collez simplement le prompt dans le chat
   - **Kilo (Unsloth Studio `:8888` / Ollama `:11434`)** : Permet d'exploiter les modèles locaux retenus (`unsloth/Qwen4-35B-A3B-GGUF`, `qwen4:35b-a3b-nvfp4`, `gemma4:26b`) avec le serveur MCP `dbot-rag`

*L'IA va alors chercher les fichiers, préparer un plan de modification dans `PLAN_CORRECTION.md`, et **attendre votre validation ("OK")** avant de toucher à la documentation.*

**Avantages du nouveau système :**
- ✅ Le nombre de questions évolue automatiquement selon l'audit
- ✅ Structure claire : `id`, `section`, `question`, `answer`
- ✅ Modification facile : éditez simplement le JSON pour changer une réponse
- ✅ Traçabilité : chaque question a un ID unique et le modèle utilisé est tracé

## 3. Interrogation de la base (`ask_rag.py` & `rag`)

L'outil `ask_rag.py` utilise `--provider auto` par défaut (**cascade courte `Gemini -lite` -> `1min.ai` (`mistral-small-2603`) -> Ollama `gemma4:26b`** -> `qwen4:35b-a3b-nvfp4` -> Unsloth -> OpenRouter) et s'appuie sur le reranker long-contexte `BAAI/bge-reranker-v2-m3-int8` (`8192` tokens, `8` threads CPU, `batch_size=1`, `pool=20`, repli automatique `BAAI/bge-reranker-base`). Il affiche systématiquement `[Moteur RAG : ...]` sous la réponse et sur `stderr`.

```bash
# Recherche uniquement sans serveur LLM (0 Go RAM, graphe lexical + repli naive garanti)
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/ask_rag.py" --search-only --mode hybrid "Votre question"

# Recherche hybride avec mots-cles cibles explicites
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/ask_rag.py" --search-only --mode hybrid --keywords "RB8016,RS-06,waist" "Votre question"

# Synthèse auto (Gemini -lite -> 1min.ai mistral-small-2603 -> Ollama gemma4:26b)
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/ask_rag.py" "Votre question"

# Synthèse locale forcée via Ollama (gemma4:26b par défaut en QA) ou Unsloth Studio (:8888)
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/ask_rag.py" "Votre question" --provider ollama
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/ask_rag.py" "Votre question" --provider unsloth

# Recherche MCP CLI (defaut --llm-mode auto : Gemini -lite -> 1min.ai -> gemma4:26b)
rag --search "Couple et visserie RS-04"

# Décharger le modèle Ollama pour libérer la RAM unifiée en fin de session
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/ask_rag.py" --stop-server
```

## 4. Intégration Antigravity, Kilo & MCP (`dbot-rag`)

Les outils D-Bot sont configurés dans `.kilo/kilo.jsonc` et `~/.gemini/antigravity/mcp_config.json` sur le serveur `Code/rag/mcp_lightrag_server.py` (pointant vers la base active SSD `/Users/Shared/dbot_rag_local/lightrag_dbot_db`, avec miroir de sauvegarde sur `/Users/Shared/Mon Google Drive Physique/lightrag_dbot_db`).
- **Mode `auto` (défaut MCP `rag_search`, `rag_analyze_impact`, `rag_audit_integrity`)** : exécute la cascade rapide **Gemini `-lite` (`3` modèles) -> `1min.ai` (`mistral-small-2603`) -> Ollama `gemma4:26b`** (sinon `qwen4:35b-a3b-nvfp4` / Unsloth / OpenRouter), avec repli transparent vers l'extraction brute `antigravity` si tous les backends échouent et trace `> **Trace Moteur RAG** : ...`.
- **Mode `internal`** : même cascade LLM rapide sans repli sur les extraits bruts `antigravity`.
- **Mode `antigravity` (explicite)** : extraction graphe/vecteur sans appel LLM externe (`> **Trace Moteur RAG** : Aucun LLM ...`).
- **Indexation (`rag_index_document` en `auto`)** : reste strictement **`Gemini non-lite -> Ollama qwen4:35b-a3b-nvfp4`** (`0` crédit `1min.ai` sans option explicite).
- **Gouvernance OKF (`status: historical` / `frozen`) & Propagation d'impact (`rag_impact_check.py`)** : protège les études datées figées contre toute réécriture et suit en continu les sources structurantes modifiées (Git + `depends_on` + `impact_rules.yaml`, panneau dédié dans RAG UI `:8765` et hook Git pre-commit non bloquant).
- **Profils Kilo Code séparés (`*-kilo`)** : dans `.kilo/kilo.jsonc`, les profils dédiés `qwen3.5:9b-kilo`, `gemma4:26b-kilo` et `qwen4-kilo` (`64k`, `reasoningEffort`, agent `fast` sans MCP pour les tâches rapides/Git) sont isolés des modèles de base `qwen4:35b-a3b-nvfp4` et `gemma4:26b` utilisés par `dbot-rag` et `rag_monitor_ui.py` (voir [00_GUIDE_IA_Locale_M1Max_64Go.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Annexes/Outils_de_Travail/IA_sur_Mac_M1_Pro_Max_64Go/00_GUIDE_IA_Locale_M1Max_64Go.md#41-réglages-ollama-desktop--profils-séparés-kilo-code)).
- **Recherche Web souveraine (`dbot-web` via SearXNG `:8088`)** : en complément de `dbot-rag`, `.kilo/kilo.jsonc` expose le serveur MCP [`mcp_searxng_server.py`](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/mcp_searxng_server.py) (`web_search` en auto-approbation et `web_read_url` avec confirmation `ask` + anti-SSRF), partagé avec RAG Studio `:8765`, avec Exa (`websearch`) et `webfetch` natif désactivés (voir [GUIDE_COMPLET_Recherche_Web_Souveraine_SearXNG.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Annexes/Outils_de_Travail/RAG/GUIDE_COMPLET_Recherche_Web_Souveraine_SearXNG.md#8-intégration-kilo-code-via-mcp-dbot-web-et-durcissement)).

## 5. Maintenance, Traces Modèles & Logs

- **Trace en retour Python & MCP** :
  - Chaque appel Python (`ask_rag.py`, `check_integrity.py`) et MCP retourne `[Moteur RAG : <fournisseur> / <modele> [role=...] | bascules: ...]` indiquant quel modèle a répondu et quelles bascules (`503`, `429`, `400`) ont eu lieu (ou `Cache LightRAG (réponse en cache — 0 appel LLM)` lors d'un hit de cache).
- **Logs d'indexation** : Consultables dans `Code/rag/rag_indexing.log`.
  - `💎 Moteur d'indexation actif : Gemini (<modele>)` / `🦙 Moteur d'indexation actif : Ollama (qwen4:35b-a3b-nvfp4)`
  - `🧭 Moteur(s) d'indexation utilisés : ...` en synthèse finale.
- **Hash des fichiers** : Situé dans `lightrag_dbot_db/indexed_files.json`.

## 6. Diagnostic et Maintenance

### Lancer les tests unitaires RAG & Impact (offline)
```bash
/opt/homebrew/bin/python3.11 -m unittest Code/rag/test_rag_impact.py Code/rag/test_rag_okf.py Code/rag/test_rag_authority.py Code/rag/test_rag_monitor.py Code/rag/test_rag_resilience.py Code/rag/test_rag_power.py
```

### Contrôler la propagation d'impact documentaire (0 LLM, fin de lot)
```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/rag_impact_check.py"
```

### Vérifier les modèles Gemini disponibles sur votre clé
```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/check_gemini.py"
```

### Tester la connectivité OpenRouter
```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/test_openrouter.py"
```

---
**Dernière mise à jour** : 2026-12-13 (migration `qwen4:35b-a3b-nvfp4`, reranker `BAAI/bge-reranker-v2-m3-int8`, statut OKF `historical`, propagation d'impact persistante `rag_impact_check.py` et schéma SVG vulgarisé)
