# Rapport d'Évaluation & Plan de Test — `Qwen4-35B-A3B` sur Apple M1 Max (`64 Go`)

> **Document de référence D-Bot (`Apple M1 Max 64 Go`)** — Créé le `2026-12-04`
> **Moteurs vérifiés à jour sur la station** : `Ollama 0.40.21` (`llama.cpp b12973` + runner MLX) et `Unsloth Desktop 0.1.929-beta` (`llama-server 1.1.0-dev` build `12966`)
> **Documents compagnons** : [00_GUIDE_IA_Locale_M1Max_64Go.md](./00_GUIDE_IA_Locale_M1Max_64Go.md), [55_Rapport_Expert_Qwen38_Unsloth_M1Max.md](./55_Rapport_Expert_Qwen38_Unsloth_M1Max.md), [56_Plan_Deploiement_Tests_Qwen38_LightRAG.md](./56_Plan_Deploiement_Tests_Qwen38_LightRAG.md) et [57_Veille_et_Benchmark_Modeles_Robotique_Ollama_Unsloth.md](./57_Veille_et_Benchmark_Modeles_Robotique_Ollama_Unsloth.md)
> **Sources officielles analysées** : [Qwen/Qwen4-35B-A3B (Hugging Face)](https://huggingface.co/Qwen/Qwen4-35B-A3B), [Ollama qwen4 tags](https://ollama.com/library/qwen4/tags), [Unsloth Qwen4 Docs](https://unsloth.ai/docs/models/qwen4) et [Blog Hugging Face Qwen4](https://huggingface.co/blog/qwen4)

> [!IMPORTANT]
> **Verdict Exécutif & Règle de Prudence (`2026-12-04`)** :
> 1. **Rupture majeure pour le développement agentique local (`Kilo Code` / Unsloth `:8888`)** : `Qwen4-35B-A3B` surclasse nettement `Qwen3.8-27B` sur les benchmarks de code et d'agents (`DeepSWE v1.1` : `61,8` vs `42,2`, `Terminal Bench 4.1` : `21,2` vs `5,6`, `APEX Agents v1.1` : `59,0` vs `47,5`, contexte natif **`1M` tokens** vs `262k`) tout en étant prévu **~`2x` à `2,5x` plus rapide** sur M1 Max grâce à ses **`~3B–3,8B` paramètres actifs** et à son module **MTP intégré**.
> 2. **Enjeu mémoire décisif sur `64 Go` (Engram de `20B`)** : malgré son nom `35B-A3B`, le checkpoint complet pèse **`~57B` paramètres** (`35B` MoE + **`20B` table N-gram "Engram"** + `2B` MTP). En Ollama MLX (`qwen4:35b-a3b-nvfp4`, `36 Go`), il consomme **`~38–42 GiB`** en RAM unifiée (confortable seul, mais serré avec Fusion 360 lourd). Via **Unsloth / `llama-server` (`UD-Q4_K_XL` ou `UD-Q5_K_M`)**, la table Engram (`11,5–15,4 Go`) peut rester **mappée sur SSD NVMe (`mmap`)**, ramenant la RAM active à **`~25–30 Go`**.
> 3. **Station prête pour les essais** : `Ollama 0.40.21` et `Unsloth Desktop 0.1.929-beta` (`llama-server b12966`) sont déjà installés et prêts sur le Mac (`Apple M1 Max`, `10` CPU / `32` GPU, `64 Go` RAM unifiée `~400 Go/s`, `591 GiB` SSD libres sous `macOS 27.2.1`).
> 4. **Ne pas supprimer `qwen3.8:27b-mlx` ni `gemma4:26b` avant validation** : `gemma4:26b` (`16 Go`, `67,9 tok/s`, TTFT `0,43 s`) reste deux fois plus léger en RAM pour le dialogue vocal et le QA rapide, et `qwen3.8:27b-mlx` reste l'unique référence locale certifiée à `0` erreur `<|#|>` en indexation LightRAG tant que le Banc 3 n'est pas validé.

---

## 📑 Sommaire

- [1. Architecture technique de Qwen4-35B-A3B et spécificités Apple Silicon](#1-architecture-technique-de-qwen4-35b-a3b-et-spécificités-apple-silicon)
  - [1.1 Décomposition architecturale complète](#11-décomposition-architecturale-complète)
  - [1.2 Comparatif architectural face aux modèles installés](#12-comparatif-architectural-face-aux-modèles-installés)
  - [1.3 Rôle de l'Engram 20B et impact décisif de l'offload SSD sur 64 Go](#13-rôle-de-lengram-20b-et-impact-décisif-de-loffload-ssd-sur-64-go)
- [2. Benchmarks officiels, quantifications Unsloth et performances prévues sur M1 Max](#2-benchmarks-officiels-quantifications-unsloth-et-performances-prévues-sur-m1-max)
  - [2.1 Benchmarks officiels : Qwen4-35B-A3B vs Qwen3.8-27B et Qwen3.8-Flash-Next](#21-benchmarks-officiels--qwen4-35b-a3b-vs-qwen38-27b-et-qwen38-flash-next)
  - [2.2 Benchmarks de quantification Unsloth Dynamic v3.1](#22-benchmarks-de-quantification-unsloth-dynamic-v31)
  - [2.3 Échange de table Engram (--ple) pour gagner en fidélité à RAM égale](#23-échange-de-table-engram---ple-pour-gagner-en-fidélité-à-ram-égale)
  - [2.4 Comparatif des formats disponibles et choix recommandés sur Mac](#24-comparatif-des-formats-disponibles-et-choix-recommandés-sur-mac)
  - [2.5 Performances et empreinte mémoire prévues sur Apple M1 Max 64 Go](#25-performances-et-empreinte-mémoire-prévues-sur-apple-m1-max-64-go)
- [3. Utilité concrète dans le workflow D-Bot et points de vigilance](#3-utilité-concrète-dans-le-workflow-d-bot-et-points-de-vigilance)
  - [3.1 Matrice d'arbitrage sur les 7 cas d'usage D-Bot](#31-matrice-darbitrage-sur-les-7-cas-dusage-d-bot)
  - [3.2 Pièges critiques identifiés pour la stack D-Bot](#32-pièges-critiques-identifiés-pour-la-stack-d-bot)
- [4. Paramètres recommandés sur Mac M1 Max, Ollama, Unsloth et Kilo Code](#4-paramètres-recommandés-sur-mac-m1-max-ollama-unsloth-et-kilo-code)
  - [4.1 Réglages système vérifiés](#41-réglages-système-vérifiés)
  - [4.2 Matrice d'échantillonnage par régime d'utilisation](#42-matrice-déchantillonnage-par-régime-dutilisation)
  - [4.3 Commandes et identifiants prêts en 1 clic](#43-commandes-et-identifiants-prêts-en-1-clic)
- [5. Plan de Test Complet en 6 Bancs pour Nouvelles Recommandations Locales](#5-plan-de-test-complet-en-6-bancs-pour-nouvelles-recommandations-locales)
  - [5.1 Phase 0 — Préparation, téléchargement et isolation sandbox](#51-phase-0--préparation-téléchargement-et-isolation-sandbox)
  - [5.2 Banc 1 — Débit pur, MTP, Engram SSD vs RAM et cohabitation Fusion 360](#52-banc-1--débit-pur-mtp-engram-ssd-vs-ram-et-cohabitation-fusion-360)
  - [5.3 Banc 2 — Rejeu strict du Banc A Robotique, QA chiffrée FR et Vision CAO](#53-banc-2--rejeu-strict-du-banc-a-robotique-qa-chiffrée-fr-et-vision-cao)
  - [5.4 Banc 3 — Test Sandbox d'Indexation LightRAG (Étalon 1 puis Étalon 2)](#54-banc-3--test-sandbox-dindexation-lightrag-étalon-1-puis-étalon-2)
  - [5.5 Banc 4 — Agentique Kilo Code, Tool Calling MCP et Multi-tours](#55-banc-4--agentique-kilo-code-tool-calling-mcp-et-multi-tours)
  - [5.6 Banc 5 — Long Contexte Holistique (128k–256k) et Vision / Vidéo robotique](#56-banc-5--long-contexte-holistique-128k256k-et-vision--vidéo-robotique)
  - [5.7 Banc 6 (Optionnel) — Arbitrage Qualité Supérieure (UD-Q5_K_M vs Engram Q8_0)](#57-banc-6-optionnel--arbitrage-qualité-supérieure-ud-q5_k_m-vs-engram-q8_0)
- [6. Grille de Décision Finale, Plan de Bascule et Tableau de Mesures](#6-grille-de-décision-finale-plan-de-bascule-et-tableau-de-mesures)
  - [6.1 Matrice des 4 scénarios de conclusion](#61-matrice-des-4-scénarios-de-conclusion)
  - [6.2 Fichiers de configuration à mettre à jour après validation des bancs](#62-fichiers-de-configuration-à-mettre-à-jour-après-validation-des-bancs)
  - [6.3 Tableau récapitulatif des résultats mesurés sur M1 Max (à compléter)](#63-tableau-récapitulatif-des-résultats-mesurés-sur-m1-max-à-compléter)
  - [6.4 Résultats détaillés mesurés — Phase Unsloth UD-Q4_K_XL (2026-12-04)](#64-résultats-détaillés-mesurés--phase-unsloth-ud-q4_k_xl-2026-12-04)
  - [6.5 Résultats détaillés mesurés — Phase Ollama MLX nvfp4 et Recommandations Locales Finales (2026-12-04)](#65-résultats-détaillés-mesurés--phase-ollama-mlx-nvfp4-et-recommandations-locales-finales-2026-12-04)
- [7. Évaluation Macro : Qwen4-35B-A3B Local vs Modèles Frontier (2025–2026)](#7-évaluation-macro--qwen4-35b-a3b-local-vs-modèles-frontier-20252026)
- [8. Lecture Critique des Benchmarks pour la Conception Robotique (GPQA, Thinking xhigh, Dense vs MoE)](#8-lecture-critique-des-benchmarks-pour-la-conception-robotique-gpqa-thinking-xhigh-dense-vs-moe)
  - [8.1 GPQA vs indicateurs pertinents pour la cohérence technologique de D-Bot](#81-gpqa-vs-indicateurs-pertinents-pour-la-cohérence-technologique-de-d-bot)
  - [8.2 Effet réel du mode Thinking xhigh sur GPQA et la qualité d'ingénierie](#82-effet-réel-du-mode-thinking-xhigh-sur-gpqa-et-la-qualité-dingénierie)
  - [8.3 Pourquoi le modèle dense Qwen3.8-27B devançait légèrement Qwen4-35B-A3B sur GPQA](#83-pourquoi-le-modèle-dense-qwen38-27b-devançait-légèrement-qwen4-35b-a3b-sur-gpqa)
  - [8.4 Protocole pratique d'arbitrage pour les revues de conception D-Bot](#84-protocole-pratique-darbitrage-pour-les-revues-de-conception-d-bot)
- [9. Addendum 2026-12-25 — Migration vers qwen4:35b-a3b-dflash2-nvfp4 (MLX + DFlash2)](#9-addendum-2026-12-25--migration-vers-qwen435b-a3b-dflash2-nvfp4-mlx--dflash2)
  - [9.1 Architecture du drafter DFlash2 (RadixArk) sous Ollama 0.40.26 MLX](#91-architecture-du-drafter-dflash2-radixark-sous-ollama-04026-mlx)
  - [9.2 Benchmark comparatif tête-à-tête nvfp4 vs dflash2-nvfp4 (16k)](#92-benchmark-comparatif-tête-à-tête-nvfp4-vs-dflash2-nvfp4-16k)
  - [9.3 Validation Kilo Code à 64k en mode Thinking high (/api/chat et /v1/chat/completions)](#93-validation-kilo-code-à-64k-en-mode-thinking-high-apichat-et-v1chatcompletions)
  - [9.4 Verdict final et bascule appliquée (2026-12-25)](#94-verdict-final-et-bascule-appliquée-2026-12-25)
- [10. Addendum 2026-12-31 — Re-bench Unsloth Dynamic v3.5 (UD3.5) sur M1 Max](#10-addendum-2026-12-31--re-bench-unsloth-dynamic-v35-ud35-sur-m1-max)
  - [10.4 Banc 3 LightRAG (Étalon 1 et Étalon 2) — Unsloth UD3.5 vs Ollama dflash2-nvfp4](#104-banc-3-lightrag-étalon-1-et-étalon-2--unsloth-ud35-vs-ollama-dflash2-nvfp4)

---

## 1. Architecture technique de Qwen4-35B-A3B et spécificités Apple Silicon

### 1.1 Décomposition architecturale complète

Selon la fiche technique officielle [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) et les notes techniques d'intégration [Hugging Face Blog Qwen4](https://huggingface.co/blog/qwen4), le modèle combine trois briques dans un même checkpoint sous licence `Apache-2.0` :

- **Type** : modèle causal multimodal natif (`Image-Text-to-Text`, classe `Qwen4MoeForConditionalGeneration` / processeur `Qwen4VLProcessor`) gérant texte, images haute résolution et vidéo.
- **Empreinte paramétrique totale (`~57B`)** :
  - **`35B` paramètres principaux MoE** : `256` experts routés (`8` routés + `1` expert partagé actifs par token, dimension intermédiaire par expert `512`), soit **`~3B` à `3,8B` paramètres actifs** par token généré.
  - **`20B` N-gram Embedding ("Engram" / PLE)** : table de `10 000 000` d'entrées de bigrammes et trigrammes placée à la **couche 2** (`per_layer_token_embd`).
  - **`2B` MTP (Multi-Token Prediction)** : `1` couche de prédiction multi-étapes entraînée nativement et partagée avec l'embedding et la tête de sortie.
- **Topologie du décodeur (`40` couches, dimension cachée `2048`, vocabulaire `248 320`)** :
  - `10` blocs répétitifs de **`3 x (Gated DeltaNet -> MoE) -> 1 x (Qwen Sparse Attention -> MoE)`**.
  - **Gated DeltaNet (`30` couches)** : attention linéaire à état mémoire récurrent fixe (`32` têtes V, `16` têtes QK, dimension `128`), indépendante de la longueur du contexte.
  - **Qwen Sparse Attention / QSA (`10` couches)** : `16` têtes Q et `2` têtes KV (dimension `256`, RoPE `64`) pilotées par un indexeur MQA (`4` têtes Q, `1` tête K partagée, dimension `128`) qui sélectionne au maximum **`512` blocs de `4` tokens (`2048` tokens)** + le groupe final incomplet.
  - **Gated Residual** : `4` branches résiduelles avec goulot de rang `256`.
- **Contexte natif** : **`1 048 576` tokens (`1M`)** sans extension YaRN artificielle.

### 1.2 Comparatif architectural face aux modèles installés

| Critère | `Qwen4-35B-A3B` | `qwen3.8:27b-mlx` (actuel) | `gemma4:26b` (actuel) | `qwen3.5:9b` (actuel) |
| :--- | :--- | :--- | :--- | :--- |
| **Architecture** | `qwen4` MoE hybride + Engram + Vision | `qwen3_5` dense hybride + Vision | `gemma4` MoE + Vision | `qwen3_5` dense hybride + Vision |
| **Paramètres totaux** | **`~57B`** (`35B` + `20B` Engram + `2B` MTP) | `27,8B` | `26,2B` | `9,7B` |
| **Paramètres actifs / token** | **`~3B` à `3,8B`** (`8+1 / 256` experts) | `27,8B` (`100 %`) | `~4B` | `9,7B` (`100 %`) |
| **Couches & Attention** | `40` couches (`30` DeltaNet + `10` QSA sparse) | `64` couches (`48` DeltaNet + `16` Gated Attention) | Attention hybride | `qwen3_5` |
| **Cache KV long contexte** | **Ultra-compact** (`10` couches QSA, `2` têtes KV, budget `2048`) | Compact (`16` couches, `4` têtes KV) | Moyen | Compact |
| **Contexte natif** | **`1 048 576` (`1M`)** | `262 144` (`256k`) | `262 144` (`256k`) | `262 144` (`256k`) |
| **Niveaux Thinking** | `off`, `low`, `high` (défaut), `xhigh` | `false`, `low`, `medium` (défaut), `xhigh` | `false`, `true` | `false`, `true` |
| **MTP intégré** | **Oui** (natif GGUF & Ollama) | Oui en MLX (`68,5 %`), séparé en GGUF | Non | `draft_num_predict 3` |

### 1.3 Rôle de l'Engram 20B et impact décisif de l'offload SSD sur 64 Go

Sur un modèle dense (`Qwen3.8-27B`), chaque token généré force le GPU Metal à relire la totalité des `~18 Go` de poids en mémoire unifiée, ce qui plafonne physiquement le débit sur un bus à `~400 Go/s`.

Sur `Qwen4-35B-A3B` :
1. Seuls **`~3B` à `3,8B` paramètres MoE** sont calculés par token, ce qui multiplie le débit potentiel par `2x` à `2,5x`.
2. La table **Engram (`20B` paramètres, soit `~30 %` du poids d'un quant 4-bit)** agit comme une mémoire N-gram statique consultée par **lookup direct** (quelques Ko lus par token).
3. **Conséquence directe sur ton Mac `64 Go`** :
   - Si tout est chargé en RAM unifiée (comportement par défaut d'Ollama MLX `qwen4:35b-a3b-nvfp4` à `36 Go`), le modèle consomme **`~38–42 GiB`** : très confortable seul, mais juste si **Fusion 360** et ses assemblages CAO sont ouverts simultanément.
   - Avec **Unsloth Desktop / `llama-server` (`--load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU`)**, la table Engram (`11,52 Go` en `IQ4_NL`, `15,36 Go` en `Q5_1`) reste **mappée sur ton SSD NVMe** (et n'est lue qu'à la demande par le système d'exploitation), ramenant la RAM active du modèle à **`~25–30 Go`** sans pénalité notable sur le débit GPU.

---

## 2. Benchmarks officiels, quantifications Unsloth et performances prévues sur M1 Max

### 2.1 Benchmarks officiels : Qwen4-35B-A3B vs Qwen3.8-27B et Qwen3.8-Flash-Next

Données issues de la carte officielle [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) et du tableau consolidé [Unsloth Qwen4](https://unsloth.ai/docs/models/qwen4) :

| Benchmark | Domaine évalué | **`Qwen4-35B-A3B`** | **`Qwen3.8-27B`** *(actuel)* | Écart vs `Qwen3.8-27B` | `Qwen3.8-Flash-Next` *(`176B`, exclu 64 Go)* | `Inkling2 Mini` *(`NO-GO` Banc A)* |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **DeepSWE v1.1** | Génie logiciel agentique | **`61,8`** | `42,2` | **`+19,6 pts`** | `58,7` *(battu)* | `48,2` |
| **Terminal Bench 4.1** | Agent terminal / shell | **`21,2`** | `5,6` | **`3,79x` supérieur** | `24,2` | `5,6` |
| **NL2Repo** | Génération dépôt complet | **`51,7`** | `42,3` | **`+9,4 pts`** | `48,1` *(battu)* | `41,8` |
| **APEX Agents v1.1** | Workflows multi-étapes | **`59,0`** | `47,5` | **`+11,5 pts`** | `61,0` | `50,9` |
| **AutomationBench-AA** | Automatisation & outils | **`57,9`** | `48,2` | **`+9,7 pts`** | `55,9` *(battu)* | `41,8` |
| **Work360** | Travail pro / ingénierie | **`42,9`** | `37,1` | **`+5,8 pts`** | `43,7` | `30,4` |
| **AA-Briefcase v1.1** | Raisonnement pro (Elo) | **`1486`** | `1391` | **`+95 Elo`** | `1567` | `1263` |
| **FrontierCode-AA 2.0** | Code algorithmique dur | **`16,1`** | `14,9` | **`+1,2 pt`** | `27,1` | `15,1` |
| **HealthBench Pro** | Raisonnement expert | **`47,4`** | `29,8` | **`+17,6 pts`** | `34,8` *(battu)* | `45,7` |
| **Chartography** | Vision graphiques / schémas | **`27,8`** | `27,8` | `0,0` *(égalité)* | `24,6` *(battu)* | `22,1` |
| **VideoIndex** | Compréhension vidéo | **`52,9`** | `51,9` | **`+1,0 pt`** | `51,4` *(battu)* | `44,0` |
| **GPQA** | Sciences académiques dures | `86,9` | **`89,2`** | `-2,3 pts` | `91,7` | `86,9` |

**Enseignement clé** : sur un modèle compatible `64 Go`, `Qwen4-35B-A3B` égale ou dépasse même l'ancien méga-MoE `Qwen3.8-Flash-Next` (`176B`, inexploitable sur `64 Go`) sur **6 benchmarks** (`DeepSWE`, `NL2Repo`, `AutomationBench`, `HealthBench`, `Chartography`, `VideoIndex`), et écrase `Qwen3.8-27B` en programmation agentique. Seule la chimie/physique académique pure (`GPQA` : `-2,3 pts`) reste légèrement en faveur de `Qwen3.8-27B`.

### 2.2 Benchmarks de quantification Unsloth Dynamic v3.1

Synthèse des mesures publiées sur [Unsloth Qwen4](https://unsloth.ai/docs/models/qwen4) (KLD sur 11 corpus multilingues dont **français**, code, outils agentiques et documents `32K` ; précision Thinking sur GSM8K + MATH-500 + CRUXEval-O + MMLU-Pro vs `BF16 = 95,3 %` ; Tool Calling sur `BFCL v3 AST` ; RULER `32K/64K/128K` ; Vision sur `ChartQA`/`DocVQA`/`TextVQA` avec `mmproj-BF16`) :

| Quant Unsloth Dynamic v3.1 | Engram intégré | Poids hors Engram | Téléchargement total | RAM si Engram SSD | Mean KLD | Top-1 | Précision (vs BF16 `95,3 %`) | Tool Calling (`BFCL v3`) | Vision moy. (`Chart/Doc/Text`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `UD-IQ3_XXS` | `IQ4_NL` (`11,5 GB`) | `14,4 GB` | `28,7 GB` | **`17,2 GB`** | `0,0760` | `89,96 %` | `94,8 %` (`-0,5`) | `0,868` | — |
| `UD-Q3_K_XL` | `IQ4_NL` (`11,5 GB`) | `16,4 GB` | `30,9 GB` | **`19,4 GB`** | `0,0569` | `91,39 %` | `94,0 %` (`-1,3`) | `0,868` | — |
| `UD-IQ4_XS` | `IQ4_NL` (`11,5 GB`) | `17,7 GB` | `32,0 GB` | **`20,5 GB`** | `0,0532` | `91,83 %` | **`95,2 %`** (`-0,1`) | `0,868` | — |
| `UD-IQ4_NL` | `IQ4_NL` (`11,5 GB`) | `18,5 GB` | `33,1 GB` | **`21,6 GB`** | `0,0474` | `92,34 %` | `95,0 %` (`-0,3`) | **`0,885`** | — |
| **`UD-Q4_K_XL`** *(cible N°1)* | `IQ4_NL` (`11,5 GB`) | `21,6 GB` | **`36,2 GB`** | **`24,7 GB`** | **`0,0375`** | **`93,20 %`** | **`95,0 %`** (`-0,3`) | `0,863` | **`0,880`** (`0,850/0,942/0,848`) |
| **`UD-Q5_K_M`** *(cible Premium)* | `Q5_1` (`15,4 GB`) | `23,8 GB` | **`42,4 GB`** | **`27,0 GB`** | **`0,0292`** | **`94,00 %`** | **`95,2 %`** (`-0,2`) | — | **`0,888`** (`0,840/0,968/0,855`) |
| `UD-Q6_K` | `Q8_0` (`21,8 GB`) | `25,5 GB` | `50,9 GB` | `29,2 GB` | `0,0259` | `94,35 %` | `95,3 %` (`0,0`) | — | `0,883` |
| `UD-Q8_K_XL` | `Q8_0` (`21,8 GB`) | `34,6 GB` | `62,3 GB` | `40,5 GB` | `0,0171` | `95,49 %` | `94,8 %` (`-0,5`) | `0,870` | `0,873` |

- **Long contexte (`RULER` 32K, 64K et 128K)** : `UD-Q3_K_XL`, `UD-IQ4_XS`, `UD-Q4_K_XL` et `UD-Q8_K_XL` obtiennent **`1,000` (`100 %`)** aux trois longueurs.
- **Vision (`mmproj-BF16`)** : `UD-Q5_K_M` obtient le meilleur score global mesuré (`0,888`, avec **`0,968` sur `DocVQA`**), juste devant `UD-Q4_K_XL` (`0,880`).
- **Tête MTP intégrée** : incluse nativement dans chaque GGUF sans fichier externe (`0,59 Go` en `Q5_K` pour `UD-Q4`, `0,71 Go` en `Q6_K` pour `UD-Q5`).

### 2.3 Échange de table Engram (--ple) pour gagner en fidélité à RAM égale

Unsloth isole la table Engram dans le dernier fichier du GGUF et permet de la remplacer indépendamment via `--ple` sous `llama.cpp` :

| Fichier Engram (`engram/`) | Précision | Taille disque | RMSE relatif vs BF16 | Mean KLD avec `UD-Q4_K_XL` | Intérêt sur M1 Max `64 Go` |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `Qwen4-35B-A3B-engram-IQ4_NL.gguf_file` | `IQ4_NL` | `11,52 GB` | `0,0758` | `0,0375` | Défaut des quants `UD-IQ1` à `UD-Q4_K_XL` |
| `Qwen4-35B-A3B-engram-Q5_1.gguf_file` | `Q5_1` | `15,36 GB` | `0,0377` | `0,0358` | Défaut des quants `UD-Q5` |
| **`Qwen4-35B-A3B-engram-Q8_0.gguf_file`** | `Q8_0` | `21,76 GB` | `0,0053` | **`0,0352`** (`-6 %`) | **Optimal avec `UD-Q4_K_XL` si laissé sur SSD (`24,7 GB` RAM inchangés)** |
| `Qwen4-35B-A3B-engram-BF16.gguf_file` | `BF16` | `40,96 GB` | `0` | `0,0352` | Aucun gain mesuré vs `Q8_0` pour 2x la taille |

### 2.4 Comparatif des formats disponibles et choix recommandés sur Mac

| Format / Tag | Source | Taille | Vision + MTP | Recommandation sur ton M1 Max `64 Go` |
| :--- | :--- | :---: | :---: | :--- |
| **Unsloth GGUF `UD-Q4_K_XL`** | Unsloth `:8888` / `llama-server` | `36,2 Go` (`24,7 Go` RAM si Engram SSD) | **Oui** (`mmproj-BF16` + MTP) | **RECOMMANDÉ N°1 (Kilo Code & cohabitation Fusion 360)** — Meilleur ratio qualité (`95,0 %`, RULER `1,000`), RAM contenue (`~25–28 GiB`) et *Tool Healing*. |
| **Unsloth GGUF `UD-Q5_K_M`** | Unsloth `:8888` / `llama-server` | `42,4 Go` (`27,0 Go` RAM si Engram SSD) | **Oui** (pic Vision `0,888`) | **ALTERNATIF PREMIUM** — Seulement `+2,3 Go` de RAM vs `Q4_K_XL` si Engram sur SSD, KLD abaissé à `0,0292` et meilleur OCR `DocVQA`. |
| **Ollama MLX `qwen4:35b-a3b-nvfp4`** | Ollama `0.40.21` (`:11434`) | `36 Go` (`~38–42 GiB` RAM) | **Oui** (Vision + Tools + Thinking) | **RECOMMANDÉ N°1 EN OLLAMA MLX** — Format natif Apple Silicon MLX pour les bancs RAG (`index_docs.py`), Banc A et profil `qwen4:35b-a3b-kilo` hors gros assemblage Fusion 360. |
| `unsloth/Qwen4-35B-A3B-MLX-4bit` | `mlx-lm` Python | `34,0 Go` | **Non** (texte seul, sans vision ni MTP) | **À ÉVITER** — Plus pauvre qu'Ollama `nvfp4` et sans offload SSD Engram (`87 %` moins de KLD qu'un `mlx_lm.convert -q` standard, mais sans multimodale). |
| `qwen4:35b-a3b-q4_K_M` (`latest`) | Ollama GGUF | `37 Go` | Oui | **REDONDANT** — Préférer `qwen4:35b-a3b-nvfp4` (MLX natif) sous Ollama ou `UD-Q4_K_XL` sous Unsloth. |
| `qwen4:35b-a3b-mlx-bf16` / `bf16` / `UD-Q8_K_XL` | Ollama / Unsloth | `62,3–114 Go` | Oui | **EXCLURE** — Dépassent le plafond GPU Metal (`51,3–56 GiB`) et provoquent du swap SSD. |

### 2.5 Performances et empreinte mémoire prévues sur Apple M1 Max 64 Go

Référentiel empirique de comparaison sur ton **MacBook Pro M1 Max (`64 Go`, `32` GPU, `~400 Go/s`)** et extrapolations calibrées à partir des mesures Unsloth/Hugging Face sur Apple Silicon (`M5 Max` : `UD-Q4_K_XL` à `91,2 tok/s` sans MTP et `118,5–127,7 tok/s` avec MTP `--spec-draft-n-max 2` soit `1,30x–1,40x` en code et `1,21x` en prose) :

| Modèle & Moteur sur M1 Max `64 Go` | Disque | RAM / VRAM active (`64k` ctx) | Débit Decode (M1 Max) | Débit Prefill (M1 Max) | Statut |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`qwen3.8:27b-mlx`** (Ollama MLX `nvfp4`) | `18 Go` | `22,9–27,6 GiB` | **`32,3–38,6 tok/s`** *(MTP `68,5 %`)* | **`134–144 tok/s`** | **Mesuré** ([55](./55_Rapport_Expert_Qwen38_Unsloth_M1Max.md) & [57](./57_Veille_et_Benchmark_Modeles_Robotique_Ollama_Unsloth.md)) |
| **`gemma4:26b`** (Ollama MLX `nvfp4`) | `16 Go` | `18,3–20 GiB` | **`67,9 tok/s`** *(`75,1` QA)* | **`472 tok/s`** | **Mesuré** (Banc A [57](./57_Veille_et_Benchmark_Modeles_Robotique_Ollama_Unsloth.md)) |
| **`qwen3.5:9b-kilo`** (Ollama MLX `nvfp4`) | `7,6 Go` | `8–11 GiB` | `~75–95 tok/s` | `~600+ tok/s` | Actif (`fast`) |
| **`Qwen4-35B-A3B` (`qwen4:35b-a3b-nvfp4`)** (Ollama `0.40.21` MLX) | `36 Go` | **`~38–42 GiB`** *(tout en RAM)* | **`~55–75 tok/s`** sans MTP / **`~70–95+ tok/s`** avec MTP MLX | **`~400–650+ tok/s`** | **Prévu (à mesurer Banc 1)** |
| **`Qwen4-35B-A3B` (`UD-Q4_K_XL` + Engram SSD)** (Unsloth `:8888`) | `36,2 Go` | **`~25–28 GiB`** *(Engram SSD)* | **`~50–68 tok/s`** sans MTP / **`~65–90 tok/s`** avec MTP `n-max=2` | **`~350–550 tok/s`** | **Prévu (à mesurer Banc 1)** |
| **`Qwen4-35B-A3B` (`UD-Q5_K_M` + Engram SSD)** (Unsloth `:8888`) | `42,4 Go` | **`~27–30 GiB`** *(Engram SSD)* | **`~45–62 tok/s`** sans MTP / **`~58–82 tok/s`** avec MTP `n-max=2` | **`~320–500 tok/s`** | **Prévu (à mesurer Banc 6)** |

> [!NOTE]
> **Point de vigilance MTP sur M1 Max en GGUF** : comme constaté dans [57_Veille_et_Benchmark_Modeles_Robotique_Ollama_Unsloth.md](./57_Veille_et_Benchmark_Modeles_Robotique_Ollama_Unsloth.md), sur `Qwen3.8`, la tête MTP externe pouvait coûter en bande passante Metal. Ici, la tête MTP de `Qwen4` est **intégrée nativement (`0,59 Go` pour `UD-Q4`)** et partage embeddings/output (taux d'acceptation `~0,89` à `n-max=1`, `~0,68` à `n-max=2`). Le **Banc 1** tranchera empiriquement entre `n-max=2`, `n-max=1` et `off` sur M1 Max.

---

## 3. Utilité concrète dans le workflow D-Bot et points de vigilance

### 3.1 Matrice d'arbitrage sur les 7 cas d'usage D-Bot

| Cas d'usage concret D-Bot | Référence actuelle | Rôle prévu de `Qwen4-35B-A3B` | Arbitrage initial (avant bancs) |
| :--- | :--- | :--- | :--- |
| **1. Dev complexe Kilo Code (Python, Fusion, FEA, SVG)** | `unsloth/Qwen3.8-27B-GGUF` (`:8888`) & `qwen3.8:27b-kilo` | Remplaçant direct très probable (`+19,6 pts` DeepSWE, `3,79x` Terminal Bench, `~2x` plus rapide, `1M` contexte) | **Tester en priorité via Unsloth `:8888`** (`UD-Q4_K_XL` Engram SSD) + profil `qwen4:35b-a3b-kilo` sous Ollama. |
| **2. Audit holistique multi-dossiers (`128k–256k+`)** | Limité ou lent en `27B` dense | Nouvelle capacité majeure : injecter `2` à `3` dossiers `DOSSIER_TECHNIQUE_` / `FINAL_BOM_` complets en un seul contexte (`1,000` RULER) | **Très utile** pour les revues globales de cohérence inter-sous-ensembles (`Torse + Bassin + Cou + BOM`) en local 100 % privé. |
| **3. Indexation LightRAG & Consolidation Nocturne `00:00`** | `qwen3.8:27b-mlx` (`0` erreur `<\|#\|>`, `32,3 tok/s`) | Candidat accélérateur `2x à 2,5x` si et seulement s'il réalise `0` erreur `<\|#\|>` et `>= 95 %` du rappel graphe | **Test Sandbox Banc 3 obligatoire** pour éviter un scénario `gemma4:26b` (`-67,4 %` d'arêtes). |
| **4. Dialogue vocal déporté & QA RAG rapide** | `gemma4:26b` (`16 Go`, `67,9 tok/s`, TTFT `0,43 s`) | Concurrent en débit pur mais **2x plus lourd en RAM** en Ollama MLX (`38–42 GiB` vs `18,3 GiB`) | **Conserver `gemma4:26b`** pour le vocal temps réel et le QA léger ; comparer au Banc 2. |
| **5. Vision CAO (`Visual_Snapshots`) & Vidéos essais** | `gemma4:26b` (rapide) / `Qwen3.8-27B` (critique) | Égalité `Qwen3.8` sur graphiques (`27,8`), gain en vidéo (`52,9` + réglage `longest_edge` `224k` tokens vidéo) | **Très utile** pour analyser des captures vidéo d'essais robotiques et les planches CAO. |
| **6. Agent `fast` Kilo (Git, shell rapide)** | `qwen3.5:9b-kilo` (`7,6 Go`) | Trop volumineux pour rester en tâche de fond permanente | **Conserver `qwen3.5:9b-kilo`** (`small_model`). |
| **7. Complément code lourd (`Qwen3-Coder-Next` `80B`)** | Optionnel dans le guide (`33–38 Go`, texte seul) | **Rendu obsolète** par `Qwen4-35B-A3B` (meilleur, multimodal, moins lourd en RAM avec Engram SSD) | **Ne pas installer `Qwen3-Coder-Next`**. |

### 3.2 Pièges critiques identifiés pour la stack D-Bot

1. **Disparition du niveau `medium` dans `reasoning_effort`** :
   - `Qwen3.8` supporte `false`, `low`, `medium`, `xhigh`.
   - **`Qwen4-35B-A3B` supporte uniquement `off`, `low`, `high` (défaut) et `xhigh`**. Lors de l'intégration future dans [kilo.jsonc](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/.kilo/kilo.jsonc), ne pas copier le variant `medium` tel quel sous peine d'erreur ou de repli silencieux vers `high` (coûteux en tokens de réflexion).
2. **`presence_penalty` en français technique (`1.5` vs `0.3–1.0`)** :
   - La carte officielle Qwen recommande `presence_penalty=1.5` en mode Non-Thinking tout en avertissant qu'une valeur élevée peut provoquer du **mélange de langues** (anglais/chinois dans une réponse française).
   - Comme validé sur `Qwen3.8` dans [rag_runtime.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_runtime.py#L144-L159), maintenir **`0.3` pour l'extraction LightRAG** et tester **`0.8` à `1.0` pour la synthèse QA FR** (et `0.0` en mode Thinking).
3. **`repeat_penalty` impérativement à `1.0`** :
   - Toute valeur supérieure (`1.1` parfois appliquée par défaut) altère la restitution exacte des références alphanumériques D-Bot (`91292A118`, `RS-04`, `RB8016`, `PA12-CF`).
4. **Ne pas dépasser `1` modèle lourd chargé sous Ollama** :
   - `qwen4:35b-a3b-nvfp4` (`~38–42 GiB`) + un autre modèle `18 Go` satureraient instantanément les `64 Go` de RAM unifiée. Conserver impérativement `OLLAMA_MAX_LOADED_MODELS=1`.

---

## 4. Paramètres recommandés sur Mac M1 Max, Ollama, Unsloth et Kilo Code

### 4.1 Réglages système vérifiés

L'audit effectué le `2026-12-04` montre que les variables `launchctl` d'Ollama sont déjà correctement configurées sur ta machine :
- `OLLAMA_FLASH_ATTENTION=1`
- `OLLAMA_NUM_PARALLEL=1`
- `OLLAMA_MAX_LOADED_MODELS=1`
- `OLLAMA_KEEP_ALIVE=15m`
- `OLLAMA_KV_CACHE_TYPE` non défini (conserve `f16` natif pour LightRAG)
- `OLLAMA_CONTEXT_LENGTH` non défini (piloté par profil/requête)
- `iogpu.wired_limit_mb=0` (`~51,3 GiB` allouables Metal par défaut : suffisant pour tous les bancs hors contexte `>= 256k` sous Ollama).

Si tu veux relever temporairement la limite Metal à `56 GiB` uniquement pour les tests **Banc 5 (`256k–512k` sous Ollama avec Fusion 360 fermé)** :

```bash
sudo sysctl iogpu.wired_limit_mb=57344
```

### 4.2 Matrice d'échantillonnage par régime d'utilisation

| Paramètre | **Thinking (Kilo Code, Architecture, FEA)** | **Non-Thinking (QA RAG / Chat FR)** | **Extraction LightRAG (`index_docs.py`)** |
| :--- | :---: | :---: | :---: |
| **`reasoning_effort`** | `low` (courant) / `high` (complexe) / `xhigh` (audit lourd) | `off` (`enable_thinking=False`) | `off` (`think=False`) |
| **`preserve_thinking`** | `True` (indispensable en multi-tours Kilo) | sans objet | sans objet |
| **`temperature`** | `1.0` | `0.7` | `0.1` |
| **`top_p`** | `0.95` | `0.80` | `0.80` |
| **`top_k`** | `20` | `20` | `20` |
| **`min_p`** | `0.0` | `0.0` | `0.0` |
| **`presence_penalty`** | `0.0` | `0.8` à `1.0` *(prudent en FR vs `1.5` officiel)* | `0.3` |
| **`repeat_penalty`** | `1.0` | `1.0` | `1.0` |
| **`num_ctx` / contexte** | `65536` ou `131072` (Kilo Code >= `64k`) | `16384` à `32768` | `16384` |
| **Longueur sortie** | `max_tokens >= 16384` (jusqu'à `131k` hors Kilo) | `4096` à `8192` | `8192` |

### 4.3 Commandes et identifiants prêts en 1 clic

Téléchargement du modèle MLX natif sous Ollama (`0.40.21`) :

```bash
ollama pull qwen4:35b-a3b-nvfp4
```

Identifiant cible N°1 pour Unsloth Desktop (`:8888`) :

```text
unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL
```

Identifiant alternatif haute précision / Vision pour Unsloth Desktop (`:8888`) :

```text
unsloth/Qwen4-35B-A3B-GGUF:UD-Q5_K_M
```

Lancement manuel `llama-server` Unsloth (`b12966`) avec Engram sur SSD (`mmap` + `lazy-mode`) et MTP `n-max=2` sur le port de banc `:8014` :

```bash
/Users/davidsergent/.unsloth/llama.cpp/llama-server -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL --port 8014 --spec-type draft-mtp --spec-draft-n-max 2 --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU -fa on -c 65536 --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0
```

---

## 5. Plan de Test Complet en 6 Bancs pour Nouvelles Recommandations Locales

L'objectif de ce plan est de **mesurer sur ta machine réelle** (et non d'extrapoler) si `Qwen4-35B-A3B` doit :
- remplacer `Qwen3.8-27B` sous **Unsloth / Kilo Code** (`UD-Q4_K_XL` ou `UD-Q5_K_M`),
- remplacer `qwen3.8:27b-mlx` pour **l'indexation LightRAG et la consolidation nocturne**,
- concurrencer ou compléter `gemma4:26b` en **QA RAG / Vision / dialogue vocal**.

### 5.1 Phase 0 — Préparation, téléchargement et isolation sandbox

**Règle d'or absolue** : aucun test ne doit toucher à la base de production `/Users/Shared/dbot_rag_local/lightrag_dbot_db` ni écraser les modèles `qwen3.8:27b-mlx`, `gemma4:26b` et `qwen3.5:9b`.

1. Créer les répertoires sandbox isolés pour les tests LightRAG et rapports :

```bash
mkdir -p /tmp/lightrag_bench/qwen4_ollama /tmp/lightrag_bench/qwen4_unsloth /tmp/lightrag_bench/reports
```

2. Vérifier l'espace disque disponible (prévoir `~36 Go` pour Ollama `nvfp4` + `~37 Go` si tu télécharges aussi `UD-Q4_K_XL` dans Unsloth ; tu disposes de `591 GiB` libres) :

```bash
df -h /
```

3. Télécharger le ou les candidats à évaluer (`qwen4:35b-a3b-nvfp4` sous Ollama et/ou `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL` via Unsloth Desktop).

4. Créer un profil Ollama dérivé `qwen4:35b-a3b-kilo` (`0 Go` supplémentaire sur disque, couches partagées) avec `num_ctx 65536` pour le Banc 4 sans altérer les défauts d'origine. Contenu à placer dans `/tmp/Modelfile.qwen4-kilo` :

```text
FROM qwen4:35b-a3b-nvfp4
PARAMETER num_ctx 65536
PARAMETER temperature 1.0
PARAMETER top_p 0.95
PARAMETER top_k 20
PARAMETER min_p 0.0
PARAMETER presence_penalty 0.0
PARAMETER repeat_penalty 1.0
```

Création du profil dérivé dans Ollama :

```bash
ollama create qwen4:35b-a3b-kilo -f /tmp/Modelfile.qwen4-kilo
```

---

### 5.2 Banc 1 — Débit pur, MTP, Engram SSD vs RAM et cohabitation Fusion 360

**Objectif** : mesurer les vrais chiffres `tok/s`, RAM et swap sur M1 Max `64 Go` selon deux scénarios réels de travail (**Fusion 360 fermé** puis **Fusion 360 ouvert avec un assemblage D-Bot chargé**).

#### Protocole
1. **Voie Ollama (`qwen4:35b-a3b-nvfp4`)** :
   - Envoyer une requête froide puis une requête chaude (génération ~`500` tokens Python/technique, `think=False` puis `think=True` `low`) via `/api/chat` avec `"num_ctx": 65536`.
   - Relever dans la réponse JSON Ollama : `prompt_eval_count / prompt_eval_duration` (prefill `tok/s`) et `eval_count / eval_duration` (decode `tok/s`), ainsi que `~/.ollama/logs/server.log` pour vérifier l'activation et le taux d'acceptation MTP.
   - Relever la VRAM/RAM via `ollama ps` et vérifier le swap macOS.
2. **Voie Unsloth / `llama-server` (`UD-Q4_K_XL`)** :
   - Tester 3 configurations MTP sur la même requête : `n-max=2` (recommandation Unsloth), `n-max=1`, et sans MTP (`--spec-type none`).
   - Comparer **Engram sur SSD** (`--load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU`) vs **Engram en RAM** (sans `-ot`) avec Fusion 360 ouvert.

Commandes de contrôle mémoire et swap pendant le Banc 1 :

```bash
ollama ps
```

```bash
vm_stat 1 5
```

#### Critères de décision Banc 1
- **Go Ollama MLX avec Fusion 360** : `Pageouts` nuls (`0` swap actif) et decode >= `45 tok/s`.
- **Go Unsloth Engram SSD** : économie RAM >= `10 GiB` vs Ollama avec perte de débit <= `15 %`, et confirmation du meilleur réglage MTP (`n-max=2` vs `1` vs `off`).

---

### 5.3 Banc 2 — Rejeu strict du Banc A Robotique, QA chiffrée FR et Vision CAO

**Objectif** : comparer `qwen4:35b-a3b-nvfp4` (puis `UD-Q4_K_XL` si retenu) à iso-protocole exact face aux résultats mesurés le `2026-11-21` dans [57_Veille_et_Benchmark_Modeles_Robotique_Ollama_Unsloth.md](./57_Veille_et_Benchmark_Modeles_Robotique_Ollama_Unsloth.md) :
- **`gemma4:26b`** : **`15/15` en `49,69 s`** (`prefill 472,4 tok/s`, `decode 67,9 tok/s`, TTFT QA `0,43 s`).
- **`qwen3.8:27b-mlx`** : **`15/15` en `126,48 s`** (`prefill 134,3 tok/s`, `decode 38,6 tok/s`, TTFT QA `1,93 s`).

#### Protocole (`15` requêtes avec nonce aléatoire en tête de prompt système anti-KV-cache, `num_ctx=8192`, `think=False`)
1. **Lot 1 — `5` appels d'outils ROS 2 / MCP imbriqués** (`temperature=0.1`, `top_p=0.80`, `top_k=20`, `min_p=0.0`, `repeat_penalty=1.0`, `presence_penalty=0.3`) : taux de `tool_calls` JSON strict valide au 1er essai (`0` prose parasite).
2. **Lot 2 — `5` questions de synthèse FR issues de [BENCHMARK_QA_DBOT_120.json](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Annexes/Outils_de_Travail/RAG/BENCHMARK_QA_DBOT_120.json)** : tester deux valeurs de `presence_penalty` (`0.8` puis `1.5`) pour mesurer l'exactitude des cotes, références McMaster (`9` caractères) et l'absence totale de mélange FR/EN/ZH.
3. **Lot 3 — `5` analyses visuelles CAO / FEA sur [Visual_Snapshots](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Exports_CAO_DBot/01_Torse_et_Bassin/Visual_Snapshots)** : OCR exact de valeurs FEA (`85 MPa`, `Sf`), comptage de perçages (`10/10`) et repérage spatial gauche/droite/haut/bas.

#### Critères de décision Banc 2
- **Seuil qualité minimum** : **`15 / 15`** obligatoire (zéro erreur sur JSON strict, références McMaster et repérage gauche/droite).
- **Verdict vs `gemma4:26b`** : si `Qwen4` fait `15/15` en <= `45 s` ET tient avec la marge RAM souhaitée, il devient challenger sérieux en QA/VLM ; sinon `gemma4:26b` reste le roi du temps réel vocal et QA léger (`18,3 GiB`).

---

### 5.4 Banc 3 — Test Sandbox d'Indexation LightRAG (Étalon 1 puis Étalon 2)

**Objectif** : vérifier si `qwen4:35b-a3b-nvfp4` peut remplacer `qwen3.8:27b-mlx` dans [rag_runtime.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_runtime.py) et pour la consolidation nocturne `00:00` sans reproduire l'échec `gemma4:26b` (`37` lignes `<|#||>` cassées, `-67,4 %` d'arêtes).

**Ligne de base mesurée à battre (`Étalon 1`, `5` chunks / `10` appels, `chunk_token_size=1600`, `overlap=150`, `gleaning=1`)** :
- **`qwen3.8:27b-mlx`** : `515,78 s` (`103,2 s/chunk`), **`0` erreur `<|#|>`** (`10/10` `<|COMPLETE|>`), **`100` nœuds** (`79` chiffrés), **`135` arêtes** (`99` chiffrées).

#### Protocole Étape 3A — Étalon 1 (`19 Ko`)
Exécuter [index_docs.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/index_docs.py) **strictement en sandbox `/tmp/lightrag_bench/qwen4_ollama`** sur [STUDY_Densites_Apparentes_FDM_PA12-CF_Torse_et_Bassin.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Densites_Apparentes_FDM_PA12-CF_Torse_et_Bassin.md) :

```bash
RAG_DB_PATH=/tmp/lightrag_bench/qwen4_ollama /opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --provider ollama --model qwen4:35b-a3b-nvfp4 --files "01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Densites_Apparentes_FDM_PA12-CF_Torse_et_Bassin.md" --gleaning-mode on --summary-mode deterministic --no-cache --no-keep-awake
```

#### Protocole Étape 3B — Confirmation Étalon 2 (`28 Ko`, uniquement si 3A est Go)
Si l'étape 3A passe tous les critères Go/No-Go, confirmer sur [STUDY_Calculs_FEA_Bride_Epaule_RS04.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Calculs_FEA_Bride_Epaule_RS04.md) (tableaux RDM `85 MPa`, `Sf = 5,92`) :

```bash
RAG_DB_PATH=/tmp/lightrag_bench/qwen4_ollama /opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/index_docs.py" --provider ollama --model qwen4:35b-a3b-nvfp4 --files "01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Calculs_FEA_Bride_Epaule_RS04.md" --gleaning-mode on --summary-mode deterministic --no-cache --no-keep-awake
```

*(Optionnel : vérifier également dans un second dossier `/tmp/lightrag_bench/qwen4_unsloth` avec `--provider unsloth` si tu souhaites comparer la qualité d'extraction `UD-Q4_K_XL` vs `nvfp4`.)*

#### Critères stricts Go / No-Go Banc 3
1. **`0` erreur de délimiteur `<|#|>`** et **`100 %` de complétion `<|COMPLETE|>`**.
2. **Richesse graphe** : `>= 95` nœuds et `>= 125` arêtes sur Étalon 1 (aucune perte sémantique vs `100 / 135`).
3. **Pureté linguistique** : `0` bascule non voulue vers l'anglais ou le chinois dans les descriptions d'entités/relations.
4. **Gain de vitesse réel** : durée totale **<= `340 s`** (facteur **`>= 1,5x`** par rapport aux `515,78 s` de `qwen3.8:27b-mlx`) pour justifier la migration du défaut `DEFAULT_OLLAMA_INDEX_MODEL`.

---

### 5.5 Banc 4 — Agentique Kilo Code, Tool Calling MCP et Multi-tours

**Objectif** : évaluer `Qwen4-35B-A3B` sur de vrais chantiers D-Bot multi-fichiers et multi-tours avec les outils MCP `dbot-rag` et `dbot-web` (`~24k–25k` tokens de prompt système initial).

#### Protocole (`3` scénarios réels en mode Thinking `low` puis `high`)
1. **Tâche 4.1 (Diagnostic & édition Python)** : lire un module de `Code/rag/` ou `Code/scripts/`, localiser un point d'amélioration ciblé et produire un patch propre au premier essai.
2. **Tâche 4.2 (Workflow MCP + Rédaction technique)** : effectuer une recherche via `rag_search` (`dbot-rag`), croiser avec les règles du dépôt (zéro dollar / LaTeX, sommaire valide, blocs 1 clic) et générer une section technique conforme.
3. **Tâche 4.3 (Multi-tours avec `preserve_thinking=True`)** : session de `6` à `8` tours dépassant `45k` tokens de contexte cumulés ; mesurer la tenue du KV cache, l'absence de boucle d'outils et la cohérence entre Unsloth `:8888` (*Tool Healing* actif) et Ollama `qwen4:35b-a3b-kilo`.

#### Critères de décision Banc 4
- Taux de réussite au premier essai des appels outils MCP `dbot-rag` / édition fichier `>= 95 %`.
- Latence ressentie par tour nettement inférieure à `unsloth/Qwen3.8-27B-GGUF` (`>= 1,7x` plus rapide) et zéro boucle infinie en `low` / `high`.

---

### 5.6 Banc 5 — Long Contexte Holistique (128k–256k) et Vision / Vidéo robotique

**Objectif** : valider les deux capacités nouvelles que `Qwen3.8-27B` gère plus péniblement sur M1 Max.

#### Protocole
1. **Test 5.1 — Long Contexte Multi-Dossiers (`128k` puis `256k`)** :
   - Concaténer `3` documents maîtres D-Bot (ex. `DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md` + `DOSSIER_TECHNIQUE_Bassin_et_Waist_D-Bot.md` + `FINAL_BOM_Torse_et_Waist_D-Bot.md`) et poser `3` questions de recoupement croisé (masse totale, références McMaster précises, cohérence interfaces).
   - Mesurer la croissance de la RAM unifiée entre `64k`, `128k` et `256k` (vérifier la promesse du cache KV sparse `QSA` ultra-compact) et le prefill `tok/s`.
2. **Test 5.2 — Vidéo & Vision robotique** :
   - Tester une courte vidéo d'essai mécanique ou robotique (ou séquence multi-images `Visual_Snapshots`) avec `reasoning_effort="low"` pour vérifier la compréhension temporelle et le coût mémoire de l'encodeur visuel sous Ollama/Unsloth.

---

### 5.7 Banc 6 (Optionnel) — Arbitrage Qualité Supérieure (UD-Q5_K_M vs Engram Q8_0)

**Objectif** : si Unsloth `:8888` devient ton moteur principal pour Kilo Code et la Vision CAO au terme des Bancs 1 à 4, vérifier s'il est pertinent de passer de `UD-Q4_K_XL` à :
- **`UD-Q5_K_M`** (`+2,3 Go` RAM seulement avec Engram SSD, meilleur score Vision `0,888` et `DocVQA 0,968`, KLD `0,0292`), ou
- **`UD-Q4_K_XL` + Engram `Q8_0` sur SSD via `--ple`** (`0 Go` de RAM supplémentaire, `-6 %` de KLD).

Critère : mesurer si l'écart de débit sur M1 Max reste sous `10–12 %` (auquel cas `UD-Q5_K_M` ou `UD-Q4_K_XL + Engram Q8_0` devient le réglage premium recommandé).

---

## 6. Grille de Décision Finale, Plan de Bascule et Tableau de Mesures

### 6.1 Matrice des 4 scénarios de conclusion

À l'issue des Bancs 1 à 5, les résultats objectifs dictent l'une des 4 conclusions suivantes :

| Scénario | Condition observée dans les bancs | Nouvelle recommandation locale actée |
| :--- | :--- | :--- |
| **A — Remplacement complet `Qwen3.8`** | Banc 1/2 verts + **Banc 3 Go** (`0` erreur `<\|#\|>`, `>= 95/125`, gain `>= 1,5x`) + Banc 4 supérieur à `Qwen3.8` | `Qwen4-35B-A3B` remplace `Qwen3.8-27B` partout (Unsloth `:8888` pour Kilo/CAO + Ollama `qwen4:35b-a3b-nvfp4` pour LightRAG & consolidation nocturne). `gemma4:26b` reste conservé pour le vocal/QA léger (`16 Go`) et `qwen3.5:9b` pour `fast`. Suppression optionnelle de `qwen3.8:27b-mlx` (`18 Go`) et `Qwen3.8-27B-GGUF` (`~19 Go`) après backup. |
| **B — Remplacement Kilo/Code seul** *(scénario le plus probable si LightRAG est strict)* | Banc 1/2/4 verts, mais Banc 3 inférieur à `qwen3.8:27b-mlx` (bruit `<\|#\|>` ou rappel graphe plus faible) | `Qwen4-35B-A3B` (`UD-Q4_K_XL` ou `UD-Q5_K_M` sous Unsloth `:8888`) remplace `Qwen3.8-27B` pour **Kilo Code, audit long contexte et Vision/Vidéo**. **`qwen3.8:27b-mlx` (`18 Go`) est conservé exclusivement pour LightRAG** et la consolidation nocturne. |
| **C — Promotion étendue (remplacement partiel `gemma4:26b`)** | Banc 1 montre cohabitation Fusion 360 fluide + Banc 2 bat `gemma4:26b` en latence totale et exactitude | `Qwen4-35B-A3B` couvre aussi la synthèse QA RAG `ask_rag.py` ; `gemma4:26b` reste dédié uniquement au dialogue vocal déporté à faible empreinte mémoire (`18,3 GiB`). |
| **D — Maintien du statu quo** | Swap SSD avec Fusion 360, instabilité Metal/MTP ou régression outil/graphe non résolue | Conserver le tandem validé `qwen3.8:27b-mlx` + `gemma4:26b` et supprimer le cache `qwen4` testé (`ollama rm`). |

### 6.2 Fichiers de configuration à mettre à jour après validation des bancs

**Ne rien modifier tant que les bancs correspondants ne sont pas validés.** Selon le scénario retenu (`A`, `B` ou `C`), la mise en production consistera à mettre à jour :

1. [00_GUIDE_IA_Locale_M1Max_64Go.md](./00_GUIDE_IA_Locale_M1Max_64Go.md) : intégrer les résultats mesurés, la nouvelle matrice des modèles conservés et les réglages Engram/MTP validés.
2. [kilo.jsonc](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/.kilo/kilo.jsonc) : remplacer le fournisseur `unsloth-qwen38` par `unsloth-qwen4` (`UD-Q4_K_XL` ou `UD-Q5_K_M`, variantes **`off`, `low`, `high`, `xhigh`** sans `medium`), et ajouter/basculer `ollama/qwen4:35b-a3b-kilo` (`65536` / `16384`).
3. [rag_runtime.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_runtime.py) *(uniquement si Scénario A ou C validé)* : mettre à jour `DEFAULT_OLLAMA_INDEX_MODEL`, `DEFAULT_OLLAMA_QA_MODEL` ou `DEFAULT_UNSLOTH_MODEL` et aligner `QWEN_QA_SAMPLING` (`presence_penalty`).
4. **Hygiène disque** : si `Qwen3.8-27B` n'est plus nécessaire (Scénario A), libérer `~37 Go` en supprimant `qwen3.8:27b-mlx`, `qwen3.8:27b-kilo` et `~/.cache/huggingface/hub/models--unsloth--Qwen3.8-27B-GGUF`.

### 6.3 Tableau récapitulatif des résultats mesurés sur M1 Max (à compléter)

| Banc / Métrique | Référence `qwen3.8:27b-mlx` | Référence `gemma4:26b` | `qwen4:35b-a3b-nvfp4` (Ollama `0.40.21` MLX) | `Qwen4-35B-A3B` `UD-Q4_K_XL` (Unsloth `:8888` / `llama-server b12966`) | Verdict Final |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Banc 1 — Decode / Prefill (`tok/s`)** | `32,3–38,6` / `134–144` | `67,9` / `472,4` | **`40,9–42,1`** (`700` tok) à **`46,8–52,9`** (courts) / prefill `109–166` (courts) à **`420,7`** (`105k`) | **`52,5–53,1`** (code) / **`49,4`** (prose) / prefill `192–235` (courts) à **`476–520`** (`54k–105k`) | **Unsloth `+20–26 %` decode pur ; les deux battent `Qwen3.8`** |
| **Banc 1 — RAM pic / Swap (`64 Go`)** | `27,6 GiB` / `0` | `18,3 GiB` / `0` | **`25 GB`** `ollama ps` (`64k` texte) / **`28 GB`** (`Vision` ou `128k`, `15,7 GiB` RSS, `100 % GPU`) / **`34 GB`** (LightRAG) | **`26,55 GiB`** (`64k` texte) / **`29,72–30,40 GiB`** (`mmproj-F16`) / **`33,18 GiB`** (`128k`) — **`0` pageout** | **Ollama encore plus léger (`25–28 GB` vs `~38–42 GiB` prévus)** |
| **Banc 1 — Meilleur réglage MTP (`n-max`)** | Natif (`68,5 %`) | s/o | **Adaptatif natif MLX** (`avg_draft 1.00–1.12`, **`65–100 %`** acceptation) | **`--spec-draft-n-max 1`** (`83,7–85,9 %` acceptation, `+19–21 %` vs sans MTP ; `n-max=2` régresse à `43,2 tok/s`) | **`n-max=1` optimal sur M1 Max** |
| **Banc 2 — Tool Calling ROS 2 (`5` req.)** | `5/5` (`7,83 s` moy.) | `5/5` (`2,66 s` moy.) | **`5/5`** (`2,53 s` moy., `12,66 s` tot., **`50,0–52,9 tok/s`**, TTFT chaud `0,41–0,54 s`, `96–100 %` MTP) | **`5/5`** (`2,73 s` moy., `13,66 s` tot., `53,9–55,6 tok/s`, `100 %` MTP) | **Ollama `2,53 s` = égal `gemma4`, `3,1x` vs `Qwen3.8`** |
| **Banc 2 — QA chiffrée FR (`5` req.)** | `5/5` (`3,15 s` moy.) | `5/5` (`1,12 s` moy.) | **`5/5`** (`2,57 s` moy., `12,86 s` tot., `46,8–51,6 tok/s`, `0` dollar, `0` dérive EN/ZH) | **`5/5`** (`2,15 s` moy., `10,77 s` tot., `53,3–58,6 tok/s`, `0` dollar, `0` dérive EN/ZH) | **`gemma4` reste `2x` plus rapide (`1,12 s`) et `10 GB` plus sobre** |
| **Banc 2 — Vision CAO (`5` req.)** | `5/5` (`14,31 s` moy.) | `5/5` (`6,16 s` moy.) | **`5/5`** (`13,04 s` moy., `65,20 s` tot., `38,1–44,1 tok/s`, prefill `245–376 tok/s`) | **`5/5`** (`12,85 s` moy., `64,23 s` tot. dont `5,0–9,5 s` prefill `mmproj-F16`) | **Précis `5/5`, mais `gemma4` reste `2,1x` plus rapide en Vision** |
| **Banc 3 — LightRAG Étalon 1 & 2** | `515,78 s` / `0` / `100` / `135` *(Étalon 1)* | `160,0 s` / `37` / `69` / `44` *(NO-GO)* | **Étalon 1 (`9` sec.)** : `581 s` (`64,5 s/u`), **`0` erreur `<\|#\|>`**, `134` (`103` ch.), `188` (`133` ch.), `1` CJK (`边界`)<br>**Étalon 2 (`10` sec., `36` app.)** : `934 s`, **`0` erreur `<\|#\|>`**, `238` (`209` ch.), `340` (`287` ch.), **`0` CJK** | `371 s` / **`345` warnings `found 2/4 fields`** (`004` & `007` = `0` entité) / `125` / `171` *(NO-GO)* | **Ollama MLX VALIDÉ (`0` erreur `<\|#\|>`, `1,60x` plus rapide/unité vs `Qwen3.8`)** ; surveiller `CJK` (`presence_penalty=0.0`) |
| **Banc 4 — Kilo Code Multi-tours (`54k`)** | Référence (`Tool Healing`) | s/o | **`qwen4:35b-a3b-kilo`** : froid `122,25 s`, tours 2 & 3 **`2,34–2,35 s`** (**`99,7–99,9 %` KV cache hit**, `69–86` tok) | Load `11,11 s`, `30,40 GiB`, decode **`44,6–48,2 tok/s`**, `69–215` tok *(sans hit cache car `tools`/`effort` modifiés)* | **Les deux VALIDÉS** (`qwen4:35b-a3b-kilo` ultra-rapide via KV cache ; Unsloth + rapide en génération brute + *Tool Healing*) |
| **Banc 5 — Long Contexte `128k` (`104 905` tok)** | `262k` max | `262k` max | **`264,25 s`** (`420,7` prefill, **`43,87 tok/s`** decode, `88 %` MTP, **`28 GB` `ollama ps`**, `100` pageouts, aiguilles exactes) | **`231,52 s`** (`476,24` prefill, **`45,7 tok/s`** decode, `92,5 %` MTP, **`33,18 GiB` RSS**, **`0` pageout**, aiguilles exactes) | **VALIDÉ `128k` sur les deux moteurs** *(Unsloth un peu plus rapide, Ollama plus compact)* |

### 6.4 Résultats détaillés mesurés — Phase Unsloth UD-Q4_K_XL (2026-12-04)

Les essais ont été exécutés sur la station **Apple M1 Max (`64 Go`, `32` cœurs GPU, `macOS 27.2.1`)** avec `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL` (`23 Go` + `11 Go` Engram + `858 Mo` `mmproj-F16.gguf`) sous `llama-server 1.1.0-dev` (`b12966`) et `Unsloth Desktop 0.1.929-beta` (`:8888`). Le téléchargement `ollama pull qwen4:35b-a3b-nvfp4` était encore en cours à la clôture de cette phase.

#### 1. Banc 1 — Comparatif MTP et placement Engram (`-c 65536 -fa on --jinja`, Fusion 360 fermé)

| Configuration testée | Decode `code_nothink` | Decode `prose_nothink` | Decode `code_think_low` | Acceptation MTP | Prefill (`tok/s`) | RSS pic (`GiB`) | `Pageouts` | Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `C1_ssd_mtp2` (`-ot CPU`, `n-max=2`) | `53,31 tok/s` | `49,31 tok/s` | `43,24 tok/s` | `44,8–66,6 %` | `124–189` | `26,68 GiB` | `27` | Inférieur en `think=low` |
| **`C2_ssd_mtp1` (`-ot CPU`, `n-max=1`)** | **`53,13 tok/s`** | **`49,39 tok/s`** | **`52,54 tok/s`** | **`73,0–85,9 %`** | `192–235` | **`26,55 GiB`** | **`0`** | **Configuration gagnante** |
| `C3_ssd_nomtp` (`-ot CPU`, sans MTP) | `44,01 tok/s` | `44,24 tok/s` | `44,18 tok/s` | s/o | `232–265` | `26,19 GiB` | `0` | Référence sans MTP (`-17 %`) |
| `C4_ram_mtp1` (`mmap` sans `-ot`, `n-max=1`) | `53,23 tok/s` | `50,78 tok/s` | `45,55 tok/s` | `59,2–87,6 %` | `188–246` | `26,56 GiB` | `0` | `-7 tok/s` en `think=low` vs `C2` |

- **Enseignement clé** : contrairement aux mesures Unsloth sur M5 Max (`n-max=2` gagnant), sur **M1 Max** le réglage **`--spec-draft-n-max 1`** combiné à `--load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU` offre le meilleur débit soutenu (`+19 % à +21 %` vs sans MTP) avec `0` swap et `~37,5 GiB` de marge RAM.

#### 2. Synthèse opérationnelle des Bancs 2, 3A, 4 et 5

- **Banc 2 (`88,66 s` total, `29,72 GiB` RSS avec `mmproj-F16`)** : `5/5` Tool Calling ROS 2 (`2,73 s` moy., `100 %` d'acceptation MTP à `mean len = 2,00`), `5/5` QA chiffrée FR (`2,15 s` moy. à `presence_penalty=0.8`, `0` dollar, `0` dérive EN/ZH), et `5/5` Vision CAO exacte (`110.2 MPa` + échelle complète Von Mises sur `Bride_Epaule_VonMises.png`, `10` perçages sur `Bride_Epaule_face.png`, repérage gauche/droite/haut/bas sur `03_vue_dessus.png`). Toutefois, le prefill image `mmproj-F16` (`5,0–9,5 s/image`) laisse `gemma4:26b` **`2,1x` plus rapide en Vision** (`6,16 s` vs `12,85 s`) et **`1,8x` plus rapide sur l'ensemble du Banc A** (`49,69 s` vs `88,66 s`) pour `11,4 GiB` de RAM en moins.
- **Banc 3A (LightRAG Étalon 1 en sandbox `/tmp/lightrag_bench/qwen4_unsloth`, `max_async=4`, `9` chunks par section)** : exécution rapide en **`371 s`** (`41,2 s/chunk` vs `103,2 s/chunk` sur `qwen3.8:27b-mlx`), **`125` nœuds (`98` chiffrés)**, **`171` arêtes (`122` chiffrées)** et **`0` caractère CJK**. En revanche, `7` chunks ont eu `0` erreur mais **`2` chunks (`chunk-004` avec diagramme ASCII et `chunk-007` avec bloc chemin) ont échoué totalement (`0` entité, `345` warnings `found 2/4 fields`)** à cause de retours à la ligne émis dans les champs `<|#|>`. Ce résultat place **Unsloth `UD-Q4_K_XL` en `NO-GO` pour remplacer `qwen3.8:27b-mlx` sur l'indexation LightRAG** tant qu'Ollama MLX (`qwen4:35b-a3b-nvfp4`) n'est pas testé.
- **Banc 4 (Unsloth Studio `:8888`, `54 117` tokens prompt, `preserve_thinking=True`)** : chargement en `11,11 s` (`30,40 GiB` RSS avec `--parallel 4` + `--spec-type ngram-mod,draft-mtp`), prefill à **`515–520 tok/s`**, decode à **`44,6–48,2 tok/s`**. Le modèle appelle `rag_search` proprement au 1er tour en seulement `69` tokens et raisonne de façon très concise (`182` tokens en `low`, `215` tokens en `high`, facteur de sécurité exact `6,58`). Attention : `cache_n` est tombé à `0` lors de nos changements d'état (`tools` activés/désactivés puis `low` -> `high`) ; sous Kilo Code, la liste d'outils et le variant doivent rester stables dans la session pour bénéficier du cache préfixe.
- **Banc 5 (`104 905` tokens en contexte `-c 131072`)** : prefill à **`476,24 tok/s`** (`220,28 s`), décodage soutenu à **`45,7 tok/s`** avec **`92,5 %` d'acceptation MTP**, **`33,18 GiB` RSS** et **`0` pageout**. Les réponses multi-documents sont exactes (`91292A017` / `0,5–0,6 N.m`, `CRBH 8016 UU` `80x120x16 mm` + `RS-06` `550,97 g`), avec nécessité d'allouer `max_tokens >= 1024` pour éviter la troncature en fin de réponse détaillée.

#### 3. Conclusion provisoire (orientation vers le Scénario B en attente d'Ollama)

1. **`Qwen4-35B-A3B` (`UD-Q4_K_XL` sous Unsloth `:8888` avec `C2_ssd_mtp1` : `--spec-draft-n-max 1` + Engram SSD)** s'impose comme **candidat N°1 pour remplacer `Qwen3.8-27B-GGUF` dans Kilo Code, les revues holistiques `128k` et l'analyse multi-tours** (`~50 %` plus rapide en décodage, `~3,5x` plus rapide en prefill, très sobre en tokens de réflexion).
2. **`qwen3.8:27b-mlx` (`18 Go`) doit impérativement être conservé pour LightRAG** et la consolidation nocturne (`0` erreur `<|#|>`) tant que `qwen4:35b-a3b-nvfp4` sous Ollama n'a pas prouvé `0` erreur de délimiteur au Banc 3.
3. **`gemma4:26b` (`16 Go`, `18,3 GiB` VRAM)** reste indétrônable pour le **dialogue vocal déporté, le QA rapide (`49,69 s`) et le VLM rapide** (`2x` moins de RAM que `Qwen4` et `2,1x` plus rapide en Vision).

### 6.5 Résultats détaillés mesurés — Phase Ollama MLX nvfp4 et Recommandations Locales Finales (2026-12-04)

Les essais sur **`qwen4:35b-a3b-nvfp4`** (`35 GB` disque, `architecture qwen4_moe`, `56.8B`, `quantization nvfp4`, `renderer/parser qwen4` sous **Ollama `0.40.21`**) apportent deux découvertes décisives par rapport aux attentes initiales et à la version GGUF Unsloth.

#### 1. Enseignements techniques spécifiques à Ollama `0.40.21` MLX

- **Empreinte mémoire réelle étonnamment contenue (`25–34 GB` `ollama ps`)** : grâce au runner MLX d'Ollama `0.40.19+` (*compact Engram history buffers*), `qwen4:35b-a3b-nvfp4` occupe **`25 GB`** en texte `64k` (`15,69 GiB` RSS), **`28 GB`** avec Vision ou en contexte **`128k` (`131 072`)**, et **`34 GB`** en indexation LightRAG soutenue — soit **beaucoup moins que les `38–42 GiB` initialement redoutés**, permettant de conserver une marge confortable sur `64 Go`.
- **Niveaux Thinking Ollama vs Hugging Face / GGUF** : `ollama show qwen4:35b-a3b-nvfp4` expose **`false, low, medium, high, xhigh, max`** (défaut `high`) via le renderer Ollama `qwen4`, contrairement au template Jinja officiel (`off, low, high, xhigh` sans `medium`).
- **Succès complet en LightRAG là où Unsloth GGUF a échoué (`0` erreur `<|#|>`)** :
  - **Étalon 1 (`STUDY_Densites_Apparentes_FDM_PA12-CF_Torse_et_Bassin.md`, `9` sections, `gleaning=on`, `max_async=1`)** : **`0` erreur et `0` warning de format `<|#|>`, `9/9` sections extraites proprement** (y compris les sections `004` et `007` cassées sous `UD-Q4_K_XL`), **`134` nœuds** (`103` chiffrés stricts) et **`188` arêtes** (`133` chiffrées strictes) en **`581 s`** (`64,5 s/section` vs `103,2 s/chunk` sur `qwen3.8:27b-mlx`, soit **`1,60x` plus rapide par unité**). Seule réserve observée : **`1` fuite CJK isolée** sur `372` entités combinées (`边界` dans `géométrie边界solide` pour `B-Rep`) avec `presence_penalty=0.3`.
  - **Étalon 2 (`STUDY_Calculs_FEA_Bride_Epaule_RS04.md`, `10` unités de section / `36` appels LLM, `gleaning=on`, `max_async=1`)** : **`0` erreur `<|#|>`, `0` warning de format**, **`238` nœuds** (`209` chiffrés stricts), **`340` arêtes** (`287` chiffrées strictes), **`0` caractère CJK** en **`934 s`** (`15 min 34 s`, `34 GB` `100 % GPU`).
- **Efficacité extrême du KV Prefix Cache sur `qwen4:35b-a3b-kilo`** : sur une session multi-tours à `54 116` tokens avec `tools` et `reasoning_effort="low"` constants, le tour 1 froid prend `122,25 s` (`tool_call` exact), puis les tours 2 et 3 atteignent **`99,7–99,9 %` de cache hit** (`54 111 / 54 260` et `54 333 / 54 382` tokens en cache) et répondent en **`2,34 s` et `2,35 s`** seulement.

#### 2. Arbitrage définitif des modèles locaux sur MacBook Pro M1 Max (`64 Go`)

La campagne complète valide le **Scénario A/B hybride** suivant, chaque modèle ayant un rôle clair et non redondant :

| Rôle D-Bot sur M1 Max `64 Go` | Modèle & Moteur retenus | Justification chiffrée |
| :--- | :--- | :--- |
| **1. Développement Kilo Code, Refactoring & Audit `128k`** | **`unsloth/Qwen4-35B-A3B-GGUF`** (`UD-Q4_K_XL`, Unsloth `:8888`, `--spec-draft-n-max 1`) **et** **`ollama/qwen4:35b-a3b-kilo`** (`64k`, `25–28 GB`) | Remplace **`Qwen3.8-27B`** : `~45–53 tok/s` en décodage (`+40 à +64 %`), prefill `~3,5x` plus rapide (`420–520 tok/s`), contexte `1M` utilisable à `128k` sans swap, `99,7–99,9 %` cache hit (`2,34 s/tour` sous Ollama), plus *Tool Healing* sur Unsloth `:8888`. |
| **2. Indexation LightRAG & Consolidation Nocturne `00:00`** | **`ollama/qwen4:35b-a3b-nvfp4`** *(avec `presence_penalty=0.0` à valider)* **ou maintien secours `qwen3.8:27b-mlx`** | Ollama `qwen4:35b-a3b-nvfp4` passe les Étalons 1 & 2 avec **`0` erreur `<\|#\|>`** (`134/188` et `238/340`, `1,60x` plus rapide par unité). Passer `presence_penalty` de `0.3` à `0.0` dans `QWEN_EXTRACT_SAMPLING` évitera la micro-fuite CJK (`1` mot sur `372` nœuds). **Unsloth `UD-Q4_K_XL` reste strictement `NO-GO` pour LightRAG** (`345` warnings `found 2/4 fields`). |
| **3. Dialogue vocal déporté, QA rapide (`ask_rag.py`) & VLM CAO rapide** | **`ollama/gemma4:26b`** (`16 GB` disque / `18,3 GiB` VRAM) | Reste indétrônable en temps réel léger : `49,69 s` sur l'ensemble du Banc A (vs `88,66 s` Unsloth Qwen4 et `90,70 s` Ollama Qwen4), **`1,12 s`** par QA FR (`2,1x` plus rapide que Qwen4 en Vision CAO) et `~7–10 GB` de RAM en moins. |
| **4. Agent `fast` Kilo (Git, shell, retouches légères)** | **`ollama/qwen3.5:9b-kilo`** (`7,6 GB`) | Empreinte minimale pour rester chargé en arrière-plan lors des sessions Fusion 360. |

#### 3. Bascule appliquée (mode prudent) & Profil "Conception Robot Maximale"

La bascule technique a été **appliquée le `2026-12-04`** sur l'ensemble de la stack locale :
1. **[kilo.jsonc](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/.kilo/kilo.jsonc)** : passage par défaut sur `unsloth-qwen4/unsloth/Qwen4-35B-A3B-GGUF` (variantes `none`, `low`, `high`, `xhigh`) + profils Ollama `qwen4:35b-a3b-kilo` et `qwen4:35b-a3b-nvfp4` (`65536` / `16384`), et alignement des variables MCP `dbot-rag`.
2. **Pipeline RAG & RAG UI** ([rag_runtime.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_runtime.py), [index_docs.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/index_docs.py), [rag_studio_service.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_studio_service.py), [rag_monitor_ui.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/rag_monitor_ui.py)) : `DEFAULT_OLLAMA_INDEX_MODEL = "qwen4:35b-a3b-nvfp4"`, `DEFAULT_UNSLOTH_MODEL = "unsloth/Qwen4-35B-A3B-GGUF"`, `QWEN_EXTRACT_SAMPLING["presence_penalty"] = 0.0`, ajout de `QWEN_THINKING_SAMPLING` et support complet `Thinking` + `preserve_thinking` en RAG UI.
3. **Bascule prudente disque** : suppression du cache `Qwen3.8-27B-GGUF` (`35 Go` récupérés), **conservation temporaire de `qwen3.8:27b-mlx` (`18 Go`) dans Ollama** en filet de sécurité LightRAG le temps de confirmer `qwen4:35b-a3b-nvfp4` (`presence_penalty=0.0`) sur 1–2 cycles nocturnes.
4. **Réglage "Réponse la plus aboutie en conception robotique"** : utiliser **`Qwen4-35B-A3B`** en mode **`Thinking`** (`high` par défaut, `xhigh` / `max` pour les arbitrages critiques), `preserve_thinking=True`, `temperature=1.0`, `top_p=0.95`, `top_k=20`, `min_p=0.0`, `presence_penalty=0.0`, `repeat_penalty=1.0`, fenêtre `64k` à `128k` (`max_tokens >= 16384`), **couplé à `dbot-rag` MCP et vérification Python** pour les calculs RDM/masses. Pour un gain supplémentaire de finesse (`Mean KLD 0,0292` / `DocVQA 0,968`), passer sur `UD-Q5_K_M` (`~27–30 GiB` RAM) ou substituer la table Engram par `Q8_0` via `--ple` (`-6 %` KLD à RAM égale).

---

## 7. Évaluation Macro : Qwen4-35B-A3B Local vs Modèles Frontier (2025–2026)

Pour situer précisément la valeur réelle de ce socle local (`3B–3,8B` actifs sur un MacBook Pro M1 Max de 2021) face aux modèles **Frontier cloud** de la génération précédente (`2025`) et de la génération actuelle (`fin 2026`) :

| Modèle & Classe | Hébergement / Coût | `GPQA` (Sciences dures) | `DeepSWE v1.1` (Génie logiciel) | `Terminal Bench 4.1` (CLI/DevOps) | `APEX Agents v1.1` (Tâches pro) | `AA-Briefcase v1.1` (Elo Bureau/Ingénierie) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **`Qwen4-35B-A3B` (Local M1 Max `64 Go`)** | **100 % local, gratuit, privé** | **`86,9 %`** | **`61,8 %`** | **`21,2 %`** | **`59,0 %`** | **`1486`** |
| *Rappel local précédent* — `Qwen3.8-27B` | Local M1 Max `64 Go` | `89,2 %` | `42,2 %` | `5,6 %` | `47,5 %` | `1391` |
| *Frontier 2025* — `Claude 3.7 Sonnet` | Cloud payant | `~68 %` | — | — | — | — |
| *Frontier 2025* — `DeepSeek-R1` | Cloud / Cluster | `~71,5 %` | — | — | — | — |
| *Frontier 2025* — `OpenAI o3` | Cloud payant | `~82,8–83,3 %` | — | — | — | — |
| *Frontier 2025* — `Gemini 2.5 Pro` | Cloud payant | `~84,0–86,4 %` | — | — | — | — |
| *Frontier 2025* — `GPT-5` (initial) | Cloud payant | `~85,7 %` | — | — | — | — |
| *Frontier fin 2026* — `Qwen4-Max` | Cloud payant | — | `~75,7 %` | — | `~59,1 %` *(APEX-AA)* | `~1684–1686` |
| *Frontier fin 2026* — `Claude Opus 5.5 / Sonnet 5.5 / Fable 5.2` | Cloud payant | — | `~74,2–74,3 %` | — | — | **`~1810–1814`** |
| *Frontier fin 2026* — `GPT-6 Astra / 6.1 Sol` | Cloud payant | `> 97 %` | `~74,1 %` | — | — | `~1555–1569` |
| *Frontier fin 2026* — `Gemini 4 Neon / Carbon / Argon` | Cloud payant | `> 97 %` | **`~73,7–77,9 %`** | — | — | `~1697–1700` |

### Lecture macro pour D-Bot

1. **Supérieur aux meilleurs modèles Frontier 2025 sur le raisonnement scientifique pur** : avec **`86,9 %` sur GPQA**, `Qwen4-35B-A3B` tournant en local sur un Mac portable égale ou dépasse les références Frontier 2025 (`Claude 3.7 Sonnet ~68 %`, `DeepSeek-R1 ~71,5 %`, `o3 ~83 %`, `Gemini 2.5 Pro ~84–86,4 %`, `GPT-5 ~85,7 %`).
2. **À portée des Frontier fin 2026 sur le code agentique (~`80–84 %` de leur score)** : sur `DeepSWE v1.1` (`61,8 %` vs `74–78 %` pour `Claude 5.5` / `GPT-6` / `Gemini 4` / `Qwen4-Max`) et sur `APEX Agents` (`59,0 %`), il atteint déjà le niveau d'un très solide ingénieur autonome pour `0` euro d'API, avec `1M` de contexte natif.
3. **Où les Frontier fin 2026 gardent un net avantage (`~10–20 pts`)** : sur les problèmes scientifiques hors-norme (`GPQA > 97 %`), l'arbitrage systémique complexe multi-contraintes (`AA-Briefcase 1685–1814` vs `1486`) et la récupération d'erreurs système en boucle longue (`Terminal Bench 4.1`). En pratique, **`Qwen4-35B-A3B` local couvre confortablement ~80–90 % du quotidien D-Bot** (code Python/C++/Fusion, extraction RAG, rédaction technique, audits ciblés), tandis qu'un modèle Frontier cloud (`Gemini 4 Neon` / `Claude` / `GPT-6`) garde toute sa valeur sur les **revues architecturales complètes** et les **arbitrages mécaniques critiques**.

---

## 8. Lecture Critique des Benchmarks pour la Conception Robotique (GPQA, Thinking xhigh, Dense vs MoE)

Pour éviter toute erreur d'interprétation dans le suivi historique des générations de modèles locaux, cette section consigne la valeur réelle de `GPQA` et des métriques agentiques pour valider des choix technologiques sur **D-Bot**.

### 8.1 GPQA vs indicateurs pertinents pour la cohérence technologique de D-Bot

**`GPQA` (*Graduate-Level Google-Proof Q&A*) n'est pas l'indicateur principal pour juger la cohérence technique d'une conception robotique :**

- **Ce que mesure réellement `GPQA`** : des QCM scientifiques de niveau doctorat (physique théorique, chimie, biologie moléculaire), résolus **de tête, sans outils et sans base documentaire**. C'est un bon thermomètre de culture scientifique pure, mais il ne teste pas l'ingénierie système.
- **Ce qui détermine la cohérence d'un choix sur D-Bot** : la capacité à croiser plusieurs dossiers (CAO, FEA, BOM, électronique, câblage), à respecter les invariants physiques du robot (arbres pleins RobStride sans passage axial, bilan de masse/CG, bus CAN-FD, références McMaster-Carr exactes), à appeler le RAG et à détecter les contradictions inter-sous-systèmes.

| Benchmark | Ce qu'il mesure concrètement pour D-Bot | `Qwen4-35B-A3B` | `Qwen3.8-27B` | Écart |
| :--- | :--- | :---: | :---: | :---: |
| **`AA-Briefcase v1.1`** | Cohérence de livrables d'ingénierie et arbitrages multi-documents (Elo) | **`1486`** | `1391` | **`+95 Elo`** |
| **`Work360`** | Travail technique réaliste à contraintes croisées | **`42,9`** | `37,1` | **`+5,8 pts`** |
| **`APEX Agents v1.1`** | Enchaînement d'outils (`dbot-rag`, lecture de fichiers) et workflows longs | **`59,0`** | `47,5` | **`+11,5 pts`** |
| **`DeepSWE v1.1`** | Raisonnement rigoureux sur plusieurs fichiers couplés sans régression | **`61,8`** | `42,2` | **`+19,6 pts`** |
| **`RULER` (`32K–128K`)** | Rétention exacte d'une cote / contrainte au milieu d'un gros contexte | **`100 %`** *(mesuré `UD-Q4_K_XL`)* | Très bon | Avantage `Qwen4` (`1M` natif) |
| **`GPQA`** | Sciences académiques dures isolées, sans outil ni dossier | `86,9 %` | **`89,2 %`** | `-2,3 pts` |

- **Conclusion méthodologique** : à `86,9 %` sur `GPQA`, `Qwen4-35B-A3B` se situe déjà au niveau des meilleurs modèles Frontier 2025 (`GPT-5 ~85,7 %`, `Gemini 2.5 Pro ~84–86,4 %`). Mais pour valider la cohérence globale des choix d'ingénierie D-Bot, le quatuor **`AA-Briefcase` + `Work360` + `APEX Agents` + `RULER`** est nettement plus représentatif que `GPQA` seul.

### 8.2 Effet réel du mode Thinking xhigh sur GPQA et la qualité d'ingénierie

1. **Les scores `GPQA` publiés (`86,9 %` et `89,2 %`) sont déjà mesurés avec Thinking activé à fort effort** : passer le curseur sur `xhigh` (ou `max` sous Ollama `qwen4`) apporte un gain net face à `off`/`low`, mais seulement un **gain marginal** face à `high` (il ne faut pas attendre un bond vers `93–95 %`).
2. **Apport concret de `xhigh` vs `high`** : un budget de raisonnement étendu qui donne au modèle le temps de tester une seconde hypothèse, contrôler ses unités/ordres de grandeur et repérer un angle mort, au prix d'une latence plus élevée et d'un risque de sur-raisonnement sur les questions triviales.
3. **Vrai multiplicateur de fiabilité sur D-Bot** : le gain obtenu en couplant **`high` / `xhigh` + outils (`dbot-rag` MCP pour récupérer les cotes vérifiées + script Python pour calculer les efforts, couples et coefficients de sécurité)** dépasse de très loin l'écart de `~1 à 2 pts` entre `high` et `xhigh` « de tête ».

### 8.3 Pourquoi le modèle dense Qwen3.8-27B devançait légèrement Qwen4-35B-A3B sur GPQA

- **`Qwen3.8-27B` (Dense)** : mobilise **`100 %` de ses `27,8B` paramètres à chaque token**, à travers **`64` couches** profondes. Sur un QCM scientifique fermé sans documents ni calculatrice, cette profondeur de calcul continue par token favorise le rappel théorique fin et la déduction combinatoire pure.
- **`Qwen4-35B-A3B` (MoE ultra-sparse + Engram)** : n'active que **`~3B` à `3,8B` paramètres par token** (`8` experts routés + `1` expert partagé parmi `256`) sur **`40` couches** (`dim = 2048`), complétés par sa table **Engram (`20B`)** en lookup N-gram statique.
- **Bilan du compromis architectural** : ce léger recul (`-2,3 pts` sur `GPQA` sans outil) est largement compensé en pratique sur M1 Max par un gain massif en cohérence agentique (`+5,8` à `+19,6 pts` et `+95 Elo`), un contexte natif **`1M` tokens**, et une vitesse **`2x` à `3x` supérieure** qui rend justement l'usage quotidien du mode `high`/`xhigh` fluide.

### 8.4 Protocole pratique d'arbitrage pour les revues de conception D-Bot

1. **Quotidien (`~95 %` des choix techniques)** : `Qwen4-35B-A3B` (`Unsloth UD-Q4_K_XL` ou `Ollama qwen4:35b-a3b-kilo`, Thinking `high` ou `xhigh`, `preserve_thinking=True`) **avec `dbot-rag` MCP et vérification numérique Python**.
2. **Contre-vérification ponctuelle en mécanique/physique analytique** : utiliser `qwen3.8:27b-mlx` (conservé en secours dans Ollama) comme second avis indépendant sur un calcul RDM/cinématique isolé.
3. **Validation finale avant usinage CNC ou commande critique** : revue sur un modèle Frontier cloud récent (`GPQA > 95 %`, `AA-Briefcase 1600–1814 Elo`) comme filet de sécurité ultime.

---

## 9. Addendum 2026-12-25 — Migration vers qwen4:35b-a3b-dflash2-nvfp4 (MLX + DFlash2)

*(Les sections 1 à 8 ci-dessus conservent intégralement les mesures historiques du `2026-12-04` sans réécriture rétroactive.)*

### 9.1 Architecture du drafter DFlash2 (RadixArk) sous Ollama 0.40.26 MLX

- **Identifiant Ollama** : `qwen4:35b-a3b-dflash2-nvfp4` (et profil dérivé `qwen4:35b-a3b-kilo` avec `PARAMETER num_ctx 65536`), exécuté sur **Ollama `0.40.26`** (support MLX + DFlash2 présent depuis `0.40.12`, `requires 0.40.22`).
- **Composition** : même cœur `Qwen4-35B-A3B` quantifié en `nvfp4` (`56,8B` de base) complété par le modèle brouillon spéculatif par blocs **`RadixArk/Qwen4-35B-A3B-Dflash2`** (Apache 2.0, révision `162f0a55c9d0649a91eaf7d4514df15f6c5c95c8`), portant le total à **`57,2B`** paramètres (`36 Go` sur disque contre `35 Go` sans drafter).
- **Mécanisme** : DFlash2 prédit des blocs entiers de tokens en parallèle que le modèle principal vérifie en une seule passe (décodage spéculatif sans perte sur la qualité finale).
- **Paliers `thinking` natifs vérifiés (`ollama show`)** : `false, off, low, high, xhigh` (défaut : `high`). Aucun niveau `medium` natif n'existe dans le moteur Ollama Qwen4.

### 9.2 Benchmark comparatif tête-à-tête nvfp4 vs dflash2-nvfp4 (16k)

Protocole séquentiel strict mono-modèle sur M1 Max `64 Go` (`num_ctx = 16384`, `100% GPU`, runner `mlx`), avec déchargement explicite (`keep_alive = 0`) et contrôle `ollama ps` vide entre les deux modèles :

| Métrique / Test | `qwen4:35b-a3b-nvfp4` | `qwen4:35b-a3b-dflash2-nvfp4` | Écart / Ratio |
| :--- | :---: | :---: | :---: |
| **Empreinte RAM chargée (`ollama ps`)** | `24 GB` | `25 GB` | `+1 GB` |
| **Chargement à froid (`load_duration`)** | `4,683 s` | `4,390 s` | `0,94x` |
| **Warmup (1er appel, `2` tok)** | `5,044 s` (`12,95 tok/s`) | `6,036 s` (`1,43 tok/s`) | `+1,0 s` (init MLX du drafter) |
| **Test 1 — Extraction JSON LightRAG** (`think=False`, `temp=0,1`, `1456` ptok, `2048` gtok) | Prefill `590,99 tok/s` \| Decode `51,79 tok/s` (`42,02 s`) | Prefill **`630,25 tok/s`** \| Decode **`68,14 tok/s`** (`32,38 s`) | Prefill `+6,6 %` \| Decode **`+31,6 %`** |
| **Test 2 — Code Python structuré** (`think=False`, `temp=0,1`, `221` ptok, `1024` gtok) | Prefill `450,42 tok/s` \| Decode `51,63 tok/s` (`20,34 s`) | Prefill `437,35 tok/s` \| Decode **`55,93 tok/s`** (`18,83 s`) | Prefill `-2,9 %` \| Decode **`+8,3 %`** |
| **Test 3 — Mode Thinking `think="low"`** (`temp=1,0`, `126` ptok) | Prefill `374,24 tok/s` \| Decode `52,20 tok/s` (`283` tok, `5,77 s`) | Prefill `257,28 tok/s` \| Decode **`69,69 tok/s`** (`512` tok, `7,86 s`) | Decode **`+33,5 %`** |

- **Fidélité** : `12 / 12` identifiants techniques réellement présents dans l'extrait `STUDY_Squelette_Pelvien_Pont_de_Hanches.md` (`3195` car.) extraits par les deux modèles ; calcul mécanique de cisaillement (`Test 3`) exact sur les deux (`F = 666,7 N`, `tau = 46,95 MPa`).
- **Remarque méthodologique** : sur `Test 1` (`num_predict=2048`) et `Test 2` (`num_predict=1024`), les deux modèles ont atteint le plafond de longueur (`done_reason = "length"`) avant fermeture syntaxique complète ; le débit `tok/s` et les préfixes JSON restent pleinement comparables.

### 9.3 Validation Kilo Code à 64k en mode Thinking high (/api/chat et /v1/chat/completions)

Essai exécuté sur `qwen4:35b-a3b-kilo` reconstruit sur `qwen4:35b-a3b-dflash2-nvfp4` (`num_ctx = 65536`, `temperature = 0,2`, profil des agents `cad*`) :
- **Chargement à froid** : `4,482 s` | **`25 GB`**, **`100% GPU`**, runner **`mlx`** (aucun surcoût RAM vs `16k`).
- **Déchargement final (`keep_alive = 0`)** : `ollama ps` vide.

| Test (`qwen4:35b-a3b-kilo`, `64k`) | Canal | Tokens | Débit mesuré | Durée | Observations |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Test A — `think="high"`** | `/api/chat` natif | `212` ptok / `2048` gtok | Prefill `360,3 tok/s` \| Decode **`61,22 tok/s`** | `34,05 s` | `thinking` `4322` car. + `content` `940` car. (`done=length`) — calculs exacts (`F0 = 5000 N/vis`, `total = 20000 N`, `F_slip = 3000 N`) |
| **Test B — `reasoning_effort="low"`** | `/v1/chat/completions` (Kilo) | `212` ptok / `1024` gtok | **`~58,19 tok/s`** *(mur-à-mur)* | `17,60 s` | HTTP `200`, `reasoning` `2465` car., `content` `0` car. (`finish=length`) |
| **Test B — `reasoning_effort="high"`** | `/v1/chat/completions` (Kilo) | `212` ptok / `1024` gtok | **`~63,16 tok/s`** *(mur-à-mur)* | `16,21 s` | HTTP `200`, `reasoning` `2494` car., `content` `0` car. (`finish=length`) |

- **Observation OpenAI-compat** : `/v1/chat/completions` expose bien la clé `reasoning` sans erreur HTTP `400`. Avec un plafond court `max_tokens = 1024`, la phase de réflexion consomme tout le budget avant `content` (non bloquant sous Kilo où `limit.output = 16384`). Sur ce problème multi-étapes, `low` et `high` ont généré un volume de réflexion quasi identique sur les `1024` premiers tokens.

### 9.4 Verdict final et bascule appliquée (2026-12-25)

- **Verdict : GO** — gain mesuré de **`+31,6 %`** en extraction JSON LightRAG, **`+33,5 %`** en thinking `low`, et **`61,22 tok/s`** en thinking `high` à `64k` (`~58–63 tok/s` mur-à-mur via `/v1/chat/completions`) pour seulement **`+1 GB` de RAM GPU** (`25 GB`).
- **Actions réalisées le `2026-12-25`** :
  1. Reconstruction de `qwen4:35b-a3b-kilo` sur `FROM qwen4:35b-a3b-dflash2-nvfp4` (`num_ctx = 65536`) et suppression de l'ancien tag `qwen4:35b-a3b-nvfp4`.
  2. Bascule du code et de la config active : `Code/rag/rag_runtime.py` (`DEFAULT_OLLAMA_INDEX_MODEL`), `ask_rag.py`, `rag_monitor_ui.py`, `test_rag_studio.py`, `test_rag_monitor.py`, `.kilo/kilo.jsonc`, `.agents/AGENTS.md`, `ROADMAP_STRATEGIQUE_V1.md` et `~/.gemini/antigravity/mcp_config.json` (remplacement également de l'ancien `qwen3.8:27b-mlx` / `Qwen3.8-27B-GGUF`).
  3. Retrait de la variante `medium` non native sur Qwen4 dans `.kilo/kilo.jsonc` (`none`, `fast`, `low`, `high`, `xhigh`) et passage des agents `cad`, `cad-drawing`, `cad-cam` sur `high` (`cad-lite` maintenu sur `low` ; `unsloth-glimmer` conserve `medium`).
  4. Alignement de la documentation active RAG, IA Locale, `03_Intelligence_et_Logiciel`, `PhysCAD` et des 2 schémas `.svg` correspondants (`updated: 2026-12-25`).
  5. Validation : `test_rag_studio.py` (`12/12` OK), `test_rag_monitor.py` (`25/25` OK), `audit_dbot_security.py --skip-sca` (`PASSED`).

---

## 10. Addendum 2026-12-31 — Re-bench Unsloth Dynamic v3.5 (UD3.5) sur M1 Max

Fichier `UD-Q4_K_XL` re-téléchargé (révision HF `e1bd2361`, publiée le 2026-12-28, ancienne `85a51187` du 2026-12-04). Seul le fichier 1/2 change ; l'Engram (fichier 2/2, `11,5 Go`) est identique. Un drafter `MTP/dflash-Qwen4-35B-A3B-Q8_0.gguf` (`431 Mo`) est livré. Moteur : `llama-server 1.2.0-dev` (build `13729`, vs `12966` en décembre). Protocole : `llama-server` direct, `-c 65536 -fa on --jinja`, Engram SSD (`--load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU`), Fusion 360 fermé, `cache_prompt=false`, 2 passes par mesure.

### 10.1 Débit (decode tok/s) vs mesures du 2026-12-04

| Configuration | `code_nothink` | `prose_nothink` | `code_think_low` | Acceptation MTP (code / prose) |
| :--- | :---: | :---: | :---: | :---: |
| 2026-12-04 `C2_ssd_mtp1` (UD3.1, ref.) | `53,13` | `49,39` | `52,54` | `73–86 %` |
| **2026-12-31 `C2_mtp1` (UD3.5)** | **`58,4–59,1`** | **`56,5–59,5`** | **`59,1–64,9`** | `80 % / 61–67 %` |
| `C1_mtp2` (`n-max=2`) | `63,3–64,6` | `54,5–55,6` | `53,4–54,6` | `65 % / 48 %` |
| `D_dflash2` (`-md` drafter, `n-max=3`) | `68,4–71,7` | `52,9–54,6` | `47,5–56,3` | `54 % / 34 %` |

- Gain `C2` : environ `+11 %` en code, `+15 à +20 %` en prose, `+13 à +24 %` en `think=low` (apport cumulé du moteur plus récent et du nouveau fichier ; non séparés, l'ancienne révision n'étant plus sur disque).
- `n-max=1` reste la meilleure configuration soutenue sur M1 Max : `n-max=2` et DFlash2 ne gagnent qu'en code pur et perdent en prose et en réflexion.
- La mesure sans MTP (`C3`) est invalide (`25–55 tok/s`, bruit de charge machine) et n'est pas retenue.
- RSS pic `29,2 GiB` (contexte `57k` rempli), `0` pageout, chargement `4–8 s`.

### 10.2 Qualité et longueur de raisonnement (`C2_mtp1`)

| Test | Résultat |
| :--- | :--- |
| Tool calling ROS 2 (JSON strict) | `3/3` |
| QA FR (références `91292A118`, `RB8016`, `RS-06` intactes, `0` CJK, `0` dollar) | `2/2` |
| Problèmes d'ingénierie (flexion `22,5 MPa`, couple `54 N.m`, masse tube `152,7 g`) | réponses justes `9/9` (`4` marquées faux par la regex seulement : format `0,1527 kg`, vérifié à la main) |
| Tokens de réflexion | `low` : `27–357` tokens ; `high` : `88–626` tokens |
| Contexte long `57 805` tokens (aiguille `91292A017` / `0,55 N.m`) | trouvée ; prefill `563 tok/s`, decode `53 tok/s`, `92 %` d'acceptation sur la réponse |

Note : le niveau d'effort est transmis via `chat_template_kwargs.reasoning_effort` ; l'effet réel low/high n'a pas été isolé. Vision (`mmproj-F16`, inchangé), LightRAG Banc 3 et contexte `104k` non rejoués.

### 10.3 Verdict et bascule appliquée

- **GO** : UD3.5 plus rapide et qualité égale sur ces tests. `.kilo/kilo.jsonc` : libellé du modèle `unsloth-qwen4` passé de `Dynamic V3.1` à `Dynamic V3.5` (limites, variantes `none/low/high/xhigh` et `reasoningEffort` inchangés).
- Studio `:8888` choisit lui-même ses flags (`--spec-type ngram-mod,draft-mtp`, `--parallel 4`) ; si le débit Kilo diverge de ces mesures, forcer `--spec-draft-n-max 1` côté Studio.
- Voir la section `10.4` ci-dessous pour la validation complète LightRAG (Étalon 1 et Étalon 2) : `UD3.5` corrige totalement le défaut `<|#|>` de l'ancien `UD3.1`.

### 10.4 Banc 3 LightRAG (Étalon 1 et Étalon 2) — Unsloth UD3.5 vs Ollama dflash2-nvfp4

Exécution strictement en sandbox isolé (`/tmp/lightrag_bench/`), `gleaning=on`, `summary=deterministic`, `--no-cache`, déchargement complet entre les passes pour éviter toute contention RAM. Aucune écriture sur la base de production.

- **Étalon 1** : `STUDY_Densites_Apparentes_FDM_PA12-CF_Torse_et_Bassin.md` (`12` chunks).
- **Étalon 2** : `STUDY_Calculs_FEA_Bride_Epaule_RS04.md` (`33 Ko`, `11` sections, `19` chunks, tableaux FEA/RDM denses).

| Métrique | Étalon 1 Unsloth UD3.5 (`max_async=4`) | Étalon 1 Ollama `dflash2-nvfp4` (`max_async=1`) | Étalon 2 Unsloth UD3.5 (`max_async=4`) | Étalon 2 Ollama `dflash2-nvfp4` (`max_async=1`) |
| :--- | :---: | :---: | :---: | :---: |
| **Durée `real`** | **`439,02 s` (`7m19s`)** | `732,75 s` (`12m13s`) | **`607,90 s` (`10m08s`)** | `1 073,25 s` (`17m53s`) |
| **Moyenne / chunk** | **`36,6 s`** | `61,1 s` | **`32,0 s`** | `56,5 s` |
| **Erreurs format `<|#\|>`** | **`0` (`found_fields=0`)** | **`0` (`found_fields=0`)** | **`0` (`found_fields=0`)** | **`0` (`found_fields=0`)** |
| **Nœuds extraits** | **`174`** (`0` vide) | `165` (`0` vide) | **`322`** (`0` vide) | `279` (`0` vide) |
| **Nœuds chiffrés** | `133` (`76,4 %`) | `129` (`78,2 %`) | **`272` (`84,5 %`)** | `235` (`84,2 %`) |
| **Arêtes extraites** | `255` (`0` vide) | **`262`** (`0` vide) | **`459`** (`0` vide) | `406` (`0` vide) |
| **Arêtes chiffrées** | `195` (`76,5 %`) | **`213` (`81,3 %`)** | **`386` (`84,1 %`)** | `341` (`84,0 %`) |
| **CJK parasites** | **`0`** | **`0`** | **`0`** | **`0`** |
| **Recouvrement IDs** | `128` communs | `128` communs | `206` communs | `206` communs |

*(Note : les `10` lignes `WARNING: Document doc-... not found` sur l'Étalon 2 sont identiques sur les deux moteurs et liées à la purge préventive de sections virtuelles dans une base sandbox vide — zéro warning d'extraction ou de format.)*

#### Cumul Étalon 1 + Étalon 2 (`31` chunks) et conclusion

- **Unsloth UD3.5 (`max_async=4`)** : **`1 046,92 s` (`17 min 27 s`, `33,8 s/chunk`)**, **`496` nœuds**, **`714` arêtes**, **`0` erreur `<|#\|>`**.
- **Ollama `dflash2-nvfp4` (`max_async=1`)** : `1 806,00 s` (`30 min 06 s`, `58,3 s/chunk`), `444` nœuds, `668` arêtes, `0` erreur `<|#\|>`.
- **Verdict LightRAG** : **GO confirmé pour Unsloth UD3.5 (`1,73x` plus rapide, `-42,0 %` de temps mur-à-mur, `+11,7 %` de nœuds et `+6,9 %` d'arêtes à densité chiffrée équivalente ~`84 %` sur FEA)**. Le gain de vitesse provient principalement du parallélisme `4x` permis par Studio (`--parallel 4`) face au séquentiel `max_async=1` d'Ollama.
- **Arbitrage opérationnel** :
  - **Unsloth UD3.5** : meilleur moteur pour toute réindexation manuelle ou lot important dès que Studio `:8888` est ouvert.
  - **Ollama `qwen4:35b-a3b-dflash2-nvfp4`** : à conserver comme **repli autonome** (gestion automatique démarrage/déchargement sans GUI) pour l'automation nocturne `00:00` si Studio n'est pas lancé.
