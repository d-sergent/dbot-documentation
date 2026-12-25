---
type: guide
title: Indexation et Maintenance du RAG D-Bot
subsystem: rag
status: active
updated: 2026-12-25
depends_on:
  - ./01_Guide_Principal_RAG.md
  - ../../../Code/rag/index_docs.py
  - ../../../Code/rag/repair_db_sync.py
---

# 🛠️ Indexation et Maintenance du RAG

Pour que le RAG soit efficace, il doit refléter l'état actuel de votre documentation technique et de votre code.

---

## 📑 Sommaire

- [1. Routine d'Indexation](#1-routine-dindexation)
- [2. Logique Complète d'Indexation](#2-logique-complète-dindexation)
- [3. Vérification de la Santé du Système](#3-vérification-de-la-santé-du-système)
- [4. Résolution de Problèmes](#4-résolution-de-problèmes)

---

## 1. Routine d'Indexation

### 1. Mise à jour incrémentale (Recommandé)
**Fréquence : Quotidienne ou après chaque session de travail.**
Ce mode scanne uniquement les fichiers modifiés ou nouveaux (Markdown, Python, PDF Docling, schémas `.svg` en texte XML structuré, images VLM) et purge proprement du graphe les fichiers déplacés en archive (`00_Archives_Recherche`, `Archives`) ou supprimés (avec protection des homonymes).

**Mode automatique recommandé (`--provider auto` : cascade `8` modèles Gemini Free Tier non-lite -> repli automatique sur Ollama `qwen4:35b-a3b-dflash2-nvfp4`, `0` crédit payant) :**
```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --update --with-hygiene --provider auto
```

### 1b. Ré-indexation ciblée (`--incremental-sections`) & Auto-Heal depuis RAG UI
- **`--incremental-sections`** : combiné à `--files`, compare chaque section `##` à `indexed_files.json` et ne ré-indexe que les sections modifiées ou absentes (au lieu de re-calculer `11/11` sections si seule `1/11` a changé). Omettre ce drapeau force la ré-indexation complète du fichier (utile pour migrer un document `LEGACY_1200_100` vers `1600/150`).
```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --provider auto --incremental-sections --files "01_Mecanique_et_Chassis/Torse_et_Bassin/DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md"
```
- **`Auto-Heal RAG (1 clic)`** dans `rag_monitor_ui.py` (`POST /api/actions/auto-heal`) automatise selon le mode :
  - `incremental` : enchaîne `sync_visual_snapshots.py --sync` + `repair_db_sync.py --full-hygiene --apply` + `index_docs.py --update` (`NOT_INDEXED`, `STALE_MTIME`, orphelins).
  - `legacy_critical` (`Moderniser Critiques`) : passe par lots les documents Niveau 1 / critiques encore en chunking `LEGACY_1200_100` vers `1600/150`.
  - `fix_syntax` (`Corriger Syntaxe`) : relance par lots avec Ollama `--no-cache` les fichiers en `BROKEN_DELIMITERS` / `SYNTAX_ERRORS_EXTRACT` / `ZERO_*`.
- **Mode Nuit & File d'Impact dans RAG UI** : le Cockpit expose la bascule **Mode Nuit** (`POST /api/power/night-mode`) pour déclencher une mise en veille propre du Mac après la fin d'indexation, et le panneau **File d'Impact Persistante** (`GET /api/impact/status`) dans l'onglet *Parite CAO / BOM / SVG*.
- **Important** : les alertes `CAD_VERSION_DRIFT`, `PART_MASS_DRIFT`, `CAD_BOM_MISSING_REF` et `DOLLAR_OR_LATEX_ARTIFACT` portent sur le texte source `.md` ou la BOM — une ré-indexation seule ne les fait pas disparaître tant que le fichier source n'est pas édité.

**Via Ollama 100 % local sur M1 Max (`qwen4:35b-a3b-dflash2-nvfp4`, texte + vision, `0` quota cloud) :**
```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --update --provider ollama
```

**Via API Gemini seule (cascade complète Free Tier) :**
```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --update --provider gemini
```

### 2. Ré-indexation complète
**Fréquence : Rare (une fois par mois ou si la base semble corrompue).**
Ce mode supprime toute la base de données et reconstruit tout le graphe de connaissances à partir de zéro.
```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --full --provider ollama
```
*Note : En mode local Ollama, utilisez impérativement `qwen4:35b-a3b-dflash2-nvfp4` (`think=False`, `num_ctx=16384`, `max_async=1`, `0` erreur `<|#|>`) pour l'indexation graphe et réservez `gemma4:26b` au QA et à l'audit rapides.*

---

## 2. Logique Complète d'Indexation

- **Découpage & Sections Virtuelles `##`** : chaque document est découpé en chunks de **`1600` tokens** avec chevauchement de **`150` tokens** (`--no-section-split` désactive le découpage par section `##`). Avec `--incremental-sections`, seules les sections `##` modifiées (empreinte SHA-256 normalisée dans `indexed_files.json`) sont ré-indexées.
- **Gleaning adaptatif (`--gleaning-mode adaptive`, défaut)** : applique **`1` passe de gleaning (`G1`)** sur les documents critiques (`FINAL_`, `DOSSIER_TECHNIQUE_`, `STUDY_`, `GUIDE_COMPLET_`, `AUDIT_`, `SYNTHESE_METROLOGIQUE_`, PDF, SVG) et **`0` passe (`G0`)** sur les fichiers standard (options forcées : `on` ou `off`).
- **Fusion hubs déterministe (`--summary-mode deterministic`, défaut)** : fusionne les nœuds et arêtes avec `0` appel LLM (alternatives : `gemma4` ou `llm`).
- **Lots, Cache & Hygiène** : insertion par lots de `--batch-size 8` documents dans `rag.ainsert()`, option `--no-cache` pour ignorer `llm_response_cache` sur les corrections syntaxiques, pré-passe `--with-hygiene` (`sync_visual_snapshots.py --sync` + `repair_db_sync.py --full-hygiene --apply`) et sauvegarde `--mirror-backup` vers Google Drive.
- **Gestion Énergie & Mode Nuit (`rag_power.py`)** : l'anti-veille `caffeinate -i -m -s` est actif par défaut pendant toute indexation (`--no-keep-awake` pour désactiver). Le **Mode Nuit** (`--sleep-after`, `--sleep-grace-seconds 30`, `--no-sleep-on-error`) met proprement le Mac en veille (`/usr/bin/pmset sleepnow`) après un délai annulable.
- **Automation Nocturne (`Nightly RAG Reindex`)** : exécutée tous les jours à **`00:00 Europe/Paris`** via `index_docs.py --update --provider auto` strictement en mode incrémental (jamais `--full`).
- **Gouvernance OKF & Fin de Lot (`rag_okf.py` & `rag_impact_check.py`)** : les fichiers marqués `status: archived` dans leur frontmatter sont purgés/exclus du corpus actif, tandis que les documents `status: historical` / `frozen` restent indexés et consultables mais protégés contre toute réécriture lors des contrôles d'impact en fin de lot (`rag_impact_check.py`).

---

## 3. Vérification de la Santé du Système

Vous pouvez vérifier que la base est bien chargée en regardant les logs du serveur MCP au démarrage :
- **📊 Nodes/Edges** : Doivent être > 0 (généralement autour de 5000+ pour D-Bot).
- **✅ KV Storage** : Indique le nombre de documents indexés.
- **⚖️ Reranker** : Doit afficher `TextCrossEncoder` (`BAAI/bge-reranker-v2-m3-int8`, surchargeable via `RAG_RERANK_MODEL`, repli `BAAI/bge-reranker-base`).

---

## 4. Résolution de Problèmes

### "No relevant document chunks found"
Si le RAG ne trouve rien alors que l'info existe :
1. **Vérifiez le chemin** : Assurez-vous que `RAG_DB_PATH` dans `mcp_config.json` / `.kilo/kilo.jsonc` pointe bien vers la base active SSD `/Users/Shared/dbot_rag_local/lightrag_dbot_db` (le dossier `/Users/Shared/Mon Google Drive Physique/lightrag_dbot_db` servant uniquement de miroir de sauvegarde).
2. **Relancez l'indexation** : Un petit `--update` peut suffire.
3. **Redémarrez le serveur MCP / libérez Ollama** : Rechargez la configuration MCP ou exécutez `ask_rag.py --stop-server` si un ancien démon local garde un modèle chargé en mémoire.

### Erreurs de "Asyncio / Await"
Si vous voyez des erreurs de type `An asyncio.Future is required` :
- Cela signifie qu'il y a un décalage entre la version de la bibliothèque et le code. Assurez-vous d'utiliser la version du serveur MCP mise à jour durant cette session (qui gère la parité `async` avec LightRAG 1.4).
