---
type: spec
title: Bilan des Tensions et Rails de Puissance (D-Bot V1.x)
subsystem: Electronique_et_Energie
status: active
superseded_by: ""
updated: 2026-12-22
depends_on:
  - ./FINAL_CONSOLIDE_02_Electronique_et_Energie.md
  - ./Power_Distribution/FINAL_Distribution_Arbre.md
  - ./STUDY_Implantation_Electrique_Globale_et_Arbitrages_Torse_Bassin_Membres.md
  - ./Power_Distribution/STUDY_Dimensionnement_Batteries_Paniers_et_Mini_Onduleur_Logique.md
  - ../01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Implantation_Interne_et_Ventilation_Torse_D-Bot.md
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

> **Contrat d'interface Source 48 V (topologie `2x 6S` série = `12S` + Mini-Onduleur Logique validés `21/12/2026`)** : topologie privilégiée **`2x 6S` en série (`= 12S`, `36,0 - 50,4 V`, `+9,6 V` de marge sous `60 V` même à `100 %`)**, contrat général **`39,0 - 54,6 V`** avec plafond d'usage `<= 53,2 V` si `13S`/`6S HV`, **BMS `>= 50 A` continu / `>= 100 A` pic**, `XT90-S`. **`Chopper 57-58 V`, `2x RX24 100W` et `MeanWell LRS-600-48` supprimés** (`~190-220 EUR` réalloués aux batteries) ; en atelier Phases 1-3 : **`Wanptek DPS605U` réglée à `42 - 44 V`** + **`Module_TVS_Condos_Bus48V` (`TVS 5KP58A + 2x 1000 uF / 80 V`)** + garde-fou Spresense `A0 > 53,8 V`. Maintien cerveau pendant échange batteries assuré par **Mini-Onduleur Logique `21 - 25,5 V`** via **OU `MBR20100CT`** sur l'entrée `18 - 72 VDC` des `3x Mean Well RSD-L` (voir [étude dédiée](./Power_Distribution/STUDY_Dimensionnement_Batteries_Paniers_et_Mini_Onduleur_Logique.md)).

| Rail | Branche | Composants Principaux | Tension | Intensité Max | Source DC-DC (`V_in >= 60-75 VDC`) |
| :--- | :---: | :--- | :---: | :---: | :--- |
| **48 V Puissance** | **B** *(aval Contacteur)* | **`27x` Moteurs RobStride** (`6` jambes G + `6` jambes D + `1` Waist `RS-06` + `12` bras + `2` cou) | `36,0 - 50,4 V` (`12S`, `58 V` clamp) | `80 A` fusible tronc (`BMS >= 50 / 100 A`) | Source `2x 6S` série via Contacteur DC `100-135 A` + Précharge |
| **Mini-Onduleur Logique** | **A** *(Warm-Swap `0 ms`)* | Maintien Jetson + Spresense + Hub USB + `2x Teensy` (~`20-30 W`, `45-55 min`) | `18,6 - 25,2 V` (`6S LFP` interdit `< 18 V`) | `~1,0 - 1,3 A` (fus. `5 A`) | **`6S1P Li-Ion 14500` sur-mesure** (`~135-160 g`, `62x36x68` / `95x26x68 mm`) via OU `MBR20100CT` |
| **19 V / 12 V IA** | **A** *(Always-On)* | Jetson Orin Nano Super (`25 W` Super Mode + USB `OAK-D` / `ReSpeaker`) | `9 - 20 V` (`12 V` retenu) | `5 A` (`60 W` ; `~35 W` réel) | **✅ Commandé (`17/12/2026`, Conrad.fr)** : **`Mean Well RSD-60L-12`** (`128 x 60 x 25 mm`) dédié |
| **12 V Logique** | **A** *(Always-On)* | `2x` Shields `SK Pang Teensy`, Bobine Contacteur DC, `2x Sunon 5015` (PWM `D4184`), `2x LEX-SOLEN-04` *(opt./gelé)* | `12,0 V` | `5 A` (`60 W`) | **✅ Commandé (`17/12/2026`, Conrad.fr)** : **`Mean Well RSD-60L-12`** (`18-72 V -> 12 V 5 A`) |
| **12 V Puissance Mains** | **B** *(aval Contacteur)* | **`16x` Servomoteurs Feetech** (`10x STS3250` + `6x HL-3915`) des `2` mains D-Hand | `12,0 V` | `2x 25 A` (`17 A` nom / `24 A` grip, `2x PTC 15 A`) | **`2x DROK 481225L 48V->12V 25 A IP67`** (`30-60 VDC`, **✅ Reçus**, 1/bras) |
| **5 V Always-On** | **A** *(Always-On)* | Sony Spresense `CXD5602PWBEXT1`, `BMI270` (`0x68`), **`1x Waveshare USB-HUB-7U`** (`✅ Commandé`) | `5,0 V` | `6 A` (`30 W`) | **✅ Commandé (`17/12/2026`, Conrad.fr)** : **`Mean Well RSD-30L-5`** (`18-72 V -> 5 V 6 A`) |

*(Vérification fusible **Branche A Always-On** : `60 W` (`12 V IA`) + `60 W` (`12 V Log.`) + `30 W` (`5 V`) = `150 W` max théoriques -> `I_48V = 150 / (39,0 * 0,90) = 4,27 A` au seuil bas -> **fusible `10 A`** largement dimensionné.)*

---

## 2. Détails par Rail

### Rail 48 V Puissance Moteurs (Branche B)
* **Charge** : `27` actionneurs RobStride (`2x RS-05`, `6x RS-04`, `12x RS-03`, `1x RS-06`, `2x RS-02`, `2x RS-10P`, `2x RS-00`, `100 %` acquis) + alimentation des `2x DROK 25 A` via les troncs de bras (`30 A`).
* **Protection** : Fusible **`MIDI (BF1) 58V 80 A`**, contacteur DC `100 A` (`TE/Kilovac LEV100A4ANG`) piloté par `E-Stop NC` et `Spresense D13` (`D4184_Contacteur_D13`), précharge `D10` (`RX24 25W` + SSR `100 V 5 A`), et **`Module_TVS_Condos_Bus48V` (`TVS 5KP58A + 2x 1000 uF / 80 V`)** sur `Busbar_150A_Neg` (**sans chopper** : `Wanptek 42-44 V` en atelier, batterie `<= 53,2 V` en dynamique).

### Rail 19 V IA : Calculateur Jetson (Branche A)
* **Composant** : NVIDIA Jetson Orin Nano Super (`8 Go`, `25 W` en mode `67 TOPS`, `~31-35 W` système complet avec `OAK-D Pro` `~4,5 W` et `ReSpeaker XVF-3800` `~1,5 W`).
* **Alimentation** : Dérivée **en amont** du contacteur puissance pour rester allumée en cas d'E-Stop ou d'arrêt Watchdog (préservation des logs/SSH). La carte accepte nativement **`9 - 20 VDC`**.
* **Approvisionnement** : **`Mean Well RSD-60L-12`** (`18 - 72 VDC -> 12 V / 5 A`, châssis plat `128 x 60 x 25 mm`, Conrad `1761280-62`, **✅ Commandé `17/12/2026`**) dédié à la Jetson (séparé du `12 V Logique`).

### Rail 12 V Logique : Bus, Shields, Ventilation & Sécurité (Branche A)
* **Usage** : `2x Shields SK Pang Triple CAN FD` (qui régulent le `5 V` des `Teensy 4.1`), **bobine `12 V` du contacteur DC** (`~0,28 - 0,46 A` via `E-Stop NC` et `D13`), **`2x Sunon MF50151VX-B00U-A99` bas frontal** (`~0,34 A` en PWM via `1x D4184`, **✅ Commandés `17/12/2026`**), et `2x` solénoïdes `LEX-SOLEN-04` (**optionnel / gelé**).
* **Source** : **`Mean Well RSD-60L-12`** (`18 - 72 VDC -> 12 V / 5 A`, châssis plat `25 mm`, Conrad `1761280-62`, **✅ Commandé `17/12/2026`** — remplace les formats Rail DIN `DDR-120C-12`/`DDR-60L-12`). *(Note stock atelier : le module `TOBSUN THJ364812C120Z` `30-60 VDC -> 12 V 10 A` acheté par erreur sur l'ancienne spécification non isolée reste réservé aux essais sur banc d'atelier, hors Branche A embarquée.)*

### Rail 12 V Puissance Mains : 2x DROK 25 A (Branche B)
* **Usage** : **`16x` servomoteurs Feetech** (`10x STS3250` + `6x HL-3915`) des deux mains D-Hand Hybrid (`17,0 A` nominal, **`24,0 A` en grip soutenu**, jusqu'à `51 A` en blocage sans bridage firmware).
* **Source** : **`2x DROK 48V->12V 25 A IP67` (`30 - 60 VDC`, `✅ Reçus`)**, implantés à raison de **1 convertisseur en bas de chaque humérus** (sur semelle Alu `6061-T6` ou aération coque, juste au-dessus du coude `RS-03`) sur le tronc `48 V` du bras correspondant, protégés chacun par un fusible réarmable **`PTC 15 A`**, et reliés à l'avant-bras en **`14 AWG` silicone souple (`<= 30 cm`, `Delta_V = 0,060 V` @ `12 A`)**. Voir [STUDY_Implantation_Electrique_Globale_et_Arbitrages_Torse_Bassin_Membres.md](./STUDY_Implantation_Electrique_Globale_et_Arbitrages_Torse_Bassin_Membres.md) §3.5. *(Les références obsolètes à `Dynamixel`, `U2D2` et à un buck central unique `20 A` sont supprimées.)*

### Rail 5 V : Logique Always-On & Hub USB 5 V (Branche A)
* **Usage** : Sony Spresense (`CXD5602PWBEXT1`, `~1,0 A` typ.), IMU `BMI270` (`0x68`), et **`1x Waveshare USB-HUB-7U`** (**✅ Commandé `17/12/2026`** — `7` ports USB 2.0 avec anti-backpowering intégré alimentant `2x Teensy` via `ADuM3160`, Spresense et `4x XIAO ESP32-S3`).
* **Source** : **`Mean Well RSD-30L-5`** (`18 - 72 VDC -> 5 V / 6 A`, châssis plat `113 x 60 x 25 mm`, Conrad `1761275-62`, **✅ Commandé `17/12/2026`**). *(Avertissement : les versions suffixe `G` `9 - 36 VDC` comme `DDR-15G-5` ou `RSD-30G-5` sont formellement interdites sur bus `48 V`.)*

### Rail 3,3 V : Capteurs Torse, Pieds & Mains
* **Torse (Spresense `JP1 = 3,3 V`)** :
  * **IMU `BMI270` (`0x68`)** alimenté en `3,3 V` sur le bus I2C Qwiic depuis la Spresense (`Adafruit 4209`).
* **Pieds Tactiles (`eFlesh`)** :
  * **`2x Seeed Studio XIAO ESP32-S3`** (`1` issu du stock pack 3pcs + `1` à commander) + **`2x TCA9548A`** dans les bas de tibias, alimentés par le `5 V` du Hub USB et fournissant le `3,3 V` aux **`8x PCBs WowRobo eFlesh`** (`40x MLX90393` + `40x S-08-03-N`, **✅ Achetés**, facture `31/05/2026`). *Remplace définitivement `8x FSR 402 + 2x ADS1115`.*
* **Mains Tactiles (`eFlesh`)** :
  * **`Seeed Studio XIAO ESP32-S3` (`✅ Acheté`) + `Waveshare 25514`** (`1` paire par main), alimentés via le `5 V` du Hub USB et fournissant le `3,3 V` local aux magnétomètres **`MLX90393`** ainsi que le bus série TTL half-duplex vers les `16x Feetech`.
