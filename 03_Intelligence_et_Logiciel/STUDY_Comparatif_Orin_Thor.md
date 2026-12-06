---
type: study
title: Comparatif Matériel Jetson Orin Nano vs AGX Orin vs AGX Thor
subsystem: Intelligence_et_Logiciel
status: active
superseded_by: ""
updated: 2026-12-06
depends_on:
  - ./FINAL_CONSOLIDE_03_Intelligence_et_Logiciel.md
---

# Étude Matérielle : Orin vs Thor (Horizon 2026-2027)

> [!WARNING]
> **Document comparatif prospectif.** Le calculateur installé sur le D-Bot V1 est la **NVIDIA Jetson Orin Nano Super `8 Go` (`67 TOPS` au profil `25 W` Super Mode)**, et non les modules `AGX Orin` ou `AGX Thor` étudiés pour les évolutions futures.

## 📑 Sommaire

- [**1. Comparatif des Générations (avec Précisions d'Unités)**](#1-comparatif-des-générations-avec-précisions-dunités)
- [**2. Analyse Stratégique & Impact Alimentation 19 V**](#2-analyse-stratégique--impact-alimentation-19-v)
  - [Option A : Jetson Orin Nano Super (8 Go) — Actuelle V1](#option-a--jetson-orin-nano-super-8-go--actuelle-v1)
  - [Option B : Évolution V2/V3 (AGX Orin 64 Go ou AGX Thor 128 Go)](#option-b--évolution-v2v3-agx-orin-64-go-ou-agx-thor-128-go)

---

## 1. Comparatif des Générations (avec Précisions d'Unités)

| Caractéristique | Jetson Orin Nano Super (`8 Go`, V1) | Jetson AGX Orin (`64 Go`) | Jetson AGX Thor (`128 Go`) | Remarque / Précision |
| :--- | :---: | :---: | :---: | :--- |
| **Architecture GPU** | Ampere | Ampere | **Blackwell** | +1 génération sur Thor |
| **Puissance IA** | `67 TOPS` (INT8) | `275 TOPS` (**INT8**) | `2070 TFLOPS` (**FP4 sparse**) | Gain réel `Thor / AGX Orin` à précision équivalente (`INT8/FP8`) : **`~3,5x à 4x`** (pas `7,5x`) |
| **RAM Unifiée** | `8 Go` LPDDR5 | `64 Go` LPDDR5 | `128 Go` LPDDR5X | `~7,5 Go` exploitables en V1 |
| **Bande Passante** | `102 Go/s` | `204 Go/s` | **`273 Go/s`** | `+34 %` (`AGX Orin -> Thor`) |
| **Enveloppe TDP** | **`25 W`** (`67 TOPS`) / `15 W` (`~40 TOPS`) | `15 W - 60 W` | **`40 W - 130 W`** | `+116 %` pointe (`60 W -> 130 W`) |

---

## 2. Analyse Stratégique & Impact Alimentation 19 V

### Option A : Jetson Orin Nano Super (8 Go) — Actuelle V1
* **Avantages** : légère, intégrable dans le torse et largement couverte par le rail `19 V / 5 A (95 W)` (`~31 - 35 W` système avec `OAK-D Pro` et `ReSpeaker XVF-3800`, soit `~37 %` de charge du buck).
* **Contraintes maîtrisées** : la limite à `8 Go` unifiés impose le mode headless (`multi-user.target`), zéro Docker en prod, `Faster-Whisper int8` et `OLLAMA_KEEP_ALIVE=0` pour rester `< 5,5 Go`. Le profil thermique `25 W` dans le caisson PA12-CF fermé reste à valider en atelier (`tegrastats` sur `20 min`).

### Option B : Évolution V2/V3 (AGX Orin 64 Go ou AGX Thor 128 Go)
* **Avantage** : exécution locale de modèles VLA (*Vision-Language-Action*) et de politiques RL complexes sans dépendance cloud.
* **Impact critique sur le Module 02 (Alimentation & Thermique)** :
  * À **`130 W`** en pointe sur `AGX Thor` (plus périphériques USB/LiDAR), le convertisseur actuel `48 V -> 19 V / 5 A (95 W)` serait **surchargé de `+36,8 %`** et devra être remplacé par un buck `>= 180 - 240 W`, accompagné d'une refonte du volume mécanique et du refroidissement actif du torse.
