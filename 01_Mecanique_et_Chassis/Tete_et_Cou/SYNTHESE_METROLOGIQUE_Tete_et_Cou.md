---
type: synthese_cao
title: Synthese Metrologique et CAO - Tete et Cou D-Bot V2
subsystem: Tete_et_Cou
status: active
superseded_by: ""
cad_source: Tete_Cou_Master (PhysCAD)
cad_version: v2
updated: 2026-12-27
depends_on:
  - ./Audits/AUDIT_METROLOGIQUE_Tete_et_Cou.json
---

# Synthese Metrologique et CAO - Tete et Cou D-Bot V2

> **Statut** : Document de reference metrologique valide par extraction CAO PhysCAD (v0.9.48)  
> **Source de verite CAO** : `Tete_Cou_Master (PhysCAD)`  
> **Date de l'audit** : 2026-12-27T23:06:00.129316  
> **Fichier source** : `Exports_CAO_DBot_PhysCAD/02_Tete_et_Cou/Audits/AUDIT_METROLOGIQUE_Tete_et_Cou.json`  
> **Audits complementaires (`Audits/`)** : `AUDIT_CINEMATIQUE_Tete_et_Cou.json`, `AUDIT_ALIGNEMENT_Tete_et_Cou.json`

---

## 📑 Sommaire

1. [Vue d'Ensemble et Masses](#1-vue-densemble-et-masses)
2. [Dimensions Physiques Reelles](#2-dimensions-physiques-reelles)
3. [Nomenclature Complete Auditée](#3-nomenclature-complete-auditee)

---

## 1. Vue d'Ensemble et Masses

* **Masse totale assemblage `Tete_Cou_Master`** : **1.45 kg** (1454.17 g, inclut `Plaque_de_Cou_Interface_Ref` 100.32 g).
* **Masse nette ajoutee au robot (hors `Plaque_de_Cou_Interface_Ref` deja dans le Torse)** : **1.35 kg** (1353.85 g).
* **Volume total (composants hors OEM/keepouts)** : **962.95 cm3**.
* **Nombre d'entrees composants / instances** : **29**.
* **Centre de gravite global (CoM)** : X = **22.47 mm**, Y = **-0.08 mm**, Z = **88.86 mm**.

---

## 2. Dimensions Physiques Reelles

| Axe | Min (mm) | Max (mm) | Encombrement (mm) |
| :--- | :---: | :---: | :---: |
| **X (Avant/Arriere, visage +X)** | -74.42 | 123.65 | 198.07 |
| **Y (Gauche/Droite)** | -80.00 | 80.00 | 160.00 |
| **Z (Hauteur locale cou)** | -4.99 | 218.96 | 223.95 |

---

## 3. Nomenclature Complete Auditee

| Composant | Dossier | Materiau | Volume (cm3) | Masse (g) | BBox (X x Y x Z mm) |
| :--- | :--- | :--- | :---: | :---: | :---: |
| `EL05_RobStride` | `EL05_RobStride` | RobStride EL05 (calibre) | 29.11 | 228.46 | 49.7 x 49.6 x 47.0 |
| `EL05_RobStride` | `EL05_RobStride` | RobStride EL05 (calibre) | 29.11 | 228.46 | 49.7 x 47.0 x 49.6 |
| `Coque_Avant_H2_PA12CF` | `Coque_Avant_H2_PA12CF` | PA12-CF FDM (calibre D-Bot) | 248.82 | 139.34 | 109.7 x 151.2 x 223.9 |
| `Chape_Yaw_U_7075` | `03_Chape_Yaw_U_Pitch_7075` | aluminum-7075 | 44.82 | 125.94 | 54.0 x 71.0 x 55.0 |
| `Coque_Arriere_H2_PA12CF` | `Coque_Arriere_H2_PA12CF` | PA12-CF FDM (calibre D-Bot) | 205.83 | 115.27 | 88.4 x 151.2 x 191.5 |
| `Plaque_de_Cou_Interface_Ref` | `01_Plaque_de_Cou_Interface_Ref` | aluminum-7075 | 35.70 | 100.32 | 100.0 x 100.0 x 4.7 |
| `OAK_D_Pro_Simple` | `OAK_D_Pro_Simple` | Capteur OAK-D Pro (calibre datasheet) | 66.77 | 91.00 | 23.3 x 97.0 x 39.5 |
| `Visiere_Cyclope_PA12CF` | `root` | PA12-CF FDM (calibre D-Bot) | 135.88 | 76.09 | 125.3 x 160.0 x 56.8 |
| `ReSpeaker_XVF3800_Simple` | `ReSpeaker_XVF3800_Simple` | Capteur ReSpeaker XVF3800 1-up (calibre datasheet) | 34.75 | 50.00 | 106.0 x 106.0 x 13.0 |
| `Carter_Fixe_Yaw_7075` | `02_Palier_Yaw_Double6804_7075` | aluminum-7075 | 15.85 | 44.54 | 57.5 x 65.0 x 72.0 |
| `Hub_Pitch_G_7075` | `03_Chape_Yaw_U_Pitch_7075` | aluminum-7075 | 7.73 | 21.71 | 30.0 x 18.0 x 30.0 |
| `Anneau_TPU95A_4Cheminees_Affleurantes` | `Anneau_TPU95A_4Cheminees_Affleurantes` | TPU 95A (calibre D-Bot) | 15.26 | 18.32 | 106.0 x 106.0 x 19.6 |
| `Platine_OAKD_VESA_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 6.42 | 18.04 | 4.0 x 106.0 x 26.5 |
| `Roulement_6804_2RS_Yaw_Bas` | `02_Palier_Yaw_Double6804_7075` | Roulement 6804-2RS (calibre 18g) | 3.43 | 18.00 | 32.0 x 32.0 x 7.0 |
| `Roulement_6804_2RS_Yaw_Haut` | `02_Palier_Yaw_Double6804_7075` | Roulement 6804-2RS (calibre 18g) | 3.43 | 18.00 | 32.0 x 32.0 x 7.0 |
| `Roulement_6804_2RS_Pitch_G` | `03_Chape_Yaw_U_Pitch_7075` | Roulement 6804-2RS (calibre 18g) | 3.43 | 18.00 | 32.0 x 7.0 x 32.0 |
| `Roulement_6804_2RS_Pitch_D` | `03_Chape_Yaw_U_Pitch_7075` | Roulement 6804-2RS (calibre 18g) | 3.43 | 18.00 | 32.0 x 7.0 x 32.0 |
| `Support_Interne_ReSpeaker_PA12CF` | `root` | PA12-CF FDM (calibre D-Bot) | 31.33 | 17.55 | 152.4 x 127.7 x 7.0 |
| `Flanc_Pitch_G_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 5.84 | 16.40 | 79.4 x 4.0 x 36.5 |
| `Flanc_Pitch_D_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 5.84 | 16.40 | 79.4 x 4.0 x 36.5 |
| `Hub_Yaw_Double6804_7075` | `02_Palier_Yaw_Double6804_7075` | aluminum-7075 | 5.79 | 16.27 | 30.0 x 30.0 x 25.0 |
| `Patte_Fixation_Coque_G_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 5.36 | 15.05 | 34.0 x 23.5 x 25.0 |
| `Patte_Fixation_Coque_D_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 5.36 | 15.05 | 34.0 x 23.5 x 25.0 |
| `Traverse_Superieure_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 4.37 | 12.27 | 12.0 x 91.0 x 4.0 |
| `Hub_Pitch_D_7075` | `03_Chape_Yaw_U_Pitch_7075` | aluminum-7075 | 4.33 | 12.18 | 28.0 x 12.0 x 28.0 |
| `Montant_Couronne_G_PA12CF` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | PA12-CF FDM (calibre D-Bot) | 2.33 | 1.31 | 12.0 x 10.0 x 44.0 |
| `Montant_Couronne_D_PA12CF` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | PA12-CF FDM (calibre D-Bot) | 2.33 | 1.31 | 12.0 x 10.0 x 44.0 |
| `Entretoise_Avant_G_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 0.16 | 0.44 | 4.0 x 6.0 x 8.0 |
| `Entretoise_Avant_D_7075` | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | aluminum-7075 | 0.16 | 0.44 | 4.0 x 6.0 x 8.0 |
