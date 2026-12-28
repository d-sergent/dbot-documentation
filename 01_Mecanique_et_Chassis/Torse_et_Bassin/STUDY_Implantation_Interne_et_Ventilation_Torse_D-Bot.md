---
type: study
title: Étude d'Implantation Interne, Platines Électroniques & Ventilation — Torse D-Bot V1
subsystem: Torse_et_Bassin
status: active
superseded_by: ""
cad_source: Torse-123 v54_assainissement
cad_version: v25
updated: 2026-12-27
depends_on:
  - ./SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md
  - ./DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md
  - ../../02_Electronique_et_Energie/FINAL_CONSOLIDE_02_Electronique_et_Energie.md
  - ../../02_Electronique_et_Energie/FINAL_Bilan_Tensions.md
---

# Étude d'Implantation Interne, Platines Électroniques & Ventilation — Torse D-Bot V1

> **Statut** : Étude d'ingénierie active (`19/12/2026`) — Remplace définitivement l'ancienne architecture à tuyères convergentes d'épaule (`Noctua NF-A4x20`) et consigne l'implantation interne validée dans `Torse-123 v54_assainissement v25` (Jetson + platine PA12-CF + grille dos centrée + bandeau bas compact 4 commandes + blowers latéraux 5015 + cheminée batteries) avant impression du prototype global `PA12-CF`.  
> **Source métrologique** : [`SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md`](./SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md) (`Torse-123 v54_assainissement` du `2026-12-20T18:31:39`, masse certifiée Torse + Bassin **`18,33 kg` / `18 327,91 g`**, `678` instances, CoM `[+60,44 ; +8,39 ; 1118,07] mm` incluant électronique/busbars/RSD/ventilateurs macro, `Support_Jetson_PA12CF = 27,69 g PA12-CF`, `4x M5x80 [91290A276]` / `2x M5x70 [91290A272]`).  
> **Référentiel électronique** : [`FINAL_CONSOLIDE_02_Electronique_et_Energie.md`](../../02_Electronique_et_Energie/FINAL_CONSOLIDE_02_Electronique_et_Energie.md) et [`FINAL_Bilan_Tensions.md`](../../02_Electronique_et_Energie/FINAL_Bilan_Tensions.md).

---

## 📑 Sommaire

- [**1. Contexte & Abandon Définitif des Tuyères d'Épaule**](#1-contexte--abandon-définitif-des-tuyères-dépaule)
- [**2. Inventaire Exhaustif des Composants Embarqués dans le Torse & Cotes Réelles**](#2-inventaire-exhaustif-des-composants-embarqués-dans-le-torse--cotes-réelles)
- [**3. Sourcing France Validé (Convertisseurs Plats, Blowers 5015 & Hub USB OEM Nu)**](#3-sourcing-france-validé-convertisseurs-plats-blowers-5015--hub-usb-oem-nu)
  - [3.1 Convertisseurs Plats Châssis Mean Well RSD-L (Conrad.fr — ✅ Reçus 23/12/2026)](#31-convertisseurs-plats-châssis-mean-well-rsd-l-conradfr--reçus-23122026)
  - [3.2 Blowers Radiaux 5015 12 V (50 x 50 x 15 mm — ✅ Reçus 23/12/2026)](#32-blowers-radiaux-5015-12-v-50-x-50-x-15-mm--reçus-23122026)
  - [3.3 Hub USB Industriel 5 V : Waveshare USB-HUB-7U (✅ Commandé 17/12/2026)](#33-hub-usb-industriel-5-v--waveshare-usb-hub-7u--commandé-17122026)
- [**4. Architecture d'Implantation sur 3 Étages (Torse-123 v54_assainissement v25)**](#4-architecture-dimplantation-sur-3-étages-torse-123-v54_assainissement-v25)
- [**5. Circuit Aéraulique « Plénum Positif Guidé » & Montage Latéral Symétrique**](#5-circuit-aéraulique-plénum-positif-guidé--montage-latéral-symétrique)
  - [5.1 Bilan Thermique & Justification Latéral Symétrique vs Frontal](#51-bilan-thermique--justification-latéral-symétrique-vs-frontal)
  - [5.2 Les 4 Règles CAO Obligatoires & Intégration des Blowers 5015](#52-les-4-règles-cao-obligatoires--intégration-des-blowers-5015)
- [**6. Checklist des Modifications CAO Fusion 360 & Validation Atelier**](#6-checklist-des-modifications-cao-fusion-360--validation-atelier)

---

## 1. Contexte & Abandon Définitif des Tuyères d'Épaule

Dans la version antérieure de [`DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md`](./DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md), le refroidissement interne reposait sur deux tuyères imprimées en 3D reliant des ventilateurs `40 x 40 x 20 mm` (`Noctua NF-A4x20` / `Sunon KDE1204PKV3`) à l'alésage `Ø 124 mm` entourant chaque moteur d'épaule `RS-04`.

L'inspection géométrique de l'assemblage quasi final **`Torse-123 v54_assainissement v25`** invalide techniquement cette piste et confirme son **abandon définitif** :
1. **Absence de dégagement coaxial derrière les `RS-04`** : immédiatement derrière le stator `Ø 120 mm`, l'espace est intégralement occupé par la `Bride Epaule v87` (`Ø 120 x 33,2 mm`), le `Tube transverse Epaules` (`60 x 60 x 2 mm`, `L = 80,07 mm`), les faisceaux `48 V / CAN` sortant des croissants ouverts, la `colonne vertébrale` et les nervures internes de `Torse_Haut_C1`. Les `80 à 100 mm` libres nécessaires pour former un cône convergent propre n'existent pas.
2. **Dissipation des `RS-04` d'épaule déjà assurée par conduction** : sur un bipède, les épaules travaillent à couple moyen modéré, leur carter avant reste à l'air libre, et chaque stator est couplé via un film de pâte thermique (*Noctua NT-H1* ou *Arctic MX-4*) à plus de **`1,3 kg` d'Aluminium `7075 / 6060`** (`2x Bride Epaule` + `2x Tube 60x60` + `2x Insert` + `2x semelle éclisse` + `colonne vertébrale`).
3. **Priorité thermique réelle** : la vraie contrainte d'un torse fermé en **`PA12-CF`** (matériau thermiquement isolant) est d'empêcher la montée en température de la poche d'air interne autour de la **NVIDIA Jetson Orin Nano Super (`25 W`)**, des **convertisseurs DC-DC** et des **2 packs batteries `48 V`**.

![Implantation Interne et Circuit Aéraulique du Torse](./media/schema_implantation_interne_ventilation_torse.svg)

*Schéma d'ingénierie de l'implantation interne 3 étages et du circuit aéraulique Plénum Positif Guidé dans `Torse-123 v54_assainissement v25`. Panel 1 : Coupe sagittale X-Z (`+X` dos à gauche, `-X` poitrine avant à droite) et flux d'air admission latérale basse (`-Y / +Y`) -> paniers et capots batteries ajourés -> grille Jetson centrée dos (`+X`, `Z = 1270,5..1326,5 mm`) + bandeau bas compact 4 commandes (`Z = 1108 mm`). Panel 2 : Détail d'intégration mécanique latérale d'un blower `5015` dans l'évidement plat de `Torse bassin` (ailettes `29 deg`, filtre `mesh` nylon `0,3-0,4 mm`, inserts `Ruthex M4/M4S`). Panel 3 : Bilan thermo-aéraulique et références France validées.*

---

## 2. Inventaire Exhaustif des Composants Embarqués dans le Torse & Cotes Réelles

Rappel des éléments **hors torse** (pour éviter tout doublon d'encombrement) : `OAK-D Pro` + `ReSpeaker XVF-3800` + HP `5 W` -> Tête ; `2x DROK 25 A` + `2x XIAO ESP32-S3` + `2x Waveshare 25514` -> Avant-bras / Mains ; `2x Mini-busbars` + `2x XIAO ESP32-S3` + `2x TCA9548A` + `8x WowRobo eFlesh` -> Tibias / Pieds ; `RobStride RS-06` -> Bassin.

> [!NOTE]
> **Convention d'orientation CAO réelle (`Torse-123 v54_assainissement v25`)** :
> * **ARRIÈRE / DOS du robot = côté `+X` CAO (`X = +128..+171 mm`, panneau bleu)** : porte la **grille Jetson centrée** (`9` fentes, `Z = 1270,5..1326,5 mm`), le **bandeau bas compact 4 commandes** (`Z = 1108 mm`) et la glissière d'extraction des paniers batteries (`Platine_Connectique_Facade` masquée et fenêtre rebouchée en `v24/v25`).
> * **AVANT / POITRINE du robot = côté `-X` CAO (`X = -71,7..+21,8 mm`, panneau vert bombé)** : face pectorale bombée et bas frontal au-dessus du bassin.
> *(Attention : dans Fusion 360, les noms historiques `Carenage_Pectoral_Haut` côté `+X` et `Carenage_Lombaire_Arriere` côté `-X` sont inversés par rapport au sens réel du robot.)*

> [!NOTE]
> **Correction matériau, visserie & liaison certifiée en `Torse-123 v54_assainissement v25` (`19/12/2026`)** :
> * **`Support_Jetson_PA12CF`** (`39,56 cm3`) est désormais certifié en **`PA12-CF (Coque 5mm Infill 15% Gyroide)`** (`27,69 g`, **`-282,86 g`** vs `Acier 310,55 g` en `v24`).
> * Les `2` vis externes décalées `+5,0 mm` (`Y = -72,38` et `+89,72 mm`) sont validées en **`Vis CHC M5x80 [91290A276]`** (`quantity = 4` au total dans la BOM `v25`, **`2x M5x70 [91290A272]`** conservées à l'intérieur), avec la liaison *As-Built* `Rigide_Vis_M5x70_Interne_G`. Masse totale certifiée `v25` : **`16 115,68 g` (`16,12 kg`)**.

> [!IMPORTANT]
> **Statut de la Sony Spresense vs `BMI270` en CAO** : seuls les `4` perçages `Ø 2,70 mm` de l'**IMU `SparkFun BMI270`** (`25,4 x 25,4 mm`) sont déjà percés sur la `colonne vertébrale` haute (`Z_loc = +81,58 mm`, flanc droit). Le support de la **Sony Spresense** (`Spresense_Mount`) ainsi que les platines puissance `48 V` / `Mean Well RSD-L` / `USB-HUB-7U` / `Teensy` restent **à modéliser** dans `Torse-123`.

| Catégorie | Composant à loger dans le torse | Dimensions (`L x l x H`) | Statut CAO (`v54_assainissement v25`) | Contraintes d'implantation & câblage |
| :--- | :--- | :---: | :---: | :--- |
| **Énergie** | `2x` Packs batteries `48 V` (paniers + capots cheminée) | `2x (128,9 x 76,5 x 105 mm)` utiles | **Modélisé (Cheminée 2x 24 hex., `20/12`)** | Extraction arrière (**`+X`**) libre + poignées `X[120..137]` ; `Panier_D/G` `98,6 / 98,7 g`, `Capots` `17,0 g` x2 |
| **Dos (`+X`)** | `Carenage_Pectoral_Haut` (ex-fenêtre `Platine_Connectique_Facade` **rebouchée**) | Grille `Z = 1270,5..1326,5` + Bandeau `Z = 1108` | **Modélisé (`v25`, `127,52 g`)** | `Platine_Connectique_Facade` masquée (`-4,95 g` nets vs `112,46 + 20,01 g`) ; **4 commandes basses** (`Ø 12,2 / 16,2 / 16,2 / 16,2 mm`, `> 170 mm` prof. libre) |
| **Capteur** | **IMU `SparkFun BMI270`** (`SEN-22397`) | `25,4 x 25,4 x 6 mm` | **Percé en CAO** (colonne haute) | Câble Qwiic I2C `< 15-20 cm` vers Spresense |
| **Calcul IA** | **NVIDIA Jetson Orin Nano Super** (`8 Go`, DevKit `P3767-P3768`) | `103,04 x 90,94 x 34,82 mm` (PCB `100 x 79 x 1,57`) | **Modélisé (`v25`, `166,13 g` ABS)** | Option 1 dos (`+X`), `X = 121,88..156,67`, `Y = -41,33..+58,67`, `Z = 1274,10..1359,25 mm` ; **évidement `Torse_Haut_C1` `144 mm` (`699,55 g`, `-15,75 g`)** + nervure échancrée |
| **Support IA** | **`Support_Jetson_Orin_Nano_PA12CF`** (`ASV1_100_JETSON_SUP`) | `177,1 x 79,5 x 21,1 mm` (`39,56 cm3`) | **Certifié `v25` (`PA12-CF 27,69 g`)** | `4x Ruthex M2.5 x 5,7 mm` (`86 x 58 mm`) ; repris sur **`2x M5` extérieures tubes épaules** (`162,1 mm`, `15 deg`, décalées `+5 mm` -> **`2x M5x80 [91290A276]` montées**) |
| **Cervelet** | **`2x Teensy 4.1` + `6x ISO1042`** *(Option B — sans LCD)* | `2x (66 x 34 x 11-18 mm)` | **Modélisés (`0` collision)** | `Teensy41_ISO1042_Upper` verticale sur `Platine_Pectorale_Gauche` (`Y[40 ; 74]`, `MicroUSB` vers `+Z`) ; `Lower` plaquée sur `Support_Bassin_Rack_Arriere` |
| **USB / Isol.** | **`1x Waveshare USB-HUB-7U`** (`7P` USB 2.0 `5 V`) | `138 x 51 x 21 mm` (PCB nu `118 x 47 mm`) | **Modélisé (`75 g`)** *(✅ Commandé `17/12/2026`)* | Alimenté en `5 V` par `RSD-30L-5` ; vérifier épaisseur PCB nu réel (`16,0 mm` libres en `Y`) |
| **Supervision** | **Sony Spresense** (`Main + Ext. CXD5602PWBEXT1`) | `68,6 x 53,3 x 20 mm` | **Modélisé (`30,0 g`)** | Proche `BMI270` (I2C), Jetson (`D12` `5 Hz`), Teensys (`D2`), `JP1 = 3,3 V` |
| **Sécurité PCB** | **`Secu_PCB_15k_1k_D10`** (`15k/1k + Zener`, SSR `100 V / 5 A`) | `~60 x 32 x 14 mm` | **Modélisé (`18,0 g`)** | Co-implanté sur `Support_Sommet_Secu_PA12CF` (`14,11 g`) |
| **Puissance 48V** | **Contacteur DC `TE/Kilovac LEV100A4ANG` (`3-1618389-7`)** | `~64 x 42 x 66 mm` (`190 g`) | **Modélisé (STEP réel)** | Étage abdomen droit sur `Support_Abdomen_Droit_PA12CF` (`35,10 g`) |
| **Puissance 48V** | **Bus-bar central `150 A` (`Pos / Neg`)** + **`Module_TVS_Condos_Bus48V`** | `2x (120 x 40 x 40 mm)` + `19,8 x 58 x 18 mm` | **Modélisés (`0` collision)** | Repris sur `Pont_Pectoral_Couche2_PA12CF` (`30,11 g`, tablette M3 dédiée TVS `5KP58A + 2x 1000 uF / 80 V`) |
| **Puissance 48V** | **Précharge `RX24 25 W`** *(Torse)* — *Chopper & `2x RX24 100W` supprimés* | `30 x 16 x 14,5 mm` | **Modélisé (`12,0 g`)** | **`Chopper 57-58 V`, `2x RX24 100W` et `Platine Alu` supprimés le `21/12/2026`** (stratégie batterie `<= 53,2 V` + `Wanptek 42-44 V`, voir [étude globale](../../02_Electronique_et_Energie/STUDY_Implantation_Electrique_Globale_et_Arbitrages_Torse_Bassin_Membres.md) §3.1) |
| **Protections** | **`3x MIDI (BF1) 58V`** (`80 A` + `2x 50 A`) + **`Bloc_4x_MINI_58V_Bras_Tete`** | `52 x 24 x 25 mm` (x3) + `46 x 25 x 16 mm` | **Modélisés (`0` mock ABS)** | `MIDI 80 A` abdomen D ; `2x MIDI 50 A` sur `Support_Bassin_Plateau_Bas` (`16,37 g`) ; **`Bloc_4x_MINI_58V` (`22 g`)** sur `Platine_Pectorale_Droite` (`18,34 g`) |
| **DC-DC (Br. A)** | **`2x Mean Well RSD-60L-12`** + **`1x Mean Well RSD-30L-5`** | `2x (128 x 60 x 25)` + `1x (113 x 60 x 25 mm)` | **Modélisés (`0` collision)** *(✅ Reçus `23/12/2026`)* | Format plat `1U` (`25 mm` d'épaisseur), tenue `18 - 72 VDC` (`Support_RSD30L5_5V` monobloc ancré 3 pts au squelette) |
| **Ventilation** | **`2x Sunon MF50151VX-B00U-A99`** (`5015` `12 V`) + **`1x D4184`** + **`2x Mesh`** | `2x (50,0 x 51,7 x 15 mm)` + `34 x 17 x 12` + `2x Ø 38 x 0,4 mm` | **Blowers modélisés (`v19`, `-Y/+Y`)** *(✅ Reçus `23/12/2026`)* | Flancs `Torse bassin` (`X = +2..+52 mm`, `Z = 1058,5..1110,2 mm`), `35,56 g` PBT CAO / `~30 g` constructeur |

---

## 3. Sourcing France Validé (Convertisseurs Plats, Blowers 5015 & Hub USB OEM Nu)

### 3.1 Convertisseurs Plats Châssis Mean Well RSD-L (Conrad.fr — ✅ Reçus `23/12/2026`)

Les anciens modules Rail DIN `Mean Well DDR` (`54,5` à `102 mm` de profondeur) sont remplacés par la série **ferroviaire plate châssis `Mean Well RSD-L` (`1U = 25 mm` d'épaisseur)**, **✅ reçue le `23/12/2026`** *(commandée chez Conrad.fr le `17/12/2026`, `134,97 EUR` TTC les `3` unités)* et certifiée **`18 - 72 VDC`** en entrée (couvrant largement les pointes `58 - 60 V` et la coupure basse `39,0 V`) :

| Rail | Référence commandée (Code Conrad) | Entrée DC | Sortie | Dimensions (`L x l x H`) | Affectation |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **IA (`12 V`)** | **`Mean Well RSD-60L-12`** (`1761280 - 62`, `47,99 EUR`/u) | `18 - 72 VDC` | `12 V / 5 A` (`60 W`) | `128 x 60 x 25 mm` | Dédié **Jetson Orin Nano Super** (`9-20 VDC` natif, `~35 W` réels) |
| **12 V Logique** | **`Mean Well RSD-60L-12`** (`1761280 - 62`, `47,99 EUR`/u) | `18 - 72 VDC` | `12 V / 5 A` (`60 W`) | `128 x 60 x 25 mm` | `2x SK Pang Teensy`, bobine contacteur, `2x Sunon 5015` (`~0,34 A`), solénoïdes *(si dégelés)* |
| **5 V Always-On** | **`Mean Well RSD-30L-5`** (`1761275 - 62`, `38,99 EUR`) | `18 - 72 VDC` | `5 V / 6 A` (`30 W`) | `113 x 60 x 25 mm` | **Sony Spresense** (`~1 A`), `BMI270`, **`1x Waveshare USB-HUB-7U`** (`<= 4 A`) |

> [!WARNING]
> **Règles de sélection Conrad.fr (anti-erreur de commande)** :
> 1. Exiger impérativement le suffixe **`L`** (`18 - 72 VDC`, ex. `RSD-60L-12`, `RSD-30L-5`). Les versions **`G`** (`9 - 36 VDC`) claquent instantanément sur bus `48 V`.
> 2. Écarter la série **`SD-50C`** (`159 x 97 x 38 mm`, trop encombrante pour le torse).

### 3.2 Blowers Radiaux 5015 12 V (50 x 50 x 15 mm — ✅ Reçus `23/12/2026`)

* **Analyse du lot Amazon `CAIHINIER YD5015HSL` (`10,99 EUR` les `4`)** : écarté malgré son format `50 x 50 x 15 mm` en raison de ses paliers lisses (*sleeve bearings*, usure rapide en vertical/chocs) et de son débit trop faible (`3,72 CFM` = `6,3 m3/h`).
* **Modèle retenu, reçu (`23/12/2026`, commandé le `17/12/2026` sur Amazon.fr, `10,33 EUR`/u) & modélisé CAO (`v19`)** : **`2x Sunon MF50151VX-B00U-A99`** (`12 V`, `2,04 W`, `6000 tr/min`, palier magnétique **MagLev / Vapo**, `~4,5 à 5,4 CFM` sous très haute pression statique jusqu'à **`~240 Pa`**, composant `Sunon_MF50151VX_5015`, `50,0 x 51,7 x 15,0 mm`, `27,14 cm3`, `35,56 g` PBT plein en CAO / `~30 g` datasheet). *(Alternative équivalente en cas de rechange : `GDSTIME 5015 12V Dual Ball Bearing`.)*
* **Filtration anti-poussière retenue** : **`2x` disques `Ø 38 mm` en toile `mesh` nylon / filtre PC PVC (`0,3 à 0,4 mm`)** pincés entre `Torse bassin` et chaque blower dans le jeu exact de **`0,4 mm`** (`< 5 %` de perte de charge, bloque cheveux/peluches/fibres, nettoyable à l'aspirateur par l'extérieur). La mousse `30 PPI` (`2-3 mm`) est écartée (pas de place dans `0,4 mm` et risque de colmatage silencieux).
* **Pilotage PWM sans surcoût** : ces blowers étant en `2` fils nus (`+12 V / GND`), les deux unités sont montées en parallèle sur **1 module MOSFET `D4184` (`AOD4184 + PC817`) déjà en stock atelier (`6x`)**, alimenté en `12 V Logique` (tester une fréquence PWM basse `30-100 Hz` sur banc pour éviter tout sifflement moteur MagLev).

### 3.3 Hub USB Industriel 5 V : Waveshare USB-HUB-7U (✅ Commandé `17/12/2026`)

* **Pourquoi le Hub reste indispensable (et pourquoi l'USB 2.0 est idéal)** : la Jetson Orin Nano ne dispose que de **`4` ports USB 3.2 natifs**, alors que le robot complet connecte **`9` périphériques USB en permanence** :
  * *En direct sur `2` ports USB 3.2 de la Jetson* : **`OAK-D Pro`** (USB 3.0, `~4,5 W`) + **`ReSpeaker XVF-3800`** (audio `5 W` HP), en laissant `1` port USB 3.2 libre pour debug/SSD.
  * *Centralisés sur le Hub (`7` périphériques USB 2.0 Full Speed `12 Mbps`, total `< 5 Mbps` soit `~1 %` des `480 Mbps`)* : **`2x Teensy 4.1`** (via `2x ADuM3160`), **`Sony Spresense`**, **`2x XIAO ESP32-S3` (Mains)** et **`2x XIAO ESP32-S3` (Pieds)**.
* **Modèle retenu & commandé (`17/12/2026`, Amazon.fr, `28,59 EUR` TTC)** : **`1x Waveshare USB-HUB-7U`** (`7` ports USB 2.0 industriels avec architecture **MTT**, prise hôte robuste **USB-B**, entrée **`DC 5 V` dédiée** alimentée par `RSD-30L-5`, `1,2 A` max/port, protections ESD et **anti-backpowering intégré** -> aucun fil `+5 V` à couper sur le câble vers la Jetson). Dimensions `138 x 51 x 21 mm` (fixation directe par pattes ou PCB nu extrait du boîtier).
* **Note d'exclusion** : les cartes `Waveshare USB HUB HAT` / `USB HUB HAT (B)` (`4` ports USB 2.0) ont été **écartées** car elles sont uniquement *bus-powered* (aucune entrée d'alimentation `5 V` externe dédiée).

---

## 4. Architecture d'Implantation sur 3 Étages (`Torse-123 v54_assainissement v25`)

L'architecture interne exploite les cotes `X / Y / Z` réelles de `AUDIT_METROLOGIQUE_Torse_et_Bassin.json` **sans modifier une seule pièce usinée CNC** (`colonne`, `Waist_Plate_7075`, `Brides Epaule`, `Tubes 60x60`) :

| Étage | Plage `Z` (Hauteur libre) | Zone `X / Y` | Composants implantés | Mode de fixation (`PA12-CF`) |
| :--- | :---: | :--- | :--- | :--- |
| **1 — Abdomen (Admission Latérale & Puissance)** | `1042,4 .. 1138,5 mm` (`96 mm`) | **Flancs Latéraux (`-Y / +Y`, `Torse bassin`)** | **`2x Blowers radiaux 5015 12 V`** (`X = +2..+52 mm`, `Y = -68,5..-53,5` et `+70,84..+85,84 mm`, `Z = 1058,5..1110,2 mm`) + **Passe-fil `TPU 95A`** sur arc `Waist_Plate` (`-X`, **`124,3 mm` libres**) | Évidements plats `Y_flat`, ouïes `Ø 32 mm` + `3` ailettes `29 deg`, `2x` `mesh` nylon `0,3-0,4 mm`, `4x` borgnes `Ruthex M4/M4S` |
| **1 — Abdomen** | `1042,4 .. 1138,5 mm` | **Centre-Droit (`-Y`, côté dos `+X`)** | **Contacteur DC `LEV100/EVC135`** + **Fusible `ANL 80 A`** + **Précharge `25 W`** | Platine basse isolante `PA12-CF` reprise sur `Waist_Plate` / `Corniere basse` |
| **1 — Abdomen** | `1042,4 .. 1138,5 mm` | **Centre-Gauche (`+Y`, côté dos `+X`)** | **Bus-bar `150 A`** + **`Module_TVS_Condos_Bus48V` (`TVS 5KP58A + 2x 1000 uF / 80 V`)** *(Chopper `57-58 V`, `2x RX24 100W` et `Platine Alu` supprimés le `21/12/2026`)* | Stratégie **Full Batterie `<= 53,2 V` + `Wanptek 42-44 V`** ; voir [étude globale](../../02_Electronique_et_Energie/STUDY_Implantation_Electrique_Globale_et_Arbitrages_Torse_Bassin_Membres.md) §3.1 |
| **1 — Accès Externe Dos Bas** | `Z = 1108 mm` (`21 mm` sous paniers) | **Face plane basse de `Carenage_Pectoral_Haut` (`+X`)** | **Bandeau bas compact `4` commandes** (`Ø 12,2` `12V`, `Ø 16,2` `48V`, `Ø 16,2` `E-Stop`, `Ø 16,2` `Banc 48V / DEBUG`) | **`✅ Validé en v25`** (paroi plane `2,36 mm`, `> 170 mm` prof. interne libre) |
| **2 — Médian (Batteries)** | `1138,5 .. 1281,6 mm` (`143 mm`) | **Latéral G/D (`X = -59,5..+126,1 mm`)** | **`2x` Paniers + `2x` Capots Batteries** (`26,61 g`/capot, extraction dos **`+X`**) ; fenêtre `Platine_Connectique_Facade` **rebouchée** (`Loft` `5` sections + `Trim R = 24 mm`, `2,45 mm`) | Existant (`Support Batterie Central` + cheminée haute `2x 30` alvéoles `87,40 cm2` intégrée en `v17`) |
| **3 — Thorax Haut (Dos `+X`)** | `1274 .. 1359 mm` (`IO` vers `+Z`) | **Poche Dos-Haut (`+X`, `X = 121,88..156,67 mm`)** | **NVIDIA Jetson Orin Nano Super (`25 W`, `166,13 g`)** + **évidement large `Torse_Haut_C1` (`144 mm`)** & **nervure centrale échancrée (`Z = 1377,5..1398,5 mm`)** | **`✅ Certifié en v25`** : **`Support_Jetson_Orin_Nano_PA12CF`** (`PA12-CF 27,69 g`, `4x Ruthex M2.5`, **`2x M5x80 [91290A276]`** sur tubes `60x60`) |
| **3 — Thorax Haut (Sommet)** | `1380 .. 1465 mm` | **Sommet Colonne (`Z_loc = +63..+100 mm`)** | **IMU `BMI270`** (flanc droit, percé) + **Sony Spresense + carte sécurité** (flanc gauche / pontet) | Support `PA12-CF` repris sur flanc colonne / `Equerre cou` |
| **3 — Thorax Haut (Poitrine `-X`)** | `1282 .. 1455 mm` (`173 mm`) | **Grande Poche Pectorale Avant-Haute (`-X`, `~85-100 mm` prof. libre)** | **`2x Teensy 4.1 / SK Pang LCD`** + **`2x ADuM3160`** + **`1x Waveshare USB-HUB-7U`** + **`2x RSD-60L-12`** + **`1x RSD-30L-5`** (`25 mm`) + **Fusibles Br. A** + **Inter `15 A`** + **`1x D4184`** | **Platine Pectorale `PA12-CF`** reprise par colliers `60x60` / `Plastron` |
| **3 — Accès Externe Dos** | `Z = 1270,5 .. 1326,5 mm` | **Dos (`+X`), plein axe rotor Jetson (`Z = 1298,5 mm`)** | **Grille Jetson centrée** (`9` fentes `4,0 x 56..80 mm`, pas `7,0 mm`, **`25,61 cm2`** libres, **`57,9 %`** face rotor) | **`✅ Validé en v25`** dans `Carenage_Pectoral_Haut` (ex-fenêtre rebouchée) |

---

## 5. Circuit Aéraulique « Plénum Positif Guidé » & Montage Latéral Symétrique

### 5.1 Bilan Thermique & Justification Latéral Symétrique vs Frontal

* **Pourquoi pas dans le bassin (`Z < 1033 mm`) ?** Le roulement `RB8016` et le carter plein du moteur `RS-06` (`+/- 95 deg`) ferment la liaison bassin-torse, et l'arc de la `Waist_Plate` doit être obturé côté faisceau.
* **Pourquoi en montage latéral symétrique (`-Y / +Y`) plutôt qu'en façade avant (`-X`) ?** L'essai CAO comparatif dans `Torse bassin` a mis en évidence 4 avantages décisifs du montage latéral (`X = +2,0..+52,0 mm`, `Z = 1058,5..1110,2 mm`) :
  1. **Lumière de câblage avant (`Waist_Plate_7075`) libérée** : en montage frontal (`-X`), les blowers recouvraient `~70-80 %` du croissant de passage des câbles ; plaqués sur les flancs latéraux (`Y = -68,50` / `+85,84 mm`), ils libèrent **`124,3 mm` de large (`Y = -53,5..+70,8 mm`)**.
  2. **Gain d'encombrement interne (`+16 mm`)** : jeu latéral de **`32,63 mm`** face à `Equerre waist` et `1,46 mm` devant `Corniere basse` (`X = +53,46 mm`), libérant le volume central pour le bloc puissance `48 V`.
  3. **Symétrie de soufflage sous les batteries** : les `2` blowers identiques (tournés de `180 deg` autour de `Z` : buse droite côté `+X`, buse gauche côté `-X`) soufflent tous deux à **`+Z` plein axe sous les paniers `Panier_Batterie_Droit` et `Panier_Batterie_Gauche`**, totalement dégagés de `Support Batterie Central` (`39,4 mm` de chambre de tranquillisation avant `Z = 1149,64 mm`).
  4. **Accessibilité visserie préservée** : les `4` vis `M4x18 [92290A161]` (`17,26` / `24,18 mm` de jeu) et les `4` vis `M4x14` de `Corniere basse` (`15,06` / `23,29 mm`) restent `100 %` accessibles verticalement.
* **Bilan thermique estimé** :
  * Chaleur interne à évacuer : **`~35-45 W`** en veille IA (`Jetson + DC-DC`) et **`~70-110 W`** en marche active (`+ batteries + conduction RS-04`).
  * Débit cible pour maintenir `Delta_T <= 15 deg C` (`T_interne <= 40 deg C` pour `25 deg C` ambiant) : `Q = P / (1200 * Delta_T)` -> **`20 à 30 m3/h` réels**. Les `2x blowers 5015` haute pression (`100-240 Pa`) maintiennent ce flux à travers les 3 étages sans décrocher, tout en conservant une légère surpression positive dans les jeux `2 mm` des épaules `RS-04` (barrière anti-poussière).

### 5.2 Les 4 Règles CAO Obligatoires & Intégration des Blowers 5015

Pour éviter que l'air injecté en bas ne s'échappe par la taille ou ne stagne sous les batteries, **4 points mécaniques** structurent le circuit (dont `2` déjà modélisés en `v19`) :
1. **Logements latéraux des `2x blowers 5015` sur `Torse bassin` (`✅ Modélisé en v19`, masse `177,97 g`)** :
   * **Évidements plats verticaux** : `Y_flat = -68,50 mm` (droit) et `+85,84 mm` (gauche), `X = +1,0..+52,5 mm`, `Z = 1057,5..1110,42 mm` (congés bas `R = 2,0 mm`, débouchant en haut pour insertion verticale) — peau externe résiduelle **`>= 4,20 mm`** au point le plus pincé (`Z = 1075 mm`).
   * **Ouïes `Ø 32,0 mm` + ailettes** : centrées en `(X = +27,0 mm, Z = 1083,5 mm)`, équipées de **`3` ailettes horizontales inclinées `~29 deg` vers le bas-extérieur** (ép. `1,6 mm`, prof. `2,9 mm`, jeu `0,4 mm` face blower, imprimables sans support, `~70 %` de passage libre).
   * **Bossages & trous borgnes pour inserts `Ruthex` (`Ø 5,6 mm`, invisibles de l'extérieur)** :
     * `2` oreilles hautes (`Z = 1104,0 mm` ; droit `X = +6,5`, gauche `X = +47,5`) : bossage d'appui **`Ø 10,0 mm`** rattrapant la courbure (`3,2-3,4 mm`), borgne `Ø 5,6 x 5,8 mm` (**`2,13 mm`** de peau externe, insert `Ruthex M4` ou `M4S`).
     * `2` oreilles basses (`Z = 1063,0 mm` ; droit `X = +47,5`, gauche `X = +6,5`) : appui déjà plan, borgne `Ø 5,6 x 3,6 mm` (**`1,20 - 1,22 mm`** de peau externe, insert **`Ruthex M4S` court `4,0 mm`** ou `M3S` + rondelle).
   * **Filtration sans retouche CAO** : `2x` disques `Ø 38 mm` en **maille `mesh` nylon / PVC PC (`0,3-0,4 mm`)** placés sur `Y_flat` dans le jeu exact de `0,4 mm` avant vissage des blowers.
2. **Cheminée verticale complète sur `Panier_Batterie` & `Capot_Droit/Gauche` (`✅ Modélisée en v17`)** :
   * Les paniers `Panier_Batterie_Droit` (`169,60 g`) et `Panier_Batterie_Gauche` (`169,62 g`) disposaient déjà d'alvéoles hexagonales sur leurs flancs, leur face arrière et **leur fond inférieur (`Z = 1149,6 mm`)**.
   * Pour éviter de piéger l'air chaud sous des couvercles pleins, **`Capot_Droit` et `Capot_Gauche` (`Z = 1264,07..1266,41 mm`) ont été ajourés en CAO chacun de `30` alvéoles hexagonales fermées et congédiées** (`R_ext = 7,5 mm`, `13,0 mm` entre-plats, nervures `3,5 mm`, congés `R = 1,2 mm`, marge `>= 5,0 mm` dans la poche et dégagement complet des pattes `Fixation_Batterie` et des vis `M3`).
   * Section libre ajoutée : **`43,70 cm2` par capot (`87,40 cm2` au total)** avec un gain de masse de **`-5,73 g`/capot** (`32,34 g -> 26,61 g`, soit **`-11,46 g`** sur l'ensemble) et une convection ascendante continue bas -> haut vers l'étage thorax.
3. **Monter le passe-fil fendu `TPU 95A` sur l'arc `Waist_Plate_7075` côté `-X`** : indispensable pour obturer l'espace autour du faisceau juste sous les blowers bas frontaux et empêcher `60-80 %` de l'air soufflé de fuir immédiatement vers le bassin.
> [!NOTE]
> **Mise à jour découpe Qidi Plus 4 & grille Jetson (`27/12/2026` — PhysCAD)** : Sur `Carenage_Pectoral_Avant` (`-X`, logo `M` rebouché affleurant), la coque est scindée à `Z = 1255,0 mm` (`Haut 60,17 g` + `Bas 43,48 g`). Sur `Carenage_Dorsal_Arriere` (`+X`), la coque est scindée en `3` pièces (`Dorsal_Haut 51,56 g` fixe, `Trappe_Batteries_Magnetique 69,17 g` à `8x S-08-03-N`, `Bandeau_Dorsal_Bas 11,58 g` fixe) avec arche à `Z = 1278,0 mm` ; les **`2` fentes basses de la grille Jetson** (`Z = 1270,5` et `1277,5 mm`) ont été **rebouchées et décalées de `+14 mm`** (`Z = 1333,5` et `1340,5 mm`) pour préserver les `25,6 cm2` de passage libre et mieux centrer la grille devant la Jetson (`Z = 1274,1..1359,25 mm`). Le joint d'arche `0,35 mm` passe juste sous la `3e` fente (`Z = 1282,5 mm`).

4. **Grille d'extraction / admission centrée sur la Jetson dans le dos (`✅ Validée en v25`, `25,61 cm2`, recalée `+14 mm` le `27/12/2026`)** : après rebouchage de la fenêtre `Platine_Connectique_Facade`, `9` fentes oblongues (`H = 4,0 mm`, pas `7,0 mm`, nervures `3,0 mm`, largeurs `56 / 70 / 78 / 80 / 80 / 80 / 78 / 70 / 56 mm`, **`Z = 1282,5..1342,5 mm`** après décalage des `2` fentes basses).

---

## 6. Checklist des Modifications CAO Fusion 360 & Validation Atelier

- [x] **Logements & Blowers `5015` Latéraux (`Torse bassin`) — ✅ Validé en `v54_assainissement v19/v25`** : gabarit `Sunon_MF50151VX_5015` (`2x`, `35,56 g` PBT CAO / `~30 g` constructeur), évidements plats `Y_flat = -68,50 / +85,84 mm` (`0` collision, lumière avant libérée sur `124,3 mm`), ouïes `Ø 32 mm` + `2x 3` ailettes `29 deg`, `2x` bossages `Ø 10 mm` et `4x` trous borgnes `Ø 5,6 mm` (`Ruthex M4/M4S`). *(Reste à découper : `2x` disques `mesh` nylon `0,3-0,4 mm` `Ø 38 mm` au montage.)*
- [x] **Jetson Orin Nano Super + Support PA12-CF + Évidement `Torse_Haut_C1` — ✅ Certifié en `v54_assainissement v25`** : composant `Jetson_Orin_Nano_Super` (`166,13 g` ABS, `103,04 x 90,94 x 34,82 mm`, position verrouillée `Position_Jetson_Option1_Arriere`), évidement large `144 mm` (`Y = -63,33..+80,67 mm`, paroi `>= 5,11 mm`) + échancrure nervure centrale (`Z = 1377,5..1398,5 mm`, `Torse_Haut_C1 = 699,55 g`, `-15,75 g`), platine `Support_Jetson_Orin_Nano_PA12CF` (`39,56 cm3`, **`27,69 g PA12-CF`**, `4x Ruthex M2.5`, **`2x M5x80 [91290A276]`** sur oreilles extérieures décalées `+5,0 mm`, `2x M5x70 [91290A272]` intérieures + liaison `Rigide_Vis_M5x70_Interne_G`).
- [x] **Rebouchage `Platine_Connectique_Facade` + Grille Jetson centrée + Bandeau Bas `4` commandes — ✅ Validé en `v54_assainissement v25`** : `Platine_Connectique_Facade:1` masquée, fenêtre rebouchée par `Loft` `5` sections + `Trim R = 24 mm` (`Carenage_Pectoral_Haut = 127,52 g`, **`-4,95 g` nets** vs `112,46 + 20,01 g`, ressaut max `0,27 mm` invisible en impression mat `0,20 mm`), `9` fentes centrées `Z = 1298,5 mm` (`25,61 cm2` libres, **`57,9 %`** face rotor), bandeau bas `Z = 1108 mm` (`Ø 12,2 / 16,2 / 16,2 / 16,2 mm`). *(Reste à supprimer ou archiver `Platine_Connectique_Facade:1` dans l'arbre CAO et définir les références exactes des `4` commandes panneau.)*
- [x] **Cheminée Batteries (`Panier` + `Capot`) — ✅ Validé en `v54_assainissement v17/v25`** : fond et parois des paniers `Panier_Batterie_Droit/Gauche` déjà alvéolés d'origine ; capots supérieurs `Capot_Droit` et `Capot_Gauche` ajourés de `2x 30` alvéoles hexagonales symétriques (`87,40 cm2` ouverts, `26,61 g`/capot, gain `-11,46 g`, extraction `+X` et pattes `Fixation_Batterie` préservées).
- [ ] **Passe-fil Waist** : modéliser le bouchon/passe-fil fendu `TPU 95A` sur l'arc de `Waist_Plate_7075` (côté `-X`).
- [x] **Supports internes `PA12-CF` (`11/11` boulonnés, `0` mock ABS) — ✅ Validé en `Torse-123 v54_assainissement` (`2026-12-21T23:13:49`)** :
  - `Platine_Pectorale_Droite_PA12CF` (`18,34 g`) + **`Bloc_4x_MINI_58V_Bras_Tete` (`22,00 g`, ex-`Mock_Fusibles_BrA`)** ;
  - `Platine_Pectorale_Gauche_PA12CF` (`19,98 g`) + **`Teensy41_ISO1042_Upper`** (verticale, `MicroUSB` `+Z`, `3x CAN` `+Y`) ;
  - `Pont_Pectoral_Couche2_PA12CF` (`30,11 g`, tablette M3 `Module_TVS_Condos_Bus48V` + mortaise `Support_RSD30L5_5V`) ;
  - `Support_RSD30L5_5V_PA12CF` (`22,22 g` monobloc ancré en 3 points au squelette : `2x` inserts M4 sous `Support Batterie Central`, `1x` insert M3 sur `Support_Abdomen_Gauche`, tenon/mortaise sous `Pont_Pectoral_Couche2`) ;
  - `Support_Bassin_Plateau_Bas_PA12CF` (`16,37 g`, collerette M5 `4 mm` + `2x MIDI 50 A`) et `Support_Bassin_Rack_Arriere_PA12CF` (`30,92 g` monobloc `4x M4` + `Teensy41_ISO1042_Lower` plaquée `0,00 mm`).
- [ ] **Finalisation avant usinage/impression** : aligner/ajouter les `4x` M4 sur `Waist_Plate_7075` (CNC) pour `Support_Abdomen_Droit/Gauche`, figer les `4` organes dorsaux (`Keepout_Switch_1..4`) et vérifier l'épaisseur du PCB nu `Waveshare USB-HUB-7U`.
- [ ] **Protocole de validation thermique atelier (jalon Roadmap)** : après montage du prototype global `PA12-CF`, relever `tegrastats` (`20 min` en mode `25 W` Super Mode, torse fermé, charge CPU/GPU simulée) + télémétrie CAN température `RS-04` (`< 55 deg C`) et régler la courbe PWM des `2x blowers 5015`.
