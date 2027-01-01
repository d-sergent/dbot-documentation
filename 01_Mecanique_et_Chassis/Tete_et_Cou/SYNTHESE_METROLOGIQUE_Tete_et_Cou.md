---
type: synthese_cao
title: Synthese Metrologique et CAO - Tete et Cou D-Bot V2
subsystem: Tete_et_Cou
status: active
superseded_by: ""
cad_source: Tete_Cou_Master (PhysCAD)
cad_version: v2
updated: 2026-12-30
depends_on:
  - ./Audits/AUDIT_METROLOGIQUE_Tete_et_Cou.json
---

# Synthese Metrologique et CAO - Tete et Cou D-Bot V2

> **Statut** : Document de reference metrologique valide par extraction CAO PhysCAD (v0.9.52)  
> **Source de verite CAO** : `Tete_Cou_Master (PhysCAD)`  
> **Date de l'audit** : 2026-12-30T23:18:55.915236  
> **Fichier source** : `Exports_CAO_DBot_PhysCAD/02_Tete_et_Cou/Audits/AUDIT_METROLOGIQUE_Tete_et_Cou.json`  
> **Audits complementaires (`Audits/`)** : `AUDIT_CINEMATIQUE_Tete_et_Cou.json`, `AUDIT_ALIGNEMENT_Tete_et_Cou.json`

---

## 📑 Sommaire

1. [Vue d'Ensemble et Masses](#1-vue-densemble-et-masses)
2. [Dimensions Physiques Reelles](#2-dimensions-physiques-reelles)
3. [Nomenclature Complete Auditée](#3-nomenclature-complete-auditee)

---

## 1. Vue d'Ensemble et Masses

* **Masse totale assemblage `Tete_Cou_Master`** : **1.70 kg** (1701.17 g, inclut `Plaque_de_Cou_Interface_Ref` 0.00 g).
* **Masse nette ajoutee au robot (hors `Plaque_de_Cou_Interface_Ref` deja dans le Torse)** : **1.70 kg** (1701.17 g).
* **Volume total (composants hors OEM/keepouts)** : **859.96 cm3**.
* **Nombre d'entrees composants / instances** : **158**.
* **Centre de gravite global (CoM)** : X = **21.79 mm**, Y = **5.59 mm**, Z = **90.95 mm**.

---

## 2. Dimensions Physiques Reelles

| Axe | Min (mm) | Max (mm) | Encombrement (mm) |
| :--- | :---: | :---: | :---: |
| **X (Avant/Arriere, visage +X)** | -64.44 | 133.63 | 198.07 |
| **Y (Gauche/Droite)** | -80.50 | 80.50 | 161.00 |
| **Z (Hauteur locale cou)** | -106.10 | 243.96 | 350.06 |

---

## 3. Nomenclature Complete Auditee

| Composant | Dossier | Materiau | Volume (cm3) | Masse (g) | BBox (X x Y x Z mm) |
| :--- | :--- | :--- | :---: | :---: | :---: |
| `EL05_RobStride_Simple` | `EL05_Yaw_Simple` | RobStride EL05 (calibre) | 29.11 | 228.46 | 49.7 x 49.6 x 47.0 |
| `EL05_RobStride_Simple` | `EL05_Pitch_Simple` | RobStride EL05 (calibre) | 29.11 | 228.46 | 49.7 x 47.0 x 49.6 |
| `Body 41` | `Ref_Colonne_Vertebrale_Haut` | aluminum-7075 | 47.49 | 133.45 | 100.0 x 5.0 x 100.4 |
| `Coque_Avant_Monobloc_Visiere_A4_PA12CF` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | PA12-CF FDM (calibre D-Bot) | 234.60 | 131.38 | 109.6 x 154.6 x 223.7 |
| `OAK_D_Pro_Simple` | `OAK_D_Pro_Simple` | Capteur OAK-D Pro (calibre datasheet) | 66.77 | 91.00 | 28.5 x 97.0 x 42.0 |
| `Plaque_de_Cou_7075_Ref` | `root` | aluminum-7075 | 30.43 | 85.50 | 100.0 x 100.0 x 4.7 |
| `Semelle_Chape_Yaw_7075` | `03_Chape_Yaw_U_Pitch_7075` | aluminum-7075 | 28.62 | 80.43 | 76.5 x 71.0 x 6.0 |
| `Coque_Arriere_H2_PA12CF` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | PA12-CF FDM (calibre D-Bot) | 97.08 | 54.37 | 92.4 x 152.0 x 158.0 |
| `Cou_Rotatif_Yaw_PA12CF` | `Component 1` | PA12-CF FDM (calibre D-Bot) | 90.38 | 50.61 | 107.6 x 107.6 x 163.0 |
| `ReSpeaker_XVF3800_Simple` | `ReSpeaker_XVF3800_Simple` | Capteur ReSpeaker XVF3800 1-up (calibre datasheet) | 11.16 | 50.00 | 103.0 x 100.0 x 7.8 |
| `Hub_Yaw_Double6804_7075` | `03_Chape_Yaw_U_Pitch_7075` | aluminum-7075 | 14.86 | 41.75 | 30.0 x 30.0 x 52.5 |
| `Joue_Pitch_D_7075` | `03_Chape_Yaw_U_Pitch_7075` | aluminum-7075 | 14.28 | 40.11 | 44.0 x 13.0 x 50.0 |
| `Carter_Fixe_Yaw_7075` | `02_Palier_Yaw_Double6804_7075` | aluminum-7075 | 12.51 | 35.16 | 48.0 x 48.0 x 52.5 |
| `Joue_Pitch_G_7075` | `03_Chape_Yaw_U_Pitch_7075` | aluminum-7075 | 9.32 | 26.18 | 44.0 x 8.0 x 50.0 |
| `Corps1` | `Ref_Equerre_Cou` | aluminum-7075 | 8.29 | 23.28 | 50.0 x 30.0 x 30.0 |
| `Corps2` | `Ref_Equerre_Cou` | aluminum-7075 | 8.29 | 23.28 | 50.0 x 30.0 x 30.0 |
| `Roulement_6804_2RS_Yaw_Bas` | `02_Palier_Yaw_Double6804_7075` | Roulement 6804-2RS (calibre 18g) | 3.43 | 18.00 | 32.0 x 32.0 x 7.0 |
| `Roulement_6804_2RS_Yaw_Haut` | `02_Palier_Yaw_Double6804_7075` | Roulement 6804-2RS (calibre 18g) | 3.43 | 18.00 | 32.0 x 32.0 x 7.0 |
| `Roulement_6804_2RS_Pitch_G` | `03_Chape_Yaw_U_Pitch_7075` | Roulement 6804-2RS (calibre 18g) | 3.43 | 18.00 | 32.0 x 7.0 x 32.0 |
| `Roulement_6804_2RS_Pitch_D` | `03_Chape_Yaw_U_Pitch_7075` | Roulement 6804-2RS (calibre 18g) | 3.43 | 18.00 | 32.0 x 7.0 x 32.0 |
| `Arbre_Pitch_G_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 6.06 | 17.03 | 28.0 x 15.5 x 28.0 |
| `Flanc_Pitch_G_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 5.92 | 16.62 | 79.8 x 4.0 x 36.5 |
| `Flanc_Pitch_D_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 5.92 | 16.62 | 79.8 x 4.0 x 36.5 |
| `Platine_OAKD_VESA_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 5.70 | 16.01 | 9.4 x 91.0 x 26.8 |
| `Body 220` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 5.31 | 14.92 | 12.0 x 91.0 x 13.5 |
| `Plaque_Fixation_Coque_G_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 4.36 | 12.26 | 45.5 x 4.0 x 25.0 |
| `Plaque_Fixation_Coque_D_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 4.36 | 12.26 | 45.5 x 4.0 x 25.0 |
| `Hub_Pitch_D_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 4.16 | 11.70 | 28.0 x 12.0 x 28.0 |
| `Entretoise_Ext_Roulements_Yaw_7075` | `02_Palier_Yaw_Double6804_7075` | aluminum-7075 | 3.75 | 10.53 | 31.8 x 31.8 x 21.0 |
| `Bride_Rotor_Pitch_G_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 3.40 | 9.56 | 33.0 x 5.0 x 33.0 |
| `Body 225` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | PA12-CF FDM (calibre D-Bot) | 16.63 | 9.31 | 66.3 x 50.3 x 61.1 |
| `Couronne_Acoustique_TPU_4Cheminees` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | TPU 95A (calibre D-Bot) | 7.32 | 8.78 | 79.9 x 79.9 x 15.9 |
| `Entretoise_Int_Roulements_Yaw_7075` | `03_Chape_Yaw_U_Pitch_7075` | aluminum-7075 | 2.84 | 7.97 | 24.0 x 24.0 x 21.0 |
| `Entretoise_Patte_Coque_G_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 2.70 | 7.60 | 9.0 x 15.0 x 25.0 |
| `Entretoise_Patte_Coque_D_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 2.70 | 7.60 | 9.0 x 15.0 x 25.0 |
| `Corniere_OAKD_G_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 2.05 | 5.77 | 15.6 x 18.0 x 25.8 |
| `Corniere_OAKD_D_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 2.05 | 5.77 | 15.6 x 18.0 x 25.8 |
| `Cache_Oreille_G_PA12CF` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | PA12-CF FDM (calibre D-Bot) | 7.38 | 4.14 | 56.0 x 7.4 x 56.0 |
| `Cache_Oreille_D_PA12CF` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | PA12-CF FDM (calibre D-Bot) | 7.38 | 4.14 | 56.0 x 7.4 x 56.0 |
| `Vis_CHC_M5x10_Arbre_Pitch_G` | `Visserie_Mobile_Pitch` | steel-4140 | 0.48 | 3.77 | 8.5 x 15.0 x 8.5 |
| `Vis_FHC_M5x18_Chape_Yaw` | `Visserie_Mobile_Yaw` | steel-4140 | 0.43 | 3.36 | 10.0 x 10.0 x 18.0 |
| `Vis_FHC_M5x12_Plaque_Cou_1` | `Visserie_Fixe_Yaw` | steel-4140 | 0.31 | 2.43 | 10.0 x 10.0 x 12.0 |
| `Vis_FHC_M5x12_Plaque_Cou_2` | `Visserie_Fixe_Yaw` | steel-4140 | 0.31 | 2.43 | 10.0 x 10.0 x 12.0 |
| `Vis_FHC_M5x12_Plaque_Cou_3` | `Visserie_Fixe_Yaw` | steel-4140 | 0.31 | 2.43 | 10.0 x 10.0 x 12.0 |
| `Vis_FHC_M5x12_Plaque_Cou_4` | `Visserie_Fixe_Yaw` | steel-4140 | 0.31 | 2.43 | 10.0 x 10.0 x 12.0 |
| `Vis_CHC_M4x10_OAKD_VESA_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.28 | 2.19 | 14.8 x 7.0 x 8.3 |
| `Vis_CHC_M4x10_OAKD_VESA_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.28 | 2.19 | 14.8 x 7.0 x 8.3 |
| `Vis_CHC_M4x8_Hub_Yaw_1` | `Visserie_Mobile_Yaw` | steel-4140 | 0.25 | 2.00 | 7.0 x 7.0 x 12.0 |
| `Vis_CHC_M4x8_Hub_Yaw_2` | `Visserie_Mobile_Yaw` | steel-4140 | 0.25 | 2.00 | 7.0 x 7.0 x 12.0 |
| `Vis_CHC_M4x8_Hub_Yaw_3` | `Visserie_Mobile_Yaw` | steel-4140 | 0.25 | 2.00 | 7.0 x 7.0 x 12.0 |
| `Vis_CHC_M4x8_Hub_Yaw_4` | `Visserie_Mobile_Yaw` | steel-4140 | 0.25 | 2.00 | 7.0 x 7.0 x 12.0 |
| `Vis_CHC_M4x8_Hub_Yaw_5` | `Visserie_Mobile_Yaw` | steel-4140 | 0.25 | 2.00 | 7.0 x 7.0 x 12.0 |
| `Vis_CHC_M4x8_Hub_Yaw_6` | `Visserie_Mobile_Yaw` | steel-4140 | 0.25 | 2.00 | 7.0 x 7.0 x 12.0 |
| `Vis_FHC_M4x10_Flanc_G_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.17 | 1.29 | 8.0 x 10.0 x 8.0 |
| `Vis_FHC_M4x10_Flanc_G_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.17 | 1.29 | 8.0 x 10.0 x 8.0 |
| `Vis_FHC_M4x10_Flanc_G_3` | `Visserie_Mobile_Pitch` | steel-4140 | 0.17 | 1.29 | 8.0 x 10.0 x 8.0 |
| `Vis_FHC_M4x10_Flanc_G_4` | `Visserie_Mobile_Pitch` | steel-4140 | 0.17 | 1.29 | 8.0 x 10.0 x 8.0 |
| `Vis_CHC_M3x12_Cou_Rotatif_1` | `Visserie_Mobile_Yaw` | steel-4140 | 0.16 | 1.23 | 5.5 x 5.5 x 15.0 |
| `Vis_CHC_M3x12_Cou_Rotatif_2` | `Visserie_Mobile_Yaw` | steel-4140 | 0.16 | 1.23 | 5.5 x 5.5 x 15.0 |
| `Vis_CHC_M3x12_Cou_Rotatif_3` | `Visserie_Mobile_Yaw` | steel-4140 | 0.16 | 1.23 | 5.5 x 5.5 x 15.0 |
| `Vis_CHC_M3x12_Cou_Rotatif_4` | `Visserie_Mobile_Yaw` | steel-4140 | 0.16 | 1.23 | 5.5 x 5.5 x 15.0 |
| `Vis_CHC_M3x12_Entretoise_G_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.16 | 1.23 | 5.5 x 15.0 x 5.5 |
| `Vis_CHC_M3x12_Entretoise_D_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.16 | 1.23 | 5.5 x 15.0 x 5.5 |
| `Vis_CHC_M3x12_Entretoise_G_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.16 | 1.23 | 5.5 x 15.0 x 5.5 |
| `Vis_CHC_M3x12_Entretoise_D_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.16 | 1.23 | 5.5 x 15.0 x 5.5 |
| `Vis_CHC_M3x10_Yaw_1` | `Visserie_Fixe_Yaw` | stainless-304 | 0.14 | 1.14 | 5.5 x 5.5 x 13.0 |
| `Vis_CHC_M3x10_Yaw_2` | `Visserie_Fixe_Yaw` | stainless-304 | 0.14 | 1.14 | 5.5 x 5.5 x 13.0 |
| `Vis_CHC_M3x10_Yaw_3` | `Visserie_Fixe_Yaw` | stainless-304 | 0.14 | 1.14 | 5.5 x 5.5 x 13.0 |
| `Vis_CHC_M3x10_Yaw_4` | `Visserie_Fixe_Yaw` | stainless-304 | 0.14 | 1.14 | 5.5 x 5.5 x 13.0 |
| `Vis_CHC_M3x10_Yaw_5` | `Visserie_Fixe_Yaw` | stainless-304 | 0.14 | 1.14 | 5.5 x 5.5 x 13.0 |
| `Vis_CHC_M3x10_Yaw_6` | `Visserie_Fixe_Yaw` | stainless-304 | 0.14 | 1.14 | 5.5 x 5.5 x 13.0 |
| `Vis_CHC_M3x10_Yaw_7` | `Visserie_Fixe_Yaw` | stainless-304 | 0.14 | 1.14 | 5.5 x 5.5 x 13.0 |
| `Vis_CHC_M3x10_Yaw_8` | `Visserie_Fixe_Yaw` | stainless-304 | 0.14 | 1.14 | 5.5 x 5.5 x 13.0 |
| `Vis_CHC_M3x10_Stator_Pitch_1` | `Visserie_Mobile_Yaw` | steel-4140 | 0.14 | 1.11 | 5.5 x 13.0 x 5.5 |
| `Vis_CHC_M3x10_Stator_Pitch_2` | `Visserie_Mobile_Yaw` | steel-4140 | 0.14 | 1.11 | 5.5 x 13.0 x 5.5 |
| `Vis_CHC_M3x10_Stator_Pitch_3` | `Visserie_Mobile_Yaw` | steel-4140 | 0.14 | 1.11 | 5.5 x 13.0 x 5.5 |
| `Vis_CHC_M3x10_Stator_Pitch_4` | `Visserie_Mobile_Yaw` | steel-4140 | 0.14 | 1.11 | 5.5 x 13.0 x 5.5 |
| `Vis_CHC_M3x10_Coque_Arriere_G_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.11 | 5.5 x 13.0 x 5.5 |
| `Vis_CHC_M3x10_Coque_Arriere_G_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.11 | 5.5 x 13.0 x 5.5 |
| `Vis_CHC_M3x10_Coque_Arriere_D_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.11 | 5.5 x 13.0 x 5.5 |
| `Vis_CHC_M3x10_Coque_Arriere_D_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.11 | 5.5 x 13.0 x 5.5 |
| `Vis_CHC_M3x10_Coque_Avant_G_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.11 | 5.5 x 13.0 x 5.5 |
| `Vis_CHC_M3x10_Coque_Avant_G_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.11 | 5.5 x 13.0 x 5.5 |
| `Vis_CHC_M3x10_Coque_Avant_D_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.11 | 5.5 x 13.0 x 5.5 |
| `Vis_CHC_M3x10_Coque_Avant_D_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.11 | 5.5 x 13.0 x 5.5 |
| `Body 212` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.11 | 5.5 x 5.5 x 13.0 |
| `Body 213` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.11 | 5.5 x 5.5 x 13.0 |
| `Vis_FHC_M4x8_Bride_Pitch_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.10 | 8.0 x 8.0 x 8.0 |
| `Vis_FHC_M4x8_Bride_Pitch_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.10 | 8.0 x 8.0 x 8.0 |
| `Vis_FHC_M4x8_Bride_Pitch_3` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.10 | 8.0 x 8.0 x 8.0 |
| `Vis_FHC_M4x8_Bride_Pitch_4` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.10 | 8.0 x 8.0 x 8.0 |
| `Vis_FHC_M4x8_Bride_Pitch_5` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.10 | 8.0 x 8.0 x 8.0 |
| `Vis_FHC_M4x8_Bride_Pitch_6` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.10 | 8.0 x 8.0 x 8.0 |
| `Vis_FHC_M4x8_Flanc_D_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.10 | 8.0 x 8.0 x 8.0 |
| `Vis_FHC_M4x8_Flanc_D_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.10 | 8.0 x 8.0 x 8.0 |
| `Vis_FHC_M4x8_Flanc_D_3` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.10 | 8.0 x 8.0 x 8.0 |
| `Vis_FHC_M4x8_Flanc_D_4` | `Visserie_Mobile_Pitch` | steel-4140 | 0.14 | 1.10 | 8.0 x 8.0 x 8.0 |
| `Goupille_3x14_Chape_Yaw_G` | `Visserie_Mobile_Yaw` | steel-4140 | 0.10 | 0.78 | 3.0 x 3.0 x 14.0 |
| `Goupille_3x14_Chape_Yaw_D` | `Visserie_Mobile_Yaw` | steel-4140 | 0.10 | 0.78 | 3.0 x 3.0 x 14.0 |
| `Vis_FHC_M3x12_Chape_Yaw_G_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.10 | 0.78 | 6.0 x 6.0 x 12.0 |
| `Vis_FHC_M3x12_Chape_Yaw_G_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.10 | 0.78 | 6.0 x 6.0 x 12.0 |
| `Vis_FHC_M3x12_Chape_Yaw_G_3` | `Visserie_Mobile_Pitch` | steel-4140 | 0.10 | 0.78 | 6.0 x 6.0 x 12.0 |
| `Vis_FHC_M3x12_Chape_Yaw_D_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.10 | 0.78 | 6.0 x 6.0 x 12.0 |
| `Vis_FHC_M3x12_Chape_Yaw_D_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.10 | 0.78 | 6.0 x 6.0 x 12.0 |
| `Vis_FHC_M3x12_Chape_Yaw_D_3` | `Visserie_Mobile_Pitch` | steel-4140 | 0.10 | 0.78 | 6.0 x 6.0 x 12.0 |
| `Vis_FHC_M3x10_Plaque_G_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.09 | 0.69 | 6.0 x 10.0 x 6.0 |
| `Vis_FHC_M3x10_Plaque_D_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.09 | 0.69 | 6.0 x 10.0 x 6.0 |
| `Vis_FHC_M3x10_Plaque_G_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.09 | 0.69 | 6.0 x 10.0 x 6.0 |
| `Vis_FHC_M3x10_Plaque_D_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.09 | 0.69 | 6.0 x 10.0 x 6.0 |
| `Vis_FHC_M3x10_EL05_Yaw_Bas_1` | `Visserie_Fixe_Yaw` | steel-4140 | 0.09 | 0.69 | 6.0 x 6.0 x 10.0 |
| `Vis_FHC_M3x10_EL05_Yaw_Bas_2` | `Visserie_Fixe_Yaw` | steel-4140 | 0.09 | 0.69 | 6.0 x 6.0 x 10.0 |
| `Vis_FHC_M3x10_EL05_Yaw_Bas_3` | `Visserie_Fixe_Yaw` | steel-4140 | 0.09 | 0.69 | 6.0 x 6.0 x 10.0 |
| `Vis_FHC_M3x10_EL05_Yaw_Bas_4` | `Visserie_Fixe_Yaw` | steel-4140 | 0.09 | 0.69 | 6.0 x 6.0 x 10.0 |
| `Vis_FHC_M3x8_Platine_OAKD_G_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.07 | 0.58 | 8.8 x 6.0 x 6.1 |
| `Vis_FHC_M3x8_Platine_OAKD_G_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.07 | 0.58 | 8.8 x 6.0 x 6.1 |
| `Vis_FHC_M3x8_Flanc_OAKD_G_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.07 | 0.58 | 6.0 x 8.0 x 6.0 |
| `Vis_FHC_M3x8_Flanc_OAKD_G_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.07 | 0.58 | 6.0 x 8.0 x 6.0 |
| `Vis_FHC_M3x8_Platine_OAKD_D_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.07 | 0.58 | 8.8 x 6.0 x 6.1 |
| `Vis_FHC_M3x8_Platine_OAKD_D_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.07 | 0.58 | 8.8 x 6.0 x 6.1 |
| `Vis_FHC_M3x8_Flanc_OAKD_D_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.07 | 0.58 | 6.0 x 8.0 x 6.0 |
| `Vis_FHC_M3x8_Flanc_OAKD_D_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.07 | 0.58 | 6.0 x 8.0 x 6.0 |
| `Goupille_3x10_Chape_Yaw_G_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.07 | 0.55 | 3.0 x 3.0 x 10.0 |
| `Goupille_3x10_Chape_Yaw_G_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.07 | 0.55 | 3.0 x 3.0 x 10.0 |
| `Goupille_3x10_Chape_Yaw_D_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.07 | 0.55 | 3.0 x 3.0 x 10.0 |
| `Goupille_3x10_Chape_Yaw_D_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.07 | 0.55 | 3.0 x 3.0 x 10.0 |
| `Body 222` | `Visserie_Mobile_Pitch` | steel-4140 | 0.07 | 0.55 | 6.0 x 8.0 x 6.0 |
| `Body 224` | `Visserie_Mobile_Pitch` | steel-4140 | 0.07 | 0.55 | 6.0 x 8.0 x 6.0 |
| `Goupille_3x8_Arbre_Pitch_G_1` | `Visserie_Mobile_Pitch` | steel-4140 | 0.06 | 0.44 | 3.0 x 8.0 x 3.0 |
| `Goupille_3x8_Arbre_Pitch_G_2` | `Visserie_Mobile_Pitch` | steel-4140 | 0.06 | 0.44 | 3.0 x 8.0 x 3.0 |
| `Body 214` | `Visserie_Mobile_Pitch` | steel-4140 | 0.05 | 0.42 | 3.8 x 3.8 x 12.0 |
| `Body 215` | `Visserie_Mobile_Pitch` | steel-4140 | 0.05 | 0.42 | 3.8 x 3.8 x 12.0 |
| `Body 216` | `Visserie_Mobile_Pitch` | steel-4140 | 0.05 | 0.42 | 3.8 x 3.8 x 12.0 |
| `Body 206` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | TPU 95A (calibre D-Bot) | 0.10 | 0.12 | 7.6 x 7.6 x 2.5 |
| `Body 207` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | TPU 95A (calibre D-Bot) | 0.10 | 0.12 | 7.6 x 7.6 x 2.5 |
| `Body 208` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | TPU 95A (calibre D-Bot) | 0.10 | 0.12 | 7.6 x 7.6 x 2.5 |
| `Aimant_S0301N_Coque_Avant_G` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 3.0 x 1.0 x 3.0 |
| `Aimant_S0301N_Coque_Arriere_G` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 3.0 x 1.0 x 3.0 |
| `Aimant_S0301N_Cache_Oreille_G_Av` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 3.0 x 1.0 x 3.0 |
| `Aimant_S0301N_Cache_Oreille_G_Ar` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 3.0 x 1.0 x 3.0 |
| `Aimant_S0301N_Coque_Avant_D` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 3.0 x 1.0 x 3.0 |
| `Aimant_S0301N_Coque_Arriere_D` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 3.0 x 1.0 x 3.0 |
| `Aimant_S0301N_Cache_Oreille_D_Av` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 3.0 x 1.0 x 3.0 |
| `Aimant_S0301N_Cache_Oreille_D_Ar` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 3.0 x 1.0 x 3.0 |
| `Aimant_S0301N_Joint_TempeG_Ar` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 1.0 x 3.0 x 3.0 |
| `Aimant_S0301N_Joint_TempeG_Av` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 1.0 x 3.0 x 3.0 |
| `Aimant_S0301N_Joint_ArcheG_Ar` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 1.0 x 3.0 x 3.0 |
| `Aimant_S0301N_Joint_ArcheG_Av` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 1.0 x 3.0 x 3.0 |
| `Aimant_S0301N_Joint_Sommet_Ar` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 1.0 x 3.0 x 3.0 |
| `Aimant_S0301N_Joint_Sommet_Av` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 1.0 x 3.0 x 3.0 |
| `Aimant_S0301N_Joint_ArcheD_Ar` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 1.0 x 3.0 x 3.0 |
| `Aimant_S0301N_Joint_ArcheD_Av` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 1.0 x 3.0 x 3.0 |
| `Aimant_S0301N_Joint_TempeD_Ar` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 1.0 x 3.0 x 3.0 |
| `Aimant_S0301N_Joint_TempeD_Av` | `Visserie_Mobile_Pitch` | steel-4140 | 0.01 | 0.06 | 1.0 x 3.0 x 3.0 |
| `Body 209` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | TPU 95A (calibre D-Bot) | 0.02 | 0.03 | 6.0 x 6.0 x 1.0 |
| `Body 210` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | TPU 95A (calibre D-Bot) | 0.02 | 0.03 | 6.0 x 6.0 x 1.0 |
| `Body 211` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | TPU 95A (calibre D-Bot) | 0.02 | 0.03 | 6.0 x 6.0 x 1.0 |
| `Cou_Rotatif_Yaw_PA12CF` | `root` | Unknown | 0.00 | 0.00 | 0.0 x 0.0 x 0.0 |
| `Coque_Avant_H2_A4_PA12CF` | `root` | Unknown | 0.00 | 0.00 | 0.0 x 0.0 x 0.0 |
