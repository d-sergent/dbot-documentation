---
type: study
title: Étude d'Implantation Électrique Globale & Arbitrages Torse / Bassin / Membres (D-Bot V1)
subsystem: Electronique_et_Energie
status: active
superseded_by: ""
cad_source: Torse-123
cad_version: v54_assainissement
updated: 2026-12-21
depends_on:
  - ./FINAL_CONSOLIDE_02_Electronique_et_Energie.md
  - ./Power_Distribution/FINAL_Distribution_Arbre.md
  - ./Bus_de_Donnees/FINAL_CAN_Bus_Topology.md
  - ../01_Mecanique_et_Chassis/Torse_et_Bassin/SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md
  - ../01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Implantation_Interne_et_Ventilation_Torse_D-Bot.md
  - ../01_Mecanique_et_Chassis/Jambes_et_Pieds/FINAL_CONSOLIDE_Jambes_et_Pieds.md
  - ../01_Mecanique_et_Chassis/Bras_et_Mains/FINAL_CONSOLIDE_Bras_et_Mains.md
---

# Étude d'Implantation Électrique Globale & Arbitrages Torse / Bassin / Membres (D-Bot V1)

> **Statut** : Étude technique active (Niveau 2) — Référentiel décisionnel d'implantation électrique globale avant impression des platines `PA12-CF` et fabrication du faisceau.  
> **Vérité terrain CAO** : `Torse-123 v54_assainissement` (audit souverain du `2026-12-21T23:13:49`, **`17,88 kg` / `17 875,12 g`**, `682` instances, `170` réf., **`CoM = (+61,08 ; +8,40 ; 1122,02) mm`**, **`0` mock ABS**, **`11/11` supports boulonnés sans serflex**).  
> **Objet** : Consigner de manière pérenne les recommandations de placement sur l'ensemble du robot, formaliser l'obligation d'implanter les **`2x Mini-Busbars 6 bornes`** dans le haut des cuisses (`fémurs hybrides`), évaluer par le calcul les `5` arbitrages d'implantation (dont le déport des **`2x DROK 481225L`** en bas d'humérus), et valider la **faisabilité volumique des `6` zones**.

![Architecture d'Implantation Électrique Globale D-Bot](./media/architecture_implantation_electrique_globale.svg)

---

## 📑 Sommaire

- [1. Cartographie Complète de l'Existant (Membres, Tête, Torse & Bassin)](#1-cartographie-complète-de-lexistant-membres-tête-torse--bassin)
  - [1.1 Éléments Déjà Déportés dans les Membres et la Tête](#11-éléments-déjà-déportés-dans-les-membres-et-la-tête)
  - [1.2 Éléments Actuels dans le Torse et le Bassin (Vérité Terrain CAO)](#12-éléments-actuels-dans-le-torse-et-le-bassin-vérité-terrain-cao)
- [2. Règle d'Implantation Obligatoire : 2x Mini-Busbars 6 Bornes en Haut des Cuisses](#2-règle-dimplantation-obligatoire--2x-mini-busbars-6-bornes-en-haut-des-cuisses)
  - [2.1 Justification Mécanique & Emplacement Cible](#21-justification-mécanique--emplacement-cible)
  - [2.2 Alerte Calibre Impérative : 30 A Annoncés vs Fusibles Jambes 50 A](#22-alerte-calibre-impérative--30-a-annoncés-vs-fusibles-jambes-50-a)
- [3. Évaluation Chiffrée des 5 Arbitrages d'Implantation](#3-évaluation-chiffrée-des-5-arbitrages-dimplantation)
  - [3.1 Arbitrage #1 — Suppression Chopper 57-58 V, 2x RX24 100W & LRS-600-48 (Stratégie Full Batterie <= 53,2 V)](#31-arbitrage-1--suppression-chopper-57-58-v-2x-rx24-100w--lrs-600-48-stratégie-full-batterie--532-v)
  - [3.2 Arbitrage #2 — Fusibles Jambes (2x 50 A) : Tronc Unique 10 AWG vs Double 12 AWG](#32-arbitrage-2--fusibles-jambes-2x-50-a--tronc-unique-10-awg-vs-double-12-awg)
  - [3.3 Arbitrage #3 — Réaffectation de D4184_Pelvis au Torse & MOSFET Précharge D10](#33-arbitrage-3--réaffectation-de-d4184_pelvis-au-torse--mosfet-précharge-d10)
  - [3.4 Arbitrage #4 — RSD60L12_Jetson dans le Bassin & Bilan du Corridor Waist Yaw](#34-arbitrage-4--rsd60l12_jetson-dans-le-bassin--bilan-du-corridor-waist-yaw)
  - [3.5 Arbitrage #5 — Déport des 2x DROK 481225L + PTC 15 A + WAGO dans le Bas des Humérus](#35-arbitrage-5--déport-des-2x-drok-481225l--ptc-15-a--wago-dans-le-bas-des-humérus)
- [4. Validation Volumique Complète des 6 Zones du Robot](#4-validation-volumique-complète-des-6-zones-du-robot)
- [5. Synthèse Décisionnelle & Checklist d'Actions CAO / BOM](#5-synthèse-décisionnelle--checklist-dactions-cao--bom)

---

## 1. Cartographie Complète de l'Existant (Membres, Tête, Torse & Bassin)

Le D-Bot applique un principe d'ingénierie robotique strict : **ne loger dans un membre que l'électronique qui supprime le passage de dizaines de fils ou de forts courants basse tension dans les articulations**, tout en préservant l'inertie distale minimale (jambes oscillantes et avant-bras).

### 1.1 Éléments Déjà Déportés dans les Membres et la Tête

| Zone hors Torse / Bassin | Composants électriques déjà affectés à cette zone | Justification technique du déport local |
| :--- | :--- | :--- |
| **Humérus (Haut de bras, x2)** | **`2x DROK 481225L`** (`48 V -> 12 V 25 A`, IP67, `74 x 74 x 32 mm`, `150 g`) + **`2x PTC 15 A`** + **`4x WAGO 221-415`** | Résout le conflit volumique de l'avant-bras (`74 mm` vs `53 mm` libres) ; réduit la masse distale après le coude (`-0,21 N.m` coude, `-0,37 N.m` épaule) ; liaison coude `12 V` en `14 AWG` (`<= 30 cm`, `60 mV` @ `12 A`). |
| **Avant-bras & Mains (x2)** | **`2x Seeed XIAO ESP32-S3`** + **`2x Waveshare 25514`** + **`16x` Feetech** (`90 mm`) + **`RS-00`** (`57 mm`) + **`16x` capteurs `eFlesh MLX90393`** | Les `53 mm` restants sur les `200 mm` d'avant-bras suffisent largement aux deux micro-cartes ; les `XIAO` concentrent `16` servos et `16` capteurs tactiles sur `1` câble USB par bras. |
| **Jambes, Cuisses & Pieds (x2)** | **`2x Mini-Busbars 6 bornes`** *(haut de cuisse — voir §2)* + **`2x Seeed XIAO ESP32-S3`** + **`2x Mux I2C TCA9548A`** (bas de tibias, boîtier `PA12-CF`) + **`8x PCBs WowRobo eFlesh`** (`40x MLX90393` dans les semelles) | Un seul câble `12 AWG XT60` par hanche (et non `6` paires de fils) ; concentration de `40` capteurs magnétiques 3 axes sur `1` câble USB par jambe (zéro bus I2C long sur `1 m`). |
| **Tête & Cou** | **`OAK-D Pro FF`** + **`ReSpeaker XVF-3800`** + **`HP CQRobot 5 W`** + **`XIAO ESP32-S3 / BNO085`** + **`WAGO 221-413`** (`2x RS-05`) *(solénoïdes `2x LEX-SOLEN-04` gelés)* | Capteurs perceptifs intrinsèquement en tête (`OAK-D` et `ReSpeaker` en USB direct vers la Jetson). |

> **Conclusion sur les migrations vers les membres** : aucun autre composant actuellement prévu dans le Torse ou le Bassin (batteries, `MIDI 80 A`, contacteur `LEV100A4ANG`, `Busbar 150 A`, `Module_TVS_Condos_Bus48V`, `Jetson`, `Spresense`, `BMI270`, `USB-HUB-7U`, `RSD-L`, `Teensy 4.1`, ventilateurs) n'a vocation à être déplacé dans un membre. Les **`2x Mini-Busbars 6 bornes`** constituent l'**unique élément** devant impérativement résider dans les membres (hauts de cuisses).

### 1.2 Éléments Actuels dans le Torse et le Bassin (Vérité Terrain CAO)

Données extraites directement de `AUDIT_METROLOGIQUE_Torse_et_Bassin.json` (`Torse-123 v54_assainissement`, post-audit `2026-12-20T20:53:28` + passe de suppression Chopper `2026-12-21`) :

| Zone | Composant / Corps CAO | Masse (g) | Enveloppe monde X / Y / Z (mm) | Statut d'emplacement |
| :--- | :--- | :---: | :--- | :--- |
| **Torse Haut** | `Jetson_Orin_Nano_Super` | 166,1 | Dos haut (`+X`), ventilé grille `25,61 cm2` | **Validé** |
| **Torse Haut** | `Sony_Spresense_Stack:1` | 30,0 | `X[27,0 ; 96,6]` `Y[22,5 ; 35,3]` `Z[1380,0 ; 1433,3]` | **Validé** (flanc colonne) |
| **Torse Haut** | `BMI270_SEN22397:1` | 6,6 | `X[60,0 ; 85,4]` `Y[0,0 ; 4,6]` `Z[1408,0 ; 1433,4]` | **Validé** (colonne haute) |
| **Torse Haut** | `Secu_PCB_15k_1k_D10:1` *(macro)* | 18,0 | `X[59,0 ; 119,0]` `Y[-19,5 ; -5,8]` `Z[1395,0 ; 1427,0]` | **Validé (`0` collision)** |
| **Torse Haut** | `Teensy41_ISO1042_Upper:1` | 25,0 | `X[34,1 ; 60,1]` `Y[40,0 ; 74,0]` `Z[1332,3 ; 1397,2]` | **Validé** (verticale, `MicroUSB` `+Z`, `CAN` `+Y`) |
| **Torse Pectoral** | `Busbar_150A_Pos_120x40x40:1` | 180,0 | `X[-19,5 ; 20,5]` `Y[-51,3 ; 68,7]` `Z[1267,0 ; 1307,0]` | **Validé** |
| **Torse Pectoral** | `Busbar_150A_Neg_120x40x40:1` | 180,0 | `X[-19,5 ; 20,5]` `Y[-51,3 ; 68,7]` `Z[1309,0 ; 1349,0]` | **Validé** |
| **Torse Pectoral** | `Module_TVS_Condos_Bus48V:1` *(macro)* | 25,0 | `X[1,5 ; 21,3]` `Y[-34,0 ; 24,0]` `Z[1352,1 ; 1370,1]` | **Validé (`2x M3` sur tablette `Pont_Pectoral_Couche2`)** |
| **Torse Pectoral** | `RSD30L5_5V:1` | 248,0 | `X[-50,9 ; -16,1]` `Y[-21,5 ; 38,5]` `Z[1150,6 ; 1265,4]` | **Validé** (`Support_RSD30L5_5V` monobloc 3 pts squelette) |
| **Torse Pectoral** | `Bloc_4x_MINI_58V_Bras_Tete:1` *(macro)* | 22,0 | `X[32,5 ; 54,4]` `Y[-64,5 ; -15,5]` `Z[1350,6 ; 1378,5]` | **Validé (`2x M3` sur `Platine_Pectorale_Droite`, `0` mock)** |
| **Torse Pectoral** | `D4184_Torso:1` | 6,0 | `X[-42,0 ; -30,1]` `Y[-38,0 ; -4,0]` `Z[1284,0 ; 1301,0]` | **Validé** (PWM ventilos `12 V`) |
| **Torse Abdomen** | `C-3-1618389-7:1` (`LEV100A4ANG`) | 190,0 | `X[6,3 ; 51,7]` `Y[-52,4 ; 1,4]` `Z[1076,5 ; 1145,7]` | **Validé** (coupure Branche B) |
| **Torse Abdomen** | `Porte_Fusible_MIDI_BF1_80A:1` *(macro)* | 32,0 | `X[-21,8 ; 3,2]` `Y[-50,0 ; -25,0]` `Z[1068,0 ; 1120,0]` | **Validé (`0` collision)** |
| **Torse Abdomen** | `D4184_Contacteur_D13:1` | 6,0 | `X[64,0 ; 98,0]` `Y[-22,5 ; -5,5]` `Z[1074,8 ; 1086,7]` | **Validé (`0` collision)** |
| **Torse Abdomen** | `RX24_25W_Precharge:1` | 12,0 | `X[65,0 ; 95,0]` `Y[-46,1 ; -29,9]` `Z[1114,0 ; 1128,5]` | **Validé** (+ SSR/MOSFET `100 V 5 A`) |
| **Torse Abdomen** | `RSD60L12_Logique:1` | 295,0 | `X[-22,0 ; 106,0]` `Y[19,0 ; 45,2]` `Z[1074,0 ; 1134,0]` | **Validé** (Branche A `12 V`) |
| **Torse Abdomen** | `Waveshare_USB_HUB_7U_PCB:1` | 75,0 | `X[-23,0 ; 95,0]` `Y[45,0 ; 57,6]` `Z[1088,5 ; 1135,5]` | **Validé** *(vérif PCB nu réel)* |
| **Torse Abdomen** | `2x Sunon_MF50151VX_5015` | 35,6 x2 | Flancs `-Y / +Y`, `Z[1058,5 ; 1110,2]` | **Validé** |
| **Bassin** | `Porte_Fusible_MIDI_BF1_50A_Jambe_D:1` | 32,0 | `X[45,0 ; 97,0]` `Y[-17,0 ; 7,0]` `Z[821,8 ; 846,8]` | **Validé (`0` collision, `F19` libéré)** |
| **Bassin** | `Porte_Fusible_MIDI_BF1_50A_Jambe_G:1` | 32,0 | `X[45,0 ; 97,0]` `Y[8,0 ; 32,0]` `Z[821,8 ; 846,8]` | **Validé (`0` collision, `F19` libéré)** |
| **Bassin** | `Teensy41_ISO1042_Lower:1` | 25,0 | `X[125,0 ; 136,2]` `Y[-24,0 ; 42,0]` `Z[833,0 ; 867,0]` | **Validé** (plaquée `0,00 mm` sur rack monobloc `4x M4`) |
| **Bassin** | `RSD60L12_Jetson:1` | 295,0 | `X[125,0 ; 151,2]` `Y[-21,0 ; 39,0]` `Z[868,0 ; 996,0]` | **Validé** (compromis volume) |
| **Bassin** | `2x Sunon_4010_Pelvis_G / D` | 17,0 x2 | `X[129,0 ; 139,0]` `Y[-62,5..-22,5 / 40,5..80,5]` `Z[885 ; 925]` | **Validé** (flux vers `RSD60L12`) |
| **Torse + Bassin** | `Keepouts_Non_Massiques:1` (`6` zones) | 0,0002 | Bleu translucide `30 %` (câbles), jaune `30 %` (switchs) | **Virtuel non massique** |

---

## 2. Règle d'Implantation Obligatoire : 2x Mini-Busbars 6 Bornes en Haut des Cuisses

> [!IMPORTANT]
> **RÈGLE ARCHITECTURALE OBLIGATOIRE (Hors Bassin)** :  
> Les **`2x Mini-Busbars 6 bornes`** (déjà achetés en stock atelier) **DOIVENT être implantés dans la partie haute de chaque cuisse** (`femur_hybride.step`), et **NON dans le bassin**. Les deux anciens volumes `Mock_MiniBusbar_Pos` et `Mock_MiniBusbar_Neg` ont été volontairement supprimés de `Zone_Bassin_Pelvis` dans `Torse-123 v54_assainissement` pour acter cette séparation.

### 2.1 Justification Mécanique & Emplacement Cible

- **Passage hanche simplifié** : chaque articulation de hanche (`Pitch -> Roll -> Yaw`) n'est franchie que par **un seul tronc puissance `12 AWG` avec connecteur démontable `XT60`** (plus les paires CAN et le câble USB `XIAO` pied), au lieu de `6` paires de câbles `14 / 16 / 18 AWG` rigides.
- **Implantation recommandée** : face interne haute du **`femur_hybride.step`**, à proximité immédiate du moteur **`RS-04` Genou** (en haut de cuisse), de façon à réduire au maximum l'inertie oscillante de la jambe et à garder des câbles courts vers :
  - `2x RS-04` (`Hanche Pitch` et `Genou`, en `14 AWG`, `0,3 - 0,5 m`) ;
  - `2x RS-03` (`Hanche Roll` et `Hanche Yaw`, en `18 AWG`) ;
  - `2x RS-03` (`Chevilles cardan`, en `16 AWG`, `~0,80 m`).
- **Protection & montage** : capot isolant obligatoire (risque de court-circuit sur l'Alu `Iso-grid` du fémur), **cosses rondes serties** (zéro fil étamé sous vis) et frein-filet léger ou rondelle frein.

### 2.2 Alerte Calibre Impérative : 30 A Annoncés vs Fusibles Jambes 50 A

> [!WARNING]
> **Incohérence à vérifier physiquement en atelier avant mise sous tension** :  
> Dans [`FINAL_CONSOLIDE_02_Electronique_et_Energie.md`](./FINAL_CONSOLIDE_02_Electronique_et_Energie.md) (§3 ligne 8), les `2x Mini-Busbars 6 bornes` achetés sont indiqués **`60 V+, 30 A`**, alors que chaque départ jambe est protégé par un **fusible `50 A`**.
> - Sous charge réelle de marche dynamique (`2x RS-04` à `~11 A` nominal chacun + `4x RS-03`), le courant continu typique est d'environ **`22 A`**, mais les pics dynamiques peuvent atteindre **`45 à 55 A`** pendant `1 - 3 s`.
> - **Action obligatoire** : inspecter la section réelle du rail laiton et la visserie (`M4` mini) des mini-busbars en stock. Si le modèle reçu est réellement limité à `30 A` continus (rail mince ou bornes `M3`), les **remplacer impérativement par des mini-busbars `>= 60 - 100 A`** avant tout essai de marche.

---

## 3. Évaluation Chiffrée des 5 Arbitrages d'Implantation

### 3.1 Arbitrage #1 — Suppression Chopper 57-58 V, 2x RX24 100W & LRS-600-48 (Stratégie Full Batterie <= 53,2 V)

- **Décision validée (`21/12/2026`) — Économie `~190 - 220 EUR` + `-237,8 g` bruts retirés du bassin (`-196,8 g` nets CAO)** :
  - **Supprimés définitivement** : `MeanWell LRS-600-48` (`~75 EUR`), `Chopper 57-58 V` (`Mock_Chopper_57V`, `111,3 g`), `2x RX24 100W` (`80,0 g`) et `Platine_Thermique_RX24_Alu` (`46,5 g`, 1 pièce alu CNC en moins). Le budget économisé est **réalloué aux futures batteries `48 V` haut de gamme** (solide / semi-solide / 21700 tabless).
  - **Raisons physiques & industrielles (pourquoi le chopper est inutile sous cette stratégie)** :
    1. *Phases 1-3 (Torse, Cou, Bras en atelier)* : la **`Wanptek DPS605U` (`60 V / 5 A`, déjà achetée)** suffit largement pour tout déverminer avec limite `OCP` réglable. Réglée à **`42 - 44 V`** au lieu de `48 V`, elle offre **`+16 à +18 V` de marge** avant le seuil `60 V` des `RS-04` et `DROK`.
    2. *Phase 4 (Jambes dynamiques & Robot complet)* : une alimentation `600 W / 12,5 A` (`LRS-600-48`) ne suffit pas aux pics de `30 - 80 A` des jambes -> **passage direct sur batteries `48 V`**. Avec une charge **plafonnée à `<= 53,2 V` (`88-90 %` sur `13S`, ou choix `12S` `50,4 V` / `14S LFP` `51,1 V`)**, une batterie Lithium à faible résistance interne (`< 20 mOhm`) absorbe naturellement `500 à 1 500 W` de freinage (`< +1 V`, jamais `60 V`) sans déclenchement BMS et avec une durée de vie doublée.
    3. *Arrêt d'urgence / chute (`E-Stop` / `Watchdog`)* : la séquence Watchdog active **`D2` Damping moteur pendant `300 ms`** (dissipation directe dans les bobinages) **avant** d'ouvrir le contacteur `D13`. Le **garde-fou logiciel Spresense (`A0 > 53,8 V`)** bride la dynamique en cas de surcharge batterie.
    4. *Protection transitoire rapide conservée (`~8 EUR`, `25 g`)* : **`Module_TVS_Condos_Bus48V:1`** (`1x TVS 5KP58A` + `2x 1000 uF / 80 V` Low ESR) installé directement au-dessus de **`Busbar_150A_Neg`** (`X[-0,0 ; 19,8]`, `Y[-34,0 ; 24,0]`, `Z[1350,0 ; 1368,0] mm`) pour absorber tout pic inductif `< 1 ms` lors de l'ouverture du contacteur.
- **Note historique (`BC72-50.stp` & `ODrive Regen Clamp`)** : le `RobStride Discharge Module V1.0` (`64 V` fixe) reste incompatible (`> 60 V`), le `Nanotec BC72-50` (`110 x 104,9 x 26 mm`, mesuré sur `BC72-50.stp`) ne rentre pas entre les hanches (`21` collisions), et l'`ODrive Regen Clamp` (`66 x 50 x 15,3 mm`) est cycliquement en rupture. La stratégie **Full Batterie `<= 53,2 V`** supprime totalement ce verrou d'approvisionnement et élimine toute soudure de circuit de puissance `58 V`.
- **Bénéfice CAO collatéral majeur dans le bassin** : la libération intégrale du plateau `F19` (`86,5 x 50 mm`, `Z = 821,8 mm`) supprime la contrainte étroite de `32,5 mm` et permet d'installer **`2x` porte-fusibles `MIDI (BF1) 58V 50A` standards (`Littelfuse 04980900ZXT`, `52 x 24 x 25 mm` chacun)** côte à côte (`X[45..97]`, `Y[-17..7]` et `Y[8..32]`, **`0` collision**), standardisant les **`3` porte-fusibles identiques** du robot (`80 A` Torse + `2x 50 A` Bassin).
- **Verdict : VALIDÉ & APPLIQUÉ EN CAO (`21/12/2026`, `0` collision, sauvegarde `Cmd+S` en attente).**

### 3.2 Arbitrage #2 — Fusibles Jambes (2x 50 A) : Tronc Unique 10 AWG vs Double 12 AWG

Un fusible protège toujours le **câble en aval**. Garder `Mock_Fusibles_Jambes` (`2x 50 A`) dans le bassin n'est conforme que si la liaison Torse -> Bassin est dimensionnée et protégée en tête à `80 A` par `ANL 80 A`.

| Critère | Option 2A — **1x tronc `10 AWG` (Torse -> Bassin)** *(Retenue)* | Option 2B — **2x troncs `12 AWG` fusiblés en Torse** |
| :--- | :--- | :--- |
| **Conducteurs traversant le Waist** | **`2` fils** (`Ø ~5,5 mm` gaine silicone, `5,26 mm2` cuivre) | **`4` fils** (`Ø ~4,5 mm` gaine silicone, `3,31 mm2` cuivre) |
| **Section occupée dans la lumière Waist** | **`~47,5 mm2`** (`5,3 %` de `900 mm2`) | **`~63,6 mm2`** (`+34 %` plus encombrant, torsion plus raide) |
| **Chute de tension (`L = 0,45 m`, `0,90 m` A/R, `3,28 mOhm/m`)** | `0,089 V` @ `30 A` (`2,7 W`) · `0,177 V` @ `60 A` (`10,6 W`) · `0,236 V` @ `80 A` (`18,9 W`) | Comparable sur `2x 30 A`, mais pire dès qu'une jambe prend `50 A` |
| **Volume consommé dans le Torse** | **`0 cm3`** (les `2x 50 A` restent dans le bassin) | **`+41,5 cm3`** à loger dans l'Abdomen déjà chargé |
| **Alimentation du `Bus 48 V` bassin** | **Directe** sur les `2x MIDI 58V 50 A` standards (en aval de `MIDI 58V 80 A`) | Impose une paire supplémentaire Torse -> Bassin |
| **Impact achats BOM** | **`+1 m` câble silicone `10 AWG` rouge/noir** | Aucun (mais faisceau Waist pénalisé) |

- **Verdict : Option 2A RETENUE & APPLIQUÉE EN CAO.** Les `2x` porte-fusibles **`MIDI (BF1) 58V 50 A` standards** (`Littelfuse 04980900ZXT`) occupent le plateau **`F19` libéré** (`X[45,0 ; 97,0]`, `Z = 821,8 mm`), alimentés depuis `Busbar_150A` par **`1x` paire silicone souple `10 AWG`** protégée en amont par **`MIDI 58V 80 A`**.

### 3.3 Arbitrage #3 — Réaffectation de D4184_Pelvis au Torse & MOSFET Précharge D10

- **Rappel matériel** : un module `D4184` (`AOD4184 + PC817`, `6x` en stock) est **monocanal `0 - 40 VDC`** (`15 A` max). Il est utilisable **exclusivement sur le rail `12 V Logique`**, et **strictement interdit sur le bus `48 V`**.
- **Besoins réels en commutation `12 V` sur l'ensemble du robot** :
  1. **Canal 1 (`Torse`)** — Bobine `12 V` du contacteur `LEV100A4ANG` (`0,28 - 0,46 A`, pilotée par `Spresense D13` + diode `1N4007`).
  2. **Canal 2 (`Torse`)** — PWM ventilation `12 V` : `2x Sunon 5015` (`0,34 A` total) + `2x Sunon 4010` bassin (`~0,15 A` total) = **`~0,49 A`** cumulés (marge `> 30x` par rapport aux `15 A` du module).
- **Pourquoi `D4184_Pelvis` ne doit pas rester dans le bassin** :
  - Piloter les `2x Sunon 4010` (`~1 W` pièce) avec une courbe PWM indépendante imposerait de tirer un fil signal supplémentaire dans le Waist pour un gain thermique marginal, alors qu'un **second `D4184` manque actuellement en CAO dans le torse** pour la bobine `D13` du contacteur.
- **Verdict : FAIT & SAUVEGARDÉ EN CAO (`Torse-123 v54_assainissement`, `2026-12-21T23:13:49`)** — `D4184_Pelvis:1` a été remonté dans le Torse et renommé **`D4184_Contacteur_D13:1`** (`0` MOSFET dans le bassin, `2x D4184` dans le torse). Position finale à plat sur la tablette plane `Z = 1074,8 mm` de `Support_Abdomen_Droit_PA12CF:1` : **`X[64,0 ; 98,0]`, `Y[-22,5 ; -5,5]`, `Z[1074,8 ; 1086,7] mm`** (`Bornier_Sortie_2P` orienté vers `C-3-1618389-7:1`, `Header_PWM_3P` côté colonne vertébrale). Perçages **`2x Ø 2,5 mm`** réalisés en **`(83,50 ; -20,00) mm`** et **`(78,50 ; -8,00) mm`** (erreur coaxiale `0,0000 mm`, `0` collision externe, matériau `PA12-CF (Infill 30% Gyroïde)` préservé à `0,750 g/cm3`, masse `35,10 g`). `Support_Bassin_Plateau_Bas_PA12CF:1` (`16,37 g`) a depuis été reconstruit sur mesure sans les anciens appendices `D4184`/Chopper, avec collerette inférieure M5 (`4 mm`, `2x Ø 5,4 mm`). Les `2x Sunon 4010` du bassin sont alimentés par une simple paire `22 AWG` depuis le rail `12 V` (permanent ou PWM commun).
- **Sécurité précharge `D10` (`48 V`)** : le commutateur de précharge pilotant `RX24_25W_Precharge` (`400 ms` au démarrage) voit **toute la tension bus `48 V` (`54,6 V` max, pics `58 V`)**. **`D4184` y est formellement interdit (`V_DS_max = 40 V`)** : utiliser obligatoirement un **MOSFET / relais `100 V / 5 A` dédié**, implanté dans le torse juste à côté de `RX24_25W_Precharge` ou sur `Secu_PCB_15k_1k`.

### 3.4 Arbitrage #4 — RSD60L12_Jetson dans le Bassin & Bilan du Corridor Waist Yaw

- **Compromis `RSD60L12_Jetson` (`295 g`, `128 x 60 x 25 mm`)** : son implantation dans le bassin (`X[125,0 ; 151,2]`, `Y[-21,0 ; 39,0]`, `Z[868,0 ; 996,0]`) libère **`187 cm3`** dans le torse et abaisse légèrement le centre de masse. En contrepartie, un câble aller-retour `12 V` en `16 AWG` (`R = 13,2 mOhm/m`, `L = 0,65 m` soit `1,30 m` A/R) remonte vers la Jetson :
  - `Delta_V = 3,5 A x 1,30 m x 0,0132 Ohm/m = 0,060 V` (**`0,5 %`** de `12 V`, parfaitement négligeable).
- **Bilan complet de remplissage du corridor Waist Yaw (`+/- 95 deg`, lumière `45 x 20 mm = 900 mm2`)** :

| Liaison traversant le Waist Yaw | Calibre / Type | Nb conducteurs / câbles | Ø ext. unitaire estimé | Section occupée (`mm2`) |
| :--- | :--- | :---: | :---: | :---: |
| **Branche B — Puissance Bassin / Jambes / Chopper** | `10 AWG` silicone souple (`80 A`) | 2 fils (`+ / -`) | `~5,5 mm` | `47,5` |
| **Branche A — Alimentation `RSD60L12_Jetson`** | `18 AWG` silicone souple (`48 V`) | 2 fils (`+ / -`) | `~2,3 mm` | `8,3` |
| **Retour `12 V` -> Jetson Orin Nano** | `16 AWG` silicone souple (`3,5 A`) | 2 fils (`+ / -`) | `~3,0 mm` | `14,1` |
| **Alimentation `2x Sunon 4010` Bassin** | `22 AWG` souple (`12 V`, `0,15 A`) | 2 fils (`+ / -`) | `~1,6 mm` | `4,0` |
| **USB vers Hub Torse (`Teensy Lower` + `2x XIAO Pieds`)** | `3x` câbles USB 2.0 souples | 3 câbles | `~3,85 mm` | `35,0` |
| **Lien réflexe Spresense <-> `Teensy Lower`** | Nappe `D2` + `TX/RX` + `GND` (`3,3 V`) | 4 fils fins | `~1,75 mm` | `9,6` |
| **TOTAL FAISCEAU WAIST YAW** | *(0 bus CAN, 0 câble shunt `RX24`)* | — | — | **`~118,5 mm2` (`13,2 %`)** |

*(Remarque : `Waist Yaw RS-06` est alimenté et piloté sur `CAN3 Lower` directement depuis le compartiment bassin, sans repasser par le torse. Un taux de remplissage de **`13,2 %`** laisse une excellente liberté de torsion sur `+/- 95 deg` avec boucle de service `150 - 200 mm`.)*

- **Verdict : VALIDÉ.** `RSD60L12_Jetson` reste dans le bassin.

### 3.5 Arbitrage #5 — Déport des 2x DROK 481225L + PTC 15 A + WAGO dans le Bas des Humérus

- **Conflit volumique détecté dans l'avant-bras (`FINAL_CONSOLIDE_Bras_et_Mains.md` §2.2 & §2.4)** : sur une longueur utile de **`200 mm`**, les `8` servos Feetech empilés consomment **`90 mm`** et le `RS-00` Poignet **`57 mm`**, ne laissant que **`53 mm` libres**. Le **`DROK 481225L` reçu (`74 x 74 x 32 mm`, `150 g`)** dépasse de **`+21 mm`** en longueur sans même compter le `PTC 15 A`, le `XIAO`, le `Waveshare 25514` et les `2x WAGO 221-415`.
- **Solution retenue — Déport en partie basse de l'humérus (`L = 300 mm`, juste au-dessus du coude `RS-03`)** :
  - **Encombrement** : les `74 x 74 x 32 mm` du `DROK`, le `PTC 15 A` et les `2x WAGO 221-415` tiennent aisément autour du tube carbone `Ø 35 - 40 mm` dans un carénage bras de `Ø ~95 - 110 mm`. L'avant-bras conserve un profil fin sans montage dos-à-dos à `~85 mm` d'épaisseur.
  - **Gain dynamique & statique (`-150 g` déplacés en amont du coude)** :
    - Soulagement statique au **Coude Pitch (`RS-03`, bras de levier `~140 mm`)** : **`-0,21 N.m`** (`0,150 x 9,81 x 0,140 = 0,206 N.m`).
    - Soulagement statique à l'**Épaule Pitch/Roll (`RS-04 / RS-03`, `~250 mm` gagnés)** : **`-0,37 N.m`** (`0,150 x 9,81 x 0,250 = 0,368 N.m`).
  - **Chute de tension `12 V` au franchissement du coude (`L = 0,25 - 0,30 m`, soit `0,60 m` A/R en `14 AWG` silicone souple `8,28 mOhm/m`, déjà en stock)** :
    - `8,5 A` (nominal continu) : **`0,042 V`** (`0,35 %` de `12 V`).
    - `12,0 A` (grip soutenu) : **`0,060 V`** (`0,50 %` de `12 V`).
    - `15,0 A` (seuil `PTC 15 A`) : **`0,075 V`** (`0,62 %` de `12 V`).
  - **Dissipation thermique (`4,25 à 6,0 W`)** : le tube carbone de l'humérus étant **isolant thermique**, il est **obligatoire** de monter le `DROK` sur une **semelle / collier Alu 6061-T6 (`~50 g`)** couplée au bracket alu du coude **ou** sous une ouverture d'aération de la coque humérus (ne jamais enfermer le boîtier IP67 hermétiquement dans du `PA12-CF`).
  - **Routage coude (arbres pleins `RS-03` + `RS-10P`)** : prévoir une boucle souple regroupant `1x` paire **`14 AWG` (`12 V`)**, `1x` paire `18 AWG` (`48 V` vers `RS-00`), bus `CAN` et câble `USB`.
- **Verdict : VALIDÉ.** **`2x DROK 481225L` + `2x PTC 15 A` + `4x WAGO 221-415`** sont affectés au **bas des humérus** ; les avant-bras n'accueillent plus que **`XIAO ESP32-S3` + `Waveshare 25514` + `8x Feetech` + `RS-00`**.

---

## 4. Validation Volumique Complète des 6 Zones du Robot

Vérification croisée entre les coordonnées 3D réelles d'`AUDIT_METROLOGIQUE_Torse_et_Bassin.json` (`Torse-123 v54_assainissement`) et les enveloppes mécaniques documentées des membres et de la tête :

| Zone | Statut place | Cotes libres / Vérifications clés | Conditions & réserves validées |
| :--- | :---: | :--- | :--- |
| **1. Torse** *(3D CAO)* | **OK (`0` mock ABS, `11/11` boulonnés)** | • `Support_Abdomen_Droit_PA12CF` (`Z = 1074,8 mm`) : **`D4184_Contacteur_D13:1`**, **`Porte_Fusible_MIDI_BF1_80A:1` (`32,0 g`)**, **`Secu_PCB_15k_1k_D10:1` (`18,0 g`)** — tous **`0` collision**.<br>• **`Module_TVS_Condos_Bus48V:1` (`25,0 g`, `TVS 5KP58A + 2x 1000 uF / 80 V`)** boulonné `2x M3` sur tablette **`Pont_Pectoral_Couche2_PA12CF`** (`30,11 g`, `X[1,5 ; 21,3]`, `Z[1352,1 ; 1370,1] mm`).<br>• **`Bloc_4x_MINI_58V_Bras_Tete:1` (`22,0 g`)** boulonné `2x M3` sur **`Platine_Pectorale_Droite_PA12CF`** (`18,34 g`, jeu `11,59 mm` sur `Capot_Droit`).<br>• **`Teensy41_ISO1042_Upper:1` (`25,0 g`)** verticale sur **`Platine_Pectorale_Gauche_PA12CF`** (`19,98 g`, `MicroUSB` `+Z`, `CAN` `+Y`).<br>• **`Support_RSD30L5_5V_PA12CF` (`22,22 g`)** monobloc ancré en 3 points au squelette (`2x` inserts M4 + `1x` insert M3 + tenon/mortaise).<br>• **`Keepouts_Non_Massiques`** : `6` volumes virtuels translucides (`30 %`, `0,0002 g`). | 1) **`Waveshare USB-HUB-7U`** : `16,0 mm` libres en `Y` entre `RSD60L12_Logique` (`45,2`) et `Support_Abdomen_Gauche` (`61,2`) -> **PCB nu obligatoire**.<br>2) **Note CNC `Waist_Plate_7075`** : aligner/ajouter `4x M4` pour `Support_Abdomen_Droit/Gauche` avant usinage.<br>3) **`Bloc_4x_MINI_58V_Bras_Tete`** (`46 x 25 x 16 mm`) : remplace définitivement le dernier mock ABS. |
| **2. Bassin / Pelvis** *(3D CAO)* | **OK (`0` mock, `0` collision)** | `RSD60L12_Jetson`, `2x Sunon 4010`, `Teensy41_ISO1042_Lower` : **`0` collision**.<br>**Chopper `57-58 V`, `2x RX24 100W` et `Platine_Thermique_RX24_Alu` supprimés** (`-237,8 g` bruts, plus aucune source chaude).<br>Plateau `F19` libéré (`86,5 x 50 mm`, `Z = 821,8 mm`) : **`Porte_Fusible_MIDI_BF1_50A_Jambe_D:1` (`32,0 g`) & `_G:1` (`32,0 g`) standards (`Littelfuse 04980900ZXT`, `52 x 24 x 25 mm`) FAITS EN CAO** en `X[45,0 ; 97,0]`, `Y[-17 ; 7]` et `Y[8 ; 32]` (**`0` collision**). | Tablette avant `F51` (`X[6..38]`) désormais **entièrement libre** pour le passage et le bridage des câbles `10/12 AWG` & `XT60`. |
| **3. Hauts de Cuisses (`Fémurs`)** *(analytique)* | **OK** | Fémur hybride (`~380 - 400 mm`, joues Alu `Iso-grid` encadrant `RS-04` `Ø 120 mm`). Cavité interne fermée largement suffisante pour `Mini-Busbar` (`~100 x 30 x 30 mm`). | Implanter hors trajectoire courroie `GT3` (`9 mm`) sur `femur_hybride.step` ; vérifier calibre réel (`>= 50 A`). |
| **4. Bas de Tibias** *(analytique)* | **OK** | Tube carbone `Ø 40 x 500 mm` ; boîtier `PA12-CF` `~45 x 28 x 15 mm` suffisant pour `XIAO ESP32-S3` + `TCA9548A`. | Fixation hors débattement bielles de cardan `DIN 808`. |
| **5. Humérus & Avant-bras** *(analytique)* | **OK** *(grâce à §3.5)* | **Humérus (`300 mm`)** : loge `DROK` (`74 x 74 x 32`) + `PTC 15 A` + `2x WAGO 221-415`.<br>**Avant-bras (`200 mm`)** : `53 mm` libres après `90 mm` servos + `57 mm` `RS-00` -> loge `XIAO` (`21 x 17,5`) + `Waveshare 25514` (`~42 x 33`). | **Semelle Alu 6061-T6** ou aération humérus obligatoire sous `DROK` ; boucle souple `14 AWG` au coude. |
| **6. Tête & Cou** *(analytique)* | **OK** | Gabarit crânien compact `Unitree H2` (`174 x 147 x 215 mm`, `~1,8 - 2,0 L` internes). | Loge aisément `OAK-D Pro FF` + `ReSpeaker XVF-3800` + `HP 5 W` + `XIAO / BNO085` (sans solénoïdes). |

---

## 5. Synthèse Décisionnelle & Checklist d'Actions CAO / BOM

| # | Décision | Zone finale validée | Impact CAO (`Torse-123` / Membres) | Impact Achats / Atelier |
|---:|---|---|---|---|
| **1** | **`2x Mini-Busbars 6 bornes`** | **OBLIGATOIRE : Haut des cuisses (`femur_hybride.step`)** | À implanter près de `RS-04` genou (`1` tronc `12 AWG XT60` / hanche) ; déjà retirés du bassin en `Torse-123` | **Vérifier calibre réel (`30 A` BOM vs `50 A` fusible)** ; remplacer par `>= 60-100 A` si nécessaire |
| **2** | **`Chopper 57-58 V` + `2x RX24 100W` + `LRS-600-48`** | **SUPPRIMÉS (`Full Batterie <= 53,2 V`)** | **FAIT EN CAO (`21/12/2026`)** : `Mock_Chopper_57V`, `2x RX24 100W`, `Platine_Thermique_RX24_Alu` retirés (`-237,8 g`) ; **`Module_TVS_Condos_Bus48V:1` (`25,0 g`)** posé sur `Busbar_150A_Neg` (`0` collision) | **`~190-220 EUR` économisés** (réalloués aux batteries) ; acheter **`1x TVS 5KP58A` + `2x 1000 uF / 80 V`** (`~8 EUR`) ; `Wanptek` à **`42-44 V`** |
| **3** | **`Fusibles Jambes (2x 50 A)` + `80 A` — Option 2A** | **Bassin (`F19` libéré)** / **Torse** (`3x MIDI 58V` standards) | **FAIT EN CAO (`0` collision)** : `Porte_Fusible_MIDI_BF1_80A:1` (`32,0 g`) + **`2x Porte_Fusible_MIDI_BF1_50A_Jambe_D/G:1` (`32,0 g` u., `52 x 24 x 25 mm` sur `F19`)** + `Secu_PCB_15k_1k_D10:1` (`18,0 g`) + `Keepouts_Non_Massiques` (`0,0002 g`, translucides `30 %`) | Commander **`3x Littelfuse 04980900ZXT`** + fusibles **`58 VDC`** (`142.5631.5802` `80 A`, `Victron CIP133050010` `50 A`) + **`+1 m` `10 AWG`** |
| **4** | **`D4184_Pelvis` + précharge `D10`** | **Torse (`2x D4184`, `0` MOSFET en Bassin)** | **FAIT EN CAO (`D4184_Contacteur_D13:1`)** sur `Support_Abdomen_Droit_PA12CF:1` (`X[64,0 ; 98,0]`, `Y[-22,5 ; -5,5]`, `Z[1074,8 ; 1086,7] mm`, `2x Ø 2,5 mm` en `(83,50 ; -20,00)` et `(78,50 ; -8,00) mm`, `0` collision externe, `PA12-CF 0,750 g/cm3` intact) ; reste sauvegarde manuelle `Cmd+S` | Utiliser **MOSFET/relais `100 V 5 A`** (jamais `D4184`) pour précharge `D10` ; paire `22 AWG` vers `2x Sunon 4010` |
| **5** | **`RSD60L12_Jetson` & `Waveshare USB-HUB-7U`** | **Bassin** (`RSD`) / **Torse Abdomen** (`Hub PCB nu`) | Aucune modif `RSD` ; mesurer PCB nu `Waveshare` (repli `Platine_Pectorale_Droite`) | Prévoir boucle souple `16 AWG` (`12 V`) + `18 AWG` (`48 V`) dans le Waist ; ouvrir boîtier alu du Hub |
| **6** | **`2x DROK 481225L` + `2x PTC 15 A` + `4x WAGO`** | **Bas des humérus** *(au-dessus des coudes)* | Concevoir la semelle Alu `6061-T6` (`~50 g`) et le logement coque humérus ; alléger l'avant-bras | `14 AWG` silicone souple (`<= 30 cm`, déjà en stock) à travers chaque coude |
