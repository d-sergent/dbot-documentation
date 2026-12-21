---
type: study
title: Étude de Dimensionnement des Batteries Paniers & Mini-Onduleur Logique (D-Bot V1)
subsystem: Power_Distribution
status: active
superseded_by: ""
cad_source: Torse-123
cad_version: v54_assainissement
updated: 2026-12-21
depends_on:
  - ../../01_Mecanique_et_Chassis/Torse_et_Bassin/SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md
  - ../FINAL_CONSOLIDE_02_Electronique_et_Energie.md
  - ./FINAL_Distribution_Arbre.md
  - ../FINAL_Bilan_Tensions.md
---

# Étude de Dimensionnement des Batteries Paniers & Mini-Onduleur Logique (D-Bot V1)

> **Statut** : Étude technique active (Niveau 2) — Consigne les cotes intérieures exactes des 2 paniers batteries (`Torse-123 v54_assainissement`), le comparatif des technologies énergétiques (LiPo / 18650 / 21700 / Semi-Solide / Tout-Solide ASSB), l'abandon du *Hot-Swap* puissance au profit de la topologie **`2x 6S` en série (`= 12S`)**, et l'adoption du **Mini-Onduleur Logique** (*Warm-Swap* `0 ms` sur `Branche A Always-On 18 - 72 VDC`).  
> **Vérité terrain CAO** : `Torse-123 v54_assainissement` (inspection B-Rep directe Fusion 360 du `2026-12-21`, masse Torse + Bassin hors packs batteries **`17,88 kg` / `17 875,12 g`**, `682` instances, `CoM = (+61,08 ; +8,40 ; 1122,02) mm`).  
> **Schéma associé** : voir également l'architecture globale puissance/sécurité dans [architecture_puissance_securite_48v.svg](../media/architecture_puissance_securite_48v.svg).

![Dimensionnement Batteries Paniers et Mini-Onduleur Logique](../media/schema_dimensionnement_batteries_mini_onduleur.svg)

---

## 📑 Sommaire

- [**1. Métrologie Exacte des 2 Paniers Batteries**](#1-métrologie-exacte-des-2-paniers-batteries)
- [**2. Évaluation Comparative des Technologies Actuelles et Futures**](#2-évaluation-comparative-des-technologies-actuelles-et-futures)
  - [2.1 Tableau Comparatif des Capacités dans 2x 0,96 L](#21-tableau-comparatif-des-capacités-dans-2x-096-l)
  - [2.2 Semi-Solide vs Tout-Solide (ASSB) & Impact Masse](#22-semi-solide-vs-tout-solide-assb--impact-masse)
- [**3. Abandon du Hot-Swap Puissance & Choix Topologie 2x 6S Série (= 12S)**](#3-abandon-du-hot-swap-puissance--choix-topologie-2x-6s-série--12s)
  - [3.1 Pourquoi le 12S Série Remplace le Hot-Swap Parallèle](#31-pourquoi-le-12s-série-remplace-le-hot-swap-parallèle)
  - [3.2 Les 3 Options Optimales pour les 2 Paniers Principaux](#32-les-3-options-optimales-pour-les-2-paniers-principaux)
- [**4. Architecture du Mini-Onduleur Logique (Warm-Swap 0 ms Branche A)**](#4-architecture-du-mini-onduleur-logique-warm-swap-0-ms-branche-a)
  - [4.1 Principe Électrique & Piège Tension 6S LiFePO4](#41-principe-électrique--piège-tension-6s-lifepo4)
  - [4.2 Les 2 Packs Optimaux pour le Mini-Onduleur](#42-les-2-packs-optimaux-pour-le-mini-onduleur)
  - [4.3 Règles de Câblage, Recharge & Sécurité Critiques](#43-règles-de-câblage-recharge--sécurité-critiques)
- [**5. Synthèse des Choix Validés & Actions Restantes**](#5-synthèse-des-choix-validés--actions-restantes)

---

## 1. Métrologie Exacte des 2 Paniers Batteries

L'inspection directe des faces planes internes dans **`Torse-123 v54_assainissement`** confirme que **`Panier_Batterie_Droit`** et **`Panier_Batterie_Gauche`** possèdent des dimensions intérieures **strictement identiques** :

- **Longueur intérieure (axe X)** : **`128,83 mm`** (`X = -11,83 mm` à `+117,00 mm`)
- **Largeur intérieure (axe Y)** : **`76,54 mm`**
  - Panier Droit : `Y = -75,37 mm` à `+1,17 mm`
  - Panier Gauche : `Y = +16,17 mm` à `+92,71 mm`
- **Hauteur intérieure (axe Z)** :
  - Fond interne -> rebord haut du panier (`Z = 1153,50 mm` à `1258,50 mm`) : **`105,00 mm`**
  - Fond interne -> plafond intérieur du capot alvéolé fermé (`Z = 1153,50 mm` à `1264,07 mm`) : **`110,57 mm`** (dégagement supplémentaire de **`+5,57 mm`** pour sortie câbles / gaine / BMS)

| Référence de mesure | Dimensions utiles (L x l x H) | Par panier (D = G) | Total (2 paniers) |
| :--- | :---: | :---: | :---: |
| **Volume utile du panier (jusqu'au rebord)** | `128,83 x 76,54 x 105,00 mm` | **`1 035,37 cm3`** (**`1,035 L`**) | **`2 070,74 cm3`** (**`2,071 L`**) |
| **Volume brut capot fermé (jusqu'au plafond)** | `128,83 x 76,54 x 110,57 mm` | **`1 090,29 cm3`** (**`1,090 L`**) *(~1,07-1,08 L réels)* | **`2 180,58 cm3`** (**`2,181 L`**) *(~2,15 L réels)* |
| **Gabarit max conseillé par pack rigide** *(jeu ~2 mm / mousse EVA)* | `126 x 74 x 103 mm` | **`960 cm3`** (**`0,96 L`**) | **`1 920 cm3`** (**`1,92 L`**) |

> [!NOTE]
> Le gabarit de sécurité **`126 x 74 x 103 mm`** intègre le jeu nécessaire à l'extraction manuelle (tolérance FDM PA12-CF + mousse fine anti-vibration) tout en préservant les **`+5,57 mm`** sous le capot alvéolé pour le routage des câbles de puissance, fils d'équilibrage BMS et sortie connecteur.

---

## 2. Évaluation Comparative des Technologies Actuelles et Futures

### 2.1 Tableau Comparatif des Capacités dans 2x 0,96 L

*Hypothèses réalistes « pack complet » (cellules + BMS + connectique + film/mousse anti-vibration inclus dans `0,96 L` par panier). Autonomie estimée à `80 %` de profondeur de décharge utile sur les profils D-Bot : `300 W` actif léger / `500 W` marche nominale / `800 W` dynamique.*

| Technologie | Densité réelle pack *(Wh/L ; Wh/kg)* | Énergie **par panier** (`0,96 L`) | Énergie **totale 2 paniers** (`1,92 L`) | Masse estimée *(2 paniers)* | Décharge continue | Autonomie estimée *(300 / 500 / 800 W)* | Disponibilité fin 2026 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **LiPo classique** *(pouch liquide 25-50C)* | `320-380 Wh/L` ; `160-190 Wh/kg` | `310 - 365 Wh` | **`620 - 730 Wh`** | `3,6 - 4,0 kg` | `150 - 300 A` | `1h45 / 1h05 / 40 min` | Immédiate (étagère) |
| **Li-Ion 18650** *(ex. Molicel P30B, `13S2P`/panier)* | `290 Wh/L` ; `200 Wh/kg` | `281 Wh` *(6 Ah @ 46,8 V)* | **`562 Wh`** *(12 Ah)* | `~2,8 kg` | `120 A` | `1h30 / 54 min / 34 min` | Immédiate (sur-mesure FR) |
| **Li-Ion 21700 Haute Puissance** *(Molicel P50B, `2x 6S4P` / `12S2P`)* | `450 Wh/L` ; `225 Wh/kg` | `432 Wh` *(10 Ah @ 43,2 V)* | **`864 Wh`** *(20 Ah)* | `~3,8 kg` | `240 A` | `2h18 / 1h23 / 52 min` | Immédiate (sur-mesure FR) |
| **Li-Ion 21700 Gen 2026** *(Molicel P60B, `2x 6S4P` / `12S2P`)* | `540 Wh/L` ; `250 Wh/kg` | `518 Wh` *(12 Ah @ 43,2 V)* | **`1 037 Wh`** *(24 Ah)* | `~4,1 kg` | `240 A` | `2h46 / 1h40 / 1h02` | Disponible (cellules 2026) |
| **Semi-Solide Puissance (5C-10C)** *(Foxtech Diamond / Grepow / Herewin)* | `500-600 Wh/L` ; `250-300 Wh/kg` | **`480 - 575 Wh`** *(379 Wh étagère 6S 16Ah)* | **`960 - 1 150 Wh`** *(758 Wh étagère)* | `3,4 - 4,0 kg` *(2,96 kg étagère)* | `100 - 200 A` | `2h48 / 1h41 / 1h03` *(2h01 / 1h13 / 45 min)* | **Immédiate** (marché UAV) |
| **Semi-Solide Haute Énergie Si-C (3C-5C)** *(Grepow 380 / WeLion 350 Wh/kg)* | `600-680 Wh/L` ; `310-340 Wh/kg` | **`575 - 650 Wh`** | **`1 150 - 1 300 Wh`** | `3,6 - 4,0 kg` | `75 - 125 A` | `3h16 / 1h58 / 1h14` | **Immédiate à courte** (B2B / sur-mesure) |
| **Anode Silicium Ultra-Dense** *(Amprius SiCore 450 Wh/kg, variante 3-5C)* | `750-850 Wh/L` ; `370-420 Wh/kg` | **`720 - 815 Wh`** | **`1 440 - 1 630 Wh`** | `3,6 - 4,0 kg` | `70 - 150 A` | `3h55 / 2h21 / 1h28` | Limitée B2B / coût élevé |
| **Tout-Solide (ASSB Gen 1)** *(Li-Métal, Samsung SDI / QuantumScape / Toyota)* | `650-800 Wh/L` *(net pack avec compression)* ; `350-430 Wh/kg` | **`625 - 770 Wh`** | **`1 250 - 1 540 Wh`** | `3,2 - 3,8 kg` | `80 - 150 A` | `3h44 / 2h14 / 1h24` | **Non achetable fin 2026** *(pilotes 2027-2028, maker 2028-2030)* |

### 2.2 Semi-Solide vs Tout-Solide (ASSB) & Impact Masse

- **Semi-solide (disponible aujourd'hui)** : la quasi-totalité des batteries vendues fin 2026 sous l'étiquette marketing *"Solid-State UAV"* (Grepow/Tattu, Foxtech Diamond, Herewin, Yangda, MAD) sont des **semi-solides** (électrolyte hybride gel/liquide à 5-15 % + anode silicium-carbone). Elles offrent un gain volumique réel de **`+30 à +60 %`** face aux LiPo/18650, une meilleure sécurité thermique (perforation sans flamme) et une disponibilité effective sous 6-12 mois.
- **Tout-solide / ASSB (hors marché grand public fin 2026)** : les vraies cellules 100 % électrolyte solide (QuantumScape QSE-5 `~844 Wh/L`, Samsung SDI ASSB « Physical AI » `~900 Wh/L`, Toyota, Solid Power) sont encore en échantillons B / lignes pilotes (petites séries attendues en 2027-2028 pour l'automobile et la robotique industrielle B2B). En outre, les cellules Li-Métal exigent une **compression mécanique** (~10-15 % de volume perdu), ramenant le gain *niveau pack* (`650-800 Wh/L`) à `+15 - +25 %` au-dessus des meilleures semi-solides Si-C.
- **Impact sur la masse du torse (`17,88 kg` CAO actuels hors packs / `~17,32 kg` avec masse réelle `RS-04`)** : la masse volumique lithium se situant presque toujours entre `1,9 et 2,1 kg/L` :
  - **À volume rempli (`1,92 L`)**, les 2 packs pèsent toujours **`3,4 à 4,1 kg`**, mais l'énergie passe de `~650 Wh` à **`1 200 - 1 500 Wh`**.
  - **À énergie constante (cible confortable `~800 Wh` = `~1h15` de marche)**, le semi-solide permet de **ne remplir qu'une partie des paniers** et d'économiser **`1,0 à 1,5 kg`** en haut du torse (`~2,5 - 2,9 kg` au lieu de `3,8 - 4,0 kg`), soulageant le roulement `RB8016`, les hanches `RS-04` et abaissant le centre de gravité.

---

## 3. Abandon du Hot-Swap Puissance & Choix Topologie 2x 6S Série (= 12S)

### 3.1 Pourquoi le 12S Série Remplace le Hot-Swap Parallèle

1. **Contrainte géométrique `21700` (`13S2P` impossible)** : couchées dans la largeur `76,54 mm`, les cellules `21700` (`Ø 21,5 x 70,5 mm`) se rangent au maximum par **`24 à 25` cellules** en quinconce dans un panier (`~117 x 95 mm`, `~13 mm` libres pour BMS plat et câbles). Une topologie `13S2P` (`26` cellules) **ne rentre pas**, alors que **`6S4P` par panier (`24` cellules, `2` paniers en série = `12S4P`)** ou **`12S2P` (`24` cellules)** exploitent intégralement la cavité.
2. **Synergie totale avec la stratégie « Sans Chopper »** : un bus **`12S`** (`43,2 V` nominal, **`50,4 V` à 100 %**) conserve nativement **`+9,6 V` de marge** sous la limite `60 V` des moteurs `RS-04` et des `DROK`, même chargé à bloc (plus besoin de limiter la charge à `88-90 %`).
3. **Risques du Hot-Swap puissance parallèle** :
   - Brancher à chaud un pack plein (`50,4 V`) en parallèle sur un pack vide (`42,0 V`) déclenche un **courant d'égalisation brutal de `50 à 150 A`** (déclenchement BMS, fusion connecteur, dégradation cellules).
   - Intercaler des **diodes idéales `100 A`** pour bloquer cet appel empêche le **retour régénératif** vers la batterie, ce qui obligerait à réintroduire un **chopper de freinage `58 V`** (abandonné le `21/12/2026`).
   - En pratique, sur un bipède QDD sans freins mécaniques, on met toujours le robot assis ou suspendu avant de retirer `3-4 kg` de batteries. Seul le maintien du cerveau (Jetson / Spresense / ROS 2) présente un réel intérêt ergonomique — assuré proprement par le **Mini-Onduleur Logique** (§4).

### 3.2 Les 3 Options Optimales pour les 2 Paniers Principaux

> [!WARNING]
> **Vigilance sur les packs drones `6S` du commerce** : la majorité des packs UAV semi-solides `6S 17-22 Ah` standards (Tattu, Grepow, Herewin) mesurent **`150 à 207 mm` de long** et **ne rentrent PAS** dans les **`128,83 mm`** intérieurs des paniers. Privilégier soit un **format cube compact `<= 125 mm`**, soit un assemblage **sur-mesure** calé sur `126 x 74 x 103 mm`.

| Option | Configuration par panier *(2 paniers en série = `12S`)* | Capacité & Énergie totales | Masse totale *(2 paniers)* | BMS & Intégration | Verdict D-Bot |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **1. Sur-mesure Semi-Solide Pouch** *(meilleur ratio autonomie/poids)* | **`1x 6S 22-25 Ah` Semi-Solide `5C-10C`** / panier *(pouch `~120 x 70 x 15 mm` x6 -> `~122 x 72 x 96 mm`)* | **`~960 - 1 150 Wh`** *(22-25 Ah @ 43,2 V -> **1h40 à 2h00**)* | **`~3,3 - 3,8 kg`** | **1x Smart-BMS `12S 100 A`** *(CAN/UART)* OU `2x` BMS `6S 100 A` certifiés mise en série `>= 80 V` | **Optimum autonomie** (à sourcer horizon 6-12 mois chez Grepow / Herewin / assembleur pro) |
| **2. Sur-mesure `21700` Molicel `P50B` / `P60B`** *(fiabilité & SAV France)* | **`6S4P` `21700` couchées en quinconce** / panier (`24` cell., `~117 x 72 x 95 mm`, série = **`12S4P`**) | **`864 Wh`** (`P50B`, 20 Ah) / **`1 037 Wh`** (`P60B`, 24 Ah) *(**1h23 à 1h40**)* | **`3,8 - 4,1 kg`** | **Assemblage France** (OZO / Save My Battery / Neogy) avec **Smart-BMS `12S 100 A` CAN/UART** prêt ROS 2 | **Optimum praticité / SAV FR / sécurité mécanique** (zéro gonflement, `240 A` cont., `> 1000` cycles) |
| **3. Sur étagère immédiat (`6S` cube)** *(zéro sur-mesure)* | **`1x Foxtech Diamond 6S HV 16 000 mAh` Semi-Solide (`10C`)** / panier (`125 x 77 x 74 mm` posé sur chant `125 x 74 x 77 mm`) | **`758 Wh`** *(16 Ah @ 47,4 V HV -> **1h13**)* | **`2,96 kg`** *(très léger)* | Pas de BMS coupure interne (pack drone) -> ajouter **1x Smart-BMS `12S 100 A` externe** ou monitoring strict Spresense | **Meilleur choix rapide & léger** *(vérifier la cote `74 mm` vs `76,54 mm` avant achat ; `6S HV` = `53,4 V` plein -> OK sans chopper)* |

*(Alternative si l'on souhaite chaque panier électriquement autonome sans fil d'équilibrage inter-paniers : l'Option 2 se câble à l'identique en `2x 12S2P` en parallèle — mêmes `24` cellules `21700` / panier, mêmes `864 - 1 037 Wh`, avec `1` BMS `12S 60 A` par panier, en ne rebranchant jamais deux packs à des niveaux de charge différents.)*

---

## 4. Architecture du Mini-Onduleur Logique (Warm-Swap 0 ms Branche A)

### 4.1 Principe Électrique & Piège Tension 6S LiFePO4

Pendant un changement de batteries (robot assis, contacteur puissance ouvert), la **Branche A Logique** (`Jetson Orin Nano` + `Spresense` + `Waveshare USB-HUB-7U` + `2x Teensy 4.1` + `2x Sunon 5015`) consomme **`~20 à 30 W`** (`~1,0 à 1,3 A` sous `24 V`).

Cette solution exploite directement la **large plage d'entrée `18 - 72 VDC`** des **`3x Mean Well RSD-L`** déjà commandés (`2x RSD-60L-12` + `1x RSD-30L-5`) :
- **Bus principal `12S` branché (`36,0 - 50,4 V`)** : sa tension est toujours `> +10 V` au-dessus du mini-onduleur (`21 - 25,5 V`). La diode du mini-onduleur est naturellement bloquée (**`0 mA` consommé**, aucune usure en marche).
- **Bus principal débranché** : les condensateurs d'entrée des `RSD-L` décroissent de `~43 V` vers `~24 V` en quelques millisecondes et la diode du mini-onduleur devient instantanément passante (**bascule `0 ms`** : la Jetson, la Spresense, le Hub USB et les Teensys restent sous tension, la session ROS 2 / SLAM est intégralement préservée).

> [!IMPORTANT]
> **Piège tension à éviter** : un pack **`6S LiFePO4`** (`19,2 V` nominal, `16,8 V` vide) est **formellement exclu**, car sa tension de décharge descend **sous le seuil minimal `18,0 V`** des convertisseurs `Mean Well RSD-L`. Viser impérativement **`21 - 25,5 V`** (`6S Li-Ion` ou `7S LiFePO4`).

### 4.2 Les 2 Packs Optimaux pour le Mini-Onduleur

| Choix | Pack recommandé | Tension *(min / nom / max)* | Énergie & Autonomie cerveau (`25 W`) | Dimensions & Masse | Points forts |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Choix A : Ultra-Compact & Léger** *(recommandé vu la densité du torse)* | **`6S1P Li-Ion 14500`** (`1 000 - 1 200 mAh`) + mini BMS `6S 5-10 A` intégré | `18,6 V` / `22,2 V` / `25,2 V` | **`22 - 26 Wh`** -> **`45 à 55 min`** *(~30 échanges)* | **`~58 x 30 x 52 mm`** · **`~135 g`** | Encombrement minimal, masse négligeable |
| **Choix B : Sécurité Maximale & Auto-Recharge Float** *(industriel)* | **`7S1P LiFePO4 18650`** (`1 500 mAh`) + mini BMS `7S 5-10 A` intégré | `19,6 V` / `22,4 V` / `25,5 V` | **`33,6 Wh`** -> **`65 à 75 min`** *(~45 échanges)* | **`~67 x 40 x 65 mm`** *(ou plat `130 x 20 x 67 mm`)* · **`~320 g`** | **Zéro risque thermique** (LFP), `> 2 000` cycles, supporte très bien le float à `23,8 V` (`3,40 V/cell`) |

*(Alternative intermédiaire sur étagère : `6S1P 18650 Li-Ion 2 500 mAh`, `55 Wh`, `~60 x 40 x 70 mm`, `~280 g`, `~2 h` d'autonomie cerveau.)*

### 4.3 Règles de Câblage, Recharge & Sécurité Critiques

1. **Étage OU à diodes (entrée Branche A)** :
   - **Version simple (`~2 EUR`, recommandée V1)** : `1x` double diode Schottky cathode commune **`MBR20100CT`** (`20 A / 100 V`, TO-220, perte `~0,5 W` en marche normale) + **fusible `5 A`** en sortie du mini-onduleur.
   - **Version zéro perte (`~8-12 EUR`)** : `2x` mini modules diode idéale `100 V / 15 A` (`LTC4357` ou `LM74700`).
2. **Recharge du mini-onduleur** :
   - **Mode Simple V1 (recommandé)** : aucun chargeur embarqué ; `1 à 2 min` tirées par échange = **`30 à 45` échanges** sur une seule charge manuelle via prise `XT30`.
   - **Mode Autonome V1.5 (optionnel)** : module **Buck CC/CV `60 V -> 23,8 V` limité à `0,3 - 0,5 A`** (`~5 EUR`, `~15 g`, ex. `XL7015` / `LM2596HV`) alimenté depuis le bus `12S` vers l'entrée charge BMS (`3,40 V/cell` en `7S LFP` ou `3,96 V/cell` en `6S Li-Ion` = ~80 % stockage idéal).
3. **2 règles de sécurité impératives** :
   - **Interrupteur général dorsal `APEM 631H 15 A` EN AVAL du OU à diodes** (entre la cathode commune et les `3x Mean Well RSD-L`), pour pouvoir éteindre **100 %** de l'électronique (mini-onduleur inclus) en fin de journée.
   - **Mesure `V_bat` (`Spresense A0`, pont `15 kOhm / 1 kOhm`) EN AMONT du OU à diodes** (côté packs principaux `12S`). Dès le retrait des gros packs, la Spresense lit `V_bat ~ 0 V` (`< 35 V`) et **verrouille immédiatement le contacteur DC (`D13 = LOW`)** ainsi que la précharge (`D10`) jusqu'au retour des nouveaux packs (`V_bat >= 38 V`).

---

## 5. Synthèse des Choix Validés & Actions Restantes

| Domaine | Décision validée (`21/12/2026`) | Actions restantes avant intégration |
| :--- | :--- | :--- |
| **Packs principaux (x2)** | **`2x 6S` en série = `12S`** (`50,4 V` plein, `+9,6 V` marge sans chopper) — cible **Semi-Solide `5C-10C` (`960-1 150 Wh`)** ou **FR `21700` `P50B`/`P60B` (`864-1 037 Wh`)** *(étagère : `2x Foxtech Diamond 6S HV 16Ah`, `758 Wh`, `2,96 kg`)* | Veille / sourcing final (horizon ~6-12 mois), vérifier cote `74 mm` si option étagère ; contrat Smart-BMS `12S >= 100 A` |
| **Hot-Swap puissance** | **Abandonné** (égalisation `50-150 A`, diodes incompatibles régénération Sans Chopper) | Aucune (remplacé par Warm-Swap Logique) |
| **Mini-Onduleur Logique** | **Adopté sur `Branche A (18-72 VDC)`** : `6S1P 14500` (`~135 g`, `~58 x 30 x 52 mm`) ou `7S1P LiFePO4 18650` (`~320 g`, `~67 x 40 x 65 mm`) + **`MBR20100CT`** + fusible `5 A` | **1)** Repérer et modéliser le volume libre dans `Torse-123` pour le mini-pack + diode `MBR20100CT` ; **2)** Commander `MBR20100CT`, fusible `5 A` et mini-pack ; **3)** Tester bascule `0 ms` + verrouillage `A0 < 35 V -> D13 = LOW` au banc |
| **Sécurité câblage** | `APEM 631H 15 A` **en aval** du OU ; pont `A0` **en amont** du OU | Mettre à jour le schéma de câblage atelier avant mise sous tension |
