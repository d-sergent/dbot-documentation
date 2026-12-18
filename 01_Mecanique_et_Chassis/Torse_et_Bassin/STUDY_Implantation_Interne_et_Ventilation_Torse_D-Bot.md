---
type: study
title: Étude d'Implantation Interne, Platines Électroniques & Ventilation — Torse D-Bot V1
subsystem: Torse_et_Bassin
status: active
superseded_by: ""
cad_source: Torse-123 v54_assainissement
cad_version: v17
updated: 2026-12-18
depends_on:
  - ./SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md
  - ./DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md
  - ../../02_Electronique_et_Energie/FINAL_CONSOLIDE_02_Electronique_et_Energie.md
  - ../../02_Electronique_et_Energie/FINAL_Bilan_Tensions.md
---

# Étude d'Implantation Interne, Platines Électroniques & Ventilation — Torse D-Bot V1

> **Statut** : Étude d'ingénierie active (`18/12/2026`) — Remplace définitivement l'ancienne architecture à tuyères convergentes d'épaule (`Noctua NF-A4x20`) et fige l'implantation interne avant finalisation CAO de `Torse-123 v54_assainissement v17` et impression du prototype global `PA12-CF`.  
> **Source métrologique** : [`SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md`](./SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md) (`Torse-123 v54_assainissement v17`).  
> **Référentiel électronique** : [`FINAL_CONSOLIDE_02_Electronique_et_Energie.md`](../../02_Electronique_et_Energie/FINAL_CONSOLIDE_02_Electronique_et_Energie.md) et [`FINAL_Bilan_Tensions.md`](../../02_Electronique_et_Energie/FINAL_Bilan_Tensions.md).

---

## 📑 Sommaire

- [**1. Contexte & Abandon Définitif des Tuyères d'Épaule**](#1-contexte--abandon-définitif-des-tuyères-dépaule)
- [**2. Inventaire Exhaustif des Composants Embarqués dans le Torse & Cotes Réelles**](#2-inventaire-exhaustif-des-composants-embarqués-dans-le-torse--cotes-réelles)
- [**3. Sourcing France Validé (Convertisseurs Plats, Blowers 5015 & Hub USB OEM Nu)**](#3-sourcing-france-validé-convertisseurs-plats-blowers-5015--hub-usb-oem-nu)
  - [3.1 Convertisseurs Plats Châssis Mean Well RSD-L (Conrad.fr)](#31-convertisseurs-plats-châssis-mean-well-rsd-l-conradfr)
  - [3.2 Blowers Radiaux 5015 12 V (50 x 50 x 15 mm)](#32-blowers-radiaux-5015-12-v-50-x-50-x-15-mm)
  - [3.3 Hub USB Industriel 5 V : Waveshare USB-HUB-7U (Commandé)](#33-hub-usb-industriel-5-v--waveshare-usb-hub-7u-commandé)
- [**4. Architecture d'Implantation sur 3 Étages (Torse-123 v54_assainissement v17)**](#4-architecture-dimplantation-sur-3-étages-torse-123-v54_assainissement-v17)
- [**5. Circuit Aéraulique « Plénum Positif Guidé » & Fixation Basse Frontale**](#5-circuit-aéraulique-plénum-positif-guidé--fixation-basse-frontale)
  - [5.1 Bilan Thermique & Justification Bassin vs Torse Bas Frontal](#51-bilan-thermique--justification-bassin-vs-torse-bas-frontal)
  - [5.2 Les 4 Règles CAO Obligatoires & Fixation des Blowers 5015](#52-les-4-règles-cao-obligatoires--fixation-des-blowers-5015)
- [**6. Checklist des Modifications CAO Fusion 360 & Validation Atelier**](#6-checklist-des-modifications-cao-fusion-360--validation-atelier)

---

## 1. Contexte & Abandon Définitif des Tuyères d'Épaule

Dans la version antérieure de [`DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md`](./DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md), le refroidissement interne reposait sur deux tuyères imprimées en 3D reliant des ventilateurs `40 x 40 x 20 mm` (`Noctua NF-A4x20` / `Sunon KDE1204PKV3`) à l'alésage `Ø 124 mm` entourant chaque moteur d'épaule `RS-04`.

L'inspection géométrique de l'assemblage quasi final **`Torse-123 v54_assainissement v17`** invalide techniquement cette piste et confirme son **abandon définitif** :
1. **Absence de dégagement coaxial derrière les `RS-04`** : immédiatement derrière le stator `Ø 120 mm`, l'espace est intégralement occupé par la `Bride Epaule v87` (`Ø 120 x 33,2 mm`), le `Tube transverse Epaules` (`60 x 60 x 2 mm`, `L = 80,07 mm`), les faisceaux `48 V / CAN` sortant des croissants ouverts, la `colonne vertébrale` et les nervures internes de `Torse_Haut_C1`. Les `80 à 100 mm` libres nécessaires pour former un cône convergent propre n'existent pas.
2. **Dissipation des `RS-04` d'épaule déjà assurée par conduction** : sur un bipède, les épaules travaillent à couple moyen modéré, leur carter avant reste à l'air libre, et chaque stator est couplé via un film de pâte thermique (*Noctua NT-H1* ou *Arctic MX-4*) à plus de **`1,3 kg` d'Aluminium `7075 / 6060`** (`2x Bride Epaule` + `2x Tube 60x60` + `2x Insert` + `2x semelle éclisse` + `colonne vertébrale`).
3. **Priorité thermique réelle** : la vraie contrainte d'un torse fermé en **`PA12-CF`** (matériau thermiquement isolant) est d'empêcher la montée en température de la poche d'air interne autour de la **NVIDIA Jetson Orin Nano Super (`25 W`)**, des **convertisseurs DC-DC** et des **2 packs batteries `48 V`**.

![Implantation Interne et Circuit Aéraulique du Torse](./media/schema_implantation_interne_ventilation_torse.svg)

*Schéma d'ingénierie de l'implantation interne 3 étages et du circuit aéraulique Plénum Positif Guidé dans `Torse-123 v54_assainissement v17`. Panel 1 : Coupe sagittale X-Z (`+X` dos à gauche, `-X` poitrine avant à droite) et flux d'air bas-avant -> haut-dos traversant les paniers et capots batteries ajourés. Panel 2 : Détail d'intégration mécanique d'un blower `5015` sur la paroi basse frontale (`-X`). Panel 3 : Bilan thermo-aéraulique et références France validées.*

---

## 2. Inventaire Exhaustif des Composants Embarqués dans le Torse & Cotes Réelles

Rappel des éléments **hors torse** (pour éviter tout doublon d'encombrement) : `OAK-D Pro` + `ReSpeaker XVF-3800` + HP `5 W` -> Tête ; `2x DROK 25 A` + `2x XIAO ESP32-S3` + `2x Waveshare 25514` -> Avant-bras / Mains ; `2x Mini-busbars` + `2x XIAO ESP32-S3` + `2x TCA9548A` + `8x WowRobo eFlesh` -> Tibias / Pieds ; `RobStride RS-06` -> Bassin.

> [!NOTE]
> **Convention d'orientation CAO réelle (`Torse-123 v54_assainissement v17`)** :
> * **ARRIÈRE / DOS du robot = côté `+X` CAO (`X = +128..+171 mm`, panneau bleu)** : porte la `Platine_Connectique_Facade` (`12V / DEBUG / 48V`) et la glissière d'extraction des paniers batteries.
> * **AVANT / POITRINE du robot = côté `-X` CAO (`X = -71,7..+21,8 mm`, panneau vert bombé)** : face pectorale bombée et bas frontal au-dessus du bassin.
> *(Attention : dans Fusion 360, les noms historiques `Carenage_Pectoral_Haut` côté `+X` et `Carenage_Lombaire_Arriere` côté `-X` sont inversés par rapport au sens réel du robot.)*

> [!IMPORTANT]
> **Statut de la Sony Spresense vs `BMI270` en CAO** : seuls les `4` perçages `Ø 2,70 mm` de l'**IMU `SparkFun BMI270`** (`25,4 x 25,4 mm`) sont déjà percés sur la `colonne vertébrale` haute (`Z_loc = +81,58 mm`, flanc droit). Le support de la **Sony Spresense** (`Spresense_Mount`) ainsi que toutes les platines électroniques et puissance `48 V` restent **à modéliser** dans `Torse-123`.

| Catégorie | Composant à loger dans le torse | Dimensions (`L x l x H`) | Statut CAO (`v54_assainissement v17`) | Contraintes d'implantation & câblage |
| :--- | :--- | :---: | :---: | :--- |
| **Énergie** | `2x` Packs batteries `48 V` (paniers + capots cheminée) | `2x (115,8 x 76,5 x 105 mm)` utiles | **Modélisé (Cheminée 87,4 cm2)** | Extraction arrière (**`+X`**) libre ; fond déjà alvéolé + `Capot_Droit/Gauche` ajourés (`2x 30` hex.) |
| **Dos (Connectique)** | `Platine_Connectique_Facade` (`12V / DEBUG / 48V`) | `129,4 x 144,4 x 33,7 mm` | **Modélisé** (côté dos `+X`) | Conserver `25-35 mm` dégagés devant la face interne pour les fiches |
| **Capteur** | **IMU `SparkFun BMI270`** (`SEN-22397`) | `25,4 x 25,4 x 6 mm` | **Percé en CAO** (colonne haute) | Câble Qwiic I2C `< 15-20 cm` vers Spresense |
| **Calcul IA** | **NVIDIA Jetson Orin Nano Super** (`8 Go`, DevKit) | `~103 x 91 x 35 mm` (+`25 mm` fiches) | **À modéliser** | Source chaude n°1 (`25 W`), accès USB/debug, dégagement `>= 15 mm` |
| **Cervelet** | **`2x Teensy 4.1` + `2x SK Pang Triple CAN LCD`** | `2x (106 x 51 x 25 mm)` | **À modéliser** | Écrans `240x240` visibles capot arrière ouvert ; `6` départs CAN |
| **USB / Isol.** | **`1x Waveshare USB-HUB-7U`** (`7P` USB 2.0 `5 V`) + **`2x ADuM3160`** | `138 x 51 x 21 mm` (ou PCB nu) + `2x (55 x 20 x 12 mm)` | **À modéliser** *(✅ Commandé `17/12/2026`)* | Alimenté en `5 V` par `RSD-30L-5` ; clips/supports `ADuM3160` |
| **Supervision** | **Sony Spresense** (`Main + Ext. CXD5602PWBEXT1`) | `68,6 x 53,3 x 20 mm` | **À modéliser** | Proche `BMI270` (I2C), Jetson (`D12` `5 Hz`), Teensys (`D2`), `JP1 = 3,3 V` |
| **Sécurité PCB** | Mini-carte sécurité (`15k/1k + Zener`, `1x D4184`, MOSFET `D10`) | `~60 x 45 x 20 mm` | **À modéliser** | Co-implantée sur le support Spresense |
| **Puissance 48V** | **Contacteur DC `TE/Kilovac LEV100` ou `EVC135`** | `~64 x 42 x 66 mm` (`~200 g`) | **À modéliser** | Lourd + câbles `12 AWG` -> étage bas sur platine isolante rigide |
| **Puissance 48V** | **Bus-bar central `150 A`** + condos `1000 uF` / TVS `58-60 V` | `~145 x 40 x 35 mm` | **À modéliser** | Centralise `6` départs puissance + `XT90-S` |
| **Puissance 48V** | **Chopper `57-58 V`** + **`2x` Résistances `100 W`** + Précharge `25 W` | Module `65 x 45 x 25` + `2x (60 x 32 x 16 mm)` | **À modéliser** | Plaquage thermique des `2x 100 W` sur `Waist_Plate_7075` |
| **Protections** | Fusible `ANL 80 A` + bloc porte-fusibles + Inter `15 A` + **E-Stop NC** | ANL `70 x 25 x 25` + Bloc `85 x 55 x 30 mm` | **À modéliser** | E-Stop accessible extérieurement (haut dos / épaule haute) |
| **DC-DC (Br. A)** | **`2x Mean Well RSD-60L-12`** + **`1x Mean Well RSD-30L-5`** | `2x (128 x 60 x 25)` + `1x (113 x 60 x 25 mm)` | **À modéliser** *(✅ Commandés `17/12/2026`)* | Format plat `1U` (`25 mm` d'épaisseur), tenue `18 - 72 VDC` |
| **Ventilation** | **`2x Sunon MF50151VX-B00U-A99`** (`5015` `12 V`) + **`1x D4184`** | `2x (51 x 51 x 15 mm)` + `34 x 17 x 12 mm` | **À modéliser** *(✅ Commandés `17/12/2026`)* | Bas frontal torse (`-X`, `Z = 1050..1125 mm`, G/D) |

---

## 3. Sourcing France Validé (Convertisseurs Plats, Blowers 5015 & Hub USB OEM Nu)

### 3.1 Convertisseurs Plats Châssis Mean Well RSD-L (Conrad.fr — ✅ Commandés `17/12/2026`)

Les anciens modules Rail DIN `Mean Well DDR` (`54,5` à `102 mm` de profondeur) sont remplacés par la série **ferroviaire plate châssis `Mean Well RSD-L` (`1U = 25 mm` d'épaisseur)**, **✅ commandée chez Conrad.fr le `17/12/2026`** (`134,97 EUR` TTC les `3` unités) et certifiée **`18 - 72 VDC`** en entrée (couvrant largement les pointes `58 - 60 V` et la coupure basse `39,0 V`) :

| Rail | Référence commandée (Code Conrad) | Entrée DC | Sortie | Dimensions (`L x l x H`) | Affectation |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **IA (`12 V`)** | **`Mean Well RSD-60L-12`** (`1761280 - 62`, `47,99 EUR`/u) | `18 - 72 VDC` | `12 V / 5 A` (`60 W`) | `128 x 60 x 25 mm` | Dédié **Jetson Orin Nano Super** (`9-20 VDC` natif, `~35 W` réels) |
| **12 V Logique** | **`Mean Well RSD-60L-12`** (`1761280 - 62`, `47,99 EUR`/u) | `18 - 72 VDC` | `12 V / 5 A` (`60 W`) | `128 x 60 x 25 mm` | `2x SK Pang Teensy`, bobine contacteur, `2x Sunon 5015` (`~0,34 A`), solénoïdes *(si dégelés)* |
| **5 V Always-On** | **`Mean Well RSD-30L-5`** (`1761275 - 62`, `38,99 EUR`) | `18 - 72 VDC` | `5 V / 6 A` (`30 W`) | `113 x 60 x 25 mm` | **Sony Spresense** (`~1 A`), `BMI270`, **`1x Waveshare USB-HUB-7U`** (`<= 4 A`) |

> [!WARNING]
> **Règles de sélection Conrad.fr (anti-erreur de commande)** :
> 1. Exiger impérativement le suffixe **`L`** (`18 - 72 VDC`, ex. `RSD-60L-12`, `RSD-30L-5`). Les versions **`G`** (`9 - 36 VDC`) claquent instantanément sur bus `48 V`.
> 2. Écarter la série **`SD-50C`** (`159 x 97 x 38 mm`, trop encombrante pour le torse).

### 3.2 Blowers Radiaux 5015 12 V (50 x 50 x 15 mm — ✅ Commandés `17/12/2026`)

* **Analyse du lot Amazon `CAIHINIER YD5015HSL` (`10,99 EUR` les `4`)** : écarté malgré son format `50 x 50 x 15 mm` en raison de ses paliers lisses (*sleeve bearings*, usure rapide en vertical/chocs) et de son débit trop faible (`3,72 CFM` = `6,3 m3/h`).
* **Modèle retenu & commandé (`17/12/2026`, Amazon.fr, `10,33 EUR`/u)** : **`2x Sunon MF50151VX-B00U-A99`** (`12 V`, `2,04 W`, `6000 tr/min`, palier magnétique **MagLev / Vapo**, `~4,5 à 5,4 CFM` sous très haute pression statique jusqu'à **`~240 Pa`**). *(Alternative équivalente en cas de rechange : `GDSTIME 5015 12V Dual Ball Bearing`.)*
* **Pilotage PWM sans surcoût** : ces blowers étant en `2` fils nus (`+12 V / GND`), les deux unités sont montées en parallèle sur **1 module MOSFET `D4184` (`AOD4184 + PC817`) déjà en stock atelier (`6x`)**, alimenté en `12 V Logique` (tester une fréquence PWM basse `30-100 Hz` sur banc pour éviter tout sifflement moteur MagLev).

### 3.3 Hub USB Industriel 5 V : Waveshare USB-HUB-7U (✅ Commandé `17/12/2026`)

* **Pourquoi le Hub reste indispensable (et pourquoi l'USB 2.0 est idéal)** : la Jetson Orin Nano ne dispose que de **`4` ports USB 3.2 natifs**, alors que le robot complet connecte **`9` périphériques USB en permanence** :
  * *En direct sur `2` ports USB 3.2 de la Jetson* : **`OAK-D Pro`** (USB 3.0, `~4,5 W`) + **`ReSpeaker XVF-3800`** (audio `5 W` HP), en laissant `1` port USB 3.2 libre pour debug/SSD.
  * *Centralisés sur le Hub (`7` périphériques USB 2.0 Full Speed `12 Mbps`, total `< 5 Mbps` soit `~1 %` des `480 Mbps`)* : **`2x Teensy 4.1`** (via `2x ADuM3160`), **`Sony Spresense`**, **`2x XIAO ESP32-S3` (Mains)** et **`2x XIAO ESP32-S3` (Pieds)**.
* **Modèle retenu & commandé (`17/12/2026`, Amazon.fr, `28,59 EUR` TTC)** : **`1x Waveshare USB-HUB-7U`** (`7` ports USB 2.0 industriels avec architecture **MTT**, prise hôte robuste **USB-B**, entrée **`DC 5 V` dédiée** alimentée par `RSD-30L-5`, `1,2 A` max/port, protections ESD et **anti-backpowering intégré** -> aucun fil `+5 V` à couper sur le câble vers la Jetson). Dimensions `138 x 51 x 21 mm` (fixation directe par pattes ou PCB nu extrait du boîtier).
* **Note d'exclusion** : les cartes `Waveshare USB HUB HAT` / `USB HUB HAT (B)` (`4` ports USB 2.0) ont été **écartées** car elles sont uniquement *bus-powered* (aucune entrée d'alimentation `5 V` externe dédiée).

---

## 4. Architecture d'Implantation sur 3 Étages (`Torse-123 v54_assainissement v17`)

L'architecture interne exploite les cotes `X / Y / Z` réelles de `AUDIT_METROLOGIQUE_Torse_et_Bassin.json` **sans modifier une seule pièce usinée CNC** (`colonne`, `Waist_Plate_7075`, `Brides Epaule`, `Tubes 60x60`) :

| Étage | Plage `Z` (Hauteur libre) | Zone `X / Y` | Composants implantés | Mode de fixation (`PA12-CF`) |
| :--- | :---: | :--- | :--- | :--- |
| **1 — Abdomen (Admission Avant & Puissance)** | `1042,4 .. 1138,5 mm` (`96 mm`) | **Bas Frontal (`-X`, G & D de colonne)** | **`2x Blowers radiaux 5015 12 V`** (`Y ~ -45` et `Y ~ +60 mm`, `Z = 1050..1125`) + **Passe-fil `TPU 95A`** sur arc `Waist_Plate` (`-X`) | Méplat interne + joint `TPU 95A` + `2` inserts `Ruthex M3/M4` ; passe-fil fendu sur arc |
| **1 — Abdomen** | `1042,4 .. 1138,5 mm` | **Centre-Droit (`-Y`, côté dos `+X`)** | **Contacteur DC `LEV100/EVC135`** + **Fusible `ANL 80 A`** + **Précharge `25 W`** | Platine basse isolante `PA12-CF` reprise sur `Waist_Plate` / `Corniere basse` |
| **1 — Abdomen** | `1042,4 .. 1138,5 mm` | **Centre-Gauche (`+Y`, côté dos `+X`)** | **Bus-bar `150 A`** + **Chopper `57-58 V`** + **`2x` Résistances `100 W`** | `2x 100 W` plaquées à la pâte thermique sur `Waist_Plate_7075` |
| **2 — Médian (Batteries)** | `1138,5 .. 1281,6 mm` (`143 mm`) | **Latéral G/D (`X = -59,5..+126,1 mm`)** | **`2x` Paniers + `2x` Capots Batteries** (`26,61 g`/capot, extraction dos **`+X`**) + `Platine_Connectique_Facade` au dos (`X = 136,8..170,6`) | Existant (`Support Batterie Central` + cheminée haute `2x 30` alvéoles `87,40 cm2` intégrée en `v17`) |
| **3 — Thorax Haut (Dos `+X`)** | `1290 .. 1450 mm` (`160 mm`) | **Poche Dos-Haut (`+X`, au-dessus de la platine connectique)** | **NVIDIA Jetson Orin Nano Super (`25 W`)** (flux orienté vers la persienne haute dos, accès direct aux ports au dos) | **Platine Dos amovible `PA12-CF`** fixée par **colliers sur les tubes `60x60`** |
| **3 — Thorax Haut (Sommet)** | `1380 .. 1465 mm` | **Sommet Colonne (`Z_loc = +63..+100 mm`)** | **IMU `BMI270`** (flanc droit, percé) + **Sony Spresense + carte sécurité** (flanc gauche / pontet) | Support `PA12-CF` repris sur flanc colonne / `Equerre cou` |
| **3 — Thorax Haut (Poitrine `-X`)** | `1282 .. 1455 mm` (`173 mm`) | **Grande Poche Pectorale Avant-Haute (`-X`, `~85-100 mm` prof. libre)** | **`2x Teensy 4.1 / SK Pang LCD`** + **`2x ADuM3160`** + **`1x Waveshare USB-HUB-7U`** + **`2x RSD-60L-12`** + **`1x RSD-30L-5`** (`25 mm`) + **Fusibles Br. A** + **Inter `15 A`** + **`1x D4184`** | **Platine Pectorale `PA12-CF`** reprise par colliers `60x60` / `Plastron` |
| **3 — Accès Externe Dos** | `~1390 .. 1450 mm` | **Haut du Dos (`+X`, au-dessus de `Platine_Connectique_Facade`)** | **Persienne extraction `15-25 cm2`** (face Jetson) + **Bouton E-Stop NC** | Découpe dédiée dans la coque arrière (`+X`) |

---

## 5. Circuit Aéraulique « Plénum Positif Guidé » & Fixation Basse Frontale

### 5.1 Bilan Thermique & Justification Bassin vs Torse Bas Frontal

* **Pourquoi pas dans le bassin (`Z < 1033 mm`) ?** Le roulement `RB8016` et le carter plein du moteur `RS-06` (`+/- 95 deg`) ferment la liaison bassin-torse, et l'arc de la `Waist_Plate` doit être obturé côté faisceau.
* **Pourquoi en bas frontal du torse (`-X`, `Z = 1050..1125 mm`) ?** À l'avant du torse (côté poitrine `-X`), juste au-dessus de `Waist_Plate_7075` et devant le bloc puissance (`+X`/centre), il reste de chaque côté de la colonne une tranche libre où les `2x blowers 5015` (`15 mm` d'épaisseur) s'intègrent sans conflit et soufflent **à `90 deg` directement vers le haut (`+Z`)** — créant un balayage ascendant naturel **Avant-Bas (`-X`) -> Haut-Dos (`+X`)** : `Blowers 5015` -> `Bloc puissance / Paniers batteries` -> `Poche pectorale (Teensys / Hubs / RSD-L)` -> `Jetson Orin Nano` -> `Persienne haute dos (+X)`.
* **Bilan thermique estimé** :
  * Chaleur interne à évacuer : **`~35-45 W`** en veille IA (`Jetson + DC-DC`) et **`~70-110 W`** en marche active (`+ batteries + conduction RS-04`).
  * Débit cible pour maintenir `Delta_T <= 15 deg C` (`T_interne <= 40 deg C` pour `25 deg C` ambiant) : `Q = P / (1200 * Delta_T)` -> **`20 à 30 m3/h` réels**. Les `2x blowers 5015` haute pression (`100-240 Pa`) maintiennent ce flux à travers les 3 étages sans décrocher, tout en conservant une légère surpression positive dans les jeux `2 mm` des épaules `RS-04` (barrière anti-poussière).

### 5.2 Les 4 Règles CAO Obligatoires & Fixation des Blowers 5015

Pour éviter que l'air injecté en bas frontal ne s'échappe par la taille ou ne stagne sous les batteries, **4 retouches simples** sur les pièces `PA12-CF` / `TPU 95A` sont requises :
1. **Fixation propre des `2x blowers 5015` en bas frontal (`-X`)** :
   * Imprimer un **méplat interne** derrière la paroi courbe basse avant du plastron (`-X`, `Y ~ -45` et `+60 mm`, `Z ~ 1088 mm`) ;
   * Ménager une **ouverture circulaire discrète `Ø 32 - 34 mm`** munie de `3-4` ailettes inclinées vers le bas (esthétique + anti-projections) ;
   * Prévoir une **glissière de `2 mm`** pour un carré de mousse filtrante **`30 PPI`** démontable de l'intérieur ;
   * Intercaler un **joint mince `TPU 95A` (`1,5 mm`)** et fixer chaque blower sur **`2` inserts laiton `Ruthex M3` (ou `M4`)** en diagonale (`entraxe ~58 mm`) avec sortie de soufflage pointée verticalement vers `+Z`.
2. **Cheminée verticale complète sur `Panier_Batterie` & `Capot_Droit/Gauche` (`✅ Modélisée en v17`)** :
   * Les paniers `Panier_Batterie_Droit` (`169,60 g`) et `Panier_Batterie_Gauche` (`169,62 g`) disposaient déjà d'alvéoles hexagonales sur leurs flancs, leur face arrière et **leur fond inférieur (`Z = 1149,6 mm`)**.
   * Pour éviter de piéger l'air chaud sous des couvercles pleins, **`Capot_Droit` et `Capot_Gauche` (`Z = 1264,07..1266,41 mm`) ont été ajourés en CAO chacun de `30` alvéoles hexagonales fermées et congédiées** (`R_ext = 7,5 mm`, `13,0 mm` entre-plats, nervures `3,5 mm`, congés `R = 1,2 mm`, marge `>= 5,0 mm` dans la poche et dégagement complet des pattes `Fixation_Batterie` et des vis `M3`).
   * Section libre ajoutée : **`43,70 cm2` par capot (`87,40 cm2` au total)** avec un gain de masse de **`-5,73 g`/capot** (`32,34 g -> 26,61 g`, soit **`-11,46 g`** sur l'ensemble) et une convection ascendante continue bas -> haut vers l'étage thorax.
3. **Monter le passe-fil fendu `TPU 95A` sur l'arc `Waist_Plate_7075` côté `-X`** : indispensable pour obturer l'espace autour du faisceau juste sous les blowers bas frontaux et empêcher `60-80 %` de l'air soufflé de fuir immédiatement vers le bassin.
4. **Créer une persienne d'extraction haute dans le dos (`+X`, `15 à 25 cm2` utiles, `Z ~ 1390..1440 mm`)** : placée dans le panneau bleu arrière au-dessus de `Platine_Connectique_Facade`, face à la sortie du radiateur de la `Jetson Orin Nano` (ailettes inclinées vers le bas), elle évacue l'air chaud au point le plus haut du dos et supprime toute recirculation sur le radiateur Jetson.

---

## 6. Checklist des Modifications CAO Fusion 360 & Validation Atelier

- [ ] **Plastron & Coques `PA12-CF`** : ajouter les `2` logements bas frontaux (`-X`) pour blowers `5015` (`Ø 32-34 mm`, glissière filtre `30 PPI`, `2x` inserts `Ruthex M3`), la **persienne haute dos (`+X`, `15-25 cm2`)** au-dessus de `Platine_Connectique_Facade` et le perçage externe du bouton **E-Stop NC** au dos (`+X`).
- [x] **Cheminée Batteries (`Panier` + `Capot`) — ✅ Validé en `v54_assainissement v17`** : fond et parois des paniers `Panier_Batterie_Droit/Gauche` déjà alvéolés d'origine ; capots supérieurs `Capot_Droit` et `Capot_Gauche` ajourés de `2x 30` alvéoles hexagonales symétriques (`87,40 cm2` ouverts, `26,61 g`/capot, gain `-11,46 g`, extraction `+X` et pattes `Fixation_Batterie` préservées).
- [ ] **Passe-fil Waist** : modéliser le bouchon/passe-fil fendu `TPU 95A` sur l'arc de `Waist_Plate_7075` (côté `-X`).
- [ ] **Platines `PA12-CF` amovibles** :
  - `Platine_Dos_Jetson` (`+X`, colliers tubes `60x60` -> Jetson face à la persienne haute dos) ;
  - `Support_Spresense` (flanc gauche colonne haute -> Spresense + mini-carte `15k/1k`, `D4184`, `D10`) ;
  - `Platine_Pectorale_Avant` (`-X`, poche avant-haute -> `2x Teensy/SK Pang` + `2x ADuM3160` + `1x Waveshare USB-HUB-7U` + `3x Mean Well RSD-L` `25 mm` + fusibles Br. A + inter `15 A` + `D4184`) ;
  - `Platine_Basse_Puissance` (étage bas côté `+X`/centre -> `LEV100/EVC135` + `Busbar 150 A` + `ANL 80 A` + `Chopper 57-58 V` + `2x 100 W` plaquées sur `Waist_Plate`).
- [ ] **Protocole de validation thermique atelier (jalon Roadmap)** : après montage du prototype global `PA12-CF`, relever `tegrastats` (`20 min` en mode `25 W` Super Mode, torse fermé, charge CPU/GPU simulée) + télémétrie CAN température `RS-04` (`< 55 deg C`) et régler la courbe PWM des `2x blowers 5015`.
