# Rapport d'Évaluation & Benchmarks M1 Max — `Muse Glimmer 1.5 (30B)`

> **Document de référence D-Bot (`Apple M1 Max 64 Go`)** — Créé le `2026-12-20`
> **Moteurs mesurés** : `Ollama 0.40.25` (runner MLX + `DFlash-2` natif) et `Unsloth Studio 0.1.939-beta` (`llama-server 1.1.1-dev build 13171`, `commit 368fbb730`)
> **Documents compagnons** : [00_GUIDE_IA_Locale_M1Max_64Go.md](./00_GUIDE_IA_Locale_M1Max_64Go.md) et [58_Rapport_et_Plan_Test_Qwen4_35B_A3B_M1Max.md](./58_Rapport_et_Plan_Test_Qwen4_35B_A3B_M1Max.md)
> **Sources officielles** : [Ollama `muse-glimmer-1.5` tags](https://ollama.com/library/muse-glimmer-1.5/tags) et [Unsloth Muse Glimmer 1.5](https://unsloth.ai/docs/models/muse-glimmer)

> [!IMPORTANT]
> **Verdict Exécutif (`2026-12-20`)** :
> 1. **Complément « chirurgien » validé pour Kilo Code : `Unsloth 0.1.939-beta` + `unsloth/Muse-Glimmer-1.5-30B-GGUF` (`UD-Q5_K_M`) + `draft-dflash n_max=7`** (`24.61 GiB` RSS, `0` pageout, **`99.3–99.5 %` KV prefix cache hit -> `8.10 s` au tour 3 à `27.5k` tokens**, **`10/10` bugs Python** en `low` et `high`, Vision **`1.45x`–`1.84x` plus rapide** et **`2.1x–2.4x` moins de tokens image** qu'Ollama).
> 2. **Bug intrinsèque confirmé dans Ollama `0.40.25` MLX (`prefix_cache.go:401`)** : à `27k` tokens, Ollama échoue à restaurer le cache (`matched=27236 cached=0`) et **recalcule `~195 s` à chaque tour**, aussi bien en **`q8_0`** qu'en **`f16` natif isolé** (test A/B concluant). Ollama `muse-glimmer-1.5:30b-nvfp4` est donc **non recommandé pour Kilo Code multi-tours** tant que ce bug persiste.
> 3. **LightRAG = `NO-GO` strict sur les deux moteurs** : le modèle insère un espace parasite dans `< |#|>` (`0` entité, `0` arête, `13` lignes invalides). **`qwen4:35b-a3b-nvfp4` demeure obligatoire pour LightRAG.**
> 4. **Réglage critique #1** : `reasoning_effort: "low"` par défaut (`10/10` bugs en `66–79 s` vs `201–257 s` en `high`), avec **`output >= 24576`** pour éviter toute troncature en `high`/`xhigh`.

---

## 📑 Sommaire

- [1. Positionnement Architectural & Benchmarks Officiels](#1-positionnement-architectural--benchmarks-officiels)
- [2. Choix des Quantifications (Ollama & Unsloth)](#2-choix-des-quantifications-ollama--unsloth)
- [3. Anomalies & Pièges Critiques Identifiés](#3-anomalies--pièges-critiques-identifiés)
  - [3.1 Test A/B Ollama `prefix_cache.go:401` (`q8_0` vs `f16`)](#31-test-ab-ollama-prefix_cachego401-q8_0-vs-f16)
- [4. Résultats Mesurés sur Apple M1 Max (`64 Go`)](#4-résultats-mesurés-sur-apple-m1-max-64-go)
  - [4.1 Micro-balayage Speculative Decoding (`llama-server b13171`)](#41-micro-balayage-speculative-decoding-llama-server-b13171)
  - [4.2 Banc 1 — Débit, Niveaux Thinking & Mémoire (`64k`)](#42-banc-1--débit-niveaux-thinking--mémoire-64k)
  - [4.3 Banc 2 — Tool Calling, QA FR & Vision CAO/FEA](#43-banc-2--tool-calling-qa-fr--vision-caofea)
  - [4.4 Banc 3 — Revue Bugs Python (`validate_config`)](#44-banc-3--revue-bugs-python-validate_config)
  - [4.5 Banc 4 — Kilo Code Multi-tours (`~27k` tokens & KV Cache)](#45-banc-4--kilo-code-multi-tours-27k-tokens--kv-cache)
  - [4.6 Banc 6 — Format LightRAG (`<|#|>`)](#46-banc-6--format-lightrag-)
- [5. Réglages Optimaux & Intégration Kilo Code](#5-réglages-optimaux--intégration-kilo-code)
  - [5.1 Paramètres Unsloth Desktop (`:8888`)](#51-paramètres-unsloth-desktop-8888)
  - [5.2 Configuration déployée dans `.kilo/kilo.jsonc`](#52-configuration-déployée-dans-kilokilojsonc)
  - [5.3 Répartition finale du parc local à 3 modèles](#53-répartition-finale-du-parc-local-à-3-modèles)
- [6. Re-vérification `2026-12-26` (Unsloth `0.1.942-beta` / `b13656` & Ollama `0.40.26`)](#6-re-vérification-2026-12-26-unsloth-01942-beta--b13656--ollama-04026)

---

## 1. Positionnement Architectural & Benchmarks Officiels

`Muse Glimmer 1.5` (`30B` **dense**, `27.9B` backbone + `1.92B` clip vision/vidéo + `2.77B` DFlash-2, `52` couches dont `13` full attention + `39` sliding window `2048`, contexte natif **`1M`**, `1.6 GiB` KV FP16 à `128K` / `13 GiB` à `1M`) se positionne face à `Qwen4-35B-A3B` (`MoE` `~3–3.8B` actifs) sur les benchmarks officiels Meta / Artificial Analysis (`xhigh`) :

| Benchmark | Domaine D-Bot | `Muse Glimmer 1.5` (`30B`) | `Qwen4-35B-A3B` | Écart |
| :--- | :--- | :---: | :---: | :---: |
| **AA Intelligence Index v5.0.2** | Intelligence globale | **`34`** | `25` | **`+9 pts`** |
| **Output tokens / task (AA)** *(plus bas = mieux)* | Sobriété Thinking | **`66.2K`** | `205.1K` | **`-68 %` (`3.1x` moins)** |
| **HLE Diamond (AA)** | Raisonnement scientifique dur | **`24.7`** | `11.1` | **`2.23x` (`+13.6 pts`)** |
| **OSWorld v2.1** | Agent GUI / desktop | **`32.1`** | `17.2` | **`1.87x` (`+14.9 pts`)** |
| **Terminal-Bench 4.1** | Agent CLI / shell / debug | **`34.9`** | `21.2` | **`1.65x` (`+13.7 pts`)** |
| **FrontierCode-AA 2.0** | Algorithmique & bugs subtils | **`26.2`** | `16.1` | **`1.63x` (`+10.1 pts`)** |
| **DeepSWE v1.1** | Génie logiciel multi-fichiers | **`74.1`** | `63.0` | **`+11.1 pts`** *(zone Frontier 2026)* |
| **AutomationBench** | Appels d'outils (MCP) | **`65.0`** | `57.9` | `+7.1 pts` |
| **AA-Briefcase v1.1 (Elo)** | Cohérence multi-documents | **`1547`** | `1485` | `+62 Elo` |
| **MMMU Pro** | Vision schémas techniques | **`80`** | `76` | `+4 pts` |
| **VideoMME v2** | Analyse vidéo (sans audio) | **`66.0`** | `62.8` | `+3.2 pts` |
| **ScreenSpot Pro** | Repérage UI | **`72.6`** | `70.0` | `+2.6 pts` |
| **DeepSearchQA** | Recherche documentaire | **`90.7`** | `88.6` | `+2.1 pts` |

---

## 2. Choix des Quantifications (Ollama & Unsloth)

Les mesures KLD d'Unsloth montrent une différence majeure entre les checkpoints **QAD Meta** (`UD-Q4_K_XL`, `Meta Q4_K`, `NVFP4`) et les quants **dérivés directement du `BF16`** (`UD-IQ4_XS`, `UD-Q5_K_M`, `UD-Q6_K_XL`) :

| Quant / Tag | Moteur / Origine | Taille poids | Avg KLD vs BF16 | Avg Top-1 | KLD FR | Verdict M1 Max `64 Go` |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **`UD-Q5_K_M`** | Unsloth GGUF (BF16) | **`19.19 GB`** *(+ `3.6 GiB` `mmproj-BF16` + `1.8 GiB` `dflash`)* | **`0.0142`** | **`96.96 %`** (`98.08 %` code) | *très bas* | **RECOMMANDÉ N°1** (installé & validé) |
| `UD-IQ4_XS` | Unsloth GGUF (BF16) | `15.68 GB` | `0.0311` | `94.87 %` (`96.78 %` code) | `0.0150` | Meilleur 4-bit (option plus compacte) |
| `UD-Q4_K_XL` | Unsloth GGUF (Meta INT4 QAD) | `15.69 GB` | `0.0668` | `91.21 %` | `0.0465` | À éviter (`2.1x–3.1x` pire KLD) |
| `muse-glimmer-1.5:30b-nvfp4` | Ollama MLX (Meta NVFP4 QAD) | `19.3 GB` *(bundle complet)* | `0.0555–0.0720` | `91.19–92.57 %` | `0.0303–0.0463` | Rapide en one-shot (`DFlash-2`), mais bug cache `27k` |
| `muse-glimmer-1.5:30b-q4_K` | Ollama GGUF | `19.23 GB` | — | — | — | À éviter sur Mac |
| `UD-Q6_K_XL` | Unsloth GGUF (BF16) | `26.25 GB` | `0.0066` | `98.33 %` | *quasi BF16* | Option lente ponctuelle (`~9–13 tok/s`) |
| `bf16` (Ollama / Unsloth) | MLX / GGUF | `55.7–65 GB` | `0` | `100 %` | `0` | **EXCLU** (dépasse `56 GiB` Metal wired limit) |

---

## 3. Anomalies & Pièges Critiques Identifiés

1. **Bug intrinsèque Ollama `0.40.25` MLX (`prefix_cache.go:401`)** : voir test A/B section 3.1 ci-dessous.
2. **Configuration persistante LaunchAgent Ollama réalignée (`2026-12-20`)** : `/Users/davidsergent/Library/LaunchAgents/com.dbot.ollama-env.plist` (créé le `2026-12-13` avec `OLLAMA_KV_CACHE_TYPE=q8_0` et `OLLAMA_KEEP_ALIVE=30m`) a été réaligné sur le standard documenté **`f16` natif** (variable retirée) et **`15m`**.
3. **Défaut Unsloth `0.1.939-beta` (`/v1/load`, `--spec-default`) sans `dflash`** : sans passage explicite de `spec_draft_model`, `UD-Q5_K_M` tourne sans drafter à `9.7–10.2 tok/s`. De plus, `draft-dflash2` est lent (`68.9 s` load, `8.7–9.9 tok/s`). Il faut explicitement **`speculative_type: "draft-dflash"` + `spec_draft_n_max: 7`**.
4. **Auto-switch API Unsloth désactivé** : `/v1/chat/completions` renvoie `HTTP 400` tant que le bon modèle n'est pas chargé. Activer **`Model auto-switch (Settings > API)`** dans Unsloth Desktop.
5. **Thinking non désactivable** : seuls `low, medium, high, xhigh` existent (défaut `xhigh`). Même `think: false` génère `605–617` caractères de réflexion.

### 3.1 Test A/B Ollama `prefix_cache.go:401` (`q8_0` vs `f16`)

Test strictement identique au Banc 4 (`27 235` -> `27 420–27 492` tokens avec `tool_call`), sur l'instance `Ollama.app` (`q8_0`) puis sur une instance isolée `env -u OLLAMA_KV_CACHE_TYPE` (`f16` natif, port `11435`) :

| Type de cache KV Ollama | Log observé (`prefix_cache.go:401`) | Résultat Tour 2 |
| :--- | :--- | :--- |
| **`q8_0`** (`com.dbot.ollama-env.plist`) | `failed to restore cache, freeing all caches offset=27231` | **`matched=27236 cached=0 left=27492`** (`~195 s` recalc) |
| **`f16` natif** (variable retirée, isolé) | `failed to restore cache, freeing all caches offset=27231` | **`matched=27236 cached=0 left=27420`** (`~195 s` recalc) |

**Conclusion** : le bug est **indépendant de `OLLAMA_KV_CACHE_TYPE=q8_0`** ; il provient du runner MLX d'Ollama `0.40.25` lors de la restauration du cache préfixe `muse-glimmer-1.5` au-delà de la fenêtre glissante (`2 048` tokens). Les prompts courts (`<= 2 893` tokens) continuent d'avoir des cache hits normaux.

---

## 4. Résultats Mesurés sur Apple M1 Max (`64 Go`)

### 4.1 Micro-balayage Speculative Decoding (`llama-server b13171`)

| Configuration Unsloth `UD-Q5_K_M` (`64k`, `KV q8_0`, `parallel=1`) | Load | Débit `code_low` | Wall time (Fib.) | Verdict |
| :--- | :---: | :---: | :---: | :--- |
| Défaut Unsloth (`--spec-default`, sans `-md`) | `20.8 s` | `9.7–10.2 tok/s` | `49.27 s` *(interp.)* | **À ÉVITER** (`2.6x` plus lent) |
| `draft-dflash2`, `n_max=7` | `68.9 s` | `~8.7 tok/s` | `12.96 s` (`113` tok) | **À ÉVITER** |
| `draft-dflash2`, `n_max=4` | `—` | `~9.9 tok/s` | `12.85 s` (`127` tok) | **À ÉVITER** |
| `draft-dflash`, `n_max=3` | `5.1 s` | `~17.6 tok/s` | `8.29 s` (`146` tok) | Correct |
| **`draft-dflash`, `n_max=7`** | **`4.0 s`** | **`19.4–25.1 tok/s`** | **`5.45 s`** (`106` tok) | **GAGNANT** (`2.0x–2.6x` vs défaut) |

### 4.2 Banc 1 — Débit, Niveaux Thinking & Mémoire (`64k`)

| Test | **Ollama `0.40.25` MLX `nvfp4`** (`19 GB`, `DFlash-2` `36–78 %`, `0` pageout) | **Unsloth `UD-Q5_K_M`** (`24.61 GiB` RSS, `draft-dflash n=7`, `0` pageout) |
| :--- | :---: | :---: |
| **`code_low`** | **`13.69 s`** (`33.3 tok/s`, `456` tok, `1 080` ch. think) | `17.39 s` (`25.1 tok/s`, `436` tok, `1 044` ch. think) |
| **`code_medium`** | **`30.85 s`** (`29.1 tok/s`, `897` tok, `2 826` ch. think) | `44.00 s` (`20.9 tok/s`, `918` tok, `2 791` ch. think) |
| **`code_high`** | `72.25 s` (`24.3 tok/s`, `1 753` tok, `6 614` ch. think) | **`67.91 s`** (`21.3 tok/s`, `1 444` tok, `4 993` ch. think) |
| **`code_xhigh`** | **`59.33 s`** (`26.3 tok/s`, `1 559` tok, `5 715` ch. think) | `84.52 s` (`18.9 tok/s`, `1 600` tok, `6 004` ch. think) |
| **`prose_low` (FR)** | **`17.23 s`** (`24.6 tok/s`, `423` tok) | `29.04 s` (`13.4 tok/s`, `389` tok) |
| **Cold `64k` natif** | `5.96 s` (`load 3.23 s`, `732.5` prefill, **`49.6 tok/s`**, `78 %` DFlash) | `4.0 s` reload (`draft-dflash n=7`) |

### 4.3 Banc 2 — Tool Calling, QA FR & Vision CAO/FEA

| Épreuve | **Ollama MLX `nvfp4`** | **Unsloth `UD-Q5_K_M` (`mmproj-BF16`)** | Rappel `Qwen4` / `Gemma 4` |
| :--- | :---: | :---: | :---: |
| **Tool Calling ROS 2 (`5`)** | `4/5` (`2.24–4.14 s`)* | `4/5` (`4.06–5.10 s`)* | `5/5` (`2.53–2.73 s` / `2.66 s`) |
| **QA chiffrée FR (`5`, `0` signe dollar)** | **`5/5`** (`4.16–15.95 s`, moy. `8.77 s`) | **`5/5`** (`6.96–17.22 s`, moy. `10.74 s`) | `5/5` (`2.15–2.57 s` / **`1.12 s`**) |
| **Vision `Bride_Epaule_VonMises`** | `110.2 MPa` (`42.66 s`, `2 890` ptok) | **`110.2 MPa` (`23.15 s`, `1 203` ptok)** | `12.85 s` / **`6.16 s`** |
| **Vision `Bride_Epaule_face`** | `10` lobes (`37.96 s`, `1 718` ptok) | `10` lobes (**`37.07 s`**, `1 156` ptok) | — |
| **Vision `03_vue_dessus`** | `61.63 s` (`2 893` ptok) | **`38.03 s`** (`1 206` ptok) | — |
| **Total Vision (`3` images)** | `142.25 s` (moy. `47.4 s`) | **`98.26 s` (moy. `32.8 s`, `1.45x` + rapide)** | — |

*\*Sur `move_waist_yaw`, les deux ont appelé `rag_search` par prudence avant d'actionner le joint.*

### 4.4 Banc 3 — Revue Bugs Python (`validate_config`)

| Effort | **Ollama MLX `nvfp4`** | **Unsloth `UD-Q5_K_M`** | Rappel `qwen4:35b-a3b-nvfp4` |
| :--- | :---: | :---: | :---: |
| **`low`** | **`10/10` en `65.95 s`** (`1 170` tok, `1 579` ch. think) | **`10/10` en `78.66 s`** (`1 111` tok, `1 228` ch. think) | `16` cas limites en `128.2 s` (`5 560` tok) |
| **`high`** *(cap `4 096`)* | **`4/10` en `201.23 s`** *(tronqué : `15 859` ch. think)* | **`10/10` en `256.66 s`** (`13 560` ch. think) | — |

### 4.5 Banc 4 — Kilo Code Multi-tours (`~27k` tokens & KV Cache)

| Tour | **Ollama MLX `nvfp4`** (`q8_0` & `f16`) | **Unsloth `UD-Q5_K_M` (`draft-dflash n=7`)** | Rappel `qwen4:35b-a3b-kilo` (`54k`) |
| :--- | :---: | :---: | :---: |
| **Tour 1 (froid `27 235` tok)** | `199.67–205.17 s` (`~136` prefill, `tc=True`) | `267.41 s` (`104.1` prefill, `22.0` decode, `tc=True`) | `122.25 s` |
| **Tour 2 (cache hit)** | **ÉCHEC `prefix_cache.go:401` (`0 %` hit, `~195 s`)** | **`24.35 s` (`99.3 %` hit : `27 236 / 27 422`)** | **`2.34 s`** (`99.7 %` hit) |
| **Tour 3 (cache hit)** | *(annulé — recalcul complet)* | **`8.10 s` (`99.5 %` hit : `27 423 / 27 551`, `91292A017` exact)** | **`2.35 s`** (`99.9 %` hit) |

### 4.6 Banc 6 — Format LightRAG (`<|#|>`)

- **Ollama `nvfp4`** : `ent=0, rel=0, bad=13, cjk=0, complete=False` (`22.86 s`) — émet `< |#|>` (espace parasite après `<`).
- **Unsloth `UD-Q5_K_M`** : `ent=0, rel=0, bad=13, cjk=0, complete=False` (`31.43 s`) — même comportement tokenizer/modèle.
- **Verdict** : **`NO-GO` strict LightRAG**.

---

## 5. Réglages Optimaux & Intégration Kilo Code

### 5.1 Paramètres Unsloth Desktop (`:8888`)

- **Modèle / Quant** : `unsloth/Muse-Glimmer-1.5-30B-GGUF` (`UD-Q5_K_M`, `mmproj-BF16`, `dflash-Q4_K_M`)
- **Contexte** : `65536` (`64k`) | **`n_parallel`** : `1` | **KV Cache** : `q8_0` | **Flash Attention** : `on`
- **Speculative Decoding** : **`speculative_type: "draft-dflash"`**, **`spec_draft_n_max: 7`** *(ne pas laisser `--spec-default` ni `draft-dflash2`)*
- **API Settings** : activer **`Model auto-switch (Settings > API)`**
- **Échantillonnage officiel** : `temperature = 1.0`, `top_p = 0.95`, `top_k = 64`

### 5.2 Configuration déployée dans `.kilo/kilo.jsonc`

Déployée le `2026-12-20` dans [kilo.jsonc](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/.kilo/kilo.jsonc) **sans modifier** le modèle par défaut (`ollama/qwen4:35b-a3b-kilo` / `unsloth-qwen4`) ni l'agent `fast` (`ollama/gemma4:26b-kilo`) :
- **Provider `unsloth-glimmer`** (`http://127.0.0.1:8888/v1`, **`timeout: 600000`** pour les premiers tours froids `30k–64k`)
- **Modèle `unsloth/Muse-Glimmer-1.5-30B-GGUF`** : `context: 65536`, **`output: 24576`**, défaut **`reasoningEffort: "low"`**, variantes `low`, `medium`, `high`, `xhigh` (pas de `none`/`off`)
- **Agent primaire `glimmer`** : `model: "unsloth-glimmer/unsloth/Muse-Glimmer-1.5-30B-GGUF"`, `variant: "low"`, `temperature: 1.0`, `top_p: 0.95`

### 5.3 Répartition finale du parc local à 3 modèles

| Rôle D-Bot | Modèle & Moteur | Usage clé |
| :--- | :--- | :--- |
| **Sprint / QA / Vocal / Git / VLM rapide** | `ollama/gemma4:26b` / `-kilo` (`16–18 GiB`, `51–68 tok/s`) | Agent `fast`, `ask_rag.py`, vocal, VLM rapide (`6.16 s`) |
| **Quotidien lourd / LightRAG / `54k–128k` réactif** | `qwen4:35b-a3b-nvfp4` & `unsloth/Qwen4-35B-A3B-GGUF` (`42–53 tok/s`, `2.34 s/tour`) | Défaut Kilo & **seul modèle validé LightRAG** (`0` erreur `<\|#\|>`) |
| **« Chirurgien » bugs durs / refactoring / second avis** | **`unsloth/Muse-Glimmer-1.5-30B-GGUF` (`UD-Q5_K_M`)** (`24.6 GiB`, `draft-dflash n=7`, `8.1 s/tour` cache hit) | Agent `glimmer`, défaut `low`, escalade `medium`/`high` (`output 24576`) |

---

## 6. Re-vérification `2026-12-26` (Unsloth `0.1.942-beta` / `b13656` & Ollama `0.40.26`)

Banc comparatif exécuté le `2026-12-26` sur la même station **Apple M1 Max (`64 Go`)** en séquentiel strict (déchargement explicite entre runtimes, `temperature=1.0`, `top_p=0.95`, `top_k=64`, `ctx=65536`), pour mesurer les gains annoncés en `v0.1.941-beta` / `v0.1.942-beta` (`llama-server 1.2.0-dev build 13656`, `commit 4ceeb58a8`) et vérifier `Ollama 0.40.26`.

### 6.1 Tableau comparatif Avant (`2026-12-20`) vs Après (`2026-12-26`)

| Scénario / Métrique | Unsloth `0.1.939-beta` / `b13171` (`draft-dflash n=7`) | Unsloth `0.1.942-beta` / `b13656` (`auto`: `ngram-mod,draft-dflash n=7`) | Unsloth `0.1.942-beta` / `b13656` (`draft-dflash n=7` explicite) | Ollama `0.40.25` MLX `nvfp4` | Ollama `0.40.26` MLX `nvfp4` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Chargement / RSS (`64k`)** | `4.0 s` / `24.61 GiB` | `23.01 s` / `23.95 GiB` | **`4.64 s` / `24.20 GiB`** | `3.23 s` / `19 GB` | `9.95 s` / `19 GB` |
| **`code_low` decode (`tok/s`)** | `25.1` (`17.39 s`) | `27.63` (`30.10 s`, accept `52.2 %`) | **`32.40` (`25.82 s`, accept `65.7 %`, `+29.1 %`)** | `33.3` (`13.69 s`) | **`37.59` (`32.87 s`, `+12.9 %`)** |
| **`code_medium` decode (`tok/s`)** | `20.9` (`44.00 s`) | **`28.06` (`47.89 s`, accept `51.5 %`, `+34.3 %`)** | — | `29.1` (`30.85 s`) | — |
| **`prose_low` FR decode (`tok/s`)** | `13.4` (`29.04 s`) | `12.41` (`67.66 s`, accept `16.5 %`) | `12.55` (`76.33 s`, accept `16.8 %`) | `24.6` (`17.23 s`) | — |
| **Long contexte froid (`~28.9k` tok)** | `267.41 s` (`104.1` prefill, `22.0` decode) | — | `290.44 s` (`101.42` prefill, `18.61` decode, `91292A017` exact) | `199.67–205.17 s` (`~136` prefill) | `212.56 s` (`137.58` prefill, `32.80` decode, `91292A017` exact) |
| **Tour 2 KV Cache (`~28.9k` tok)** | `24.35 s` (`99.3 %` hit, `8.10 s` T3) | — | **`16.17 s` (`99.68 %` hit : `28 872 / 28 964`)** | ÉCHEC `prefix_cache.go:401` (`0 %` hit, `~195 s`)* | **`7.81 s` (`99.73 %` hit : `28 870 / 28 948`, `1.04 s` prefill)**† |
| **Pageouts delta (`vm_stat`)** | `0` | `0.02 Mo` | **`0.00 Mo`** | `0` | `3.12 Mo` |

*\*Test `2026-12-20` réalisé avec `tool_call`.*  
*†Test `2026-12-26` réalisé en texte pur multi-tours (sans `tool_call`) : aucune erreur `prefix_cache.go:401` dans `~/.ollama/logs/server.log` (`matched=28875 cached=28870 left=78`). Confirmé ensuite avec `tool_call` et retour `role: "tool"` en section 6.3 ci-dessous.*

### 6.2 Enseignements & réglages retenus après `2026-12-26`

- **Unsloth `0.1.942-beta` (`b13656`) progresse fortement sur le code** : `+29.1 %` sur `code_low` (`25.1 -> 32.40 tok/s`) et `+34.3 %` sur `code_medium` (`20.9 -> 28.06 tok/s`), tandis que la prose française dense reste plafonnée autour de `12.5 tok/s` (acceptation DFlash `~16.6 %`).
- **Mode `auto` amélioré mais `draft-dflash` pur reste gagnant** : `0.1.942-beta` active désormais automatiquement `--spec-type ngram-mod,draft-dflash --spec-draft-n-max 7` (plus de fallback silencieux sans drafter comme en `0.1.939-beta`), mais **`speculative_type: "draft-dflash"` + `spec_draft_n_max: 7`** conserve **`+17.3 %`** sur `code_low` (`32.40` vs `27.63 tok/s`, acceptation `65.7 %` vs `52.2 %`). On garde donc ce réglage explicite dans la section 5.1.
- **Note API Unsloth `0.1.942-beta`** : `POST /v1/unload` exige désormais explicitement `{"model_path": "unsloth/Muse-Glimmer-1.5-30B-GGUF"}` (retourne `HTTP 400` avec un corps vide `{}`).
- **Choix `UD-Q5_K_M` maintenu** : malgré la mise en avant de `UD-Q4_K_XL` dans la doc généraliste Unsloth (`18–24 Go` RAM/VRAM), `UD-Q5_K_M` reste préférable sur `M1 Max 64 Go` (`24.20 GiB` RSS, `KLD vs BF16 = 0.0142` vs `0.0668` pour `UD-Q4_K_XL` issu de l'INT4 QAT Meta).
- **Ollama `0.40.26` réhabilité pour le multi-tours** : gain de **`+12.9 %`** en code (`33.3 -> 37.59 tok/s`) et bug `prefix_cache.go:401` **confirmé corrigé** à `30k` tokens avec `tool_call` (section 6.3).

### 6.3 Confirmation `tool_call` à `~30k` tokens sur Ollama `0.40.26` (`2026-12-26`)

Test dédié en 3 tours avec outil `rag_search` obligatoire, `think="low"`, `num_ctx=65536`, `f16` KV natif (`pageouts` delta : `7.62 Mo`) :

| Tour | Contexte (`ptok`) | Log `prefix_cache.go:193` | Cache hit | Prefill / `wall_s` | Decode (`tok/s`) | Résultat |
| :--- | :---: | :--- | :---: | :---: | :---: | :--- |
| **T1 (froid + `tools`)** | `29 835` | `cache miss` (`left=29835`) | `0 %` | `219.03 s` (`136.21 tok/s`) / `227.99 s` | `29.18` (`96` tok) | `tool_call` `rag_search("couple de serrage vis 91292A017")` émis |
| **T2 (retour `role: "tool"`)** | `29 970` | `cache hit` (`matched=29836 cached=29831 left=139`) | **`99.54 %`** | **`1.59 s`** / **`4.05 s`** | `27.96` (`68` tok) | Confirmation exacte (`2.8 Nm` sur alu `6061-T6`) |
| **T3 (suivi utilisateur)** | `30 061` | `cache hit` (`matched=29971 cached=29966 left=95`) | **`99.68 %`** | **`1.00 s`** / **`8.69 s`** | `23.91` (`183` tok) | Réponse exacte (`qwen4:35b-a3b-dflash2-nvfp4`) |

**Verdict définitif (`Ollama 0.40.26`)** : **0 erreur `prefix_cache.go:401`** — le bug observé sous `0.40.25` est **corrigé** en `f16` natif, y compris avec `tool_call` et retour `role: "tool"` à `30k` tokens. **`unsloth/Muse-Glimmer-1.5-30B-GGUF` (`UD-Q5_K_M`)** reste la référence « chirurgien » dans Kilo Code pour sa fidélité BF16 (`KLD 0.0142` vs `0.0555–0.0720` NVFP4 QAD) et sa Vision (`1.45x` plus rapide), tandis qu'**Ollama `muse-glimmer-1.5:30b-nvfp4`** redevient une **option secondaire viable** (`19 GB`, prefill froid `+34 %` plus rapide et `code_low` `37.59 tok/s`).
