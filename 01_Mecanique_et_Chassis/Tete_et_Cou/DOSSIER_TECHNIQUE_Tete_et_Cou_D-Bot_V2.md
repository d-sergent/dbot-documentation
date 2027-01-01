---
type: dossier_technique
title: Dossier Technique de Référence — Tête et Cou D-Bot V2 (Unitree H2 1.08x / PhysCAD)
subsystem: Tete_et_Cou
status: active
superseded_by: ""
cad_source: Tete_Cou_Master (PhysCAD)
cad_version: v2
updated: 2026-12-30
depends_on:
  - ./SYNTHESE_METROLOGIQUE_Tete_et_Cou.md
  - ./STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md
  - ../Torse_et_Bassin/DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md
  - ../../04_Perception_et_Sensors/FINAL_Architecture_Audio.md
---

# Dossier Technique de Référence : Tête et Cou D-Bot V2 (`Tete_Cou_Master v2` / PhysCAD `0.9.52`)

> **Statut** : **Référence active unique (Niveau 1)** — remplace intégralement l'ancienne architecture V1 Fusion 360 / casque Mandalorian (`FINAL_CONSOLIDE_Tete_et_Cou.md`, `AUDIT_ETUDE_Tete_et_Cou.md`, `FINAL_URDF_Cou.md`, passés en `status: obsolete`).  
> **Source de vérité CAO** : `Tete_Cou_Master v2 (PhysCAD 0.9.52)` (`~/Documents/PhysCAD/D-Bot/Tete_Cou/Tete_Cou_Master.physcad`, **`dirty: false`, `894` features, `171` corps actifs, `0` erreur active**, `10` features historiques volontairement `suppressed`).  
> **Dernier backup souverain vérifié (`2026-12-30`, `--verify OK`)** : **`restic 28f47a6c`** (`31.97 MiB` ajoutés, `53` fichiers) & **`2026-12-30_1835_tete_v2-final_physcad-0.9.52.zip`** (`61.35 MiB`, `50` fichiers, `sha256=4613085e14c2`). *(Chemins complets & politique de rétention : [Section 5.2 du Guide PhysCAD](../../Annexes/Outils_de_Travail/PhysCAD/GUIDE_COMPLET_PhysCAD_Installation_MCP_et_Evaluation_D-Bot.md#52-versioning--sauvegarde-souveraine-restic--jalons-zip--physcadapp).)*  
> **Exports souverains & audit métrologique** : `Exports_CAO_DBot_PhysCAD/02_Tete_et_Cou/` (`AUDIT_METROLOGIQUE_Tete_et_Cou.json` et `SYNTHESE_METROLOGIQUE_Tete_et_Cou.md` régénérés le `2026-12-30` depuis la v2 finale PhysCAD `0.9.52` ; `DBot_Tete_et_Cou_Souverain.FCStd` `2.55 Mo` à rafraîchir si besoin).

---

## 📑 Sommaire

- [**1. Architecture Globale V2 et Choix Morphologique**](#1-architecture-globale-v2-et-choix-morphologique)
- [**2. Chaîne Cinématique 2-DOF (Yaw -> Pitch), Moteurs EL05 / RS-05 et Spécification URDF V2**](#2-chaîne-cinématique-2-dof-yaw---pitch-moteurs-el05--rs-05-et-spécification-urdf-v2)
  - [2.1 Spécifications Actionneurs EL05 / RS-05 et Protocole MIT](#21-spécifications-actionneurs-el05--rs-05-et-protocole-mit)
  - [2.2 Convention Axes URDF (REP 103) et Table des Liens / Joints V2](#22-convention-axes-urdf-rep-103-et-table-des-liens--joints-v2)
  - [2.3 Orientation 180 deg des Moteurs, Palier Yaw et Cou Rotatif](#23-orientation-180-deg-des-moteurs-palier-yaw-et-cou-rotatif)
- [**3. Squelette Interne 100 % Aluminium 7075-T6 (P2.4 et P4.3)**](#3-squelette-interne-100--aluminium-7075-t6-p24-et-p43)
- [**4. Coque Crânienne H2 Démontable en 2 Parties (PA12-CF), Lèvre Aimantée et Caches d'Oreilles**](#4-coque-crânienne-h2-démontable-en-2-parties-pa12-cf-lèvre-aimantée-et-caches-doreilles)
  - [4.1 Coque Avant Monobloc et Coque Arrière (Plan de Coupe X = 24.0 mm)](#41-coque-avant-monobloc-et-coque-arrière-plan-de-coupe-x--240-mm)
  - [4.2 Visière Cyclope Organique et Caches d'Oreilles Aimantés](#42-visière-cyclope-organique-et-caches-doreilles-aimantés)
- [**5. Intégration Capteurs (OAK-D Pro Affleurant et ReSpeaker XVF3800 Proposition 1)**](#5-intégration-capteurs-oak-d-pro-affleurant-et-respeaker-xvf3800-proposition-1)
  - [5.1 Caméra Stéréo OAK-D Pro AF (Affleurante et Cornières Externes)](#51-caméra-stéréo-oak-d-pro-af-affleurante-et-cornières-externes)
  - [5.2 Module Audio ReSpeaker XVF3800 PCB Nu, Support Trapèze et 4 Cheminées TPU 95A](#52-module-audio-respeaker-xvf3800-pcb-nu-support-trapèze-et-4-cheminées-tpu-95a)
- [**6. Bilan de Masse Consolidé en Direct (Comparatif V2 Réf. vs Final)**](#6-bilan-de-masse-consolidé-en-direct-comparatif-v2-réf-vs-final)
- [**7. BOM Complète V2 : Visserie, Goupilles, Inserts Ruthex, Aimants et Consommables**](#7-bom-complète-v2--visserie-goupilles-inserts-ruthex-aimants-et-consommables)
  - [7.1 Composants Majeurs, Usinage CNC et Impression 3D](#71-composants-majeurs-usinage-cnc-et-impression-3d)
  - [7.2 Liste Exhaustive de la Visserie (85 Vis / 13 Dimensions)](#72-liste-exhaustive-de-la-visserie-85-vis--13-dimensions)
  - [7.3 Goupilles Rectifiées ISO 8734 (8 pcs)](#73-goupilles-rectifiées-iso-8734-8-pcs)
  - [7.4 Inserts Filetés Thermofixés Ruthex (7 pcs)](#74-inserts-filetés-thermofixés-ruthex-7-pcs)
  - [7.5 Aimants Néodyme (18 pcs) et Consommables d'Intégration](#75-aimants-néodyme-18-pcs-et-consommables-dintégration)
- [**8. Notice d'Usinage CNC 2.5D (Alu 7075-T6) et d'Impression 3D (PA12-CF / TPU 95A)**](#8-notice-dusinage-cnc-25d-alu-7075-t6-et-dimpression-3d-pa12-cf--tpu-95a)
  - [8.1 Gamme CNC 2.5D Aluminium 7075-T6 (21 Pièces)](#81-gamme-cnc-25d-aluminium-7075-t6-21-pièces)
  - [8.2 Gamme Impression 3D Qidi Plus 4 (PA12-CF et TPU 95A)](#82-gamme-impression-3d-qidi-plus-4-pa12-cf-et-tpu-95a)
- [**9. Notice de Montage et Démontage Complet**](#9-notice-de-montage-et-démontage-complet)
  - [9.1 Séquence de Montage Complète (Phases 1 à 6)](#91-séquence-de-montage-complète-phases-1-à-6)
  - [9.2 Procédures de Démontage Rapide et Maintenance](#92-procédures-de-démontage-rapide-et-maintenance)
- [**10. Traçabilité CAO, Sauvegardes et Actions Ouvertes**](#10-traçabilité-cao-sauvegardes-et-actions-ouvertes)

---

## 1. Architecture Globale V2 et Choix Morphologique

La refonte **Tête et Cou V2** répond aux objectifs fixés par l'étude [STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md](./STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md) (Vague 2 : `P2.2`, `P2.3`, `P2.4`, `P4.3`) et intègre l'ensemble des optimisations d'usinage CNC 2.5D, d'acoustique (Proposition 1), de démontabilité et de réduction de masse validées au `2026-12-30` :

- **Gabarit morphologique retenu : Unitree H2 à l'échelle `1.08x`** (largeur du visage `151.25 mm` hors visière, `161.00 mm` avec caches d'oreilles `|Y| = 80.50 mm`, hauteur `223.95 mm`, proportionnée au buste `Torse_Full_All_Master v58`).
- **Squelette 100 % Aluminium `7075-T6` usinable CNC 2.5D** : toutes les pièces porteuses (`Chape_Yaw` décomposée en `3` pièces boulonnées/goupillées, `Pont_Traverse_7075` en U inversé monobloc, `Corniere_OAKD_G/D_7075` externes, `Flanc_Pitch_G/D_7075` allégés en treillis Warren `R = 2.0 mm`) sont strictement indépendantes des peaux FDM `PA12-CF`.
- **Architecture acoustique Proposition 1** : `ReSpeaker XVF3800` monté en **PCB nu** pivoté `-90 deg` et rehaussé `+7.50 mm`, porté par un support trapèze `A-frame` découplé par `3` silentblocs + `3` rondelles `TPU 95A`, surmonté d'une couronne `TPU 95A` à `4` cheminées courtes (`OD Ø 13.90 mm`, conduit `Ø 4.50 mm`, logement mousse `Ø 8.0 x 2.5 mm`).
- **Conception modulaire dédiée dans PhysCAD** : 2e fichier maître officiel du robot (`Tete_Cou_Master.physcad`), séparé de `Torse_Full_All_Master.physcad` pour garantir des rebuilds rapides (`< 2 s`) et une isolation propre des sous-ensembles.

![Vue de face Tête et Cou V2 (H2 1.08x, visière Cyclope et OAK-D Pro affleurant)](./media/tete_v2_face.png)

---

## 2. Chaîne Cinématique 2-DOF (Yaw -> Pitch), Moteurs EL05 / RS-05 et Spécification URDF V2

### 2.1 Spécifications Actionneurs EL05 / RS-05 et Protocole MIT

Le cou conserve l'architecture série **2-DOF (`Yaw -> Pitch`)** pilotée par deux moteurs **RobStride `EL05` / `RS-05`** liés depuis `_Bibliotheque_Moteurs_RobStride/EL05_RobStride_Simple.physcad` *(proxy analytique `85.0 Ko`, masse calibrée **`228.46 g`**)*.

| Paramètre Constructeur (`RS05User Manual260713.pdf`) | Valeur Certifiée | Remarque Ingénierie |
| :--- | :---: | :--- |
| **Rapport de réduction interne (train planétaire)** | **`7.75:1`** | Corrige l'erreur historique V1 (`1:1` / `10:1` obsolètes) |
| **Masse calibrée STEP OEM (`EL05_RobStride`)** | **`228.46 g`** / unité | `2x EL05 = 456.92 g` (moteurs Yaw + Pitch) |
| **Couple nominal / crête** | **`1.6 N.m` / `5.5 N.m`** | Limite opérationnelle logicielle bridée à `5.5 N.m` |
| **Facteurs d'échelle CAN MIT (16-bit)** | **`17.0 N.m` / `33.0 rad/s`** | À utiliser obligatoirement dans `Code/dbot/motors/neck.py` |
| **Vitesse opérationnelle recommandée** | **`<= 3.14 rad/s`** | Protection mécanique et optique |
| **Alimentation bus** | **`48 V DC`** | Sortie XT30 + CAN déportée (zéro arbre creux traversant) |

### 2.2 Convention Axes URDF (REP 103) et Table des Liens / Joints V2

Dans `Tete_Cou_Master.physcad`, le repère CAO est **natif REP 103** : **`+X` vers l'avant (regard)**, **`+Y` vers la gauche**, **`+Z` vers le haut**.

| Joint URDF | Type | Axe (xyz) | Position Locale (mm) | Limites Logicielles / Remarques | Liens Parent -> Enfant |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `neck_yaw_joint` | `revolute` | `0 0 1` (`+Z`) | `(0.0, 0.0, 0.0)` | **`+/- 1.134 rad` (`+/- 65 deg`)**, passage câbles lumière `>= 8.0 mm` bord | `torso_link` (`Plaque_de_Cou_7075_Ref`) -> `neck_yaw_link` |
| `neck_pitch_joint` | `revolute` | `0 1 0` (`+Y`) | **`(30.0, 0.0, 130.0)`** | **`[-0.436, +0.506] rad` (`[-25, +29] deg` méca = `[-13, +41] deg` optiques)** | `neck_yaw_link` (`Chape_Yaw_3pcs`) -> `neck_pitch_link` |
| `oak_d_pro_optical_joint` | `fixed` | — | **`(122.3, 0.0, 135.75)`**, **`pitch +12.0 deg` bas** | `+41 deg` bas / `-13 deg` haut (sol visible dès `~0.54 m` à `H = 1.566 m`) | `neck_pitch_link` -> `oak_d_pro_link` |
| `respeaker_array_joint` | `fixed` | — | **`(24.0, 0.0, 218.65)`**, **`yaw -90.0 deg`** | **Offset logiciel DoA ROS 2 : `+90.0 deg`** (compense la rotation mécanique `-90 deg` orientant le port USB-C vers `-X`) | `neck_pitch_link` -> `respeaker_link` |

### 2.3 Orientation 180 deg des Moteurs, Palier Yaw et Cou Rotatif

- **Double rotation `180 deg`** : `EL05_Yaw` (`Z = 0..47 mm`, face stator supérieure `Z = 44.00 mm`) et `EL05_Pitch` (axe `(30.0, 0.0, 130.0)`) ont leurs connecteurs **XT30 + CAN orientés vers `-X` (arrière)** dans l'axe de la lumière de câbles.
- **Plaque de cou liée (`Plaque_de_Cou_7075_Ref`, `f921`, `85.50 g`)** : source unique depuis `Torse_Full_All_Master` (`f61`, `4x FHC M5` fraisurés `90 deg` `Ø 10.0 mm`, `4x FHC M4` fraisurés `90 deg` `Ø 8.0 mm` affleurants `0.00 mm` sous `Cou_Rotatif_Yaw_PA12CF`, lumière courbe arrière `R_in = 28.50 / R_out = 44.00 mm`, chanfrein `2.34 mm x 45 deg`).
- **Palier Yaw Option 1 sans entretoises** : `Carter_Fixe_Yaw_7075` (`f336`, `35.16 g`, cloche lisse `Ø 48.0 -> Ø 35.6 mm`, `8x CHC M3x10` sur `PCD Ø 41.50 mm`), `2x 6804-2RS` à entraxe doublé `28.0 mm` (`Z = 61.5..68.5` et `89.5..96.5 mm`), `2x` entretoises appairées `L = 21.00 mm` (`f1214` / `f1216`) et `Hub_Yaw_Double6804_7075` (`f353`, `41.75 g`, `3x Ø 4.05 H7` tétons `RS-05` + `6x CHC M4x8` + Option 1A `1x FHC M5x18` + `2x` goupilles `Ø 3x14 mm`).
- **Chape Yaw modulaire 3 pièces CNC 2.5D** : l'ancienne chape monobloc `f368` (non usinable en une prise) est remplacée par `Semelle_Chape_Yaw_7075` (`f1653.0`, `80.43 g`) + `Joue_Pitch_G_7075` (`f1654.0`, `26.18 g`) + `Joue_Pitch_D_7075` (`f1655.0`, `40.11 g`), assemblées par feuillure/rainure `1.0 mm`, **`6x FHC M3x12`** affleurantes par-dessous et **`4x` goupilles `Ø 3x10 mm`**.
- **Cou rotatif hyperboloïde C2 (`Cou_Rotatif_Yaw_PA12CF`, `f1987`, `50.61 g`)** : surface loftée continue (`90.377 cm3`, `Z = -3.35..159.67 mm`, collerette `Ø 107.6 mm`, tunnel câbles interne libre, dôme occipital invariant en Pitch `0` fuite nuque à `+29 deg`). **Mise à jour du `2026-12-30`** : les `2` fixations avant (`Vis_CHC_M3x12_Cou_Rotatif_1/2`, `f1318`/`f1320`) ont été déplacées de `(20.0, +/- 18.0)` (cachées sous le moteur `EL05_Pitch`) vers **`(1.50, +/- 29.50)`**, directement devant les pieds de `Joue_Pitch_G/D` (`X = +8.00`), avec un couloir vertical `R = 3.5 mm` entièrement libre pour clé Allen, `100 %` de matière pleine dans la bride (`Z = 91.0..96.5 mm`, paroi radiale `>= 2.0 mm`) et `0.0000 mm3` de collision coques sur `[-25, +29] deg`.

![Vue isométrique interne du squelette 100 % Aluminium 7075-T6 et capteurs](./media/tete_v2_squelette_interne.png)

---

## 3. Squelette Interne 100 % Aluminium 7075-T6 (P2.4 et P4.3)

Valeurs mesurées en direct dans `Tete_Cou_Master.physcad` (`density = 2.81 g/cm3` pour `aluminum-7075`, `18.00 g` calibré par roulement `6804-2RS`) :

| Composant (ID PhysCAD) | Sous-ensemble | Masse (`g`) | Encombrement `X x Y x Z` (`mm`) | Rôle & Évolutions Clés |
| :--- | :--- | :---: | :---: | :--- |
| **`Plaque_de_Cou_7075_Ref`** (`f921`, liée) | `_Bibliotheque_Interfaces/` | **`85.50`** | `100.0 x 100.0 x 4.7` | Interface unique Torse (`4x FHC M5`, `4x FHC M4`, `4x M3` à `37°`, lumière courbe) — *déjà comptée dans le Torse* |
| **`Carter_Fixe_Yaw_7075`** (`f336`) | `c334` (Fixe Yaw) | **`35.16`** | `48.0 x 48.0 x 52.5` | Cloche Option 1 (`Ø 48.0 -> Ø 35.6`), `8x CHC M3x10` sur `EL05_Yaw` |
| **`Hub_Yaw_Double6804_7075`** (`f353`) | `c366` (Mobile Yaw) | **`41.75`** | `30.0 x 30.0 x 52.5` | Moyeu rotor `EL05_Yaw`, `3x Ø 4.05 H7`, tête pleine `M5` + `2x Ø 3 H7` |
| **`Entretoise_Ext_Roulements_Yaw_7075`** (`f1214`) | `c334` (Fixe Yaw) | **`10.53`** | `31.8 x 31.8 x 21.0` | Entretoise bagues ext. `6804-2RS` (`Z = 68.5..89.5 mm`) |
| **`Entretoise_Int_Roulements_Yaw_7075`** (`f1216`) | `c366` (Mobile Yaw) | **`7.97`** | `24.0 x 24.0 x 21.0` | Entretoise bagues int. `6804-2RS` (`Z = 68.5..89.5 mm`) |
| **`Semelle_Chape_Yaw_7075`** (`f1653.0`) | `c366` (Mobile Yaw) | **`80.43`** | `76.5 x 71.0 x 6.0` | Plaque de base CNC 2.5D (`Z = 97..103`), feuillure `+Y` / rainure `-Y` `1.0 mm`, **`6x` fraisures `FHC M3x12`**, `4x Ø 3 H7`, **`4x Ø 3.4` cou dont `2` avant en `(1.50, +/- 29.50)`** |
| **`Joue_Pitch_G_7075`** (`f1654.0`) | `c366` (Mobile Yaw) | **`26.18`** | `44.0 x 8.0 x 50.0` | Flasque gauche ép. `8.0 mm`, logement `6804-2RS`, `3x` taraudages `M3` + `2x Ø 3 H7` |
| **`Joue_Pitch_D_7075`** (`f1655.0`) | `c366` (Mobile Yaw) | **`40.11`** | `44.0 x 13.0 x 50.0` | Flasque droit, pied élargi **`10.0 mm`** (`Y = -33.5..-23.5, Z = 102..110.5`), `3x` taraudages `M3` + `2x Ø 3 H7` |
| **`Roulements 6804-2RS`** (`x4`) | `c334` (`x2`) + `c366` (`x2`) | **`72.00`** | `32.0 x 32.0 x 7.0` | `2x` double palier Yaw (entraxe `28.0 mm`) + `2x` Pitch |
| **`Arbre_Pitch_G_7075`** (`f389`) | `c396` (Mobile Pitch) | **`17.03`** | `28.0 x 15.5 x 28.0` | Arbre entraîneur `+Y` (`1x CHC M5x10`, `2x Ø 3 H7`, `4x M4`) |
| **`Bride_Rotor_Pitch_G_7075`** (`f1227`) | `c396` (Mobile Pitch) | **`9.56`** | `33.0 x 5.0 x 33.0` | Bride rotor `EL05_Pitch` (`6x FHC M4x8`, `3x Ø 4.05 H7`) |
| **`Hub_Pitch_D_7075`** (`f393`) | `c396` (Mobile Pitch) | **`11.70`** | `28.0 x 12.0 x 28.0` | Moyeu suiveur `-Y` (`4x` taraudages `M4`) |
| **`Platine_OAKD_VESA_7075`** (`f398`) | `c396` (Mobile Pitch) | **`16.01`** | `9.5 x 91.0 x 26.7` | Platine caméra inclinée `+12.0 deg` (`2x M4` VESA `75 mm`) |
| **`Flanc_Pitch_G/D_7075`** (`f406`/`f415`) | `c396` (Mobile Pitch) | **`33.25`** (`2x 16.62`) | `79.8 x 4.0 x 36.5` | Biseau raccourci `-4.0 mm` (`12 deg`), **évidement treillis Warren (`R = 2.0 mm`, membrures `4.5 mm`, nervure `3.5 mm`)**, poutre haute **`9.5 mm`** (`1x FHC M3x8` à `(55.0, 145.75)`) |
| **`Pont_Traverse_7075`** (`f1843`) | `c396` (Mobile Pitch) | **`14.92`** | `12.0 x 91.0 x 13.5` | **U inversé monobloc CNC 2.5D** (`X = [49.0, 61.0]`, rapproché de **`13 mm`** vers le moteur), appui plat `Z = 150.5`, `2x` taraudages latéraux `M3` + `2x` verticaux `M3` |
| **`Corniere_OAKD_G/D_7075`** (`f1727`/`f1737`) | `c396` (Mobile Pitch) | **`11.54`** (`2x 5.77`) | `15.6 x 18.0 x 25.8` | **Cornières externes `4.0 mm`** passant devant les flancs (`|Y| = 45.5..49.5`), fraisures `90 deg` extérieures `FHC M3x8`, dégagement VESA `Ø 8.4 mm`, arête supérieure arasée |
| **`Entretoise_Patte_Coque_G/D_7075`** (`f622`/`f630`) | `c396` (Mobile Pitch) | **`15.20`** (`2x 7.60`) | `9.0 x 15.0 x 25.0` | Blocs latéraux CNC (`2x CHC M3x12` lamés + `2x` taraudages `M3`) |
| **`Plaque_Fixation_Coque_G/D_7075`** (`f1259`/`f1267`) | `c396` (Mobile Pitch) | **`24.52`** (`2x 12.26`) | `45.5 x 4.0 x 25.0` | Tôles plates `4.0 mm` bord à bord (`|Y| = 60.5..64.5`), `2x FHC M3x10` + `4x` taraudages `M3` coques |

---

## 4. Coque Crânienne H2 Démontable en 2 Parties (PA12-CF), Lèvre Aimantée et Caches d'Oreilles

### 4.1 Coque Avant Monobloc et Coque Arrière (Plan de Coupe `X = 24.0 mm`)

Densité FDM calibrée `PA12-CF = 0.560 g/cm3` (Qidi Plus 4, les `2` coques tiennent sans découpe additionnelle dans `305 x 305 x 280 mm`) :

| Pièce (ID PhysCAD) | Fichier STL Actif | Volume (`cm3`) | Masse (`g`) | Caractéristiques Clés |
| :--- | :--- | :---: | :---: | :--- |
| **`Coque_Avant_Monobloc_Visiere_A4_PA12CF`** (`f1751`) | `Coque_Avant_Monobloc_Visiere_A4_PA12CF.stl` | `234.60` | **`131.38`** | Monobloc avant + visière `12.0 deg` ; **oreille `+Y` symétrisée** (`0.03 %` XOR vs `-Y`) ; déflecteur bas-arrière et arche menton lissés ; **dégagement interne `+0.60 mm`** autour des `2` cornières OAK-D ; bossages d'appui plans `|Y| = 64.50 mm` ; `2` poches aimants oreilles + **`5` poches aimants joint haut (`S-03-01-N`)** |
| **`Coque_Arriere_H2_PA12CF`** (`f1632`) | `Coque_Arriere_H2_A4_Fixation_PA12CF.stl` | `97.08` | **`54.37`** | Fente circulaire historique intégralement comblée ; **lèvre interne d'alignement 3 segments (`1.80 mm`, `X = 23.95..28.00 mm`, jeu FDM `0.25 mm`, chanfrein `0.50 mm`, encoches `7.20 mm`)** ; bossages d'appui plans `|Y| = 64.50 mm` ; `2` poches aimants oreilles + **`5` poches aimants joint haut (`S-03-01-N`)** |

### 4.2 Visière Cyclope Organique et Caches d'Oreilles Aimantés

- **Façade `OAK-D Pro` inclinée `12.0 deg`** : coplanaire avec la caméra (`0.0000 deg`), **sans vitre frontale** (compatibilité IR/stéréo), pont nasal pincé masquant la fiche USB-C coudée.
- **`Cache_Oreille_G_PA12CF` (`f1583`) & `Cache_Oreille_D_PA12CF` (`f1588`)** : **`2 x 4.14 g = 8.27 g`**, disques `Ø 56.0 mm` (`|Y| = 76.10..80.50 mm`), jupe de centrage `360 deg` (jeu radial FDM `+0.20 mm`), `2` bossages aimantés `Ø 5.40 mm` par côté (entrefer axial `0.10 mm`, effort `~3.0-3.6 N`/oreille). Ils masquent intégralement les **`8x CHC M3x10`** de fixation des `2` coques tout en s'enlevant sans outil.
- **Joint haut aimanté** : **`5` paires `S-03-01-N` (`10` aimants)** réparties le long de l'arche supérieure (`TempeG`, `ArcheG`, `Sommet`, `ArcheD`, `TempeD`, entrefer axial `0.10 mm`), empêchant tout bâillement entre `Coque_Avant` et `Coque_Arriere`.

![Vue isométrique Tête et Cou V2 avec coque arrière semi-transparente et cheminées TPU bleues](./media/tete_v2_iso.png)

---

## 5. Intégration Capteurs (OAK-D Pro Affleurant et ReSpeaker XVF3800 Proposition 1)

### 5.1 Caméra Stéréo OAK-D Pro AF (Affleurante et Cornières Externes)

- Modèle lié : `_Bibliotheque_Capteurs/OAK_D_Pro_Simple.physcad` (masse datasheet **`91.00 g`**).
- Position certifiée : `X = 96.8..125.4 mm`, `Y = -48.5..+48.5 mm`, `Z = 121.3..154.9 mm`, inclinée `+12.0 deg` vers le bas.
- **Fixation 100 % rigide (`P4.3`)** : vissée par `2x CHC M4x10` VESA `75 mm` sur `Platine_OAKD_VESA_7075`, liée aux flancs biseautés `Flanc_Pitch_G/D_7075` par les **`2` cornières externes `Corniere_OAKD_G/D_7075` (`4.0 mm` Alu `7075-T6`)** et **`8x FHC M3x8`** affleurantes (`4` sur platine + `4` extérieures sur flancs). Fenêtre centrale ouverte pour le refroidissement arrière.

### 5.2 Module Audio ReSpeaker XVF3800 PCB Nu, Support Trapèze et 4 Cheminées TPU 95A

L'architecture **Proposition 1** élimine la résonance quart d'onde (`3.57 kHz`) des anciennes cheminées longues (`f655`, `18.32 g`) et supprime le boîtier plastique encombrant (`f436`, `Ø 106 mm`) :

- **PCB nu `f454` (`Ø 100.0 x 1.10 mm`) + CMS inférieurs (`f462..f471`)** :
  - **Rehaussé de `dz = +7.50 mm`** (`Z = [218.10, 219.20 mm]`) et **pivoté de `-90 deg`** autour de `(24.0, 0.0)`.
  - Le port USB-C `f464` pointe droit vers l'arrière **`-X = -29.00 mm`** (`10.4 à 15.6 mm` de jeu jusqu'à la coque arrière pour un câble coudé `90 deg` profil plat descendant vers le cou).
  - Les `4` ports acoustiques MEMS (`Ø 2.00 mm`) restent à **`(+57.00, +/- 33.00)`** et **`(-9.00, +/- 33.00)`**. Les `3` perçages `M2` (`Ø 2.20 mm`) deviennent symétriques : **`(58.00, 0.00)`**, **`(-0.50, +21.35)`**, **`(-0.50, -21.35)`**.
  - **Isolement périphérique voulu** : jeu radial libre de **`2.60 mm`** (latéral `+Y` au droit de la lèvre) à **`13.46 mm`** (avant/arrière) entre le bord du PCB et les coques — zéro pont vibratoire, ventilation préservée.
  - **Implication logicielle ROS 2** : appliquer un **offset d'azimut DoA de `+90.0 deg`** pour compenser la rotation mécanique de `-90 deg`.
- **Support trapèze / A-frame `Pont_Support_ReSpeaker_PA12CF` (`f1859`, `9.31 g`)** :
  - Boulonné par **`2x CHC M3x10`** accessibles verticalement sur `Pont_Traverse_7075` (`X = 55.00, Y = +/- 12.00`).
  - `2` piliers avant droits (compression pure) + `2` jambes de force diagonales arrière inclinées à **`~39.9 deg`** (`X = 49.3..56.1` à `Z = 160.5` -> `X = 16.2..23.1` à `Z = 200.0`) réduisant le porte-à-faux arrière de **`68.5 mm` à `16.5 mm` (`-76 %`)**.
  - `3` colonnettes verticales `OD Ø 7.6 mm` accueillant **`3x` inserts thermofixés `Ruthex RX-M2x4.0`** (`Ø 3.20 x 6.0 mm`). La colonnette avant `(58.00, 0.00)` est raccourcie à `Z = 214.3 mm` pour dégager la zone `f462` (`Z = 216.8 mm`) — *vérifier au montage physique le débouché libre du trou M2 avant sur la carte réelle*.
  - Découplage vibratoire par **`3x Silentbloc_TPU_ReSpeaker`** (`OD 7.6 / ID 2.4 x 2.5 mm`, `f1805/07/09`, `0.37 g` total) sous le PCB + **`3x Rondelle_TPU_ReSpeaker`** (`OD 6.0 / ID 2.2 x 1.0 mm`, `f1811/13/15`, `0.09 g` total) au-dessus du PCB, serrés par **`3x CHC M2x10`**.
- **Couronne acoustique courte `Couronne_Acoustique_TPU_4Cheminees` (`f1979`, `8.78 g` @ `1.200 g/cm3`)** :
  - STL mono-coque étanche (`Couronne_Acoustique_TPU_4Cheminees.stl`, `splits = 1`, **`0.000000 mm3`** de collision contre coques, PCB et vis M2).
  - `4` cheminées conformes au dôme extérieur : **`OD Ø 13.90 mm`** (jeu radial `0.05 mm` dans les perçages coque `Ø 14.00 mm`, profondeur d'engagement peau **`2.61 à 3.11 mm`**, moyenne `2.85 mm`), en appui direct sur la face plane du PCB (`Z = 219.20 mm`).
  - **Conduit acoustique `Ø 4.50 mm`** (`L = 11.03 à 11.72 mm`) -> résonance quart d'onde **`f_1 = 6.55 à 6.91 kHz`**, intégralement repoussée hors de la bande vocale (`300 Hz - 4 kHz`) et `2.5x` au-dessus de l'aliasing spatial (`2.6 kHz`).
  - **Logement mousse supérieur conforme `Ø 8.00 x 2.50 mm`** pour disque mousse acoustique réticulée **`30-45 PPI`** + évasement conique anti-diffraction `45 deg` (`Ø 8.0 -> Ø 9.6 mm`).
  - Liaison par cadre `TPU` en H (`2.0 x 5.0 mm` à `Z = [219.20, 221.20 mm]`) dégageant totalement les `3` vis `M2` et les `5` paires d'aimants du joint haut.
- **Haut-parleur TTS `5 W` (`CQRobot`)** : **déporté dans le haut du torse** (`Plastron_Ventral_Torse`) pour zéro couplage AEC / Barge-in optimal et `-20..25 g` sur l'axe Pitch.

---

## 6. Bilan de Masse Consolidé en Direct (Comparatif V2 Réf. vs Final)

Mesures extraites directement via `inspect_body` sur `Tete_Cou_Master.physcad` (`894` features, `dirty: false`) sauf masses OEM calibrées (`2x EL05 = 456.92 g`, `OAK-D Pro = 91.00 g`, `ReSpeaker = 50.00 g` conservateur / `~27 g` réaliste PCB nu sans boîtier plastique) :

| Sous-ensemble | Réf. V2 (`g`) | Final Live (`g`) | Écart (`g`) | Mobile Pitch |
| :--- | :---: | :---: | :---: | :---: |
| **`Plaque_de_Cou_7075_Ref`** (`f921`, déjà dans Torse) | `85.83` | `85.50` | `-0.33` | Non |
| **Tour fixe Yaw** (`c334`, 4 corps : carter, 2x 6804, ent. ext.) | `81.69` | `81.69` | `0.00` | Non |
| **Visserie fixe Yaw** (`c1277`, 16 corps) | `21.57` | `21.57` | `0.00` | Non |
| **Actionneur `EL05_Yaw`** (OEM calibré) | `228.46` | `228.46` | `0.00` | Non |
| **Chape Yaw U 3 pcs + `2x 6804` + Hub/Entretoise** (`c366`, 7 corps) | `230.76`* | `232.45` | `+1.69` | Non |
| **Visserie mobile Yaw** (`c1299` `26.25` + `10` vis/goup. chape `6.88`*) | `26.25` | `33.14` | `+6.88` | Non |
| **Cou rotatif Yaw + dôme** (`f1987`, `PA12-CF`) | `50.61` | `50.61` | `0.00` | Non |
| **Actionneur `EL05_Pitch`** (OEM calibré) | `228.46` | `228.46` | `0.00` | Non |
| **Structure mobile Pitch Alu `7075`** (périmètre V2, 10 pièces) | `117.38` | **`115.44`** | **`-1.95`** | **Oui** |
| **Support auditif `PA12-CF`** (`f1859` trapèze A-frame) | `20.17` | **`9.31`** | **`-10.86`** | **Oui** |
| **Couronne + `6` pièces découplage `TPU 95A`** (`f1979`, `f1805..f1815`) | `18.32` | **`9.24`** | **`-9.08`** | **Oui** |
| **Coques `Avant`/`Arrière` + `2x` caches oreilles (`PA12-CF`)** | `192.48` | `194.02` | `+1.54` | **Oui** |
| **Visserie / goupilles / `18` aimants mobile Pitch** (`68` corps) | `51.44` | `51.99` | `+0.55` | **Oui** |
| **Capteurs (`OAK-D Pro` + `ReSpeaker`)** | `141.00` | `141.00` (nu: `~118`) | `0.00` (`~-23`) | **Oui** |
| **Mobile Pitch — périmètre strict V2** (cible `< 550 g`) | **`540.79 g`** | **`520.99 g`** (nu: **`~498 g`**) | **`-19.80 g`** (`~-43 g`) | **OK (`+29 g` à `+52 g`)** |
| **Mobile Pitch — périmètre physique complet** (`+38.28 g` Arbre/Hub/Bride)* | `579.07 g` | `559.28 g` (nu: **`~536 g`**) | **`-19.79 g`** (`~-43 g`) | **OK en PCB nu (`+14 g`)** |
| **TOTAL NET AJOUTÉ AU ROBOT (hors plaque cou `85.50 g`)** | **`1 446.90 g`** | **`1 435.65 g`** (nu: **`~1 413 g`**) | **`-11.25 g`** (`~-34 g`) | **Sous contrôle** |

*\*Notes périmètre* : (1) `Arbre_Pitch_G` (`17.03 g`), `Hub_Pitch_D` (`11.70 g`) et `Bride_Rotor_Pitch_G` (`9.56 g`) = `38.28 g` étaient comptés dans la ligne Chape/Roulements du bilan V2 initial ; physiquement ils tournent avec la tête Pitch et restent sous `550 g` (`~536 g`) sans le boîtier plastique du ReSpeaker. (2) Les `10` vis/goupilles de la chape Yaw fixe (`6.88 g`) sont actuellement stockées dans `c1334` dans l'arbre CAO mais comptabilisées côté Yaw dans ce bilan.

---

## 7. BOM Complète V2 : Visserie, Goupilles, Inserts Ruthex, Aimants et Consommables

### 7.1 Composants Majeurs, Usinage CNC et Impression 3D

| Catégorie | Désignation | Qté | Masse / Spécification | Statut |
| :--- | :--- | :---: | :--- | :--- |
| **Actionneurs** | `RobStride EL05 / RS-05` | `2` | `7.75:1`, `228.46 g/u` | Acquis |
| **Roulements** | `6804-2RS` (`20 x 32 x 7 mm`) | `4` | `18.00 g/u` (`2x` Yaw + `2x` Pitch) | À vérifier / commander |
| **Vision** | `Luxonis OAK-D Pro` (`FF` recommandé) | `1` | `91.00 g`, VESA `75 mm` `2x M4` | Acquis |
| **Audio** | `Seeed ReSpeaker XVF3800` (monté **PCB nu**) | `1` | `Ø 100 x 1.1 mm`, `~27 g` nu (`50 g` boîtier) | Acquis |
| **Audio (TTS)** | `HP CQRobot 5W 8 Ohm` (JST `1.25 mm`) | `1` | **Déporté dans le haut du torse** | Acquis |
| **CNC Alu `7075-T6`** | Lot `21` pièces (dont `Plaque_de_Cou` liée `85.50 g`) | `1 lot` | `481.35 g` (`395.85 g` hors plaque cou) | À usiner (C500) |
| **Impression `PA12-CF`** | `Coque_Avant`, `Coque_Arriere`, `2x Cache_Oreille`, `Cou_Rotatif_Yaw`, `Pont_Support_ReSpeaker` | `6 pcs` | `253.94 g` @ `0.560 g/cm3` (Qidi Plus 4) | À imprimer |
| **Impression `TPU 95A`** | `Couronne_Acoustique_TPU_4Cheminees` + `3x` silentblocs + `3x` rondelles | `7 pcs` | `9.24 g` @ `1.200 g/cm3` (Qidi Plus 4) | À imprimer |

### 7.2 Liste Exhaustive de la Visserie (85 Vis / 13 Dimensions)

Inventaire complet extrait du modèle actif `Tete_Cou_Master.physcad` (`c1277` + `c1299` + `c1334`). Les colonnes « Stock » croisent avec la commande groupée **Bricovis** du `23/11/2026` :

| Type (Norme) | Dim. | Classe / Matière | Qté | Affectation Exacte (`c1277`/`c1299`/`c1334`) | Couple & Frein-filet | Statut Stock Bricovis |
| :--- | :---: | :--- | :---: | :--- | :--- | :--- |
| **CHC** (`DIN 912`) | **`M2 x 10`** | Inox `A2` | **`3`** | `ReSpeaker` PCB nu -> `3x` inserts `RX-M2x4.0` (`Pont_Support_ReSpeaker`) | `0.15-0.20 N.m` (léger, TPU) | **À commander** |
| **CHC** (`DIN 912`) | **`M3 x 10`** | Inox `A2` | **`22`** | `8x` `Carter_Yaw`->`EL05_Yaw` + `4x` `EL05_Pitch` stator + `8x` coques `Avant/Arrière` + `2x` `Pont_Support_ReSpeaker`->`Pont_Traverse` | `0.45-0.55 N.m` (`222` coques / `243` alu) | En stock (`x100`) |
| **CHC** (`DIN 912`) | **`M3 x 12`** | Inox `A2` | **`8`** | `4x` `Cou_Rotatif_Yaw`->`Semelle_Chape_Yaw` (`2` av. en `(1.50, +/- 29.50)`) + `4x` `Entretoise_Patte_Coque`->`Flanc_Pitch` | `0.50-0.70 N.m` (`222` inserts / `243` alu) | En stock (`x50`) |
| **CHC** (`DIN 912`) | **`M4 x 8`** | Acier `12.9` | **`6`** | `Hub_Yaw` -> rotor `EL05_Yaw` (`PCD Ø 24.0 mm`) | `2.0-2.5 N.m` (`Loctite 243`) | **À commander** |
| **CHC** (`DIN 912`) | **`M4 x 10`** | Inox `A2` / `12.9` | **`2`** | `Platine_OAKD_VESA` -> caméra `OAK-D Pro` (`VESA 75 mm`) | `1.0-1.2 N.m` (`Loctite 222`) | **À commander** |
| **CHC** (`DIN 912`) | **`M5 x 10`** | Acier `12.9` | **`1`** | `Arbre_Pitch_G` -> `Bride_Rotor_Pitch_G` (axe central) | `4.5-5.0 N.m` (`Loctite 243`) | **À commander** |
| **FHC** (`DIN 7991`) | **`M3 x 8`** | Inox `A4` | **`10`** | `4x` `Platine_OAKD`->`Corniere_OAKD` + `4x` `Corniere_OAKD`->`Flanc_Pitch` + `2x` `Pont_Traverse`->`Flanc_Pitch` | `0.70-0.90 N.m` (`Loctite 243`) | En stock (`x20`) |
| **FHC** (`DIN 7991`) | **`M3 x 10`** | Inox `A4` | **`8`** | `4x` `EL05_Yaw` bas -> `Plaque_de_Cou_7075` + `4x` `Plaque_Fixation_Coque`->`Entretoise_Patte_Coque` | `0.70-0.90 N.m` (`Loctite 243`) | **À commander** |
| **FHC** (`DIN 7991`) | **`M3 x 12`** | Inox `A4` / `10.9` | **`6`** | `Semelle_Chape_Yaw` -> `Joue_Pitch_G` (`3x`) et `Joue_Pitch_D` (`3x`) | `0.90-1.10 N.m` (`Loctite 243`) | **À commander** |
| **FHC** (`DIN 7991`) | **`M4 x 8`** | Acier `10.9` / `A4` | **`10`** | `6x` `Bride_Rotor_Pitch_G` -> rotor `EL05_Pitch` + `4x` `Flanc_Pitch_D` -> `Hub_Pitch_D` | `1.8-2.2 N.m` (`Loctite 243`) | **À commander** |
| **FHC** (`DIN 7991`) | **`M4 x 10`** | Acier `10.9` / `A4` | **`4`** | `Flanc_Pitch_G` -> `Arbre_Pitch_G` (`PCD Ø 20.0 mm`) | `1.8-2.2 N.m` (`Loctite 243`) | **À commander** |
| **FHC** (`DIN 7991`) | **`M5 x 50`** | Inox `A4` / `10.9` | **`4`** | `Plaque_de_Cou_7075` -> `Plastron_Ventral_Torse` (affleurantes `Z <= 0.0 mm` ; `Tete_Cou_Master` modélise des vis courtes `M5x12` de représentation visuelle hors plastron) | `3.5-4.5 N.m` (`Loctite 243`) | **À commander** |
| **FHC** (`DIN 7991`) | **`M5 x 18`** | Inox `A4` / `12.9` | **`1`** | `Semelle_Chape_Yaw` -> `Hub_Yaw` (Option 1A, affleurante `Z <= 103.0 mm`) | `4.5-5.5 N.m` (`Loctite 243`) | En stock (`x10`) |

> **Total visserie Tête & Cou V2 : `85` vis** (`33` déjà couvertes par le lot Bricovis : `M3x10`, `M3x12`, `M3x8`, `M5x18` ; **`52` vis à commander en complément** : `M2x10` `x3`, `M4x8 CHC` `x6`, `M4x10 CHC` `x2`, `M5x10 CHC` `x1`, `M3x10 FHC` `x8`, `M3x12 FHC` `x6`, `M4x8 FHC` `x10`, `M4x10 FHC` `x4`, `M5x50 FHC` `x4` — prévoir des sachets de `10-20` pcs). *(Note Torse : les `4x FHC M4 x 16` reliant `Plaque_de_Cou_7075` aux équerres cou sont comptabilisées dans la BOM Torse.)*

### 7.3 Goupilles Rectifiées `ISO 8734` (8 pcs)

| Dimension (Tolérance) | Qté | Affectation Exacte | Référence / Statut |
| :--- | :---: | :--- | :--- |
| **`Ø 3.0 x 8 mm`** (`m6`, acier trempé) | **`2`** | Positionnement angulaire `Bride_Rotor_Pitch_G` <-> `Arbre_Pitch_G` (`PCD Ø 11.5 mm`) | **À commander** (prévoir `x10`) |
| **`Ø 3.0 x 10 mm`** (`m6`, acier trempé) | **`4`** | Cisaillement & alignement `Semelle_Chape_Yaw` <-> `Joue_Pitch_G/D` (`2`/côté) | **À commander** (prévoir `x10`) |
| **`Ø 3.0 x 14 mm`** (`m6`, acier trempé) | **`2`** | Cisaillement Option 1A `Semelle_Chape_Yaw` <-> `Hub_Yaw` (`PCD Ø 14.0 mm`) | En stock Bricovis (`x10`) / McMaster `91585A374` |

### 7.4 Inserts Filetés Thermofixés Ruthex (7 pcs)

| Modèle / Dimension | Qté | Pièce Hôte | Perçage CAO (`Ø x prof.`) | Consigne d'Atelier | Statut |
| :--- | :---: | :--- | :---: | :--- | :--- |
| **`Ruthex RX-M2x4.0`** (`OD 3.2 mm`, `L = 4.0 mm`) | **`3`** | `Pont_Support_ReSpeaker_PA12CF` (`f1859`) | **`Ø 3.20 x 6.0 mm`** (borgne) | Pose **directe conforme** au fer à souder `270-290 deg C` (PA12-CF). Le fond à `6.0 mm` évite tout talonnage des vis `M2x10`. | **À commander** |
| **`M3 x 5.7 mm`** (**attention `OD`**) | **`4`** | `Cou_Rotatif_Yaw_PA12CF` (`f1987`) | **`Ø 4.60 x 5.5 mm`** (traversant) | **Point de vigilance atelier** : le STL actuel a `4` alésages à `Ø 4.60 mm` (adaptés à des inserts **`M3` `OD 5.0 mm`** type CNC Kitchen / standard). Si vous posez des **`Ruthex RX-M3x5.7`** (`OD 4.6 mm`), réduire le perçage à **`Ø 4.00 mm`** avant impression pour garantir l'accroche. | **À commander / vérifier OD** |

### 7.5 Aimants Néodyme (18 pcs) et Consommables d'Intégration

| Article | Qté | Spécification / Affectation | Statut |
| :--- | :---: | :--- | :--- |
| **Aimants néodyme `S-03-01-N`** | **`18`** | `Ø 3.0 x 1.0 mm` (`N45`), Supermagnete `10-677395` : `8x` caches d'oreilles + `10x` joint haut coques (entrefer `0.10 mm`) | **En stock atelier (`30 -> 12` restants)** |
| **Disques mousse acoustique réticulée** | **`4`** | **`Ø 8.0 x 2.5 mm`**, **`30-45 PPI`** cellule ouverte (amortissement facteur Q + anti-poussière dans les `4` cheminées TPU) | **À commander** (feuille `30-45 PPI` `2.5-3 mm` à découper à l'emporte-pièce `Ø 8 mm`) |
| **Câble USB-C coudé `90 deg` (caméra)** | **`1`** | Sortie basse `OAK-D Pro` (masqué sous le nez pincé de la visière) | **À commander** |
| **Câble USB-C coudé `90 deg` profil plat (`ReSpeaker`)** | **`1`** | Dépassement **`<= 10 mm`** vers `-X` (sortie `f464` vers l'arrière, descente vers le cou) | **À commander** |
| **Frein-filet faible `Loctite 222` (violet)** | `1` | Vis `M2` PCB, `M3` coques, inserts laiton, `M4` VESA `OAK-D Pro` | Consommable atelier |
| **Frein-filet moyen `Loctite 243` (bleu)** | `1` | Toutes liaisons métal/métal `Alu 7075-T6` et stators/rotors `EL05` | Consommable atelier |
| **Colle gel cyanoacrylate `Loctite 454 Gel`** | `1` | Collage des `18` aimants `S-03-01-N` (contrôler la polarité avant collage !) | Consommable atelier |

---

## 8. Notice d'Usinage CNC 2.5D (Alu 7075-T6) et d'Impression 3D (PA12-CF / TPU 95A)

### 8.1 Gamme CNC 2.5D Aluminium 7075-T6 (21 Pièces)

Toutes les pièces structurelles sont conçues pour une exécution propre sur fraiseuse **`NestWorks C500`** (lubrification brouillard alcool/huile coupe alu, fraise carbure 1 à 2 dents spéciale aluminium `Ø 3` / `Ø 4` / `Ø 6 mm`, alésoirs `H7` `Ø 3`, `Ø 4.05`, `Ø 32`) :

| Pièce (Qté) | Brut Recommandé (`mm`) | Posages | Caractéristiques Critiques (Tolérances, Filetages, Fraisures) |
| :--- | :--- | :---: | :--- |
| `Plaque_de_Cou_7075_Ref` (`1`) | Tôle `5 x 110 x 110` | `1` + reprise chanfrein | `4x FHC M5` `90 deg Ø 10.0`, **`4x FHC M4` `90 deg Ø 8.0`**, lumière courbe `R = 1.5`, chanfrein `2.34 mm` |
| `Carter_Fixe_Yaw_7075` (`1`) | Rond `Ø 52 x 58` (tournage/fraisage) | `2` | Alésage **`Ø 32.0 H7`** (`Z = 61.5..96.5`), `8x Ø 3.4` (`PCD Ø 41.50`), paroi `1.80 mm` |
| `Hub_Yaw_Double6804_7075` (`1`) | Rond `Ø 35 x 58` | `2` | Portée **`Ø 20.0 g6/h6`**, `3x Ø 4.05 H7` prof. `3.5` (`PCD 19`), `6x Ø 4.3` (`PCD 24`), `1x M5` central + `2x Ø 3 H7` (`PCD 14`) |
| `Entretoise_Ext_Roulements_Yaw` (`1`) | Tube / rond `Ø 35 x 25` | `1` | Faces strictement parallèles **`L = 21.00 +/- 0.02 mm`**, `Ø 31.8 / Ø 28.0` |
| `Entretoise_Int_Roulements_Yaw` (`1`) | Tube / rond `Ø 28 x 25` | `1` | Faces strictement parallèles **`L = 21.00 +/- 0.02 mm`**, `Ø 24.0 / Ø 20.1` |
| `Semelle_Chape_Yaw_7075` (`1`) | Plat `6 x 80 x 75` | `2` | Feuillure `+Y` / rainure `-Y` prof. **`1.00 mm`**, `6x` fraisures `90 deg FHC M3` par-dessous, `4x Ø 3 H7`, `1x FHC M5` `90 deg Ø 10.0`, `2x Ø 3 H7`, **`4x Ø 3.4` cou (avant `(1.50, +/- 29.50)`)** |
| `Joue_Pitch_G_7075` (`1`) | Plat `8 x 50 x 55` | `2` | Alésage **`Ø 32.0 H7`**, reprise tranche inférieure (`Z = 102`) : `3x` taraudages `M3` prof. `7.5` + `2x Ø 3 H7` prof. `5.5` |
| `Joue_Pitch_D_7075` (`1`) | Plat `13 x 50 x 55` | `2` | Alésage **`Ø 32.0 H7`**, lamage extérieur, reprise tranche inférieure : `3x` taraudages `M3` prof. `7.5` + `2x Ø 3 H7` prof. `5.5` |
| `Arbre_Pitch_G_7075` (`1`) | Rond `Ø 32 x 20` | `2` | Portée **`Ø 20.0 h6`**, lamage `Ø 9.0` (`M5`), `2x Ø 3 H7` (`PCD 11.5`), `4x` taraudages `M4` (`PCD 20`) |
| `Bride_Rotor_Pitch_G_7075` (`1`) | Plat `5 x 38 x 38` | `2` | `6x` fraisures `FHC M4` (`PCD 24`), `3x Ø 4.05 H7` (`PCD 19`), `1x M5` central + `2x Ø 3 H7` (`PCD 11.5`) |
| `Hub_Pitch_D_7075` (`1`) | Rond `Ø 32 x 16` | `2` | Portée **`Ø 20.0 h6`**, `4x` taraudages `M4` prof. `5.0` (`PCD 20`) |
| `Platine_OAKD_VESA_7075` (`1`) | Plat `10 x 96 x 32` | `2` | Pente **`12.0 deg`**, `2x Ø 4.5` VESA `75 mm`, fenêtre dissipateur, `4x` fraisures `FHC M3` |
| `Flanc_Pitch_G/D_7075` (`2`) | Tôle `4 x 85 x 42` | `1` + reprise tranche | **Fraise `Ø 4 mm` max** pour poches **treillis Warren `R = 2.0 mm`**, biseau avant `12.0 deg`, `1x` fraisure `FHC M3` à `(55.0, 145.75)`, `4x` fraisures `FHC M4` (`PCD 20`), reprise tranches : `2x` taraudages `M3` pattes + `2x` taraudages `M3` cornières |
| `Pont_Traverse_7075` (`1`) | Plat `15 x 95 x 16` | `1` + reprise | **Section en U inversé constante extrudée sur `12.0 mm`** : profilage 2.5D en 1 passe sur face `X`, puis `2x` taraudages latéraux `M3` (`Z = 145.75`) + `2x` taraudages verticaux `M3` (`Y = +/- 12.0`) |
| `Corniere_OAKD_G/D_7075` (`2`) | Bloc `20 x 20 x 30` | `2` | Équerre externe `4.0 mm`, `2x` fraisures ext. `FHC M3` + `2x` taraudages `M3` face avant + passage VESA `Ø 8.4 mm` |
| `Entretoise_Patte_Coque_G/D` (`2`) | Bloc `10 x 16 x 28` | `2` | `2x` lamages `CHC M3` (`Ø 6.0 x 7.0`) + `2x` taraudages borgnes `M3` face externe |
| `Plaque_Fixation_Coque_G/D` (`2`) | Tôle `4 x 50 x 28` | `1` | `2x` fraisures `FHC M3` + `4x` taraudages traversants `M3` coques |

### 8.2 Gamme Impression 3D Qidi Plus 4 (`PA12-CF` et `TPU 95A`)

- **`PA12-CF` (séchage préalable `80 deg C / 8 h` obligatoire, densité cible `0.560 g/cm3`)** :
  - `Coque_Avant_Monobloc_Visiere_A4_PA12CF.stl` : face plane `X = 24.0 mm` à plat sur le plateau (supports arborescents fins uniquement sous la visière/arche menton, `3` périmètres `0.4 mm`, remplissage gyroïde `15-20 %`).
  - `Coque_Arriere_H2_A4_Fixation_PA12CF.stl` : plan de coupe `X = 24.0 mm` à plat (vérifier la lèvre `1.80 mm` et les `5` encoches d'aimants).
  - `Cache_Oreille_G/D_PA12CF` : face externe décorative vers le haut, jupe `360 deg` et `2` bossages orientés proprement (`0.16 mm` couche pour un congé `r = 1.5 mm` lisse).
  - `Cou_Rotatif_Yaw_PA12CF.stl` : base `Z = -3.35 mm` sur le plateau (`0.16-0.20 mm` couche, `3` périmètres, vérifiez les `4` logements d'inserts avant d'imprimer selon `OD` `4.6` vs `5.0 mm`).
  - `Pont_Support_ReSpeaker_PA12CF` (`f1859`) : **imprimer couché sur la tranche d'un pilier** (`Y = +24.0` ou `-24.0` sur le plateau) afin que les fibres carbone travaillent dans la longueur des jambes diagonales `A-frame` et des longerons (zéro délaminage en flexion, supports minimes uniquement sous les colonnettes M2).
- **`TPU 95A` (`0.16-0.20 mm`, buse `225-235 deg C`, sans rétraction excessive)** :
  - `Couronne_Acoustique_TPU_4Cheminees.stl` : cadre en H à plat sur le plateau (`Z = 219.20 mm` vers le bas), `4` cheminées debout -> zéro support dans les conduits acoustiques `Ø 4.50 mm` ni dans les poches mousse `Ø 8.0 x 2.5 mm`.
  - `3x Silentbloc_TPU` (`Ø 7.6 / 2.4 x 2.5 mm`) & `3x Rondelle_TPU` (`Ø 6.0 / 2.2 x 1.0 mm`) : à plat, `100 %` remplissage ou `3` périmètres.
- **Post-traitement obligatoire avant montage** :
  - **Inserts thermofixés** : poser les `3x RX-M2x4.0` bien perpendiculaires (`270-290 deg C`) dans `Pont_Support_ReSpeaker_PA12CF` et les `4x M3x5.7` dans `Cou_Rotatif_Yaw_PA12CF`. Ébavurer le léger bourrelet plastique pour une assise parfaitement plane.
  - **Aimants `S-03-01-N` (`18` pcs)** : nettoyer les poches à l'alcool isopropylique, **marquer la polarité au feutre sur chaque paire avant collage** (vérifier l'attraction mutuelle face à face !), coller à la `Loctite 454 Gel` affleurant (`0.00 mm` de dépassement pour conserver l'entrefer `0.10 mm`).

---

## 9. Notice de Montage et Démontage Complet

### 9.1 Séquence de Montage Complète (Phases 1 à 6)

1. **Phase 1 — Embase Yaw & `Plaque_de_Cou_7075`** :
   - Monter les `4x FHC M5x50` (`Loctite 243`, `3.5-4.5 N.m`) fixant `Plaque_de_Cou_7075_Ref` sur le `Plastron_Ventral_Torse` et les `4x FHC M4x16` sur les équerres de cou (vérifier l'affleurement `Z <= 0.00 mm` sur les `8` vis).
   - Fixer `EL05_Yaw` (connecteurs XT30/CAN vers **`-X` arrière**) par `4x FHC M3x10` (`Loctite 243`, `0.8 N.m`).
   - Engager `Hub_Yaw_Double6804_7075` sur les `3` tétons `Ø 4.05 H7` du rotor et serrer les `6x CHC M4x8` (`Loctite 243`, `2.2 N.m`, serrage en étoile).
   - Empiler dans `Carter_Fixe_Yaw_7075` : `6804-2RS` bas -> `Entretoise_Ext` (`21.00 mm`) -> `6804-2RS` haut (avec `Entretoise_Int` `21.00 mm` sur `Hub_Yaw`), puis fixer la cloche sur le stator `EL05_Yaw` via `8x CHC M3x10` (`Loctite 243`, `0.8 N.m`).
2. **Phase 2 — Chape Yaw 3 Pièces, `Cou_Rotatif_Yaw` & `EL05_Pitch`** :
   - Insérer les `2x` roulements `6804-2RS` Pitch dans `Joue_Pitch_G` et `Joue_Pitch_D`.
   - Assembler `Joue_Pitch_G` et `Joue_Pitch_D` sous `Semelle_Chape_Yaw_7075` avec les `4x` goupilles `Ø 3x10 mm` et les `6x FHC M3x12` (`Loctite 243`, `1.0 N.m`).
   - Enfiler `Cou_Rotatif_Yaw_PA12CF` par-dessus et visser la chape sur `Hub_Yaw` (Option 1A : `2x` goupilles `Ø 3x14 mm` + `1x FHC M5x18`, `Loctite 243`, `5.0 N.m`, vérifier l'affleurement `Z <= 103.0 mm`).
   - Passer le faisceau `EL05_Pitch` + `USB-C` caméra + `USB-C` audio + `JST` haut-parleur (torse) dans la lumière arrière.
   - Visser **`Cou_Rotatif_Yaw_PA12CF`** sur `Semelle_Chape_Yaw_7075` via les **`4x CHC M3x12`** (`Loctite 222`, `0.6 N.m`) — les **`2` vis avant `(1.50, +/- 29.50)`** se vissent directement à la verticale devant les pieds des joues Pitch.
   - Glisser et fixer `EL05_Pitch` (connecteurs vers **`-X` arrière**) sur `Joue_Pitch_D` par `4x CHC M3x10` (`Loctite 243`, `0.8 N.m`).
3. **Phase 3 — Berceau Mobile Pitch & Caméra `OAK-D Pro`** :
   - Assembler `Bride_Rotor_Pitch_G` sur le rotor `EL05_Pitch` (`6x FHC M4x8`, `Loctite 243`, `2.0 N.m`), puis `Arbre_Pitch_G` (`2x` goupilles `Ø 3x8` + `1x CHC M5x10`, `4.8 N.m`). Insérer `Hub_Pitch_D` dans le palier opposé.
   - Fixer `Flanc_Pitch_G` (`4x FHC M4x10`) et `Flanc_Pitch_D` (`4x FHC M4x8`, `Loctite 243`, `2.0 N.m`).
   - Poser `Pont_Traverse_7075` à plat sur le haut des flancs (`Z = 150.5`, `X = [49.0, 61.0]`) et serrer les **`2x FHC M3x8`** latérales (`Loctite 243`, `0.8 N.m`).
   - Monter `Entretoise_Patte_Coque_G/D` (`4x CHC M3x12`) puis `Plaque_Fixation_Coque_G/D` (`4x FHC M3x10`, `Loctite 243`, `0.8 N.m`).
   - Fixer `OAK-D Pro` (`2x CHC M4x10`, `1.1 N.m`) + son câble `USB-C` coudé sur `Platine_OAKD_VESA_7075`, puis relier aux flancs avec les `2` `Corniere_OAKD_G/D_7075` (`8x FHC M3x8`, `0.8 N.m`).
4. **Phase 4 — Sous-ensemble Audio `ReSpeaker XVF3800` (Proposition 1)** :
   - Visser `Pont_Support_ReSpeaker_PA12CF` sur `Pont_Traverse_7075` par `2x CHC M3x10` (`(55.0, +/- 12.0)`, `Loctite 243`, `0.8 N.m`, couloir clé Allen dégagé).
   - Poser les `3x` silentblocs `TPU` sur les `3` colonnettes.
   - Brancher le câble **`USB-C` coudé `90 deg` profil plat** sous le PCB nu orienté **`-X` arrière**.
   - *Vérification préalable* : contrôler que le perçage `M2` avant `(58.00, 0.00)` de votre carte `XVF3800` débouche librement sous `f462`.
   - Poser le PCB nu, les `3x` rondelles `TPU` supérieures et serrer modérément les `3x CHC M2x10` (`0.15-0.20 N.m`, **ne pas écraser les silentblocs**).
   - Poser `Couronne_Acoustique_TPU_4Cheminees` directement sur la face supérieure du PCB (les `4` conduits `Ø 4.50 mm` coiffent les `4` ports MEMS).
5. **Phase 5 — Coques `PA12-CF`, Mousses Acoustiques & Caches d'Oreilles** :
   - Engager **`Coque_Avant`** par léger basculement du haut vers le bas pour guider les `2` cheminées avant `Ø 13.90 mm` dans les trous `Ø 14.00 mm` (engagement `~2.82 mm`), puis serrer les `4x CHC M3x10` latérales (`0.5 N.m`, `Loctite 222`).
   - Engager **`Coque_Arriere`** de la même manière sur les `2` cheminées arrière (engagement `~2.87 mm`), verrouiller la lèvre interne + les `5` paires d'aimants du joint haut, et serrer les `4x CHC M3x10` latérales (`0.5 N.m`, `Loctite 222`).
   - Insérer les **`4x` disques de mousse acoustique `Ø 8.0 x 2.5 mm` (`30-45 PPI`)** dans les logements supérieurs des `4` cheminées depuis l'extérieur.
   - Clipser magnétiquement `Cache_Oreille_G` et `Cache_Oreille_D` (`0` outil).
6. **Phase 6 — Contrôle Fonctionnel & Calibration Logicielle** :
   - Vérifier à la main l'absence de point dur sur **`Yaw +/- 65 deg`** et **`Pitch [-25, +29] deg`** et le libre débattement du faisceau câbles.
   - Configurer l'**offset d'azimut DoA `+90.0 deg`** sur le nœud ROS 2 du `ReSpeaker XVF3800`.

### 9.2 Procédures de Démontage Rapide et Maintenance

| Intervention | Temps Est. | Séquence Rapide (Sans Tout Démonter) |
| :--- | :---: | :--- |
| **Accès interne caméra / audio / visserie** | `~2 min` | Déclipser à la main les `2` caches d'oreilles -> retirer les `8x CHC M3x10` latérales -> séparer `Coque_Arriere` puis `Coque_Avant` (les cheminées TPU glissent sans outil). |
| **Remplacement / nettoyage mousses micros** | `~30 s` | Extraction directe par l'extérieur des `4` disques mousse `Ø 8.0 x 2.5 mm` à la pince fine (sans ouvrir la tête). |
| **Dépose complète du module audio `ReSpeaker`** | `~1 min` | Coques retirées : dévisser **seulement les `2x CHC M3x10`** en `(55.0, +/- 12.0)` sur `Pont_Traverse_7075` et débrancher l'USB-C coudé. |
| **Dépose `OAK-D Pro`** | `~2 min` | Coques retirées : débrancher l'USB-C -> dévisser les `2x CHC M4x10` VESA par l'arrière (ou les `4x FHC M3x8` extérieures des cornières). |
| **Dépose `Cou_Rotatif_Yaw_PA12CF`** | `~3 min` | Coques retirées : accès vertical direct aux **`4x CHC M3x12`** (les `2` avant sont dégagées en `(1.50, +/- 29.50)` devant les joues Pitch, sans démonter `EL05_Pitch`). |

---

## 10. Traçabilité CAO, Sauvegardes et Actions Ouvertes

- **Fichier maître PhysCAD** : `~/Documents/PhysCAD/D-Bot/Tete_Cou/Tete_Cou_Master.physcad` (`v2`, `PhysCAD 0.9.52`, `dirty: false`, `894` features, `171` corps actifs, `0` erreur active, `10` features historiques `suppressed`).
- **STLs actifs générés** :
  - `~/Documents/PhysCAD/D-Bot/Tete_Cou/Coque_Avant_Monobloc_Visiere_A4_PA12CF.stl` (`131.38 g`)
  - `~/Documents/PhysCAD/D-Bot/Tete_Cou/Coque_Arriere_H2_A4_Fixation_PA12CF.stl` (`54.37 g`)
  - `~/Documents/PhysCAD/D-Bot/Tete_Cou/Couronne_Acoustique_TPU_4Cheminees.stl` (`8.78 g`, `OD Ø 13.90 mm`, étanche, `splits = 1`)
  - `~/Documents/PhysCAD/D-Bot/Tete_Cou/Cou_Rotatif_Yaw_PA12CF.stl` (`50.61 g`, `2` trous avant en `(1.50, +/- 29.50)`, étanche, `splits = 1`)
- **Sauvegarde souveraine vérifiée (`11_snapshot_physcad.py --sub tete --mode both --verify`, `2026-12-30`)** :
  - Snapshot `restic` : **`28f47a6c`** (`data_added = 31.97 MiB`, `53` fichiers ; jalons précédents `2637a260`, `58c4f608`, `6ae68ed8` conservés).
  - Archive jalon : **`2026-12-30_1835_tete_v2-final_physcad-0.9.52.zip`** (`61.35 MiB`, `50` fichiers, `sha256=4613085e14c2`).
  - **Emplacements & rétention** : [Section 5.2 du Guide PhysCAD](../../Annexes/Outils_de_Travail/PhysCAD/GUIDE_COMPLET_PhysCAD_Installation_MCP_et_Evaluation_D-Bot.md#52-versioning--sauvegarde-souveraine-restic--jalons-zip--physcadapp).
- **Actions ouvertes avant usinage / impression finale** :
  - *(Fait le `2026-12-30`)* `AUDIT_METROLOGIQUE_Tete_et_Cou.json` et `SYNTHESE_METROLOGIQUE_Tete_et_Cou.md` régénérés depuis `Tete_Cou_Master.physcad` (`PhysCAD 0.9.52`, `896` features, `171` corps live) ; `DBot_Tete_et_Cou_Souverain.FCStd` reste à rafraîchir si nécessaire.
  - Commander le complément visserie (`52` vis), les `2x` goupilles `Ø 3x8` + `4x` goupilles `Ø 3x10`, les `3x` `Ruthex RX-M2x4.0` + `4x` inserts `M3x5.7` (vérifier `OD 4.6` vs `5.0 mm`), les `4x` disques mousse `30-45 PPI` et le câble `USB-C` coudé plat audio (voir [FINAL_Liste_Achats_BOM.md](../../05_Gestion_Projet/FINAL_Liste_Achats_BOM.md)).
  - Configurer l'offset d'azimut DoA `+90.0 deg` dans le driver ROS 2 du `ReSpeaker XVF3800`.
  - *(Optionnel hygiène CAO)* : déplacer les `10` vis/goupilles de la chape Yaw (`f1689..f1704`, `6.88 g`) de `c1334` vers `c1299` (`Visserie_Mobile_Yaw`).
