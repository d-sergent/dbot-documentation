---
type: bom
title: Liste des Achats (BOM Consolidée)
subsystem: Gestion_Projet
status: active
superseded_by: ""
updated: 2026-11-28
depends_on:
  - ../01_Mecanique_et_Chassis/Torse_et_Bassin/FINAL_BOM_Torse_et_Waist_D-Bot.md
  - ./FINAL_Architecture_Master_V1_Hybride.md
---

# Liste des Achats (BOM Consolidée)


## 📑 Sommaire

- [**1. Visserie & Fixations (Hardware)**](#1-visserie--fixations-hardware)
  - [Quantités Requises (D-Bot + 2x RS-05)](#quantités-requises-d-bot--2x-rs-05)
  - [Liens d'Achat Recommandés](#liens-dachat-recommandés)
  - [Inserts Filetés (Heat-set)](#inserts-filetés-heat-set)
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

---

## 1. Visserie & Fixations (Hardware)
**Stratégie** : Utilisation de vis **DIN 912 (Tête Cylindrique)** en Acier Inoxydable A4/A2 pour l'électronique, carénages et fraisées, et **Acier 12.9 Geomet** (anti-corrosion zinc-lamellaire) / **Acier 12.9 Noir** pour les axes moteurs et traversées de force.

> [!NOTE]
> **Lot Visserie Bricovis Black Friday (`✅ Validé / Commandé le 23/11/2026`)** : Commande groupée couvrant la visserie Torse/Waist/Bassin + stock membres/mains : `TCHC DIN 912 Acier 12.9 Geomet` (`M4x12` x50, `M4x16` x100, `M4x20` x25, `M4x25` x25, `M4x30` x15, `M5x16` x30, `M5x20` x15, `M5x25` x15), `Acier 12.9 Noir` (`M4x14` x20, `M5x35` x10, `M5x70` x10, `M5x80` x6), `Inox A4/A2` (`M2.5x14` x15, `M3x6` x50, `M3x8` x100, `M3x10` x100, `M3x12` x50, `M4x18` x15, `M5x50` x15), `Tête Basse DIN 7984` (`M3x12 A2` x20, `M4x25 8.8 Zingué` x35), `FHC DIN 7991 A4` (`M3x8` x20, `M4x30` x20, `M5x18` x10, `M5x25` x15), `STHC DIN 913 A4` (`M3x4` x20), `Nord-Lock NL4 Delta-Protekt KL100` (x50 paires), `Nylstop DIN 985 A4` + `Écrous DIN 934 A2` + `Rondelles DIN 125A A4` (`M2.5/M3/M4/M5`), et `Goupilles rectifiées m6 DIN 7` (`Ø 2x6 A4` x50, `Ø 3x14 A1` x10). **Reste hors Bricovis** : `4x Entretoises Nylon M2.5 H=3mm`, `6x Aimants N52 + 6x Disques`, `8x Axes inox 3x55 mm` et roulements `2RS`.

### Quantités Requises (D-Bot + 2x RS-05)
| Type | Diamètre | Longueur | Quantité Est. | Usage |
| :--- | :--- | :--- | :--- | :--- |
| **Vis CHC** | M2.5 | 14mm (Inox A2) | 4 (+ stock 10) | Fixation traversante IMU Torse (SparkFun BMI270) sur colonne 5 mm |
| **Écrous Nylstop** | M2.5 | DIN 985 (Inox) | 4 (+ stock 10) | Blocage anti-vibrations IMU Torse flanc gauche |
| **Entretoises Nylon** | M2.5 | H = 3,0 mm (Øext 5 mm) | 4 (+ stock 10) | Isolation électrique diélectrique PCB IMU vs Alu 7075-T6 |
| **Rondelles plates** | M2.5 | DIN 125A (Inox) | 4 (+ stock 10) | Rondelles d'assise sous écrous Nylstop M2,5 |
| **Goupilles cylindriques** | Ø 3,0 mm | 14 mm (ISO 8734 m6) | 4 (+ stock 2 = 6) | Positionnement positif absolu 0,005 mm sandwich colonne Carré 80×80 mm (Z=±40 mm, Y=±40 mm) — Jonction coupe droite 100 mm |
| **Vis CHC** | M3 | 6mm - 12mm | ~240 | Fixations électroniques, caches, small motors |
| **Vis CHC** | M3 | 10 mm (DIN 912, Inox 18-8, McMaster `91292A113` / 316 `92290A113`) | 6 *(1x en `v42`)* (+ stock 10) | Fixation directe Rotor RS-06 ➔ Moyeu Sandwich Waist (6 perçages sur PCD Ø 24 mm) |
| **Vis CHC Tête Basse** | M3 | 12 mm (DIN 7984, Inox 18-8, McMaster `92855A313`) | 8 *(1x en `v42`)* (+ stock 10) | Fixation directe Stator RS-06 ➔ Traverse Renfort Bassin (Option 1 Validée, air gap 1,48 mm) |
| **Vis CHC** | M4 | 10mm - 15mm | ~160 | Structure principale, moteurs RS-01-RS-04 |
| **Vis CHC** | M4 | 14 mm (DIN 912, Acier cl. 12.9 Noir, McMaster `91290A150`) | 4 (+ stock 10) | Fixation pied `Corniere_Basse_7075` ➔ `Waist_Plate_7075` (`Z = 1043,5 mm`) |
| **Vis CHC** | M4 | 16 mm (DIN 912, Inox 316, McMaster `92290A154`) | 8 (+ stock 10) | Brides étagées en L `RB8016` sur Traverse (`4x`) + Plaque de Cou ➔ Équerres cou (`4x`) |
| **Vis CHC** | M4 | 16 mm (DIN 912, Inox 18-8, McMaster `91292A118` / Acier zingué cl. 8.8 `90128A214`) | 2 (`91292A118`) + 16 (`90128A214`) | Cornières hautes ➔ Ceinture (`2x` `91292A118`) + Zone mince Brides `v87` Épaules & Hanches ➔ stators `RS-04` (`8+8 = 16x` `90128A214` en `Torse-123 v42`) |
| **Vis CHC** | M4 | 18 mm (DIN 912, Inox 316, McMaster `92290A161`) | 6 (+ stock 10) | `Support Batterie Central` (`2x`) & pied `Plastron_Ventral_Torse` / Waist (`4x`) |
| **Vis CHC** | M4 | 20 mm (DIN 912, Inox 316, McMaster `92290A168`) | 10 (+ stock 15) | `Waist_Plate_7075`, `Equerre waist`, `Plastron` & `Cou` (`Z = 1038..1459 mm`) |
| **Vis CHC** | M4 | 25 mm (DIN 912, Inox 18-8, McMaster `91292A122`) | 14 (+ stock 10) | Fixation ceinture alu 3 mm / cornières (6x) + Traversée transversale Y des 4 Montants `20x20` Pont de Hanches `v42` (8x) |
| **Vis CHC Tête Basse** | M4 | 25 mm (DIN 7984, Inox 18-8, McMaster `92855A422`) | 22 (+ stock 10) | Zone épaisse `18,2 mm` Brides `v87` sur stators `RS-04` : Épaules (`10x`) + Hanches (`12x` en `Torse-123 v42`) |
| **Vis CHC** | M4 | 30 mm (DIN 912, Inox 18-8, McMaster `91292A130` / Acier 12.9 `91290A180`) | 2 (+ stock 10) | Fixation supérieure des 2 cornières hautes sur Hub Bride Épaule `18,2 mm` |
| **Vis FHC** | M4 | 30 mm (ISO 10642, Inox 18-8, McMaster `92125A220`) | 8 (+ stock 10) | Vissage des `2x semelle éclisse` ➔ `2x Insert` 15° (`Z = 1314,5..1366,2 mm`) |
| **Rondelles Nord-Lock** | M4 | Paire NL4 anti-vibration (McMaster `91812A252`) | 44 (+ stock 10) | Torse (`24x` : brides épaules `18`, cornières hautes `2`, cornières basses `4`) + Hanches Pont de Hanches (`20x` en `Torse-123 v42`) |
| **Écrous Nylstop** | M4 | DIN 985 (Inox 18-8, McMaster `93625A150`) | 36 (+ stock 15) | Torse (`28x`) + Pont de Hanches montants `20x20` (`8x`) en `Torse-123 v42` |
| **Rondelles plates** | M4 | DIN 125A (Inox 18-8, McMaster `93475A230`) | 56 (+ stock 20) | Torse (`44x`) + Pont de Hanches (`12x`) en `Torse-123 v42` |
| **Aimants Néodyme N52** | Ø 10 mm | Ép. 3,0 mm fraisé M3 (McMaster `5862K12`) | 6 (+ stock 6) | Maintien magnétique 129 N carénage lombaire Quick-Swap (sans outil) |
| **Disques ferromagnétiques** | Ø 10 mm | Ép. 1,5 mm acier zingué (McMaster `91090A102`) | 6 (+ stock 6) | Pastilles de contact ferromagnétique collées sur berceau C2 |
| **Vis FHC** | M5 | 18 mm (DIN 7991, 90°, Inox 18-8, McMaster `92125A213`) | 4 (+ stock 6) | Liaison `Traverse_Renfort_Bassin` ➔ `4x Inserts Hanche Haut` (Pont de Hanches `Torse-123 v42`) |
| **Vis CHC** | M5 | 20 mm (DIN 912, Inox 316, McMaster `92290A242`) | 4 (+ stock 6) | Liaison `Selle de Pont Pelvis` ➔ `4x Inserts Hanche Bas` (Pont de Hanches `Torse-123 v42`) |
| **Vis FHC** | M5 | 25 mm (DIN 7991, 90°, Inox 316, McMaster `92125A230`) | 4 (+ stock 10) | Fixation Traverse Renfort Bassin ➔ Bâti Pelvis PA12-CF (affleurantes à 0,0 mm) |
| **Vis CHC Noir** | M5 | 25 mm (ISO 4762, Inox 18-8 Noir, McMaster `90348A023`) | 4 (+ stock 6) | Traversées sandwich `colonne` + `semelles éclisses` (`Z = 1295,3` & `1385,3 mm`) |
| **Vis CHC** | M5 | 35 mm (DIN 912, Acier 12.9, McMaster `91290A661`) | 4 (+ stock 6) | Assemblage interne caisson `Selle de Pont Pelvis` (semelle 12 mm + joues 10 mm) |
| **Vis CHC** | M5 | 50 mm (ISO 4762, Inox 18-8, McMaster `91290A242`) | 6 (+ stock 6) | Traversées haut de colonne / Équerres cou (`Z = 1453,6..1460,0 mm` en `Torse-123 v42`) |
| **Vis CHC** | M5 | 70 mm (DIN 912, Acier 12.9, McMaster `91290A272`) | 4 (+ stock 4) | Traversée verticale `Brides Épaules` ➔ `Tube transverse 60x60` (Épaules uniquement) |
| **Vis CHC** | M5 | 80 mm (DIN 912, Acier 12.9, McMaster `91290A276`) | 2 (+ stock 4) | Bridage vertical `Selle de Pont` ➔ `Tube 60x60 L=46,33 mm` ➔ `Bossages Brides Hanches` (`v42`) |
| **Écrous Nylstop** | M5 | DIN 985 (Inox 18-8, McMaster `93625A200`) | 6 *(+8 `90631A113`)* | Pont de Hanches (`4x M5x35` + `2x M5x80` = 6x `93625A200`) |
| **Écrous frein / hex** | M5 | DIN 985 / DIN 934 (Inox 18-8, McMaster `90631A113`) | 8 *(+4 pelvis)* | Sandwich colonne (`4x`) + traverses épaules (`4x`) en `Torse-123 v42` |
| **Rondelles plates** | M5 | DIN 125A (Inox 18-8, McMaster `93475A240`) | 32 (+ stock 20) | Torse (`16x`) + Pont de Hanches (`16x`) en `Torse-123 v42` |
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
| **Alimentation Servos** | **DROK 48V→12V 25A (IP67)** | 2 | **✅ Reçus** : 1 par bras, monté sur l'avant-bras pour dissipation thermique. |
| **Fusible Réarmable** | **PTC 15A** | 2 | 1 par main, protection surcourant de la ligne 12V. À commander. |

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
| **PCB Paume eFlesh** | **WowRobo eFlesh Array** (5× MLX90393) | 4 | **✅ Achetés** (lot global de 20) : 2 arrays par paume (Option B). |
| **PCB Doigt eFlesh** | **PCB Custom 10 × 10 mm (ou 10 × 14 mm)** | 10 | 5 par main (1 par doigt), avec 1× MLX90393. À faire fabriquer (JLCPCB PCBA). |
| **Micro-Hub Tactile & Moteur** | **Seeed Studio XIAO ESP32-S3 (Pack 3PCS)** | 1 (pack) | **✅ Acheté (Pack 3PCS)** : Permet d'équiper les 2 mains (1 par main). Cerveau local de la main (Ganglion). |
| **Adaptateur UART Moteurs** | **Serial Bus Servo Adapter (A) (Waveshare SKU: 25514)** | 2 | Convertit le signal RX/TX de l'ESP32 en signal TTL Half-Duplex (Data unique) pour les moteurs Feetech. |
| **Cordon Data** | **Câble JST-SH 4 broches (STEMMA QT / Qwiic)** | 16 | 8 par main, femelle-femelle, longueur 100mm. À commander. |
| **Aimants Doigts** | **Néodyme S-03-01-N (Disque Ø3 × 1 mm)** | 10 | 5 par main, insérés dans la pulpe TPU. **✅ Achetés** (lot global de 40). |
| **Aimants Paume** | **Néodyme W-05-N (Cube 5 × 5 × 5 mm)** | 4 | 2 par main, insérés dans la paume TPU. **✅ Achetés** (lot global de 10). |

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

> **Note** : Voir [Étude Main Robotique](../01_Mecanique_et_Chassis/Bras_et_Mains/STUDY_Main_D_Hand.md) pour l'architecture D-Hand Hybrid consolidée.


### Autres Composants Électroniques
| Composant | Modèle | Quantité | Note |
| :--- | :--- | :--- | :--- |
| Distribution Centrale | **Busbar double cuivre (Busbar 2 voies)** 12 x M4, 150A + Couvercle | 1 | (**✅ Acheté**) Torse. Distribution centrale validée 48V/150A. |
| Distribution Jambes | **Mini-busbars 6 bornes** cuivre, 60V+ | 2 | Splitters locaux bassin G/D. Amazon `"bus bar 6 way marine"`. ~8-12 €/pce |
| Splitters Bras/Cou | **WAGO 221-413 / 221-415** | 10 (**✅ Achetés**) | Splitters locaux dans les bras (2×WAGO-415 par bras) et le cou (WAGO-413). 32A / 450V sans soudure. |
| Fusibles par zone | **Porte-fusible lame en ligne** + fusibles 80A ×1 + 50A ×2 + 30A ×2 + 5A ×1 | 6 | Isolation de faute par membre. Amazon `"porte-fusible lame automobile en ligne"`. ~3-5 € le lot |
| Connecteurs XT60/XT30 | **Connecteurs nus Mâle/Femelle (pré-étamés)** | 1 lot | (**✅ Achetés**) Pour fabriquer les pigtails sur-mesure des moteurs et les troncs détachables. |
| Câbles de Puissance | **Rouleaux Silicone 14 AWG et 18 AWG** | 1 lot | (**✅ Achetés**) Rouge + Noir. 14 AWG (troncs/gros moteurs), 18 AWG (rouleau 30m pour petits moteurs). |
| Alimentation Labo | **Wanptek DPS605U** (60V/5A) | 1 (**✅ Achetée**) | Indispensable Phases 1-4 (48V). Limite 3A pour RS-04/05 (voir [§4c](../02_Electronique_et_Energie/STUDY_Electronique_Historique.md#4c-séquence-de-validation--wanptek--batterie)). Manuel : [dps605U.pdf](./manuels/dps605U.pdf). |
| Interface CAN — Bus Cou | **InnoMaker USB2CAN-C** | 1 (**✅ Acheté**) | Bus Cou : RS-05 Pan + Tilt (2 moteurs). Manuel : [usb2can.pdf](./manuels/usb2can.pdf). |
| Interface CAN — Bus Membres | **CANable Pro** (isolation galvanique 2.5kV, firmware candleLight) | 4 (**✅ Achetés**) | 1 par membre (Bras G, Bras D, Jambe G, Jambe D). Isolation 2.5kV validée. |
| Hub USB | **Hub USB 3.0 Industriel Alimenté (7+ ports)** | 1 | Modèle recommandé : **Sabrent Aluminum 7-Port** ou **StarTech Metal Hub**. Alimenté sur le rail 12V (via Buck) pour stabiliser les 5 bus CAN + Spresense + 2× U2D2. |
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
- **Shield d'extension CAN (Nouveau)** : **Teensy 4.1 Triple CAN Board avec LCD (SK Pang)** (Quantité : 2).
    - [Lien fabricant (SK Pang UK)](https://www.skpang.co.uk) / [Lien revendeur (Buyzero DE)](https://buyzero.de).
    - Remplace l'achat de 6 transceivers nus. Se clipse sur le Teensy et fournit directement 3 borniers CAN (2x CAN 2.0B + 1x CAN-FD) propres, intégrant les transceivers et résistances de terminaison 120 ohms.
    - *Écran LCD 240x240 intégré* : Permet d'afficher la télémétrie des moteurs (température, courant, erreurs CAN) directement sur le torse du robot sans brancher d'écran à la Jetson.
    - *Alimentation intégrée* : Dispose d'un régulateur de tension Buck (7V-24V). Vous pouvez l'alimenter directement depuis votre convertisseur 12V DROK existant pour alimenter le Teensy.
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
| **Capteurs plantaires** | FSR 402 (Force Sensing Resistor) | 8 (4/pied) | Mesure du Centre de Pression (CoP) — connectés aux ADC Spresense |
| *Alternative IMU* | *Sony Multi-IMU Add-on Board* | *1* | *16 MEMS, précision classe FOG — si besoin haute précision* |

### Sécurité & Gestion d'Énergie (Power Management)
| Composant | Référence | Rôle |
| :--- | :--- | :--- |
| **Régulateur Veille** | **Mean Well DDR-15G-5** (ou Buck 60V->5V) | Alimente la Spresense en permanence (Always-On). |
| **Switch Puissance** | **Infineon BTS50085-1TMA** (ou MOSFET Opto) | Coupe le 48V (Jetson/Moteurs) sur ordre de la Spresense. |
| **Pont Diviseur** | Résistances 150kΩ + 10kΩ | Surveillance de la tension batterie 13S (48V). |
| **Condensa.** | 1000µF / 63V (Low ESR) | Filtrage des pics de tension au branchement. |
| **Connecteur** | **Anderson SB50** (anti-spark) ou XT90-S | Connecteur haute puissance pour batterie 13S NMC 48V. |
| **Batterie Phase 1 (prototype)** | **Batterie VAE 48V 13S NMC 10Ah BMS 30A+** (format boîte, connecteur XT60) | ~180-350 €. Sources vérifiées FR : [Save My Battery](https://www.savemybattery.fr) (~350€) ou [Yose Power](https://www.yosepower.com) (~250€) ou Amazon.fr (`"batterie 48V 13S 10Ah BMS"`). **Vérifier : BMS 13S, ≥30A continu, connecteur XT60.** Voir [§4](../02_Electronique_et_Energie/STUDY_Electronique_Historique.md#4-alimentation--batterie). |
| **Batterie Phase 2 (production)** | **Pack sur-mesure 48V 13S NMC, forme optimisée** | ~400-700 €. À commander quand le torse CAO est figé : [OZO Electric](mailto:batteries@ozo-electric.com) ou [Save My Battery](https://www.savemybattery.fr) ou [Neogy](https://www.neogy.fr). |
| **Chargeur 13S** | **54.6V CC/CV 4-5A** | Chargeur dédié Li-ion 13S NMC (souvent livré avec la batterie VAE). |
| ~~**LiDAR**~~ | ~~**Unitree L2**~~ | ⚠️ **Repoussé à la V2**. SLAM assuré par l'OAK-D Pro en V1. Voir [Analyse LiDAR](../04_Perception_et_Sensors/STUDY_LiDAR_Slam.md). |
| **Solénoïdes de Blocage** | [LEX-SOLEN-04 (Push Pull 12V)](https://www.lextronic.fr/solenoide-electroaimant-12v-lexsolen04-58749.html) | 2 (**✅ Achetés**) | Verrouillage statique du Tilt de tête (Parking Brake). |
| **Driver Solénoïde** | **Module Dual MOSFET D4184 (Logic Level)** | 1 | Indispensable : Ce modèle réagit bien au 3.3V de la Jetson (évite la surchauffe vs IRF520). |
| **Protection Inductive** | **Diode 1N4007** | 2 | **CRITIQUE** : À visser sur les borniers en parallèle du solénoïde pour absorber le pic de coupure. |
| **Buck 12V (Logique)** | **Buck DC-DC 60V In / 12V 10A Out** | 1 | Alimentation Hub USB (5A) + Solénoïdes Tête (2A). |
| **Buck 12V (Puissance)** | **Convertisseur DROK 48V→12V 25A (IP67)** | 2 | **Dédié** : 1 convertisseur par bras (2 au total) pour alimenter les 16x servomoteurs Feetech des mains. **✅ Reçus** |
| **Hub USB Central** | **10 Ports USB 3.0 Alimenté** | 1 | **Minimum 10 ports**. Modèles : **StarTech ST103008U2C** (Top) ou **Sabrent HB-BU10** (Compact). |
| **Régulateurs Locaux** | **AMS1117-3.3** (LDO 3.3V 800mA) | 4 | **Crucial** : Alimente FSR localement. |
| **Micro-Hubs Tactiles** | **ESP32-S3-DevKitC-1** (ou similaire) | 2 | **Option B** : Acquisition eFlesh USB pour les mains. |

### Interface CAN & Perception

| Composant | Référence / Modèle | Qté | Usage |
| :--- | :--- | :---: | :--- |
| **Adaptateur USB-CAN** | **InnoMaker USB2CAN-C** | 1 | Bus Cou (basé sur firmware `gs_usb`). |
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