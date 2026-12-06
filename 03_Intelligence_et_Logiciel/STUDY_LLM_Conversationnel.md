---
type: study
title: Intelligence Conversationnelle (Architecture Hybride Cloud / Edge < 1,2 s)
subsystem: Intelligence_et_Logiciel
status: active
superseded_by: ""
updated: 2026-12-06
depends_on:
  - ./FINAL_CONSOLIDE_03_Intelligence_et_Logiciel.md
  - ../04_Perception_et_Sensors/FINAL_Architecture_Audio.md
---

# 09. Intelligence Conversationnelle (Architecture Hybride Cloud/Edge)

Ce document détaille la boucle conversationnelle de D-Bot sur **NVIDIA Jetson Orin Nano Super (`8 Go`)**, optimisée pour rester strictement sous le budget RAM **`< 5,5 Go / 8 Go`** tout en abaissant la latence perçue de `~2,1 s` à **`< 1,2 s`**.

---

## 📑 Sommaire

- [**1. Architecture Logicielle & Budget Latence (< 1,2 s)**](#1-architecture-logicielle--budget-latence--12-s)
- [**2. Optimisations RAM (< 5,5 Go) & Audio Headless**](#2-optimisations-ram--55-go--audio-headless)
  - [A. Le Conflit Audio GDM (Headless)](#a-le-conflit-audio-gdm-headless)
  - [B. Maîtrise RAM Ollama & Quantification STT int8](#b-maîtrise-ram-ollama--quantification-stt-int8)
- [**3. Capacité d'Action (Function Calling) & Secours Hors-Ligne**](#3-capacité-daction-function-calling--secours-hors-ligne)
- [**4. Mode d'Emploi (Démarrage Automatisé)**](#4-mode-demploi-démarrage-automatisé)
- [**5. Fichiers Sources de Référence**](#5-fichiers-sources-de-référence)

---

## 1. Architecture Logicielle & Budget Latence (< 1,2 s)

La mesure de la chaîne historique (`VAD ~0,25 s` + `Faster-Whisper small fp16 ~1,2 s` + `LLM Gemini ~0,5 s` + `TTS ~0,1 s`) donnait **`~2,0 à 2,1 s`** bout-en-bout (le chiffre `< 1 s` ne concernait que `LLM + TTS`). Pour atteindre **`< 1,2 s`** perçu en interaction réelle :

1. **Écoute, VAD Matériel & Regard Immédiat (`ReSpeaker XVF-3800`)** :
   Le VPU matériel assure la réduction de bruit et l'annulation d'écho (`Code/dbot/audio/audio_io_v2.py`). Dès la détection **DoA (`< 100 ms`)**, `Code/dbot/behaviors/audio_gaze.py` oriente la tête (`2x RS-05`) vers le locuteur, fournissant un accusé de réception comportemental instantané.
2. **Speech-to-Text (`Faster-Whisper small int8`, `beam_size=1`, CUDA)** :
   Passage de `fp16` (`2,0 Go`, `~1,2 s`) à **`int8` + `beam_size=1`** dans `Code/dbot/audio/stt.py` (`~0,6 - 0,8 Go` VRAM, **`~0,5 - 0,7 s`**).
3. **LLM Hybride en Streaming (`Gemini 3.1 Flash Lite` / `Ollama Qwen2.5:0.5b`)** :
   * **Primaire (Cloud)** : **Google Gemini `3.1 Flash Lite`** en **streaming phrase par phrase** (`Code/dbot_next/brain/llm_client_streaming.py`, premier chunk `< 0,3 s`).
   * **Secours Hors-Ligne** : bascule automatique sur **`Ollama + Qwen2.5:0.5b`** si coupure Wi-Fi `> 2 s`.
4. **Synthèse Vocale (`Kokoro-ONNX` / `Piper-TTS`)** :
   * Stack actuelle : **`Piper-TTS`** (`fr_FR-siwis-medium.onnx`, `< 100 ms`).
   * Stack cible next-gen : **`Kokoro-ONNX`** (`Code/dbot_next/audio/tts_kokoro.py`, `onnxruntime-gpu`, voix **`ff_siwis`**, `< 150 ms`, `~0,2 - 0,3 Go` RAM).

---

## 2. Optimisations RAM (< 5,5 Go) & Audio Headless

### A. Le Conflit Audio GDM (Headless)
L'interface graphique Ubuntu (`GDM`) verrouille les périphériques PulseAudio et consomme `~1,5 Go` de RAM. Le passage en mode autonome headless (`sudo systemctl isolate multi-user.target`) libère l'audio pour le `ReSpeaker` et dégage la RAM nécessaire à la vision (`OAK-D` / `YOLO-World`).

### B. Maîtrise RAM Ollama & Quantification STT `int8`
* **`OLLAMA_KEEP_ALIVE=0` obligatoire** : empêche le runner `Qwen2.5:0.5b` (`~1,2 - 1,5 Go`) de rester résident en mémoire unifiée après le retour du cloud.
* **Total simultané maîtrisé** : `~3,8 Go` en mode cloud nominal et `<= 5,1 Go` en bascule hors-ligne (sous le plafond **`5,5 Go / 8 Go`** — voir tableau détaillé dans [FINAL_CONSOLIDE_03_Intelligence_et_Logiciel.md](./FINAL_CONSOLIDE_03_Intelligence_et_Logiciel.md) §2.1).
* **Protection JetPack 6** : toute mise à jour de `faster-whisper`, `kokoro-onnx` ou `onnxruntime` sur Jetson s'exécute impérativement avec `--no-deps`.

---

## 3. Capacité d'Action (Function Calling) & Secours Hors-Ligne

* **Mode Cloud (`Gemini 3.1 Flash Lite`)** : `Function Calling` natif dans `Code/dbot/brain/llm_client.py` (recherche web `ddgs`, déclenchement vision `OAK-D`, postures/regards).
* **Fiabilisation du repli hors-ligne (`Qwen2.5:0.5b`)** : un modèle de `0,5 B` paramètres générant fréquemment des appels JSON malformés, un **routeur d'intentions déterministe** (mots-clés / regex prioritaire pour arrêt, mouvement cou, état batterie, salut) sécurise le repli, validé par une **suite de tests automatisés de coupure Wi-Fi (`> 2 s`)** à intégrer dans `Code/tests/`.

---

## 4. Mode d'Emploi (Démarrage Automatisé)

**1. Mode Autonome (Production headless `< 5,5 Go`)** :
```bash
./Code/scripts/audio/start_autonomous.sh
```

**2. Mode Développement (Avec écran NoMachine)** :
```bash
./Code/scripts/audio/start_nomachine.sh
```

---

## 5. Fichiers Sources de Référence
* `Code/dbot/brain/llm_client.py` : logique hybride Gemini / Ollama.
* `Code/dbot_next/brain/llm_client_streaming.py` & `async_conversation.py` : pipeline streaming.
* `Code/dbot/audio/stt.py` & `Code/dbot_next/audio/stt_streaming.py` : transcription Faster-Whisper CUDA.
* `Code/dbot_next/audio/tts_kokoro.py` & `Code/dbot/audio/tts.py` : synthèse vocale Kokoro-ONNX / Piper.
* `Code/dbot/behaviors/audio_gaze.py` & `Code/scripts/behaviors/chatbot_local_v2.py` : regard DoA et boucle conversationnelle.
