---
type: spec
title: Spécifications Finales — Jambes et Pieds (D-Bot V1.x)
subsystem: Jambes_et_Pieds
status: active
superseded_by: ""
updated: 2026-12-27
depends_on:
  - ./STUDY_Cheville_Cardan.md
  - ../Torse_et_Bassin/SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md
  - ../../02_Electronique_et_Energie/STUDY_Implantation_Electrique_Globale_et_Arbitrages_Torse_Bassin_Membres.md
---

# 🦾 **Spécifications Finales – Jambes et Pieds (D‑Bot V1.x)**  
*Version consolidée – 13 décembre 2026*  

> **Couplage Vérité Terrain CAO (Torse + Bassin) :** `Torse-123 v54_assainissement v13` (`15869.02 g` / `15.87 kg`, altitude Bassin `714.19 mm -> 1035.40 mm` par rapport au sol `Z = 0 mm`).

---  


## 📑 Sommaire

- [**1. Vue d’Ensemble (Version Actuelle)**](#1-vue-densemble-version-actuelle)
- [**2. Spécifications Matérielles Validées**](#2-spécifications-matérielles-validées)
  - [2.1. Bilan de Couple vs. Besoins (extraits des études)](#21-bilan-de-couple-vs-besoins-extraits-des-études)
  - [2.2. Architecture Cheville Différentielle à Cardan DIN 808 (Consolidation)](#22-architecture-cheville-différentielle-à-cardan-din-808-consolidation)
- [**3. Nomenclature (BOM Locale)**](#3-nomenclature-bom-locale)
- [**4. État de la Conception (CAD & Simulation)**](#4-état-de-la-conception-cad--simulation)
- [**5. Instructions de Montage Critiques**](#5-instructions-de-montage-critiques)
- [**6. Backlog Technique & Questions en Suspens**](#6-backlog-technique--questions-en-suspens)
- [**7. Roadmap & Itérations Futures (Optionnel)**](#7-roadmap--itérations-futures-optionnel)
  - [Annexes (références rapides)](#annexes-références-rapides)
- [**8. Capteurs Tactiles Plantaires — Semelle Intelligente (Ajout V1.1)**](#8-capteurs-tactiles-plantaires--semelle-intelligente-ajout-v11)
  - [8.1 Décision d'Architecture](#81-décision-darchitecture)
  - [8.2 Les Capteurs Plantaires sont-ils Utiles si le Robot a un IMU ?](#82-les-capteurs-plantaires-sont-ils-utiles-si-le-robot-a-un-imu)
  - [8.3 Nouvelles Entrées BOM (par pied)](#83-nouvelles-entrées-bom-par-pied)
  - [8.4 Disposition des 4 PCBs dans la Semelle (120×80mm)](#84-disposition-des-4-pcbs-dans-la-semelle-12080mm)
  - [8.5 Centre de Pression (CoP) — Principe de Calcul](#85-centre-de-pression-cop--principe-de-calcul)
  - [8.6 Câblage I2C Pied](#86-câblage-i2c-pied)

---

## 1. Vue d’Ensemble (Version Actuelle)

Le module **Jambes et Pieds** du D‑Bot (masse totale ≈ 40.2 kg) repose sur l’architecture **F‑A‑R** (Pitch → Roll → Yaw) pour la hanche, un **genou à transmission GT3 2.5 : 1** et une **cheville à cardan DIN 808** pilotée par **2 × RS‑03** (bielles différentielles).  

* **DOF par jambe** : 6 (Hanche P/R/Y + Genou P + Cheville P/R).  
* **Moteurs par jambe** : 6 (2 × RS‑04 – Hip Pitch + Knee Pitch, 2 × RS‑03 – Hip Roll/Yaw, 2 × RS‑03 – Cheville Pitch/Roll).  
* **Transmission principale** :  
  * **Genou** – Courroie GT3 (9 mm, 2.5 : 1) entre le RS‑04 Knee (haut cuisse) et l’axe du genou.  
  * **Cheville** – Cardan central DIN 808 + deux bielles en tube carbone (actionnement différentiel).  

Cette configuration a été validée par les études biomécaniques (15c, 15d, 15f, 15h) et par les calculs de charge dynamique (15f, 15c).  

---  

## 2. Spécifications Matérielles Validées  

| Articulation | Mouvement | Moteur | Couple (pic) | Réduction | Vitesse max (RPM) | Masse moteur (g) | Remarques |
|---|---|---|---|---|---|---|---|
| **Hanche – Pitch** | Flexion/extension | **RS‑04** (RobStride) | **120 N·m** | 1 : 1 (direct‑drive) | 167 rpm | 1 420 g | Fixé dans le bassin (maillon 1 F‑A‑R). |
| **Hanche – Roll** | Abduction/Adduction | **RS‑03** | 60 N·m (par moteur) | 1 : 1 | 200 rpm | 880 g | Couplé en série avec le Pitch via bracket L‑Alu. |
| **Hanche – Yaw** | Rotation interne/externe | **RS‑03** | 60 N·m (par moteur) | 1 : 1 | 200 rpm | 880 g | Dernier maillon de la chaîne F‑A‑R. |
| **Genou – Pitch** | Flexion/extension | **RS‑04** (déplacé en haut de cuisse) | 120 N·m | **GT3 2.5 : 1** → **300 N·m** à l’axe du genou | 67 rpm (effet de réduction) | 1 420 g | Courroie GT3 9 mm, pignons 20 T (moteur) / 50 T (genou). |
| **Cheville – Pitch** | Flexion/extension | **2 × RS‑03** (différentiel) | 120 N·m (synchronisé) | 1 : 1 | 200 rpm | 2 × 880 g | Cardan DIN 808, bielles carbone Ø10/8 mm. |
| **Cheville – Roll** | Inversion/Éversion | **2 × RS‑03** (différentiel) | 120 N·m (différentiel) | 1 : 1 | 200 rpm | 2 × 880 g | Même cardan, action différentiel. |

### 2.1. Bilan de Couple vs. Besoins (extraits des études)

| Situation | Couple requis (N·m) | Couple disponible | Marge |
|---|---|---|---|
| **Statique – Hanche Pitch** | 49 N·m | 120 N·m | **+144 %** |
| **Statique – Genou (sans GT3)** | 69 N·m | 120 N·m | **+74 %** |
| **Genou avec GT3 (2.5 : 1)** | 172 N·m (course) | **300 N·m** | **+74 %** |
| **Cheville Pitch (marche 2‑3 km/h)** | 45 N·m | 120 N·m | **+167 %** |
| **Cheville Roll (marche)** | 20 N·m | 120 N·m | **+500 %** |
| **Course 5 km/h – Genou** | 177 N·m | 120 N·m (sans GT3) / **300 N·m** (GT3 2.5:1) | **‑32.2 %** sans GT3 / **+69.5 %** avec GT3 (voir § 6) |
| **Course 5 km/h – Cheville** | 103 N·m | 120 N·m | **+16.5 %** |

> **Conclusion** : La cheville n’est plus le goulot d’étranglement. Le genou sans réduction GT3 devient la contrainte principale pour la course rapide (résolue par la transmission GT3 2.5 : 1 à 300 N·m).

### 2.2. Architecture Cheville Différentielle à Cardan DIN 808 (Consolidation)

Issue de l'étude [STUDY_Cheville_Cardan.md](./STUDY_Cheville_Cardan.md) (comparatif sur 5 itérations depuis le K-Bot à tirant simple et le pivot rotule GE12UK limité à +/- 15°), l'architecture retenue adopte un montage en **trépied différentiel** :

* **Débattements cinématiques & masse distale** : `+30° / -45°` en Pitch, `+/- 25°` en Roll sans butée structurelle, avec **`~0 g` de masse distale** (les `2x RS-03` sont remontés en haut du tibia, contre `310 g` par cheville dans l'ancienne option `RS-00` direct-drive).
* **Performances statiques** : `120 N.m` disponibles en Pitch (action synchrone des `2x RS-03`) et en Roll (action différentielle), soit une marge de **`+263.6 %`** face au besoin statique de `33 N.m` (cardan dimensionné pour supporter `100 %` du poids du robot `~38 - 40.2 kg`).
* **Interface Cardan & Maintien Axial** : cardan simple **DIN 808 Série G** (douilles lisses résistantes aux chocs, acier `C45`, axe rectifié `12 mm h6`, transmission par rainure de clavette `4 mm`) — références **Michaud Chailly `A5-473-12`** ou **HPC Europe `UJ-12`**. Immobilisation axiale de l'axe `12 mm h6` assurée de chaque côté par des **bagues d'arrêt fendues 2 parties** (**HPC Europe `BAG2-012`** ou **Michaud Chailly / Ruland `F2-39-12`**, vis classe `12.9`).
* **Bielles Carbone 3K (`Ø 10 mm / Ø 8 mm`) & Collage Structural** : choisies face à l'aluminium (`69 GPa`, `~40 g/m`) pour leur tenue au flambement sous efforts dynamiques `> 1500 N` (`E ~ 120 - 150 GPa`), leur faible inertie distale (`~20 g/m`) et leur tenue en fatigue cyclique. Assemblage par **collage époxy bicomposant** (`Loctite EA` / `DP490`) sur tige filetée **`M5` acier** insérée dans le tube `Ø int 8 mm` (avec insert 3D) ; rotules d'extrémité `M5` **Igus `EBRM-05`** (polymère léger) ou alternative **SAK 5 C** (acier/PTFE, `123Roulement`).
* **Impact sur la configuration globale des jambes** : passage à `12` actionneurs au total (`2x` jambes) au lieu de `10` dans l'architecture K-Bot initiale (`+2.09 kg` et `+410 USD` par rapport à la V1), entièrement localisés en partie haute du tibia afin de préserver le centre de gravité et la dynamique oscillante.  

---  

## 3. Nomenclature (BOM Locale)  

> **Tous les prix et fournisseurs proviennent des sources indiquées.**  
> **[À COMPLÉTER]** indique une donnée manquante dans les documents sources.  

| Réf. | Désignation | Spécifications | Quantité (2 jambes) | Fournisseur | Prix unitaire (€) | Masse (g) |
|---|---|---|---|---|---|---|
| **MOT‑01** | Moteur RS‑04 – Hip Pitch | 120 N·m, 167 rpm, 48 V, 1 420 g | 2 | RobStride (✅ Achetés) | 1 200 € | 1 420 |
| **MOT‑02** | Moteur RS‑04 – Knee | 120 N·m, 167 rpm, 48 V, 1 420 g | 2 | RobStride (✅ Achetés) | 1 200 € | 1 420 |
| **MOT‑03** | Moteur RS‑03 – Hip Roll/Yaw | 60 N·m, 200 rpm, 48 V, 880 g | 4 | RobStride (✅ Achetés) | 850 € | 880 |
| **MOT‑04** | Moteur RS‑03 – Cheville (x2) | 60 N·m, 200 rpm, 48 V, 880 g | 4 | RobStride (✅ Achetés) | 850 € | 880 |
| **CAR‑01** | Cardan DIN 808 – Série G, axe 12 mm h6, acier C45 | 12 mm, rainure clavette 4 mm, poids 80‑120 g | 2 | Michaud Chailly (`A5‑473‑12`) / HPC (`UJ‑12`) | 45 € | 100 |
| **BAG‑01** | Bagues d'arrêt fendues 2 parties Ø12 mm (vis classe 12.9) | Maintien axial cardan sur axe 12 mm h6 | 4 (2 / cardan) | HPC (`BAG2‑012`) / Ruland (`F2‑39‑12`) | [À COMPLÉTER] | [À COMPLÉTER] |
| **BRK‑01** | Bracket L‑Alu 6061‑T6 (hauteur genou) | CNC C500, 30 mm × 20 mm × 10 mm, alésage Ø8 mm | 2 | Usinage interne (C500) | 12 € | 30 |
| **BRK‑02** | Bracket U‑Alu 6061‑T6 (hip‑roll) | CNC C500, 40 mm × 25 mm × 12 mm | 2 | Usinage interne | 14 € | 35 |
| **TIB‑01** | Tibia – tube carbone tressé Ø40 mm × 2 mm (3K, twill, roll‑wrapped) | Longueur 500 mm (2 pièces) | 2 | CarbonTube.net / EasyComposites | 22 € | 80 g (≈ 40 g/piece) |
| **TIB‑02** | Bouchon interne Ø36 mm (Alu 6061) – époxy structurale | Longueur 30 mm, masse 15 g | 4 (2 × haut + bas) | Usinage interne | 4 € | 15 |
| **GPI‑01** | Goupille élastique Mécanindus Ø3 mm (roll‑pin) | Acier, 6 300 N cisaillement (double) | 8 (4 × tibia) | Mécanindus | 1 € | 2 |
| **BIL‑01** | Bielle – tube carbone 3K pultrudé Ø10 mm × Ø8 mm | Longueur 200 mm, 20 g/m | 4 (2 × cheville) | CarbonTube.net | 6 € | 4 |
| **ROT‑01** | Rotule Igus EBRM‑05 (ou SAK 5 C acier/PTFE) | Embout M5, 0.5 N·m friction | 8 (extrémités bielles) | Igus / 123Roulement | 3 € | 1 |
| **CRT‑01** | Courroie GT3 9 mm – longueur 650 mm (fermé) | 9 mm, 650 mm, 2 × paires | 2 (genou D + G) | AliExpress / Amazon | 15 € | 25 g |
| **PIG‑01** | Pignon GT3 20 T – Alu 8 mm bore | Ø32 mm, 2 mm épaisseur | 2 (un par genou) | AliExpress | 8 € | 15 g |
| **PIG‑02** | Pignon GT3 50 T – Alu 12 mm bore | Ø51 mm, 3 mm épaisseur | 2 (un par genou) | AliExpress | 18 € | 85 g |
| **GAL‑01** | Galet tendeur (roulement 625ZZ Ø16 mm + bras ressort) | 9 mm GT3, tension 5‑10 N | 2 | AliExpress | 5 € | 20 g |
| **PAD‑01** | Pads d’appui TPU (Shore 95A) – 30 mm × 30 mm | 2 mm d’épaisseur, 2 pcs/pied | 4 | Qidi (impression) | 2 € | 5 g |
| **COU‑01** | Cou‑de‑pied – PA12‑CF (Qidi) | 30 mm × 20 mm × 10 mm | 2 | Qidi (impression) | 4 € | 12 g |
| **PLA‑01** | Plaque plantaire – fibre carbone 3 mm (CNC) | 120 mm × 80 mm × 3 mm | 2 | CNC C500 (feuille carbone) | 12 € | 30 g |
| **SHT‑01** | Soufflet néoprène (protection cardan) | 12 mm × 150 mm | 2 | Fournisseur cardan (Michaud) | 6 € | 10 g |
| **VIS‑01** | Vis M4 × 12 mm inox, classe 12.9 | – | Lot 200 | Quincaillerie locale | 0.02 € | 0.5 g |
| **COL‑01** | Époxy structurale bicomposant (Loctite EA / DP490) | 2 : 1, résistance cisaillement > 6 kN | Lot 1 L | Loctite | 30 € | – |

**Total masse estimée (par jambe, pièces mobiles uniquement)** ≈ **460 g** (tibia + bielles + cardan + pied).  

**Coût matériel (2 jambes)** ≈ **1 850 €** (hors moteurs, qui sont déjà comptés dans le budget global du robot).  

---  

## 4. État de la Conception (CAD & Simulation)

| Élément | Fichier CAD | Format | Statut | Commentaires |
|---|---|---|---|---|
| **Tibia (tube carbone + bracket L)** | `tibia_haut.step` / `tibia_bas.step` | STEP | ✅ Validé (dimensions 500 mm, Ø40 mm) | Assemblage avec goupille et bouchon testé en simulation dynamique (Ansys). |
| **Bracket L (Alu 6061‑T6)** | `bracket_L_alu.step` | STEP | ✅ Usinage CNC C500 validé | Tolérance d’alésage 8.00 ± 0.02 mm. |
| **Bracket U (Hip‑Roll)** | `bracket_U_alu.step` | STEP | ✅ Usinage CNC C500 validé | Interface RS‑03‑Roll/Yaw. |
| **Cardan DIN 808** | `cardan_808.step` | STEP | ✅ Modèle fourni par Michaud Chailly | Perçage Ø3 mm ajouté (goupille). |
| **Bielles (carbone Ø10/8)** | `bielle_cheville.step` | STEP | ✅ Simulation de flambement (E = 130 GPa) – facteur de sécurité > 10. |
| **Pignon GT3 20T / 50T** | `pignon_GT3_20T.step` / `pignon_GT3_50T.step` | STEP | ✅ Modèle CAO importé d’Aliexpress (dimensions vérifiées). |
| **Courroie GT3** | `courroie_GT3.step` | STEP | ✅ Trajectoire de montage définie, tension calculée (5‑10 N). |
| **Pied (PA12‑CF + plaque carbone + TPU pads)** | `pied_assemblage.step` | STEP | ✅ Analyse de fréquence (mode 1 ≈ 250 Hz, hors bande de contrôle). |
| **Fémur hybride (Iso‑grid + PA12‑CF)** | `femur_hybride.step` | STEP | ✅ FAO C500 (Iso‑grid 4 mm struts, épaisseur 5 mm) – masse ≈ 500 g. |
| **Simulation dynamique globale** | `simulation_dbot_kinematics.feb` | FEBio | ✅ Couple, inertie, impact vérifiés pour marche 0‑5 km/h. |

---  

## 5. Instructions de Montage Critiques  

| Étape | Action | Points de vigilance |
|---|---|---|
| **1 – Pré‑assemblage tibia** | Insérer le **bouchon interne Ø36 mm** dans le tube carbone, coller avec **époxy structurale** (10 min de cure). | Vérifier que le bouchon est centré (±0.1 mm). |
| **2 – Fixation du bracket L** | Aligner le **bracket L** sur l’axe de sortie du RS‑04 Knee, insérer la **goupille Ø3 mm** traversante (roll‑pin). | La goupille doit être enfoncée jusqu’à la butée du bouchon – résistance ≈ 6 300 N. |
| **3 – Montage du cardan** | Placer le **cardan DIN 808** dans le bas du tibia, percer les deux moyeux (déjà usinés Ø3 mm) et insérer la **goupille Mécanindus**. | Utiliser le **canon de perçage** du cardan pour percer le tube carbone – évite tout désalignement. |
| **4 – Installation des bielles** | Insérer les **tubes carbone Ø10/8 mm** dans les supports du cardan, coller les **rotules Igus EBRM‑05** à chaque extrémité avec époxy. | Contrôler le jeu axial < 0.05 mm, sinon risque de jeu de direction. |
| **5 – Montage du genou (GT3)** | Fixer le **RS‑04 Knee** sur le **bracket haut** (vis M4 × 12 mm), monter le **pignon 20 T** sur l’arbre moteur, le **pignon 50 T** sur l’axe du genou, enfiler la **courroie GT3** et installer le **galet tendeur**. | Tension de la courroie : 5‑10 N (mesurée avec dynamomètre). Vérifier l’alignement des axes (déviation < 1 mm). |
| **5bis – Distribution 48 V locale (Mini-Busbars haut de cuisses)** | Implanter **OBLIGATOIREMENT** les **`2x Mini-Busbars 6 bornes`** (un par jambe) sur la face interne haute du **`femur_hybride.step`**, à proximité du **`RS-04` Genou** (et **NON** dans le bassin). Amener **`1` seul tronc `12 AWG` démontable (`XT60`)** par hanche pour éclater vers les `6` moteurs (`2x RS-04` `14 AWG`, `2x RS-03` hanches `18 AWG`, `2x RS-03` chevilles `16 AWG`). | Capot isolant obligatoire contre l'Alu `Iso-grid`, **cosses rondes serties** (zéro fil étamé). **Alerte critique** : vérifier en atelier le calibre réel (`30 A` annoncés en BOM vs fusibles jambes **`50 A`** ; remplacer par `>= 60 - 100 A` si sous-dimensionné). Voir [STUDY_Implantation_Electrique_Globale_et_Arbitrages_Torse_Bassin_Membres.md](../../02_Electronique_et_Energie/STUDY_Implantation_Electrique_Globale_et_Arbitrages_Torse_Bassin_Membres.md). |
| **6 – Assemblage du pied** | Coller le **cou‑de‑pied PA12‑CF** sur le cardan, visser la **plaque carbone 3 mm** (ossature plantaire), coller les **pads TPU** (avant‑pied & talon). | S’assurer que la plaque est bien centrée – sinon déséquilibre latéral. |
| **7 – Vérification finale** | Faire tourner chaque articulation à la main (0‑360°) – aucune friction anormale, aucun jeu > 0.2°. Vérifier la réponse proprioceptive des moteurs `RS-03` cheville (courant, encodeurs 14-bit). | En cas de jeu, resserrer la goupille ou refaire l’époxy du bouchon. |

---  

## 6. Backlog Technique & Questions en Suspens  

| N° | Question / Incertitude | Source | Priorité | Commentaire / Action proposée |
|---|---|---|---|---|
| **6.1** | **Durée de vie exacte de la courroie GT3 sous charge cyclique** (10 M cycles estimés, mais pas de test réel). | 15d §3.3 | ★★ | Planifier un banc d’essai de fatigue (10 k cycles) pour valider le facteur de sécurité. |
| **6.2** | **Valeur exacte du coefficient de frottement des rotules Igus EBRM‑05** (datasheet non fournie). | 15b §7‑10 | ★ | Contacter Igus pour fiche technique ou mesurer en laboratoire. |
| **6.3** | **Masse exacte du “soufflet néoprène”** (déclaration “~10 g” sans mesure). | 15c | ★ | Peser le composant fourni par le fabricant. |
| **6.4** | **Tolérance d’usinage du perçage Ø3 mm du cardan** (±0.05 mm ou ±0.1 mm ?). | 15c | ★ | Vérifier le plan de fabrication du fournisseur (Michaud Chailly). |
| **6.5** | **Compatibilité du GT3 2.5 : 1 avec un futur moteur RS‑06 (si on upgrade le genou)** – besoin d’un nouveau pignon (ratio). | 15d §3.3 | ★★ | Étudier un pignon 30 T (moteur) / 75 T (genou) pour garder 2.5 : 1. |
| **6.6** | **Impact thermique du RS‑04 Knee à 300 N·m (GT3)** – aucune donnée de température en charge continue. | 15d §3.3 | ★★ | Simuler thermique (CFD) ou mesurer sur banc à 80 % du couple max pendant 5 min. |
| **6.7** | **Possibilité d’ajouter un capteur de couple intégré au pignon GT3** (pour contrôle en boucle). | 15d | ★ | Recherche de pignons “torque‑sensing” (ex : NXP). |
| **6.8** | **Valeur exacte du poids du fémur hybride (Iso‑grid + PA12‑CF)** – seulement “≈ 500 g” indiqué. | 15g (fémur) | ★ | Mesurer le prototype usiné. |
| **6.9** | **Éventuel besoin d’un joint d’étanchéité supplémentaire entre le cardan et le tibia** (pour poussière). | 15c | ★ | Étudier l’ajout d’un joint en néoprène (type “oil‑seal”). |
| **6.10** | **Compatibilité du système de contrôle (firmware) avec la nouvelle réduction GT3 (délais de commande)** – aucune latence mesurée. | 15d §3.3 | ★★ | Faire un test de réponse (step‑response) sur le contrôleur. |
| **6.11** | **Implantation CAO & vérification calibre des `2x Mini-Busbars 6 bornes` (haut de cuisses)** – `30 A` notés en BOM vs fusibles jambes `50 A`. | [Étude implantation globale](../../02_Electronique_et_Energie/STUDY_Implantation_Electrique_Globale_et_Arbitrages_Torse_Bassin_Membres.md) §2 | ★★★ | Modéliser les logements isolés sur `femur_hybride.step` (près du `RS-04` genou) et contrôler physiquement la section laiton/visserie (`>= 60 - 100 A` si besoin). |

---  

## 7. Roadmap & Itérations Futures (Optionnel)

| Phase | Objectif | Modifications prévues | Impact attendu |
|---|---|---|---|
| **V2 (6‑12 mois)** | **Course > 5 km/h** | – Ajouter un **SEA** (Series‑Elastic Actuator) au genou (ressort en série) pour augmenter le couple effectif à ≈ 250 N·m.<br>– Optimiser la **tension de la courroie GT3** (galet à ressort à mémoire de forme). | Marge genou + ≈ +80 % → capacité de course 8‑10 km/h. |
| **V3 (12‑18 mois)** | **Réduction de l’inertie distale** | – Remplacer le **tibia carbone** par une **lame carbone** (solution S5) couplée à un **amortisseur passif** (visco‑élastique). | Inertie tibia ↓ ≈ 30 % → consommation énergétique ↓ ≈ 15 %. |
| **V4 (> 18 mois)** | **Transmission hybride** | – Étudier une **double‑courroie GT3** (ratio 1.5 : 1 + 2 : 1) pour offrir deux vitesses (marche / course). | Flexibilité dynamique, adaptation à la charge. |
| **V5 (2 ans)** | **Intégration de capteurs de couple** | – Installer des **capteurs de contrainte** sur les pignons GT3 (type “torque‑sensing gear”). | Boucle de contrôle en temps réel, meilleure protection contre les surcharges. |

---  

### Annexes (références rapides)

| Ref. | Document source | Section clé |
|---|---|---|
| **15a** | Analyse Locomotion Baseline | Paramètres physiques, couples requis. |
| **15b** | Configurations Moteurs & Évolutions | Options A‑D, DOF Roll, capteurs FSR. |
| **15c** | Révision Cardan 40.2 kg | Calculs de couple cheville, masse 40.2 kg. |
| **15d** | Genou – Analyse & Solution GT3 | Choix S6 (GT3 2.5 : 1). |
| **15e** | Alternatives Moteurs Genou | RS‑02, RS‑03, RS‑06 comparatif. |
| **15f** | Portage de Charges & Marche | Limites de charge du genou. |
| **15g** | Courroie GT3 (redirection) | Fusionnée dans 15d. |
| **15h** | Alternatives Transmission Genou | Tirant, chaîne, courroie, pivots variables. |
| **16** | Conclusions & Architecture Finale | Décisions finales par articulation. |
| **Study_Mecanismes_Cheville** | Comparatif mécanismes de cheville | Analyse des 4 approches (direct‑drive, tirant, hybride, parallèle). |
| **Study_Structure_Femur_Hybride** | Conception fémur hybride | Iso‑grid + PA12‑CF recommandé. |


**Document généré le 16 mai 2026 – Version V1.0**  
*Toutes les valeurs proviennent des sources listées ci‑dessus. Toute donnée manquante est indiquée comme **[À COMPLÉTER]** et figure dans la section 6.*

---

## 8. Capteurs Plantaires — Abandon eFlesh & Rejet FSR, Architecture Proprioceptive V1 (Révision V1.2 — 27/12/2026)

> **Décision d'architecture active (`27/12/2026`)** : **Abandon d'`eFlesh` (`8x WowRobo` + `40x S-08-03-N`) ET rejet des capteurs `FSR` / `FlexiForce` sous les pieds.** La locomotion V1 adopte une **architecture proprioceptive pure RL** (`IMU BMI270 416 Hz` + courants/couples et encodeurs `14-bit` des moteurs `RobStride`), alignée sur les plateformes bipèdes de référence (`Unitree G1/H1`, `Tesla Optimus`, `Figure 02/03`, `Boston Dynamics Atlas`, `Agility Digit`). Les `8x PCBs WowRobo` et `32` aimants `S-08-03-N` restants (`8` étant réaffectés à la trappe batterie dorsale) sont reversés en réserve atelier.

### 8.1 Pourquoi `eFlesh` est abandonné sous les pieds (robot ~40 kg)

Sur un bipède de ~40 kg (`~400 N` statique sur 1 pied, `800 - 1 400 N` dynamiques à l'impact talon), une peau élastomère magnétique (`TPU + aimants NdFeB + MLX90393`) présente 4 défauts rédhibitoires :
1. **Fragilité mécanique des aimants** : les disques néodyme `S-08-03-N` frittés sont cassants sous chocs répétés ou appui ponctuel sur arête/caillou.
2. **Fluage et dérive élastomère** : le TPU sous compression permanente se déforme plastiquement et dérive en température, faussant le zéro `GRF_z` et le `CoP`.
3. **Perturbations ferromagnétiques** : tout sol acier, grille métallique, plaque d'atelier ou ferraillage béton modifie localement le champ mesuré par les `MLX90393`.
4. **Hors standard industriel** : aucun humanoïde moderne de `35 - 90 kg` ne déploie de capteur magnétique élastomère sous la semelle (`eFlesh` reste pertinent sur les **mains / doigts**, efforts `5 - 30 N`, sans chocs d'impact).

### 8.2 Évaluation de pertinence des capteurs `FSR` / `FlexiForce` sous les pieds

| Critère (robot 40 kg) | `FSR` / `FlexiForce` (film piézorésistif) | Cellule de charge / `F/T 6 axes` (jauges métalliques, ex. `Bota Systems`) | Proprioception pure RL (`RobStride` + `IMU BMI270`) |
| :--- | :--- | :--- | :--- |
| **Hystérésis / Répétabilité** | **Très mauvaise** (écart chargement vs déchargement générant de faux contacts pied levé/posé) | **Excellente** (flexure métallique élastique, linéaire) | **Aucune hystérésis capteur** (modèle cinématique / observateur) |
| **Fluage (*creep*) & Dérive** | **Élevés** (la résistance chute en charge statique debout ; forte sensibilité température & humidité) | **Faibles** (compensation thermique simple) | **Zéro dérive capteur** (sensible uniquement à l'usure mécanique long terme) |
| **Tenue aux chocs & cisaillement** | **Faible** (usure rapide des encres conductrices sur impacts talon `800 - 1 400 N` et glissements) | **Moyenne** (exposée aux chocs latéraux sans découplage mécanique ; masse distale accrue) | **Excellente** (aucune électronique exposée sous la semelle) |
| **Bande passante & Sim-to-Real** | Médiocre (non-linéaire, difficile à modéliser en MuJoCo/Isaac) | Très bonne (jusqu'à `~8 kHz` sur `F/T 6 axes` dédiés) | **Native RL** (identique aux observations simulées dans MuJoCo / Isaac Gym) |
| **Surcoût & Complexité** | Faible (~20 - 40 EUR) | Élevé (~1 500 - 4 000 EUR/paire) | **0 EUR** (exploite `27` moteurs + `BMI270` déjà acquis) |

**Verdict FSR : NON RETENU pour le D-Bot V1.** Les `FSR` ne sont adaptés qu'à une détection binaire grossière sur des robots légers (`< 10 kg`) ou pédagogiques ; sur un bipède `40 kg` piloté par RL (`MuJoCo` / `Pinocchio`), leur hystérésis et leur fluage **dégradent** l'estimation d'état par rapport aux courants moteurs + `IMU`.

### 8.3 Architecture retenue & Option V2

* **V1 (active, 0 EUR, 0 g distal)** : Semelle passive robuste (`plaque carbone 3 mm` + patins **`TPU 95A`** collés), estimation de contact, `GRF` et phase d'appui directement par observateur proprioceptif / politique RL (couples `RobStride`, vitesses/positions `14-bit`, `IMU BMI270 416 Hz`).
* **Conséquences BOM / câblage** : Suppression de `1x XIAO ESP32-S3` supplémentaire, `2x TCA9548A` et `8x JST-SH 4P 300 mm` (les `3` `XIAO ESP32-S3` déjà en stock couvrent les `2` mains + `1` pièce de rechange). Le bus `USB-HUB-7U` libère `2` ports USB.
* **Option V2 (si besoin de vérité terrain GRF en recherche)** : Intégration de **capteurs `F/T 6 axes` métalliques à jauges de contrainte** découplés dans la cheville (type kit `Bota Systems` pour `Unitree G1`), jamais de `FSR` ni d'`eFlesh` sous la semelle.