---
type: guide
title: Usage du RAG avec les LLMs (Kilo, Unsloth Studio, Ollama & Antigravity)
subsystem: rag
status: active
updated: 2026-12-25
depends_on:
  - ./01_Guide_Principal_RAG.md
  - ./04_Architecture_Technique.md
---

# 💬 Usage du RAG avec les LLMs (Kilo / Unsloth Studio / Ollama & Antigravity)

Ce guide explique comment faire pour que vos modèles d'IA utilisent réellement la base de connaissances plutôt que de "halluciner" des réponses.

---

## 📑 Sommaire

- [1. Utilisation Locale (Kilo, Unsloth Studio & Ollama)](#1-utilisation-locale-kilo-unsloth-studio--ollama)
- [2. Utilisation dans Antigravity (Cloud)](#2-utilisation-dans-antigravity-cloud)
- [3. Astuces pour de Meilleures Réponses](#3-astuces-pour-de-meilleures-réponses)

---

## 1. Utilisation Locale (Kilo, Unsloth Studio & Ollama)

Sous Kilo Code, utilisez de préférence les profils dédiés `*-kilo` (`qwen3.5:9b-kilo`, `gemma4:26b-kilo`, `qwen4-kilo` configurés à `64k` avec gestion du mode *Thinking* via `/variant` ou `Shift + Tab`, ou `unsloth-qwen4` lorsque Unsloth Studio `:8888` est démarré), sans altérer les modèles de base `qwen4:35b-a3b-dflash2-nvfp4` et `gemma4:26b` utilisés en interne par `dbot-rag` et le RAG UI.
- **Mode `Code` (avec RAG + Web souverain)** : charge les outils MCP `dbot-rag` et `dbot-web` (`mcp_searxng_server.py` relié à SearXNG local `:8088`, sans Exa, avec confirmation `ask` sur `dbot-web_web_read_url` et blocage du `webfetch` natif).
- **Mode `fast` (sans RAG)** : désactive `dbot-rag_*` et `dbot-web_*` pour les tâches rapides (Git, commandes terminal, petites éditions) afin d'alléger le prompt à `~16,4k` tokens.

Un modèle local (`Qwen4-35B-A3B`, `Gemma 4 26B-A4B`, `qwen3.5:9b`) n'appelle pas toujours les outils de lui-même par défaut s'il n'est pas guidé. 

### La "Phrase Magique"
Pour forcer l'usage du RAG, commencez votre question par :
> **"En utilisant tes outils RAG, réponds à : [Votre question]"**

### Les outils disponibles :
1.  **`rag_search`** : Pour les recherches générales.
2.  **`rag_analyze_impact`** : Pour les relations de cause à effet sémantiques dans le graphe (à combiner en fin de lot avec le contrôle déterministe `Code/rag/rag_impact_check.py`).
3.  **`rag_get_context`** : Pour extraire des spécifications techniques précises (couples, poids, dimensions), affinées par le reranker `BAAI/bge-reranker-v2-m3-int8` (`8192` tokens).

### Interprétation des résultats et Traces Moteur
- **Mode `auto` (défaut MCP `rag_search`, `rag_analyze_impact`, `rag_audit_integrity` & CLI `ask_rag.py` / `check_integrity.py`)** : synthétise via la cascade rapide **Gemini `-lite` -> `1min.ai` (`mistral-small-2603`) -> Ollama `gemma4:26b`** (sinon `qwen4:35b-a3b-dflash2-nvfp4` / Unsloth), en basculant automatiquement vers les extraits bruts `antigravity` sous MCP si tous les LLM échouent, et en affichant systématiquement `> **Trace Moteur RAG** : <fournisseur> / <modele> | bascules: ...`.
- **Mode `internal`** : impose la même cascade LLM rapide sans repli sur les extraits bruts `antigravity`.
- **Mode `antigravity` (`--search-only` / `llm_mode="antigravity"`)** : le serveur renvoie directement les **extraits bruts rerankés** (`[Source 1: ...] [Score: 0.92]`) avec `> **Trace Moteur RAG** : Aucun LLM (...)` pour synthèse directe par l'agent actif sans aucun appel LLM.

---

## 2. Utilisation dans Antigravity (Cloud)

Antigravity est nativement "Agentic". Il sait quand il a besoin de chercher dans la documentation. 

### Exemples de requêtes performantes :
- *"Antigravity, cherche dans le RAG quel est le ratio de réduction du genou et analyse si on peut porter 5kg de plus."*
- *"Vérifie dans la doc si le code audio `stt.py` est à jour avec la dernière version du RAG."*

---

## 3. Astuces pour de Meilleures Réponses

1.  **Soyez spécifique** : Au lieu de "le moteur", dites "le RS-04" ou "le moteur de hanche".
2.  **Demandez des preuves** : *"Donne-moi le couple du RS-04 et cite la source du RAG."*
3.  **Reformulez** : Si le RAG ne trouve rien, essayez de retirer les adjectifs (ex: au lieu de "le superbe pignon en alu", cherchez "pignon alu genou").
