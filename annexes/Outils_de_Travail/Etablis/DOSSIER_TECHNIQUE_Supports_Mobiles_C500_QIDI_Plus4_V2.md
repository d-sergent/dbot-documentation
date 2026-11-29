---
title: "Dossier Technique de Référence V2 — Supports Mobiles Anti-Vibrations NestWorks C500 & QIDI Plus 4"
status: "Référence V2 Validée — Architecture Pieds Doublés Étagés Porteurs"
date: "2026-11-28"
remplace_v1: "./projet_supports_mobiles_anti_vibrations_nestworks_c500_qidi_plus_4.md"
audit_associe: "./AUDIT_Supports_Mobiles_C500_QIDI_Plus4.md"
tags: [dossier-technique, atelier, cnc, nestworks-c500, qidi-plus-4, menuiserie, anti-vibration, v2]
---

# Dossier Technique V2 : Supports Mobiles Haute Stabilité (NestWorks C500 & QIDI Plus 4)

> [!NOTE]
> **Évolution V1 -> V2 :** Ce document constitue la **référence de construction V2** issue de l'[AUDIT_Supports_Mobiles_C500_QIDI_Plus4.md](./AUDIT_Supports_Mobiles_C500_QIDI_Plus4.md). Il résout le défaut critique de vissage des traverses de la V1 grâce à l'architecture **Pieds Doublés Étagés Porteurs** (100 % en compression directe bois-sur-bois, prise SPAX `6 x 100 mm` portée à `55 mm`), tout en conservant **exactement les 4 plateaux en hêtre massif et les 6 barres `45 x 145 mm` déjà commandés**.

---

## 📑 Sommaire

- [1. Vue d'Ensemble & Spécifications Consolidées V2](#1-vue-densemble--spécifications-consolidées-v2)
  - [1.1 Tableau comparatif des deux établis](#11-tableau-comparatif-des-deux-établis)
  - [1.2 Politique de réglage final pour la NestWorks C500 (attente support)](#12-politique-de-réglage-final-pour-la-nestworks-c500-attente-support)
- [2. Nomenclature Consolidée V2 (BOM Ajustée Click & Collect)](#2-nomenclature-consolidée-v2-bom-ajustée-click--collect)
  - [2.1 Matériel issu de la commande Leroy Merlin (et retour unique)](#21-matériel-issu-de-la-commande-leroy-merlin-et-retour-unique)
  - [2.2 Compléments en rayon (Jour J) & Achats différés C500](#22-compléments-en-rayon-jour-j--achats-différés-c500)
  - [2.3 Bilan consommation quincaillerie (anti-pénurie)](#23-bilan-consommation-quincaillerie-anti-pénurie)
- [3. Architecture Structurelle V2 : Pieds Doublés Étagés Porteurs](#3-architecture-structurelle-v2--pieds-doublés-étagés-porteurs)
  - [3.1 Établi NestWorks C500 — Plans d'assemblage et nomenclature C1–C7](#31-établi-nestworks-c500--plans-dassemblage-et-nomenclature-c1c7)
  - [3.2 Établi QIDI Plus 4 — Plans d'assemblage et nomenclature Q1–Q5](#32-établi-qidi-plus-4--plans-dassemblage-et-nomenclature-q1q5)
- [4. Plan de Débit Optimisé V2 (12 Demi-Barres de 1,50 m)](#4-plan-de-débit-optimisé-v2-12-demi-barres-de-150-m)
  - [4.1 Schéma de coupe à l'échelle](#41-schéma-de-coupe-à-léchelle)
  - [4.2 Tableau de débit nominal (H_C500 = 282 mm)](#42-tableau-de-débit-nominal-h_c500--282-mm)
  - [4.3 Option Réhausse C500 jusqu'à H = 350 mm (après réponse NestWorks)](#43-option-réhausse-c500-jusquà-h--350-mm-après-réponse-nestworks)
- [5. Gamme de Montage Détaillée Étape par Étape (Zéro Collision Vis)](#5-gamme-de-montage-détaillée-étape-par-étape-zéro-collision-vis)
  - [5.1 Étape 0 — Contrôle, débit à la scie radiale et marquage](#51-étape-0--contrôle-débit-à-la-scie-radiale-et-marquage)
  - [5.2 Étape 1 — Assemblage des Échelles Intérieures (AVANT les flancs extérieurs)](#52-étape-1--assemblage-des-échelles-intérieures-avant-les-flancs-extérieurs)
  - [5.3 Étape 2 — Collage et vissage des Flancs Extérieurs Porteurs](#53-étape-2--collage-et-vissage-des-flancs-extérieurs-porteurs)
  - [5.4 Étape 3 — Fixation des 8 roulettes nivelables VEVOR GD-60FD](#54-étape-3--fixation-des-8-roulettes-nivelables-vevor-gd-60fd)
  - [5.5 Étape 4 — Pose et fixation invisible des 4 plateaux hêtre 36 mm](#55-étape-4--pose-et-fixation-invisible-des-4-plateaux-hêtre-36-mm)
  - [5.6 Étape 5 — Mise à niveau, découplage vibratoire et pose des machines](#56-étape-5--mise-à-niveau-découplage-vibratoire-et-pose-des-machines)
- [6. Check-List Logistique Jour J (Bois-d'Arcy - Versailles)](#6-check-list-logistique-jour-j-bois-darcy---versailles)

---

## 1. Vue d'Ensemble & Spécifications Consolidées V2

### 1.1 Tableau comparatif des deux établis

| Paramètre | Établi NestWorks C500 (V2) | Établi QIDI Plus 4 (V2) |
| :--- | :---: | :---: |
| **Dimensions plateau supérieur (L x P x ép.)** | `785 x 650 x 36 mm` (hêtre massif) | `650 x 650 x 36 mm` (hêtre massif) |
| **Dimensions tablette basse (L x P x ép.)** | `596 x 650 x 36 mm` (jeu `~9 mm`) | `460 x 650 x 36 mm` (jeu `~10 mm`) |
| **Section des pieds doublés étagés** | `90 x 145 mm` (2 x `45 x 145 mm`) | `90 x 145 mm` (2 x `45 x 145 mm`) |
| **Hauteur des pieds bois (`H_pied`)** | **`282 mm`** *(extensible jusqu'à `350 mm`)* | **`652 mm`** *(fixe)* |
| **Roulettes nivelables VEVOR `GD-60FD`** | `4 x` (`82 mm` nominal, capacité `500 kg`) | `4 x` (`82 mm` nominal, capacité `500 kg`) |
| **Hauteur plateau fini (sur roues)** | **`400 mm`** *(`468 mm` si `H = 350 mm`)* | **`770 mm`** |
| **Ouverture utile au-dessus tablette basse** | **`56 mm`** *(`124 mm` si `H = 350 mm`)* | **`326 mm`** |
| **Système anti-vibrations** | `4` plots Sylomer (`SR 42` ou `SR 55`) + `4` plaques rigides `100 x 100 mm` | `4` plots NPS `100 x 100 x 16 mm` + dalle béton `500 x 500 x 45 mm` (`~22–25 kg`) |
| **Gabarit machine (L x P x H fermée)** | `550 x 590 x 744 mm` (`~120–130 kg` prod.) | `505 x 487 x 550 mm` (`27 kg`) |
| **Niveau sommet machine (fermée)** | `~1 169 mm` (`1,17 m`) | `~1 381 mm` (`1,38 m`) |

### 1.2 Politique de réglage final pour la NestWorks C500 (attente support)

- **Couper dès maintenant :** tout l'établi **QIDI Plus 4** (`17` pièces `Q1–Q5`) peut être débité et monté immédiatement après le retrait en magasin.
- **Attendre la réponse de NestWorks avant de couper `C1` et `C2` de la C500 :** la hauteur capot ouvert n'étant pas publiée, conserver les barres destinées à `C1`/`C2` entières (`1,50 m`) en attendant le retour du support NestWorks (cf. mail prêt dans [AUDIT_Supports_Mobiles_C500_QIDI_Plus4.md](./AUDIT_Supports_Mobiles_C500_QIDI_Plus4.md#4-demande-à-envoyer-au-support-nestworks-copier-coller-1-clic)). Cela permet ensuite de choisir librement `H_pied` entre **`282 mm`** et **`350 mm`** sans changer un seul autre élément.

---

## 2. Nomenclature Consolidée V2 (BOM Ajustée Click & Collect)

### 2.1 Matériel issu de la commande Leroy Merlin (et retour unique)

| Action | Qté | Désignation | Référence | Prix TTC |
| :---: | :---: | :--- | :---: | :---: |
| **Conserver** | 1 | Plan de travail Hêtre massif `36 mm` (4 découpes sur mesure) | `26111795815961983` | 154,00 EUR |
| **Remise** | — | Remise Black Friday `-15 %` | `RN_15_PRODUIT_PREF_BF_2026` | -20,85 EUR |
| **Conserver** | 6 | Bois d'ossature sapin sec raboté `45 x 145 mm`, `3 m`, cl. 2 | `67798934` | 125,40 EUR |
| **Conserver** | 2 | Dalle anti-vibration NPS noir `600 x 600 x 8 mm` | `93836204` | 21,80 EUR |
| **Conserver** | 2 | Lot 4 roulettes pivotantes nivelables VEVOR `GD-60FD` | `89714404` | 67,80 EUR |
| **Conserver** | 1 | Vis SPAX T-STAR+ `6 x 100 mm` (boîte 100) | `66930640` | 29,90 EUR |
| **Conserver** | 1 | Vis STANDERS `5 x 70 mm` filetage partiel (boîte 200) | `87401796` | 10,90 EUR |
| **RENDRE** | -1 | Vis STANDERS tête fraisée `6 x 40 mm` (boîte 80) | `82231865` | **-10,90 EUR** |
| **Conserver** | 2 | Lot 20 rondelles acier zingué `Ø 6 x 18 mm` (40 pcs) | `82583113` | 7,98 EUR |
| **Conserver** | 1 | Vis STANDERS `4 x 30 mm` (boîte 100) | `82231877` | 8,99 EUR |
| **Conserver** | 1 | Lot 50 équerres SUKI (vis `3,5 x 14 mm` non utilisées sur ce montage) | `85018293` | 9,99 EUR |
| **Conserver** | 1 | Colle SADER Bois Pro D3 `250 g` | `69645352` | 12,90 EUR |
| | | **Sous-total commande ajustée (après retour `82231865`)** | | **428,81 EUR** |

### 2.2 Compléments en rayon (Jour J) & Achats différés C500

| Moment d'achat | Qté | Désignation | Usage V2 | Budget estimé |
| :---: | :---: | :--- | :--- | :---: |
| **Jour J (Rayon)** | 32 | Tirefonds tête hexagonale DIN 571 `Ø 6 x 60 mm` (ou `6 x 70 mm`) | Fixation des 8 platines `GD-60FD` avec rondelles `Ø 6 x 18 mm` | ~10,00 EUR |
| **Jour J (Rayon)** | 8 | Équerres de charpente renforcées (`60 x 60` ou `90 x 90 mm`, ép. `2–2,5 mm`) + ~50 vis `5 x 40 mm` | Verrouillage des 4 angles intérieurs de chaque ceinture haute | ~18,00 EUR |
| **Jour J (Rayon)** | 1 | Colle SADER Bois Pro D3 `250 g` supplémentaire (`69645352`) | Double encollage généreux sur `~0,62 m2` de joints | 12,90 EUR |
| **Jour J (Cour mat.)** | 1 | Dalle béton `50 x 50 cm` (ép. `4 à 5 cm`) | Masse d'inertie (`~22–25 kg`) sous la QIDI Plus 4 | ~7,00 EUR |
| **Différé (post-support)** | 4 | Plaques rigides de répartition `100 x 100 mm` (alu/acier `4–5 mm` ou CP bouleau `18 mm`) | Anti-poinçonnement entre pieds C500 et plots Sylomer | ~12–20 EUR |
| **Différé (post-support)** | 4 | Coussinets `Sylomer SR 42` ou `SR 55` (`100 x 100 x 25 mm`, Antivibratoire.be) | Isolation C500 (choisir `SR 55` si masse >= `120–130 kg`) | ~40–50 EUR |
| | | **Budget global estimé V2** | | **~530–545 EUR** |

### 2.3 Bilan consommation quincaillerie (anti-pénurie)

| Consommable | Qté disponible | Consommé C500 | Consommé QIDI | Total utilisé | Réserve |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **SPAX `6 x 100 mm`** | `100` | `32` (`C4`:16, `C5`:4, `C6`:12) | `36` (`Q4` haut:16, `Q5`:4, `Q4` bas:16) | **`68`** | `32` |
| **Vis `5 x 70 mm`** | `200` | `40` (`C2`:16, `C3` bouts:24) + `8` biais `C7` | `80` (`Q2`:32, `Q3` bouts:48) | **`128`** | `72` |
| **Tirefonds `6 x 60 mm`** | `32` | `16` | `16` | **`32`** | `0` |
| **Rondelles `Ø 6 x 18 mm`** | `40` | `16` | `16` | **`32`** | `8` |
| **Vis `4 x 30 mm`** | `100` | `48` (12 équerres x 4 vis) | `48` (12 équerres x 4 vis) | **`96`** | `4` |
| **Équerres SUKI** | `50` | `12` (plateaux) + `4` (`C7`) | `12` (plateaux) | **`28`** | `22` |
| **Équerres charpente** | `8` | `4` (angles hauts) | `4` (angles hauts) | **`8`** | `0` |

---

## 3. Architecture Structurelle V2 : Pieds Doublés Étagés Porteurs

Le principe mécanique est identique sur les deux établis :
1. **L'échelle intérieure (`45 mm` d'épaisseur)** est vissée en premier avec les **SPAX `6 x 100 mm`**. Comme la vis ne traverse que `45 mm` de demi-pied intérieur (`C1` ou `Q1`), elle **mord de `55 mm`** dans le bois de bout des traverses de largeur (`C4`, `C6`, `Q4`), soit **5,5 fois plus** qu'en V1.
2. **Le flanc extérieur porteur (`45 mm` d'épaisseur)** vient ensuite se coller et se visser face contre face (`5 x 70 mm`) par l'extérieur. La traverse de profondeur haute de `650 mm` (`C3` ou `Q3`) repose directement en **compression verticale bois-sur-bois** sur les demi-pieds/entretoises extérieurs (`C2` ou `Q2` + `Q3 bas`), transférant la charge directement vers les roulettes sans solliciter aucune vis en cisaillement.

### 3.1 Établi NestWorks C500 — Plans d'assemblage et nomenclature C1–C7

![Montage Établi NestWorks C500 V2](./media/etabli_c500_montage_v2.svg)

| Code | Qté | Désignation | Section (mm) | Longueur (mm) | Position & Rôle |
| :---: | :---: | :--- | :---: | :---: | :--- |
| **C1** | `4` | Demi-pied intérieur | `45 x 145` | `282` *(max `350`)* | `X = 45..90`, `Y = 0..145` et `505..650`, `Z = 0..282` |
| **C2** | `4` | Demi-pied extérieur porteur | `45 x 145` | `137` *(max `205`)* | `X = 0..45`, `Y = 0..145` et `505..650`, `Z = 0..137` — porte `C3` |
| **C3** | `2` | Traverse profondeur haute porteuse | `45 x 145` | `650` | `X = 0..45` et `740..785`, `Y = 0..650`, `Z = 137..282` (sur chant) |
| **C4** | `2` | Traverse largeur haute | `45 x 145` | `605` | `X = 90..695`, `Y = 0..45` et `605..650`, `Z = 137..282` (sur chant) |
| **C5** | `1` | Renfort central haut | `45 x 145` | `560` | `X = 370..415`, `Y = 45..605`, `Z = 137..282` (sur chant) |
| **C6** | `2` | Traverse largeur basse (à plat) | `145 x 45` | `605` | `X = 90..695`, `Y = 0..145` et `505..650`, `Z = 0..45` (à plat) |
| **C7** | `2` | Traverse profondeur basse (à plat) | `145 x 45` | `360` | `X = 0..145` et `640..785`, `Y = 145..505`, `Z = 0..45` (débord interne `55 mm` sous tablette) |

### 3.2 Établi QIDI Plus 4 — Plans d'assemblage et nomenclature Q1–Q5

![Montage Établi QIDI Plus 4 V2](./media/etabli_qidi_plus4_montage_v2.svg)

| Code | Qté | Désignation | Section (mm) | Longueur (mm) | Position & Rôle |
| :---: | :---: | :--- | :---: | :---: | :--- |
| **Q1** | `4` | Demi-pied intérieur | `45 x 145` | `652` | `X = 45..90`, `Y = 0..145` et `505..650`, `Z = 0..652` |
| **Q2** | `4` | Entretoise extérieure portante | `45 x 145` | `362` | `X = 0..45`, `Y = 0..145` et `505..650`, `Z = 145..507` — entre `Q3 bas` et `Q3 haut` |
| **Q3** | `4` | Traverse profondeur haute & basse porteuse | `45 x 145` | `650` | `X = 0..45` et `605..650`, `Y = 0..650`, `Z = 0..145` (bas) et `507..652` (haut) |
| **Q4** | `4` | Traverse largeur haute & basse | `45 x 145` | `470` | `X = 90..560`, `Y = 0..45` et `605..650`, `Z = 0..145` (bas) et `507..652` (haut) |
| **Q5** | `1` | Renfort central haut | `45 x 145` | `560` | `X = 302,5..347,5`, `Y = 45..605`, `Z = 507..652` (sur chant) |

---

## 4. Plan de Débit Optimisé V2 (12 Demi-Barres de 1,50 m)

### 4.1 Schéma de coupe à l'échelle

![Plan de Coupe 12 Demi-Barres V2](./media/plan_coupe_12_demi_barres_v2.svg)

### 4.2 Tableau de débit nominal (H_C500 = 282 mm)

Hypothèse de base : **6 barres de 3,00 m** coupées en deux sur le parking (`150 cm +/- 1 cm`), soit **12 demi-barres de `1 495 mm` utiles**.

| Demi-barres (`1,50 m`) | Qté barres | Pièces à débiter dans chaque demi-barre | Longueur cumulée | Marge restante |
| :--- | :---: | :--- | :---: | :---: |
| **Demi-barres 1 et 2** | `2` | `2 x Q1 (652 mm)` | `1 304 mm` | **`191 mm`** |
| **Demi-barres 3 à 5** | `3` | `2 x C3 ou Q3 (650 mm)` | `1 300 mm` | **`195 mm`** |
| **Demi-barres 6 et 7** | `2` | `1 x C4 (605 mm)` + `1 x C5 ou Q5 (560 mm)` + `1 x C2 (137 mm)` | `1 302 mm` | **`193 mm`** |
| **Demi-barres 8 et 9** | `2` | `1 x C6 (605 mm)` + `1 x Q4 (470 mm)` + `1 x C1 (282 mm)` | `1 357 mm` | **`138 mm`** |
| **Demi-barres 10 et 11** | `2` | `1 x Q4 (470 mm)` + `1 x Q2 (362 mm)` + `1 x C7 (360 mm)` + `1 x C2 (137 mm)` | `1 329 mm` | **`166 mm`** |
| **Demi-barre 12** | `1` | `2 x Q2 (362 mm)` + `2 x C1 (282 mm)` | `1 288 mm` | **`207 mm`** |

**Contrôle du compte exact (34 / 34 pièces, total net `15 772 mm`) :**
- QIDI (`17` pièces) : `Q1 (652) = 4/4` | `Q2 (362) = 4/4` | `Q3 (650) = 4/4` | `Q4 (470) = 4/4` | `Q5 (560) = 1/1`.
- C500 (`17` pièces) : `C1 (282) = 4/4` | `C2 (137) = 4/4` | `C3 (650) = 2/2` | `C4 (605) = 2/2` | `C5 (560) = 1/1` | `C6 (605) = 2/2` | `C7 (360) = 2/2`.

### 4.3 Option Réhausse C500 jusqu'à H = 350 mm (après réponse NestWorks)

Si la réponse de NestWorks autorise de relever le plateau C500 jusqu'à **`468 mm`** (pieds `350 mm`, ouverture tablette basse **`124 mm`**), les pièces `C1` passent de `282` à **`350 mm`** et `C2` de `137` à **`205 mm`** (`+68 mm` chacun) dans les **mêmes demi-barres** :
- Demi-barres 6 et 7 : `605 + 560 + 205 = 1 370 mm` (marge **`125 mm`**).
- Demi-barres 8 et 9 : `605 + 470 + 350 = 1 425 mm` (marge **`70 mm`**).
- Demi-barres 10 et 11 : `470 + 362 + 360 + 205 = 1 397 mm` (marge **`98 mm`**).
- Demi-barre 12 : `362 + 362 + 350 + 350 = 1 424 mm` (marge **`71 mm`**).

---

## 5. Gamme de Montage Détaillée Étape par Étape (Zéro Collision Vis)

### 5.1 Étape 0 — Contrôle, débit à la scie radiale et marquage

1. Laisser reposer les bois `24 à 48 h` dans le sous-sol si possible, puis contrôler l'équerrage d'un bout de chaque demi-barre à l'équerre de menuisier avant de tracer la première pièce.
2. Débiter à plat sur la scie radiale **Evolution R255SMS+** en utilisant une butée fixe pour les séries identiques (`Q1`, `C3/Q3`, `C4/C6`, `Q4`, `Q2`, `C1`, `C2`, `C7`).
3. Écrire immédiatement au marqueur le code (`C1` à `C7`, `Q1` à `Q5`) sur la tranche de chaque pièce, et appairer les couples intérieurs/extérieurs en inversant le cœur du bois pour neutraliser tout vrillage.

### 5.2 Étape 1 — Assemblage des Échelles Intérieures (AVANT les flancs extérieurs)

> [!CAUTION]
> **Ordre impératif :** Les traverses de largeur (`C4`, `C6`, `Q4`) et les renforts centraux (`C5`, `Q5`) DOIVENT être vissés dans les demi-pieds intérieurs (`C1`, `Q1`) **avant** de coller les flancs extérieurs (`C2/C3` et `Q2/Q3`). Une fois les flancs collés, l'accès pour les SPAX `6 x 100 mm` serait fermé.

1. **Assemblage des deux échelles avant/arrière (pour chaque établi) :**
   - Poser à plat sur le sol/établi deux demi-pieds intérieurs (`C1` ou `Q1`) et les traverses de largeur correspondantes (`C4` + `C6` pour C500 ; `Q4 haut` + `Q4 bas` pour QIDI).
   - **Vissage SPAX `6 x 100 mm` (embout `T-STAR+ T30`) :** traverser les `45 mm` de `C1`/`Q1` vers le bois de bout de la traverse (**`55 mm` de prise effective**). Placer `4` vis par extrémité sur chant (`145 mm` de haut -> cotes `25`, `60`, `95`, `130 mm`) et `3` vis sur la traverse basse à plat `C6` (`45 mm` de haut -> centrées à `Z = 22,5 mm`, réparties en profondeur à `Y = 25`, `72,5` et `120 mm` pour éviter les tirefonds de roulettes situés à `Y = 43,5` et `101,5 mm`).
   - *Astuce bois de bout :* un léger pré-perçage `Ø 3,5 mm` sur `30 mm` dans les extrémités des traverses garantit une concentricité parfaite sans éclatement.
2. **Contrôle d'équerrage :** mesurer les deux diagonales de chaque échelle avant et arrière (égalité à `+/- 1 mm`).
3. **Pose du renfort central haut (`C5` ou `Q5` — `560 mm`) :**
   - Tracer le milieu exact sur les traverses hautes avant et arrière (`X = 370..415` sur C500 ; `X = 302,5..347,5` sur QIDI).
   - Assembler `C5`/`Q5` à ras du haut entre les deux échelles avec `2` vis SPAX `6 x 100 mm` à chaque extrémité (`Z = 35` et `110 mm` depuis le haut).
4. **Verrouillage par équerres de charpente renforcées :**
   - Poser `4` équerres de charpente renforcées par établi (`vis 5 x 40 mm`) dans les 4 angles intérieurs de la ceinture haute (jonction `C1/C4` et `Q1/Q4 haut`).

### 5.3 Étape 2 — Collage et vissage des Flancs Extérieurs Porteurs

1. **Préparation des perçages lisses (`Ø 5,0 mm`) :**
   - Sur toutes les pièces extérieures (`C2`, `C3`, `Q2`, `Q3`), percer des **trous traversants de `Ø 5,0 mm`** aux emplacements des vis `5 x 70 mm` (`PZ2`). Fraisage léger côté extérieur pour que les têtes rentrent à fleur.
   - **Règle anti-collision avec les roulettes (`Z = 0..60 mm`) :** sur la zone basse (`Z < 65 mm`), placer les vis `5 x 70 mm` à `Y = 20 mm` et `Y = 125 mm` (jamais à `Y = 43,5` ou `101,5 mm` où passeront les tirefonds des roulettes).
   - **Nombre de vis `5 x 70 mm` par pièce :** `4` vis par `C2`, `6` vis à chaque extrémité de `C3`/`Q3` (zone `145 x 145 mm` en quinconce), `8` vis en quinconce par `Q2`.
2. **Double encollage SADER Bois Pro D3 :**
   - Appliquer une couche régulière sur les deux faces en contact (flanc extérieur + face externe de `C1`/`Q1`).
   - **Sur C500 :** poser `C2` (`137 mm`) à ras du bas, puis `C3` (`650 mm`) posée **en appui franc** au sommet des deux `C2` et à ras du haut de `C1` (`282 mm`). Visser immédiatement les `5 x 70 mm` en contrôlant l'affleurement parfait au sommet (surface de pose du plateau hêtre).
   - **Sur QIDI :** poser `Q3 bas` (`650 mm`) à ras du bas, `Q2` (`362 mm`) posée en appui dessus, puis `Q3 haut` (`650 mm`) posée en appui sur `Q2` et à ras du haut de `Q1` (`652 mm`).
3. **Pose des traverses basses de profondeur C500 (`C7` — `360 mm`, à plat) :**
   - Glisser les 2 `C7` entre les pieds avant et arrière (`Y = 145..505`, alignées à ras de la face extérieure `X = 0` -> débord interne `55 mm` de `X = 90` à `145` pour soutenir la tablette basse).
   - Maintenir chaque extrémité par `2` vis `5 x 70 mm` en biais (ou `1` équerre SUKI sous l'angle `X = 90`, `Y = 145`/`505`) ; la tablette basse vissée par-dessus verrouillera l'ensemble.
4. **Séchage :** essuyer immédiatement les coulures de colle au chiffon humide et laisser sécher au moins `4 à 12 h` avant mise sous charge.

### 5.4 Étape 3 — Fixation des 8 roulettes nivelables VEVOR GD-60FD

1. Retourner chaque châssis tête en bas sur une surface propre.
2. Centrer chaque platine `73 x 73 mm` sous chaque pied doublé `90 x 145 mm` :
   - En X (`90 mm`) : bord platine à **`8,5 mm`** des faces (`X_trous = 16 mm` et `74 mm`).
   - En Y (`145 mm`) : bord platine à **`36 mm`** des faces (`Y_trous = 43,5 mm` et `101,5 mm`).
   - Orienter les molettes de réglage vers les côtés accessibles (avant et côtés).
3. **Pré-perçage droit obligatoire :** tracer les 4 centres de trous oblongs et percer bien vertical à **`Ø 4,5 mm`** sur **`55 mm` de profondeur** (butée au ruban adhésif sur le foret).
4. **Serrage :** placer une **rondelle large `Ø 6 x 18 mm`** sur chaque **tirefond DIN 571 `6 x 60 mm`** (ou `6 x 70 mm`) et serrer à la douille de `10 mm` sans écraser les fibres.

### 5.5 Étape 4 — Pose et fixation invisible des 4 plateaux hêtre 36 mm

1. Remettre les châssis sur leurs roulettes et descendre les patins caoutchouc au sol pour bloquer tout mouvement.
2. **Tablettes basses (`596 x 650` sur C500, `460 x 650` sur QIDI) :**
   - Poser la tablette en place avec jeu symétrique (`~4,5 mm` de chaque côté sur C500, `~5 mm` sur QIDI).
   - Fixer par-dessous avec **6 équerres SUKI** + **vis `4 x 30 mm`** :
     - Sur C500 : `3` à gauche sur `C7` + `3` à droite sur `C7` (ou `2` AV + `2` AR + `2` latérales).
     - Sur QIDI : **`3` sur `Q4` avant + `3` sur `Q4` arrière** (les côtés `Q3` sont hors de la tablette).
3. **Plateaux supérieurs (`785 x 650` sur C500, `650 x 650` sur QIDI) :**
   - Aligner le plateau à fleur du cadre haut.
   - Fixer par-dessous avec **6 équerres SUKI** réparties sous les traverses (`2` sur `C3`/`Q3` gauche, `2` sur `C3`/`Q3` droite, `1` sur `C4`/`Q4` avant, `1` sur `C4`/`Q4` arrière).
   - **Règle d'or anti-fendage du hêtre :**
     - Côté sapin : pré-perçage `Ø 2,5 mm`, vis `4 x 30 mm`.
     - Côté hêtre `36 mm` : **pré-perçage obligatoire `Ø 3,0 mm` sur `25 mm` de profondeur exacte** (butée ruban adhésif impérative pour ne jamais traverser les `36 mm`), vis `4 x 30 mm`.
     - Sur les équerres avant et arrière (perpendiculaires au fil du hêtre), élargir les trous de l'équerre côté plateau à `Ø 6 mm` (avec petite rondelle sous la tête de vis) pour absorber le retrait/gonflement hygrométrique en sous-sol (`+/- 2 à 4 mm`).

### 5.6 Étape 5 — Mise à niveau, découplage vibratoire et pose des machines

1. **Mise à niveau au sol :** placer les deux établis à leur emplacement définitif, descendre les patins caoutchouc `GD-60FD` jusqu'à décoller les roues de `1 à 2 mm` et régler la planéité au niveau à bulle dans les deux axes.
2. **Installation QIDI Plus 4 (réalisable immédiatement) :**
   - Découper au cutter les 2 dalles NPS `600 x 600 x 8 mm` en **8 carrés de `100 x 100 mm`** (soit **4 plots doubles de `100 x 100 x 16 mm`**).
   - Disposer ces 4 plots aux 4 coins d'un carré de `500 x 500 mm` centré sur le plateau `650 x 650 mm`.
   - Poser la dalle béton `50 x 50 cm` dessus, centrer la QIDI Plus 4 (`505 x 487 mm`) sur la dalle, puis lancer une calibration **Input Shaper** complète.
3. **Installation NestWorks C500 (à réception des données support et des plots) :**
   - Positionner les **4 coussinets Sylomer (`SR 42` ou `SR 55`, `100 x 100 x 25 mm`)** aux cotes exactes d'entraxe confirmées par NestWorks.
   - Poser **1 plaque rigide `100 x 100 mm`** (alu/acier `4–5 mm` ou CP bouleau `18 mm`) sur chaque plot pour éviter tout poinçonnement.
   - Poser la NestWorks C500 à 2 ou 3 personnes (ou palan/chèvre d'atelier selon `120–130 kg`), puis vérifier que l'écrasement des 4 plots est homogène (`~1,7 à 2,5 mm` sous charge statique).

---

## 6. Check-List Logistique Jour J (Bois-d'Arcy - Versailles)

- [ ] **Comptoir Retour / SAV :** rendre la boîte de vis STANDERS `6 x 40 mm` (`82231865`, `-10,90 EUR`).
- [ ] **Rayon Quincaillerie :** prendre `32` tirefonds tête hexagonale DIN 571 `Ø 6 x 60 mm` (ou `6 x 70 mm`), `8` équerres de charpente renforcées + `~50` vis `5 x 40 mm` (vérifier présence de forets `Ø 3,0` et `Ø 5,0 mm` et douille `10 mm`).
- [ ] **Rayon Colles :** prendre `1` flacon supplémentaire de colle SADER Bois Pro D3 `250 g` (`69645352`).
- [ ] **Cour Matériaux :** choisir `1` dalle béton `50 x 50 cm` (ép. `4–5 cm`) parfaitement plane et sans angle ébréché.
- [ ] **Comptoir Découpe Bois :** mesurer au mètre ruban les 4 panneaux hêtre `36 mm` avant de quitter le magasin (`785 x 650`, `650 x 650`, `596 x 650`, `460 x 650 mm`).
- [ ] **Parking (Tesla Model Y, banquette rabattue) :** protéger le coffre avec une couverture, tracer précisément le milieu des 6 barres `45 x 145 mm` de 3 m à **`150 cm +/- 1 cm`** avant de couper à la scie sur batterie (marge mini garantie : `13,8 cm` sur les 12 demi-barres).
