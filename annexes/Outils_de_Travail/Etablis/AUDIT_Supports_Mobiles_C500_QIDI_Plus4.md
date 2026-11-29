---
title: "Rapport d'Audit Technique — Supports Mobiles NestWorks C500 & QIDI Plus 4"
status: "Audit complet — Arbitrage Click & Collect J-2"
date: "2026-11-28"
source_auditee: "./projet_supports_mobiles_anti_vibrations_nestworks_c500_qidi_plus_4.md"
reference_v2: "./DOSSIER_TECHNIQUE_Supports_Mobiles_C500_QIDI_Plus4_V2.md"
tags: [audit, atelier, cnc, nestworks-c500, qidi-plus-4, menuiserie, anti-vibration]
---

# Rapport d'Audit Technique — Supports Mobiles NestWorks C500 & QIDI Plus 4

> [!IMPORTANT]
> **Objet du présent audit :** Validation mécanique, dimensionnelle et logistique avant retrait de la commande Click & Collect Leroy Merlin (Bois-d'Arcy - Versailles) prévue dans 2 jours. Le document initial [projet_supports_mobiles_anti_vibrations_nestworks_c500_qidi_plus_4.md](./projet_supports_mobiles_anti_vibrations_nestworks_c500_qidi_plus_4.md) reste intact comme trace de la V1 ; l'architecture corrigée et prête à construire figure dans le dossier de référence [DOSSIER_TECHNIQUE_Supports_Mobiles_C500_QIDI_Plus4_V2.md](./DOSSIER_TECHNIQUE_Supports_Mobiles_C500_QIDI_Plus4_V2.md).

---

## 📑 Sommaire

- [1. Contexte & Synthèse Exécutive](#1-contexte--synthèse-exécutive)
  - [1.1 Tableau récapitulatif des constats d'audit](#11-tableau-récapitulatif-des-constats-daudit)
- [2. Matrice d'Arbitrage Click & Collect Leroy Merlin Bois-d'Arcy (Retrait J-2)](#2-matrice-darbitrage-click--collect-leroy-merlin-bois-darcy-retrait-j-2)
  - [2.1 Bilan des articles commandés (Garder vs Rendre)](#21-bilan-des-articles-commandés-garder-vs-rendre)
  - [2.2 Liste exacte des compléments à prendre en rayon le jour du retrait](#22-liste-exacte-des-compléments-à-prendre-en-rayon-le-jour-du-retrait)
- [3. Analyse Technique Détaillée des 8 Points d'Audit](#3-analyse-technique-détaillée-des-8-points-daudit)
  - [3.1 Critique #1 — Assemblage traverses / pieds 90 x 145 mm avec vis SPAX 6 x 100 mm](#31-critique-1--assemblage-traverses--pieds-90-x-145-mm-avec-vis-spax-6-x-100-mm)
  - [3.2 Majeur #2 — Fixation des roulettes VEVOR GD-60FD (vis 6 x 40 mm tête fraisée)](#32-majeur-2--fixation-des-roulettes-vevor-gd-60fd-vis-6-x-40-mm-tête-fraisée)
  - [3.3 Majeur #3 — NestWorks C500 : hauteur capot ouvert, masse réelle et Sylomer SR 42](#33-majeur-3--nestworks-c500--hauteur-capot-ouvert-masse-réelle-et-sylomer-sr-42)
  - [3.4 Majeur #4 — Hauteur utile réelle de la tablette basse C500](#34-majeur-4--hauteur-utile-réelle-de-la-tablette-basse-c500)
  - [3.5 Important #5 — Dépassement du plan de coupe sur l'option 325 mm](#35-important-5--dépassement-du-plan-de-coupe-sur-loption-325-mm)
  - [3.6 Important #6 — Fixation des plateaux en hêtre massif 36 mm et tablette basse QIDI](#36-important-6--fixation-des-plateaux-en-hêtre-massif-36-mm-et-tablette-basse-qidi)
  - [3.7 Optimisation #7 — Serrage du collage avec vis 5 x 70 mm et volume de colle D3](#37-optimisation-7--serrage-du-collage-avec-vis-5-x-70-mm-et-volume-de-colle-d3)
  - [3.8 Optimisation #8 — Découplage QIDI Plus 4 (dalle béton et dalles NPS)](#38-optimisation-8--découplage-qidi-plus-4-dalle-béton-et-dalles-nps)
- [4. Demande à Envoyer au Support NestWorks (Copier-Coller 1 Clic)](#4-demande-à-envoyer-au-support-nestworks-copier-coller-1-clic)
- [5. Contre-Audit : Revue Critique du 29 novembre 2026](#5-contre-audit--revue-critique-du-29-novembre-2026)
  - [5.1 Verdict point par point](#51-verdict-point-par-point)
  - [5.2 Points absents de l'audit initial](#52-points-absents-de-laudit-initial)
  - [5.3 Arbitrage commande révisé : à rendre, à ajouter, inutile](#53-arbitrage-commande-révisé--à-rendre-à-ajouter-inutile)
  - [5.4 Corrections à reporter dans le dossier V2](#54-corrections-à-reporter-dans-le-dossier-v2)

---

## 1. Contexte & Synthèse Exécutive

L'audit porte sur deux volets :
1. **La véracité des données machines externes** (NestWorks C500, QIDI Plus 4, roulettes VEVOR `GD-60FD`, coussinets Getzner `Sylomer SR 42`).
2. **La faisabilité mécanique, géométrique et logistique** du montage prévu dans la V1 avec le matériel commandé chez Leroy Merlin.

**Verdict global :**
- **Aucune découpe de plateau hêtre ni aucune barre de sapin n'est à annuler ou remplacer.** Les 4 plateaux sur mesure (`785 x 650`, `596 x 650`, `650 x 650`, `460 x 650 mm`) et les 6 barres `45 x 145 mm` de 3 m restent **100 % exploitables** grâce au passage à une architecture V2 à **pieds doublés étagés porteurs** (même métrage exact : `15 772 mm` sur 34 pièces).
- **1 seul article de la commande Leroy Merlin est à rendre/échanger au comptoir** (`82231865` — vis STANDERS `6 x 40 mm` tête fraisée).
- **Les 2 achats complémentaires C500** (coussinets `Sylomer` et plaques de répartition) doivent être **gelés jusqu'à la réponse du support NestWorks** (hauteur capot ouvert + masse réelle de série + entraxe des pieds).

### 1.1 Tableau récapitulatif des constats d'audit

| ID | Gravité | Sous-système | Constat principal | Impact sans correction | Correction V2 |
| :---: | :---: | :--- | :--- | :--- | :--- |
| **#1** | **CRITIQUE** | Assemblage cadre | Vis `6 x 100 mm` à travers pieds `90 x 145 mm` | Traverses profondeur impossibles à visser (`-45 mm`) ; traverses largeur sur `10 mm` de prise seulement | Architecture **Pieds doublés étagés** : `6 x 100 mm` dans `45 mm` (`55 mm` de prise) + flanc porteur en compression bois-sur-bois |
| **#2** | **MAJEUR** | Roulettes `GD-60FD` | Vis tête fraisée `6 x 40 mm` (`82231865`) + rondelle plate | Prise insuffisante (`~34 mm`) en bois de bout sous `120–130 kg` ; cône incompatible avec rondelle plate | Rendre `82231865`, remplacer par **32 tirefonds DIN 571 `6 x 60` (ou `6 x 70`)** + rondelles `Ø 6 x 18 mm` |
| **#3** | **MAJEUR** | NestWorks C500 / Sylomer | Hauteur capot ouvert non publiée ; poids de série `120–130 kg` ; poinçonnement `SR 42` | Collision plafond sous `2,05 m` possible ; écrasement irréversible du Sylomer sans plaque rigide | Demande écrite à NestWorks + **4 plaques rigides `100 x 100 mm`** sous les pieds + arbitrage `SR 42` vs `SR 55` |
| **#4** | **MAJEUR** | Tablette basse C500 | Épaisseur `36 mm` du hêtre omise dans le calcul de garde | Ouverture utile réelle de **`56 mm`** (et non `92 mm`) | Documenté en V2 ; possibilité de relever les pieds C500 jusqu'à `350 mm` (ouverture `124 mm`) selon réponse NestWorks |
| **#5** | **IMPORTANT** | Plan de coupe | Variante `325 mm` dépasse `1 495 mm` sur demi-barres 9 et 10 | Coupe impossible dans les demi-barres de `1,50 m` | Nouveau plan de débit V2 : marge mini **`138 mm`** (et **`70 mm`** même en variante `350 mm`) |
| **#6** | **IMPORTANT** | Plateaux hêtre `36 mm` | Vis `3,5 x 14 mm` trop courtes ; pré-perçage `Ø 2,5 mm` trop étroit ; dilatation ; tablette QIDI | Fendage ou casse de vis dans le hêtre ; flambage si fixé rigide ; équerres latérales QIDI dans le vide | Utiliser vis `4 x 30 mm` partout, pré-percer `Ø 3,0 mm` (hêtre), trous élargis `Ø 6 mm` sur AV/AR, 6 équerres sur `Q4` |
| **#7** | **OPTIMISATION** | Collage pieds doublés | Filetage `5 x 70 mm` mordant dans les 2 planches ; `250 g` de colle juste | Écartement résiduel au serrage ; panne sèche de colle au 7e ou 8e pied | Pré-perçage lisse `Ø 5,0 mm` dans la 1ère planche ; prévoir **1 flacon D3 `250 g` supplémentaire** |
| **#8** | **OPTIMISATION** | Isolation QIDI Plus 4 | Dalles NPS `600 x 600` pleine surface trop raides sous `~50 kg` | Atténuation vibratoire très faible | Découper en **4 plots `100 x 100 x 16 mm`** empilés aux 4 coins de la dalle béton `500 x 500 mm` |

---

## 2. Matrice d'Arbitrage Click & Collect Leroy Merlin Bois-d'Arcy (Retrait J-2)

### 2.1 Bilan des articles commandés (Garder vs Rendre)

| Statut J-2 | Qté | Désignation commande | Référence | Décision | Justification technique |
| :---: | :---: | :--- | :---: | :---: | :--- |
| **GARDER** | 1 | Plan de travail Hêtre massif `36 mm` (4 découpes) | `26111795815961983` | **CONSERVER 100 %** | Toutes les cotes (`785x650`, `596x650`, `650x650`, `460x650`) sont compatibles avec la V2 |
| **GARDER** | 6 | Bois d'ossature sapin `45 x 145 mm`, 3 m | `67798934` | **CONSERVER 100 %** | Les 34 pièces V2 consomment exactement `15 772 mm` (identique V1) |
| **GARDER** | 2 | Dalle anti-vibration NPS `600 x 600 x 8 mm` | `93836204` | **CONSERVER** | À découper au cutter en 4 plots `100 x 100 x 16 mm` (double couche) |
| **GARDER** | 2 | Lot 4 roulettes nivelables VEVOR `GD-60FD` | `89714404` | **CONSERVER** | Capacité `500 kg`/lot, hauteur `82 mm`, platine `73 x 73 mm`, entraxe `58 x 58 mm` validés |
| **GARDER** | 1 | Vis SPAX T-STAR+ `6 x 100 mm` (boîte 100) | `66930640` | **CONSERVER** | Parfaites en V2 (`68` vis utilisées, prise de `55 mm` dans les traverses) |
| **GARDER** | 1 | Vis STANDERS `5 x 70 mm` (boîte 200) | `87401796` | **CONSERVER** | Parfaites pour serrer le collage des flancs porteurs (`~128` vis utilisées) |
| **RENDRE** | 1 | Vis STANDERS tête fraisée `6 x 40 mm` (boîte 80) | `82231865` | **À RENDRE (-10,90 EUR)** | Trop courtes pour du bois de bout sous `120–130 kg` + tête conique incompatible avec rondelle plate |
| **GARDER** | 2 | Lot 20 rondelles acier zingué `Ø 6 x 18 mm` | `82583113` | **CONSERVER** | Indispensables sous les têtes hexagonales des tirefonds `6 x 60` (`32` utilisées) |
| **GARDER** | 1 | Vis STANDERS `4 x 30 mm` (boîte 100) | `82231877` | **CONSERVER** | Permet de fixer les 24 équerres SUKI des 2 côtés (`96` vis utilisées) |
| **GARDER** | 1 | Lot 50 équerres SUKI + vis `3,5 x 14 mm` | `85018293` | **CONSERVER** | Utiliser les `24` équerres (`+4` pour `C7`), écarter les vis `3,5 x 14 mm` (trop courtes) |
| **GARDER** | 1 | Colle SADER Bois Pro D3 `250 g` | `69645352` | **CONSERVER + DOUBLER** | Capacité unitaire limite pour `~0,62 m2` en double encollage ; ajouter 1 flacon en rayon |

### 2.2 Liste exacte des compléments à prendre en rayon le jour du retrait

1. **Quincaillerie — 32 tirefonds tête hexagonale DIN 571 `Ø 6 x 60 mm`** (ou `Ø 6 x 70 mm`) acier zingué (`~8 à 12 EUR`, pour les 8 platines de roulettes avec vos rondelles `Ø 6 x 18 mm` ; prévoir une douille de `10 mm` sur perceuse/cliquet).
2. **Charpente — 8 équerres de charpente renforcées** (`60 x 60 x 40 mm` ou `90 x 90 x 65 mm`, ép. `2 à 2,5 mm`) + **1 boîte de vis `5 x 40 mm`** (ou `5 x 35 mm`, ~50 vis) pour verrouiller les 4 angles intérieurs de la ceinture haute de chaque établi (`~15 à 20 EUR`).
3. **Colle — 1 flacon supplémentaire de colle SADER Bois Pro D3 `250 g`** (référence `69645352`, `12,90 EUR`) afin de réaliser un double encollage généreux sur toutes les surfaces de `145 x 137 mm`, `145 x 145 mm` et `145 x 362 mm`.
4. **Cour matériaux — 1 dalle béton `50 x 50 cm`** (ép. `4 à 5 cm`, déjà prévue dans la V1, `~7 EUR`).
5. **Outillage (à vérifier dans votre caisse avant de partir) :** foret bois `Ø 3,0 mm` (pour le hêtre massif) et foret bois `Ø 5,0 mm` (pour les trous lisses de collage).
6. **Achats différés (après réponse de NestWorks uniquement) :** 4 plaques rigides de répartition `100 x 100 mm` (alu/acier `4–5 mm` ou contreplaqué bouleau `18 mm`) + 4 plots `Sylomer` (`SR 42` ou `SR 55` selon la masse confirmée).

---

## 3. Analyse Technique Détaillée des 8 Points d'Audit

### 3.1 Critique #1 — Assemblage traverses / pieds 90 x 145 mm avec vis SPAX 6 x 100 mm

Dans le plan V1 (Étape 2), les pieds doublés mesurent `90 mm` selon l'axe X (largeur) et `145 mm` selon l'axe Y (profondeur). Toutes les traverses doivent être vissées depuis l'extérieur des pieds vers le bois de bout des traverses à l'aide des vis SPAX `6 x 100 mm` :

- **Sens profondeur (`360 mm`) :** la vis traverse `145 mm` de pied avant d'atteindre l'interface avec la traverse. Avec une longueur totale de `100 mm`, le bilan géométrique vaut `100 - 145 = -45 mm`. **La vis n'atteint tout simplement jamais la traverse.**
- **Sens largeur (`605 mm` et `470 mm`) :** la vis traverse `90 mm` de pied et ne pénètre que de `100 - 90 = 10 mm` dans du bois de bout de sapin (où la résistance à l'arrachement est déjà ~2 fois plus faible qu'en bois de fil). Sous une machine de `120–130 kg`, un assemblage reposant sur `10 mm` de prise en cisaillement pur est mécaniquement insuffisant.

**Résolution V2 :** En décalant l'assemblage selon l'architecture à **pieds doublés étagés**, on visse d'abord les traverses de largeur dans les demi-pieds intérieurs de `45 mm` (`100 - 45 = 55 mm` de prise pleine + équerre de charpente intérieure), puis on rapporte le flanc extérieur de `650 x 145 mm` en **compression directe bois-sur-bois** au-dessus des demi-pieds extérieurs et en collage face-à-face (bois de fil).

### 3.2 Majeur #2 — Fixation des roulettes VEVOR GD-60FD (vis 6 x 40 mm tête fraisée)

Les vérifications dimensionnelles des roulettes VEVOR `GD-60FD` donnent :
- Platine acier : `73 x 73 mm` (épaisseur `~4 à 5 mm`), 4 trous oblongs d'entraxe `58 x 58 mm`.
- Hauteur sur roues : `82 mm` (charge admissible : `125 kg`/roulette, `500 kg`/lot de 4).

Deux défauts rendent les vis `6 x 40 mm` (`82231865`) inadaptées :
1. **Prise trop courte en bois de bout :** après déduction de la platine (`~4,5 mm`) et de la rondelle (`~1,5 mm`), il reste `~34 mm` de vis dans le bois de bout des pieds. Lors d'un roulage sur seuil ou irrégularité de dalle en sous-sol avec `~160–180 kg` totaux sur l'établi C500, le moment de basculement sollicite fortement ces vis à l'arrachement.
2. **Incompatibilité géométrique tête fraisée / rondelle plate :** la tête conique d'une vis fraisée porte sur une arête circulaire mince à l'intérieur de la rondelle plate `Ø 6 x 18 mm` et dépasse davantage vers le bas, au risque de frotter sur le mécanisme de molette/roue lors du pivotement.

**Résolution V2 :** Remplacement au comptoir de `82231865` par `32` tirefonds tête hexagonale DIN 571 `Ø 6 x 60 mm` (ou `6 x 70 mm`) avec les rondelles `Ø 6 x 18 mm` déjà commandées (pré-perçage droit `Ø 4,5 mm` sur `55 mm` de profondeur). En outre, sur la QIDI Plus 4, 2 des 4 tirefonds de chaque platine se vissent dans le bois de travers de la traverse basse `Q3` (`650 mm`), triplant la tenue à l'arrachement.

### 3.3 Majeur #3 — NestWorks C500 : hauteur capot ouvert, masse réelle et Sylomer SR 42

La vérification croisée des sources officielles (`nestworks.ai`, `le-createlier.com`, `toolguyd.com`, `manuals.plus`) et du document interne [22_Usinage_CNC_C500.md](../cnc/22_Usinage_CNC_C500.md) met en évidence trois points critiques :

1. **Hauteur capot ouvert non publiée :** seule la cote fermée **`550 x 590 x 744 mm`** est publiée officiellement. La hauteur totale capot grand ouvert n'apparaît dans aucune fiche technique publique ; l'estimation `1 250–1 500 mm` de la V1 reste donc une pure hypothèse.
2. **Masse réelle de production supérieure aux premières estimations :** les fiches de campagne Kickstarter annonçaient `~95 kg` (valeur reprise dans `22_Usinage_CNC_C500.md`), alors que les fiches de production actuelles mentionnent **`120 à 130 kg`** (hors étau Datum `~3 kg` et 4e axe).
3. **Risque de poinçonnement du Sylomer SR 42 (`100 x 100 x 25 mm`) :**
   - Limite statique Getzner du `Sylomer SR 42` : **`0,042 N/mm2`** (soit **`42,8 kg`** par plot de `100 x 100 mm`, fréquence propre `~10–14 Hz` à pleine charge).
   - Si les pieds de la C500 sont des patins ronds (par exemple `Ø 45 mm`, surface `~1 590 mm2`) posés directement sur la mousse polyuréthane, la pression locale sous `30 kg` par pied atteint `294 / 1 590 = 0,185 N/mm2`, soit **4,4 fois la limite statique** -> poinçonnement local, écrasement excessif et perte d'isolation.
   - Si le poids réel atteint `130 kg` (`~135–138 kg` équipée) avec une répartition avant/arrière asymétrique (colonne Z à l'arrière à ~55–60 %), chaque plot arrière reçoit `~38 à 41 kg`, en limite haute du `SR 42`.

**Résolution V2 :**
- Envoyer le message de demande au support NestWorks (Section 4) avant de couper les pieds C500 et avant de commander les plots.
- Prévoir obligatoirement **4 plaques rigides de répartition `100 x 100 mm`** (aluminium ou acier `4–5 mm`, ou contreplaqué bouleau `18 mm`) entre les pieds de la C500 et les coussinets Sylomer.
- Si NestWorks confirme un poids `>= 125 kg`, passer sur **`Sylomer SR 55`** (`100 x 100 x 25 mm`, limite statique `0,055 N/mm2` = `56 kg/plot`) ou élargir les plots `SR 42` à `120 x 120 mm`.

### 3.4 Majeur #4 — Hauteur utile réelle de la tablette basse C500

En V1, le calcul `282 - 145 - 45 = 92 mm` calcule l'espace entre les deux ceintures bois, mais oublie que la tablette en hêtre massif (`36 mm`) se pose **au-dessus** de la ceinture basse (`45 mm`).

- **Ouverture utile réelle en V1/V2 base `H = 282 mm` :** `282 - 145 - 45 - 36 =` **`56 mm` (5,6 cm)**.
- Cet espace suffit pour glisser des coffrets plats de fraises ER11 ou des cales étalons, mais ne permet pas d'y ranger l'étau Datum (`20 mm` + brides) ou des bidons MQL.
- Si la réponse de NestWorks confirme une hauteur capot ouvert `<= 1 350 mm`, le plan de coupe V2 permet de monter `H_pied C500` jusqu'à **`350 mm`** (sans aucune barre supplémentaire), ce qui porte l'ouverture utile de la tablette basse à **`124 mm`** (`12,4 cm`).

### 3.5 Important #5 — Dépassement du plan de coupe sur l'option 325 mm

En V1 (lignes 47 et 120), les demi-barres 9 et 10 contiennent `470 + 360 + 2 x 282 = 1 394 mm` avec la note d'ajustement jusqu'à `325 mm`. Or :
- `470 + 360 + 2 x 325 = 1 480 mm` nets.
- En ajoutant 4 traits de scie Evolution R255SMS+ (`~10–12 mm`) et l'équerrage des deux extrémités coupées à l'égoïne sur le parking (`~15–20 mm`), il faut **`1 505 à 1 512 mm`**, soit plus que la longueur utile d'une demi-barre coupée à `150 cm +/- 1 cm` (`~1 495 mm`).

**Résolution V2 :** Le nouveau plan de coupe V2 répartit différemment les pièces sur les 12 demi-barres, offrant **`138 mm` de marge minimale** en configuration standard (`282 mm`) et **`70 mm` de marge minimale** même si l'on pousse les pieds C500 à `350 mm`.

### 3.6 Important #6 — Fixation des plateaux en hêtre massif 36 mm et tablette basse QIDI

Quatre points de menuiserie sont corrigés en V2 :
1. **Longueur des vis équerres côté sapin :** les vis `3,5 x 14 mm` du lot SUKI n'offrent que `~12 mm` de prise dans du sapin tendre pour maintenir un plateau hêtre de `36 mm` (pesant `~14 kg` pour le C500). La V2 utilise les vis **`4 x 30 mm`** (`82231877`) sur les deux ailes des 24 équerres (`96` vis sur `100`).
2. **Pré-perçage dans le hêtre massif :** un avant-trou `Ø 2,5 mm` pour une vis `Ø 4 mm` dans du hêtre étuvé très dense expose à la rupture de vis ou au foirage de l'empreinte `PZ2`. Passer impérativement à **`Ø 3,0 mm`** (profondeur `25 mm`, butée au ruban adhésif).
3. **Mouvement saisonnier du hêtre massif en sous-sol :** un panneau hêtre lamellé-collé de `650 mm` perpendiculaire au fil peut varier de `+/- 2 à 4 mm` entre hiver sec et été humide en sous-sol. Le fixer rigidement aux 4 côtés du châssis risque de le faire tuiler ou fendre. En V2, les équerres fixées sur les traverses **avant et arrière** (perpendiculaires au fil) sont percées à `Ø 6 mm` côté hêtre avec une petite rondelle, ou légèrement desserrées d'1/4 de tour, pour autoriser le travail du bois.
4. **Tablette basse QIDI (`460 x 650 mm`) :** avec les traverses profondeur basses `Q3` situées sur l'extérieur (`X = 0..45`), la tablette (`X = 95..555`) repose sur les traverses largeur avant et arrière `Q4` (`470 mm`). Les 6 équerres de fixation basse se montent donc **3 sur `Q4` avant + 3 sur `Q4` arrière** (et non sur les côtés).

### 3.7 Optimisation #7 — Serrage du collage avec vis 5 x 70 mm et volume de colle D3

- **Trous lisses obligatoires :** les vis `5 x 70 mm` (`87401796`) sont à filetage partiel, mais si le filetage accroche la première planche (`45 mm`), la vis ne plaque plus les deux pièces pendant le serrage de la colle. Il faut **pré-percer la pièce extérieure à `Ø 5,0 mm` (trou lisse traversant)** afin que la tête fraisée tire librement sur les `25 mm` de filetage mordant dans le demi-pied intérieur.
- **Quantité de colle :** le collage V2 totalise environ `0,62 m2` de joints structurels (pieds C500, pieds/entretoises QIDI, recouvrement des flancs porteurs). Un seul flacon de `250 g` SADER D3 (~150–200 g/m2 par face en simple/double encollage) est insuffisant pour un double encollage généreux : ajouter 1 flacon `250 g` (`69645352`) sécurise l'assemblage.

### 3.8 Optimisation #8 — Découplage QIDI Plus 4 (dalle béton et dalles NPS)

- **Empreinte vérifiée :** la QIDI Plus 4 mesure `505 x 487 x 550 mm` pour `27 kg` nets. Ses pieds caoutchouc sont en retrait d'environ `25 mm` du carter extérieur : ils portent donc intégralement sur la dalle béton `50 x 50 cm` (`~22–25 kg`), seul le carter en largeur dépassant d'environ `2,5 mm` de chaque côté.
- **Hauteur ergonomique résultante :** plateau à `770 mm` (`82 + 652 + 36`), dalle + plots à `~831 mm`, sommet de l'imprimante à `~1 381 mm` (confortable pour l'accès porte avant et capot supérieur).
- **Optimisation des dalles NPS `600 x 600 x 8 mm` :** le caoutchouc recyclé haute densité réparti sur toute la surface `500 x 500 mm` (`250 000 mm2`) sous `~50 kg` (`0,002 N/mm2`) est trop peu comprimé pour filtrer efficacement les vibrations du *CoreXY*. Découper les 2 dalles au cutter en **4 plots empilés de `100 x 100 x 16 mm`** (`40 000 mm2` totaux -> pression x6,25) placés sous les 4 coins de la dalle béton améliore nettement l'amortissement sans compromettre la stabilité.

---

## 4. Demande à Envoyer au Support NestWorks (Copier-Coller 1 Clic)

Avant de couper les pieds `C1` / `C2` de l'établi C500 et avant de commander les 4 coussinets `Sylomer`, envoyer le message suivant au support NestWorks (version révisée le 29/11/2026 suite au contre-audit, voir section 5).

**Adresse de contact :**

```text
support@nestworks.ai
```

> [!NOTE]
> **Source :** page « Contact » de la boutique officielle NestWorks, https://shop.nestworks.ai/pages/contact (consultée le 29/11/2026), qui indique « Email: support@nestworks.ai » et renvoie vers cette adresse pour l'assistance (questions de compatibilité, factures). La même page mentionne aussi orders@nestworks.ai, réservée aux commandes et non adaptée à une question technique. Joindre si possible votre numéro de commande.

**Objet du mail :**

```text
C500 stand design - lid-open height, weight, feet and mounting recommendation
```

**Corps du mail :**

```text
Hello NestWorks Support,

I am building a dedicated mobile stand for my NestWorks C500 in a basement workshop with a low ceiling (around 2.05 m). Before cutting the wood, could you please confirm the following points?

1. Maximum total height of the machine with the enclosure lid/door fully open, measured from the bottom of the feet to the highest point. If available, a dimensional drawing (front and side views, lid closed and open) or the user manual PDF would be very helpful.
2. Required clearance behind and on the sides of the machine (lid/door opening, cables, air exhaust, maintenance access).
3. Exact net weight of the production C500 (kg), with and without the ATC and the 4th axis, and the approximate front/rear weight distribution.
4. Number, type (fixed or adjustable), diameter and center-to-center spacing (width x depth in mm) of the machine's feet.
5. Mounting recommendation: may the C500 be installed on elastomer anti-vibration pads (for example Getzner Sylomer, natural frequency around 10-15 Hz, one pad under each foot with a rigid steel plate on top), or do you require a rigid, levelled mounting directly on the bench to preserve machining accuracy during rapid moves? Is there any minimum stiffness or flatness requirement for the supporting surface?

Thank you very much in advance for your help.

Best regards,
```

**Règle de décision à réception de la réponse :**
- **Hauteur capot ouvert `<= 1 350 mm` (et plafond mesuré `>= 2,05 m`) :** vous pouvez relever les pieds C500 de `282 mm` jusqu'à **`350 mm`** (plateau à `468 mm`, ouverture tablette basse à **`124 mm`**) en restant dans le plan de coupe V2 sans racheter de bois.
- **Hauteur capot ouvert entre `1 350 et 1 550 mm` :** conserver la cote nominale **`282 mm`** (plateau à `400 mm`).
- **Masse confirmée `<= 115 kg` (et répartition équilibrée) :** commander `4 x Sylomer SR 42` (`100 x 100 x 25 mm`) + `4` plaques rigides `100 x 100 mm`.
- **Masse confirmée `>= 120–130 kg` (ou arrière > 40 kg/pied) :** commander `4 x Sylomer SR 55` (`100 x 100 x 25 mm`) + `4` plaques rigides `100 x 100 mm`.
- **Question 5 — montage rigide exigé :** ne pas commander de Sylomer ; poser la C500 directement sur le plateau hêtre (les 4 plaques rigides peuvent servir de cales de mise à niveau) et traiter le bruit du sous-sol au niveau des patins des roulettes.
- **Question 5 — plots élastomère acceptés :** appliquer les deux règles `SR 42` / `SR 55` ci-dessus selon la masse confirmée.

---

## 5. Contre-Audit : Revue Critique du 29 novembre 2026

> [!IMPORTANT]
> Relecture critique des sections 1 à 4 (rédigées le 28/11/2026). **En cas de contradiction, la présente section prévaut** sur les sections 1.1, 2 et 3. Verdict global : **audit validé sur le fond** (le défaut critique #1 est confirmé), mais plusieurs gravités étaient surestimées, la masse de la C500 était présentée comme établie sans l'être, et deux calculs étaient erronés (colle, tenue des tirefonds).

### 5.1 Verdict point par point

| Point audité | Verdict | Commentaire du contre-audit |
| :--- | :---: | :--- |
| **#1 Vis SPAX `6 x 100` dans pieds `90 x 145`** | **Validé (critique)** | `100 - 145 = -45 mm` en profondeur (la vis n'atteint pas la traverse) ; `100 - 90 = 10 mm` de prise en bois de bout en largeur. Seul vrai défaut bloquant de la V1. |
| **#2 Vis `6 x 40` des roulettes** | **Gravité surestimée** | Les roulettes travaillent en compression (platine en appui sur le bois) ; les vis ne reprennent que le basculement ou le soulèvement. Une vis Ø 6 avec ~34 mm de prise résiste à environ 2,5 à 3 kN à l'arrachement, même en bois de bout, soit ~10 kN par roulette pour ~0,5 kN de charge. Seul défaut réel : tête fraisée sur rondelle plate (appui sur l'arête du trou). Passe de « Majeur » à « Recommandation ». |
| **#2 « Tenue x3 » en bois de travers (QIDI)** | **Invalidé** | Selon l'Eurocode 5, l'écart entre bois de travers et bois de bout pour des vis est de l'ordre de x1,2 à x1,5, pas x3. |
| **#3 Hauteur capot ouvert** | **Validé** | Aucune cote officielle publique trouvée ; seule la cote fermée `550 x 590 x 744 mm` est publiée. Demande au support maintenue (section 4). |
| **#3 Masse « 120 à 130 kg »** | **Invalidé (formulation)** | Les chiffres viennent de synthèses de recherche web contradictoires (50, 95, 120 et 130 kg selon les sources), pas de pages officielles lues intégralement. Formulation correcte : **masse non confirmée, entre 95 et 130 kg**. |
| **#3 Poinçonnement du Sylomer** | **Validé (précaution)** | Le facteur 4,4 repose sur l'hypothèse de pieds ronds Ø 45 mm. Les calculs `SR 42` = 42,8 kg/plot et `SR 55` = 56 kg/plot sont corrects. La plaque rigide reste une bonne pratique. |
| **#4 Ouverture tablette basse C500 = 56 mm** | **Validé** | `282 - 145 - 45 - 36 = 56 mm` (la V1 oubliait l'épaisseur de la tablette). |
| **#5 Option pieds à 325 mm** | **Validé, gravité à nuancer** | Besoin réel ~1 500 mm (5 traits de scie de ~2,4 mm + 2 petites recoupes) pour 1 490 à 1 510 mm disponibles selon la coupe parking : **marge non garantie**, pas « irréalisable ». Les 15 à 20 mm d'équerrage comptés en 3.5 étaient exagérés. |
| **#6 Pré-perçage Ø 3,0 mm dans le hêtre** | **Validé** | — |
| **#6 Dilatation du hêtre** | **À reformuler** | Le hêtre travaille en travers du fil (a priori dans la profondeur de 650 mm). Les trous oblongs doivent être orientés dans ce sens sur **toutes** les équerres, sauf une ligne fixe au centre. « Équerres avant/arrière perpendiculaires au fil » est faux si le fil suit la longueur du plateau. |
| **#6 Vis `4 x 30` dans les équerres SUKI** | **Point oublié** | Vérifier qu'une vis Ø 4 mm passe dans les trous des équerres (prévus pour 3,5 mm). Le dossier V2 utilise 28 équerres, soit 112 vis pour une boîte de 100 : poser les 4 équerres de `C7` (peu chargées) avec les vis `3,5 x 14` d'origine. |
| **#7 Trous lisses Ø 5 mm pour les `5 x 70`** | **Validé** | Le filetage partiel commence avant 45 mm et accroche la première planche sans trou lisse. |
| **#7 Deuxième flacon de colle** | **Invalidé** | Surface collée réelle ~0,54 m2 (et non 0,62). À 150 à 300 g/m2, il faut 80 à 165 g : **le flacon de 250 g suffit**. |
| **#8 Dalles NPS découpées en 4 plots** | **Validé** | 0,002 N/mm2 en pleine surface contre ~0,012 N/mm2 sur 4 plots : raideur divisée par 6,25, fréquence propre divisée par ~2,5. |

### 5.2 Points absents de l'audit initial

1. **Platines VEVOR `GD-60FD` non confirmées :** `73 x 73 mm` et l'entraxe `58 x 58 mm` sont des valeurs typiques de la gamme, pas issues d'une fiche officielle. Mesurer une roulette **avant tout perçage** (les cotes de perçage du dossier V2 en dépendent).
2. **Hauteur sous plafond estimée (2,05 à 2,10 m), jamais mesurée :** la mesurer au point le plus bas au-dessus de l'emplacement de la C500 (luminaires, gaines).
3. **Montage souple ou rigide :** sur des plots à 10 à 15 Hz, la machine peut osciller pendant les déplacements rapides. Le Sylomer protège surtout le bâtiment (bruit et vibrations en sous-sol), il n'améliore pas la précision d'usinage. Question ajoutée au mail (question 5).
4. **Capot de la QIDI Plus 4 :** sommet à ~1 381 mm capot fermé ; vérifier le débattement capot ouvert (a priori compatible sous 2,05 m).
5. **Manutention de la C500 :** lever 95 à 130 kg à ~425 mm de hauteur demande au moins 3 personnes ou un moyen de levage.
6. **Fiabilité des sources NestWorks :** source primaire possible, le manuel utilisateur déposé dans le dossier FCC de la C500 (référencé sur fccid.io d'après une recherche web, non vérifié).

### 5.3 Arbitrage commande révisé : à rendre, à ajouter, inutile

**Rien n'est obligatoire à rendre.** Avis du contre-audit, à appliquer au retrait :

| Action | Article | Avis du contre-audit |
| :--- | :--- | :--- |
| **À rendre (recommandé)** | Vis STANDERS tête fraisée `6 x 40 mm` (boîte de 80), réf. ci-dessous | Rendre et remplacer par des tirefonds tête hexagonale (appui franc sur la rondelle et les trous oblongs). Si le retour est compliqué, les garder : elles restent structurellement suffisantes avec rondelles. |
| **À conserver** | Les 10 autres articles de la commande | Inchangé (plateaux hêtre, 6 barres, dalles NPS, roulettes, SPAX, `5 x 70`, rondelles, `4 x 30`, équerres SUKI, colle D3). |
| **À ajouter (recommandé)** | 32 tirefonds tête hexagonale DIN 571 `Ø 6 x 60 mm` zingués | ~10 EUR, avec les rondelles `Ø 6 x 18 mm` déjà commandées (douille de 10 mm). |
| **À ajouter (inchangé)** | 1 dalle béton `50 x 50 cm`, ép. `4 à 5 cm` | ~7 EUR, cour matériaux. |
| **À ajouter (conditionnel)** | 1 boîte de vis `3,5 x 30 mm` (100 pcs) | Uniquement si, au comptoir, une vis `4 x 30` ne passe pas dans le trou d'une équerre SUKI (test immédiat avec un article de la commande). Si elle passe : rien à ajouter. |
| **Outillage à vérifier** | Forets bois `Ø 3,0 mm` et `Ø 5,0 mm` | À acheter seulement s'ils manquent à l'atelier. |
| **Facultatif** | 8 équerres de charpente renforcées + ~50 vis `5 x 40 mm` | ~18 EUR. Sécurité supplémentaire, non requise grâce aux flancs collés-vissés. |
| **Inutile (annule 2.2, point 3)** | 2e flacon de colle SADER D3 `250 g` | Le flacon commandé suffit (besoin 80 à 165 g). |
| **Différé (inchangé)** | 4 plaques rigides `100 x 100 mm` + 4 Sylomer | Après réponse de NestWorks ; la question 5 peut supprimer le besoin de Sylomer. |

Référence à rendre au comptoir :

```text
82231865
```

Impact budgétaire : environ neutre (-10,90 EUR de retour, environ +17 EUR de tirefonds et dalle béton, plus ~5 EUR si les vis `3,5 x 30` sont nécessaires).

### 5.4 Corrections à reporter dans le dossier V2

Les corrections suivantes ne sont **pas encore appliquées** dans [DOSSIER_TECHNIQUE_Supports_Mobiles_C500_QIDI_Plus4_V2.md](./DOSSIER_TECHNIQUE_Supports_Mobiles_C500_QIDI_Plus4_V2.md) ni dans ses SVG (à faire sur demande) :

1. Masse C500 : remplacer « 120 à 130 kg » par « non confirmée, 95 à 130 kg ».
2. Supprimer « tenue x3 » (remplacer par « tenue améliorée d'environ x1,2 à x1,5 »).
3. Colle : retirer le 2e flacon de la nomenclature et du budget.
4. Dilatation : oblongs orientés en travers du fil sur toutes les équerres, sauf une ligne fixe au centre.
5. Vis `4 x 30` : 112 nécessaires pour 100 achetées, équerres de `C7` à poser en `3,5 x 14`.
6. Plan de coupe : « irréalisable » remplacé par « marge non garantie » pour l'option 325 mm de la V1.
7. Mesurer les platines `GD-60FD` et le plafond avant perçage et coupe de `C1` / `C2`.
8. Mail NestWorks : reprendre la version révisée de la section 4 (question 5 sur le montage).
