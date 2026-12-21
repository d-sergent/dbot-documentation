---
type: audit
title: Rapport d'Audit d'Ingénierie — 02 Électronique et Énergie (D-Bot)
subsystem: Electronique_et_Energie
status: active
superseded_by: ""
updated: 2026-12-21
depends_on:
  - ./FINAL_CONSOLIDE_02_Electronique_et_Energie.md
  - ./FINAL_Bilan_Tensions.md
  - ./Bus_de_Donnees/FINAL_CAN_Bus_Topology.md
  - ./Power_Distribution/FINAL_Distribution_Arbre.md
  - ./Schemas_Cablage/FINAL_Solenoids_Wiring.md
  - ./STUDY_Watchdog_Robot.md
---

# 🔍 Rapport d'Audit d'Ingénierie : 02 Électronique et Énergie (D-Bot)

> **Date de revue initiale :** 22 novembre 2026 — **Clôture des 6 points bloquants :** 6 décembre 2026  
> **Addendum architectural (`21/12/2026`) :** *Les conclusions historiques ci-dessous restent tracées pour mémoire. Depuis le `21/12/2026`, la stratégie validée **supprime définitivement** `MeanWell LRS-600-48`, le `Chopper 57-58 V`, les `2x RX24 100W` et `Platine_Thermique_RX24_Alu` (`~190-220 EUR` réalloués aux futures batteries `48 V`, `-237,8 g` bruts bassin), remplacés par **`Wanptek DPS605U` à `42-44 V`** (Phases 1-3) + **batterie chargée à `<= 53,2 V`** (Phase 4) + `D2` Damping `300 ms` + garde-fou Spresense `A0 > 53,8 V` + **`Module_TVS_Condos_Bus48V` (`TVS 5KP58A + 2x 1000 uF / 80 V`)**. Référence vivante : [`STUDY_Implantation_Electrique_Globale_et_Arbitrages_Torse_Bassin_Membres.md`](./STUDY_Implantation_Electrique_Globale_et_Arbitrages_Torse_Bassin_Membres.md) §3.1.*
> **Rôle :** Design Review — Ingénierie Électronique, Énergie, Bus Temps Réel & Sécurité  
> **Sources auditées (9 fichiers actifs du module 02) :**  
> `FINAL_CONSOLIDE_02_Electronique_et_Energie.md`, `FINAL_Bilan_Tensions.md`, `Bus_de_Donnees/FINAL_CAN_Bus_Topology.md`, `Power_Distribution/FINAL_Distribution_Arbre.md`, `Power_Distribution/STUDY_Batterie_NMC.md`, `Schemas_Cablage/FINAL_Solenoids_Wiring.md`, `STUDY_Motorisation_QDD_RobStride.md`, `STUDY_Watchdog_Robot.md`, `STUDY_Electronique_Historique.md`.  
> **Sources Niveau 1 de recoupement :**  
> `00_Architecture_Centrale/FINAL_CONSOLIDE_00_Architecture_Centrale.md` (~38,6-38,7 kg, 27 RobStride + 16 Feetech acquis à 100 %), `05_Gestion_Projet/FINAL_Liste_Achats_BOM.md`, `01_Mecanique_et_Chassis/Bras_et_Mains/AUDIT_ETUDE_Bras_et_Mains.md`, `01_Mecanique_et_Chassis/Torse_et_Bassin/DOSSIER_TECHNIQUE_Calculs_FEA_Torse_et_Bassin.md`, datasheets `Manuels/Discharge Module User Manual V1.0.pdf`, `Manuels/RS04User Manual260713.pdf`, Sony `CXD5602PWBEXT1`, Mean Well `DDR-*` et TE Connectivity `LEV100 / EVC135`.

---

## 📑 Sommaire

- [**0. Décision d'Architecture Retenue**](#0-décision-darchitecture-retenue)
- [**1. Vérification des Calculs Clés**](#1-vérification-des-calculs-clés)
  - [1.1 Bus CAN et Cervelet](#11-bus-can-et-cervelet)
  - [1.2 Chaîne de Sécurité, Batterie et Watchdog](#12-chaîne-de-sécurité-batterie-et-watchdog)
  - [1.3 Rails Secondaires, Câblage Puissance et Actionneurs](#13-rails-secondaires-câblage-puissance-et-actionneurs)
- [**2. Carte des Dépendances Inter-Membres**](#2-carte-des-dépendances-inter-membres)
- [**3. Manques Critiques & Incertitudes**](#3-manques-critiques--incertitudes)
- [**4. Propositions d'Amélioration**](#4-propositions-damélioration)
- [**5. Synthèse du Niveau de Maturité**](#5-synthèse-du-niveau-de-maturité)

---

## 0. Décision d'Architecture Retenue

| Choix de Conception | Spécification Retenue | Justification Technique | Source(s) |
| :--- | :--- | :--- | :--- |
| **Source Principale 48 V** | Contrat d'interface **`39,0 - 54,6 V`**, BMS **`>= 50 A` cont. / `>= 100 A` pic** (choix techno batterie différé ~1 an pour capter batteries solides / semi-solides) | Permet l'allègement optimal à l'échéance finale tout en garantissant dès maintenant l'enveloppe courant/tension sans coupure intempestive | `FINAL_CONSOLIDE_02` (V1.2), `FINAL_Bilan_Tensions.md`, `DOSSIER_TECHNIQUE_Torse` (§6) |
| **Distribution 48 V en Arbre** | Busbar central double 12 bornes M4 `150 A` (`✅ Acheté`) -> 2 branches isolées (Branche A Always-On `10 A` amont E-Stop / Branche B Puissance `80 A` aval Contacteur DC) | Isole la logique Jetson/Spresense des coupures moteurs, évite le chaînage XT30 et limite le toron torse | `FINAL_Distribution_Arbre.md`, `FINAL_CONSOLIDE_02` (§1, §2.2), `FINAL_Liste_Achats_BOM.md` |
| **Rails Secondaires Régulés** | Alim Jetson `>= 67-75 V` (`Mean Well DDR-60L-12` ou `19 V 5 A`, **à commander**), `12 V Logique` (`Mean Well DDR-120C-12` / `DDR-60L-12`), `12 V Puissance` (`2x DROK 481225L 25 A ✅ Reçus + PTC 15 A`), `5 V Always-On` (`Mean Well DDR-30L-5` / `DDR-15L-5`, `18-75 V`) + semelles `8x WowRobo eFlesh` (`2x XIAO ESP32-S3 + 2x TCA9548A`) | Tenue industrielle `>= 67-75 VDC` sur le bus 48 V (`DDR-15G-5` `36 V max` banni), séparation des pics des `16x` Feetech et suppression de `8x FSR 402 + 2x ADS1115` | `FINAL_Bilan_Tensions.md`, `FINAL_CONSOLIDE_02` (§2), `FINAL_Liste_Achats_BOM.md` |
| **Cervelet & Isolation USB** | **2x Teensy 4.1 + 2x Shields SK Pang Triple CAN FD** (`6` bus CAN) précédés de **`2x` isolateurs USB `ADuM3160`** (`2,5 kV`, `12 Mbps`) | Garantit le déterminisme temps réel Upper/Lower Body (`500/250/100 Hz`) et restaure l'isolation galvanique `2,5 kV` vers la Jetson | `FINAL_CONSOLIDE_02` (§2.1, §2.3), `FINAL_CAN_Bus_Topology.md` (V1.2) |
| **Supervision & Sécurité 48 V** | Sony Spresense Always-On (`JP1 = 3,3 V`, `A0` `0-5 V` `15k/1k`, front `5 Hz` `D12`, grâce `60 s`, `D2 -> Pin 2` `< 1 ms`), **Contacteur DC `100-135 A`** (`TE/Kilovac LEV100 / EVC135`) + E-Stop NC sur bobine `12 V` + précharge `D10` + **Chopper `57-58 V`** | Réaction `< 1 ms` indépendante de Linux, coupure puissance sans éteindre la Jetson et protection `< 60 V` pour `RS-04` et `DROK` | `STUDY_Watchdog_Robot.md`, `FINAL_CONSOLIDE_02` (§2.2, §2.3), `FINAL_Solenoids_Wiring.md` |
| **Motorisation QDD & Mains** | 27 actionneurs RobStride `48 V` (`15-60 V` admissible, `RS-01` 36 V exclu) + 16 servos Feetech `STS3250`/`HL-3915` (`12 V` SCServo TTL via `ESP32-S3` + `Waveshare 25514`) | Réversibilité (backdrivability), contrôle d'impédance sans capteur d'effort externe sur les membres et grip continu `140 N` sur les mains | `STUDY_Motorisation_QDD_RobStride.md`, `FINAL_CONSOLIDE_00`, `FINAL_Liste_Achats_BOM.md` |

---

## 1. Vérification des Calculs Clés

### 1.1 Bus CAN et Cervelet

1. **Saturation du bus CAN 2.0B à 1 Mbps sur 6 moteurs à 1 kHz**
   * **Sources :** `FINAL_CAN_Bus_Topology.md` (§2), `STUDY_Electronique_Historique.md` (§2).
   * **Calcul déclaré :** `6 moteurs * 1 000 Hz * 130 bits/trame = 780 kbps = 78 %` de charge sur un bus à `1 Mbps`.
   * **Recalcul physique (bidirectionnel) :** Les actionneurs RobStride en boucle MIT émettent **une trame de retour (RX)** pour chaque trame de commande (TX), soit `2` trames étendues 29 bits par moteur et par cycle (`128 à 150 bits` avec bit-stuffing) :
     * TX seul à `1 kHz` : `6 * 1 000 * 130 = 780 kbps` (`78 %`).
     * TX + RX à `1 kHz` (`130 bits/trame`) : `6 * 2 * 1 000 * 130 = 1 560 kbps` (**156 % de saturation**).
     * TX + RX à `1 kHz` (`150 bits/trame` avec stuffing) : `6 * 2 * 1 000 * 150 = 1 800 kbps` (**180 % de saturation**).
     * TX + RX à `500 Hz` : `6 * 2 * 500 * 130 = 780 kbps` (`78 %`, montant à `900 kbps = 90 %` à `150 bits/trame`) -> avec les marges réelles (`280 à 320 µs` par paire avec inter-frame space), `6` moteurs à `500 Hz` donnent **`79-96 %` : non admissible** en CAN 2.0B.
   * **Hypothèse implicite :** Le calcul des documents ne prenait en compte que la moitié du trafic (TX seul). En CAN 2.0B à `1 Mbps`, la boucle à `1 kHz` sur 6 moteurs est **physiquement impossible**.
   * **Statut & Criticité :** ✅ **RÉSOLU (25/11/2026)** — Sur Teensy 4.1 + SK Pang Triple CAN, seuls les 2 ports `CAN3` sont CAN-FD (`4` bus CAN 2.0B + `2` bus CAN-FD au total). Architecture recalée à **`500 Hz`** (jambes + taille), **`250 Hz`** (bras) et **`100 Hz`** (cou) pour une politique RL à `50 Hz` sur Jetson, avec répartition **`4 / 4 / 5 / 6 / 6 / 2`** des `27` moteurs (charge max `70 %` typique / `80 %` pire cas en CAN 2.0B ; procédure d'identification variante CAN-FD ajoutée au backlog). Voir [FINAL_CONSOLIDE_02_Electronique_et_Energie.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/02_Electronique_et_Energie/FINAL_CONSOLIDE_02_Electronique_et_Energie.md) §2.1.

2. **Contradiction architecturale CAN/USB et omission du 27e moteur (`Waist Yaw RS-06`)**
   * **Sources :** `FINAL_CAN_Bus_Topology.md` (§2-§3), `FINAL_CONSOLIDE_02` (§1-§3), `STUDY_Electronique_Historique.md` (§2), vs `FINAL_CONSOLIDE_00` (§2.1).
   * **Vérification du comptage :**
     * Topologie historique documentée : `2 (Cou) + 6 (Bras G) + 6 (Bras D) + 6 (Jambe G) + 6 (Jambe D) = 26 moteurs` (sans Waist Yaw).
     * Inventaire réel acquis (`FINAL_CONSOLIDE_00`) : `2 (Cou) + 12 (Bras) + 1 (Waist Yaw RS-06) + 12 (Jambes) = 27 moteurs RobStride`.
     * Architecture Teensy 4.1 : `2` cartes x `3` ports = **`4` bus CAN 2.0B + `2` bus CAN-FD disponibles** (contre `5` bus listés précédemment sur `InnoMaker + 4x CANable`), tandis que `FINAL_CONSOLIDE_02` (§3) conservait `CANable Pro x4`, `InnoMaker` et `câbles CANable` dans la BOM embarquée. De même, `U2D2 x2` (Dynamixel) restait dans `FINAL_CAN_Bus_Topology.md` alors que les mains utilisent `ESP32-S3 + Waveshare 25514` pour `16x Feetech`. *(Note : `2 + 1 = 3` moteurs à `1 kHz` sur le bus Cou donnerait `78-96 %` en `TX+RX`, et non `39 %` qui correspondait au `TX` seul.)*
   * **Statut & Criticité :** ✅ **RÉSOLU (25/11/2026)** — `Waist Yaw RS-06` affecté sur `CAN3 Lower` avec les `4` moteurs de cheville (`5` moteurs à `500 Hz`, `70 %` typique / `80 %` pire cas en CAN 2.0B, ou `~36-40 %` en CAN-FD `5 Mbps`) ; `CANable` / `InnoMaker` (relégués aux outils de banc) et `U2D2` purgés des documents Niveau 1 (`FINAL_CONSOLIDE_02` V1.1, `FINAL_CAN_Bus_Topology.md` V1.1, `FINAL_Liste_Achats_BOM.md`) ; `STUDY_Electronique_Historique.md` conservé en historique.

---

### 1.2 Chaîne de Sécurité, Batterie et Watchdog

3. **Pont diviseur batterie (`150 kOhm / 10 kOhm`) et bug de conversion ADC (`5,0 V` vs `3,3 V`)**
   * **Sources :** `STUDY_Watchdog_Robot.md` (§2-§3, lignes 66-70 & 101-117), `FINAL_CONSOLIDE_02` (§2, §5.1, §6 n°8).
   * **Calcul matériel vérifié :**
     * Ratio : `(R1 + R2) / R2 = (150 000 + 10 000) / 10 000 = 16,0`.
     * `V_out = V_bat / 16` : à `39,0 V` (seuil bas 13S) -> `2,438 V` ; à `46,8 V` (nominal) -> `2,925 V` ; à `54,6 V` (pleine charge) -> **`3,413 V`** ; à `55,0 V` -> **`3,438 V`** ; en pic régénératif à `58,0 V` -> **`3,625 V`**.
   * **Défaut 1 (Surtension ADC) :** `FINAL_CONSOLIDE_02` (§5.1) impose impérativement le jumper Spresense Extension Board sur **`3,3 V`** pour ne pas détruire les broches du Teensy 4.1. Or `V_out` dépasse `3,3 V` dès `V_bat > 52,8 V` (`3,413 V` en fin de charge normale `54,6 V`), saturant l'ADC et exposant l'entrée analogique `A0`.
   * **Défaut 2 (Bug logiciel C++) :** Dans `STUDY_Watchdog_Robot.md` (ligne 114), le code calcule `vOut = (raw * 5.0) / 1023.0` (référence `5,0 V`) sur une carte configurée à `3,3 V`, introduisant une erreur de `+51,5 %` (`5,0 / 3,3 = 1,5152`). Au seuil critique réel `V_bat = 39,0 V` (`V_out = 2,438 V`, `raw = 756`), le firmware lit **`59,12 V`** -> **la protection décharge profonde ne se déclenche jamais !** (De plus, sur la Spresense, il faut aussi vérifier la plage native du CAN sur `A0` de l'Extension Board : `3,3 V` vs `5,0 V` selon le cavalier `CN1` et le pont de mesure embarqué).
   * **Recalcul dimensionnement sûr :** Avec `R1 = 180 kOhm, R2 = 10 kOhm` (`ratio = 19,0`), `54,6 V -> 2,874 V` et `60,0 V -> 3,158 V` (avec `R1 = 200 kOhm, R2 = 10 kOhm`, `ratio = 21,0` -> `54,6 V -> 2,600 V` et `60,0 V -> 2,857 V`), protégé par Zener `3,3 V` + condensateur de filtrage `100 nF` sur `A0` et constante `3,3 V` dans le code.
   * **Statut & Criticité :** ✅ **RÉSOLU (06/12/2026)** — Vérification datasheet Sony `CXD5602PWBEXT1` : `JP1` (`3,3 V`) ne régit que les GPIO numériques ; les entrées analogiques `A0..A5` intègrent un diviseur interne câblé en dur pour **`0 - 5,0 V`** (`analogRead()` reste donc sur échelle **`5,0 V`** ; `3,3 V` en C++ aurait causé `-34 %` d'erreur !) avec une impédance d'entrée de **`~72 kOhm`** sur `A0..A3`. Pont remplacé par **`R1 = 15 kOhm` (`1 %, 0,5 W`) / `R2 = 1,0 kOhm` (`1 %, 0,25 W`)** + **Zener `4,7 V` (`0,5 W`)** + **`100 nF`** sur `A0` (`R2_eff = 986,30 Ohm`, `K_eff = 16,2083` compensé en C++, `54,6 V -> 3,37 V`, `39,0 V -> 2,41 V`). Voir [STUDY_Watchdog_Robot.md](./STUDY_Watchdog_Robot.md) (§2-§3).

4. **Logique défaillante du Watchdog Heartbeat sur niveau statique `HIGH`**
   * **Sources :** `STUDY_Watchdog_Robot.md` (§3, lignes 151-162).
   * **Code analysé :** `if (digitalRead(PIN_HEARTBEAT) == HIGH) { lastHeartbeat = millis(); }` avec `WATCHDOG_TIMEOUT = 5000 ms`.
   * **Vérification :** Si la Jetson subit un gel système (kernel panic ou blocage logiciel) au moment où sa broche GPIO est à l'état `1` logique (`HIGH`), `PIN_HEARTBEAT` reste figée à `HIGH`, `lastHeartbeat` est réinitialisé toutes les `100 ms` et le watchdog ne se déclenchera **jamais**.
   * **Statut & Criticité :** ✅ **RÉSOLU (06/12/2026)** — Firmware C++ réécrit dans [STUDY_Watchdog_Robot.md](./STUDY_Watchdog_Robot.md) (§3) : détection par interruption matérielle `attachInterrupt(..., CHANGE)` sur signal carré `5 Hz` (`Pin D12`), fenêtre de grâce boot Jetson **`60 s`** (`BOOT_GRACE_MS`), réflexe Damping immédiat (`D2 -> Teensy Pin 2`) suivi après `300 ms` de l'ouverture du contacteur DC (`D13`) **en maintenant la Jetson alimentée** (logs/SSH préservés).

5. **Inadéquation matérielle du Switch `BTS50085` et erreur de topologie E-Stop**
   * **Sources :** `FINAL_CONSOLIDE_02` (§2, §5.2 étape 9), `STUDY_Watchdog_Robot.md` (§2, lignes 71-75), `STUDY_Electronique_Historique.md` (§4.2, §4).
   * **Vérification composants & topologie :**
     * `FINAL_CONSOLIDE_02` décrit un `BTS50085` de `100 V, 5 A` comme interrupteur principal 48 V des moteurs et de la Jetson. En fiche technique Infineon, le `BTS50085-1TMA` est un PROFET haute-côté limité à **`58 V` max absolu (`V_bb` max)** et `~44 A` nominal : il est sous-dimensionné en courant face au fusible principal `80 A` (et aux `2x 50 A` des jambes) et sans marge face aux pics régénératifs (> `58 V`) au-delà d'une batterie `13S` à `54,6 V`.
     * Sur le schéma `STUDY_Electronique_Historique.md` (lignes 90-98 et 517), le bouton **E-Stop** est câblé **entre le fusible principal `80 A` et le busbar central**, d'où partent aussi les convertisseurs `48V->19V` (Jetson) et `48V->5V` (Spresense). Dans cette topologie, appuyer sur l'E-Stop coupe **aussi** la Jetson et la Spresense, en contradiction avec la spécification (*"coupure alimentation moteurs, PAS Jetson"*).
   * **Statut & Criticité :** ✅ **RÉSOLU (06/12/2026)** — Architecture scindée en **Branche A (`48 V Logique Always-On`, fusible `10 A`, en amont)** et **Branche B (`48 V Puissance`, fusible `80 A`, en aval)**. `BTS50085` remplacé par un **contacteur DC hermétique `100-135 A`** (`TE/Kilovac LEV100A4ANG` ou `TE AMP+ EVC135`), bobine `12 V` pilotée en série par `E-Stop NC` ET `Spresense D13`, avec précharge `D10` (`22-47 Ohm 25 W`) + `XT90-S` + **chopper régénératif réglé à `57-58 V`** (`Discharge Module V1.0` écarté car déclenchement trop haut à `64 +/- 0,5 V` vs `60 V` max `RS-04` / `DROK`). Voir [FINAL_CONSOLIDE_02_Electronique_et_Energie.md](./FINAL_CONSOLIDE_02_Electronique_et_Energie.md) (§2.2).

6. **Batterie 13S vs 12S, bilan énergétique (`468 Wh` vs `480 Wh`) et BMS `30 A`**
   * **Sources :** `STUDY_Batterie_NMC.md` (§1-§3), `FINAL_CONSOLIDE_02` (§1-§2), `STUDY_Electronique_Historique.md` (§4.2), vs `STUDY_Motorisation_QDD_RobStride.md` (§2.1), `STUDY_Watchdog_Robot.md` (ligne 8).
   * **Recalcul batterie 13S Li-ion NMC :**
     * Tension nominale : `13 * 3,6 V = 46,8 V` ; pleine charge : `13 * 4,2 V = 54,6 V` ; coupure basse (`3,0 V/cellule`) : `39,0 V`.
     * Énergie réelle 1 pack `10 Ah` : `46,8 V * 10 Ah = 468 Wh` (les documents affichent `480 Wh` calculés à `48 V`, soit un léger écart de `+2,5 %`). Avec 80 % de profondeur de décharge utile (`374 Wh`), l'autonomie pour 1 pack est de **`~75 min` à `300 W`**, **`~45 min` à `500 W`**, **`~28 min` à `800 W`**.
     * Traces résiduelles `12S` dans `STUDY_Motorisation_QDD_RobStride.md` (`50,4 V`) et `STUDY_Watchdog_Robot.md` (ligne 8) : écart nominal `-7,69 %` (`43,2 V` vs `46,8 V`), mais la limite `54,6 V` (13S) + surtensions régénératives confirme bien l'élimination du `RS-01` (`48 V max`) au profit des `RS-02..RS-10P` (`60 V max`).
   * **Incohérence BMS :** Le BMS prototype spécifié à **`30 A continu / 50 A pic`** dans `FINAL_CONSOLIDE_02` (§2-§3) est inférieur au fusible principal (`80 A`) et à un seul tronc de jambe (`50 A`) -> il coupera intempestivement le robot complet dès qu'une jambe et un bras solliciteront plus de `1,4 kW` instantanés (chute immédiate du bipède).
   * **Statut & Criticité :** ✅ **RÉSOLU — Contrat d'interface figé (06/12/2026)** — Traces `12S` purgées des documents Niveau 1/2 actifs (`STUDY_Motorisation_QDD_RobStride.md`, `STUDY_Watchdog_Robot.md`, `DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md`). Conformément à la décision projet de différer l'achat des batteries (~1 an, veille batteries solides / semi-solides), le **contrat d'interface obligatoire** est figé : fenêtre **`39,0 - 54,6 V`**, **BMS `>= 50 A` continu / `>= 100 A` pic** (abrogeant `30 A`), `XT90-S` / `SB50`, et logeabilité dans les `2` paniers `128,9 x 76,5 x 105 mm`.

---

### 1.3 Rails Secondaires, Câblage Puissance et Actionneurs

7. **Sous-dimensionnement du fusible Tronc Logique (`5 A`) face à la puissance des convertisseurs**
   * **Sources :** `FINAL_Distribution_Arbre.md` (§1), `FINAL_Bilan_Tensions.md` (§1), `STUDY_Electronique_Historique.md` (§4.1 & §4.2).
   * **Recalcul de puissance et courant côté 48 V (rendement buck `eta = 0,90`) :**
     * Puissance cumulée maximale des 4 rails : `95 W (19 V) + 120 W (12 V Log.) + 240 W (12 V Pwr) + 25 W (5 V) = 480 W`.
     * Courant 48 V si tous les bucks étaient sur ce départ : `480 / (46,8 * 0,90) = 11,40 A` (et **`13,68 A`** à `39,0 V`).
     * Même sur le périmètre `Logique` (`19 V 95 W + 12 V Logique 120 W + 5 V 25 W = 240 W`) : `I_48V = 240 / (46,8 * 0,90) = 5,70 A` (et **`6,84 A`** à `39,0 V`) -> **dépasse le fusible `5 A`** !
     * Si seuls `19 V + 5 V` (`120 W`) sont sur le tronc Logique (`12 V Logique` alimenté séparément) : `I_48V = 2,85 A` à `46,8 V` (`3,42 A` à `39,0 V`), mais la marge sous `5 A` reste faible face aux appels capacitifs à l'allumage (inrush).
   * **Statut & Criticité :** ✅ **RÉSOLU (06/12/2026)** — Départ **Branche A `48 V Logique Always-On`** passé à **`10 A`** (`16-18 AWG`) en amont du contacteur dans [FINAL_Distribution_Arbre.md](./Power_Distribution/FINAL_Distribution_Arbre.md), [FINAL_Bilan_Tensions.md](./FINAL_Bilan_Tensions.md) et [FINAL_CONSOLIDE_02_Electronique_et_Energie.md](./FINAL_CONSOLIDE_02_Electronique_et_Energie.md).

8. **Bilan Thermique Statique RS-03 vs RS-04 et distinction Courant de Phase vs Courant Bus DC**
   * **Source :** `STUDY_Motorisation_QDD_RobStride.md` (§2.1).
   * **Recalcul à couple statique `T = 20,6 N.m` (posture fléchie) :**
     * `RS-03` (`R = 0,39 Ohm`, `Kt = 2,36 N.m/A`) : `I_q = 20,6 / 2,36 = 8,73 A` (doc `~8,5 A`) -> `P = 0,39 * 8,73^2 = 29,71 W` (avec `8,5 A` : `28,18 W`, doc `~28 W`).
     * `RS-04` (`R = 0,16 Ohm`, `Kt = 2,10 N.m/A`) : `I_q = 20,6 / 2,10 = 9,81 A` (doc `~9,5 A`) -> `P = 0,16 * 9,81^2 = 15,40 W` (avec `9,5 A` : `14,44 W`, doc `~14,5 W`).
   * **Hypothèse non explicitée & clarification physique :**
     * La formule suppose une résistance équivalente monophasée compatible avec `P = R * I^2` (si `R` est une résistance phase-à-phase, la puissance Joule triphasée réelle peut différer selon la convention `I_q`).
     * Ces `9,81 A` sont le **courant de phase Q-axis**, et non le courant DC tiré sur la batterie `48 V`. À vitesse nulle (`0 rpm`), 4x `RS-04` dissipent `4 * 15,40 = 61,6 W` de pertes Joule, soit seulement `61,6 / 46,8 ~ 1,32 A` tirés sur le bus batterie (+ pertes ESC).
   * **Statut & Criticité :** 🟠 **OUVERT — Essai atelier requis** — L'arithmétique et la lecture datasheet (`Manuels/RS04User Manual260713.pdf` p. 11 & 26) sont validées, mais la mesure thermique réelle en atelier (thermocouple sur les flasques CNC `7075-T6` pendant `10 min` debout `< 55 deg C`) reste à exécuter.

9. **Chutes de tension cuivre (`< 0,2 V`), `12 AWG` absent de la BOM et connecteurs `XT30` sur `RS-04`**
   * **Sources :** `FINAL_Distribution_Arbre.md` (§1-§2), `FINAL_CONSOLIDE_02` (§3-§4), `STUDY_Electronique_Historique.md` (§4, §4b), `FINAL_Liste_Achats_BOM.md` (§2).
   * **Recalcul exact (`rho_Cu = 0,0172 Ohm*mm^2/m`, longueur boucle aller + retour `2 * L`) :**
     * Tronc Jambe `12 AWG` (`3,31 mm^2`, `L = 0,30 m`, `I = 50 A`) : `R = 3,12 mOhm`, `dV = 0,156 V`, `P = 7,79 W` -> conforme `< 0,2 V`, **MAIS le `12 AWG` n'apparaît dans aucune ligne d'achat des BOM !**
     * Tronc Bras `14 AWG` (`2,08 mm^2`, `L = 0,40 m`, `I = 30 A`) : `R = 6,62 mOhm`, `dV = 0,198 V`, `P = 5,95 W` -> juste à la limite `0,2 V`.
     * Genou `RS-04` `14 AWG` (`L = 0,60 m`) : à `22 A` (`dV = 0,218 V`, `4,80 W`) acceptable ; en revanche, si un pic moteur atteint `90 A` (affirmé dans `STUDY_Electronique_Historique.md` ligne 491 vs `22 A crête` ligne 736), `dV = 0,893 V`, `P = 80,4 W` et le **connecteur XT30** (`STUDY_Electronique_Historique.md` lignes 610/624/699, limité à `15 A` continu / `30 A` court terme) fond !
     * Cheville `RS-03` `18 AWG` (`0,823 mm^2`, `L = 0,80 m`, `I = 15 A` crête) : `R = 33,44 mOhm`, `dV = 0,502 V`, `P = 7,52 W` -> **dépasse le seuil `< 0,2 V`** revendiqué en simulation `FINAL_CONSOLIDE_02` (§4).
   * **Statut & Criticité :** ✅ **RÉSOLU (06/12/2026)** — `12 AWG` (`3 m`) et `16 AWG` (`4 m`, réduisant `dV` chevilles à `~0,31 V`) ajoutés dans `FINAL_Distribution_Arbre.md`, `FINAL_CONSOLIDE_02` (§2-§3) et `FINAL_Liste_Achats_BOM.md`. Levée de l'ambiguïté `RS-04` via [RS04User Manual260713.pdf](../Manuels/RS04User%20Manual260713.pdf) (p. 11 & 15) : `90 Apk` est le courant de phase (courant bus DC `~11 A` nom. / `~31 A` pic `<= 3 s`), confirmant le connecteur natif `AMASS XT30` (`XT30APW-M`).

10. **Bilan courant Mains (Feetech acquis vs ancien calcul Dynamixel) et architecture Buck `12 V`**
    * **Sources :** `FINAL_Bilan_Tensions.md` (§2), `STUDY_Electronique_Historique.md` (§4.1), `FINAL_CONSOLIDE_02` (§2), vs `FINAL_Liste_Achats_BOM.md` (§2-§5.1) et `AUDIT_ETUDE_Bras_et_Mains.md` (§1.8, §2).
    * **Recalcul :**
      * Ancien chiffrage conservé dans `02/` : `16 * 1,14 A = 18,24 A` (`~18,2 A` Dynamixel `XC430/XC330`) derrière 1 buck unique `20 A`.
      * Matériel réel acquis (2 mains D-Hand Hybrid = `10x STS3250 + 6x HL-3915`) : `2 * 8,5 A = 17,0 A` nominal (`204 W`), **`2 * 12,0 A = 24,0 A` en grip soutenu (`288 W`)**, et jusqu'à `51 A` (`612 W`) en blocage sans bridage firmware. Un buck central unique `20 A` serait en surcharge dès un grip simultané des deux mains.
      * Solution déjà réceptionnée dans `FINAL_Liste_Achats_BOM.md` : **`2x DROK 48V->12V 25 A` (1 par bras = `50 A` cumulés, `300 W/bras`, protégés par `PTC 15 A`)**.
    * **Statut & Criticité :** ✅ **RÉSOLU (06/12/2026)** — `FINAL_Bilan_Tensions.md` et `FINAL_CONSOLIDE_02` mis à jour : `Dynamixel` / `U2D2` et buck central unique `20 A` purgés au profit des **`2x DROK 48V->12V 25 A IP67` (`30-60 VDC`, `✅ Reçus`) + `2x PTC 15 A`** et `XIAO ESP32-S3 + Waveshare 25514`.

11. **Oubli de 3 moteurs (`RS-06` + `2x RS-10P`) dans les métrés câbles `18 AWG`**
    * **Source :** `STUDY_Electronique_Historique.md` (§4b, lignes 761-787).
    * **Vérification des sommes :**
      * `14 AWG` : `2*0,5 + 2*0,3 + 2*0,6 = 2,8 m` (`+30 % = 3,64 m` -> bobine `5 m` suffisante pour les 6 `RS-04`, hors troncs `14 AWG` bras qui consomment ~`0,8 m` additionnels -> `4,44 m / 5 m`, marge très serrée).
      * `18 AWG` : `2*0,4 + 2*0,8 + 2*0,55 + 2*0,7 + 2*0,55 + 4*0,25 + 4*0,65 = 9,6 m` (`+30 % = 12,48 m`), MAIS ce décompte porte sur **`18` moteurs (`18 + 6 = 24`)**, alors que le robot complet compte **`27` moteurs RobStride** (il manque `1x Waist Yaw RS-06` + `2x RS-10P` supination avant-bras, et le coude est toujours noté `RS-06` au lieu de `RS-03`).
    * **Statut & Criticité :** ✅ **RÉSOLU (06/12/2026)** — Métrés et `JST-GH` (`27` sets) réalignés sur les `27` moteurs réels dans `FINAL_CONSOLIDE_02` (§3) et `FINAL_Distribution_Arbre.md` (§2, incluant `16 AWG` chevilles et `15 A` Waist `RS-06`). *(Note : `STUDY_Electronique_Historique.md` reste figé comme archive de genèse.)*

12. **Solénoïdes de tête `LEX-SOLEN-04` (`1,2 A` vs `2 A`) et banc Wanptek (`4,63 A <= 5 A`)**
    * **Sources :** `FINAL_Solenoids_Wiring.md` (§1-§2), `FINAL_Bilan_Tensions.md` (§2), `STUDY_Electronique_Historique.md` (§4.4 & §6).
    * **Recalcul :**
      * Solénoïdes : `2 * 0,6 A = 1,2 A` (`14,4 W` à `12 V`) -> provision de `2 A` dans `FINAL_Bilan_Tensions.md` valide (`+67 %` de marge). **Toutefois**, le schéma ASCII de `FINAL_Solenoids_Wiring.md` (lignes 33-49) représente les deux solénoïdes et leurs deux diodes `1N4007` en cascade verticale ambiguë ressemblant à un montage série alors que le texte impose un branchement parallèle.
      * Banc Wanptek avant-bras : `2,0 + 1,0 + 0,8 + (12 V * 3 A / 48 V / 0,90) = 2,0 + 1,0 + 0,8 + 0,83 = 4,63 A <= 5,0 A` (calcul mathématique juste, mais à actualiser pour refléter `RS-03 + RS-10P + RS-00` + servos Feetech).
    * **Statut & Criticité :** 🟡 **SCHÉMA CORRIGÉ / USAGE GELÉ POUR ARBITRAGE (06/12/2026)** — Le schéma ASCII ambigu de [FINAL_Solenoids_Wiring.md](./Schemas_Cablage/FINAL_Solenoids_Wiring.md) a été remplacé par le blueprint vectoriel explicite [cablage_solenoides_parallele_d4184.svg](./Schemas_Cablage/media/cablage_solenoides_parallele_d4184.svg) (montage strictement parallèle `12 V`, diodes `1N4007` ou `SS34`). Toutefois, suite à [STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md](../01_Mecanique_et_Chassis/Tete_et_Cou/STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md) (§2 : masse réelle `45 g` pièce, force `0,39 N`, jeu radial `0,3-0,5 mm`), l'intégration mécanique en blocage tête et l'achat des `2x 1N4007` dédiés sont **gelés** (`⏸️`) en attente d'une étude d'arbitrage (essais Vague 1 `MIT` + butée `EPDM`), tandis que les `2x LEX-SOLEN-04` et **`6x` modules monocanal `D4184 (AOD4184 + PC817)` (`0-40 VDC`)** restent inventoriés **✅ en stock atelier** (ces `D4184` pouvant être recyclés en `12 V` sur la bobine du contacteur `D13` ou des auxiliaires `12-24 V`, jamais sur `48 V`).

---

## 2. Carte des Dépendances Inter-Membres

* **[Masse batterie 13S (`2,3-4,6 kg`) & support central]** -> **[01 Torse & Bassin]** -> Impacte directement le CoG torse (`Z = 1290 mm`), le moment d'arrêt d'urgence E-Stop (`140 N.m`) calculé en FEA et le dimensionnement de l'interface batterie (`M4x18`, aimants quick-swap).
* **[27 actionneurs RobStride à arbres pleins sans perçage traversant + lacet Waist `+/- 80 deg` / `+/- 95 deg`]** -> **[01 Torse & Bassin]** -> Tous les harnais 48 V et CAN-FD traversant le Waist doivent contourner le `RS-06` par le corridor ventral ouvert en U (`45 x 20 mm`) avec boucle de service libre (`150-200 mm`), torsion linéique `<= 0,6-1,0 deg/mm` et rayon de courbure `>= 10 * D_cable`.
* **[Migration vers 2x Teensy 4.1 Triple CAN FD (6 bus) via USB/Ethernet]** -> **[03 Intelligence & Logiciel]** -> Rend caducs les anciens pilotes directs `SocketCAN / gs_usb` de la Jetson (`kbot_motor_control`) et impose un protocole temps réel Jetson <-> Teensy.
* **[Cavalier GPIO Spresense bloqué sur `3,3 V` pour protéger les Teensy 4.1]** -> **[02 Chaîne ADC & 04 Perception]** -> Rend le diviseur batterie `150 kOhm / 10 kOhm` critique au-delà de `52,8 V` et impose de vérifier les niveaux logiques de tous les périphériques I2C/UART reliés à la Spresense.
* **[Pertes Joule statiques `15,4 W / RS-04` (hanches/genoux)]** -> **[01 Jambes & Torse]** -> Exige un contact thermique franc sur les brides/plaques usinées CNC `7075-T6` pour éviter la dérive thermique et l'activation de la protection moteur.
* **[Alimentation `2x DROK 25 A` + `ESP32-S3` + `Waveshare 25514` sur chaque bras]** -> **[01 Bras & Mains]** -> Impose l'intégration physique de ces 3 modules dans les ~200 mm d'avant-bras (remplace le buck central `20 A` et les `U2D2`).
* **[Budget courant USB & `12 V Logique` (OAK-D ~900 mA, ReSpeaker ~300 mA, L2 futur 0,5-1 A, 2x Teensy, Spresense)]** -> **[03 Jetson & 04 Perception]** -> Nécessite un hub USB alimenté dédié `>= 3-5 A @ 5 V` (via `12 V Logique`) pour éviter les déconnexions USB en charge IA/audio.
* **[Capacité BMS batterie (`30 A` prototype vs `>= 50-100 A` dynamique)]** -> **[01 Jambes & 03 Locomotion RL]** -> Limite directement les accélérations admissibles, les gains `Kp/Kd` et l'enveloppe de couple dynamique autorisée avant coupure BMS.
* **[Nombre de canaux analogiques nécessaires (`8 FSR + V_bat + thermistances >= 13`) vs `6 ADC` Spresense]** -> **[01 Pieds & 04 Équilibre]** -> Impose soit le regroupement matériel 2x2 des FSR par pied, soit l'ajout d'un multiplexeur I2C (`ADS1115`).
* **[Ligne d'interruption matérielle `Spresense D2 -> Teensy Pin 2` (`< 1 ms`)]** -> **[03 Contrôle / Locomotion]** -> Permet le passage instantané des 27 moteurs en mode amorti (Damping) lors d'une chute ou perte heartbeat sans attendre la boucle Linux de la Jetson.

---

## 3. Manques Critiques & Incertitudes

1. ✅ **RÉSOLU (25/11/2026) — Double architecture CAN non réconciliée & omission de `Waist Yaw RS-06`**
   * *Contexte :* Coexistence dans le même dossier de `2x Teensy 4.1 Triple CAN FD` (`FINAL_CONSOLIDE_02`), `1x InnoMaker + 4x CANable Pro` (`FINAL_CAN_Bus_Topology.md`) et `2x U2D2 Dynamixel` (`STUDY_Electronique_Historique.md`), avec seulement 26 moteurs routés sur 27 réels.
   * *Risque (levé) :* Câblage réel incompatible avec le logiciel embarqué, harnais Waist non routé sur un bus CAN dédié, perte de temps en atelier.
   * *Action réalisée :* [FINAL_CAN_Bus_Topology.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/02_Electronique_et_Energie/Bus_de_Donnees/FINAL_CAN_Bus_Topology.md) (V1.1) et [FINAL_CONSOLIDE_02_Electronique_et_Energie.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/02_Electronique_et_Energie/FINAL_CONSOLIDE_02_Electronique_et_Energie.md) (V1.1, §2.1) alignés sur les `27` RobStride (`4 / 4 / 5 / 6 / 6 / 2`, `Waist RS-06` sur `CAN3 Lower`), avec purge de `CANable` (outil de banc) et `U2D2`.

2. ✅ **RÉSOLU (06/12/2026) — Protection freinage régénératif (`57-58 V`) & circuit de précharge (`D10` + `XT90-S`)**
   * *Décision :* L'inspection de [Discharge Module User Manual V1.0.pdf](../Manuels/Discharge%20Module%20User%20Manual%20V1.0.pdf) (p. 3) montre un déclenchement fixe à `64 +/- 0,5 V` en mode `48 V`, incompatible avec les `60 V` max des `RS-04` et `DROK`. Un **chopper régénératif réglable calibré à `57-58 V`** (`3-5 Ohm / 200-300 W` + TVS `58-60 V`), une résistance de précharge `22-47 Ohm / 25 W` (`D10`) et `XT90-S` sont intégrés à `FINAL_CONSOLIDE_02` (§2.2, §3) et `FINAL_Liste_Achats_BOM.md`.

3. ✅ **RÉSOLU (06/12/2026) — Saturation des 6 entrées ADC de la Spresense & impédance `A0`**
   * *Décision (révisée `06/12/2026` après inventaire aimants)* : `V_bat` maintenu direct sur `A0` (`0-5,0 V`, pont `15 kOhm / 1 kOhm` + Zener `4,7 V` + `100 nF`, `K_eff = 16,2083`), températures `RS-04` lues par télémétrie CAN (`0x3006` / Type 2), et **`BMI270` (`0x68`) seul sur le bus I2C Spresense** (`A1..A5` libres). Suite à la confirmation de la facture Supermagnete `10-677395` du `31/05/2026` (`40x S-08-03-N` `Ø 8 x 3 mm` + `20x WowRobo` en stock), les capteurs plantaires basculent définitivement sur **`8x WowRobo eFlesh` + `2x XIAO ESP32-S3` + `2x TCA9548A`** via Hub USB, supprimant l'achat des `8x FSR 402 + 2x ADS1115`.

4. ✅ **RÉSOLU (06/12/2026) — Références industrielles DC-DC & coupure puissance (`>= 67-75 VDC`)**
   * *Décision :* Ancien `Mean Well DDR-15G-5` (`36 V max`, dangereux) remplacé par **`Mean Well DDR-30L-5`** / **`DDR-15L-5`** (`18-75 VDC`), rail `12 V` Logique spécifié en **`Mean Well DDR-120C-12`** (`33,6-67,2 VDC`) / **`DDR-60L-12`** (`18-75 VDC`), `BTS50085` remplacé par **`TE/Kilovac LEV100A4ANG` / `TE AMP+ EVC135`**, et vérification physique du buck `48 -> 19 V` déjà en stock (`V_in_max >= 60-75 VDC`) inscrite au backlog atelier.

5. ✅ **RÉSOLU (06/12/2026) — `12 AWG` / `16 AWG` ajoutés en BOM & courant crête `RS-04` clarifié**
   * *Décision :* `12 AWG` (`3 m`) et `16 AWG` (`4 m`) intégrés à `FINAL_CONSOLIDE_02`, `FINAL_Distribution_Arbre.md` et `FINAL_Liste_Achats_BOM.md`. `RS04User Manual260713.pdf` confirme `90 Apk` phase vs `~31 A` crête DC (`<= 3 s`) et le connecteur natif `AMASS XT30`.

6. ✅ **RÉSOLU (06/12/2026) — Statut honnête des fichiers CAO dans `FINAL_CONSOLIDE_02` (§4)**
   * *Action réalisée :* Les `7` fichiers précédemment marqués `✅ Modélisé` sans exister dans `Exports_CAO_DBot/` ont été repassés en `⏳ À modéliser / exporter (Torse-123)` dans `FINAL_CONSOLIDE_02` (§4).

7. ✅ **RÉSOLU (06/12/2026) — Restauration de l'isolation galvanique `2,5 kV` sur les `2x Teensy 4.1`**
   * *Décision :* Ajout de **`2x` isolateurs USB `ADuM3160` (`2,5 kV`, `12 Mbps`)** entre le Hub USB et chaque Teensy 4.1 (bande passante suffisante pour `< 1 Mbps` utiles à `100-200 Hz`) dans `FINAL_CAN_Bus_Topology.md`, `FINAL_CONSOLIDE_02` et `FINAL_Liste_Achats_BOM.md`.

8. 🟡 **OUVERT (Essais atelier requis) — Essai physique d'échauffement `RS-04` (`15,4 W`) et test torsion faisceau CAN Waist**
   * *Contexte :* Aucun essai thermique `10 min` debout (`< 55 deg C`) ni test de tenue mécanique `+/- 95 deg` du harnais Waist n'a encore été enregistré en atelier.
   * *Action :* Exécuter le protocole de test thermique avec thermocouple + contrôle d'erreurs CAN (`candump` / compteurs `ERR` Teensy) sous mouvement cyclique du Waist.

---

## 4. Propositions d'Amélioration

| Priorité (Ratio Bénéfice / Complexité) | Proposition Chiffrée & Action Concrète | Impact Technique & Gains Attendus |
| :--- | :--- | :--- |
| **1. Très Haut / Faible** *(Réalisé — 06/12/2026)* | **Corriger le diviseur batterie et le firmware Spresense** (`STUDY_Watchdog_Robot.md`) : pont basse impédance `15 kOhm / 1 kOhm` (`1 %`, compensant `R_in = 72 kOhm` sur `A0` natif `0-5 V`, `K_eff = 16,2083`) + Zener `4,7 V` + `100 nF`, détection heartbeat `5 Hz` sur **front (`CHANGE`)** et grâce boot `60 s`. | Élimine 100 % du risque de surtension/dérive ADC et restaure coupure `< 39,0 V` et watchdog anti-freeze Jetson. |
| **2. Très Haut / Faible** *(Réalisé — 06/12/2026)* | **Réconcilier un schéma unique Module 02 aligné sur le stock réel** (`FINAL_CONSOLIDE_02` V1.2, `FINAL_CAN_Bus_Topology.md` V1.2, `FINAL_Bilan_Tensions.md`, `FINAL_Distribution_Arbre.md`) : `2x Teensy 4.1 + SK Pang`, `2x DROK 25 A ✅ Reçus + PTC 15 A`, `XIAO ESP32-S3 + Waveshare 25514`, purge `CANable / U2D2 / Dynamixel / 12S`. | Supprime toutes les contradictions inter-documents pour le câblage en atelier et unifie la base LightRAG. |
| **3. Très Haut / Moyenne** *(Réalisé — 06/12/2026)* | **Dissocier physiquement `48 V Logique Always-On` (`10 A`, amont) et `48 V Puissance` (`80 A`, aval) + Contacteur DC & Chopper `57-58 V`** : `TE/Kilovac LEV100 / EVC135` (`100-135 A`, E-Stop NC sur bobine `12 V` + `D13`), précharge `D10` (`22-47 Ohm 25 W`), `XT90-S`, chopper `57-58 V` et `Mean Well DDR-30L-5 / DDR-120C-12`. | Maintient la Jetson allumée sur E-Stop/freeze, évite les pics `> 60 V` et supprime l'arc d'allumage. |
| **4. Haut / Faible** *(Réalisé — 25/11 & 06/12/2026)* | **Segmenter les 6 bus Teensy (`4 / 4 / 5 / 6 / 6 / 2`) à `500 / 250 / 100 Hz` et isoler l'USB des Teensy** : `Waist Yaw RS-06` sur `CAN3 Lower` (`70 %` typ. / `80 %` pire cas CAN 2.0B) + **`2x` isolateurs USB `ADuM3160` (`2,5 kV`, `12 Mbps`)** devant les Teensy. | Supprime la saturation CAN 2.0B et restaure l'isolation galvanique `2,5 kV` sans brider la boucle `100-200 Hz`. |
| **5. Haut / Faible** *(Réalisé — 06/12/2026)* | **Compléter la BOM câblage, capteurs et schéma solénoïdes** : `12 AWG` (`3 m`), `16 AWG` (`4 m` chevilles `0,8 m` -> `dV ~ 0,31 V`), bascule pieds `8x WowRobo + 40x S-08-03-N` (`✅ Achetés`, supprime `FSR/ADS1115`), schéma vectoriel parallèle [cablage_solenoides_parallele_d4184.svg](./Schemas_Cablage/media/cablage_solenoides_parallele_d4184.svg). | Respecte les chutes de tension, libère les ADC Spresense (`A1..A5`) et aligne Module 02 sur Module 01 (`Pieds`). |
| **6. Haut / Moyenne** *(Contrat figé — 06/12/2026)* | **Figer le contrat d'interface Batterie `48 V` (`39,0 - 54,6 V`, BMS `>= 50 A` continu / `>= 100 A` pic, `XT90-S`)** tout en différant le choix technologique final (~1 an, fin assemblage mécanique : veille batteries solides / semi-solides). | Évite tout blocage d'architecture immédiat tout en captant les progrès de densité massique à l'échéance finale. |

---

## 5. Synthèse du Niveau de Maturité

**★★★★☆ — Architecture électrique, sécurité 48 V, bus CAN et documentation Module 02 consolidés (6/6 points bloquants levés) ; reste à exécuter les achats de sécurité, la vérification du buck 19 V en stock et les essais atelier.**

La révision du **6 décembre 2026** lève l'ensemble des `4` points bloquants restants (après la résolution des points `1` et `2` le `25/11/2026`) : la séparation physique en **Branche A Always-On (`10 A`, `Mean Well DDR-30L-5 / DDR-120C-12`)** et **Branche B Puissance (`80 A`, Contacteur DC `TE/Kilovac LEV100 / EVC135` + précharge `D10` + E-Stop NC sur bobine `12 V` + chopper `57-58 V`)**, le pont basse impédance `15 kOhm / 1 kOhm` sur `A0` (`0-5 V` natif Spresense), l'alignement des pieds sur **`8x WowRobo eFlesh` + `40x S-08-03-N` (`✅ Achetés`)**, le watchdog sur fronts `5 Hz` avec grâce boot `60 s`, l'isolation USB `2x ADuM3160` et le contrat batterie `BMS >= 50 A / 100 A` rendent le dossier prêt pour l'achat du lot sécurité/`LRS-600-48`/convertisseur Jetson et le câblage sur banc. Seuls subsistent les essais physiques d'atelier (essais thermiques `RS-04`, test torsion Waist et validation CAN-FD).

> **Mise à jour 06/12/2026 :** **6 / 6 points bloquants levés** (`25/11/2026` : points `1-2` ; `06/12/2026` : points `3-6` et `7, 9-12`). Seul le point d'essai physique atelier n°8 (`§1.3 / §3`) reste ouvert avant mise sous tension complète.
