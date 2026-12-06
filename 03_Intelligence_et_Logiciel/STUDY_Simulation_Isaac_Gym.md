---
type: study
title: Compatibilité IA, Simulation MuJoCo / MJX & Apprentissage RL (43 DOF)
subsystem: Intelligence_et_Logiciel
status: active
superseded_by: ""
updated: 2026-12-06
depends_on:
  - ./FINAL_CONSOLIDE_03_Intelligence_et_Logiciel.md
  - ../00_Architecture_Centrale/FINAL_CONSOLIDE_00_Architecture_Centrale.md
---

# 25 — Étude : Compatibilité IA, Simulation MuJoCo / MJX & RL (43 DOF)

> [!WARNING]
> **Migration Simulateur (`Isaac Gym` -> `MuJoCo / MJX` + `Isaac Lab`)** : NVIDIA a arrêté le développement d'**Isaac Gym** au profit d'**Isaac Lab** (basé sur Isaac Sim, exigeant un GPU NVIDIA RTX). Le poste d'ingénierie principal du projet étant un **MacBook Pro M1 Max (`64 Go`, Apple Silicon ARM64)**, **MuJoCo / MJX** est adopté comme simulateur de référence local (`robot.xml` + `robot.urdf`, couplé à **Pinocchio** et **LeRobot**), avec portabilité directe vers **Isaac Lab** pour un entraînement massif sur GPU RTX/Cloud.

Ce document analyse l'alignement de la **cinématique réelle acquise du D-Bot (`43 DOF` : `27` moteurs RobStride + `16` servomoteurs Feetech)** avec les standards Sim2Real de l'apprentissage par renforcement (RL) et du contrôle corps complet (*Whole-Body Control*).

---

## 📑 Sommaire

- [**1. Le Tronc (Waist / Torso) : Waist Yaw RS-06 Actif en V1**](#1-le-tronc-waist--torso--waist-yaw-rs-06-actif-en-v1)
  - [Rôle Stratégique du Waist Yaw en RL & Manipulation Mobile](#rôle-stratégique-du-waist-yaw-en-rl--manipulation-mobile)
  - [Compensation de l'Absence de Waist Pitch par la Tête 2 DOF](#compensation-de-labsence-de-waist-pitch-par-la-tête-2-dof)
- [**2. Le Haut du Corps : Bras à 6 DOF (2x 6 = 12 DOF)**](#2-le-haut-du-corps--bras-à-6-dof-2x-6--12-dof)
  - [2.1 Les Épaules (3 DOF) : Configuration Acquise](#21-les-épaules-3-dof--configuration-acquise)
  - [2.2 Le Coude, la Supination (RS-10P) & le Poignet](#22-le-coude-la-supination-rs-10p--le-poignet)
- [**3. L'Extrémité : Les Mains D-Hand Hybrid (16 DOF Feetech)**](#3-lextrémité--les-mains-d-hand-hybrid-16-dof-feetech)
  - [Stratégie Sim2Real : Mains Passives (27 DOF) vs Manipulation (43 DOF)](#stratégie-sim2real--mains-passives-27-dof-vs-manipulation-43-dof)
- [**4. La Tête et le Cou : Vision Active (2x RS-05)**](#4-la-tête-et-le-cou--vision-active-2x-rs-05)
- [**5. Bilan Cinématique Réel D-Bot (43 DOF) vs Standards RL**](#5-bilan-cinématique-réel-d-bot-43-dof-vs-standards-rl)

---

## 1. Le Tronc (Waist / Torso) : Waist Yaw RS-06 Actif en V1

### Rôle Stratégique du Waist Yaw en RL & Manipulation Mobile
Contrairement aux études préliminaires qui reportaient la rotation du bassin en V2, le **D-Bot V1 intègre et monte un actionneur `RobStride RS-06` (`36 N.m` pic, `11 N.m` nominal) sur roulement à rouleaux croisés `RB8016 UU`** pour le **Waist Yaw (lacet Z, `+/- 80 deg`)**.

| Articulation du Tronc | Statut Standard IA | Fonction | Présent sur D-Bot V1 Réel |
| :--- | :---: | :--- | :---: |
| **Waist Yaw (Rotation Z)** | 🟢 **Standard / Recommandé** | Dissocier l'orientation du buste/bras de la trajectoire des jambes | ✅ **Oui (`1x RS-06`, monté)** |
| **Waist Pitch (Flexion Y)** | 🟡 Optionnel | Se pencher en avant pour ramasser au sol | ❌ *(Reporté V2 / compensé par flexion genoux + cou)* |
| **Waist Roll (Torsion X)** | 🔴 Rare | Équilibre asymétrique extrême | ❌ |

L'ajout effectif du **`Waist Yaw RS-06`** aligne immédiatement le D-Bot V1 sur les plateformes humanoïdes *Whole-Body Control* (WBC) modernes : le robot peut marcher tout en orientant le buste et les deux bras vers une cible latérale sans effectuer de « pas chassés ».

### Compensation de l'Absence de Waist Pitch par la Tête 2 DOF
L'absence de *Waist Pitch* est compensée en locomotion et en perception par les **2 axes du cou (`2x RS-05` Pan + Tilt)** et par l'amplitude des **hanches (`RS-04` `120 N.m`)** et **genoux (`RS-04 + GT3 2.5:1` -> `300 N.m` effectifs)**, permettant d'abaisser le centre de masse sans surcharger le bas du dos.

---

## 2. Le Haut du Corps : Bras à 6 DOF (2x 6 = 12 DOF)

### 2.1 Les Épaules (3 DOF) : Configuration Acquise
Chaque bras possède une articulation sphérique complète à `3` axes concourants (`100 %` acquise en atelier) :

| Axe | Action | Moteur Réel D-Bot V1 | Couple Pic |
| :--- | :--- | :---: | :---: |
| **Shoulder Pitch (Y)** | Lever le bras frontalement | ✅ **`RS-04`** *(et non `RS-03`)* | **`120 N.m`** |
| **Shoulder Roll (X)** | Écarter le bras latéralement | ✅ **`RS-03`** | **`60 N.m`** |
| **Shoulder Yaw (Z)** | Rotation interne/externe de l'humérus | ✅ **`RS-02`** | **`17 N.m`** |

### 2.2 Le Coude, la Supination (RS-10P) & le Poignet
Chaque avant-bras intègre l'**Option B validée et acquise (`RS-10P` en supination)**, portant le bras à **`6 DOF`** complets (contre `5` dans l'ancienne étude) :

| Axe | Action | Moteur Réel D-Bot V1 | Couple Pic |
| :--- | :--- | :---: | :---: |
| **Elbow Pitch (Y)** | Flexion du coude | ✅ **`RS-03`** *(et non `RS-02`)* | **`60 N.m`** |
| **Forearm Supination (Z)** | Pronation / supination avant-bras | ✅ **`RS-10P`** *(25:1, Ø `57 x 59,1 mm`)* | **`42 N.m`** |
| **Wrist Pitch (Y)** | Flexion/extension du poignet | ✅ **`RS-00`** *(et non `RS-04`)* | **`14 N.m`** |

*(Les anciens repères erronés `5 DOF`, `Coude RS-02`, ou mention V4 fantaisiste d'un `Poignet Pitch RS-04` de `1,42 kg` sont définitivement purgés.)*

---

## 3. L'Extrémité : Les Mains D-Hand Hybrid (16 DOF Feetech)

### Stratégie Sim2Real : Mains Passives (27 DOF) vs Manipulation (43 DOF)
Les deux mains D-Hand Hybrid acquises embarquent **`16` servomoteurs Feetech (`10x STS3250` + `6x HL-3915`)** pilotés par `2x Seeed XIAO ESP32-S3 + 2x Waveshare 25514` (remplaçant les anciens `Dynamixel XC330 / U2D2`) et équipés de capteurs tactiles magnétiques 3 axes **`eFlesh MLX90393`**.

* **Politiques de Locomotion (`27 DOF` actifs)** : lors de l'entraînement RL de marche/équilibre sous `MuJoCo / MJX`, les doigts des mains sont figés en corps rigide passif (`~785 g` l'ensemble avant-bras/main selon `FINAL_CONSOLIDE_00`) afin d'éviter une explosion combinatoire de l'espace d'action (`27` axes RobStride suffisent au balancement dynamique des bras).
* **Politiques de Manipulation & Imitation (`43 DOF` actifs)** : pour les tâches bimanuelles et d'apprentissage par imitation (`LeRobot` : `ACT / Diffusion Policy`), les `16` axes Feetech + retours `eFlesh` sont activés dans le modèle complet `43 DOF`.

---

## 4. La Tête et le Cou : Vision Active (2x RS-05)

| Axe | Action | Moteur Réel D-Bot V1 | Couple Pic |
| :--- | :--- | :---: | :---: |
| **Head Pan (Yaw / Z)** | Rotation horizontale (`+/- 80 deg`) | ✅ **`RS-05`** | `5,5 N.m` |
| **Head Tilt (Pitch / Y)** | Inclinaison (`-20 / +30 deg`) + `2x LEX-SOLEN-04` | ✅ **`RS-05`** | `5,5 N.m` |

Couplée à la caméra **`OAK-D Pro FF`** et au **`ReSpeaker XVF-3800`** (`audio_gaze.py`), cette tête à `2 DOF` assure la vision active (*Active Vision*) pour suivre les obstacles proches du sol et verrouiller visuellement les cibles de manipulation.

---

## 5. Bilan Cinématique Réel D-Bot (43 DOF) vs Standards RL

Récapitulatif exact aligné sur [FINAL_CONSOLIDE_00_Architecture_Centrale.md](../00_Architecture_Centrale/FINAL_CONSOLIDE_00_Architecture_Centrale.md) (`~38,6 - 38,7 kg`, torse/bassin `Torse-123 v52/v54` = `16,34 kg` calibrés PA12-CF) :

| Région | DOF D-Bot V1 | Actionneurs Acquis (`100 %`) | Usage Simulation (`MuJoCo / MJX` & `Pinocchio`) |
| :--- | :---: | :--- | :--- |
| **Jambes (`2x 6`)** | **12** | `4x RS-04` (Hanche P, Genou `GT3 2.5:1`) + `8x RS-03` (Hanche R/Y, Chevilles Cardan) | Actifs en locomotion (`500 Hz` CAN) |
| **Torse (`Waist`)** | **1** | `1x RS-06` (**Waist Yaw** sur `RB8016 UU`) | Actif en locomotion & WBC (`500 Hz` CAN) |
| **Bras (`2x 6`)** | **12** | `2x (RS-04 + RS-03 + RS-02 + RS-03 + RS-10P + RS-00)` | Actifs (`250 Hz` CAN) |
| **Cou / Tête** | **2** | `2x RS-05` (Pan + Tilt + frein `2x LEX-SOLEN-04`) | Actifs (`100 Hz` CAN — Active Vision) |
| **Mains (`2x 8`)** | **16** | `10x Feetech STS3250` + `6x Feetech HL-3915` (`ESP32-S3 + Waveshare 25514`) | Passives pour marche (`27 DOF`) / Actives pour manip (`43 DOF`) |
| **TOTAL RÉEL** | **43 DOF** | **`27` RobStride (`22,43 kg`) + `16` Feetech (`43 / 43` en stock)** | **`robot.xml` (MuJoCo) + `robot.urdf` (Pinocchio / Isaac Lab)** |
