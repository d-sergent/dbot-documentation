---
type: spec
title: Spécifications Finales — 02 Électronique et Énergie (D-Bot V1.x)
subsystem: Electronique_et_Energie
status: active
superseded_by: ""
updated: 2026-12-22
depends_on:
  - ./FINAL_Bilan_Tensions.md
  - ./Bus_de_Donnees/FINAL_CAN_Bus_Topology.md
  - ./Power_Distribution/FINAL_Distribution_Arbre.md
  - ./Schemas_Cablage/FINAL_Solenoids_Wiring.md
  - ./STUDY_Watchdog_Robot.md
  - ./STUDY_Implantation_Electrique_Globale_et_Arbitrages_Torse_Bassin_Membres.md
  - ./Power_Distribution/STUDY_Dimensionnement_Batteries_Paniers_et_Mini_Onduleur_Logique.md
  - ../01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Implantation_Interne_et_Ventilation_Torse_D-Bot.md
---

# 🦾 Spécifications Finales – 02 Électronique et Énergie (D-Bot V1.x)

> **Version du document :** V1.2 – 6 décembre 2026  
> **Portée :** Toutes les pièces, sous-systèmes d'alimentation, de distribution, de sécurité 48 V, de conversion, de communication et de capteurs associés au module 02 Électronique & Énergie du robot humanoïde D-Bot (~38,7 kg).  
> **Sources principales :** `FINAL_Bilan_Tensions.md`, `Bus_de_Donnees/FINAL_CAN_Bus_Topology.md`, `Power_Distribution/FINAL_Distribution_Arbre.md`, `Schemas_Cablage/FINAL_Solenoids_Wiring.md`, `STUDY_Watchdog_Robot.md`, `AUDIT_ETUDE_02_Electronique_et_Energie.md`, manuels `Manuels/RS0x*`, `Manuels/CANFD/`, `Manuels/Discharge Module User Manual V1.0.pdf`, `Manuels/Power supply board instructionsV1.3_20251226.pdf`.  
> **Conformité :** Toutes les valeurs proviennent d'une source datée, d'une datasheet constructeur ou d'un résultat vérifié. Les 6 points bloquants identifiés dans l'audit du 22 novembre 2026 sont désormais levés (`25/11/2026` et `06/12/2026`).

---

## 📑 Sommaire

- [**1. Vue d'Ensemble (Version Actuelle)**](#1-vue-densemble-version-actuelle)
- [**2. Spécifications Matérielles Validées**](#2-spécifications-matérielles-validées)
  - [2.1 Budget de Bande Passante CAN et Affectation des 27 Moteurs](#21-budget-de-bande-passante-can-et-affectation-des-27-moteurs)
  - [2.2 Architecture de Sécurité 48 V, Coupure Puissance, Précharge & Freinage Régénératif](#22-architecture-de-sécurité-48-v-coupure-puissance-précharge--freinage-régénératif)
  - [2.3 Surveillance V_bat, Capteurs Plantaires eFlesh (8x WowRobo) & Isolation USB Teensy (2x ADuM3160)](#23-surveillance-v_bat-capteurs-plantaires-eflesh-8x-wowrobo--isolation-usb-teensy-2x-adum3160)
- [**3. Nomenclature (BOM Locale)**](#3-nomenclature-bom-locale)
- [**4. État de la Conception (CAD & Simulation)**](#4-état-de-la-conception-cad--simulation)
- [**5. Instructions de Montage Critiques**](#5-instructions-de-montage-critiques)
  - [5.1 Câblage du Système Réflexe (Spresense -> Teensy)](#51-câblage-du-système-réflexe-spresense---teensy)
  - [5.2 Tableau de Montage Général](#52-tableau-de-montage-général)
- [**6. Backlog Technique & Questions en Suspens**](#6-backlog-technique--questions-en-suspens)
- [**7. Roadmap & Itérations Futures (Optionnel)**](#7-roadmap--itérations-futures-optionnel)

---

## 1. Vue d'Ensemble (Version Actuelle)

L'architecture électrique du D-Bot V1.x repose sur :

* **Contrat d'interface Source 48 V (choix technologique batterie différé ~1 an — topologie `2x 6S` série = `12S` + Mini-Onduleur Logique validés `21/12/2026`)** : Le choix définitif des packs embarqués (Semi-Solide `5C-10C` `960-1 150 Wh` ou FR `21700` Molicel `P50B`/`P60B` `864-1 037 Wh`, veille ASSB V2) est reporté à la fin de l'assemblage mécanique (~6-12 mois), avec un **budget renforcé de `+190 à +220 EUR`** grâce à la suppression de `MeanWell LRS-600-48` et du `Chopper 57-58 V + 2x RX24 100W`. **Topologie retenue** : abandon du *Hot-Swap* puissance parallèle au profit de **`2x 6S` en série (`= 12S`, `36,0 - 50,4 V`, `+9,6 V` de marge sous `60 V` compatible Sans Chopper même à `100 %`)**, respectant le contrat strict (`39,0 - 54,6 V` abs., plafond `<= 53,2 V` si `13S`/`6S HV`, **BMS `>= 50 A` continu / `>= 100 A` pic**, `XT90-S` / `Anderson SB50`, cavités réelles **`2x 128,83 x 76,54 x 105,00 mm`** = `1,035 L`/u, gabarit pack rigide **`126 x 74 x 103 mm`** = `0,96 L`/u). Voir [STUDY_Dimensionnement_Batteries_Paniers_et_Mini_Onduleur_Logique.md](./Power_Distribution/STUDY_Dimensionnement_Batteries_Paniers_et_Mini_Onduleur_Logique.md). En atelier (Phases 1-3 : Torse, Cou, Bras), la **`Wanptek DPS605U` (`60 V / 5 A`, achetée)** réglée à **`42 - 44 V`** assure `+16 à +18 V` de marge avant `60 V` (la `LRS-600-48` est supprimée).
* **Distribution 48 V en Arbre à deux branches isolées** :
  * **Branche A — `48 V Logique Always-On` + Mini-Onduleur Logique (*Warm-Swap* `0 ms`)** : dérivée **en amont** du contacteur DC et de l'E-Stop via un **OU à diodes `MBR20100CT` (`20 A / 100 V`)** couplant le bus principal `12S` et un **Mini-Onduleur Logique Choix A `6S1P Li-Ion 14500` sur-mesure (`1,0-1,2 Ah`, `~135-160 g`, CAO `62x36x68 mm` en `2x3` ou `95x26x68 mm` en `1x6`, `22,2-25,2 V`, fusible `5 A`)**, suivi **en aval du OU** par l'interrupteur général **`APEM 631H 15 A`** (coupure 100 % le soir) et le **fusible `MINI 58V 10 A`** (`16-18 AWG`). Maintient la Jetson Orin Nano, la Spresense, le Hub USB et les `Teensy` sous tension pendant un E-Stop, un freeze ou un changement des `2` packs principaux (bascule `0 ms` sur l'entrée `18-72 VDC` des `3x RSD-L`).
  * **Branche B — `48 V Puissance Moteurs`** : protégée par **fusible principal `MIDI (BF1) 58V 80 A`** (`Littelfuse 04980900ZXT`), commutée par un **contacteur DC hermétique `100-135 A`** (`TE/Kilovac LEV100A4ANG` ou `TE AMP+ EVC135`) avec **circuit de précharge** (`D10`, `RX24 25W` + SSR `100 V 5 A`), alimentant un busbar central double cuivre `150 A` (`✅ Acheté`, coiffé de **`Module_TVS_Condos_Bus48V` : `TVS 5KP58A + 2x 1000 uF / 80 V`**, **zéro chopper / zéro `RX24 100W`**) puis **six zones moteur** (Jambes G/D via `2x MIDI 58V 50 A` standards en Bassin sur `F19`, Bras G/D, Taille Waist `RS-06`, Cou `2x RS-05`).
* **Conversion DC-DC haute tenue (`V_in >= 67-75 VDC`, format plat `1U = 25 mm` `Mean Well RSD-L`, ✅ Commandés `17/12/2026` chez Conrad.fr)** : `Mean Well RSD-30L-5` (`1761275-62`, `18-72 V -> 5 V / 6 A` Always-On, `113 x 60 x 25 mm`), **`2x Mean Well RSD-60L-12`** (`1761280-62`, `18-72 V -> 12 V / 5 A`, `128 x 60 x 25 mm` : `1` dédié Jetson `9-20 VDC` en Bassin + `1` dédié `12 V Logique` en Torse incluant bobine contacteur, `2x D4184`, `2x Sunon 5015` + `2x Sunon 4010`, solénoïdes opt./gelés), et **`2x DROK 481225L 48V->12V 25 A IP67` (`30-60 VDC`, `✅ Reçus`) + `2x PTC 15 A`** déportés en **bas de chaque humérus** (semelle Alu / aération, liaison coude `14 AWG <= 30 cm`, voir [étude globale](./STUDY_Implantation_Electrique_Globale_et_Arbitrages_Torse_Bassin_Membres.md)) pour les `16x` servomoteurs Feetech des mains.
* **Cervelet (Locomotion) & Isolation USB** : `2x Teensy 4.1 + Shields Triple CAN FD (SK Pang)` gérant `6` bus CAN (`4x CAN 2.0B + 2x CAN3 compatibles CAN-FD`, exploités par défaut à `1 Mbps` : `500 Hz` jambes/taille, `250 Hz` bras, `100 Hz` cou ; politique RL `50 Hz` sur Jetson). Chaque Teensy est relié au Hub USB à travers un **isolateur USB galvanique `ADuM3160` (`2,5 kV`, `12 Mbps`)**. Les adaptateurs `InnoMaker` / `CANable Pro` sont relégués aux tests sur banc ; les anciens ponts `U2D2 / Dynamixel` sont purgés au profit de **`Seeed XIAO ESP32-S3` (`✅ Acheté`) + `Waveshare 25514`**.
* **Supervision (Moelle Épinière) & Pieds Tactiles** : Sony Spresense `CXD5602PWBEXT1` (`JP1` verrouillé sur **`3,3 V`**) : surveillance `V_bat` sur `A0` (`0-5,0 V` natif, pont `15 kOhm / 1 kOhm + Zener 4,7 V + 100 nF`), Watchdog sur fronts (`D12` à `5 Hz` + grâce boot `60 s`), réflexe Damping (`D2 -> Pin 2` Teensy `< 1 ms`), coupure contacteur (`D13`), bus I2C Qwiic (`BMI270` `0x68` seul, `A1..A5` libres). Les capteurs plantaires basculent définitivement sur **`8x WowRobo eFlesh` (`40x MLX90393`) + `40x S-08-03-N` (`✅ Achetés`, facture `31/05/2026`) + `2x XIAO ESP32-S3` + `2x TCA9548A`** via Hub USB *(supprime `8x FSR 402 + 2x ADS1115`)*.

![Architecture Puissance 48 V, Sécurité Active et Bus Temps Réel](./media/architecture_puissance_securite_48v.svg)

---

## 2. Spécifications Matérielles Validées

| Élément | Référence | Tension d'alimentation | Courant max (typ.) | Fonction | Remarques |
|---|---|---|---|---|---|
| **Source 48 V (`2x 6S` Série = `12S`)** | Semi-Solide `5C-10C` (`960-1 150 Wh`) ou FR `21700` `P50B`/`P60B` (`864-1 037 Wh`) *(étagère : `2x Foxtech 6S HV 16Ah`)* | `36,0 - 50,4 V` (`12S`) / contrat `<= 53,2 V` (`54,6 V` abs.) | **BMS `>= 50 A` cont. / `>= 100 A` pic** | Source embarquée (`2x 128,83 x 76,54 x 105,00 mm`, pack `126 x 74 x 103 mm`) | `XT90-S` ; atelier `Wanptek 42-44 V` (`LRS-600-48` supprimée) |
| **Mini-Onduleur Logique & OU à diodes** | **`6S1P Li-Ion 14500` sur-mesure** (`62x36x68` en `2x3` / `95x26x68` en `1x6`) + **`MBR20100CT`** (`20 A / 100 V`) + fusible `5 A` | `18,6 - 25,2 V` (`6S LFP` interdit `< 18 V`) | `~1,0 - 1,3 A` (`20-30 W`) | Warm-Swap `0 ms` Branche A lors du changement des `2x 6S` | V1.5 : `Buck CC/CV 15-90 V -> 23,8 V / 0,3 A` (`Br. B` + `SS34`) |
| **Interrupteur général & Fusible Logique** | **`APEM 631H 15 A`** (**en aval du OU**) + Fusible `MINI 58V 10 A` (`16-18 AWG`) | 48 V (`58 VDC` certifié) | `10 A` | Protection **Branche A Always-On** & arrêt 100 % complet | Dérivé **en amont** du contacteur & E-Stop ; `A0` piqué **en amont** du OU |
| **Fusible principal Puissance** | **`MIDI (BF1) 58V 80 A`** (`Littelfuse 142.5631.5802` + `04980900ZXT`) | 48 V (`58 VDC` certifié) | `80 A` | Protection **Branche B Puissance** | Protège tronc, busbar et descente `10 AWG` bassin |
| **Contacteur DC Puissance + Précharge** | **`TE/Kilovac LEV100A4ANG`** (`100 A`) + `RX24 25W` + SSR `100 V 5 A` (`CPC1709J`/`AQZ205`) | 48 V bus (bobine `12 V`, `0,28-0,46 A`) | `100 A` cont. | Coupure puissance 48 V + limitation inrush (`D10`, `400 ms`) | Piloté par `E-Stop NC` ET `Spresense D13` (`D4184_Contacteur_D13`) |
| **Protection Anti-Surtension (`Sans Chopper`)** | **`Module_TVS_Condos_Bus48V`** (`TVS 5KP58A` + `2x 1000 uF / 80 V` Low ESR) | 48 V bus (clamp `58 V`) | `5 000 W` crête (`< 1 ms`) | Remplace chopper/`RX24 100W` sous **batterie `<= 53,2 V`** + **`Wanptek 42-44 V`** | `D2` Damping `300 ms` + garde-fou Spresense `A0 > 53,8 V` ; `Discharge Module V1.0` (`64 V`) écarté |
| **Bus-bar central** | Bus-bar double laiton étamé `12` bornes M4 (`150 A`) + couvercle | 48 V | `150 A` | Point de distribution central | **✅ Acheté** |
| **Convertisseur `48 V -> IA` (Jetson)** | **`Mean Well RSD-60L-12`** (`18-72 V -> 12 V 5 A`, châssis `25 mm`, Conrad `1761280-62`) | 48 V (`18-72 V`) | `5 A` (`~35 W` réel) | Alimente Jetson Orin Nano Super (`9-20 VDC` natif) | **✅ Commandé (`17/12/2026`, Conrad.fr)** |
| **Convertisseur `48 V -> 12 V` Logique** | **`Mean Well RSD-60L-12`** (`18-72 V -> 12 V 5 A`, châssis `25 mm`, Conrad `1761280-62`) | 48 V (`18-72 V`) | `5 A` | `2x SK Pang`, Bobine Contacteur, `2x Sunon 5015` (`D4184`), Solénoïdes (opt./gelé) | **✅ Commandé (`17/12/2026`, Conrad.fr)** — Branche A |
| **Convertisseurs `48 V -> 12 V` Puissance** | **`2x DROK 48V->12V 25 A (IP67)`** (`30-60 VDC`) + **`2x PTC 15 A`** | 48 V (tronc bras `30 A`) | `2x 25 A` (`2x 300 W`) | `16x` Feetech `STS3250 / HL-3915` (`17 A` nom / `24 A` grip) | **✅ Reçus** (`1` en **bas de chaque humérus**, semelle Alu / aération, liaison coude `14 AWG <= 30 cm`) |
| **Convertisseur `48 V -> 5 V` Always-On** | **`Mean Well RSD-30L-5`** (`18-72 VDC -> 5 V 6 A`, châssis `25 mm`, Conrad `1761275-62`) | 48 V (`18-72 V`) | `6 A` | Sony Spresense, `BMI270` (`0x68`), **`1x Waveshare USB-HUB-7U`** | **✅ Commandé (`17/12/2026`, Conrad.fr)** (`RSD-xxG` interdit !) |
| **Hub USB Industriel `5 V`** | **`Waveshare USB-HUB-7U`** (`7` ports USB 2.0 MTT, `138 x 51 x 21 mm`, Amazon.fr) | `5 V` (`RSD-30L-5`) | `<= 4 A @ 5 V` | Centralise `2x Teensy` (isolés), Spresense, `4x XIAO ESP32-S3` (`2` mains + `2` pieds) | **✅ Commandé (`17/12/2026`)** ; anti-backpowering intégré ; `OAK-D` & `ReSpeaker` directs |
| **Isolateurs USB Galvaniques** | **`2x ADuM3160`** (`2,5 kV`, USB Full Speed `12 Mbps`) | `5 V` USB | – | Isole `2x Teensy 4.1` du Hub USB / Jetson | Restaure l'isolation `2,5 kV` perdue sans bridage (`< 1 Mbps` utiles à `200 Hz`) |
| **Cervelet (Locomotion)** | **`2x Teensy 4.1`** + **`2x Shields SK Pang Triple CAN FD`** (`12 V`) | `5 V` USB / `12 V` shield | – | `6` bus CAN (`4x 2.0B + 2x FD`), LCD télémétrie | `1x Lower Body` (13 axes), `1x Upper Body` (14 axes) |
| **Module de debug CAN (Banc)** | `InnoMaker USB2CAN-C` + `4x CANable Pro` + Debug RobStride | `48 V` / USB | – | Config ID, OTA, `candump` sur banc | **✅ Achetés** — outils d'atelier uniquement (hors robot) |
| **Modules MOSFET `D4184`** *(Stock `6x` ✅)* | `6x` modules monocanal `AOD4184 + PC817` (`0-40 VDC`, `15 A`) + `2x LEX-SOLEN-04` (`✅ Stock`, `45 g`, `0,39 N`) | `12 V` Logique | `15 A` (`40 V max`) | Bobine `12 V` contacteur (`D13` + `1N4007`), auxiliaires `12-24 V`, ou solénoïdes (⏸️ gelés) | **`6x D4184` en stock atelier** (test `PC817` à `3,3 V` requis ; **interdit sur `48 V`**). `2x 1N4007` solénoïdes ⏸️ ([étude §2](../01_Mecanique_et_Chassis/Tete_et_Cou/STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md)) |
| **Sony Spresense Standard Board** | `CXD5602PWBEXT1`, `JP1` bloqué sur **`3,3 V`**, `A0` natif `0-5,0 V` | `5 V` Always-On | `~1 A` typ. | Watchdog front `5 Hz`, `V_bat`, précharge `D10`, `D2`, I2C | **✅ Achetée** |
| **IMU Torse & Semelles eFlesh** | **`SparkFun BMI270`** (`0x68`, **✅ Achetée**) + **`8x WowRobo eFlesh`** + **`40x S-08-03-N`** (**✅ Achetés**) + **`2x XIAO ESP32-S3`** + **`2x TCA9548A`** | `3,3 V` (I2C Qwiic / Tibia USB) | – | IMU torse `416 Hz` (`BMI270` seul sur Spresense) + `40` capteurs 3 axes pieds (`CoP +/- 5 mm`, glissement `< 10 ms`) | Remplace `8x FSR 402 + 2x ADS1115` ; `A1..A5` libres ; temp. `RS-04` via CAN |
| **Actionneurs Mains (16 DOF)** | `10x Feetech STS3250` + `6x HL-3915` (**✅ Achetés**) + `XIAO ESP32-S3` (**✅ Achetés**) + `2x Waveshare 25514` | `12 V` Puissance (`DROK`) / `5 V` USB | `17 A` nom. / `24 A` grip | Préhension + tactile `eFlesh MLX90393` | `U2D2 / Dynamixel` définitivement purgés |
| **Moteurs RobStride (27 DOF)** | `27` unités (**✅ 100 % Reçus** : `1x RS-06`, `2x RS-05`, `6x RS-04`, `12x RS-03`, `2x RS-02`, `2x RS-10P`, `2x RS-00`) | `48 V` (`15-60 V` adm., OVP `60 V`) | `~11 A` nom. / `~31 A` crête DC (`RS-04` : `90 Apk` phase) | Actionneurs membres, taille & cou | Connecteur natif `RS-04` confirmé `AMASS XT30` ; arbres pleins (zéro passage axial) |
| **Câbles & Connectique Puissance** | **`10 AWG` (`1 m`, tronc Waist Option 2A)** + `12 AWG` (troncs jambes `50 A`, `3 m`) + `14 AWG` (`RS-04` + bras + liaison coude `12 V`, `5 m`) + `16 AWG` (chevilles `0,8 m` + Logique + retour `12 V` Jetson, `4 m`) + `18 AWG` (`15-30 m`) | `48 V` / `12 V` | – | Alimentation en arbre (pas de chaînage XT30 !) | `XT60` troncs, `XT30` moteurs, `WAGO 221` (bas humérus / cou), `2x Mini-Busbars` (haut cuisses) |
| **Pont Diviseur `V_bat -> A0`** | `R1 = 15 kOhm` (`1 %`, `0,5 W`), `R2 = 1,0 kOhm` (`1 %`, `0,25 W`), Zener `4,7 V` (`0,5 W`), `100 nF` | `0 - 60 V -> 0 - 3,7 V` | `3,4 mA @ 54,6 V` | Mesure directe `V_bat` sur `A0` (`R_in ~ 72 kOhm`) | `K_eff = 16,2083` (`ADC_VREF = 5.0 V` fixe) |

### 2.1 Budget de Bande Passante CAN et Affectation des 27 Moteurs

> [!NOTE]
> **Correctif des points bloquants n°1 et n°2 (`AUDIT_ETUDE_02_Electronique_et_Energie.md`, revue du 22 novembre 2026)** : réconciliation matérielle des 6 bus réels (`2x Teensy 4.1 + SK Pang Triple CAN`), intégration du 27e moteur (`Waist Yaw RS-06`) et dimensionnement sans saturation du trafic bidirectionnel (commande + retour d'état).

* **Ressources matérielles réelles :** Chaque Teensy 4.1 possède `3` contrôleurs FlexCAN dont **seul `CAN3` gère le CAN-FD** (`CAN1` et `CAN2` sont en CAN 2.0B classique). Sur deux cartes + shields SK Pang Triple CAN, le robot dispose donc de **`4` bus CAN 2.0B + `2` bus compatibles CAN-FD**, tous exploités par défaut en **CAN 2.0B à 1 Mbps**.
* **Hypothèses de trafic (manuels `Manuels/RS0xUser Manual*.pdf` & `Manuels/CANFD/`) :**
  * Format par défaut : trame étendue `29 bits`, `8 octets` de données, débit `1 Mbps` (commande type 23 acceptant `1M / 500K / 250K / 125K`).
  * En mode MIT, chaque moteur émet **1 trame de retour** pour **1 trame de commande**, soit **2 trames par moteur et par cycle**.
  * Variantes CAN-FD (`Manuels/CANFD/`, jusqu'à `5 Mbps` en phase de données via `F_CMD` `05 = 5M`, `06 = 4M`, `07 = 3M`, `08 = 2M`, `01 = 1M`, cf. `Annexes/robstride/firmware/01_Notes_Maj_Firmware.md` §6.2) : charge utile inchangée à `8 octets` ; l'arbitrage, l'accusé de réception, la fin de trame et l'intervalle inter-trames restent à `1 Mbps`.
* **Durées de trame et critère d'acceptation :**
  * **CAN 2.0B étendu 29 bits, 8 octets à 1 Mbps** (intervalle inter-trames inclus) : `131 bits` min / `~140 bits` typique / `160 bits` pire cas -> durée d'une paire commande + retour `T_paire` = **`262 µs` min / `280 µs` typique / `320 µs` pire cas**.
  * **CAN-FD 5 Mbps** (arbitrage `1 Mbps`, données `5 Mbps`, BRS) : `~72 µs` typique / `80 µs` pire cas par trame -> `T_paire` ≈ **`145 µs` typique / `160 µs` pire cas**.
  * **Trame standard 11 bits, 8 octets** (protocole MIT natif via type 25 -> `2`) : `111 à 135 bits`.
  * **Formule :** `Charge_bus = N_moteurs x f_boucle x T_paire`.
  * **Critère d'acceptation :** charge **`<= 70 %` en typique** et **`<= 80 %` en pire cas** (marge réservée aux trames d'erreur, lectures/écritures de paramètres types 17/18 et trames de défaut type 21).

| Scénario de référence | Nb moteurs | Fréquence | Charge CAN 2.0B (typique / pire cas) | Charge CAN-FD 5 Mbps (typique / pire cas) | Verdict |
| :--- | :---: | :---: | :---: | :---: | :--- |
| Membre complet à 1 kHz | 6 | 1 000 Hz | 168 % / 192 % | 87 % / 96 % | ❌ Saturé / non admissible |
| Membre complet à 500 Hz | 6 | 500 Hz | 84 % / 96 % | 43 % / 48 % | ❌ Non admissible en 2.0B / ✅ OK en FD |
| Membre complet à 400 Hz | 6 | 400 Hz | 67 % / 77 % | – | ✅ Limite en 2.0B |
| 3 moteurs à 1 kHz (ex. cou + Waist) | 3 | 1 000 Hz | 84 % / 96 % | 44 % / 48 % | ❌ Non admissible en 2.0B / ✅ OK en FD |
| 2 moteurs à 1 kHz (cou seul) | 2 | 1 000 Hz | 56 % / 64 % | 29 % / 32 % | ✅ OK |
| 4 moteurs à 500 Hz | 4 | 500 Hz | 56 % / 64 % | 29 % / 32 % | ✅ OK |
| 5 moteurs à 500 Hz | 5 | 500 Hz | 70 % / 80 % | ~36 % / 40 % | ✅ Limite en 2.0B / ✅ OK en FD |
| 4 moteurs à 1 kHz (CAN-FD) | 4 | 1 000 Hz | – | 58 % / 64 % | ✅ OK en CAN-FD uniquement |

* **Principe de commande MIT retenu :** En mode MIT, la loi d'impédance `tau = Kp*(q_des - q) + Kd*(dq_des - dq) + tau_ff` est calculée **à l'intérieur du contrôleur de chaque moteur** à la fréquence de sa boucle interne de courant. Le bus CAN ne transporte que les consignes et les retours d'état : la raideur et l'amortissement ne dépendent donc pas du débit CAN. Une boucle Teensy ↔ moteurs à **`500 Hz`** pour les jambes et la taille représente `10x` la fréquence de la politique RL (`50 Hz` sur Jetson) pour une latence de bus de `2 ms`. Le `1 kHz` n'est requis que pour un contrôle en couple pur de type MPC/WBC (hors périmètre V1).

#### Affectation retenue des 27 moteurs sur les 6 bus (répartition bas du corps 4 / 4 / 5)

| Teensy | Port | Mode matériel | Moteurs affectés | Nb | Fréquence | Charge CAN 2.0B (typique / pire cas) | Si variante CAN-FD 5 Mbps |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| **Lower** | `CAN1` | CAN 2.0B | Hanche G (`RS-04` Pitch + `RS-03` Roll + `RS-03` Yaw) + Genou G (`RS-04`) | 4 | 500 Hz | 56 % / 64 % | – (port non FD) |
| **Lower** | `CAN2` | CAN 2.0B | Hanche D (`RS-04` Pitch + `RS-03` Roll + `RS-03` Yaw) + Genou D (`RS-04`) | 4 | 500 Hz | 56 % / 64 % | – (port non FD) |
| **Lower** | `CAN3` | Compatible FD | 4x `RS-03` cheville (cardans G + D) + `Waist Yaw RS-06` | 5 | 500 Hz | 70 % / 80 % *(limite)* | ~36 % / 40 % |
| **Upper** | `CAN1` | CAN 2.0B | Bras G (`RS-04` épaule pitch, `RS-03` roll, `RS-02` yaw, `RS-03` coude, `RS-10P` supination, `RS-00` poignet) | 6 | 250 Hz | 42 % / 48 % | – (port non FD) |
| **Upper** | `CAN2` | CAN 2.0B | Bras D (`RS-04` épaule pitch, `RS-03` roll, `RS-02` yaw, `RS-03` coude, `RS-10P` supination, `RS-00` poignet) | 6 | 250 Hz | 42 % / 48 % | – (port non FD) |
| **Upper** | `CAN3` | Compatible FD | Cou (`2x RS-05` Pan + Tilt) | 2 | 100 Hz | 6 % / 6 % | ~3 % |

*(Total vérifié : `4 + 4 + 5 + 6 + 6 + 2 = 27` actionneurs RobStride.)*

* **Leviers si `CAN3` Lower dépasse les seuils lors des essais au banc :**
  1. Activer le mode **CAN-FD à 5 Mbps** sur `CAN3` si la variante CAN-FD des `RS-03` et `RS-06` reçus est confirmée (`~36 à 40 %` de charge).
  2. Basculer les moteurs en **protocole MIT natif** (trames standard `11 bits` via type 25 -> `2`) : `~60 %` typique / `~68 %` pire cas.
  3. Abaisser `CAN3` Lower à **`400 Hz`** (`56 %` typique / `64 %` pire cas).
* **Ordre de câblage `CAN3` Lower (chaînage série obligatoire) :** `Teensy Lower (120 Ω intégrée au shield SK Pang)` -> `Waist Yaw RS-06` -> `Cheville G A (RS-03)` -> `Cheville G B (RS-03)` -> `Cheville D A (RS-03)` -> `Cheville D B (RS-03, terminaison 120 Ω en bout de bus)`.
  * Longueur estimée : `~3,2 m` `[À VALIDER au harnais]`, dérivations `< 30 cm`.
  * **Règle mécanique RobStride (arbres pleins) :** aucun moteur RobStride ne dispose d'arbre creux traversant ; tout câble CAN et 48 V contourne le `Waist RS-06` et les actionneurs par les corridors latéraux/ventraux avec boucle de service libre.
  * Si activation CAN-FD `5 Mbps`, valider impérativement la qualité du signal sur ce harnais au banc avant déploiement.

### 2.2 Architecture de Sécurité 48 V, Coupure Puissance, Précharge & Freinage Régénératif

1. **Séparation stricte Branche A (Always-On + Mini-Onduleur Logique) / Branche B (Puissance)** :
   * Le départ **`48 V Logique Always-On`** traverse un **OU à diodes `MBR20100CT` (`20 A / 100 V`, ou `2x LTC4357`/`LM74700`)** couplant le bus principal `12S` et le **Mini-Onduleur Logique (`21 - 25,5 V`, fusible `5 A`)**, puis l'interrupteur général **`APEM 631H 15 A` (obligatoirement en aval du OU** pour couper 100 % le soir) et le **fusible `10 A`** (`16-18 AWG`) vers les `3x Mean Well RSD-L` (`18 - 72 VDC`). La prise de mesure **`V_bat` (`Spresense A0`, pont `15 kOhm / 1 kOhm`) reste obligatoirement en amont du OU** (côté packs principaux) : dès que les `2` packs sont sortis, `V_bat < 35 V` verrouille le contacteur `D13 = LOW` et la précharge `D10` jusqu'à remise en place (`>= 38 V`), tandis que la Jetson et la Spresense restent vivantes (`0 ms`).
   * La **`Branche B Puissance`** passe par le fusible ANL `80 A` et le **contacteur DC hermétique `100-135 A`** (`TE/Kilovac LEV100A4ANG` ou `TE AMP+ EVC135`, bobine `12 V`).
2. **Boucle matérielle « ET » sur bobine `12 V` du contacteur** :
   * Un bouton E-Stop coup-de-poing standard ne supporte pas `80 A DC` en coupure directe. Il est câblé **en série sur le `+12 V Logique`** de la bobine du contacteur : `[+12 V Logique] -> [E-Stop NC] -> [Bobine Contacteur + 1N4007] -> [MOSFET Low-Side piloté par Spresense D13] -> [GND]`. Ainsi, l'ouverture est garantie soit par appui physique sur l'E-Stop, soit par ordre de la Spresense.
3. **Précharge anti-arc (`D10` + `XT90-S`)** :
   * En parallèle du contacteur principal, une résistance **`22 - 47 Ohm / 25 W`** commandée pendant `400 ms` par `Spresense D10` charge progressivement les condensateurs des 27 variateurs moteurs et des deux `DROK` avant fermeture du contacteur (`D13`).
4. **Stratégie Anti-Surtension Sans Chopper (`21/12/2026` — `Full Batterie <= 53,2 V + Wanptek 42-44 V`)** :
   * *Constat datasheets* : selon [Discharge Module User Manual V1.0.pdf](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Manuels/Discharge%20Module%20User%20Manual%20V1.0.pdf) (p. 3), le module RobStride déclenche à **`64 +/- 0,5 V`** (incompatible avec l'OVP `60 V` des `RS-04` et `DROK`), le `Nanotec BC72-50` (`110 x 104,9 x 26 mm`) ne tient pas dans le bassin (`21` collisions), et l'`ODrive Regen Clamp` est sujet aux ruptures.
   * *Solution définitive validée (suppression `LRS-600-48`, `Chopper`, `2x RX24 100W` et `Platine_Thermique_RX24_Alu`)* : **`-190 à -220 EUR`** réalloués aux batteries et **`-237,8 g` bruts** retirés du bassin, grâce à 4 barrières complémentaires :
     1. **Phases 1-3 en atelier** : **`Wanptek DPS605U` réglée à `42 - 44 V`** (`+16 à +18 V` de marge avant `60 V`).
     2. **Phase 4 dynamique** : directement sur **batteries `48 V` chargées à `<= 53,2 V` (`88-90 %` sur `13S`, ou `12S` `50,4 V` / `14S LFP` `51,1 V`)**, absorbant naturellement `500 à 1 500 W` de freinage (`< +1 V`).
     3. **Watchdog `D2` Damping `300 ms` avant `D13`** + **garde-fou logiciel `A0 > 53,8 V`** bridant la dynamique.
     4. **`Module_TVS_Condos_Bus48V`** (`TVS 5KP58A` + `2x 1000 uF / 80 V` Low ESR) posé directement sur `Busbar_150A_Neg` pour écrêter les pics inductifs `< 1 ms`.

### 2.3 Surveillance V_bat, Capteurs Plantaires eFlesh (8x WowRobo) & Isolation USB Teensy (2x ADuM3160)

* **Mesure `V_bat` sur `A0` Spresense** : la carte d'extension `CXD5602PWBEXT1` possède un diviseur interne câblé pour `0 - 5,0 V` (indépendant du cavalier `JP1 = 3,3 V`) et une impédance d'entrée `R_in ~ 72 kOhm` sur `A0..A3`. L'emploi d'un pont basse impédance **`R1 = 15 kOhm` (`1 %, 0,5 W`) / `R2 = 1,0 kOhm` (`1 %, 0,25 W`)** + **Zener `4,7 V` (`0,5 W`)** + **`100 nF`** limite la chute de charge à `-1,29 %` (compensée dans `STUDY_Watchdog_Robot.md` via `K_eff = 16,2083`) et garantit l'indépendance vis-à-vis du bus I2C.
* **Semelles plantaires tactiles (`8x WowRobo eFlesh` + `40x S-08-03-N` ✅) — suppression de `8x FSR 402 + 2x ADS1115`** : à la suite de l'audit stock du `06/12/2026` (facture Supermagnete `10-677395` du `31/05/2026`), les `2` pieds réutilisent `8x` PCBs `WowRobo eFlesh` (`4` par pied = `20` puces `MLX90393` 3 axes) avec `40x` aimants `S-08-03-N` (`Ø 8 x 3 mm`, air-gap `10 mm` + butée `7,0 mm`), lus par `2x XIAO ESP32-S3` (+ `2x TCA9548A`) reliés en USB à la Jetson. Le bus I2C Qwiic de la Spresense ne porte donc plus que le `BMI270` (`0x68`), `A1..A5` restent libres et les températures `RS-04` proviennent du bus CAN (`0x3006` / Type 2).
* **Isolation galvanique USB `2x ADuM3160`** : `2x` isolateurs USB `2,5 kV` (`12 Mbps` Full Speed, suffisant pour les trames `100-200 Hz` qui consomment `< 1 Mbps`) sont placés entre le Hub USB et les deux `Teensy 4.1` pour supprimer les boucles de masse et isoler la Jetson/OAK-D/audio des transitoires de puissance 48 V.

---

## 3. Nomenclature (BOM Locale)

| # | Référence fabricant / SKU | Désignation | Quantité | Prix (EUR/unité) | Fournisseur | Remarques |
|---|---------------------------|-------------|----------|------------------|-------------|-----------|
| 1 | **Batteries `2x 6S` Série (`= 12S`)** | Semi-Solide `5C-10C` (`960-1 150 Wh`) ou FR `21700` `P50B`/`P60B` (`864-1 037 Wh`) ; BMS **`>= 100 A`** | 2 packs | À définir (~6-12 mois) | Grepow / OZO / Foxtech | `2x 128,83 x 76,54 x 105,00 mm` (pack `126 x 74 x 103 mm`, `12S` `50,4 V` plein) |
| 1b| **Mini-Onduleur Logique (Warm-Swap)** | **`6S1P Li-Ion 14500` sur-mesure** (`1,0-1,2 Ah`, `~135-160 g`, BMS `6S 5-10 A`, `62x36x68` ou `95x26x68 mm`) + **`MBR20100CT`** + fusible `5 A` | 1 lot | ~40 - 65 | Save My Battery / OZO (ou DIY `NKON.nl`) | `Br. A 18-72 VDC` (`6S LFP` interdit) ; V1.5 : `Buck CC/CV 15-90 V -> 23,8 V` (`Br. B` + fus. `1 A` + `SS34`, `XL7015` écarté) |
| 2 | **Connecteur principal** | **`XT90-S`** (anti-spark) ou `Anderson SB50` | 2 paires | 4 - 8 | Amazon.fr / Modélisme | Remplace `XT60` sur l'entrée batterie principale |
| 3 | **Contacteur DC Puissance** | **`TE/Kilovac LEV100A4ANG`** (`100 A`) ou **`TE AMP+ EVC135`** (`135 A`, `2138622-1`) | 1 | 65 - 110 | Mouser / Digi-Key / RS | Bobine `12 V` ; remplace `BTS50085` (abrogé) |
| 4 | **Kit Précharge Bus 48 V** | `RX24 25W` (`33-47 Ohm`) + SSR `100 V 5 A` (`CPC1709J`/`AQZ205`) + `1N4007` | 1 lot | 10 - 15 | Mouser | Piloté par `Spresense D10` (`400 ms`) sur `Secu_PCB_15k_1k_D10` |
| 5 | **Protections Bus (`Sans Chopper`)** | **`1x TVS 5KP58A` + `2x 1000 uF / 80 V` Low ESR** *(Chopper `57-58 V` + `2x RX24 100W` supprimés `21/12/2026`)* | 1 lot | ~8 | Mouser | `Module_TVS_Condos_Bus48V` sur `Busbar_150A_Neg` |
| 6 | **Fusibles `58 VDC` & Coupe-circuit** | `3x Littelfuse 04980900ZXT` + `142.5631.5802` (`80 A`) + `2x Victron CIP133050010` (`50 A`) + `MINI 58V` (`0997`: `30/15/10/5 A`) + `4x` clipsables | 1 lot | ~35 | Mouser / Conrad | **Exiger `58 VDC` (jamais `32 V` auto !)** |
| 7 | **Bus-bar central** | Double rail laiton étamé `12` bornes M4 (`150 A`) + couvercle | 1 | 0 (**✅ Acheté**) | – | Stock atelier |
| 8 | **Mini-busbars 6-bornes** | Laiton, `60 V+`, `30 A` *(⚠️ à vérifier `>= 50 A`)* | 2 | 0 (**✅ Achetés**) | – | **OBLIGATOIRE : haut des cuisses (`femur_hybride.step`, hors bassin)** — vérifier calibre physique vs fusibles `50 A` |
| 9 | **WAGO 221-415 / 221-413** | Splitters `5`-entrées (`4x`) & `3`-entrées (`6x`) | 10 | 0 (**✅ Achetés**) | – | Bras et cou/tête |
|10 | **Convertisseur IA (Jetson)** | **`Mean Well RSD-60L-12`** (`18-72 VDC -> 12 V 5 A`, châssis plat `25 mm`, Conrad `1761280-62`) | 1 | **47,99 (✅ Commandé)** | Conrad.fr | **✅ Commandé `17/12/2026`** *(châssis `128 x 60 x 25 mm`, Jetson `9-20 VDC`)* |
|10b| ~~**Station Banc Atelier 600 W**~~ | ~~`MeanWell LRS-600-48` (`48 V / 12,5 A`)~~ | 0 | **❌ Supprimée** | – | **Supprimée (`21/12/2026`, `~75 EUR` réalloués aux batteries)** : `Wanptek 42-44 V` couvre Phases 1-3 |
|11 | **Buck 48 -> 12 V Logique** | **`Mean Well RSD-60L-12`** (`18-72 VDC -> 12 V 5 A`, châssis plat `25 mm`, Conrad `1761280-62`) | 1 | **47,99 (✅ Commandé)** | Conrad.fr | **✅ Commandé `17/12/2026`** — `2x SK Pang`, Contacteur, `2x Sunon 5015` (`D4184`) |
|11b| **Buck 12 V Atelier *(Erreur d'achat)*** | **`TOBSUN THJ364812C120Z`** (`30-60 VDC -> 12 V 10 A / 120 W`) | 1 | 0 (**✅ Stock atelier**) | – | Acheté par erreur sur l'ancienne spec `60 V` non isolée ; écarté de la Branche A embarquée (`>= 67-75 V`), **disponible pour usage futur en atelier** |
|12 | **Buck 48 -> 12 V Puissance** | **`DROK 481225L 48V->12V 25 A (IP67)`** (`30-60 VDC`) + **`PTC 15 A`** (`2x`) | 2 + 2 | 0 (`DROK` **✅ Reçus**) | Amazon.fr / Digi-Key | **Bas de chaque humérus** (semelle Alu / aération, liaison coude `14 AWG <= 30 cm`, `PTC 15 A` à commander) |
|13 | **Buck 48 -> 5 V Always-On** | **`Mean Well RSD-30L-5`** (`18-72 VDC -> 5 V 6 A`, châssis plat `25 mm`, Conrad `1761275-62`) | 1 | **38,99 (✅ Commandé)** | Conrad.fr | **✅ Commandé `17/12/2026`** — Spresense, `BMI270` et **`Waveshare USB-HUB-7U`** |
|14 | **Hub USB Industriel `5 V`** | **`Waveshare USB-HUB-7U`** (`7` ports USB 2.0 MTT, `138 x 51 x 21 mm`) | 1 | **28,59 (✅ Commandé)** | Amazon.fr | **✅ Commandé `17/12/2026`** — Centralise `2x Teensy` (`ADuM3160`), Spresense, `4x XIAO` |
|14b| **Ventilation Torse (`2x Blowers 5015`)** | **`Sunon MF50151VX-B00U-A99`** (`50x50x15 mm`, `12 V`, `2,04 W`, MagLev) | 2 | **10,33 /u (✅ Commandés)** | Amazon.fr | **✅ Commandés `17/12/2026`** — Admission bas frontal (`-X`), PWM via `1x D4184` en stock |
|15 | **Isolateurs USB Galvaniques** | **`ADuM3160`** (module USB `2,5 kV`, `12 Mbps`) | 2 | 12 - 18 | Amazon.fr / Mouser | 1 devant chaque Teensy 4.1 |
|16 | **Cervelet CAN-FD** | **`2x Teensy 4.1`** + **`2x Shields SK Pang Triple CAN FD`** | 2 + 2 | 150 - 180 | PJRC / SK Pang / Buyzero | `6` bus CAN (`1x Lower`, `1x Upper`) |
|17 | **Outils de Debug CAN (Banc)** | `InnoMaker USB2CAN-C` (`1x`) + `CANable Pro` (`4x`) + Debug RobStride (`1x`) | 6 | 0 (**✅ Achetés**) | – | Debug banc uniquement (hors robot embarqué) |
|18 | **MOSFET D4184 + Diodes + Solénoïdes** | Modules monocanal **`AOD4184 + PC817`** (`6x` **✅ Stock**) + `2x 1N4007` + `2x LEX-SOLEN-04` | 6 + 2 + 2 | 0 (`D4184`/`LEX` **✅ Stock atelier**) ; `2x 1N4007` ⏸️ | – | **`2x D4184` dans le Torse** (`D13` contacteur + PWM ventilos ; **`0` MOSFET en Bassin**) ; **`MOSFET/relais 100 V 5 A`** obligatoire pour précharge `D10` (`D4184` interdit sur `48 V`). Solénoïdes tête **⏸️ gelés**. |
|19 | **Spresense + BMI270 + Qwiic** | `CXD5602PWBEXT1` + `SEN-22397` + `Adafruit 4209` | 1 + 1 + 1 | 0 (**✅ Achetés**) | – | Cavalier `JP1` bloqué sur `3,3 V` |
|20 | **Semelles Tactiles Pieds (eFlesh)** | **`8x PCBs WowRobo eFlesh`** + **`40x Aimants S-08-03-N`** (`Ø 8 × 3 mm`, N45) | 8 + 40 | 0 (**✅ Achetés**) | – | Pris sur lot `20x WowRobo` + facture Supermagnete `10-677395` (`31/05/2026`). *Supprime `8x FSR 402 + 2x ADS1115`.* |
|21 | **Contrôleurs Mains & Pieds** | `Seeed XIAO ESP32-S3` (`1` pack 3pcs ✅ + **`1x` à commander**) + **`2x Waveshare 25514`** + **`2x TCA9548A`** + **`8x JST-SH 4P 300 mm`** | lot | ~35 (compléments) | Seeed / Waveshare / Mouser | `2x` mains (`Waveshare 25514` + `eFlesh`) + `2x` pieds (`TCA9548A` anti-conflit I2C sur `8x WowRobo`) |
|22 | **Câbles Silicone Puissance** | **`10 AWG` (`1 m`, Option 2A Waist)** + `12 AWG` (`3 m`) + `14 AWG` (`5 m` ✅) + `16 AWG` (`4 m`) + `18 AWG` (`15-30 m` ✅) | 5 calibres | ~26 (`10/12/16 AWG`) | Amazon.fr | Ajouter **`10 AWG` (`1 m` tronc Waist)**, `12 AWG` (jambes `50 A`) & `16 AWG` (chevilles `0,8 m` + logique + `12 V` Jetson) |
|23 | **Connecteurs & Signal** | `XT60` (`12x` ✅) + `XT30` (`30x` ✅) + `JST-GH 4-pin` (`27` sets) + `6x` Résistances `120 Ohm 1 %` | lot | ~15 | Digi-Key / Amazon.fr | `27` sets JST-GH pour `27` moteurs |
|24 | **Composants Pont Diviseur `A0`** | `R1 = 15 kOhm` (`1 %, 0,5 W`), `R2 = 1,0 kOhm` (`1 %, 0,25 W`), Zener `4,7 V` (`0,5 W`), `100 nF` `X7R` | 1 kit | < 3 | Mouser / Digi-Key | Mesure directe `V_bat` sur `A0` (`K_eff = 16,2083`) |
|25 | **Bouton E-Stop** | Coup-de-poing NC | 1 | 0 (**✅ Acheté**) | – | Câblé sur boucle bobine `12 V` (jamais sur `80 A DC`) |

---

## 4. État de la Conception (CAD & Simulation)

> [!NOTE]
> **Rectification audit (`06/12/2026`)** : Les `7` fichiers CAO listés ci-dessous n'étant pas encore exportés dans `Exports_CAO_DBot/`, leur statut reflète désormais la réalité terrain (`⏳ À modéliser / exporter` dans `Torse-123`).

| Sous-module | Fichier CAD cible | Statut | Commentaire |
|---|---|---|---|
| Bus-bar central, Contacteur & Chopper | `02_Elec_Busbar.step` | ⏳ À modéliser / exporter (`Torse-123`) | Étage bas torse côté `+X`/centre (`STUDY_Implantation_Interne_et_Ventilation_Torse_D-Bot.md`) : `Busbar 150 A` + `LEV100/EVC135` + `Chopper 57-58 V` |
| Supports CANable Pro | `CANable_Cluster.step` | ❌ Obsolète (CANable retirés du robot) | Remplacé par `2x Teensy 4.1 + SK Pang Triple CAN` + `2x ADuM3160` |
| Platines Dos (Jetson) & Poitrine (Teensys/Hubs) | `Hub_Enclosure.step` | ⏳ À modéliser / exporter (`Torse-123`) | Poche dos `+X` (`Jetson` face persienne haute) + poche avant `-X` (`2x Teensy/SK Pang` + `2x ADuM3160` + `1x Waveshare USB-HUB-7U`) |
| Câblage d'alimentation 48 V | `Power_Wiring_48V.iam` | ⏳ À exporter / valider au harnais | Calcul analytique validé (`< 0,2 V` troncs `12/14 AWG`, `~0,31 V` chevilles `16 AWG`) |
| Distribution logique `12 V / 5 V` (`RSD-L`) | `Logic_Distribution.step` | ⏳ À modéliser / exporter (`Torse-123`) | Poche pectorale avant `-X` : `1x RSD-30L-5` + `2x RSD-60L-12` (`25 mm`) + fusibles Br. A + `D4184` (`2x Sunon 5015`) |
| Montage Spresense + BMI270 | `Spresense_Mount.step` | ⏳ À modéliser / exporter (`Torse-123`) | `BMI270` déjà percé flanc droit colonne ; support `Spresense` flanc gauche + pont `15k/1k` + Zener `4,7 V` |
| Montage solénoïdes tête | `Solenoid_Mount.step` | ⏸️ Gelé (en attente arbitrage Tête / `MIT`) | Remis en cause par `STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md` §2 ; `2x LEX-SOLEN-04` en stock atelier |
| Câblage CAN (daisy-chain) | `CAN_Topology.iam` | ⏳ À valider au harnais | Terminaisons `120 Ohm`, stubs `< 30 cm`, routage hors arbres pleins RobStride |

---

## 5. Instructions de Montage Critiques

### 5.1 Câblage du Système Réflexe (Spresense -> Teensy)

Pour garantir un temps de réaction `< 1 ms` en cas de chute ou de perte de heartbeat Jetson, la Spresense et les deux `Teensy 4.1` communiquent via :
1. **Ligne d'Interruption (`D2 -> Pin 2`)** : `D2` Spresense est reliée à `Pin 2` des deux Teensys. Sur chute IMU ou freeze Jetson, `D2` passe immédiatement à `HIGH` : les Teensys basculent les `27` moteurs en mode amortisseur (*Damping*), puis la Spresense ouvre le contacteur DC (`D13`) après `300 ms`.
2. **Ligne UART (`D0/D1 <-> RX2/TX2`)** : `TX (D1)` -> `RX2 (Pin 7)` et `RX (D0)` -> `TX2 (Pin 8)` pour les logs de diagnostic.
3. **Heartbeat Jetson (`Pin D12`)** : signal carré **`5 Hz`** émis par la Jetson et lu par interruption sur changement d'état (`CHANGE`).

> **⚠️ AVERTISSEMENT CRITIQUE (PROTECTION TEENSY 4.1) :**  
> Le processeur du Teensy 4.1 **ne tolère absolument pas le 5 V**. Sur la carte d'extension Sony Spresense `CXD5602PWBEXT1`, **positionner IMPÉRATIVEMENT le cavalier `JP1` sur `3,3 V`** avant toute connexion aux Teensys. Les entrées analogiques `A0..A5` conservent leur plage native `0 - 5,0 V` indépendamment de `JP1`.

### 5.2 Tableau de Montage Général

| Étape | Action | Points de vigilance |
|---|---|---|
| **1. Préparation des câbles moteurs** | Dénuder proprement le cuivre nu des câbles moteurs (`RS-03/02/06/05/00/10P`) sans étain dans les bornes à ressort. | Aucun passage axial sur moteurs RobStride (arbres pleins). |
| **2. Soudure connecteurs & calibres** | **`10 AWG` pour tronc Waist (`80 A`, Option 2A)** ; `12 AWG` + `XT60` pour troncs jambes (`50 A`) ; `16 AWG` pour chevilles `RS-03` (`0,8 m`), logique `10 A` et retour `12 V` Jetson ; `14 AWG` pour `RS-04` (`XT30` natif), bras et liaison coude `12 V` (`<= 30 cm`). | Fer `>= 60 W`, gaine thermo, `XT90-S` sur entrée source 48 V. |
| **3. Insertion WAGO / Mini-busbars** | Cuivre nu souple dans `WAGO 221` (bras/cou) ; cosses rondes serties sur `Busbar 150 A` et mini-busbars jambes. | Jamais de fil étamé sous vis ou dans WAGO. |
| **4. Terminaisons bus CAN** | Résistances `120 Ohm 1 %` aux deux extrémités de chacun des `6` bus (`CAN_H <-> CAN_L`). | `2` bus CAN par membre / `CAN3 Lower` chaîné `Waist RS-06 -> 4x chevilles`. |
| **5. Contrôle & câblage des Bucks** | **Branche A Always-On (`10 A`)** : `RSD-30L-5`, `2x RSD-60L-12` (`18-72 V`). **Branche B** : `2x DROK 25 A` + `PTC 15 A` dans les bras. | Mesurer chaque tension à vide (`+/- 2 %`) avant de brancher Jetson/Spresense/Teensy/Hubs. |
| **6. Isolation USB Teensy (`2x ADuM3160`)** | Insérer un isolateur USB `ADuM3160` (`2,5 kV`, `12 Mbps`) entre le Hub USB et chacun des `2x Teensy 4.1`. | Vérifier l'énumération série USB CDC à `100-200 Hz` sous charge. |
| **7. Solénoïdes tête `D4184` (Optionnel / Gelé)** | Uniquement si retenus ou réaffectés après étude d'arbitrage : câbler les `2x LEX-SOLEN-04` **strictement en parallèle** sur `OUT+ / OUT-` avec `2x 1N4007` (cathode vers `OUT+`). | Voir [FINAL_Solenoids_Wiring.md](./Schemas_Cablage/FINAL_Solenoids_Wiring.md). |
| **8. Spresense, `A0` & bus I2C** | Câbler le pont `15 kOhm / 1 kOhm + Zener 4,7 V + 100 nF` sur `A0` (`0-5 V`), et le bus I2C Qwiic `3,3 V` vers `BMI270 (0x68)` (pieds `WowRobo` déportés en USB sur `2x XIAO ESP32-S3`). | Vérifier `JP1 = 3,3 V` au multimètre avant raccordement aux Teensys. |
| **9. Contacteur DC, E-Stop NC, Précharge & TVS** | Câbler `E-Stop NC` en série sur la **bobine `12 V`** du contacteur (`LEV100A4ANG`) + `D4184_Contacteur_D13`, précharge `D10` (`RX24 25W` + SSR `100 V 5 A`), et **`Module_TVS_Condos_Bus48V`** sur le busbar (**sans chopper**). | Tester : appui E-Stop coupe le busbar `48 V` puissance **sans éteindre la Jetson ni la Spresense**. |
| **10. Mise sous tension progressive** | Alimenter sur **`Wanptek DPS605U` réglée à `42 - 44 V`** (`OCP <= 3 A`), valider précharge `400 ms`, boot Jetson (`60 s`), heartbeat `5 Hz`, garde-fou `A0 > 53,8 V`. | Contrôler `V_bat` lue par Spresense vs multimètre (`V_CAL_FACTOR`). |

---

## 6. Backlog Technique & Questions en Suspens

| N° | Question / Action | Source / Contexte | Priorité | État / Action requise |
|---|---|---|---|---|
| 1 | **Convertisseurs Jetson / Logique `18-72 V` & `LRS-600-48`** | Audit stock (`06/12`), commande Conrad (`17/12`), arbitrage `21/12`. | **✅ Clos** | `1x RSD-30L-5` + `2x RSD-60L-12` (`✅ Commandés`) ; **`LRS-600-48` & Chopper supprimés (`21/12/2026`)**. |
| 2 | **Sélection finale des packs `2x 6S` série (`= 12S`) & Mini-Onduleur Logique** | Choix reporté ~6-12 mois, budget renforcé `+190-220 EUR`. | Moyenne | Semi-Solide `5C-10C` (`960-1 150 Wh`) ou `21700 P50B/P60B` (`864-1 037 Wh`) dans `2x 126 x 74 x 103 mm` + réserver `62x36x68 mm` (`2x3`) ou `95x26x68 mm` (`1x6`) dans `Torse-123` (devis FR `Save My Battery` / `OZO`). |
| 3 | **Essais thermiques statiques `RS-04` (`15,4 W`) & tenue torsion harnais Waist** | `AUDIT_ETUDE_02` §1.3 n°8 & §3 n°8. | **Haute** | Mesurer par thermocouple sur flasques CNC `7075-T6` (`10 min` debout `< 55 deg C`) et compter erreurs CAN sous rotation Waist `+/- 95 deg`. |
| 4 | **Identification variante CAN 2.0B / CAN-FD & mesure charge bus au banc** | `§2.1` et `Manuels/CANFD/`. | **Haute** | Tester 1 moteur sur `Wanptek` (`F_CMD 05..08` type 23) puis mesurer la charge réelle FlexCAN / `candump`. |
| 5 | **Figer les IDs CAN des `27` moteurs & relever les longueurs exactes de harnais** | `§2.1` et `FINAL_CAN_Bus_Topology.md`. | Moyenne | Attribuer les `27` IDs uniques par bus avant sertissage définitif du faisceau. |
| 6 | **Export CAO électronique réel (`Torse-123`)** | `§4` | Moyenne | Exporter les platines `Busbar + Module_TVS_Condos + Contacteur + Teensy + Spresense` vers `Exports_CAO_DBot/`. |
| 7 | **Étude d'arbitrage & sort des `2x LEX-SOLEN-04` en stock atelier** | [STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md](../01_Mecanique_et_Chassis/Tete_et_Cou/STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md) (§2). | Moyenne | `6x D4184` déjà en stock ; `2x 1N4007` solénoïdes gelés ; trancher après essais Vague 1 `MIT` + butée `EPDM`. |
| – | *Anciens points résolus (`25/11/2026` & `06/12/2026`)* | `AUDIT_ETUDE_02` points `1..7`, `9..12`. | ✅ Clos | Saturation CAN, `27` moteurs, `BTS50085 -> Contacteur DC`, `E-Stop` amont logique, `DDR-30L-5`, pont `15k/1k` `A0`, `8x WowRobo + 40x S-08-03-N` pieds (remplaçant `8x FSR 402 + 2x ADS1115`), `2x ADuM3160`, `12/16 AWG`, `2x DROK 25 A`, schéma solénoïdes parallèle (gelé pour arbitrage). |

---

## 7. Roadmap & Itérations Futures (Optionnel)

| Future version | Sujet / Amélioration | Impact attendu |
|---|---|---|
| **V1.5** | **Activation CAN-FD `5 Mbps` sur les `2` bus `CAN3`** (si variante CAN-FD confirmée au banc). | Réduction de la charge `CAN3 Lower` de `70 %` à `~36-40 %` à `500 Hz`. |
| **V2** | **Remplacement drop-in Tout-Solide (ASSB `1,3 - 1,5 kWh`)** dans les `2` paniers latéraux existants (`128,83 x 76,54 x 105,00 mm`) à disponibilité grand public (2028-2030). | Gain d'énergie (`+15 à +25 %` net pack) et sécurité thermique sans modification mécanique. |
| **V2** | **Contrôleurs CAN-FD SPI additionnels (`MCP2518FD`) ou 3e Teensy** si un contrôle couple pur à `1 kHz` (`MPC / WBC`) devient requis. | Débit `5 Mbps` sur les bus membres sans saturation. |
| **V2** | **SVS Électromagnétique** sur les `RS-04` pour éliminer la dissipation statique au repos. | Autonomie accrue, moins de chauffe statique. |
| **V2** | **Bascule lien Jetson <-> Teensys sur Ethernet UDP (RJ45 SK Pang)** si la robustesse mécanique USB montre ses limites en marche dynamique. | Immunité maximale aux micro-coupures vibratoires. |

*Toutes les itérations futures sont **excluses** des tableaux principaux et ne concernent pas la version V1.x décrite dans ce document.*
