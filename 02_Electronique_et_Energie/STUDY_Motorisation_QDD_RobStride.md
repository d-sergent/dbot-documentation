---
type: study
title: Motorisation QDD (Quasi-Direct Drive) & Actionneurs RobStride
subsystem: Electronique_et_Energie
status: active
superseded_by: ./FINAL_CONSOLIDE_02_Electronique_et_Energie.md
updated: 2026-12-06
depends_on:
  - ./FINAL_CONSOLIDE_02_Electronique_et_Energie.md
---

# Étude : Motorisation QDD (Quasi-Direct Drive) & Actionneurs RobStride

Ce document détaille les justifications physiques du choix des moteurs QDD (Quasi-Direct Drive), les fiches techniques électriques et CAN de la gamme RobStride, ainsi que les contraintes thermiques et d'alimentation associées à la motorisation du D-Bot.

## 📑 Sommaire

- [**1. Pourquoi choisir les moteurs QDD (Quasi-Direct Drive)?**](#1-pourquoi-choisir-les-moteurs-qdd-quasi-direct-drive)
- [**2. Spécifications Moteurs RobStride (Gamme Complète)**](#2-spécifications-moteurs-robstride-gamme-complète)
  - [2.1 Analyse Comparative Électrique, Courant DC vs Phase & Intégration](#21-analyse-comparative-électrique-courant-dc-vs-phase--intégration)
- [**3. Communication, Connectique & Alimentation**](#3-communication-connectique--alimentation)

---

## 1. Pourquoi choisir les moteurs QDD (Quasi-Direct Drive)?

Les moteurs QDD tels que les **RobStride** de notre inventaire sont devenus le standard *de facto* pour la robotique agile (bipèdes, quadrupèdes) parce qu'ils réussissent là où les servos traditionnels échouent dans l'interaction avec le monde physique :

1. **La Réversibilité (Backdrivability)** : Grâce à une très faible réduction (autour de 9:1), le moteur offre peu de résistance s'il est poussé de l'extérieur. Lors d'un impact au sol, la mécanique cède souplement au lieu d'exploser les engrenages.
2. **Contrôle d'Impédance (Transparence)** : L'absence de frottement lourd permet de déduire la force externe en lisant le couple/courant sans installer de capteurs d'efforts externes sur les membres.
3. **Densité de Couple** : Architecture *Outrunner* à fort couple dans un encombrement axial réduit (ex. `RS-03` `60 N.m` pour `880 g` ; `RS-04` `120 N.m` pour `1 420 g`).
4. **Intégration « Tout-en-un »** : ESC intégré, doubles encodeurs gérant le jeu mécanique, sonde de température stator/carte interne sur bus CAN, et alimentation 48 V (`15-60 V`).

> [!WARNING]
> **Le point faible à maîtriser : La chauffe statique**
> Les RobStride n'ayant aucun frein passif, le maintien statique d'une posture fléchie consomme du courant continu et génère des pertes Joule. Une excellente dissipation thermique (interfaces en aluminium `7075-T6` usinées CNC) est cruciale.

---

## 2. Spécifications Moteurs RobStride (Gamme Complète)

Données techniques consolidées pour la gamme RobStride (acquis à `100 %` pour le D-Bot : `27 / 27` moteurs en stock).

| Modèle | Pic (N.m) | Nom. (N.m) | V.Nom/Max (RPM) | Poids (g) | Dim. (mm) | Ratio | Prix (USD) | Volt. (V) | Usage D-Bot |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **RS-05** | **5,5** | 1,6 | 100 / 480 | **191** | 46x46x44 | 7,75:1 | 120 USD | 48 V (`15-60 V`) | **Cou** (`2x`) |
| **RS-00** | **14,0** | 5,0 | 260 / 315 | **310** | 57x57x51 | 10:1 | 135 USD | 48 V (`24-60 V`) | **Poignet Pitch** (`2x`) |
| **RS-01** | **17,0** | 6,0 | 275 / 315 | **380** | 78,5x78,5x40 | 7,75:1 | 140 USD | 36 V (`24-48 V`) | *Exclu (limite 48 V)* |
| **RS-02** | **17,0** | 6,0 | 360 / 410 | **405** | 78,5x78,5x45,5 | 7,75:1 | 160 USD | 48 V (`24-60 V`) | **Épaule Yaw** (`2x`) |
| **RS-06** | **36,0** | 11,0 | — / 480 | **621** | 88x88x49 | 9:1 | 230 USD | 48 V (`15-60 V`) | **Taille Waist Yaw** (`1x`) |
| **RS-10P** | **42,0** | 14,0 | 50 / 125 | **460** | Ø 57 x 59,1 | 25:1 | ~210-240 USD | 48 V (`15-60 V`) | **Supination Avant-bras** (`2x`, Option B) |
| **RS-03** | **60,0** | 20,0 | 180 / 195 | **880** | 106x106x56 | 9:1 | 250 USD | 48 V (`15-60 V`) | **Épaule Roll, Coude Pitch, Hanche R/Y, Cheville** (`12x`) |
| **RS-04** | **120,0** | 40,0 | 167 / 200 | **1 420** | 120x120x56 | 9:1 | 280 USD | 48 V (`15-60 V`) | **Épaule Pitch, Hanche Pitch, Genou** (`6x`) |

### 2.1 Analyse Comparative Électrique, Courant DC vs Phase & Intégration

#### RS-01 vs RS-02 : Élimination du RS-01
* L'électronique du `RS-01` plafonne à **`48 V max`**, alors que le bus 48 V du D-Bot monte à **`54,6 V`** max (`39,0 - 54,6 V`, plafond d'usage `<= 53,2 V`, clamp transitoire `TVS 5KP58A` à `58 V`).
* **Verdict** : Le `RS-01` est définitivement exclu au profit des `RS-00 .. RS-10P` certifiés **`60 V max`** (défaut OVP déclenché à `60 V`).

#### Clarification Datasheet `RS-04` (`90 Apk` Phase vs Courant Bus DC & `XT30`)
> [!NOTE]
> **Données vérifiées dans [RS04User Manual260713.pdf](../Manuels/RS04User%20Manual260713.pdf) (p. 11, 14-15, 26-27, 32)** :
> * **Courant de phase vs Bus DC** : La limite **`90 Apk`** (`27 Apk` nominal) est le **courant de phase moteur** côté onduleur FOC. À couple pic (`120 N.m / 95 rpm`), la puissance tirée sur le bus `48 V` correspond à **`~31 A` DC pendant `<= 3 s`** (et **`~11 A` DC** au régime nominal `40 N.m`), validant le connecteur natif **`AMASS XT30`** (`XT30APW-M` / `XT30UW-F`) monté d'origine sur le moteur.
> * **Températures internes natives sur CAN** : Chaque moteur remonte nativement la température de sa thermistance stator (`motorTemp` registre `0x3006`, et trame retour Type 2) ainsi que la température de carte (`boardTemp` registre `0x3020`, défaut surchauffe à `145 deg C`). Il est donc inutile d'ajouter des thermistances externes sur l'ADC de la Spresense.

#### Analyse Thermique Statique (Maintien debout ~38,7 kg)
Pour maintenir le robot debout avec les genoux légèrement fléchis, chaque hanche et genou requiert environ **`20,6 N.m`** de couple de maintien permanent :
* **Avec `RS-03`** (`R = 0,39 Ohm`, `Kt = 2,36 N.m/A`) : `I_q = 8,73 A` -> pertes Joule `~29,7 W` par moteur (échauffement critique).
* **Avec `RS-04`** (`R = 0,16 Ohm`, `Kt = 2,10 N.m/A`) : `I_q = 9,81 A` (courant de phase Q-axis, soit seulement `~1,32 A` tirés sur le bus 48 V pour 4 moteurs à vitesse nulle hors pertes ESC) -> pertes Joule **`~15,4 W`** par moteur (**`-48 %` de chauffe**).
* **Action requise** : Valider en atelier la tenue thermique réelle des `RS-04` sur les brides CNC `7075-T6` par mesure thermocouple (`10 min` debout `< 55 deg C`).

#### Système de Verrouillage Statique (SVS) - Perspectives V2
L'ajout d'un verrouillage passif électromagnétique ou à cliquet sur les `RS-04` est reporté aux évolutions futures (V2) pour supprimer la dissipation statique au repos.

---

## 3. Communication, Connectique & Alimentation

Tous les actionneurs RobStride partagent l'architecture système suivante :
* **Bus de Données** : CAN 2.0B `1 Mbps` (ou CAN-FD `5 Mbps` sur variantes compatibles ; `6` bus gérés par `2x Teensy 4.1 + SK Pang Triple CAN`).
* **Tension d'Alimentation** : `48 V` DC nominal (`39,0 - 54,6 V` contrat batterie, charge plafond `<= 53,2 V` sans chopper ; `Wanptek 42-44 V` en atelier ; seuil OVP `60 V` protégé contre les transitoires par `TVS 5KP58A` + `2x 1000 uF / 80 V`).
* **Câblage** :
  * **Data** : Connecteurs JST-GH `1,25 mm` `4`-broches (`CAN_H`, `CAN_L`, `GND`, sans croisement).
  * **Power** : Connecteurs `AMASS XT30` sur `RS-04` (`14 AWG`), fils nus sans étain dans `WAGO 221` / mini-busbars pour les autres moteurs (`16 AWG` chevilles `0,8 m`, `18 AWG` ailleurs).
* **Règle d'Arbre Plein** : Tous les moteurs RobStride ont un arbre plein et un carter arrière fermé ; les faisceaux doivent systématiquement les contourner.
* **Double Encodeur** : Encodeur magnétique `14-bit` absolu sur le rotor et encodeur sur l'axe de sortie.
