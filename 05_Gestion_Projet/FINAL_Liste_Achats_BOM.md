---
type: bom
title: Liste des Achats (BOM Consolidée)
subsystem: Gestion_Projet
status: active
superseded_by: ""
updated: 2026-12-30
depends_on:
  - ../01_Mecanique_et_Chassis/Tete_et_Cou/DOSSIER_TECHNIQUE_Tete_et_Cou_D-Bot_V2.md
  - ../01_Mecanique_et_Chassis/Torse_et_Bassin/FINAL_BOM_Torse_et_Waist_D-Bot.md
  - ../01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Implantation_Interne_et_Ventilation_Torse_D-Bot.md
  - ../02_Electronique_et_Energie/STUDY_Implantation_Electrique_Globale_et_Arbitrages_Torse_Bassin_Membres.md
  - ../02_Electronique_et_Energie/Power_Distribution/STUDY_Dimensionnement_Batteries_Paniers_et_Mini_Onduleur_Logique.md
  - ./FINAL_Architecture_Master_V1_Hybride.md
---

# Liste des Achats (BOM Consolidée)


## 📑 Sommaire

- [**1. Visserie & Fixations (Hardware)**](#1-visserie--fixations-hardware)
  - [Quantités Requises (D-Bot + 2x RS-05)](#quantités-requises-d-bot--2x-rs-05)
  - [Liens d'Achat Recommandés](#liens-dachat-recommandés)
  - [Inserts Filetés (Heat-set)](#inserts-filetés-heat-set)
  - [Reliquat Tête & Cou V2 (À Commander / Stock Aimants)](#reliquat-tête--cou-v2-à-commander--stock-aimants)
  - [Roulements & Paliers Structuraux (Articulations)](#roulements--paliers-structuraux-articulations)
  - [Accouplements à Bride (Pour moteurs QDD plats RS-02 / RS-00)](#accouplements-à-bride-pour-moteurs-qdd-plats-rs-02--rs-00)
- [**2. Moteurs & Actionneurs (Par Phase & Bilan Global)**](#2-moteurs--actionneurs-par-phase--bilan-global)
  - [Bilan Synthétique des Moteurs : Acquis vs Reste à Acheter](#bilan-synthétique-des-moteurs--acquis-vs-reste-à-acheter)
  - [Phase 1 : Tête / Torse (Aucun Moteur Additionnel)](#phase-1--tête--torse-aucun-moteur-additionnel)
  - [Phase 2 : Premier Bras (6 DOF)](#phase-2--premier-bras-6-dof)
  - [Phase 3 : Deuxième Bras (6 DOF identiques)](#phase-3--deuxième-bras-6-dof-identiques)
  - [Phase 4 : Jambes (12 DOF)](#phase-4--jambes-12-dof)
  - [Phase 5 : Mains (16 DOF — 8 par main)](#phase-5--mains-16-dof--8-par-main)
  - [Autres Composants Électroniques](#autres-composants-électroniques)
- [**3. Électronique & Cerveau (Détail Phase 1 & 2)**](#3-électronique--cerveau-détail-phase-1--2)
  - [Électronique de Contrôle](#électronique-de-contrôle)
  - [Capteurs d'Équilibre (Phase 4)](#capteurs-déquilibre-phase-4)
  - [Sécurité & Gestion d'Énergie (Power Management)](#sécurité--gestion-dénergie-power-management)
  - [Interface CAN & Perception](#interface-can--perception)
- [**4. Infrastructure & Connexion**](#4-infrastructure--connexion)
- [**5. Consommables & Outils**](#5-consommables--outils)
  - [Consommables d'Impression 3D & Assemblage](#consommables-dimpression-3d--assemblage)
  - [Outillage à Main & Métrologie](#outillage-à-main--métrologie)
  - [Machines & Outillage d'Atelier (Débit, Perçage & Préparation CNC)](#machines--outillage-datelier-débit-perçage--préparation-cnc)
  - [Stock Atelier — Kit Prototypage Arduino UNO R4 WiFi (Hors Robot Embarqué)](#stock-atelier--kit-prototypage-arduino-uno-r4-wifi-hors-robot-embarqué)

---

## 1. Visserie & Fixations (Hardware)
**Stratégie** : Utilisation de vis **DIN 912 (Tête Cylindrique)** en Acier Inoxydable A4/A2 pour l'électronique, carénages et fraisées, et **Acier 12.9 Geomet** (anti-corrosion zinc-lamellaire) / **Acier 12.9 Noir** pour les axes moteurs et traversées de force.

> [!NOTE]
> **Lot Visserie Bricovis Black Friday (`✅ Validé / Commandé le 23/11/2026`)** : Commande groupée couvrant la visserie Torse/Waist/Bassin + stock membres/mains : `TCHC DIN 912 Acier 12.9 Geomet` (`M4x12` x50, `M4x16` x100, `M4x20` x25, `M4x25` x25, `M4x30` x15, `M5x16` x30, `M5x20` x15, `M5x25` x15), `Acier 12.9 Noir` (`M4x14` x20, `M5x35` x10, `M5x70` x10, `M5x80` x6), `Inox A4/A2` (`M2.5x14` x15, `M3x6` x50, `M3x8` x100, `M3x10` x100, `M3x12` x50, `M4x18` x15, `M5x50` x15), `Tête Basse DIN 7984` (`M3x12 A2` x20, `M4x25 8.8 Zingué` x35), `FHC DIN 7991 A4` (`M3x8` x20, `M4x30` x20, `M5x18` x10, `M5x25` x15), `STHC DIN 913 A4` (`M3x4` x20), `Nord-Lock NL4 Delta-Protekt KL100` (x50 paires), `Nylstop DIN 985 A4` + `Écrous DIN 934 A2` + `Rondelles DIN 125A A4` (`M2.5/M3/M4/M5`), et `Goupilles rectifiées m6 DIN 7` (`Ø 2x6 A4` x50, `Ø 3x14 A1` x10). **Reste hors Bricovis** : `4x Entretoises Nylon M2.5 H=3mm`, `8x Axes inox 3x55 mm` et roulements `2RS` *(les aimants `S-08-03-N` sont déjà en stock atelier : `40 pcs` achetées le `31/05/2026`, facture Supermagnete `10-677395` ; `6x Aimants N52 + 6x Disques` annulés)*.

### Quantités Requises (D-Bot + 2x RS-05)
| Type | Diamètre | Longueur | Quantité Est. | Usage |
| :--- | :--- | :--- | :--- | :--- |
| **Vis CHC** | M2.5 | 14mm (Inox A2) | 4 (+ stock 10) | Fixation traversante IMU Torse (SparkFun BMI270) sur colonne 5 mm |
| **Écrous Nylstop** | M2.5 | DIN 985 (Inox) | 4 (+ stock 10) | Blocage anti-vibrations IMU Torse flanc gauche |
| **Entretoises Nylon** | M2.5 | H = 3,0 mm (Øext 5 mm) | 4 (+ stock 10) | Isolation électrique diélectrique PCB IMU vs Alu 7075-T6 |
| **Rondelles plates** | M2.5 | DIN 125A (Inox) | 4 (+ stock 10) | Rondelles d'assise sous écrous Nylstop M2,5 |
| **Goupilles cylindriques** | Ø 3,0 mm | 14 mm (ISO 8734 m6, McMaster `91585A374`) | 4 (+ stock 2 = 6) | Positionnement positif absolu 0,005 mm sandwich colonne Carré 80×80 mm (Z=±40 mm, Y=±40 mm) — Jonction coupe droite 100 mm |
| **Vis CHC** | M3 | 6mm - 12mm | ~240 | Fixations électroniques, caches, small motors |
| **Vis FHC** | M3 | 8 mm (ISO 10642 / DIN 7991, Inox 18-8, McMaster `92125A128`) | 4 (+ stock 6) | Fixation `EL05 (RS-05)` / `Cou - Tube collet` sur `Plaque_de_Cou_7075` |
| **Vis CHC** | M3 | 10 mm (DIN 912, Inox 18-8, McMaster `91292A113` / 316 `92290A113`) | 6 *(6/6 modélisées : 1 occ. multi-corps `v13` / 6 occ. `v14`)* (+ stock 10) | Fixation directe Rotor RS-06 ➔ Moyeu Sandwich Waist (6 perçages sur PCD Ø 24 mm) |
| **Vis CHC Tête Basse** | M3 | 12 mm (DIN 7984, Inox 18-8, McMaster `92855A313`) | 8 *(8/8 modélisées : 1 occ. multi-corps `v13` / 8 occ. `v14`)* (+ stock 10) | Fixation directe Stator RS-06 ➔ Traverse Renfort Bassin (Option 1 Validée, air gap 1,48 mm) |
| **Vis CHC** | M4 | 10mm - 15mm | ~160 | Structure principale, moteurs RS-01-RS-04 |
| **Vis CHC** | M4 | 14 mm (DIN 912, Acier cl. 12.9 Noir, McMaster `91290A150`) | 4 (+ stock 10) | Fixation pied `Corniere_Basse_7075` ➔ `Waist_Plate_7075` (`Z = 1043,5 mm`) |
| **Vis CHC** | M4 | 16 mm (DIN 912, Inox 316, McMaster `92290A154`) | 4 (+ stock 10) | Brides étagées en L `RB8016` sur Traverse (`4x`) *(les `4x` de la Plaque de Cou ➔ Équerres cou passent en `FHC M4 x 16`)* |
| **Vis FHC** | M4 | 16 mm (DIN 7991 / ISO 10642, Inox A2 `92125A196` / Acier 10.9 `91294A196`) | 4 | Fixation affleurante `Plaque_de_Cou_7075` ➔ Équerres cou (`f5748`, `0,00 mm` sous `Cou_Rotatif_Yaw_PA12CF`) |
| **Vis CHC** | M4 | 16 mm (DIN 912, Inox 18-8, McMaster `91292A118` / Acier zingué cl. 8.8 `90128A214`) | 2 (`91292A118`) + 16 (`90128A214`) | Cornières hautes ➔ Ceinture (`2x` `91292A118`) + Zone mince Brides `v87` Épaules & Hanches ➔ stators `RS-04` (`8+8 = 16x` `90128A214` en `Torse-123 v54_assainissement v13`) |
| **Vis CHC** | M4 | 18 mm (DIN 912, Inox 316, McMaster `92290A161`) | 7 (+ stock 8) | `Support Batterie Central` (`3x` : 2 colonne + 1 pincement arrière `v60`) & pied `Plastron_Ventral_Torse` / Waist (`4x`) |
| **Goupille rapide** | Ø 4,0 mm | 18 mm (Inox, tête compacte `Ø 5,3 × 3,0 mm`) | 1 | `Goupille_Verrou_M4` (`Verrou_Batteries_Arriere` Option B2 `Opt4b_17h_8n`, `v60`) |
| **Vis CHC** | M4 | 20 mm (DIN 912, Inox 316, McMaster `92290A168`) | 10 (+ stock 15) | `Waist_Plate_7075`, `Equerre waist`, `Plastron` & `Cou` (`Z = 1038..1459 mm`) |
| **Vis CHC** | M4 | 25 mm (DIN 912, Inox 18-8, McMaster `91292A122`) | 14 (+ stock 10) | Fixation ceinture alu 3 mm / cornières (6x) + Traversée transversale Y des 4 Montants `20x20` Pont de Hanches `v54_assainissement v13` (8x) |
| **Vis CHC Tête Basse** | M4 | 25 mm (DIN 7984, Inox 18-8, McMaster `92855A422`) | 22 (+ stock 10) | Zone épaisse `18,2 mm` Brides `v87` sur stators `RS-04` : Épaules (`10x`) + Hanches (`12x` en `Torse-123 v54_assainissement v13`) |
| **Vis CHC** | M4 | 30 mm (DIN 912, Inox 18-8, McMaster `91292A130` / Acier 12.9 `91290A180`) | 2 (+ stock 10) | Fixation supérieure des 2 cornières hautes sur Hub Bride Épaule `18,2 mm` |
| **Vis FHC** | M4 | 30 mm (ISO 10642, Inox 18-8, McMaster `92125A220`) | 8 (+ stock 10) | Vissage des `2x semelle éclisse` ➔ `2x Insert` 15° (`Z = 1314,5..1366,2 mm`) |
| **Rondelles Nord-Lock** | M4 | Paire NL4 anti-vibration (McMaster `91812A252`) | 44 (+ stock 10) | Torse (`24x` : brides épaules `18`, cornières hautes `2`, cornières basses `4`) + Hanches Pont de Hanches (`20x` en `Torse-123 v54_assainissement v13`) |
| **Écrous Nylstop** | M4 | DIN 985 (Inox 18-8, McMaster `93625A150`) | 36 (+ stock 15) | Torse (`28x`) + Pont de Hanches montants `20x20` (`8x`) en `Torse-123 v54_assainissement v13` |
| **Rondelles plates** | M4 | DIN 125A (Inox 18-8, McMaster `93475A230`) | 56 (+ stock 20) | Torse (`44x`) + Pont de Hanches (`12x`) en `Torse-123 v54_assainissement v13` |
| **Aimants Néodyme N45 (Trappe Batterie Dorsale)** | Ø 8 mm × 3 mm (`S-08-03-N`, Supermagnete) | 4 paires (**8 pcs**) + **32 en stock** | **✅ Achetés et en stock atelier (`40` pcs, facture `10-677395` du `31/05/2026`)** | Maintien magnétique sans outil de `Trappe_Batteries_Magnetique` (`Carenage_Dorsal_Arriere`, + `2` ergots anti-cisaillement) ; **32 pcs disponibles en stock pour usage alternatif** (trappes, capots, gabarits). *Remplace les `6x 5862K12` + `6x 91090A102` (achats annulés).* |
| ~~Aimants Néodyme N52 / Disques~~ | ~~Ø 10 mm (`5862K12` + `91090A102`)~~ | 0 | **❌ Annulés (`27/12/2026`)** | Remplacés par `8x S-08-03-N` déjà en stock atelier |
| **Vis FHC** | M5 | 18 mm (DIN 7991, 90°, Inox 18-8, McMaster `92125A213`) | 4 (+ stock 6) | Liaison `Traverse_Renfort_Bassin` ➔ `4x Inserts Hanche Haut` (Pont de Hanches `Torse-123 v54_assainissement v13`) |
| **Vis CHC** | M5 | 20 mm (DIN 912, Inox 316, McMaster `92290A242`) | 4 (+ stock 6) | Liaison `Selle de Pont Pelvis` ➔ `4x Inserts Hanche Bas` (Pont de Hanches `Torse-123 v54_assainissement v13`) |
| **Vis FHC** | M5 | 25 mm (DIN 7991, 90°, Inox 316, McMaster `92125A230`) | 4 (+ stock 10) | Fixation Traverse Renfort Bassin ➔ Bâti Pelvis PA12-CF (affleurantes à 0,0 mm) |
| **Vis CHC Noir** | M5 | 25 mm (ISO 4762, Inox 18-8 Noir, McMaster `90348A023`) | 4 (+ stock 6) | Traversées sandwich `colonne` + `semelles éclisses` (`Z = 1295,3` & `1385,3 mm`) |
| **Vis CHC** | M5 | 35 mm (DIN 912, Acier 12.9, McMaster `91290A661`) | 4 (+ stock 6) | Assemblage interne caisson `Selle de Pont Pelvis` (semelle 12 mm + joues 10 mm) |
| **Vis FHC** | M5 | 50 mm (DIN 7991 / ISO 10642, Inox A2/A4) | 4 | Fixation affleurante `Plaque_de_Cou_7075` ➔ `Cou - Tube collet` & `Plastron_Ventral_Torse` (`f5736`, remplace les `6x CHC M5x50 91290A242`) |
| **Vis CHC** | M5 | 70 mm (DIN 912, Acier 12.9, McMaster `91290A272`) | 4 (+ stock 4) | Traversée verticale `Brides Épaules` ➔ `Tube transverse 60x60` (Épaules uniquement) |
| **Vis CHC** | M5 | 80 mm (DIN 912, Acier 12.9, McMaster `91290A276`) | 2 (+ stock 4) | Bridage vertical `Selle de Pont` ➔ `Tube 60x60 L=46,33 mm` ➔ `Bossages Brides Hanches` (`v54_assainissement v13`) |
| **Écrous Nylstop** | M5 | DIN 985 (Inox 18-8, McMaster `93625A200`) | 6 *(+8 `90631A113`)* | Pont de Hanches (`4x M5x35` + `2x M5x80` = 6x `93625A200`) |
| **Écrous frein / hex** | M5 | DIN 985 / DIN 934 (Inox 18-8, McMaster `90631A113`) | 8 *(+4 pelvis)* | Sandwich colonne (`4x`) + traverses épaules (`4x`) en `Torse-123 v54_assainissement v13` |
| **Rondelles plates** | M5 | DIN 125A (Inox 18-8, McMaster `93475A240`) | 32 (+ stock 20) | Torse (`16x`) + Pont de Hanches (`16x`) en `Torse-123 v54_assainissement v13` |
| **Vis CHC** | M5 | 12mm - 20mm | ~32 | Autres grosses articulations & jambes |
| **Écrous/Rondelles** | M3/M4/M5 | - | ~150 de chaque | - |

### Liens d'Achat Recommandés
*   **Protorx (France)** : [Lien vers Boîtes M3/M4 Inox](https://www.protorx.com) - *Idéal pour un stock propre*.
*   **Vis-Express** : [Lien vers M4 DIN 912 Inox A2](https://www.vis-express.fr) - *Livraison rapide*.
*   **ScrewsAndMore** : [Lien vers Assortiment 400pcs](https://www.screwsandmore.de) - *Rapport quantité/prix*.

> **Conseil** : Achetez un kit "Build Complet" (1225pcs M2-M5) pour avoir du stock, et complétez avec des sachets de 50 vis M4 Acier 12.9 pour les moteurs.

### Inserts Filetés (Heat-set)
*   **Marque Recommandée** : **Ruthex** (ou CNC Kitchen).
*   **Modèle** : RX-M3x5.7 (M3) et versions "Longues" pour M4.
*   **Pourquoi ?** Les moletages opposés offrent la meilleure résistance à l'arrachement dans le PETG-CF.
*   **Acheter chez** : [3DJake France](https://www.3djake.fr) ou Amazon.

### Reliquat Tête & Cou V2 (À Commander / Stock Aimants)

Synthèse directe depuis la Section 7 de [DOSSIER_TECHNIQUE_Tete_et_Cou_D-Bot_V2.md](../01_Mecanique_et_Chassis/Tete_et_Cou/DOSSIER_TECHNIQUE_Tete_et_Cou_D-Bot_V2.md) (`Tete_Cou_Master v2`, `894` features, `restic 28f47a6c` — `85` vis au total dont `33` déjà en stock Bricovis) :

| Catégorie | Référence / Dimension | Qté Requise | Statut | Affectation Tête & Cou V2 |
| :--- | :--- | :---: | :--- | :--- |
| **Vis CHC** | `M2 x 10` (Inox `A2`, `DIN 912`) | `3` | **À commander** | Fixation PCB nu `ReSpeaker XVF3800` -> `3x RX-M2x4.0` |
| **Vis CHC** | `M4 x 8` (Acier `12.9`, `DIN 912`) | `6` | **À commander** | `Hub_Yaw` -> rotor `EL05_Yaw` (`PCD Ø 24.0 mm`) |
| **Vis CHC** | `M4 x 10` (Inox `A2`/`12.9`, `DIN 912`) | `2` | **À commander** | `OAK-D Pro` VESA `75 mm` -> `Platine_OAKD_VESA_7075` |
| **Vis CHC** | `M5 x 10` (Acier `12.9`, `DIN 912`) | `1` | **À commander** | `Arbre_Pitch_G` -> `Bride_Rotor_Pitch_G` |
| **Vis FHC** | `M3 x 10` (Inox `A4`, `DIN 7991`) | `8` | **À commander** | `4x EL05_Yaw` bas + `4x Plaque_Fixation_Coque` |
| **Vis FHC** | `M3 x 12` (Inox `A4`/`10.9`, `DIN 7991`) | `6` | **À commander** | `Semelle_Chape_Yaw` -> `Joue_Pitch_G/D` (`3`/côté) |
| **Vis FHC** | `M4 x 8` (Acier `10.9`/`A4`, `DIN 7991`) | `10` | **À commander** | `6x Bride_Rotor_Pitch_G` + `4x Flanc_Pitch_D` |
| **Vis FHC** | `M4 x 10` (Acier `10.9`/`A4`, `DIN 7991`) | `4` | **À commander** | `Flanc_Pitch_G` -> `Arbre_Pitch_G` |
| **Vis FHC** | `M5 x 50` (Inox `A4`/`10.9`, `DIN 7991`) | `4` | **À commander** | `Plaque_de_Cou_7075` -> `Plastron_Ventral_Torse` (affleurantes ; `Tete_Cou_Master` affiche des vis courtes `M5x12` sans plastron) |
| **Goupilles `ISO 8734`** | `Ø 3 x 8 mm` (`m6`, acier trempé) | `2` | **À commander** | `Bride_Rotor_Pitch_G` <-> `Arbre_Pitch_G` |
| **Goupilles `ISO 8734`** | `Ø 3 x 10 mm` (`m6`, acier trempé) | `4` | **À commander** | `Semelle_Chape_Yaw` <-> `Joue_Pitch_G/D` |
| **Inserts Ruthex** | `RX-M2x4.0` (`OD 3.2 mm`) | `3` | **À commander** | `Pont_Support_ReSpeaker_PA12CF` (`Ø 3.20 x 6.0 mm`) |
| **Inserts Ruthex / std** | `M3 x 5.7 mm` *(vérifier `OD 4.6` vs `5.0 mm`)* | `4` | **À commander** | `Cou_Rotatif_Yaw_PA12CF` (STL actuel `Ø 4.60 mm` ; passer à `Ø 4.00 mm` si `RX-M3x5.7` standard) |
| **Roulements** | `6804-2RS` (`20 x 32 x 7 mm`) | `4` | **À vérifier / commander** | `2x` double palier Yaw + `2x` Pitch |
| **Mousse acoustique** | Disques réticulés `Ø 8.0 x 2.5 mm` (`30-45 PPI`) | `4` | **À commander** | Logements supérieurs des `4` cheminées `TPU` |
| **Câbles USB-C coudés** | `90 deg` caméra (`1x`) + `90 deg` profil plat `<= 10 mm` audio (`1x`) | `2` | **À commander** | `OAK-D Pro` (sous nez) + `ReSpeaker` (`-X` arrière) |
| **Aimants néodyme** | `S-03-01-N` (`Ø 3 x 1 mm`, Supermagnete `10-677395`) | `18` | **En stock (`30 -> 12` rest.)** | `8x` caches d'oreilles + `10x` joint haut coques |

*Déjà en stock Bricovis pour Tête & Cou V2 (`33` vis + `2` goupilles)* : `22x CHC M3x10`, `8x CHC M3x12`, `10x FHC M3x8`, `1x FHC M5x18`, `2x` goupilles `Ø 3x14 mm` (`91585A374`).

### Roulements & Paliers Structuraux (Articulations)
Pour un ratio Moment/Poids optimal en montage de type "Chape", fuyez les roulements standards (60xx) beaucoup trop profonds et lourds. Utilisez les séries *67xx*, *68xx* ou rouleaux croisés :
*   **Pour la Liaison Waist Yaw (Taille) : Roulement à Rouleaux Croisés RB8016 UU (ou CRBH 8016 UU)**
    *   *Fabricant & Statut* : **EFANT Precision Bearings (✅ Reçu & Contrôlé Métrologie le 15/09/2026, Rapport N° 01)**.
    *   *Dimensions Réelles Contrôlées* : 80 mm (d = 79,996 mm) × 120 mm (D = 119,995 mm) × 16 mm (B = 15,965 mm).
    *   *Précision & Capacité* : Faux-rond radial/axial Kia/Sia = 0,003 mm (3 µm, Classe P4/P2), Moment de renversement statique M0 ~ 520 N.m (Sf = 2,36 face aux 220 N.m dynamiques max), charge axiale Ca = 22 kN, radiale Cr = 15 kN.
*   **Pour le Moteur RS-04 (Hanches/Genoux) : 6807-2RS**
    *   *Dimensions* : 35 mm (Int) × 47 mm (Ext) × 7 mm (Ép).
    *   *Masse & Capacité* : ~30g, Capacité radiale **4.8 kN** (~480 kg). Le large diamètre interne permet de passer vos câbles XT30 et CAN !
*   **Pour le Moteur RS-03 (Cou/Chevilles) : 6705-2RS**
    *   *Dimensions* : 25 mm (Int) × 32 mm (Ext) × 4 mm (Ép).
    *   *Masse* : ~11g, hyper léger.
> [!CAUTION]
> **Joints 2RS Obligatoires** : Achetez exclusivement des versions "2RS" (Joints d'étanchéité en caoutchouc). Vos pièces en PA12-CF vont générer une fine poussière de carbone très abrasive qui détruira des roulements métalliques ouverts (ZZ) en quelques heures.

### Accouplements à Bride (Pour moteurs QDD plats RS-02 / RS-00)
Pour réaliser le découplage des efforts et reproduire une cinématique de type "Spline Coupling" (voir Doc 23), voici les références industrielles compatibles avec la face plate des moteurs Robstride.

*   **KTR BoWex FLE-PA (La solution industrielle idéale)** : Accouplement à denture avec bride en nylon. Conçu pour se visser sur des volants plats. Encaisse des couples monstrueux, autorise le glissement axial et le désalignement.
    *   *Acheter chez* : [KTR France (Catalogue Direct)](https://www.ktr.com/fr/produits/details/produits/accouplements/accouplements-a-frette/bowex-fle-pa/)
*   **Douilles Cannelées à Embase (La mécanique rigide)** : Flanged Spline Nuts. Création d'une liaison coulissante (Spline) pure 100% métallique. Idéal pour un démontage rapide.
    *   *Acheter chez* : [MISUMI Europa (Série Arbres et Douilles cannelés)](https://www.misumi-europe.com/fr/vona2/mech_design/M0100000000/M0103000000/M0103030000/)
*   **Moyeu à Bride Rigide (La méthode de prototypage rapide)** : Rigid Flange Shaft Coupling. Permet de créer un arbre cylindrique classique à partir des 6 trous M4 du RS-02. Vous pouvez ensuite utiliser un accouplement Oldham ou flector standard du commerce.
    *   *Où trouver* : Amazon France, Boutiques CNC / Modélisme (Cherchez `Flange Coupling Connector`).

> **Astuce d'intégration** : Le cercle de perçage (Bolt Circle) du RS-02 n'est pas standardisé pour ces composants. Prévoyez d'imprimer en 3D ou de découper au laser une **plaque d'adaptation (Adapter Plate)** de 3 à 5 mm d'épaisseur pour lier les trous du moteur à ceux de l'accouplement acheté.

---

## 2. Moteurs & Actionneurs (Par Phase & Bilan Global)

### Bilan Synthétique des Moteurs : Acquis vs Reste à Acheter

> [!IMPORTANT]
> **100 % des actionneurs principaux acquis (`27 / 27` RobStride reçus, `0` reste à acheter)** : Avec la réception du dernier lot (**`2× RS-10P` Option B**, **`1× RS-02`** et **`1× RS-00`**), la motorisation complète des 27 DOF principaux — ainsi que des 16 servomoteurs Feetech des deux mains D-Hand (`43 / 43` actionneurs au total) — est désormais physiquement en stock. L'Option B (**`RS-10P` en Supination Avant-bras**) est définitivement retenue (`+55 g/bras`, soit `22,43 kg` de moteurs RobStride au total).

| Modèle Moteur | Emplacements / Fonctions retenues | Total Requis | Acquis / Reçus | Reste à Acheter |
| :--- | :--- | :---: | :---: | :---: |
| **Robstride RS-06** | Taille (Waist Yaw) | 1 | **1 (`✅ Acheté & Monté`)** | **0** |
| **Robstride RS-05 (`EL05`)** | Cou rotatif (Pan `Torse-123` + Tilt `02_Tete_et_Cou`) | 2 | **2 (`✅ Achetés & Montés`)** | **0** |
| **Robstride RS-04** | Épaules Pitch (2) + Genoux (2) + Hanches Pitch (2) | 6 | **6 (`✅ 100 % Reçus : 2 Épaules P + 2 Hanches P + 2 Genoux`)** | **0** |
| **Robstride RS-03** | Épaules Roll (2) + Coudes Pitch (2) + Hanches R/Y (4) + Chevilles (4) | 12 | **12 (`✅ 100 % Reçus : 2 Épaules R + 2 Coudes P + 4 Hanches R/Y + 4 Chevilles`)** | **0** |
| **Robstride RS-02** | Épaules Yaw (2) *(Option A Std supination non retenue)* | 2 | **2 (`✅ 100 % Reçus : Épaules Yaw Bras 1 & 2`)** | **0** |
| **Robstride RS-10P** | Supinations Avant-bras (2) — **Option B retenue** *(Ø 57 × 59,1 mm, 42 Nm pic, 25:1, 460 g)* | 2 | **2 (`✅ 100 % Reçus : Supination Bras 1 & 2`)** | **0** |
| **Robstride RS-00** | Poignets Pitch (2) | 2 | **2 (`✅ 100 % Reçus : Poignets Pitch Bras 1 & 2`)** | **0** |
| **TOTAL ROBSTRIDE** | **Corps complet bipède (27 DOF)** | **27** | **27 (`100 % — ✅ Tous Reçus`)** | **0 moteur** |
| **Feetech STS3250** | Flexion puissance des 5 doigts (mains D-Hand) | 10 | 10 (**✅ Achetés**) | **0** (5 par main, 100% complet) | **0** (5 par main, 100% complet) |
| **Feetech HL-3915** | Opposition pouce + Abduction + Curl palmaire | 6 | 6 (**✅ Achetés**) | **0** (3 par main, 100% complet) | **0** (3 par main, 100% complet) |
| **TOTAL FEETECH** | **2 mains complètes D-Hand (16 DOF)** | **16** | **16** | **0 (Complet)** | **0 (Complet)** |

---

### Phase 1 : Tête / Torse (Aucun Moteur Additionnel)
*   Cou (2× RS-05) et Taille (1× RS-06) : **100% acquis et montés**.
*   Focus sur les capteurs, structure usinée et intégration électronique.

### Phase 2 : Premier Bras (6 DOF)
| Modèle | Quantité | Couple (Peak) | Usage | Statut |
| :--- | :--- | :--- | :--- | :--- |
| **Robstride RS-04** | 1 | **120 Nm** | Épaule Pitch (Force levage frontal) | **✅ Acheté** |
| **Robstride RS-03** | 2 | **60 Nm** | Épaule Roll (1) + Coude Pitch (1) | **✅ Achetés** |
| **Robstride RS-02** | 1 | **17 Nm** | Épaule Yaw | **✅ Acheté** |
| **Robstride RS-00** | 1 | **14 Nm** | Poignet Pitch | **✅ Acheté** |
| **Robstride RS-10P** *(Option B retenue)* | 1 | **42 Nm** | Supination Avant-bras *(Ø 57 × 59,1 mm, 25:1, compact)* | **✅ Reçu** |

> **Jalon Phase 2** : **100 % du premier bras acquis (6 DOF / 6)** — l'ensemble des 6 moteurs RobStride requis (`1× RS-04`, `2× RS-03`, `1× RS-02`, `1× RS-10P`, `1× RS-00`) est en stock.

### Phase 3 : Deuxième Bras (6 DOF identiques)
| Modèle | Quantité | Couple (Peak) | Usage | Statut |
| :--- | :--- | :--- | :--- | :--- |
| **Robstride RS-04** | 1 | **120 Nm** | Épaule Pitch | **✅ Acheté** |
| **Robstride RS-03** | 2 | **60 Nm** | Épaule Roll (1) + Coude Pitch (1) | **✅ 100% Achetés (2/2)** |
| **Robstride RS-02** | 1 | **17 Nm** | Épaule Yaw | **✅ Reçu** |
| **Robstride RS-00** | 1 | **14 Nm** | Poignet Pitch | **✅ Reçu** |
| **Robstride RS-10P** *(Option B retenue)* | 1 | **42 Nm** | Supination Avant-bras *(Ø 57 × 59,1 mm, 25:1, compact)* | **✅ Reçu** |

> **Jalon Historique Phase 3** : **100 % du deuxième bras acquis (6 DOF / 6) et 100 % des 27 moteurs RobStride du robot reçus !** Avec la réception du dernier lot (`2× RS-10P`, `1× RS-02`, `1× RS-00`), l'intégralité de la motorisation principale (`27 / 27`) et des mains (`16 / 16` Feetech) est disponible en atelier.

### Phase 4 : Jambes (12 DOF)
| Modèle | Quantité | Couple (Peak) | Usage | Statut |
| :--- | :--- | :--- | :--- | :--- |
| **Robstride RS-04** | 4 | **120 Nm** | Hanches Pitch (2) + Genoux (2) | **✅ 100% Achetés (4/4)** |
| **Robstride RS-03** | 4 | **60 Nm** | Hanches Roll (2) + Hanches Yaw (2) | **✅ 100% Achetés (4/4)** |
| **Robstride RS-03** | 4 | **60 Nm** | Chevilles Pitch+Roll (**2× par cheville**, cardan + bielles) | **✅ 100% Achetés (4/4)** |

> **Jalon Historique Phase 4** : **100% de la motorisation des membres inférieurs (12 DOF sur 12) est désormais acquise !** Les 12 actionneurs RobStride haute puissance requis pour les hanches, genoux et chevilles sont achetés.

> **Note Architecture Cheville** : Cardan DIN 808 + 2× RS-03 par cheville (différentiel Pitch/Roll). Voir [Étude Cheville](../01_Mecanique_et_Chassis/Jambes_et_Pieds/STUDY_Cheville_Cardan.md).

### Phase 5 : Mains (16 DOF — 8 par main)
Le système D-Hand Hybrid Premium nécessite des servomoteurs performants, une quincaillerie de haute précision pour le passage des tendons, des capteurs tactiles magnétiques 3 axes (eFlesh) et des consommables spécifiques. Les quantités indiquées ci-dessous correspondent au **robot complet (2 mains)**.

#### 5.1 Motorisation & Alimentation
| Composant | Modèle | Quantité | Note |
| :--- | :--- | :---: | :--- |
| **Servo de Force (flexion)** | **Feetech STS3250** (12V, 4.9 Nm) | 10 | **✅ Achetés** : 5 par main, flexion/serrage, SCServo TTL. |
| **Servo de Précision (opposition)** | **Feetech HL-3915** (12V, 1.39 Nm) | 6 | **✅ Achetés** : 3 par main, opposition pouce, abduction, SCServo TTL. |
| **Debug Feetech** | **Module URT-2 (USB-TTL SCServo)** | 2 | **1× ✅ Acheté** (sur 2 requis pour le robot complet) : Interface de com série TTL. |
| **Alimentation Servos** | **DROK 48V->12V 25 A (IP67)** | 2 | **✅ Reçus** : 1 par bras, implanté en **bas de l'humérus (au-dessus du coude, semelle Alu `6061-T6` / aération, liaison coude `14 AWG <= 30 cm`)**. |
| **Fusible Réarmable** | **PTC 15 A** | 2 | 1 par bras (en bas de l'humérus, sortie `12 V` du `DROK`), protège la traversée coude. À commander. |

#### 5.2 Quincaillerie & Guidage Mécanique
| Composant | Modèle | Quantité | Note |
| :--- | :--- | :---: | :--- |
| **Poulies d'Enroulement** | **Poulies Ø14mm Alu 7075** | 16 | 8 par main, usinage CNC (C500) avec roulement MR84ZZ intégré. |
| **Micro-roulements** | **MR84ZZ** (4 × 8 × 3 mm) | 72 | 36 par main (24 joints + 8 spools + 4 base pouce). **✅ Commandés** (lot 100pcs AliExpress). |
| **Roulements Moyen** | **6 × 13 × 5 mm** | 4 | 2 par main, pivot de base du pouce. À commander. |
| **Axes Chapes** | **Goupilles acier rectifié 2 × 6 mm** | 40 | 20 par main, blocage des chapes MCP/PIP/DIP. À commander. |
| **Axes Support Doigts** | **Axes inox rectifié 3 × 55 mm** | 8 | 4 par main, axes principaux de montage. À commander. |
| **Tubes de Guidage PTFE 1.9** | **PTFE Ø1.5 mm (ID) / 1.9 mm (OD)** | 1 (5m) | **✅ Acheté (5m)** : Guidage nominal (Option B). |
| **Tubes de Guidage PTFE 1.6** | **PTFE Ø1.2 mm (ID) / 1.6 mm (OD)** | 1 (5m) | **✅ Acheté (5m)** : Guidage alternatif plus fin. |

#### 5.3 Système Tactile eFlesh (Grip Intel)
| Composant | Modèle | Quantité | Note |
| :--- | :--- | :---: | :--- |
| **PCB Paume eFlesh** | **WowRobo eFlesh Array** (5× MLX90393) | 4 *(+16 réserve)* | **✅ Achetés** (lot global de 20) : `4` arrays pour les 2 paumes (Option B) ; `8` ex-pieds retournés en réserve atelier (`27/12/2026`). |
| **PCB Doigt eFlesh** | **PCB Custom 10 × 10 mm (ou 10 × 14 mm)** | 10 | 5 par main (1 par doigt), avec 1× MLX90393. À faire fabriquer (JLCPCB PCBA). |
| **Micro-Hub Tactile & Moteur** | **Seeed Studio XIAO ESP32-S3 (Pack 3PCS)** | 1 (pack) | **✅ Acheté (Pack 3PCS)** : `2` pour les mains (Ganglion) + `1` libre en réserve atelier *(abandon pieds eFlesh `27/12/2026` — achat `1x` sup. annulé)*. |
| **Adaptateur UART Moteurs** | **Serial Bus Servo Adapter (A) (Waveshare SKU: 25514)** | 2 | Convertit le signal RX/TX de l'ESP32 en signal TTL Half-Duplex (Data unique) pour les moteurs Feetech. |
| **Cordon Data** | **Câble JST-SH 4 broches (STEMMA QT / Qwiic)** | 16 | 8 par main, femelle-femelle, longueur 100mm. À commander. |
| **Aimants Doigts & Caches Oreilles Tête** | **Néodyme S-03-01-N (Disque Ø3 × 1 mm)** | 18 *(+22 en stock)* | **✅ Achetés** (`40` pcs, facture Supermagnete `10-677395` du `31/05/2026`) : `10` doigts (5/main, pulpe TPU) + **`8` caches d'oreilles tête V2** (`2` paires/côté, `30/12/2026`), **`22` en stock atelier**. |
| **Aimants Paume** | **Néodyme W-05-N (Cube 5 × 5 × 5 mm)** | 4 | 2 par main (5 puces/array), insérés dans la paume TPU. **✅ Achetés** (`10` pcs, facture Supermagnete `10-677395` du `31/05/2026`). |
| **Aimants `S-08-03-N` (Trappe Dorsale & Stock Alternatif)** | **Néodyme S-08-03-N (Disque Ø8 × 3 mm, N45)** | 8 *(+32 en stock)* | **✅ Achetés et en stock atelier** (`40` pcs, facture Supermagnete `10-677395` du `31/05/2026`) : `8` utilisés pour `Trappe_Batteries_Magnetique` (`4` paires), **`32` en stock pour usage alternatif** *(eFlesh sous pieds abandonné `27/12/2026`)*. |

#### 5.4 Tendons & Retours Passifs
| Composant | Modèle | Quantité | Note |
| :--- | :--- | :---: | :--- |
| **Tendon Actif (Flexion)** | **Tresse Dyneema DM20 Ø1.0 mm** | 1 | Bobine de 50m. Résistance ~980 N, zéro fluage (zéro-creep). À commander. |
| **Tendon Passif (Retour)** | **Cordon élastique TPU Ø0.8 mm** | 1 | Bobine de 25m (Beadalon Elasticity). **✅ Reçu** (en stock). |
| **Manchons de Sertissage** | **Sleeves Ø1.5 mm (Alu ou Cuivre)** | 50 | 25 par main. Amagnétiques pour éviter les perturbations. À commander. |
| **Vis de Pression** | **Vis sans tête M3 × 4 mm (bout plat)** | 10 | 5 par main, bridage mécanique des élastiques dans la paume. **✅ Commandées (20× Inox A4 DIN 913, Bricovis 23/11/2026)**. |

#### 5.5 Outils & Consommables Spécifiques
| Composant | Modèle | Quantité | Note |
| :--- | :--- | :---: | :--- |
| **Pince à sertir** | **Pince à sleeves de pêche** (0.1–2 mm) | 1 | Pour la micro-compression des manchons sans endommager la tresse. À commander. |
| **Colle Structurelle** | **3M DP490 (Époxy bicomposant)** | 1 cart. | Pour l'assemblage carbone/métal de la structure. À commander. |
| **Colle Rapide** | **Loctite Super Glue Gel** | 1 tube | Pour le maintien instantané des aimants et des nœuds. **✅ Commandée (Loctite 454 Gel 5g, Bricovis 23/11/2026)**. |

> **Note** : Voir [FINAL_CONSOLIDE_Bras_et_Mains.md](../01_Mecanique_et_Chassis/Bras_et_Mains/FINAL_CONSOLIDE_Bras_et_Mains.md) et [GUIDE_COMPLET_Fabrication_et_Montage_DHand_V1.md](../01_Mecanique_et_Chassis/Bras_et_Mains/GUIDE_COMPLET_Fabrication_et_Montage_DHand_V1.md) pour l'architecture D-Hand Hybrid consolidée.


### Autres Composants Électroniques
| Composant | Modèle | Quantité | Note |
| :--- | :--- | :--- | :--- |
| Distribution Centrale | **Busbar double cuivre (Busbar 2 voies)** 12 x M4, 150A + Couvercle | 1 | (**✅ Acheté**) Torse. Distribution centrale validée 48V/150A. |
| Distribution Jambes | **Mini-busbars 6 bornes** cuivre, 60V+ | 2 | **OBLIGATOIRE : haut des cuisses (`femur_hybride.step`, hors bassin)** — vérifier calibre physique **`>= 50 A`** (remplacer si limité à `30 A`). Amazon `"bus bar 6 way marine"`. ~8-12 EUR/pce |
| Splitters Bras/Cou | **WAGO 221-413 / 221-415** | 10 (**✅ Achetés**) | Splitters locaux en **bas d'humérus** (`2x WAGO-415` par bras) et dans le cou (`WAGO-413`). 32 A / 450 V sans soudure. |
| Fusibles par zone | **`3x Littelfuse 04980900ZXT`** (`MIDI BF1` standards `52 x 24 x 25 mm`) + fusibles **`58 VDC`** (`80 A`: `142.5631.5802` ; `2x 50 A`: `Victron CIP133050010`) + **`MINI 58V` (`Littelfuse 0997`)** `30 A` x2 / `15 A` x1 / `10 A` x1 / `5 A` x1 + `4x` porte-fusibles clipsables | 1 lot | **Exiger `58 VDC` (jamais `32 V` auto !)** — `3x` porte-fusibles `MIDI` identiques (`80 A` Torse + `2x 50 A` sur plateau `F19` libéré en Bassin). |
| Connecteurs XT60/XT30/XT90-S | **Connecteurs nus Mâle/Femelle** (`XT60`/`XT30` **✅ Achetés**, ajouter `2 paires XT90-S` anti-spark) | 1 lot | `XT90-S` entrée batterie, `XT60` troncs, `XT30` moteurs (`RS-04` natif `AMASS XT30`). |
| Câbles de Puissance | **Rouleaux Silicone `10 AWG` (`1 m`, Option 2A Waist), `12 AWG` (`3 m`), `14 AWG` (`5 m` ✅), `16 AWG` (`4 m`) et `18 AWG` (`15-30 m` ✅)** | 1 lot | **`10 AWG` (tronc Waist `80 A`)**, `12 AWG` (troncs jambes `50 A`), `14 AWG` (`RS-04` + bras + liaison coude `12 V`), `16 AWG` (chevilles `0,8 m` + logique `10 A` + `12 V` Jetson), `18 AWG` (autres moteurs). |
| Alimentation Labo | **Wanptek DPS605U** (60V/5A) | 1 (**✅ Achetée**) | Suffit pour tout le développement Phases 1-3 (Torse, Cou, Bras) **réglée à `42 - 44 V`** (`+16 à +18 V` de marge avant `60 V` + `OCP`). Manuel : [MANUEL_Wanptek_DPS605U_Alimentation_Stabilisee.pdf](../Manuels/MANUEL_Wanptek_DPS605U_Alimentation_Stabilisee.pdf). |
| ~~Alimentation Banc Atelier 600W~~ | ~~**MeanWell LRS-600-48** (`48 V / 12,5 A`)~~ | 0 | **❌ Supprimée (`21/12/2026`, `~75 EUR` réalloués aux batteries)** : insuffisante (`12,5 A`) pour les jambes dynamiques (`30-80 A`) et superflue pour Torse/Bras couverts par `Wanptek`. |
| Interface CAN — Banc | **InnoMaker USB2CAN-C** | 1 (**✅ Acheté**) | **Outil de debug banc uniquement (hors robot embarqué)**. Manuel : [usb2can.pdf](../Manuels/usb2can.pdf). |
| Interface CAN — Banc | **CANable Pro** (isolation galvanique 2.5kV, firmware candleLight) | 4 (**✅ Achetés**) | **Outils de debug banc uniquement (hors robot embarqué)** — remplacés sur robot par `2x Teensy 4.1 + SK Pang`. |
| Hub USB Industriel | **1x Waveshare USB-HUB-7U** (`7` ports USB 2.0 MTT, `5 V`, `138 x 51 x 21 mm`, Amazon.fr `28,59 EUR`) | 1 (**✅ Commandé `17/12/2026`**) | Alimenté en `5 V` depuis `Mean Well RSD-30L-5` (`6 A`), anti-backpowering intégré ; centralise `2x Teensy 4.1` (`ISO1042` isolés côté CAN) + `Spresense` + `4x XIAO ESP32-S3` (`OAK-D` & `ReSpeaker` en direct sur Jetson). |
| Module de Debug | **Module de Debug RobStride (Isolation Galvanique)** | 1 (**✅ Acheté**) | Config/debug uniquement via RobStride Studio. 1 seul suffit pour tous les moteurs. |

> **Note** : Vérifiez bien que les moteurs arrivent avec leurs câbles d'alimentation (XT60) et data (JST-GH). Sinon, commander séparément.

---

## 3. Électronique & Cerveau (Détail Phase 1 & 2)

| Composant | Modèle | Note |
| :--- | :--- | :--- |
| **Cerveau IA** | **NVIDIA Jetson Orin Nano Super** (8GB, 67 TOPS) | (**✅ Achetée**) |
| **Vision (Tête)** | [Luxonis OAK-D Pro FF](https://www.mouser.fr/ProductDetail/Luxonis/OAK-D-PRO-FF?qs=Znm5pLBrcAK58KqDdxCLeQ%3D%3D) | (**✅ Achetée**) Version Fixed-Focus (FF) recommandée (vibrations). |
### Électronique de Contrôle
- **Microcontrôleur Cinématique (Nouveau)** : **Teensy 4.1** (Quantité : 2).
    - Architecture décentralisée : 1x pour le *Lower Body* (Jambes/Taille) et 1x pour le *Upper Body* (Bras/Cou).
    - Gère l'IK et les boucles de contrôle temps réel grâce à ses 3 contrôleurs FlexCAN natifs par carte (CAN1/CAN2 en CAN 2.0B, CAN3 en CAN-FD). Reléguera les adaptateurs USB-CAN InnoMaker/CANable au simple rôle d'outils de debug.
- **Shield / Platine CAN compacte (Option B validée `19/12/2026`)** : **2x Platines compactes maison (`66 x 34 x 15 mm`) avec `6x` transceivers CAN isolés `TI ISOW1044DFMR` (recommandé, DC-DC isolé intégré)** *(alt. éco : `6x ISO1042DWVR` + `Mornsun B0505S-1WR3`)* + borniers CAN `3` broches — assemblable **usine JLCPCB PCBA** *(remplace les shields `SK Pang Triple CAN + LCD` et supprime `2x ADuM3160`)*.
    - **Isolation galvanique native** : chaque `ISO1042` (SOIC-16) isole galvaniquement son bus CAN directement côté Teensy (`2x CAN 2.0B + 1x CAN-FD` par carte) -> **supprime le besoin des `2x ADuM3160` en amont sur l'USB**.
    - **Alimentation** : les `2x Teensy 4.1` sont alimentés en **`5 V`** depuis **`Mean Well RSD-30L-5`** (`Always-On`, ou petit régulateur `12 V -> 5 V` local), et non plus sur `12 V` via le buck intégré du shield SK Pang.
- ~~**Isolateurs USB Galvaniques `2x ADuM3160`**~~ : **❌ Supprimés (Option B)** — l'isolation galvanique est désormais portée par les **`6x ISO1042`** sur chaque bus CAN.
- **Sony Spresense** :
    - [*Main Board*](https://www.mouser.fr/ProductDetail/Sony-Spresense/CXD5602PWBMAIN1_FG_875607611_P?qs=%252B6g0mu59x7Ifurwfgmhhqg%3D%3D) + [*Extension Board* (Standard)](https://www.mouser.fr/ProductDetail/Sony-Spresense/CXD5602PWBEXT1E_FG_875612931_P?qs=%252B6g0mu59x7IfMFVSCO3mMw%3D%3D) (**✅ Achetées**).
    - **Note** : La Spresense **ne gère plus l'audio** (remplacé par le ReSpeaker). Ses rôles restants : Watchdog, Power Management, IMU BMI270, FSR, Thermistances.
- **IMU Torse (Équilibre)** : [**SparkFun 6DoF IMU Breakout - BMI270** (Réf: `SEN-22397`)](https://www.mouser.fr/ProductDetail/SparkFun/SEN-22397?qs=1Kr7Jg1SGW8PccltG0E4HQ%3D%3D) (**✅ Achetée**) + Câble. 
    - **C'est l'IMU principale d'équilibre** du robot (voir [18 — Stratégie IMU](../04_Perception_et_Sensors/STUDY_IMU_Fusion.md)). 
    - **Câblage Requis** : Il vous faut impérativement accompagner cette carte d'un **câble adaptateur Qwiic vers Pins Mâles** (Réf Mouser : [Adafruit 4209](https://www.mouser.fr/ProductDetail/Adafruit/4209?qs=PzGy0jfpSMuV28p8L2H4sQ%3D%3D) **✅ Acheté**) pour la brancher facilement sur les pins classiques de la Spresense Extension Board sans faire de soudures compliquées.
    - *Alternative (Difficile à sourcer)* : La carte `SSCI-079782` (Switch Science) qui s'enfiche directement sur la Spresense reste excellente mais est très dure à trouver en Europe.
- ~~**SensiEDGE CommonSense**~~ : ⚠️ Remplacée par la BMI270 ci-dessus car introuvable.
- **Audio (Système Simplifié)** : [**Seeed ReSpeaker XVF-3800 USB 4-Mic Array**](https://www.gotronic.fr) (**✅ Acheté**) + [**CQRobot 5W 8Ω Miniature Speaker (JST-PH2.0)**](https://www.amazon.fr) (**✅ Acheté**)
    - Remplace l'ancien système 8 micros PDM + Jabra Speak 510. Voir [08 — Architecture Audio](../04_Perception_et_Sensors/FINAL_Architecture_Audio.md).
    - Fournit : DoA 360° + Beamforming + AEC + Noise Suppression + sortie HP JST 5W.
    - Interface : **USB** → Jetson (PulseAudio natif).
    - [Ressources & Modèles CAO (Wiki)](https://wiki.seeedstudio.com/respeaker_xvf3800_introduction/#resources)

### Capteurs d'Équilibre (Phase 4)
| Composant | Modèle | Quantité | Note |
| :--- | :--- | :--- | :--- |
| **IMU Torse** | [SparkFun BMI270 Qwiic (SEN-22397)](https://www.mouser.fr/ProductDetail/SparkFun/SEN-22397?qs=1Kr7Jg1SGW8PccltG0E4HQ%3D%3D) | 1 (**✅ Achetée**) | IMU primaire d'équilibre — 416 Hz |
| ~~**Capteurs plantaires (`eFlesh` / `FSR`)**~~ | ~~`8x WowRobo` + `40x S-08-03-N` / `8x FSR 402`~~ | 0 | **❌ Abandonnés (`27/12/2026`)** — Locomotion V1 **proprioceptive pure RL** (`RobStride` + `IMU BMI270`) ; voir `FINAL_CONSOLIDE_Jambes_et_Pieds.md` §8 (stock `WowRobo` / `S-08-03-N` conservé ; `FSR` écartés pour hystérésis/fluage). |
| **Micro-Hubs Tactiles Mains** | **`2x Seeed XIAO ESP32-S3`** (pack 3pcs ✅, `1` réserve) + **`2x Waveshare 25514`** | 2 + 2 | Mains uniquement (`eFlesh` doigts/paumes + bus `Feetech`). Achats pieds (`1x XIAO`, `2x TCA9548A`, `8x JST-SH 300 mm`) **annulés (`27/12/2026`)**. |
| *Alternative IMU* | *Sony Multi-IMU Add-on Board* | *1* | *16 MEMS, précision classe FOG — si besoin haute précision* |

### Sécurité & Gestion d'Énergie (Power Management)
| Composant | Référence | Rôle |
| :--- | :--- | :--- |
| **Régulateur Veille (5V Always-On & Hub)** | **Mean Well RSD-30L-5** (`18-72 VDC -> 5 V 6 A`, châssis `25 mm`, Conrad `1761275-62`, `38,99 EUR`) — **✅ Reçu (`23/12/2026`)** | Alimente Spresense, `BMI270` et **`1x Waveshare USB-HUB-7U`** (Branche A Always-On). *(Avertissement : suffixe `G` `36 V max` interdit !)* |
| **Convertisseur IA (Jetson)** | **Mean Well RSD-60L-12** (`18-72 VDC -> 12 V 5 A`, châssis `25 mm`, Conrad `1761280-62`, `47,99 EUR`) — **✅ Reçu (`23/12/2026`)** | Alimente la Jetson Orin Nano (`Branche A Always-On`, entrée native `9 - 20 VDC`, format plat `128 x 60 x 25 mm`). |
| **Contacteur DC Puissance** | **TE/Kilovac LEV100A4ANG (`100 A`)** ou **TE AMP+ EVC135 (`135 A`, `2138622-1`)** | Coupe la **Branche B Puissance 48V** (bobine `12V` pilotée en série par `E-Stop NC` et `Spresense D13` + `1N4007`). Remplace `BTS50085` (abrogé). |
| **Circuit de Précharge** | **Résistance `RX24 25W` (`33` ou `47 Ohm`) + Relais SSR DC `100 V / 5 A` (`IXYS CPC1709J` ou `Panasonic AQZ205`)** | Limite l'appel capacitif au réveil (`Spresense D10`, `400 ms`) sur `Secu_PCB_15k_1k_D10` (`18 g`, `D4184` interdit sur `48 V`). |
| ~~**Chopper Freinage Régénératif**~~ | ~~Module shunt `57-58 V` + `2x RX24 100W` + `Platine_Thermique_RX24_Alu`~~ | **❌ Supprimé (`21/12/2026`, `-190 à -220 EUR` & `-237,8 g` bruts)** : inutile sous la stratégie **Full Batterie `<= 53,2 V` (`88-90 %`)** (absorbe `500-1500 W` de freinage) + `Wanptek 42-44 V` en Phases 1-3 + `D2` Damping `300 ms` + garde-fou `A0 > 53,8 V`. |
| **Protections Bus `48 V` (`Module_TVS_Condos_Bus48V`)** | **`1x TVS 5KP58A` + `2x` Condensateurs `1000 µF / 80 V` Low ESR** (`Ø 16 x 22-35 mm`, ~8 EUR) | Monté `2x M3` sur la tablette supérieure de **`Pont_Pectoral_Couche2_PA12CF`** (`25 g`, `0` collision) : écrête les pics inductifs `< 1 ms` à l'ouverture contacteur et tamponne les essais bras. |
| **Bloc Fusibles Haut (`Bloc_4x_MINI_58V_Bras_Tete`)** | **`4x` Porte-fusibles clipsables `MINI 58V` (`Littelfuse 0997`, `46 x 25 x 16 mm`) + `4x` fusibles lame `MINI 58V` (`2x 25A` Bras D/G, `1x 10A` Tête, `1x 5A` Aux)** | Monté `2x M3` sur **`Platine_Pectorale_Droite_PA12CF`** (`22 g`, `0` collision — remplace définitivement `Mock_Fusibles_BrA`). |
| **Visserie / Inserts / Entretoises Supports Internes (`22/12/2026`)** | **`4x M4x35`** + `4x` Nylstop M4 (`Support_Bassin_Rack_Arriere_PA12CF`, remplace `M4x30`) · **`2x M4x25`** (ou `M4x30`) + `4` rondelles + `2` Nylstop (sandwich sommet `SupSecu`/`SupSpresense`, remplace `M4x20`) · **`4x M4x10` + `4x` écrous à sertir M4** (Alu `2 mm`, `Platine_Pectorale_G/D`) · **`4x` entretoises M2,5 `L = 4,5-4,6 mm` + `4x M2,5x16`** (`BMI270_SEN22397`) · **`2x M3x4`** (ou `M3x5` + rondelle `0,5 mm`, bas `Spresense`) · **`2x M3x8`** (suspension haute `Pont_Pectoral_Couche2` -> `Support_RSD30L5_5V`) + **`4x M3x3,5`/`M3x4`** (`RSD30L5_5V` latéral) + **`2x M2,5x5`** (`D4184_Torso`) · **tampon mousse `EPDM 0,5-1,0 mm`** (sabot avant `Support_RSD30L5_5V` vs `Plastron`) · **`2x` contre-écrous M5 (ou `M5x85`)** (collerette plateau bas bassin) | Fixation 100 % boulonnée sans serflex des supports internes PA12-CF (`Torse-123 v54_assainissement`, `22/12/2026` — `2x M4x12` Mini-Onduleur supprimées avec Option 1 externe). |
| **Façade Dorsale (`4` commandes `Z = 1108 mm`)** | `Ø 16,2` E-Stop **`IDEC XA1E-BV3U01R`** (prof. `23,9 mm`) · `Ø 12,2` Inter **`APEM 631H`** (`15 A`) · `Ø 16,2` Poussoir LED `12 V` court · `Ø 16,2` Embase **`WEIPU SP16 2P`** / `XT60E-F` | Remplace définitivement les `4` réserves `Keepout_Switch_1..4` (vérifier d'abord le diamètre de l'E-Stop déjà en stock). |
| **Pont Diviseur (`V_bat -> A0`)** | Résistances **15 kOhm (`1 %, 0,5 W`) + 1,0 kOhm (`1 %, 0,25 W`) + Zener 4,7 V (`0,5 W`) + capa 100 nF** | Mesure directe `V_bat` sur `A0` Spresense (`0-5,0 V` natif, `R_in ~ 72 kOhm`, `K_eff = 16,2083`). |
| **Connecteur Source** | **XT90-S** (anti-spark) ou **Anderson SB50** | Connecteur haute puissance principal pour source `48 V`. |
| **Batterie Embarquée (`2x 6S` Série = `12S`)** | **⏳ Choix différé (~6-12 mois — budget renforcé `+190-220 EUR`)** | **Topologie retenue (`21/12/2026`)** : **`2x 6S` série (`= 12S`, `50,4 V` plein, `+9,6 V` marge sans chopper)** — Semi-Solide `5C-10C` (`960-1 150 Wh`) ou FR `21700` `P50B`/`P60B` (`864-1 037 Wh`) *(étagère : `2x Foxtech Diamond 6S HV 16Ah`, `758 Wh`, `2,96 kg`)*. Smart-BMS `12S >= 100 A`, `XT90-S`/`SB50`, cavité **`128,83 x 76,54 x 105,00 mm`**, pack **`126 x 74 x 103 mm`**. Voir [étude dédiée](../02_Electronique_et_Energie/Power_Distribution/STUDY_Dimensionnement_Batteries_Paniers_et_Mini_Onduleur_Logique.md). |
| **Prise Service Warm-Swap (Branche A Externe)** | **`1x` embase châssis `XT30E-M` mâle** (bouchon silicone) + **`1x MBR20100CT`** (`20 A / 100 V`) *(alt. `2x LTC4357`/`LM74700`)* + **fusible `5 A`** *(pack externe optionnel : `Tattu R-Line TAA5506S95XT3` `6S 550 mAh` `~21 EUR` + alarme `JST-XH`, ou `Wanptek DPS605U` réglée à `24 V`)* | **Option 1 retenue (`22/12/2026`, `0 g` pack interne)** : `Keepout_Prise_XT30E_M_WarmSwap` réservé sur façade dorsale sous `Switch_4`. Brancher source externe `21-25 V` `2 min` pendant l'échange des batteries `12S` (bascule `0 ms`). `APEM 631H 15 A` **en aval** du OU ; `A0` **en amont** ; **`0` BMS interne requis**. |
| **Chargeur 48 V** | **Chargeur `12S` (`50,4 V` CC/CV) adapté au pack final** | À commander conjointement avec les packs définitifs. |
| ~~**LiDAR**~~ | ~~**Unitree L2**~~ | ⚠️ **Repoussé à la V2**. SLAM assuré par l'OAK-D Pro en V1. Voir [Analyse LiDAR](../04_Perception_et_Sensors/STUDY_LiDAR_Slam.md). |
| **Solénoïdes de Blocage** | [LEX-SOLEN-04 (Push Pull 12V)](https://www.lextronic.fr/solenoide-electroaimant-12v-lexsolen04-58749.html) (**2x — ✅ En stock atelier**, `45 g` pièce, `0,39 N`) | **⏸️ Usage initial (Tilt tête) gelé** : remis en cause par [STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md](../01_Mecanique_et_Chassis/Tete_et_Cou/STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md) (§2). Étude d'arbitrage requise après essais `MIT` (retrait définitif ou réaffectation sur un usage léger sans effort latéral). |
| **Driver MOSFET (`D4184`)** | **Module monocanal `AOD4184 + PC817`** (`6x`, `0-40 VDC`, `15 A` cont. / `50 A` pic, entrée `2,5-20 V`) | **✅ En stock atelier (`6x`, achetés le `15/05/2026` pour le banc solénoïdes)** — Achat inutile. Utilités : **1)** pilotage Low-Side **bobine `12 V` contacteur DC (`D13` + `1N4007`)** après test `PC817` à `3,3 V` ; **2)** auxiliaires atelier `12 - 24 V` (ventilateurs, LEDs, relais) ou solénoïdes si réaffectés (`⏸️`). **Strictement interdit sur bus `48 V`** (`V_DS_max = 40 V`). |
| **Protection Inductive** | **Diode 1N4007** (ou `SS34` si PWM) (`2x` solénoïdes + `1x` contacteur) | **⏸️ Achat `2x` gelé pour solénoïdes** *(conserver **`1x 1N4007`** actif pour la bobine `12 V` du contacteur DC ; montage parallèle inverse cathode -> `OUT+`)*. |
| **Buck 12V (Logique & Ventilation)** | **Mean Well RSD-60L-12** (`18-72 VDC -> 12 V 5 A`, châssis `25 mm`, Conrad `1761280-62`, `47,99 EUR`) — **✅ Reçu (`23/12/2026`)** | Alimentation `2x SK Pang`, Bobine Contacteur (`0,3-0,5 A`), `2x Sunon 5015` (via `D4184`), réserve Solénoïdes (`⏸️`). |
| **Buck 12V Atelier (Hors Robot)** | **TOBSUN THJ364812C120Z (`30-60 VDC -> 12 V 10 A / 120 W`)** (`1x`, **✅ En stock atelier — acheté par erreur**) | Acheté par erreur sur l'ancienne spécification `12 V Logique` (`60 V max`, non isolé). Non retenu pour la `Branche A Always-On` embarquée (`>= 67-75 VDC` requis) ; **conservé disponible pour une utilisation future en atelier** (banc d'essai régulé `48 V` / auxiliaires `12 V`). |
| **Buck 12V (Puissance)** | **Convertisseur DROK `481225L` 48V->12V 25A (IP67, `30-60 VDC`)** (`2x`, **✅ Reçus**) | **Dédié** : 1 convertisseur en **bas de chaque humérus** (semelle Alu / aération, liaison coude `14 AWG <= 30 cm`) pour les `16x` Feetech des mains (+ ajouter `2x PTC 15 A`). |
| **Hub USB Industriel `5 V`** | **`1x Waveshare USB-HUB-7U`** (`7` ports USB 2.0 MTT, `138 x 51 x 21 mm`, Amazon.fr `28,59 EUR`) — **✅ Commandé (`17/12/2026`)** | Centralise `2x Teensy 4.1 (via ADuM3160)`, `Spresense`, `4x XIAO ESP32-S3` ; alimenté par `RSD-30L-5` (`6 A`), anti-backpowering intégré. |
| **Ventilation Torse (`2x Blowers 5015`)** | **`2x Sunon MF50151VX-B00U-A99`** (`50 x 50 x 15 mm`, `12 V`, `2,04 W`, MagLev, Amazon.fr `10,33 EUR`/u) — **✅ Reçus (`23/12/2026`)** | Admission basse frontale du torse (`-X`), PWM via `1x D4184` déjà en stock atelier. |
| **Micro-Hubs Tactiles Mains** | **Seeed XIAO ESP32-S3 (`1` pack 3pcs ✅, `1` spare) + `2x Waveshare 25514`** | `2` mains (`Waveshare 25514` + `eFlesh`) — pieds **proprioceptifs V1 (`27/12/2026`)**, voir `FINAL_CONSOLIDE_Jambes_et_Pieds.md` §8. |

### Interface CAN & Perception

| Composant | Référence / Modèle | Qté | Usage |
| :--- | :--- | :---: | :--- |
| **Adaptateur USB-CAN (Banc)** | **InnoMaker USB2CAN-C** | 1 | **✅ Acheté** — outil de debug banc uniquement (hors robot embarqué). |
| **Module de Debug** | **R-Link** | 1 | Paramétrage moteurs via *RobStride Studio*. |
| **Antenne GPS Active** | **Molex 1330980515** (U.FL 3.3V) | 1 | Localisation GNSS "Home positionning". |
| **Caméra Spresense HDR** | **Sony CXD5602PWBCAM2W** (120° FOV) | 1 | **Recommandé** : Vision 120° HDR pour sécurité sol. |
| **Caméra Spresense Standard** | **Sony CXD5602PWBCAM1E** (78° FOV) | 1 | **Alternative** : Analyse "réflexe" locale via TF Lite Micro. |
| **Caméra Poignet** | **USB 1080p Autofocus** | 1 | **Optionnel** : Vision macro manipulation. |
| **Connecteurs Data** | **JST-GH 1.25mm** (Holybro) | 1 lot | Signal (Préférer câbles pré-sertis). |
| **Connecteurs Pui.** | **XT60** (Jaune) | 1 lot | Alimentation générale et batteries. |
| **Câble Bus CAN** | **Paires Torsadées** | 1 lot | Indispensable pour l'immunité aux parasites. |

---

## 4. Infrastructure & Connexion
| Composant | Modèle | Usage |
| :--- | :--- | :--- |
| **WiFi Imprimante** | **TP-Link Archer T3U** (**✅ Acheté**) | AC1300 Mbps, USB 3.0. Connectivité stable pour Qidi Plus 4. |

---

## 5. Consommables & Outils

### Consommables d'Impression 3D & Assemblage
*   **Filament Flexible** : **1x Bobine Qidi TPU 95A-HF**. C'est le matériau universel officiel pour toutes les pièces souples du robot (supports amortisseurs pour les micros, semelles antidérapantes des pieds en utilisant le "Fuzzy Skin").
*   **Frein Filet** : **Loctite 222** (Faible) pour visserie M3 (coques, électronique) — **✅ Commandé (10 mL, Bricovis 23/11/2026)**. **Loctite 243** (Moyen, Bleu) pour visserie M4/M5 haute charge (moteurs RS-04, brackets CNC) — **✅ Commandé (Amazon, 23/11/2026)**. Indispensable ! Les vibrations desserrent les vis en quelques heures sans cela.
*   **Protection Thermique (Aimants tactile)** : **1x Rouleau de Ruban Adhésif en Tissu de Verre (ex: 3M 69)** ou à défaut du **Ruban Kapton**. Indispensable pour réaliser les pastilles d'isolation double-face sur les aimants NdFeB et éviter leur démagnétisation sous l'effet du TPU extrudé chaud à 220 °C. (Acheter chez : Amazon.fr, RS-Components ou Farnell).
*   **Lubrification de Tronçonnage & Usinage Alu** : **✅ Commandé (WD-40 Spécialist Huile de Coupe 400 mL + Lubrifiant Sec 400 mL, Bricovis 23/11/2026)** pour métaux non-ferreux et protection des vis acier 12.9 noir. Indispensable pour éviter le collage à chaud des copeaux d'Alu 7075-T651 sur la lame carbure et sur les fraises CNC.

### Outillage à Main & Métrologie
*   **Outils Filetage CNC (C500)** : **1x Micro-fraise à fileter M3 (1 dent, DLC)** + **1x Foret carbure 2.5mm**. (Queue de 4mm). Obligatoire pour fileter mécaniquement vos pièces Aluminium sans risquer de casser des tarauds manuels. (Acheter spécialisé : e.g., CncFraises).
*   **Clés Allen** : Jeu de clés de précision (Facom ou Wera) pour ne pas foirer les têtes de vis.
*   **Métrologie & Contrôle d'Atelier** : **1x Pied à coulisse numérique de précision SHAHE 5110-150** (0-150 mm, IP54, acier inoxydable trempé, règle en verre haute stabilité, résolution 0,01 mm, précision DIN 862). (**✅ Acheté**). Indispensable pour le contrôle dimensionnel des bruts, la visserie, les entraxes PCB et la validation d'usinage sur la NestWorks C500.

### Machines & Outillage d'Atelier (Débit, Perçage & Préparation CNC)
| Équipement | Référence / Modèle | Statut | Spécifications Clés | Rôle Atelier & Usage D-Bot |
| :--- | :--- | :---: | :--- | :--- |
| **Fraiseuse CNC 4 Axes (Pack Kickstarter)** | **NestWorks C500 — Pack 4 Axes** (*Late Pledges 35% OFF*, `27 207,00 HKD`) | **✅ Commandé (Backer)** | `1× NestWorks C500` (broche `800 W` AC Servo `18 000 tr/min`, course `230 × 213 × 128 mm`, ATC `10+` outils RFID, palpeur 3D sans fil) + `1×` module d'usinage rotatif 4ème axe + `1×` kit de matériaux + `1×` kit d'outillage + `1×` accessoires standard ; **Manivelle électronique MPG obtenue gratuitement** (palier *Stretch Goal 3M*) ; **Set d'outillage en version métrique (`mm`)** | Machine d'usinage principale du D-Bot : brides `RS-04`, moyeu Waist, platines `7075-T651`, alésages `H7` par *Match Machining* et usinage 4ème axe. |
| **Kit Fraises Métal CNC (Add-on Kickstarter)** | **Kit d'outillage métal professionnel (12 pièces, version métrique `mm`)** (`1 158,00 HKD`) | **✅ Commandé (Add-on)** | `2×` fraises 1 dent type O (*O-Type*), `2×` fraises plates (*Flat End Mill*), `2×` fraises à graver en V, `2×` fraises coniques hémisphériques (*Taper Ball Nose*), `2×` fraises hémisphériques (*Ball Nose*), `2×` fraises à chanfreiner | Outillage carbure métrique dédié à l'usinage de l'Aluminium `6061-T6` et `7075-T651` sur C500 (ébauche, poches, chanfreins `H7`, surfaces 3D). |
| **Kit Outillage & Bridage CNC (Pack + Add-on)** | **Kits d'outillage (`Tool Kits`)** (`1×` inclus dans le pack + `1×` add-on à `381,00 HKD` = **`2×` kits**) | **✅ Commandé (×2)** | Cumul `2×` kits (version métrique sélectionnée) : `8×` brides de serrage supérieures (avec boulonnerie `M6` pour rainures en T), `4×` brides latérales, `4×` équerres en L, `20×` pions de centrage `Ø 6 mm`, `10×` vis fraisées inox `M6-10`, `40×` puces RFID pour outils, `2×` porte-outils RFID, `10×` pinces et écrous `ER11` `1/4"`, `10×` pinces et écrous `ER11` `1/8"`, `12×` fraises de coupe, `2×` clés à douille hexagonales `10 mm`, `2×` tournevis | Bridage sur table rainurée `M6`, repérage rapide par pions `Ø 6 mm`, gestion ATC par puces RFID et dotation de rechange. |
| **Scie Radiale Multi-Matériaux** | **Evolution R255SMS+** (230V EU, Réf: `052-0001A`) | **✅ Acheté** | Moteur 2 000 W, réducteur acier trempé à 2 500 tr/min, capacité de coupe à 90° : 300 × 80 mm, alésage 25,4 mm, serre-joint rapide, guide haut | Débit d'ébauche des tôles larges (Ceinture 230 mm), profilés carrés (Épaules 60×60 mm) et méplats massifs (Portique 25×100 mm en 7075-T651) avant usinage de finition sur CNC C500. |
| **Lame Dédiée Métaux Non-Ferreux** | **Evolution A255TCT-80MS** (Aluminium 80 Dents, EAN: `0849713053497`) | **✅ Achetée** | Ø 255 mm, 80 dents carbure TCG (trapézoïdale/plate), angle d'attaque négatif -5°, alésage 25,4 mm direct | Coupe nette sans bavure, sans ramollissement thermique et sans amorce de recul (kickback) sur l'Alu 7075-T651. Remplace la lame multi-matériaux d'origine pour l'usinage intensif de l'alu. |
| **Perceuse à Colonne d'Établi** | **Bosch PBD 40** | **✅ Achetée** | Moteur 710 W (230 V), 2 vitesses (200–850 et 600–2 500 tr/min), mandrin auto-serrant 1,5–13 mm (acier max Ø 13 mm), course 90 mm avec butée numérique, table 330 × 350 × 30 mm avec guide parallèle et serre-joint rapide | Perçage vertical guidé de l'aluminium et des tubes/cardans (ex. canon de perçage tibia, trous Ø 4,5 mm sous gabarit 3D des cornières basses `191,1 mm` hors course Z C500), chanfreinage manuel, et appui vertical broche à l'arrêt pour l'emmanchement droit des micro-roulements D-Hand. *(Les alésages H7 de goupilles restent réservés à la C500.)* |
| **Étau CNC Bas Profil** | **Datum Workholding (ex-Inception Machines) Low Profile Vice** (`1×`, `£104.95 HT`) | **✅ Acheté** | `210 × 75 × 20 mm`, ouverture max `128 mm`, corps alu CNC, mors réversibles acier trempé A2 (crantés prise `3 mm` / face lisse épaulement `3 mm`), lumières de fixation `75–100 mm` en `M6` | Bridage principal sur **NestWorks C500** préservant la course Z (`128 mm`) pour les bruts jusqu'à `Ø 120 × 50 mm` (Brides Épaules/Hanches, Moyeu `Ø 100`, Inserts `80 × 80`, tubes `60 × 60`, cornières `30 × 30`) ; montage ponctuel compatible sur **Bosch PBD 40** (`~95 mm`, vis `M6`). |
| **Butée de Répétabilité CNC** | **Datum Workholding Work Stop for Low Profile Vice** (`1×`, `£24.95 HT`) | **✅ Acheté** | Butée mécanique réglable montée à l'arrière de l'étau (pièces de largeur `20 à 150 mm`), dégagement total autour du contour pièce | Répétabilité rapide d'origine X sur les séries identiques D-Bot (`4×` Brides RS-04, `4×` Brides RB8016, `8×` Inserts Hanche, `16×` Spools D-Hand, `4×` Équerres) sans repalpage systématique entre chaque brut. |
| **Mors Doux Usinables (Soft Jaws)** | **Datum Workholding Soft Jaws for Low Profile Vice** (`3×` paires, `£8.95 HT`/paire) | **✅ Achetés** | 3 jeux de mors doux aluminium usinables pour empreintes sur mesure (`OP2`) | Allocation atelier C500 : **Paire 1** (cylindres `Ø 91,52` Moyeu Waist puis `Ø 105–120` Brides RS-04), **Paire 2** (séries prismatiques `8×` Inserts Hanche, `4×` Brides RB8016, `2×` Inserts Colonne, `4×` Équerres), **Paire 3** (bras, cou `6804-2RS` et `16×` Spools D-Hand `Ø 14 mm`). |

### Stock Atelier — Kit Prototypage Arduino UNO R4 WiFi (Hors Robot Embarqué)

> [!NOTE]
> **Statut : ✅ En stock atelier (cadeau reçu le 09/12/2026 — Kit RockBee / Arduino UNO R4 WiFi).**
> Réservé exclusivement aux **bancs d'essai sur table, tests capteurs et prototypage rapide** (strictement hors robot embarqué : pas de breadboard ni de fils DuPont sur D-Bot).

| Catégorie | Élément (Kit RockBee) | Qté | Statut | Utilité Atelier / Banc D-Bot |
| :--- | :--- | :---: | :---: | :--- |
| **Microcontrôleur** | **Arduino UNO R4 WiFi** (5 V, USB-C, ESP32-S3 Wi-Fi/BLE, matrice 12x8 LED, port Qwiic I2C) | 1 | **✅ En stock** | Contrôleur de banc autonome, génération de signaux de test, affichage état 12x8 LED *(attention : logique 5 V sur broches GPIO vs capteurs 3,3 V)*. |
| **Prototypage** | **Breadboard MB-102** (Stellarsource Electronic, 830 points) | 1 | **✅ En stock** | Montage temporaire sans soudure pour tests sur établi (ponts diviseurs, boutons, capteurs). |
| **Câblage Banc** | **Câbles DuPont Mâle-Mâle** (`20 pcs`) + **Femelle-Mâle** (`1 lot`) | 2 lots | **✅ En stock** | Connexions rapides entre modules de banc, sondes et cartes de test. |
| **Passifs** | **Résistances 220 Ohm** (`Resistor 220R`) | 2 sachets | **✅ En stock** | Limitation de courant LED, pull-up/pull-down ou tests rapides sur breadboard. |
| **Entrées TOR** | **Boutons-poussoirs** (`Button` avec capuchons colorés) | 1 sachet | **✅ En stock** | Simulation d'entrées manuelles sur banc (test `E-Stop`, déclenchement séquences). |
| **Commutation** | **Module Relais 5 V** (`5V Relay Module`, 1 canal) | 1 | **✅ En stock** | Commutation d'auxiliaires sur banc d'essai atelier (non retenu sur robot embarqué). |
| **Signalisation** | **Anneau LED** (`Ring LED`) + **Module Feu Tricolore** (`Traffic Signal Module`) | 1 + 1 | **✅ En stock** | Indicateurs visuels d'état sur banc de test (Vert / Orange / Rouge, alarme). |
| **Capteurs & Divers** | **Ultrasons** (`Ultrasonic Sensor`), **Tactile** (`Touch Sensor Module`), **Son** (`Sound Sensor Module`), **Moteur DC + Hélice** (`Direct Current Machine` + `Fan Blade`) | 1 lot | **✅ En stock** | Maquettes et prototypage annexe (hors architecture perception/audio D-Bot). |