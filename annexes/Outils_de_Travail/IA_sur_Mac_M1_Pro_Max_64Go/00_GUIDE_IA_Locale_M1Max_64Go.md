# 💻 Guide Référence : IA Locale sur MacBook Pro M1 Max (64 Go)

> [!NOTE]
> Ce guide synthétise le socle actif d'inférence locale retenu sur Mac M1 Max (`64 Go` de RAM unifiée, `~400 Go/s`), **actualisé le `2026-12-25` suite à la bascule vers `qwen4:35b-a3b-dflash2-nvfp4` (MLX + DFlash2)** après l'ajout des 4 agents Kilo PhysCAD MCP filtrés (`cad`, `cad-lite`, `cad-drawing`, `cad-cam`) le `2026-12-23` et l'intégration le `2026-12-20` de `Muse Glimmer 1.5` (`UD-Q5_K_M`, agent `glimmer`) en complément du duo `qwen4:35b-a3b-dflash2-nvfp4` + `gemma4:26b` (et `unsloth/Qwen4-35B-A3B-GGUF` sous Unsloth Studio), et après benchmarks comparatifs écartant `qwen3.8:27b-*`, `qwen3.5:9b-*` et `flint-1.1:40b-a2b-nvfp4`. Il remplace les anciens guides de mai 2026 archivés dans [Archives](./Archives/) (`01_` à `54_`, exclus automatiquement de LightRAG).
> Pour les études détaillées, les mesures brutes historiques et le protocole de test complet, voir [55_Rapport_Expert_Qwen38_Unsloth_M1Max.md](./55_Rapport_Expert_Qwen38_Unsloth_M1Max.md), [56_Plan_Deploiement_Tests_Qwen38_LightRAG.md](./56_Plan_Deploiement_Tests_Qwen38_LightRAG.md), [57_Veille_et_Benchmark_Modeles_Robotique_Ollama_Unsloth.md](./57_Veille_et_Benchmark_Modeles_Robotique_Ollama_Unsloth.md), [58_Rapport_et_Plan_Test_Qwen4_35B_A3B_M1Max.md](./58_Rapport_et_Plan_Test_Qwen4_35B_A3B_M1Max.md) et [59_Rapport_Muse_Glimmer_1_5_M1Max.md](./59_Rapport_Muse_Glimmer_1_5_M1Max.md).

---

## 📑 Sommaire

- [1. Architecture Retenue](#1-architecture-retenue)
- [2. Modèles Viables Conservés](#2-modèles-viables-conservés)
  - [2.1 Compléments Spécialisés et Pont Robotique](#21-compléments-spécialisés-et-pont-robotique)
  - [2.2 Matrice Pratique d'Usage : Qwen4-35B-A3B vs Gemma 4 26B](#22-matrice-pratique-dusage--qwen4-35b-a3b-vs-gemma-4-26b)
  - [2.3 Historique consolidé des benchmarks M1 Max (progression 2026)](#23-historique-consolidé-des-benchmarks-m1-max-progression-2026)
- [3. Exclusions Actées](#3-exclusions-actées)
- [4. Réglages Système M1 Max](#4-réglages-système-m1-max)
  - [4.1 Réglages Ollama Desktop & Profils Séparés Kilo Code](#41-réglages-ollama-desktop--profils-séparés-kilo-code)
- [5. Commandes et Nettoyage Disque](#5-commandes-et-nettoyage-disque)

---

## 1. Architecture Retenue

La station locale repose sur **deux moteurs complémentaires uniquement**, pilotés depuis **Antigravity / Kilo** ([kilo.jsonc](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/.kilo/kilo.jsonc)) avec les serveurs MCP `dbot-rag` (documentation D-Bot) et `dbot-web` (SearXNG local `127.0.0.1:8088` partagé avec RAG Studio `:8765`, `~31,5 Mo` RSS actif, `0 Mo` arrêté) :

| Moteur | Port / Stockage | Rôle principal dans D-Bot |
| :--- | :--- | :--- |
| **Ollama (`0.40.26` MLX)** | `http://127.0.0.1:11434`<br>Modèles : `/Users/Shared/ollama-models` | Moteur principal d'indexation LightRAG (`qwen4:35b-a3b-dflash2-nvfp4`), requêtes QA rapides (`gemma4:26b`), usage RAG UI, et profils dédiés Kilo Code (`*-kilo` à `64k`). *(Bug `prefix_cache.go:401` sur `muse-glimmer-1.5` **corrigé sous `0.40.26`**, confirmé avec `tool_call` à `30k` — voir [59](./59_Rapport_Muse_Glimmer_1_5_M1Max.md).)* |
| **Unsloth Studio (`0.1.942-beta`, `llama-server b13656`)** | `http://127.0.0.1:8888/v1`<br>Modèles : `~/.cache/huggingface/hub` | Moteur agentique haute fidélité (`unsloth/Qwen4-35B-A3B-GGUF` `UD-Q4_K_XL` : *Tool Healing*, `52,5–53,1 tok/s`, `128k` à `0` swap), complément chirurgien **`unsloth/Muse-Glimmer-1.5-30B-GGUF` (`UD-Q5_K_M`, `draft-dflash n=7`, `32,4 tok/s` code)** et audit **Vision CAO** sur [Visual_Snapshots](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Exports_CAO_DBot/01_Torse_et_Bassin/Visual_Snapshots). |

---

## 2. Modèles Viables Conservés

Le catalogue actif est volontairement simplifié à **deux modèles Ollama complémentaires (`qwen4:35b-a3b-dflash2-nvfp4` et `gemma4:26b`, avec leurs profils `-kilo`) plus `unsloth/Qwen4-35B-A3B-GGUF` sur Unsloth Studio**, tenant confortablement en mémoire unifiée :

| Rôle | Modèle & Tag | Moteur | Empreinte | Usage recommandé |
| :--- | :--- | :--- | :--- | :--- |
| **Principal (Code, Conception Robot, `128k` & VLM)** | `unsloth/Qwen4-35B-A3B-GGUF` (`UD-Q4_K_XL` + `mmproj-F16.gguf`) | Unsloth Studio (`:8888`) | `35 Go` disque<br>(`26,55–33,18 GiB` RSS) | Orchestration agentique Kilo, conception robotique complexe (`high`/`xhigh`), appels outils MCP (*Tool Healing*), audits `128k` (`45,7 tok/s`), **`NO-GO` en indexation LightRAG** (`345` warnings `found 2/4 fields`). |
| **Principal MLX + DFlash2 (LightRAG, Revue de Code & Kilo cache)** | `qwen4:35b-a3b-dflash2-nvfp4` (et profil `qwen4:35b-a3b-kilo`) | Ollama MLX (`:11434`) | `36 Go` disque<br>(`25 GB` `ollama ps`) | Indexation LightRAG (`+31,6 %` en génération vs `nvfp4` sans DFlash2 : `68,14 tok/s`, `12/12` IDs), mode thinking `+33,5 %` (`69,69 tok/s`), revue de code approfondie, et profil Kilo `64k` (`qwen4:35b-a3b-kilo`). |
| **Agent Rapide, QA, Commits & VLM Léger (MoE)** | `gemma4:26b` (`26B-A4B nvfp4`, `~4B` actifs, et profil `gemma4:26b-kilo`) | Ollama MLX (`:11434`) | `16 Go` disque<br>(`16–18,3 GiB` RAM/VRAM) | **Validé Banc A (`15/15`, `67,9 tok/s`, `TTFT` QA `0,43 s`) & Banc 2026-12-12 (`27,7 s` sur `git diff`)** : dialogue vocal déporté, tool calling ROS 2 rapide, agent `fast` & `small_model` Kilo, synthèse QA (`1,12 s`) et VLM rapide (`6,16 s`) ; **`NO-GO` en indexation LightRAG** (`-67,4 %` d'arêtes). |
| **Complément « Chirurgien » (Bugs durs, Refactoring & Second Avis)** | `unsloth/Muse-Glimmer-1.5-30B-GGUF` (`UD-Q5_K_M` + `mmproj-BF16` + `dflash-Q4_K_M`) | Unsloth Studio (`:8888`, `draft-dflash n=7`) | `~24,9 GB` disque<br>(`24,61 GiB` RSS, `0` pageout) | **Validé [59_Rapport_Muse_Glimmer_1_5_M1Max.md](./59_Rapport_Muse_Glimmer_1_5_M1Max.md) (`2026-12-20`)** : `DeepSWE v1.1 = 74,1`, `Terminal-Bench 4.1 = 34,9`, `HLE = 24,7`, `10/10` bugs Python (`low` `78,7 s` / `high` `256,7 s`), `99,3–99,5 %` KV cache hit à `27,5k` (`8,10 s` tour 3), Vision `110,2 MPa` (`23,15 s`, `1 203` ptok) ; **`NO-GO` en indexation LightRAG** (espace `< \|#\|>`). |

### 2.1 Compléments Spécialisés et Pont Robotique

Des options spécialisées sont documentées et cadrées dans [57_Veille_et_Benchmark_Modeles_Robotique_Ollama_Unsloth.md](./57_Veille_et_Benchmark_Modeles_Robotique_Ollama_Unsloth.md) et [58_Rapport_et_Plan_Test_Qwen4_35B_A3B_M1Max.md](./58_Rapport_et_Plan_Test_Qwen4_35B_A3B_M1Max.md) sans alourdir le socle permanent :

- **Conception Robot "Qualité Maximale" (optionnel, cran au-dessus de `UD-Q4_K_XL`)** : `unsloth/Qwen4-35B-A3B-GGUF:UD-Q5_K_M` (`42,4 Go` disque, `~27–30 GiB` RAM avec Engram SSD, meilleur score Vision `0,888` / `DocVQA 0,968`), ou remplacement du 2e fichier Engram de `UD-Q4_K_XL` par `Qwen4-35B-A3B-engram-Q8_0.gguf_file` via `--ple` (`-6 %` KLD à RAM identique).
- **Vision Spatiale `Active Gaze` légère (Mac)** : `Molmo2-4B` (`~5,4 Go` natif `mlx-vlm`) ou `LocateAnything-3B` (`~4,7 Go` GGUF), alors que `NVIDIA Cosmos-Reason2` (`2B/8B`) vise d'abord l'écosystème NVIDIA CUDA/Jetson AI Lab et ne dispose pas de portage MLX/`Ollama` officiel sur Mac.
- **Upgrade Embarqué Jetson Orin Nano `8 Go` (hors-ligne, marge `2,60 Go`)** : **`lfm3:1.7b`** (ou `lfm2.5:1.2b`), **`qwen3.5:2b`** et le micro-routeur **`functiongemma`** (`270M`, `~288 Mo`, fine-tunable Unsloth) en remplacement de `qwen2.5:0.5b` ([47_Cerveau_IA_Ollama_LLM.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Annexes/jetson/brain/47_Cerveau_IA_Ollama_LLM.md)).

### 2.2 Matrice Pratique d'Usage : Qwen4-35B-A3B vs Gemma 4 26B

| Cas d'usage concret D-Bot | Modèle & Moteur à utiliser | Pourquoi (mesuré sur M1 Max) | Exemple direct |
| :--- | :--- | :--- | :--- |
| **Indexation graphe LightRAG & intégrité** | **Gemini Free Tier (cascade complète) -> repli local `qwen4:35b-a3b-dflash2-nvfp4`** | `0` erreur `<\|#\|>` sur Étalons 1 & 2 (`134/188` et `238/340` hérités de `nvfp4`), **`+31,6 %`** en génération avec DFlash2 (`68,14 tok/s`), `presence_penalty=0.0` (`gemma4` & `UD-Q4_K_XL` GGUF = `NO-GO`). | `index_docs.py --update` (`--provider ollama`) |
| **Conception robotique, code lourd, FEA & `128k`** | **`unsloth/Qwen4-35B-A3B-GGUF`** (`UD-Q4_K_XL` sur `:8888`, `n-max=1`) **ou `ollama/qwen4:35b-a3b-kilo`** | `DeepSWE 61,8`, `Terminal Bench 21,2`, `45–53 tok/s` decode, `476–520 tok/s` prefill, `0` swap à `105k` tokens, `99,7 %` cache hit Ollama (`2,34 s/tour`), *Tool Healing* Unsloth ; `16` cas limites détectés en revue Python (`128,2 s`) et `24,1 s` sur `git diff`. | Profil `unsloth-qwen4` / `qwen4:35b-a3b-kilo` dans Kilo |
| **Dialogue vocal déporté, commandes ROS 2 & `fast` Kilo** | **`gemma4:26b` / `gemma4:26b-kilo`** (`Ollama :11434`) | `TTFT` chaud `~0,43–0,60 s`, `50,7–67,9 tok/s`, `5/5` tool calling JSON strict, `27,7 s` sur `git diff` sans hallucination (`16–18,3 GiB` RAM, `6–8 Go` plus sobre que Qwen4). | `DbotBrainStreaming(model_name="gemma4:26b")` / agent `fast` Kilo |
| **Synthèse QA rapide sur extraits RAG** | **Gemini Free Tier -> `1min.ai` -> repli local `gemma4:26b`** *(ou `qwen4:35b-a3b-dflash2-nvfp4` en mode Expert RAG UI)* | `gemma4:26b` répond en **`1,12 s` moy.** (`2,3x` plus rapide que Qwen4, `5/5` exactitude cotes). | `ask_rag.py "..."` (ou RAG UI `ollama_gemma4`) |
| **Audit visuel CAO / FEA ponctuel** | **`gemma4:26b`** (rapide, `6,16 s`) ou **`Qwen4-35B-A3B`** (`12,85–13,04 s`, `5/5` OCR FEA/trous) | `gemma4:26b` est `2,1x` plus rapide en Vision CAO ; réserver `Qwen4-35B-A3B` (`mmproj-F16` / `nvfp4`) aux analyses couplées à de gros contextes ou vidéos longues. | Vision via Ollama (`gemma4:26b`) ou Unsloth `:8888` (`unsloth_qwen4`) |

### 2.3 Historique consolidé des benchmarks M1 Max (progression 2026)

Ce tableau conserve les mesures réelles exécutées à protocole équivalent sur cette station **Apple M1 Max (`64 Go`)** afin de suivre la progression des générations successives de modèles locaux :

| Date & Modèle | Format / Moteur | Empreinte RAM / VRAM | Decode (`tok/s`) | Prefill (`tok/s`) | Banc A (`15` req. : Tool / QA / Vision) | LightRAG Étalon 1 (`0` `<\|#\|>` / Nœuds / Arêtes) | Statut & Verdict |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`2026-11-14` — `qwen3.8:27b-mlx`** | MLX `nvfp4` (`18 Go`) / Ollama `0.40.16` | `22,9–27,6 GiB` | `32,3–38,6` *(MTP `68,5 %`)* | `134–144` | **`15/15`** en **`126,48 s`** (`7,83 / 3,15 / 14,31 s`) | **`0` err.** / `100` (`79` ch.) / `135` (`99` ch.) en `515,78 s` (`5` chunks, `103,2 s/u`) | **Retiré (`2026-12-12`)** après validation en production de `qwen4:35b-a3b-nvfp4` |
| **`2026-11-21` — `gemma4:26b`** | MLX `nvfp4` (`16 Go`) / Ollama `0.40.16` | **`18,28 GiB`** (`15,43 GiB` RSS) | **`67,9`** (`75,1` QA) | **`472,4`** | **`15/15`** en **`49,69 s`** (`2,66 / 1,12 / 6,16 s`) | **`NO-GO`** (`37` `<\|#\|\|>`, `69` nœuds, `44` arêtes `-67,4 %`, `160 s`) | **Maintenu** (Temps réel vocal, QA rapide, VLM rapide) |
| **`2026-11-21` — `inkling-2-mini:26b-a5b`** | MLX `nvfp4` (`20 Go`) / Ollama `0.40.17` | `24,38 GiB` (`13,82 GiB` RSS) | `18,1` | `244,1` | **`9/15`** en `356,29 s` (`0/5` tools hors Thinking, `V2` faux) | Non testé | **Retiré (`NO-GO` Banc A)** |
| **`2026-12-04` — `Qwen4-35B-A3B` (`UD-Q4_K_XL`)** | Unsloth GGUF (`35 Go`) / `llama-server b12966` (`n-max=1`, Engram SSD) | `26,55 GiB` (`64k`) / `29,7–30,4 GiB` (`VLM`) / `33,18 GiB` (`128k`, `0` swap) | **`52,5–53,1`** (`code`) / `49,4` (`prose`) / **`45,7`** (`105k`) | `192–235` (courts) / **`476–520`** (`54k–105k`) | **`15/15`** en **`88,66 s`** (`2,73 / 2,15 / 12,85 s`) | **`NO-GO`** (`345` warnings `found 2/4 fields` sur `2/9` chunks, `125/171`, `371 s`) | **Promu Maître Kilo Code, Conception & `128k` (`:8888`)** |
| **`2026-12-04` — `qwen4:35b-a3b-nvfp4`** | MLX `nvfp4` (`35 Go`) / Ollama `0.40.21` | **`25 GB`** (`64k`) / **`28 GB`** (`VLM` / `128k`) / `34 GB` (`RAG`) | `40,9–42,1` (`700` tok) / `46,8–52,9` (courts) / **`43,9`** (`105k`) | `109–166` (courts) / **`420,7`** (`105k`) | **`15/15`** en **`90,70 s`** (`2,53 / 2,57 / 13,04 s`) | **`GO`** Étalon 1 (`0` err., **`134/188`**, `581 s`, `64,5 s/u`, `1` CJK `边界` à `pp=0.3`) & Étalon 2 (`0` err., **`238/340`**, `0` CJK, `934 s`) | **Promu Maître LightRAG & Kilo Ollama (`2,34 s/tour` cache hit `99,8 %`)** — remplacé le `2026-12-25` par la variante `dflash2` |
| **`2026-12-20` — `muse-glimmer-1.5:30b-nvfp4`** | MLX `nvfp4` (`19,3 GB`) / Ollama `0.40.25` | `19 GB` (`64k`) / `23 GB` (`27k`) | `24,3–33,3` *(cold `49,6`, `DFlash-2` `36–78 %`)* | `466–732` (courts) / `136–157` (`1k–27k`) | `4/5` tool, `5/5` QA FR (`8,8 s`), Vision `47,4 s` moy. (`110,2 MPa` exact) | **`NO-GO`** (`< \|#\|>`, `0` ent. / `0` rel.) | **Limité aux requêtes courtes** (bug `prefix_cache.go:401` à `27k`, `q8_0` ET `f16`) |
| **`2026-12-20` — `Muse-Glimmer-1.5` (`UD-Q5_K_M`)** | Unsloth GGUF (`24,9 GB` bundle) / `llama-server b13171` (`draft-dflash n=7`) | **`24,61 GiB`** RSS (`64k`, `KV q8_0`, `0` pageout) | `18,9–25,1` (`code`) / `13,4` (`prose`) | `104,1` (`27k`) | `4/5` tool, `5/5` QA FR (`10,7 s`), Vision **`32,8 s` moy.** (`23,15 s` FEA `110,2 MPa`) | **`NO-GO`** (`< \|#\|>`, `0` ent. / `0` rel.) | **Promu Agent `glimmer` Kilo** (`99,5 %` cache hit `8,10 s/tour`, `10/10` bugs Python) — réévalué `b13656` le `2026-12-26` |
| **`2026-12-26` — `Muse-Glimmer-1.5` (`UD-Q5_K_M`)** | Unsloth GGUF (`24,9 GB`) / `llama-server b13656` (`draft-dflash n=7`) | **`24,20 GiB`** RSS (`64k`, `KV q8_0`, `0` pageout) | **`32,40`** (`code_low`, **`+29,1 %`**) / **`28,06`** (`medium` auto) / `12,55` (`prose`) | `101,42` (`28,9k`) | *(non relancé)* | **`NO-GO`** (`< \|#\|>`) | **Maintenu Agent `glimmer`** (`99,68 %` cache hit `16,17 s` T2 ; `auto` active `ngram-mod,draft-dflash` mais `draft-dflash` pur gagne `+17,3 %`) |
| **`2026-12-26` — `muse-glimmer-1.5:30b-nvfp4`** | MLX `nvfp4` (`19,3 GB`) / Ollama `0.40.26` | `19 GB` (`64k`, `100% GPU`) | **`37,59`** (`code_low`, **`+12,9 %`**) / `27,96–32,80` (`30k`) | `136,2–137,6` (`28,9–30k`) | *(non relancé)* | **`NO-GO`** (`< \|#\|>`) | **Bug `prefix_cache.go:401` corrigé (`99,54–99,68 %` hit à `30k` avec `tool_call`, `4,05 s` T2 / `8,69 s` T3)** — option secondaire viable |
| **`2026-12-25` — `qwen4:35b-a3b-dflash2-nvfp4`** | MLX `nvfp4` + DFlash2 (`36 Go`, `57,2B`) / Ollama `0.40.26` | **`25 GB`** (`16k` et `64k`, `100% GPU`) | **`68,14`** (JSON, **`+31,6 %`**) / `55,93` (code) / **`69,69`** (`low`, **`+33,5 %`**) / **`61,22`** (`high` `64k`) / `58,19–63,16` (`/v1`) | **`630,25`** (`1,4k` tok, `+6,6 %`) / `360,3` (`212` tok) | Thinking `low` (`666,7 N`, `46,95 MPa`) & `high` `64k` (`5000 N/vis`, `3000 N` glissement) exacts | **`GO`** (`12/12` IDs extraits, JSON fidèle, `+31,6 %` vs `51,79 tok/s` base) | **Promu Maître LightRAG & base `qwen4:35b-a3b-kilo` (`nvfp4` retiré)** |

#### Banc comparatif de simplification `2026-12-12` (Ollama `0.40.22` MLX, `num_ctx 262144`, `100% GPU`)

Comparatif direct exécuté via `ollama run --verbose` sur le `git diff` réel de la session (`~2770–3143` tokens) et une revue de bugs Python (`validate_config`) afin de valider la suppression de `flint-1.1` et `qwen3.5:9b` :

| Modèle (`2026-12-12`) | RAM active (`ollama ps`) | Prefill (`git diff`) | Decode (`tok/s`) | Message commit (`git diff`) | Revue bugs Python | Verdict |
| :--- | :---: | :---: | :---: | :--- | :--- | :--- |
| **`gemma4:26b`** | **`16 Go`** | `637,7` | **`50,65`** | **`27,7 s`** (`965` tok) — propre, `0` erreur | Non relancé (validé Banc A) | **Maintenu** (`small_model` + `fast` Kilo, QA, commits) |
| **`qwen4:35b-a3b-nvfp4`** | `24 Go` (`35 Go` disque) | `262,5` | `41,5–43,6` | **`24,1 s`** (`305` tok) — le plus fidèle, `0` erreur | **`16` cas limites** (`128,2 s`, `5560` tok) | **Maintenu** (LightRAG, code lourd, revue technique) |
| **`flint-1.1:40b-a2b-nvfp4`** | `23 Go` | **`751,1`** | `39,8–41,4` | `51,1 s` (`1881` tok) — 1 erreur factuelle | `5/5` bugs clés (`80,4 s`, `3265` tok) | **Retiré (`2026-12-12`)** : quasi même RAM que `qwen4`, surclassé en précision/concision |
| **`qwen3.5:9b`** | `8,0 Go` | `461,1` | `47,1` | `77,8 s` (`3270` tok) — hallucination 3e puce | Non relancé | **Retiré (`2026-12-12`)** : ~3× plus lent que `gemma4:26b` en *thinking* défaut |

#### Banc comparatif DFlash2 `2026-12-25` (Ollama `0.40.26` MLX, `100% GPU`, `16k` & `64k`)

Protocole séquentiel strict mono-modèle (déchargement explicite `keep_alive=0` + vérification `ollama ps` vide entre chaque modèle).

**Tableau 1 — Comparatif tête-à-tête `qwen4:35b-a3b-nvfp4` vs `qwen4:35b-a3b-dflash2-nvfp4` (`num_ctx = 16384`)** :

| Métrique / Test | `qwen4:35b-a3b-nvfp4` | `qwen4:35b-a3b-dflash2-nvfp4` | Écart / Ratio |
| :--- | :---: | :---: | :---: |
| **RAM chargée (`ollama ps`)** | `24 GB` | `25 GB` | `+1 GB` |
| **Chargement à froid (`load_duration`)** | `4,683 s` | `4,390 s` | `0,94x` *(warmup 1er jeton : `6,036 s`, `1,43 tok/s` sur `2` tok — init MLX du drafter)* |
| **Test 1 — Extraction JSON LightRAG** (`think=False`, `temp=0,1`, `1456` ptok, `2048` gtok) | Prefill `590,99 tok/s` \| Decode `51,79 tok/s` (`42,02 s`) | Prefill **`630,25 tok/s`** \| Decode **`68,14 tok/s`** (`32,38 s`) | Prefill `+6,6 %` \| Decode **`+31,6 %`** (`12/12` IDs identiques) |
| **Test 2 — Code Python structuré** (`think=False`, `temp=0,1`, `221` ptok, `1024` gtok) | Prefill `450,42 tok/s` \| Decode `51,63 tok/s` (`20,34 s`) | Prefill `437,35 tok/s` \| Decode **`55,93 tok/s`** (`18,83 s`) | Prefill `-2,9 %` \| Decode **`+8,3 %`** |
| **Test 3 — Mode Thinking `think="low"`** (`temp=1,0`, `126` ptok) | Prefill `374,24 tok/s` \| Decode `52,20 tok/s` (`283` tok) | Prefill `257,28 tok/s` \| Decode **`69,69 tok/s`** (`512` tok) | Decode **`+33,5 %`** (calcul exact `666,7 N` / `46,95 MPa`) |

**Tableau 2 — Validation `qwen4:35b-a3b-kilo` à `64k` (`num_ctx = 65536`, `temp = 0,2`, profil agents `cad*`)** :

Chargement à froid **`4,482 s`**, empreinte **`25 GB`**, **`100% GPU`**, runner **`mlx`** (aucun surcoût RAM vs `16k`).

| Test (`qwen4:35b-a3b-kilo`, `64k`) | Canal | Tokens | Débit mesuré | Durée | Résultat factuel |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Test A — `think="high"`** | `/api/chat` natif | `212` ptok / `2048` gtok | Prefill `360,3 tok/s` \| Decode **`61,22 tok/s`** | `34,05 s` | `thinking` `4322` car. + `content` `940` car. — calculs RDM exacts (`F0 = 5000 N/vis`, `total = 20000 N`, `F_slip = 3000 N`) |
| **Test B — `reasoning_effort="low"`** | `/v1/chat/completions` (Kilo) | `212` ptok / `1024` gtok | **`~58,19 tok/s`** *(mur-à-mur)* | `17,60 s` | HTTP `200`, clé `reasoning` `2465` car., `content` `0` car. (`finish=length`) |
| **Test B — `reasoning_effort="high"`** | `/v1/chat/completions` (Kilo) | `212` ptok / `1024` gtok | **`~63,16 tok/s`** *(mur-à-mur)* | `16,21 s` | HTTP `200`, clé `reasoning` `2494` car., `content` `0` car. (`finish=length`) |

> [!NOTE]
> **Paliers Thinking natifs Ollama Qwen4** : `ollama show qwen4:35b-a3b-kilo` déclare strictement **`false, off, low, high, xhigh`** (pas de niveau `medium` natif). La variante `medium` a donc été retirée pour Qwen4 dans [kilo.jsonc](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/.kilo/kilo.jsonc) (`cad`, `cad-drawing` et `cad-cam` passés sur `high`, `cad-lite` laissé sur `low` ; `unsloth-glimmer` conserve `medium`). Sur `/v1/chat/completions`, le plafond court `max_tokens=1024` du test B est entièrement consommé par `reasoning` (transparent en usage Kilo réel où `limit.output = 16384`).

---

## 3. Exclusions Actées

Pour éviter les crashs Metal, le swap SSD et la dispersion documentaire, les options suivantes sont définitivement écartées du socle actif :

- **Moteurs retirés** :
  - **vMLX / MLX Studio** : écarté après l'échec mesuré en Piste C (`1096,76 s`, bug `BatchMambaCache.extend()`, `block-disk-only` — voir [56_Plan_Deploiement_Tests_Qwen38_LightRAG.md](./56_Plan_Deploiement_Tests_Qwen38_LightRAG.md)).
  - **LM Studio / `llmster` & Jan** : redondants avec le duo Ollama MLX + Unsloth Studio.
  - **SGLang** : non mature sur Apple Silicon (`RadixAttention` absent sous MLX).
  - **VS Code + Continue / Roo Code / LanceDB** : remplacés par **Antigravity / Kilo** et **LightRAG MCP**.
- **Modèles & formats retirés** :
  - **Quantifications `2-bit`** (`JANG_2L`, `JANG_2S`, ex. `Mistral-Small-4-119B-A6B-JANG_2L`, `Qwen3.5-122B-A10B-JANG_2S`) : perte de rigueur sur le code, la syntaxe XML/JSON et les cotes mécaniques, et instabilité Metal sur longs contextes.
  - **Modèles massifs `70B` à `550B+`** (`DeepSeek-R1-Distill-Llama-70B`, `Llama 4 Scout`, `Qwen3.8-Flash-Next` `176B`, `DeepSeek-V4.1-Flash` `~500 Go`, `GLM-5.3-Flash` `320B`, `Nemotron 3.5 Super VL` `120B` et `Bolt` `74B`, `Qwen4-35B-A3B BF16` `114 Go` / `UD-Q8_K_XL` `62,3 Go`) : dépassent le plafond GPU Metal (`56 GiB`) ou saturent les `64 Go`.
  - **Anciennes générations & MoE intermédiaires dépassés** : `Qwen 3.6`, `Qwen3.5/3.6-35B-A3B`, **`Qwen3-Coder-Next` (`80B-A3B`)** (rendu obsolète par `Qwen4-35B-A3B`, plus intelligent, multimodal et plus léger), `GLM-4.7-Flash`, `Nemotron-3-Nano` `30B`, `DeepSeek-R1 32B`, `Gemma 4 31B Dense`, `Nemotron Omni`, `MiniMax M2.7`, et `unsloth/Qwen4-35B-A3B-MLX-4bit` (texte seul sans vision ni MTP).
  - **`inkling-2-mini:26b-a5b-nvfp4`** (*Thinking Machines Lab*, `26,4B` *looped MoE*) : retiré après échec mesuré au **Banc A** (`18,1 tok/s`, `0/5` `tool_calls` hors Thinking, `V2` faux).
  - **`flint-1.1:40b-a2b-nvfp4`** (*Recursive*, `39,8B-A2.5B`, `23 Go` RAM) : retiré le `2026-12-12` après benchmark comparatif face à `qwen4:35b-a3b-nvfp4` (`24 Go` RAM active) et `gemma4:26b` (`16 Go`) : malgré un prefill très rapide (`751 tok/s`) et `5/5` bugs clés détectés en Python, son *thinking* verbeux double la latence sur `git diff` (`51,1 s` avec 1 erreur factuelle contre `24,1 s` et `0` erreur pour `qwen4`) pour une empreinte RAM quasi identique.
  - **`qwen3.5:9b` / `qwen3.5:9b-kilo`** (`8,0 Go` RAM) : retiré le `2026-12-12` après benchmark (`77,8 s` et `3270` tokens avec hallucination sur `git diff` contre `27,7 s` et `0` erreur pour `gemma4:26b`) et remplacé dans Kilo (`small_model`, agent `fast`) par `gemma4:26b-kilo`.
  - **`qwen3.8:27b-mlx` / `qwen3.8:27b-kilo`** (`18 Go`) : définitivement retiré le `2026-12-12` suite à la bascule complète et validée vers `qwen4:35b-a3b-nvfp4`.
  - **`qwen4:35b-a3b-nvfp4`** (`35 Go` disque, sans drafter DFlash2) : retiré le `2026-12-25` au profit de **`qwen4:35b-a3b-dflash2-nvfp4`** (`36 Go` disque, `25 GB` GPU, `+31,6 %` extraction JSON / `+33,5 %` thinking), également utilisé comme nouvelle base de `qwen4:35b-a3b-kilo`.
  - **Embeddings LightRAG** : `EmbeddingGemma 2` non retenu face à `bge-m3` (`1024-dim`) déjà indexé.

---

## 4. Réglages Système M1 Max

Par défaut, macOS plafonne la mémoire GPU câblée (`wired`) autour de `70` à `80 %` de la RAM totale (`~48–51,3 GiB` sur `64 Go`). Pour autoriser jusqu'à `56 Go` au GPU lors des grosses sessions `>= 256k` tout en gardant `8 Go` vitaux pour macOS :

```bash
sysctl iogpu.wired_limit_mb
```

```bash
sudo sysctl iogpu.wired_limit_mb=57344
```

> [!CAUTION]
> Ne jamais relever `iogpu.wired_limit_mb` à `64 Go` (`100 %` de la RAM) : macOS doit impérativement conserver `4` à `8 Go` libres pour éviter un gel complet ou un redémarrage noyau. En pratique, jusqu'à `128k` contexte, `iogpu.wired_limit_mb=0` suffit largement (`28 GB` `ollama ps` et `33,18 GiB` Unsloth).

### 4.1 Réglages Ollama Desktop & Profils Séparés Kilo Code

1. **Variables `launchctl` de session pour `Ollama.app`** (déjà actives ; à réappliquer après redémarrage du Mac avant de lancer Ollama) :

```bash
launchctl setenv OLLAMA_FLASH_ATTENTION "1" && launchctl setenv OLLAMA_NUM_PARALLEL "1" && launchctl setenv OLLAMA_MAX_LOADED_MODELS "1" && launchctl setenv OLLAMA_KEEP_ALIVE "15m"
```

   * `OLLAMA_KV_CACHE_TYPE` reste volontairement non défini (**`f16` natif** conservé pour la qualité du graphe LightRAG ; LaunchAgent `com.dbot.ollama-env.plist` réaligné sur `f16` / `15m` le `2026-12-20`).
   * `OLLAMA_MAX_LOADED_MODELS` doit impérativement rester à **`1`** (`qwen4` `25–34 GB` + un second modèle satureraient les `64 Go`).

2. **Profils configurés dans [kilo.jsonc](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/.kilo/kilo.jsonc)** :

| Profil Kilo | Modèle source | Contexte & `limit` Kilo | Thinking par défaut (`variants`) | Usage dans Kilo Code |
| :--- | :--- | :---: | :--- | :--- |
| **`unsloth-qwen4`** *(défaut principal `:8888`)* | `unsloth/Qwen4-35B-A3B-GGUF` | `65536` / `16384` | `low` (`none`, `low`, **`high`**, **`xhigh`** — *sans `medium`*) | Conception robot, chantiers lourds (`UD-Q4_K_XL` + `mmproj-F16` + *Tool Healing* + MTP `n-max=1`). |
| **`unsloth-glimmer`** *(agent `glimmer` `:8888`)* | `unsloth/Muse-Glimmer-1.5-30B-GGUF` (`UD-Q5_K_M`) | `65536` / `24576` (`timeout 600s`) | **`low`** (`low`, `medium`, `high`, `xhigh` — *pas de `off`*) | Agent chirurgien pour bugs complexes, refactoring multi-fichiers et audits (`draft-dflash n=7`, `99,5 %` cache hit `8,10 s/tour`, `24,6 GiB` RSS). |
| **`ollama/qwen4:35b-a3b-kilo`** | `qwen4:35b-a3b-dflash2-nvfp4` | `65536` / `16384` | `low` (`none`, `fast`, `low`, **`high`**, **`xhigh`** — *sans `medium`*) | Code complexe et audit rapide sans Unsloth Studio (base MLX + DFlash2, `57,2B`, `25–28 GB`). |
| **`ollama/gemma4:26b-kilo`** | `gemma4:26b` | `65536` / `8192` | `none` (`fast`, `thinking`) | `small_model`, agent `fast` (Git / shell rapide), tâches quotidiennes et analyse VLM légère (`16–18,3 GiB`). |

3. **Agents CAO PhysCAD MCP dans Kilo (`2026-12-23`, fenêtre `64K` préservée)** :
   * Les `665` outils bruts de PhysCAD (`~145K–176K` tokens) dépassant `65 536` tokens, [kilo.jsonc](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/.kilo/kilo.jsonc) passe par le proxy filtré [physcad_mcp_proxy.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/scripts/physcad_bridge/physcad_mcp_proxy.py) avec blocage global `"physcad-*": "deny"` (`0` token sur les autres agents).
   * Modèle par défaut : `ollama/qwen4:35b-a3b-kilo` (`temperature: 0.2`, `dbot-rag` actif, `dbot-web` coupé ; `ollama/muse-glimmer-1.5:30b-nvfp4` non ajouté) :

| Agent Kilo | Profil MCP proxy | Tokens outils | Variante par défaut | Garde-fous `"ask"` |
| :--- | :--- | :---: | :---: | :--- |
| **`cad`** | `design` (`49` outils) | `~16–20K` | **`high`** | `model_remove`, `timeline_delete` |
| **`cad-lite`** | `design_lite` (`32` outils) | `~10–12K` | **`low`** *(bascule `gemma4:26b-kilo` possible)* | `timeline_delete` |
| **`cad-drawing`** | `drawing` (`28` outils) | `~11–13K` | **`high`** | — |
| **`cad-cam`** | `cam` (`30` outils) | `~9–11K` | **`high`** | `cam_post` *(avant G-code)* |

   * Détails complets et mesures de réduction (`8.8x` à `31.5x`) : [GUIDE_COMPLET_PhysCAD_Installation_MCP_et_Evaluation_D-Bot.md](../PhysCAD/GUIDE_COMPLET_PhysCAD_Installation_MCP_et_Evaluation_D-Bot.md#43-proxy-mcp-filtré--intégration-kilo-code-64k).

---

## 5. Commandes et Nettoyage Disque

### Maintenance Ollama courante

```bash
ollama list
```

```bash
ollama ps
```

```bash
ollama show --modelfile qwen4:35b-a3b-dflash2-nvfp4
```

### Règles de vigilance avant nettoyage du cache Hugging Face (`~/.cache/huggingface/hub`)

Lors des purges de caches modèles obsolètes (`JANGQ-AI`, `OsaurusAI`, `dealignai`, `lmstudio-community`, `mlx-community`, `ncls-p`, `~/.lmstudio`, `Jan`, `/Users/Shared/IA`, `models--unsloth--Qwen3.8-27B-GGUF` déjà purgé), **conserver impérativement** :

1. **`~/.cache/huggingface/hub/models--unsloth--Qwen4-35B-A3B-GGUF`** : poids `UD-Q4_K_XL` et `mmproj-F16.gguf` servis par Unsloth Studio (`:8888`).
2. **`~/.cache/huggingface/hub/models--docling-project--*`** : modèles `Docling / TableFormer` utilisés par [index_docs.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/rag/index_docs.py) pour l'extraction des PDF techniques.
3. **Modèles vocaux D-Bot (`faster-whisper`, `Qwen3-TTS`, `F5-TTS`)** : vérifier leur usage dans les pipelines audio avant suppression.
