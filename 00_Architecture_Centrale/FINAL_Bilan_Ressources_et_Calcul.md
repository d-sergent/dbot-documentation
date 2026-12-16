---
type: final
title: "Spécification Technique : Bilan des Ressources et Puissance Calculatoire"
subsystem: Architecture_Centrale
status: active
superseded_by: ""
updated: 2026-12-13
depends_on:
  - ./FINAL_Synthese_Projet.md
  - ../03_Intelligence_et_Logiciel/FINAL_Config_OS_Jetson.md
  - ../03_Intelligence_et_Logiciel/FINAL_CONSOLIDE_03_Intelligence_et_Logiciel.md
---

# 📊 SPÉCIFICATION TECHNIQUE : BILAN DES RESSOURCES ET PUISSANCE CALCULATOIRE

Ce document établit la **matrice officielle d'allocation des ressources (CPU, RAM, VRAM)**, le **découpage de charge matériel** et l'**analyse comparative face à la concurrence** (Tesla Optimus Gen 2, Unitree G1, Figure 02) pour le robot humanoïde D-Bot V1.

---


## 📑 Sommaire

- [**1. Vue d'Ensemble & Découpage Matériel de la Charge Calculatoire**](#1-vue-densemble-découpage-matériel-de-la-charge-calculatoire)
- [**2. Matrice d'Allocation Cumulée des Ressources (Pool Unifié `8,0 Go`)**](#2-matrice-dallocation-cumulée-des-ressources-pool-unifié-80-go)
- [**3. Analyse Comparative : D-Bot V1 vs Concurrence Humanoïde**](#3-analyse-comparative-d-bot-v1-vs-concurrence-humanoïde)
- [**4. Synthèse et Perspectives d'Évolution**](#4-synthèse-et-perspectives-dévolution)

---

## 1. Vue d'Ensemble & Découpage Matériel de la Charge Calculatoire

La **Jetson Orin Nano Super `8 Go` (`67 TOPS`, TDP `25 W` Super Mode, `~31 - 35 W` système avec USB)** sous Ubuntu `22.04 LTS` headless (`multi-user.target`, zéro Docker en V1, JetPack 6 / Kernel `5.15`) est déchargée des boucles rapides grâce à une architecture distribuée sur `4` niveaux :

1. **Vision Réflexe & Profondeur (VPU Intel Myriad X - OAK-D Pro FF)** :
   - Traitement de la profondeur stéréo active IR (`1280x800`, `30 fps`).
   - Filtrage WLS (*Weighted Least Squares*) matériel.
   - Calcul des alertes de sécurité de proximité (`Z < 500 mm`) à `< 5 ms`.
   - Suivi optique d'objets `dai.node.ObjectTracker` et inférence `YOLO-World`.
2. **Cervelet Temps Réel & Moteurs (`2x Teensy 4.1` + `2x SK Pang Triple CAN` via `2x ADuM3160`)** :
   - Protocole binaire `COBS + CRC-16` (`100 - 200 Hz` Jetson <-> Teensys).
   - Boucles locales des **`27` actionneurs RobStride** (`500 Hz` jambes/taille dont `Waist Yaw RS-06`, `250 Hz` bras dont `2x RS-10P`, `100 Hz` cou `2x RS-05`), complétées par `2x XIAO ESP32-S3` pour les `16` servos Feetech des mains (`43 DOF` total).
   - Émission des trames de commande MIT (`Kp, Kd, q, dq, tau_ff`).
3. **Moelle Épinière, Watchdog & Équilibre (`Sony Spresense`, `JP1 = 3,3 V`)** :
   - Lecture de l'IMU `BMI270` (`416 Hz`, `0x68`) sur le torse et de `2x ADS1115` (`8x FSR 402` sous les pieds).
   - Watchdog matériel front `5 Hz` sur `Pin D12` et réflexe `Damping` `< 1 ms` (`D2 -> Pin 2` Teensys).
4. **Dialogue & Cognition Vocale Hybride (ReSpeaker XVF-3800 + Jetson)** :
   - Audio matériel `ReSpeaker XVF-3800` (VAD/AEC/DoA `360 deg`, `< 100 ms` via `audio_gaze.py`).
   - STT local `Faster-Whisper small int8` (`beam_size=1`, CUDA Jetson, `~0,7 Go` unifiés).
   - LLM hybride **`Gemini 3.1 Flash Lite`** (cloud streaming) avec repli hors-ligne **`Ollama Qwen2.5:0.5b`** (`OLLAMA_KEEP_ALIVE=0`) + routeur déterministe.
   - Synthèse vocale neuronale **`Kokoro-ONNX` (`ff_siwis`) / `Piper-TTS`** (`< 150 ms`, `~0,3 Go` unifiés).

---

## 2. Matrice d'Allocation Cumulée des Ressources (Pool Unifié `8,0 Go`)

Sur la Jetson Orin Nano Super, les **`8,0 Go` LPDDR5** forment un **pool unifié partagé CPU + GPU** (`~7,4 à 7,6 Go` réellement exploitables après réservation noyau/framebuffer). L'architecture V1 headless (zéro Docker) maintient le pic strictement sous **`< 5,5 Go`** afin d'exclure tout déclenchement de l'`OOM Killer` :

| Composant actif simultanément | Mode Nominal (Cloud Gemini) | Mode Secours Hors-Ligne (Ollama) | Mesure de maîtrise RAM/VRAM unifiée |
| :--- | :---: | :---: | :--- |
| **OS Ubuntu `22.04` headless** (Kernel `5.15`) | `0,8 Go` | `0,8 Go` | GDM arrêté (`multi-user.target`), zéro Docker |
| **STT `Faster-Whisper small int8`** (`beam_size=1`) | `0,7 Go` | `0,7 Go` | Quantisation `int8` sur CUDA |
| **TTS (`Kokoro-ONNX` / `Piper-TTS`)** | `0,3 Go` | `0,3 Go` | Modèle ONNX léger (`~0,2 - 0,3 Go`) |
| **Vision (`OAK-D Pro` + `YOLO-World` / `depth`)** | `1,5 Go` | `1,3 Go` | Inférence VPU OAK-D déportée + budget CUDA borné |
| **Contrôle Python (`dbot` + `teensy_bridge` / ROS 2)** | `0,5 Go` | `0,5 Go` | Processus natifs légers |
| **LLM Fallback (`Ollama Qwen2.5:0.5b`)** | `0,0 Go` | `1,2 - 1,5 Go` | **`OLLAMA_KEEP_ALIVE=0`** (déchargement immédiat) |
| 🟢 **TOTAL SIMULTANÉ (POOL UNIFIÉ)** | **`~3,8 Go`** | **`~4,8 - 5,1 Go`** | **Marge garantie `>= 2,3 Go` sous `7,4 - 7,6 Go` utiles (`< 5,5 Go`)** |

*(Note V2 : le **LiDAR 3D `Unitree L2`** et les politiques **`LeRobot` ACT** complètes ne font pas partie de l'enveloppe V1 active et sont suivis pour les itérations V2/V3.)*

---

## 3. Analyse Comparative : D-Bot V1 vs Concurrence Humanoïde

| Fonctionnalité / Brique IA | **Tesla Optimus Gen 2** | **Unitree G1** | **Figure 02** | **D-Bot V1 (Spécification V1)** |
| :--- | :---: | :---: | :---: | :--- |
| **Vision 3D Réflexe (Danger/Obstacles)** | Stereo IR Custom (< 15 ms) | 3D LiDAR + Stereo | 6× Caméras Stéréo | ✅ **OAK-D Pro FF + VPU WLS (< 15 ms)** |
| **Perception Sémantique Temps Réel** | Occupancy Network Custom | YOLO-World / PointCloud | Vision Transformer | ✅ **YOLO-World v2 TensorRT FP16 (80+ FPS)** |
| **Audio & Dialogue Temps Réel** | Cloud Déporté | Local / Cloud | OpenAI Speech-to-Speech | ✅ **Hybride `Faster-Whisper int8` + `Gemini 3.1 Flash Lite` / `Ollama` + `Kokoro-ONNX`** |
| **Stabilisation du Regard (VOR)** | Réflexe VOR Matériel | Réflexe VOR | Réflexe VOR | ✅ **Réflexe VOR IMU BMI270 (Cou `2x RS-05`)** |
| **Altimétrie du Sol (Elevation Grid 2.5D)** | **✅ Ground Grid 3D** | **✅ Elevation Grid** | **✅ Occupancy 3D** | ⏳ **OAK-D Pro (V1) + LiDAR Unitree L2 (V2)** |
| **Reconnaissance de Gestes de la Main** | **✅ Hand Gestures** | **✅ Hand Pose** | **✅ Tactile/Gestures** | 🏆 **YOLO-Pose TensorRT (60 FPS @ 8 ms)** |
| **Suivi d'Attitude Humaine 3D** | **✅ Social Navigation** | **✅ Human Tracking** | **✅ People 3D** | 🏆 **Filtre Kalman 3D Multi-Objets** |

---

## 4. Synthèse et Perspectives d'Évolution

1. **Rendement Énergétique & Thermique (`25 W` Super Mode)** :
   Grâce au déport des calculs lourds (VPU OAK-D, `2x Teensy 4.1`, `Spresense`, cloud Gemini nominal), le bloc cerveau consomme **`~31 - 35 W` système** (sur un rail buck `19 V / 5 A = 95 W`, soit `~36,8 %` de charge), avec suivi thermique à valider `20 min` en torse fermé (`Torse-123 v54_assainissement v13`).
2. **Évolutions Logicielles Futures (V2 & V3)** :
   La marge mémoire unifiée (`~3,7 Go` libres en mode nominal, `>= 2,3 Go` en secours hors-ligne) préserve la stabilité V1 et permet d'envisager en V2/V3 l'ajout du LiDAR `Unitree L2` ou le passage vers **Jetson AGX Orin (`64 Go`, `60 W`)** / **AGX Thor (`128 Go`, `130 W`)** (imposant alors une refonte du convertisseur `19 V`).