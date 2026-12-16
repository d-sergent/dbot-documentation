---
type: study
title: Étude Cheville D-Bot — Historique Évolutif & Architecture Cardan
subsystem: Jambes_et_Pieds
status: archived
superseded_by: ./FINAL_CONSOLIDE_Jambes_et_Pieds.md
updated: 2026-12-13
depends_on:
  - ./FINAL_CONSOLIDE_Jambes_et_Pieds.md
---

# Étude Cheville D-Bot — Historique Évolutif & Architecture Cardan

Ce document retrace l'évolution des solutions envisagées pour la cheville du D-Bot, puis détaille l'architecture finale retenue : un **cardan central DIN 808** couplé à un **système différentiel à 2 bielles** (type Optimus), actionné par **2× RS-03 par cheville**.

---


## 📑 Sommaire

- [**1. Historique des Solutions Étudiées**](#1-historique-des-solutions-étudiées)
  - [Étape 1 — K-Bot Standard (Architecture de Base)](#étape-1-k-bot-standard-architecture-de-base)
  - [Étape 2 — Rotule GE12UK (Premier Pivot Envisagé)](#étape-2-rotule-ge12uk-premier-pivot-envisagé)
  - [Étape 3 — Ajout RS-00 Roll Direct-Drive (D-Bot V1)](#étape-3-ajout-rs-00-roll-direct-drive-d-bot-v1)
  - [Étape 4 — RS-06 "Sweet Spot" avec Tirant (D-Bot V2)](#étape-4-rs-06-sweet-spot-avec-tirant-d-bot-v2)
  - [Étape 5 — Architecture Cardan + Double Bielles (RETENUE ✅)](#étape-5-architecture-cardan-double-bielles-retenue)
- [**2. Architecture Retenue — Cheville Différentielle à Cardan**](#2-architecture-retenue-cheville-différentielle-à-cardan)
  - [Principe de Fonctionnement](#principe-de-fonctionnement)
  - [Bilan des Performances](#bilan-des-performances)
- [**3. Achats et Montage**](#3-achats-et-montage)
  - [A. Joint de Cardan Central](#a-joint-de-cardan-central)
  - [B. Fixation et Maintien Axial](#b-fixation-et-maintien-axial)
  - [C. Bielles (Pushrods) et Rotules](#c-bielles-pushrods-et-rotules)
  - [D. Protection (Soufflet)](#d-protection-soufflet)
- [**4. Impact sur la Configuration Globale**](#4-impact-sur-la-configuration-globale)

---

## 1. Historique des Solutions Étudiées

L'architecture de la cheville a traversé cinq itérations avant d'aboutir au design final.

### Étape 1 — K-Bot Standard (Architecture de Base)
Le K-Bot original utilise un seul **RS-02 monté en haut du tibia**, actionné via un mécanisme de **tirant (pushrod)** avec un ratio de levier ~2:1.
- **Couple effectif** : ~34 N.m (17 N.m × 2)
- **DOF** : 1 seul (Pitch)
- **Roll** : ❌ Absent
- **Problème** : Pas de stabilité latérale, marche uniquement sur sol plat.

### Étape 2 — Rotule GE12UK (Premier Pivot Envisagé)
Tentative d'ajout d'un pivot central avec une **rotule radiale GE12UK** (roulement lisse sphérique).
- **Débattement** : ±15° seulement
- **Problème** : Débattement insuffisant pour marcher sur des pentes, s'accroupir ou absorber les chocs. Le mécanisme arrive en butée mécanique rapidement, risquant de casser les pièces PA12-CF ou de griller les moteurs.
- **Verdict** : ❌ Écarté — limite cinématique trop basse.

### Étape 3 — Ajout RS-00 Roll Direct-Drive (D-Bot V1)
Ajout d'un **RS-00** (14 N.m, 310g) monté directement à la cheville pour le Roll, en conservant le RS-02+tirant pour le Pitch.
- **DOF** : 2 (Pitch + Roll)
- **Avantage** : Simple à implémenter, assemblage trivial.
- **Problème** : 310g de masse distale (inertie oscillante), RS-02+tirant toujours limité à ~34 N.m pour le Pitch (marche rapide impossible).
- **Analyse** : Voir [Analyse Biomécanique §7](../STUDY_Analyse_Biomecanique.md).

### Étape 4 — RS-06 "Sweet Spot" avec Tirant (D-Bot V2)
Remplacement du RS-02 par un **RS-06** (36 N.m, 621g) dans le tibia, avec tirant.
- **Couple Pitch effectif** : ~72 N.m (36 × 2)
- **Avantage** : Double le couple pour seulement +75g, marche rapide possible.
- **RS-00 Roll conservé** (14 N.m).
- **Analyse** : Voir [Cinématique §4.5](../STUDY_Cinematique_Moteurs.md).
- **Verdict** : ⚠️ Solution correcte mais le Roll reste au pic en marche rapide.

### Étape 5 — Architecture Cardan + Double Bielles (RETENUE ✅)
Abandon du tirant au profit d'un **cardan central** (DIN 808, acier C45) + **2 bielles rotulées** actionnées par **2× RS-03** par cheville.
- **Couple Pitch** : 120 N.m (2× 60 N.m en mode synchrone)
- **Couple Roll** : 120 N.m (2× 60 N.m en mode différentiel)
- **Masse distale** : ~0g (moteurs en haut du tibia)
- **Inspiré de** : Tesla Optimus (mécanisme à bielles parallèles)
- **Verdict** : ✅ **Architecture finale du D-Bot.**

---

## 2. Architecture Retenue — Cheville Différentielle à Cardan

### Principe de Fonctionnement

La cheville fonctionne en "trépied" :
- Le **Cardan Central** : Supporte 100% du poids du robot (~38-40 kg). Il permet un débattement très élevé (+30°/−45° en Pitch, ±25° en Roll) sans butée structurelle.
- Les **2 Bielles (Pushrods) à l'Arrière** : Reliées chacune à un RS-03 monté en haut du tibia.

```
      ┌─────┐
      │GENOU│
      └──┬──┘
         │
    ╔════╧════╗   ╔════╧════╗
    ║ RS-03 A ║   ║ RS-03 B ║  ← 2 moteurs HAUT du tibia
    ╚════╤════╝   ╚════╤════╝    (chacun 60 N.m pic, 880g)
         │             │
         │ Bielle A    │ Bielle B    ← Tubes carbone 3K
         │ (rotule M5) │ (rotule M5)   Ø10/8mm
         │             │
         ╰──────┬──────╯
                │
           ╔════╧════╗
           ║ CARDAN  ║  ← DIN 808, Série G, Acier C45
           ║ (pivot) ║    Supporte 100% du poids
           ╚════╤════╝
           ┌────┴────┐
           │  PIED   │
           └─────────┘

    A↓ + B↓ (même sens)    = PITCH (flexion/extension)
    A↓ + B↑ (sens opposé) = ROLL  (inversion/éversion)
```

### Bilan des Performances

| Paramètre | Valeur |
| :--- | :--- |
| **Couple Pitch effectif** | 120 N.m (2× RS-03 synchrones) |
| **Couple Roll effectif** | 120 N.m (2× RS-03 différentiels) |
| **Marge vs besoin statique (33 N.m)** | **+260%** |
| **Masse distale** | ~0g (moteurs haut du tibia) |
| **Débattement Pitch** | +30° / −45° |
| **Débattement Roll** | ±25° |
| **DOF total jambe** | 6 (Hanche P/R/Y + Genou + Cheville P/R) |
| **Moteurs par jambe** | 6 (2× RS-04 + 2× RS-03 hanche + 2× RS-03 cheville) |

---

## 3. Achats et Montage

### A. Joint de Cardan Central
Joint de cardan simple **Série G** (douilles lisses, résistantes aux chocs), norme DIN 808, acier C45, axe 12 mm.
- **Mouvement** : la transmission de couple se fait par montage à **rainure de clavette (Keyway)** de 4 mm.
- **Fournisseurs France** :
  - **Michaud Chailly** : Réf. A5-473-12 (qualité premium, option rainure).
  - **HPC Europe** : Réf. UJ-12.

### B. Fixation et Maintien Axial
L'axe en acier rectifié (12mm h6) doit être immobilisé axialement :
- **Bagues d'arrêt (Shaft Collars)** en acier, 2 parties (fendues), de chaque côté du cardan.
  - **HPC Europe** : BAG2-012 ou **Michaud Chailly / Ruland** : F2-39-12. Vis de classe 12.9.

### C. Bielles (Pushrods) et Rotules

#### Pourquoi des tubes en Carbone plutôt que de l'Aluminium ?
Le choix de tubes en **fibre de carbone 3K (Ø ext 10mm / Ø int 8mm)** au lieu de tiges en aluminium est fondamental pour la locomotion bipède, pour 4 raisons d'ingénierie :

1. **Résistance au Flambement (Compression extrême)** : Lors d'un pas dynamique, les bielles encaissent des forces massives (> 1500 N). La résistance au flambement dépend du module de Young (E). L'aluminium (69 GPa) plierait sous la charge à ce diamètre. Le carbone 3K pultrudé (E ~ 120-150 GPa) est plus de deux fois plus rigide.
2. **Réduction de l'Inertie Distale** : Toute masse située loin de la hanche coûte très cher en énergie lors de la phase oscillante (balancement de la jambe). Un tube carbone Ø10/8 pèse ~20 g/mètre, contre ~40 g/mètre pour l'alu. Ce gain en bas de la jambe permet des foulées plus rapides et réduit la chauffe des moteurs.
3. **Résistance à la Fatigue Cyclique** : À chaque pas, la bielle subit des stress alternés (Traction → Compression). L'aluminium finit par micro-fissurer (fatigue du métal). Le carbone a une résistance à la fatigue cyclique virtuellement infinie tant qu'il ne subit pas d'impact transversal direct.
4. **Intégration par Collage Bicomposant** : Tarauder un tube aluminium de 1mm d'épaisseur (10/8) est mécaniquement faible. Avec le carbone, on utilise **le collage structural à l'époxy** : on encolle une tige filetée M5 (acier) avec une résine époxy bicomposant (ex: Loctite EA ou DP490) et on l'insère dans le tube (Ø int 8mm est parfait pour accueillir la tige et la colle + insert 3D). Cela crée un joint indissociable sans jeu mécanique.
- **Rotules d'extrémité** : Embouts M5.
  - **Igus EBRM-05** (polymère, ultra léger)
  - **SAK 5 C** (acier/PTFE, sur 123Roulement).

### D. Protection (Soufflet)
Soufflet de protection en néoprène (vendu en option avec le cardan chez RS, Michaud ou HPC). Indispensable pour protéger l'articulation de la poussière.

---

## 4. Impact sur la Configuration Globale

L'adoption de cette architecture modifie la configuration moteur des jambes :

| Articulation | Moteur | Qté (×2 jambes) | Couple | Note |
| :--- | :---: | :---: | :---: | :--- |
| Hanche Pitch | RS-04 | 2 | 120 N.m | Inchangé (K-Bot) |
| Hanche Roll | RS-03 | 2 | 60 N.m | Inchangé |
| Hanche Yaw | RS-03 | 2 | 60 N.m | Inchangé |
| Genou Pitch | RS-04 | 2 | 120 N.m | Inchangé |
| **Cheville A** | **RS-03** | **2** | **60 N.m** | **NOUVEAU** (remplace RS-02 tirant) |
| **Cheville B** | **RS-03** | **2** | **60 N.m** | **NOUVEAU** (remplace RS-00 Roll) |

**Total moteurs jambes** : 12 (au lieu de 10 pour K-Bot + 2 RS-00 Roll précédents)
**Surpoids** : +2× (880g − 405g) + 2× (880g − 310g) = +950g + 1140g = **+2.09 kg** vs V1.
**Surcoût** : +2× (250 USD − 160 USD) + 2× (250 USD − 135 USD) = +180 USD + 230 USD = **+410 USD** vs V1.

> [!IMPORTANT]
> **Ce surpoids est en position BASSE (tibia)**, donc l'impact sur le centre de gravité est minimal. L'avantage de couple (+260% de marge) et la suppression de toute masse distale (~0g vs 310g/cheville) compensent largement.

---
*Étude réalisée en Février 2026. Basée sur les analyses biomécaniques documentées dans les Annexes 14 et 15.*