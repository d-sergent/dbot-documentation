---
type: spec
title: Bilan des Tensions et Rails de Puissance (D-Bot V1.x)
subsystem: Electronique_et_Energie
status: active
superseded_by: ""
updated: 2026-12-06
depends_on:
  - ../FINAL_CONSOLIDE_02_Electronique_et_Energie.md
  - ../Power_Distribution/FINAL_Distribution_Arbre.md
---

# FINAL - Bilan des Tensions et Rails de Puissance

L'architecture électrique du D-Bot V1.x repose sur un bus source **`48 V` (`39,0 - 54,6 V`)** distribué en deux branches isolées (Branche A `Always-On` amont E-Stop et Branche B `Puissance` aval contacteur DC) et cinq niveaux de tension secondaire régulés.

## 📑 Sommaire

- [**1. Inventaire des Rails de Tension**](#1-inventaire-des-rails-de-tension)
- [**2. Détails par Rail**](#2-détails-par-rail)
  - [Rail 48 V Puissance Moteurs (Branche B)](#rail-48-v-puissance-moteurs-branche-b)
  - [Rail 19 V IA : Calculateur Jetson (Branche A)](#rail-19-v-ia--calculateur-jetson-branche-a)
  - [Rail 12 V Logique : Bus, Shields & Sécurité (Branche A)](#rail-12-v-logique--bus-shields--sécurité-branche-a)
  - [Rail 12 V Puissance Mains : 2x DROK 25 A (Branche B)](#rail-12-v-puissance-mains--2x-drok-25-a-branche-b)
  - [Rail 5 V : Logique Always-On (Branche A)](#rail-5-v--logique-always-on-branche-a)
  - [Rail 3,3 V : Capteurs Torse, Pieds & Mains](#rail-33-v--capteurs-torse-pieds--mains)

---

## 1. Inventaire des Rails de Tension

> **Contrat d'interface Source 48 V (choix technologique batterie différé ~1 an)** : fenêtre stricte **`39,0 V` à `54,6 V`** (`46,8 V` nom.), **BMS `>= 50 A` continu / `>= 100 A` pic**, connecteur `XT90-S`, clampage régénératif **`57 - 58 V`** obligatoire (protège `RS-04` et `DROK` limités à `60 V`). En atelier : `Wanptek DPS605U` (`60 V / 5 A`) ou station `MeanWell LRS-600-48` (`48 V / 12,5 A`) + chopper `57-58 V`.

| Rail | Branche | Composants Principaux | Tension | Intensité Max | Source DC-DC (`V_in >= 60-75 VDC`) |
| :--- | :---: | :--- | :---: | :---: | :--- |
| **48 V Puissance** | **B** *(aval Contacteur)* | **`27x` Moteurs RobStride** (`6` jambes G + `6` jambes D + `1` Waist `RS-06` + `12` bras + `2` cou) | `39,0 - 54,6 V` (`58 V` clamp) | `80 A` fusible tronc (`BMS >= 50 / 100 A`) | Source directe via Contacteur DC `100-135 A` + Précharge |
| **19 V / 12 V IA** | **A** *(Always-On)* | Jetson Orin Nano Super (`25 W` Super Mode + USB `OAK-D` / `ReSpeaker`) | `9 - 20 V` (`19 V` ou `12 V`) | `5 A` (`95 W` ; `~35 W` réel) | **À commander (`>= 67-75 V`)** : `Mean Well DDR-60L-12` (`18-75 V`) dédié ou buck `19 V 5 A` (`>= 67-75 V`) |
| **12 V Logique** | **A** *(Always-On)* | Hub USB alimenté, `2x` Shields `SK Pang Teensy`, Bobine Contacteur DC, `2x LEX-SOLEN-04` *(opt./gelé)* | `12,0 V` | `5 - 10 A` (`60 - 120 W`) | **`Mean Well DDR-120C-12`** (`33,6-67,2 V`) ou **`DDR-60L-12`** (`18-75 V`) |
| **12 V Puissance Mains** | **B** *(aval Contacteur)* | **`16x` Servomoteurs Feetech** (`10x STS3250` + `6x HL-3915`) des `2` mains D-Hand | `12,0 V` | `2x 25 A` (`17 A` nom / `24 A` grip, `2x PTC 15 A`) | **`2x DROK 481225L 48V->12V 25 A IP67`** (`30-60 VDC`, **✅ Reçus**, 1/bras) |
| **5 V Always-On** | **A** *(Always-On)* | Sony Spresense `CXD5602PWBEXT1`, `BMI270` (`0x68`) | `5,0 V` | `3 - 6 A` (`15 - 30 W`) | **`Mean Well DDR-30L-5`** (`18-75 V -> 5 V 6 A`) ou **`DDR-15L-5`** (`3 A`) |

*(Vérification fusible **Branche A Always-On** : `95 W` (`19 V`) + `120 W` (`12 V` Log.) + `25 W` (`5 V`) = `240 W` max théoriques -> `I_48V = 240 / (39,0 * 0,90) = 6,84 A` au seuil bas -> **fusible `10 A` obligatoire** en remplacement de l'ancien `5 A`.)*

---

## 2. Détails par Rail

### Rail 48 V Puissance Moteurs (Branche B)
* **Charge** : `27` actionneurs RobStride (`2x RS-05`, `6x RS-04`, `12x RS-03`, `1x RS-06`, `2x RS-02`, `2x RS-10P`, `2x RS-00`, `100 %` acquis) + alimentation des `2x DROK 25 A` via les troncs de bras (`30 A`).
* **Protection** : Fusible ANL `80 A`, contacteur DC `100-135 A` (`TE/Kilovac LEV100` / `EVC135`) piloté par `E-Stop NC` et `Spresense D13`, précharge `D10` (`22-47 Ohm 25 W`), chopper régénératif **`57 - 58 V`** (indispensable face au seuil OVP `60 V` des `RS-04`).

### Rail 19 V IA : Calculateur Jetson (Branche A)
* **Composant** : NVIDIA Jetson Orin Nano Super (`8 Go`, `25 W` en mode `67 TOPS`, `~31-35 W` système complet avec `OAK-D Pro` `~4,5 W` et `ReSpeaker XVF-3800` `~1,5 W`).
* **Alimentation** : Dérivée **en amont** du contacteur puissance pour rester allumée en cas d'E-Stop ou d'arrêt Watchdog (préservation des logs/SSH). La carte accepte nativement **`9 - 20 VDC`**.
* **Commande requise** : Suite à l'audit stock du `06/12/2026`, aucun buck `19 V` n'est présent en atelier (`DROK 481225L` + `TOBSUN 12 V 10 A` identifiés) : commander un convertisseur industriel certifié **`V_in_max >= 67 - 75 VDC`** dédié à la Jetson (soit `48 -> 19 V 5 A >= 67-75 V`, soit un **`Mean Well DDR-60L-12`** `18 - 75 VDC -> 12 V / 5 A`, séparé du `12 V Logique`).

### Rail 12 V Logique : Bus, Shields & Sécurité (Branche A)
* **Usage** : Hub USB 3.0 alimenté (`>= 3-5 A @ 5 V`), `2x Shields SK Pang Triple CAN FD` (qui régulent le `5 V` des `Teensy 4.1`), **bobine `12 V` du contacteur DC** (`~0,28 - 0,46 A` via `E-Stop NC` et `D13`), et `2x` solénoïdes `LEX-SOLEN-04` (**optionnel / gelé** — `2x` en stock atelier ; `1,2 A` / `14,4 W` réservés sur la provision `2 A` uniquement si retenus après arbitrage, sinon libérés).
* **Source** : **`Mean Well DDR-120C-12`** (`33,6 - 67,2 VDC -> 12 V / 10 A`) ou **`DDR-60L-12`** (`18 - 75 VDC -> 12 V / 5 A`). Isolé des transitoires de puissance des mains. *(Note stock atelier : le module `TOBSUN THJ364812C120Z` `30-60 VDC -> 12 V 10 A` acheté par erreur sur l'ancienne spécification non isolée reste réservé aux essais sur banc d'atelier, hors Branche A embarquée.)*

### Rail 12 V Puissance Mains : 2x DROK 25 A (Branche B)
* **Usage** : **`16x` servomoteurs Feetech** (`10x STS3250` + `6x HL-3915`) des deux mains D-Hand Hybrid (`17,0 A` nominal, **`24,0 A` en grip soutenu**, jusqu'à `51 A` en blocage sans bridage firmware).
* **Source** : **`2x DROK 48V->12V 25 A IP67` (`30 - 60 VDC`, `✅ Reçus`)**, implantés à raison de **1 convertisseur par avant-bras** sur le tronc `48 V` du bras correspondant et protégés chacun par un fusible réarmable **`PTC 15 A`**. *(Les références obsolètes à `Dynamixel`, `U2D2` et à un buck central unique `20 A` sont supprimées.)*

### Rail 5 V : Logique Always-On (Branche A)
* **Usage** : Sony Spresense (`CXD5602PWBEXT1`, `~1,0 A` typ.), IMU `BMI270` (`0x68`).
* **Source** : **`Mean Well DDR-30L-5`** (`18 - 75 VDC -> 5 V / 6 A`) ou **`DDR-15L-5`** (`18 - 75 VDC -> 5 V / 3 A`). *(Avertissement : la référence `DDR-15G-5` plafonne à `36 VDC` et est formellement interdite sur bus `48 V`.)*

### Rail 3,3 V : Capteurs Torse, Pieds & Mains
* **Torse (Spresense `JP1 = 3,3 V`)** :
  * **IMU `BMI270` (`0x68`)** alimenté en `3,3 V` sur le bus I2C Qwiic depuis la Spresense (`Adafruit 4209`).
* **Pieds Tactiles (`eFlesh`)** :
  * **`2x Seeed Studio XIAO ESP32-S3`** (`1` issu du stock pack 3pcs + `1` à commander) + **`2x TCA9548A`** dans les bas de tibias, alimentés par le `5 V` du Hub USB et fournissant le `3,3 V` aux **`8x PCBs WowRobo eFlesh`** (`40x MLX90393` + `40x S-08-03-N`, **✅ Achetés**, facture `31/05/2026`). *Remplace définitivement `8x FSR 402 + 2x ADS1115`.*
* **Mains Tactiles (`eFlesh`)** :
  * **`Seeed Studio XIAO ESP32-S3` (`✅ Acheté`) + `Waveshare 25514`** (`1` paire par main), alimentés via le `5 V` du Hub USB et fournissant le `3,3 V` local aux magnétomètres **`MLX90393`** ainsi que le bus série TTL half-duplex vers les `16x Feetech`.
