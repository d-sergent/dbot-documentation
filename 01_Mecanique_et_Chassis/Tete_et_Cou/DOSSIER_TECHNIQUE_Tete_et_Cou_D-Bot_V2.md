---
type: dossier_technique
title: Dossier Technique de Référence — Tête et Cou D-Bot V2 (Unitree H2 1.08x / PhysCAD)
subsystem: Tete_et_Cou
status: active
superseded_by: ""
cad_source: Tete_Cou_Master (PhysCAD)
cad_version: v2
updated: 2026-12-27
depends_on:
  - ./SYNTHESE_METROLOGIQUE_Tete_et_Cou.md
  - ./STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md
  - ../Torse_et_Bassin/DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md
  - ../../04_Perception_et_Sensors/FINAL_Architecture_Audio.md
---

# Dossier Technique de Référence : Tête et Cou D-Bot V2 (`Tete_Cou_Master v2` / PhysCAD `0.9.48`)

> **Statut** : **Référence active unique (Niveau 1)** — remplace intégralement l'ancienne architecture V1 Fusion 360 / casque Mandalorian (`FINAL_CONSOLIDE_Tete_et_Cou.md`, `AUDIT_ETUDE_Tete_et_Cou.md`, `FINAL_URDF_Cou.md`, passés en `status: obsolete`).  
> **Source de vérité CAO** : `Tete_Cou_Master v2 (PhysCAD 0.9.48)` (`~/Documents/PhysCAD/D-Bot/Tete_Cou/Tete_Cou_Master.physcad`, `10.58 MiB`, `0` erreur de timeline, `dirty: False`).  
> **Exports souverains & sauvegardes** : `Exports_CAO_DBot_PhysCAD/02_Tete_et_Cou/` (`DBot_Tete_et_Cou_Souverain.FCStd` `2.55 Mo`, `28` composants uniques / `29` occurrences, `0` lien cassé, `restic 6ae68ed8`, `2026-12-27_2306_tete_v2_physcad-0.9.48.zip` `17.31 MiB`).  
> **Audit de référence** : [SYNTHESE_METROLOGIQUE_Tete_et_Cou.md](./SYNTHESE_METROLOGIQUE_Tete_et_Cou.md) | `Exports_CAO_DBot_PhysCAD/02_Tete_et_Cou/Audits/AUDIT_METROLOGIQUE_Tete_et_Cou.json`.

---

## 📑 Sommaire

- [**1. Architecture Globale V2 et Choix Morphologique**](#1-architecture-globale-v2-et-choix-morphologique)
- [**2. Chaîne Cinématique 2-DOF (Yaw -> Pitch), Moteurs EL05 / RS-05 et Spécification URDF V2**](#2-chaîne-cinématique-2-dof-yaw---pitch-moteurs-el05--rs-05-et-spécification-urdf-v2)
  - [2.1 Spécifications Actionneurs EL05 / RS-05 et Protocole MIT](#21-spécifications-actionneurs-el05--rs-05-et-protocole-mit)
  - [2.2 Convention Axes URDF (REP 103) et Table des Liens / Joints V2](#22-convention-axes-urdf-rep-103-et-table-des-liens--joints-v2)
  - [2.3 Orientation 180 deg des Moteurs et Lumière de Passage Câbles](#23-orientation-180-deg-des-moteurs-et-lumière-de-passage-câbles)
- [**3. Squelette Interne 100 % Aluminium 7075-T6 (P2.4 et P4.3)**](#3-squelette-interne-100--aluminium-7075-t6-p24-et-p43)
- [**4. Coque Crânienne H2 Démontable en 2 Parties (PA12-CF) et Visière Cyclope Organique**](#4-coque-crânienne-h2-démontable-en-2-parties-pa12-cf-et-visière-cyclope-organique)
  - [4.1 Coques Avant et Arrière H2 (Plan de Coupe X = 14.0 mm)](#41-coques-avant-et-arrière-h2-plan-de-coupe-x--140-mm)
  - [4.2 Visière Cyclope Organique (Nez Pincé, Congés et Aération)](#42-visière-cyclope-organique-nez-pincé-congés-et-aération)
- [**5. Intégration Capteurs (OAK-D Pro Affleurant et ReSpeaker XVF3800)**](#5-intégration-capteurs-oak-d-pro-affleurant-et-respeaker-xvf3800)
  - [5.1 Caméra Stéréo OAK-D Pro AF (Affleurante et Rigide)](#51-caméra-stéréo-oak-d-pro-af-affleurante-et-rigide)
  - [5.2 Module Audio ReSpeaker XVF3800 et 4 Cheminées TPU 95A Affleurantes](#52-module-audio-respeaker-xvf3800-et-4-cheminées-tpu-95a-affleurantes)
- [**6. Bilan de Masse Consolidé et Comparatif V1 vs V2**](#6-bilan-de-masse-consolidé-et-comparatif-v1-vs-v2)
- [**7. Nomenclature Locale (BOM V2), Quincaillerie et Solénoïdes**](#7-nomenclature-locale-bom-v2-quincaillerie-et-solénoïdes)
- [**8. Traçabilité CAO, Captures Visuelles et Recommandations Atelier**](#8-traçabilité-cao-captures-visuelles-et-recommandations-atelier)

---

## 1. Architecture Globale V2 et Choix Morphologique

La refonte **Tête et Cou V2** répond aux objectifs fixés par l'étude [STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md](./STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md) (Vague 2 : `P2.2`, `P2.3`, `P2.4`, `P4.3`) :

- **Gabarit morphologique retenu : Unitree H2 à l'échelle `1.08x`** (préféré au H2+ trop volumineux, au G1 trop excentré pour l'OAK-D Pro + audio, et au R1 moins harmonieux). Ce ratio `1.08x` aligne naturellement la largeur du visage (`151.25 mm` hors visière, `160.00 mm` avec pavillons d'oreilles de la visière) et la hauteur (`223.95 mm`) sur le buste `Torse_Full_All_Master v58`.
- **Conception modulaire dédiée dans PhysCAD** : la tête constitue le **2e fichier maître modulaire officiel** du robot (`Tete_Cou_Master.physcad`), séparé de `Torse_Full_All_Master.physcad` pour éviter la limite JSON V8/Electron (`512 MiB`) et permettre des rebuilds rapides (`< 2 s`).
- **Squelette 100 % Aluminium `7075-T6` découplé des peaux FDM** : aucune pièce `PLA` ou `PA12-CF` ne reprend les efforts de maintien entre la plaque de cou, les moteurs `EL05`, les `4x` roulements `6804-2RS` et la platine rigide `OAK-D Pro`.
- **Bibliothèque partagée `_Bibliotheque_Capteurs/`** : `OAK_D_Pro_Simple.physcad` (`78 KB`) et `ReSpeaker_XVF3800_Simple.physcad` (`101 KB` vs `17.8 MB` de STEPs bruts) sont maintenus comme modèles allégés réutilisables.

![Vue de face Tête et Cou V2 (H2 1.08x, visière Cyclope et OAK-D Pro affleurant)](./media/tete_v2_face.png)

---

## 2. Chaîne Cinématique 2-DOF (Yaw -> Pitch), Moteurs EL05 / RS-05 et Spécification URDF V2

### 2.1 Spécifications Actionneurs EL05 / RS-05 et Protocole MIT

Le cou conserve l'architecture série **2-DOF (`Yaw -> Pitch`)** pilotée par deux moteurs **RobStride `EL05` / `RS-05`** liés depuis `_Bibliotheque_Moteurs_RobStride/EL05_RobStride.physcad`.

| Paramètre Constructeur (`RS05User Manual260713.pdf`) | Valeur Certifiée | Remarque Ingénierie |
| :--- | :---: | :--- |
| **Rapport de réduction interne (train planétaire)** | **`7.75:1`** | Corrige l'erreur historique V1 (`1:1` / `10:1` obsolètes) |
| **Masse calibrée STEP OEM (`EL05_RobStride`)** | **`228.46 g`** / unité | `2x EL05 = 456.92 g` (moteurs Yaw + Pitch) |
| **Couple nominal / crête** | **`1.6 N.m` / `5.5 N.m`** | Limite opérationnelle logicielle bridée à `5.5 N.m` |
| **Facteurs d'échelle CAN MIT (16-bit)** | **`17.0 N.m` / `33.0 rad/s`** | À utiliser obligatoirement dans l'encodeur/décodeur CAN MIT (`Code/dbot/motors/neck.py`) |
| **Vitesse opérationnelle recommandée** | **`<= 3.14 rad/s`** | Protection mécanique et optique |
| **Alimentation bus** | **`48 V DC`** | Sortie XT30 + CAN déportée (zéro arbre creux traversant) |

### 2.2 Convention Axes URDF (REP 103) et Table des Liens / Joints V2

Dans `Tete_Cou_Master.physcad`, le repère CAO est **natif REP 103** : **`+X` vers l'avant (regard)**, **`+Y` vers la gauche**, **`+Z` vers le haut**.

| Joint URDF | Type | Axe (xyz) | Position Locale (mm) | Limites Logicielles | Liens Parent -> Enfant |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `neck_yaw_joint` | `revolute` | `0 0 1` (`+Z`) | `(0.0, 0.0, 0.0)` | `+/- 1.57 rad` (`+/- 90 deg`) | `torso_link` (`Plaque_de_Cou_Interface_Ref`) -> `neck_yaw_link` |
| `neck_pitch_joint` | `revolute` | `0 1 0` (`+Y`) | `(20.0, 0.0, 105.0)` | `[-0.61, +0.70] rad` (`-35/+40 deg` à confirmer après montage harnais) | `neck_yaw_link` (`Chape_Yaw_U_7075`) -> `neck_pitch_link` |
| `oak_d_pro_optical_joint` | `fixed` | — | `(110.3, 0.0, 112.25)` | — | `neck_pitch_link` -> `oak_d_pro_link` |
| `respeaker_array_joint` | `fixed` | — | `(14.0, 0.0, 187.04)` | — | `neck_pitch_link` -> `respeaker_link` |

### 2.3 Orientation 180 deg des Moteurs et Lumière de Passage Câbles

- **Double rotation `180 deg`** : les deux actionneurs **`EL05_Yaw`** (`Z = 0..47 mm`) et **`EL05_Pitch`** (axe `(X = 20.0, Z = 105.0 mm)`) sont orientés à **`180 deg`** afin que leurs connecteurs **XT30 + CAN pointent vers `-X` (l'arrière)**, directement dans l'alignement du couloir de câbles.
- **Lumière oblongue (`Plaque_de_Cou_Interface_Ref`, `f7`)** : lumière arrondie `9.0 x 27.0 mm` (`X = -36.5..-27.5 mm`, `Y = -13.5..+13.5 mm`, rayon maximal `37.74 mm < 40.4 mm` paroi interne du cou H2). Ce réajustement devra être reporté sur la plaque de cou dans `Torse_Full_All_Master.physcad` lors de la prochaine révision Torse.
- **Double palier Yaw espacé de `14.0 mm` (`P2.3`)** : les `2x` roulements **`6804-2RS`** (`Z_centre = 54.0` et `68.0 mm`, Ø int. `20` / Ø ext. `32` / larg. `7 mm`) remplacent l'unique `6804-2RS` V1 et éliminent le rotulage parasite sous effort latéral.
- **3 colonnes verticales du `Carter_Fixe_Yaw_7075`** : implantées à `R = 27.5 mm` de sorte que le secteur arrière `-X` reste **100 % dégagé** pour le faisceau câbles (moteurs + USB-C `OAK-D Pro` + USB `ReSpeaker`).

![Vue isométrique interne du squelette 100 % Aluminium 7075-T6 et capteurs](./media/tete_v2_squelette_interne.png)

---

## 3. Squelette Interne 100 % Aluminium 7075-T6 (P2.4 et P4.3)

Toutes les cotes et masses ci-dessous proviennent directement de l'audit certifié `AUDIT_METROLOGIQUE_Tete_et_Cou.json` (`density = 2.81 g/cm3` pour `Aluminum 7075-T6/T651`, `5.2469 g/cm3` densité équivalente pour `3.4306 cm3 = 18.00 g` par roulement `6804-2RS`).

| Composant | Sous-ensemble | Matériau | Vol. (`cm3`) | Masse (`g`) | Encombrement `X x Y x Z` (`mm`) | Rôle Mécanique |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **`Plaque_de_Cou_Interface_Ref`** | `01_Plaque_de_Cou_Interface_Ref` | Alu `7075-T6` | `35.70` | **`100.32`** | `100.0 x 100.0 x 4.7` | Interface torse (`4x Ø 3.2` M3 BCD `Ø 38.5` + lumière `9 x 27 mm`) — *déjà comptée dans le Torse* |
| **`Carter_Fixe_Yaw_7075`** | `02_Palier_Yaw_Double6804_7075` | Alu `7075-T6` | `15.85` | **`44.54`** | `57.5 x 65.0 x 72.0` | Tour fixe à 3 colonnes laissant `-X` libre, logements `2x 6804-2RS` |
| **`Hub_Yaw_Double6804_7075`** | `02_Palier_Yaw_Double6804_7075` | Alu `7075-T6` | `5.79` | **`16.27`** | `30.0 x 30.0 x 25.0` | Moyeu rotor `EL05_Yaw` traversant les `2x 6804-2RS` |
| **`Roulement_6804_2RS_Yaw_Bas/Haut`** | `02_Palier_Yaw_Double6804_7075` | `6804-2RS` (`x2`) | `2x 3.43` | **`36.00`** | `32.0 x 32.0 x 7.0` | Double palier Yaw (entraxe `14.0 mm`, `Z = 54 / 68 mm`) |
| **`Chape_Yaw_U_7075`** | `03_Chape_Yaw_U_Pitch_7075` | Alu `7075-T6` | `44.82` | **`125.94`** | `54.0 x 71.0 x 55.0` | Chape en U (flanc stator `-Y` `6 mm` + flanc palier `+Y` `8 mm`) |
| **`Roulement_6804_2RS_Pitch_G/D`** | `03_Chape_Yaw_U_Pitch_7075` | `6804-2RS` (`x2`) | `2x 3.43` | **`36.00`** | `32.0 x 7.0 x 32.0` | Paliers symétriques d'axe Pitch `(X = 20, Z = 105)` |
| **`Hub_Pitch_G_7075`** | `03_Chape_Yaw_U_Pitch_7075` | Alu `7075-T6` | `7.73` | **`21.71`** | `30.0 x 18.0 x 30.0` | Moyeu entraîneur côté rotor `EL05_Pitch` (`+Y`) |
| **`Hub_Pitch_D_7075`** | `03_Chape_Yaw_U_Pitch_7075` | Alu `7075-T6` | `4.33` | **`12.18`** | `28.0 x 12.0 x 28.0` | Moyeu suiveur côté palier opposé (`-Y`) |
| **`Platine_OAKD_VESA_7075`** | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | Alu `7075-T6` | `6.42` | **`18.04`** | `4.0 x 106.0 x 26.5` | Fixation rigide `2x M4` VESA `75 mm` + fenêtre dissipateur `52 x 17.5 mm` |
| **`Flanc_Pitch_G/D_7075`** (`x2`) | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | Alu `7075-T6` | `2x 5.84` | **`32.80`** | `79.4 x 4.0 x 36.5` | Bras latéraux allégés par `2x` poches CNC chacun |
| **`Traverse_Superieure_7075`** | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | Alu `7075-T6` | `4.37` | **`12.27`** | `12.0 x 91.0 x 4.0` | Entretoise haute rigidifiant le berceau et portant les montants audio |
| **`Patte_Fixation_Coque_G/D_7075`** (`x2`) | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | Alu `7075-T6` | `2x 5.36` | **`30.10`** | `34.0 x 23.5 x 25.0` | Pattes latérales à cheval sur la coupe `X = 14.0 mm` (`4x Ø 3.3 mm` M3) |
| **`Entretoise_Avant_G/D_7075`** (`x2`) | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | Alu `7075-T6` | `2x 0.16` | **`0.88`** | `4.0 x 6.0 x 8.0` | Interface de maintien avant entre platine et visière/coque |

> **Contrôle d'alignement automatique (`AUDIT_ALIGNEMENT_Tete_et_Cou.json`)** : **`6 / 6` paires bilatérales symétriques OK** (`Flanc_Pitch`, `Patte_Fixation_Coque`, `Montant_Couronne`, `Entretoise_Avant`, `Hub_Pitch`, `Roulement_6804_Pitch`) par rapport au plan médian `Y = 0.0 mm`.

---

## 4. Coque Crânienne H2 Démontable en 2 Parties (PA12-CF) et Visière Cyclope Organique

### 4.1 Coques Avant et Arrière H2 (Plan de Coupe `X = 14.0 mm`)

Générées par opérations booléennes étanches (`manifold3d` / `trimesh`, script `build_h2_2part_shells.py`) sur le gabarit `H2_head_yaw_108_local` (épaisseur de paroi `2.8 mm`, densité FDM calibrée `PA12-CF = 0.560 g/cm3`) :

| Pièce | Fichier Maillage | Volume (`cm3`) | Masse (`g`) | Encombrement `X x Y x Z` (`mm`) | Caractéristiques |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **`Coque_Avant_H2_PA12CF`** | `Coque_Avant_H2_PA12CF.{ply,stl}` | `248.82` | **`139.34`** | `109.65 x 151.24 x 223.89` | `X >= 14.0 mm`, visage & nez H2 intacts (`Z_min = 96.5 mm`), poches USB-C cachées `\|Y\| >= 8.5 mm` |
| **`Coque_Arriere_H2_PA12CF`** | `Coque_Arriere_H2_PA12CF.{ply,stl}` | `205.83` | **`115.27`** | `88.42 x 151.25 x 191.48` | `X <= 14.0 mm`, démontage rapide pour accès `EL05`, câblage et dissipateur |

- **Imprimabilité Qidi Plus 4** : les deux coques tiennent sans découpe additionnelle dans le volume `305 x 305 x 280 mm`, et l'assemblage mécanique est repris par les deux **`Patte_Fixation_Coque_G/D_7075`** qui chevauchent le plan de séparation `X = 14.0 mm`.

### 4.2 Visière Cyclope Organique (Nez Pincé, Congés et Aération)

- **Corps natif `Visiere_Cyclope_PA12CF` (`f286`)** : `135.88 cm3`, **`76.09 g`** (`PA12-CF` `0.560 g/cm3`), encombrement `125.34 x 160.00 x 56.75 mm`.
- **Profil frontal aplati et reculé** : face avant plane à `X = 110.30 mm` (à `0.12 mm` près sur `Y = -49..+49 mm`) pour amener le congé supérieur (`X = 108.30 mm`) en contact net avec le front H2 (`108.36 mm`).
- **Pont nasal pincé** (`Z = 93.5 mm` au centre `Y = 0`, descendant à `85.5` à `|Y| = 6.5`, `80.5` à `|Y| = 13`, `79.5` à `|Y| = 26 mm`) dissimulant intégralement la fiche USB-C coudée sortant sous l'`OAK-D Pro`.
- **Finitions & thermique** : congés périphériques **`r = 2.0 mm`** (arêtes supérieures/inférieures) et **`r = 1.5 mm`** (couronnes d'oreilles `Ø 56 mm` coaxiales aux oreilles H2 à `(13.1, +/- 75.6, 108.2)`) ; poches internes symétriques de ventilation et passage USB-C (basses `|Y| = 11.5..44.0, Z = 84.5..97.5`, nasales `|Y| = 7.0..11.5, Z = 87.8..97.5`, hautes `|Y| = 16.0..42.0, Z = 127.0..131.0`).

![Vue isométrique Tête et Cou V2 avec coque arrière semi-transparente et cheminées TPU bleues](./media/tete_v2_iso.png)

---

## 5. Intégration Capteurs (OAK-D Pro Affleurant et ReSpeaker XVF3800)

### 5.1 Caméra Stéréo OAK-D Pro AF (Affleurante et Rigide)

- Modèle simplifié lié : **`_Bibliotheque_Capteurs/OAK_D_Pro_Simple.physcad`** (`78 KB`, masse pesée datasheet **`91.00 g`**).
- Position certifiée : **`X = 87.40..110.30 mm`**, `Y = -48.50..+48.50 mm`, `Z = 97.50..127.00 mm` (lentilles saillantes de `+0.40 mm` à `X = 110.70 mm`, zéro obstruction optique).
- **Fixation 100 % rigide (`P4.3`)** : vissée par l'arrière sur `Platine_OAKD_VESA_7075` (`2x M4` entraxe `75 mm`, fenêtre ouverte `52 x 17.5 mm` exposant le dissipateur arrière vers le volume interne ventilé). Aucune mousse molle résonante (`8-15 Hz`).

### 5.2 Module Audio ReSpeaker XVF3800 et 4 Cheminées TPU 95A Affleurantes

L'import OCCT des fichiers STEP officiels Seeed (`1-up.stp` et `respeaker_mic_array_xvf3800_1_with-xiao-0820.stp`, capot bas `1-down.stp` écarté) a corrigé une cote critique historique de la documentation (`Ø 70 mm` -> **`Ø 100.0 mm` PCB / `Ø 106.0 x 13.0 mm` capot `1-up`**) :

- **Modèle simplifié lié** : `_Bibliotheque_Capteurs/ReSpeaker_XVF3800_Simple.physcad` (`101 KB`, masse calibrée **`50.00 g`** avec capot `1-up`), implanté en `(X = 14.0, Y = 0.0, Z = 177.5..190.5 mm)`.
- **Emplacement des 4 micros MEMS** : `( +/- 33.0, +/- 33.0 ) mm` relative au centre PCB (rayon **`R = 46.67 mm`**), `3x` fixations `M2` à `(0, +34.0)` et `(+/- 21.35, -24.5)`.
- **Support interne découplé** : `Support_Interne_ReSpeaker_PA12CF` (`f607`, `31.33 cm3`, **`17.55 g`**, contour réel H2 à 24 points, ouverture centrale `Ø 96 mm`) relié à `Traverse_Superieure_7075` par `2x Montant_Couronne_G/D_PA12CF` (`2x 1.31 g = 2.62 g`).
- **Anneau monolithique `Anneau_TPU95A_4Cheminees_Affleurantes`** (`f655`, `15.26 cm3`, **`18.32 g`** @ `1.200 g/cm3`) : `4` cheminées acoustiques évasées **`Ø 13.8 ext. / Ø 10.0 int.`** débouchant **affleurantes à l'air libre** sur le dôme H2 (`Z_max = 210.08 mm`), assurant une captation 360 deg symétrique tout en découplant les vibrations moteurs.
- **Haut-parleur TTS `5 W` (`CQRobot` JST `1.25 mm`)** : réservation interne `05_Keepout_HP_5W` (`c18`, masquée dans l'audit de masse) prévue en partie basse (zone buccale / découplée acoustiquement des 4 micros par mousse haute densité).

---

## 6. Bilan de Masse Consolidé et Comparatif V1 vs V2

Chiffres vérifiés au centième de gramme depuis `AUDIT_METROLOGIQUE_Tete_et_Cou.json` (`Tete_Cou_Master v2`) :

| Sous-ensemble | Masse V2 Auditée (`g`) | Inclusion Mobile Pitch (`g`) | Notes |
| :--- | :---: | :---: | :--- |
| **`Plaque_de_Cou_Interface_Ref`** (Alu `7075-T6`) | `100.32 g` | Non | **Déjà comptée dans `Torse_Full_All_Master`** (exclue du net ajouté) |
| **Tour fixe Yaw** (`Carter` + `Hub` + `2x 6804-2RS`) | `96.81 g` | Non | `44.54 + 16.27 + 36.00 g` |
| **Actionneur `EL05_Yaw`** (STEP OEM) | `228.46 g` | Non | Orienté `180 deg` |
| **Chape Yaw U + `2x 6804-2RS` Pitch + `2x Hubs Pitch`** | `195.83 g` | Non | `125.94 + 36.00 + 21.71 + 12.18 g` |
| **Actionneur `EL05_Pitch`** (STEP OEM) | `228.46 g` | Non | Axe `(20, 0, 105)`, orienté `180 deg` |
| **Structure mobile Pitch Alu `7075-T6`** (8 pièces) | `94.09 g` | **`94.09 g`** | `Platine` `18.04` + `2x Flanc` `32.80` + `Traverse` `12.27` + `2x Patte` `30.10` + `2x Entretoise` `0.88` |
| **Support & montants `ReSpeaker` (`PA12-CF`)** | `20.17 g` | **`20.17 g`** | `17.55 + 2x 1.31 g` |
| **Anneau 4 cheminées `TPU 95A`** | `18.32 g` | **`18.32 g`** | Affleurant `Z_max = 210.08 mm` |
| **Coques H2 2 parties `PA12-CF` (`2.8 mm`)** | `254.61 g` | **`254.61 g`** | `Avant` `139.34` + `Arriere` `115.27` |
| **Visière Cyclope `PA12-CF`** | `76.09 g` | **`76.09 g`** | Nez pincé + congés + évents |
| **Capteurs (`OAK-D Pro` + `ReSpeaker 1-up`)** | `141.00 g` | **`141.00 g`** | `91.00 + 50.00 g` (hors HP `5 W` ~`20 g` et visserie M2/M3/M4 ~`25-35 g`) |
| **TOTAL `Tete_Cou_Master v2` (avec plaque cou)** | **`1 454.17 g`** | **`604.28 g`** | Somme vérifiée JSON (`CoM = (22.47 ; -0.08 ; 88.86) mm`) |
| **TOTAL NET AJOUTÉ AU ROBOT (hors plaque cou)** | **`1 353.85 g` (`1.35 kg`)** | **`604.28 g` (`0.60 kg`)** | **Comparatif V1 : mobile Pitch `~1 030 g -> 604 g` (`-41.3 %` !)** |

> **Piste d'allègement ultérieure (optionnelle pour passer `< 550 g` `P2.2`)** : amincir la coque H2 2 parties de `2.8 mm` à `2.0 mm` et évider davantage l'arrière de la visière Cyclope permet de gagner **`~85 à 105 g`** supplémentaires sans perte structurelle (le squelette `7075-T6` reprenant 100 % des efforts).

---

## 7. Nomenclature Locale (BOM V2), Quincaillerie et Solénoïdes

| Catégorie | Désignation | Qté | Spécification / Remarque |
| :--- | :--- | :---: | :--- |
| **Actionneurs** | `RobStride EL05 / RS-05` | `2` | `7.75:1`, `228.46 g/u`, acquis |
| **Roulements** | `6804-2RS` (`20 x 32 x 7 mm`) | `4` | `2x` double palier Yaw (entraxe `14 mm`) + `2x` Pitch |
| **Capteurs** | `Luxonis OAK-D Pro AF` | `1` | `91 g`, montage VESA `75 mm` `2x M4` |
| **Audio** | `Seeed ReSpeaker XVF3800` (`1-up` seul) | `1` | PCB `Ø 100 mm`, capot `Ø 106 x 13 mm`, `50 g`, `3x M2` |
| **Audio (TTS)** | `HP CQRobot 5W 8 Ohm` (JST `1.25 mm`) | `1` | `~20 g`, à isoler mécaniquement en zone basse |
| **Usinage CNC** | Alu `7075-T6` (`14` pièces incluant plaque cou) | `1 lot` | `415.05 g` total (`314.73 g` hors plaque cou) |
| **Impression 3D** | `PA12-CF` (`Coque Avant/Arriere`, `Visiere`, `Support`, `2x Montant`) | `6 pcs` | `350.87 g` @ `0.560 g/cm3` (Qidi Plus 4) |
| **Impression 3D** | `TPU 95A` (`Anneau_TPU95A_4Cheminees_Affleurantes`) | `1 pc` | `18.32 g` @ `1.200 g/cm3` |
| **Visserie (est.)** | `M2`, `M3`, `M4` inox / acier `12.9` + inserts laiton `M3` | `1 lot` | `~25-35 g` (à ajouter au devis de masse final après choix des longueurs) |
| **Parking brake** | `2x LEX-SOLEN-04` (`45 g/u`, `0.39 N`) | `0` | **Écarté / gelé** pour la locomotion (remplacé par contrôle `MIT` + butée `EPDM` basse) |

---

## 8. Traçabilité CAO, Captures Visuelles et Recommandations Atelier

- **Fichier maître PhysCAD** : `~/Documents/PhysCAD/D-Bot/Tete_Cou/Tete_Cou_Master.physcad` (`10.58 MiB`, `v2`, `PhysCAD 0.9.48`).
- **Bibliothèque capteurs** : `~/Documents/PhysCAD/D-Bot/_Bibliotheque_Capteurs/` (`OAK_D_Pro_Simple.physcad`, `ReSpeaker_XVF3800_Simple.physcad`).
- **Archive souveraine FreeCAD `26.3`** : `Exports_CAO_DBot_PhysCAD/02_Tete_et_Cou/DBot_Tete_et_Cou_Souverain.FCStd` (`2.55 Mo`, `28` composants uniques / `29` `App::Link`, `0` lien cassé, écart BBox `0.00 mm`).
- **Sauvegardes vérifiées (`11_snapshot_physcad.py --sub tete`)** :
  - Snapshot `restic` : **`6ae68ed8`** (`data_added = 7.95 MiB`, `29` fichiers).
  - Archive ZIP jalon : **`2026-12-27_2306_tete_v2_physcad-0.9.48.zip`** (`17.31 MiB`, SHA-256 `4025ac6b94cb`).
- **Captures visuelles complètes (`10` PNG)** : `Exports_CAO_DBot_PhysCAD/02_Tete_et_Cou/Visual_Snapshots/Vues_Ensemble/` (`01_vue_face.png` .. `10_vue_interne_profil.png`).
- **Action d'interface ouverte avec le Torse** : reporter la lumière oblongue `9.0 x 27.0 mm` de `Plaque_de_Cou_Interface_Ref` dans `Torse_Full_All_Master.physcad` avant usinage CNC final.
