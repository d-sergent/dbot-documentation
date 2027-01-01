---
type: synthese_cao
title: Synthèse Métrologique et CAO — Torse et Bassin D-Bot V1
subsystem: Torse_et_Bassin
status: active
superseded_by: ""
cad_source: Torse_Full_All_Master (PhysCAD)
cad_version: v60
updated: 2026-12-31
depends_on:
  - ./Audits/AUDIT_METROLOGIQUE_Torse_et_Bassin.json
---

# Synthèse Métrologique et CAO — Torse et Bassin D-Bot V1

> **Statut** : Document de référence métrologique validé par extraction CAO PhysCAD (v0.9.52)  
> **Source de vérité CAO** : `Torse_Full_All_Master (PhysCAD)`  
> **Date de l'audit** : 2026-12-31T16:35:44.693849  
> **Fichier source** : [`AUDIT_METROLOGIQUE_Torse_et_Bassin.json`](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/01_Mecanique_et_Chassis/Torse_et_Bassin/Audits/AUDIT_METROLOGIQUE_Torse_et_Bassin.json)  
> **Audits complémentaires (`Audits/`)** : `AUDIT_CINEMATIQUE_Torse_et_Bassin.json`, `AUDIT_ALIGNEMENT_Torse_et_Bassin.json`

---

## 📑 Sommaire

1. [Vue d'Ensemble & Masses](#1-vue-densemble--masses)
2. [Dimensions Physiques Réelles & Altitude au Sol](#2-dimensions-physiques-réelles--altitude-au-sol)
3. [Chaîne Cinématique et Empilement Waist (Z)](#3-chaîne-cinématique-et-empilement-waist-z)
4. [Architecture Modulaire Torse C1 / C2 & Ceinture](#4-architecture-modulaire-torse-c1--c2--ceinture)
5. [Bilan d'Usinage & Quincaillerie Clé](#5-bilan-dusinage--quincaillerie-clé)
6. [Nomenclature Consolidée Majeure](#6-nomenclature-consolidée-majeure)

---

## 1. Vue d'Ensemble & Masses

* **Masse totale de l'ensemble Torse + Bassin** : **17.71 kg** (17709.75 g).
* **Nombre de composants modélisés** : **460 instances** (BOM de 128 références uniques).
* **Centre de gravité global (CoM)** :
  * **X** (profondeur) = **+61.10 mm** (déport avant cohérent avec l'implantation pectorale et les tiroirs batteries).
  * **Y** (latéral) = **+8.41 mm** (symétrie gauche/droite par rapport au plan médian machine).
  * **Z** (hauteur) = **1121.72 mm** (situé au niveau du plexus, entre le waist à 1033.42 mm et la plaque de cou à 1476.10 mm).

---

## 2. Dimensions Physiques Réelles & Altitude au Sol

> [!IMPORTANT]
> **Distinction essentielle pour le dimensionnement robotique** :
> 1. **L'altitude Z** est repérée par rapport au sol (la plante des pieds du robot debout est à Z = 0 mm).
> 2. **La hauteur physique réelle** du sous-ensemble Torse + Bassin est de **753.79 mm** (75.4 cm).

| Grandeur | Coordonnées / Plage (mm) | Dimension Physique Réelle | Commentaire |
| :--- | :--- | :--- | :--- |
| **Profondeur totale (X)** | -69.57 mm -> 171.24 mm | **240.81 mm** | Encombrement avant/arrière plastron + carénages |
| **Largeur totale (Y)** | -245.86 mm -> 241.18 mm | **487.04 mm** | Largeur d'épaules et pivots de hanches |
| **Altitude Z au sol** | **769.31 mm -> 1523.10 mm** | — | Repère mondial D-Bot (pieds à Z = 0 mm) |
| **Bassin seul (Pelvis)** | 769.31 mm -> 1035.40 mm | **266.09 mm** (~26.6 cm) | Du bas des supports de hanche au sommet du berceau |
| **Torse seul (Waist au cou)** | 1033.42 mm -> 1523.10 mm | **489.68 mm** (~49.0 cm) | De la Waist Plate au sommet du collet de cou |
| **Hauteur Totale Torse + Bassin** | 769.31 mm -> 1523.10 mm | **753.79 mm** (~75.4 cm) | **Hauteur physique propre de l'assemblage** |

---

## 3. Chaîne Cinématique et Empilement Waist (Z)

L'empilement vertical de l'articulation de lacet du buste (Waist Yaw) a été vérifié au micron près :

| Composant / Interface | Z Bas (mm) | Z Haut (mm) | Épaisseur (mm) | Écart mesuré | Statut métrologique |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Moteur RS06 (Rotor)** | 958.92 | 1009.42 | 50.50 | — | Référence rotor RS06 |
| **Moyeu Waist Sandwich** | 1009.42 | 1033.02 | 23.60 | Appui rotor : 0.00 mm | **Contact franc** |
| **Châssis Structurel Bassin** | 800.94 | 1024.70 | 223.76 | Enveloppe coque PA12-CF | Coque pelvienne encastrée |
| **Traverse Renfort Bassin** | 1007.92 | 1020.40 | 12.48 | Sur Pont de Hanches (Alu 7075) | **Interface Waist maître** |
| ↳ *Lamage Traverse (profondeur 3,00 mm)* | — | **1017.40** | Prof. 3,00 | — | Face d'appui du RB8016 |
| **Roulement RB8016** | **1017.42** | **1033.42** | 16.00 | Fond lamage : **0.02 mm** | **Contact franc** |
| **Waist Plate 7075** | **1033.42** | **1042.42** | 9.00 | Appui bague int. : 0.00 mm | **Contact franc** |
| ↳ *Jeu Anti-talonnage (Moyeu vs Waist Plate)* | 1033.02 | 1033.42 | — | **0.40 mm** | **Jeu de sécurité axial** |
| **Équerre Waist & Plastron Ventral** | 1042.42 | 1072.42 | 30.00 | Appui Waist Plate : 0.00 mm | **Contact franc** |

---

## 4. Architecture Modulaire Torse C1 / C2 & Ceinture

| Élément | Nom du Corps | Z Bas (mm) | Z Haut (mm) | Épaisseur / Hauteur Z (mm) | Volume (cm3) | Masse propre |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Demi-fût Supérieur (C1)** | Torse_Haut_C1 | 1235.45 | 1471.42 | 235.97 mm | 906.647 | 507.72 g |
| **Ceinture Intermédiaire Alu** | ceinture | 1233.5 | 1236.5 | 3.0 mm | 16.123 | 45.31 g |
| **Demi-fût Inférieur (C2)** | Torse_Haut_C2 | 1042.42 | 1234.55 | 192.13 mm | 746.183 | 417.86 g |

---

## 5. Bilan d'Usinage & Quincaillerie Clé

* **Fraisures coniques 90° (pièces structurelles usinées/imprimées)** : **418 fraisures** dédoublonnées (hors visserie/moteurs).
* **Alésages et lamages majeurs (>= 60 mm, pièces structurelles)** : **42 surfaces d'alésages** répertoriées (lamage Traverse Ø 120 mm, alésages Waist Plate Ø 80/130/170 mm, interfaces bassin).
* **Goupilles / alésages fins Ø 3,0 mm (pièces structurelles)** : **24 perçages** répertoriés (hors moteurs STEP).

---

## 6. Nomenclature Consolidée Majeure

| Composant clé | Référence CAO | Quantité | Matériau / Note | Masse unitaire | Masse totale |
| :--- | :--- | :---: | :--- | ---: | ---: |
| RS04_RobStride | `RS04_RobStride` | 4 | RobStride RS04 (calibre) | 1559.43 g | 6237.72 g |
| Plastron_Ventral_Torse | `Plastron_Ventral_Torse` | 1 | PA12-CF (4 corps) + ceinture Alu 7075 | 1088.46 g | 1088.46 g |
| RB8016 | `RB8016` | 1 | Acier | 633.41 g | 633.41 g |
| Traverse_Renfort_Bassin [ASV1_200_16A] | `ASV1_200_16A` | 1 | Aluminium 7075 | 565.75 g | 565.75 g |
| RS06_RobStride | `RS06_RobStride` | 1 | RobStride RS06 (calibre) | 550.97 g | 550.97 g |
| colonne vertébrale | `colonne vertébrale` | 1 | Aluminium 7075 | 487.83 g | 487.83 g |
| Chassis_Structurel_Bassin_Last | `Chassis_Structurel_Bassin_Last` | 1 | PA12-CF (Cosmetique Infill 15% Gyroide) | 434.15 g | 434.15 g |
| Waist_Plate_7075 | `Waist_Plate_7075` | 1 | Aluminium 7075 | 432.80 g | 432.80 g |
| Bride Epaule (Miroir) | `Bride Epaule` | 2 | Aluminium 7075 | 214.78 g | 429.56 g |
| Selle de Pont Pelvis [ASV1_200_10] | `ASV1_200_10` | 1 | Aluminium 7075 | 338.98 g | 338.98 g |
| RSD60L12_Logique | `RSD60L12_Logique` | 1 | DBot_MeanWell_RSD60L12 | 295.01 g | 295.01 g |
| RSD60L12_Jetson | `RSD60L12_Jetson` | 1 | DBot_MeanWell_RSD60L12 | 295.01 g | 295.01 g |
| RSD30L5_5V | `RSD30L5_5V` | 1 | DBot_MeanWell_RSD30L5 | 248.00 g | 248.00 g |
| EL05_RobStride | `EL05_RobStride` | 1 | RobStride EL05 (calibre) | 228.46 g | 228.46 g |
| Bride Epaule | `Bride Epaule` | 1 | Aluminium 7075 | 214.77 g | 214.77 g |
| Bride Epaule (Miroir x2) | `Bride Epaule` | 1 | Aluminium 7075 | 214.77 g | 214.77 g |
| Support_Hanche_Gauche [ASV1_200_06C] | `ASV1_200_06C` | 1 | PA12-CF (Cosmetique Infill 15% Gyroide) [En cours de définition CAO] | 204.79 g | 204.79 g |
| Support_Hanche_Droit [ASV1_200_08C] | `ASV1_200_08C` | 1 | PA12-CF (Cosmetique Infill 15% Gyroide) [En cours de définition CAO] | 204.79 g | 204.79 g |
| C-3-1618389-7 | `C-3-1618389-7` | 1 | DBot_TE_LEV100A4ANG | 190.02 g | 190.02 g |
| Busbar_150A_Pos_120x40x40 | `Busbar_150A_Pos_120x40x40` | 1 | DBot_Busbar_150A | 180.00 g | 180.00 g |
| Busbar_150A_Neg_120x40x40 | `Busbar_150A_Neg_120x40x40` | 1 | DBot_Busbar_150A | 180.00 g | 180.00 g |
| Jetson_Orin_Nano_Super | `Jetson_Orin_Nano_Super` | 1 | Plastique ABS | 166.13 g | 166.13 g |
| Moyeu_Waist_Sandwich_7075 | `Moyeu_Waist_Sandwich_7075` | 1 | Aluminium 7075 | 163.94 g | 163.94 g |
| semelle éclisse | `semelle éclisse` | 1 | Aluminium 7075 | 158.32 g | 158.32 g |
| semelle éclisse (Miroir) | `semelle éclisse` | 1 | Aluminium 7075 | 158.32 g | 158.32 g |
| Carenage_Dorsal_Arriere | `Carenage_Dorsal_Arriere` | 1 | PA12-CF (Cosmetique Infill 15% Gyroide) | 132.43 g | 132.43 g |
| Carenage_Pectoral_Avant | `Carenage_Pectoral_Avant` | 1 | PA12-CF (Cosmetique Infill 15% Gyroide) | 118.54 g | 118.54 g |
| Visserie_Electronique_Torse | `Visserie_Electronique_Torse` | 1 | Acier | 106.50 g | 106.50 g |

