---
type: study
title: 'Étude Comparative : Conception, Squelettisation & Hybridation du Fémur (Cuisse)'
subsystem: Jambes_et_Pieds
status: historical
superseded_by: ''
updated: '2026-10-07'
depends_on: []
---

# Étude Comparative : Conception, Squelettisation & Hybridation du Fémur (Cuisse)

Ce document présente l'analyse d'ingénierie mécanique justifiant le rejet du tube carbone rond pour le fémur du D-Bot, l'étude comparative de 3 concepts alternatifs (Poutre en U, Treillis, Hybride), et fournit les directives FAO précises pour l'usinage sur la CNC NestWorks C500 et l'impression 3D Nylon-Carbone.

---


## 📑 Sommaire

- [**1. Pourquoi le Tube Carbone Rond est rejeté pour le Fémur ?**](#1-pourquoi-le-tube-carbone-rond-est-rejeté-pour-le-fémur)
- [**2. Comparatif des 3 Concepts Alternatifs pour le Fémur**](#2-comparatif-des-3-concepts-alternatifs-pour-le-fémur)
  - [Concept 1 : La Poutre en U (Aluminium Plein CNC)](#concept-1-la-poutre-en-u-aluminium-plein-cnc)
  - [Concept 2 : L'Exosquelette en Treillis (Plates Carbone + Entretoises Alu)](#concept-2-lexosquelette-en-treillis-plates-carbone-entretoises-alu)
  - [Concept 3 : La Structure Hybride Sandwich (Coque PA12-CF + Renforts Carbone)](#concept-3-la-structure-hybride-sandwich-coque-pa12-cf-renforts-carbone)
  - [Concept 3 : La Solution Hybride (Alu *Iso-grid* évidé + Habillage PA12-CF) 🏆](#concept-3-la-solution-hybride-alu-iso-grid-évidé-habillage-pa12-cf)
- [**3. Ingénierie de Fabrication & Assemblage "Sandwich"**](#3-ingénierie-de-fabrication-assemblage-sandwich)
- [**4. Directives de Modélisation CAO & Fraisage FAO (C500)**](#4-directives-de-modélisation-cao-fraisage-fao-c500)
- [**5. Synthèse Comparative des Solutions de Fémur**](#5-synthèse-comparative-des-solutions-de-fémur)
- [**6. Standard d'Interface RobStride RS-04 (Stator & Rotor)**](#6-standard-dinterface-robstride-rs-04-stator--rotor)

---

## 1. Pourquoi le Tube Carbone Rond est rejeté pour le Fémur ?

L'application d'un tube carbone cylindrique classique au fémur, bien que séduisante pour le gain de poids, se heurte à deux problèmes majeurs d'architecture système :

1.  **L'encombrement et la géométrie des interfaces (Hanche & Genou)** : 
    Le fémur doit relier la **Hanche** (un cluster massif de 2 à 3 moteurs orientés à 90°, dont les volumineux RobStride RS-04 et RS-03) au **Genou** (moteur RS-04). Ces articulations exigent des fixations structurelles très larges (brackets en "U" ou en "H"). Transférer les couples extrêmes de ces larges embases vers un tube rond étroit (Ø40 ou Ø50 mm) exigerait des adaptateurs (inserts) en entonnoir géants et lourds en aluminium. Le poids gagné sur le tube carbone serait totalement reperdu dans ces adaptateurs d'extrémités.
2.  **L'intégration système (Câblage et Électronique)** : 
    Le fémur est la zone centrale d'acheminement des bus de données et de puissance (alimentation 48V/12V, bus CAN, câblages des capteurs) reliant le torse aux jambes. Un tube cylindrique fermé empêche toute intégration propre de l'électronique de contrôle et oblige à faire courir les faisceaux de câblage à l'extérieur du membre, les exposant aux pincements et aux collisions.

---

## 2. Comparatif des 3 Concepts Alternatifs pour le Fémur

Pour résoudre ces contraintes, l'ingénierie biomimétique moderne propose trois solutions adaptées aux moyens de fabrication locaux (fraiseuse CNC NestWorks C500 et imprimante Qidi Plus 4) :

### Concept 1 : La Poutre en U (Aluminium Plein CNC)
Un large profilé évidé en Aluminium 6061-T6 usiné dans la masse.
*   **Rigidité** : Exceptionnelle en flexion et en torsion.
*   **Intégration** : Offre de larges plans de vissage aux extrémités pour les blocs de Hanche et de Genou.
*   **Câblage** : Cavité interne parfaite pour protéger les câbles et cartes électroniques sous des capots.
*   **Inconvénient** : Très lourd (~700g - 800g) et fort gaspillage de matière lors de l'usinage.

![Concept Poutre en U Fémur](../../Assets/img_femur_poutre_u.png)

*Figure 2.1 : Structure en Poutre en U usinée dans la masse.*

### Concept 2 : L'Exosquelette en Treillis (Plates Carbone + Entretoises Alu)
Une structure en boite formée de deux grandes plaques latérales parallèles en fibre de carbone découpées à la CNC, reliées par des entretoises en aluminium.

![Concept Treillis Fémur](../../Assets/img_femur_treillis.png)

*Figure 2.2 : Structure en Treillis à plaques carbone et entretoises.*

### Concept 3 : La Structure Hybride Sandwich (Coque PA12-CF + Renforts Carbone)
Une structure combinant l'impression 3D composite PA12-CF et des plaques ou lames de renfort carbone.

![Concept Hybride Fémur](../../Assets/img_femur_hybride.png)

*Figure 2.3 : Concept Hybride Fémur (Coque composite).*

![Structure Sandwich Hybride Fémur](../../Assets/img_femur_hybride_sandwich.png)

*Figure 2.4 : Vue de la structure sandwich de renfort.*

---
*   **Rigidité** : Excellente dans l'axe, mais plus sensible aux chocs latéraux et au voilage en torsion.
*   **Poids** : Ultra-léger (~300g - 400g).
*   **Câblage** : Les câbles passent au milieu mais restent visibles et exposés aux débris extérieurs.

### Concept 3 : La Solution Hybride (Alu *Iso-grid* évidé + Habillage PA12-CF) 🏆
Il s'agit de la recommandation ultime pour le D-Bot. On usine une poutre en aluminium 6061 ou 7075-T6 que l'on squelettise de manière agressive en fraisant des poches triangulaires (motif *Iso-grid* ou *Waffle-grid*). On vient refermer et rigidifier cette structure en y vissant/collant des coques structurelles en PA12-CF (Nylon chargé carbone).
*   **Rigidité** : Exceptionnelle (structure composite fermée stable en torsion).
*   **Poids** : Optimisé (~500g, soit -30% par rapport à l'Alu plein).
*   **Câblage** : Cavité interne fermée, étanche et ultra-sécurisée.
*   **Esthétique** : Finition premium et futuriste.

---

## 3. Ingénierie de Fabrication & Assemblage "Sandwich"

Afin de simplifier l'usinage sur la C500 et d'éliminer le gaspillage de matière, le fémur est conçu selon une architecture en **platines assemblées "Sandwich"** :

```
    Interface Hanche (Bloc CNC) ───┐
                                    ├──> Assemblé en sandwich par
    Plates Latérales (Joue 5mm) ────┤    Goupilles élastiques Mécanindus
                                    │    (Traversantes et débouchantes)
    Interface Genou (Bloc CNC) ─────┘
```

1.  **Les "Bouchons" Structurels (Haut & Bas)** : Deux petits blocs massifs en Aluminium 6061-T6 usinés. L'un possède l'empreinte pour le rotor du RS-04 de la Hanche, l'autre le logement berceau pour le RS-04 du Genou.
2.  **Les Joues Latérales** : Deux plaques plates d'Aluminium 7075-T6 de 5 mm d'épaisseur, évidées en Iso-grid (usinage rapide en 2.5D sur la C500).
3.  **L'Assemblage par Goupilles** : Les platines latérales s'encastrent précisément dans des rainures usinées sur les blocs Hanche/Genou. L'ensemble est verrouillé par des **goupilles élastiques transversales débouchantes**.
    *   *Intérêt mécanique* : Les goupilles offrent une résistance au cisaillement (secousses de la marche) infiniment supérieure aux filetages de vis dans l'aluminium, et ne craignent pas les vibrations. L'alésage débouchant permet un démontage facile au chasse-goupille.

---

## 4. Directives de Modélisation CAO & Fraisage FAO (C500)

Pour concevoir et usiner les deux joues latérales en Iso-grid, respectez scrupuleusement les cotes de sécurité suivantes :

1.  **Épaisseur brute de la plaque d'Alu** : **5 mm** (compromis parfait flexion/poids).
2.  **Largeur des branches du treillis (Struts)** : **4 mm à 6 mm** (ne jamais descendre en dessous de 4 mm pour éviter les vibrations à l'usinage).
3.  **Profondeur d'usinage des poches** : **3.5 mm**.
    *   *Règle d'or* : Ne transpercez pas les poches ! Conservez une **fine toile de fond (Web) de 1.5 mm d'épaisseur**. Cette membrane unit le treillis et apporte une rigidité au cisaillement et à la torsion phénoménale pour un surpoids quasi-nul.
4.  **Angles internes (Congés de poche)** : **Rayon > 3.175 mm (Ø6.35 mm)**.
    *   Dessinez des poches triangulaires aux angles généreusement arrondis. Cela permet l'usinage rapide des poches avec une fraise d'ébauche standard de 1/4" sans temps d'arrêt.

---

## 5. Synthèse Comparative des Solutions de Fémur

| Critère | A. Poutre en U (Plein) | B. Exosquelette Treillis | C. Solution Hybride (Iso-grid) |
| :--- | :--- | :--- | :--- |
| **Poids estimé** | Lourd (~700g - 800g) | **Ultra-Léger (~300g - 400g)** | **Optimisé (~500g)** |
| **Solidité torsion** | **Exceptionnelle** | Moyenne (vibrations vis) | **Exceptionnelle** (composite fermé)|
| **Usinage C500** | Simple (2 Setups) | **Très simple (découpe 2D)** | Complexe (poches profondes) |
| **Intégration Câble**| Parfaite (cavité) | Difficile (câbles visibles) | **Parfaite (cavité étanche)** |
| **Esthétique** | Industriel classique | Agressif "racing" | **Premium (Agility Digit)** |
| **Verdict D-Bot** | Solution de secours simple | Pour gain de poids extrême | 🏆 **Recommandé (Sweet Spot)** |

---

## 6. Standard d'Interface RobStride RS-04 (Stator & Rotor)

Afin d'assurer une cohérence mécatronique parfaite entre le Fémur, la Hanche et le Genou, les interfaces des actionneurs RobStride RS-04 respectent rigoureusement les deux standards d'ingénierie validés dans le [Dossier Technique Bassin & Waist](../Torse_et_Bassin/DOSSIER_TECHNIQUE_Bassin_et_Waist_D-Bot.md#53-connexion-avec-les-hanches-en-chaîne-f-a-r-rs-04-hip-pitch) :

### A. Interface Stator RS-04 (Fixation Monoface Arrière & Dissipation)
![Intégration Stator RobStride RS-04](../Torse_et_Bassin/media/schema_integration_stator_rs04_pelvis_et_femur.svg)

1. **Fixation Monoface Arrière Suffisante** : 10 vis CHC M4 × 12 mm classe 12.9 + rondelles Nord-Lock (PCD Ø 106,0 mm). Précharge totale de 41 kN créant un couple résistant par adhérence de 326 N.m (facteur de sécurité Sf = ×2,72 face aux 120 N.m du moteur).
2. **Alésage Pilote de Centrage Ø 95,0 mm H7** : Reprend 100% de l'effort tranchant vertical de foulée (860 N) sans cisailler les vis.
3. **Sécurité Profondeur Borgne (6,0 mm Max)** : Pénétration filetée calibrée à 5,2 mm (garde au fond = 0,8 mm franc). Interdiction formelle de vis M4 × 16 mm sans entretoise sur tôle de 5 mm.
4. **Dissipation Thermique Conductrice** : Le fémur en aluminium et le squelette pelvien agissent comme dissipateurs thermiques continus (conformité avec l'exigence Heat Sink 345 × 345 mm du manuel pour 40 N.m continu), assistés d'un film de pâte thermique Noctua NT-H1.

### B. Interface Rotor RS-04 (Roulement Croisé Interne & 5 Goupilles ISO 8734)
![Intégration Rotor RobStride RS-04](../Torse_et_Bassin/media/schema_integration_rotor_rs04_decouplage_et_goupilles.svg)

1. **Zéro Roulement Externe Nécessaire** : Le RS-04 intègre en sortie un roulement à rouleaux croisés d'origine (Crossed Roller Bearing Ø 80 mm) tolérant 150 à 200 N.m de basculement. Les moments réels de jambe (50 à 90 N.m) sont absorbés en interne sans surcharger la structure.
2. **Découplage Traction / Cisaillement par 5 Goupilles** :
   - PCD Ø 35,86 mm : **2 goupilles Ø 5,0 mm (+0 / -0,01 mm)** + **3 goupilles Ø 6,0 mm (+0 / -0,01 mm)** ISO 8734 trempées reprenant 100% du cisaillement à 120 N.m.
   - PCD Ø 36,0 mm : **9 vis CHC M5** travaillant en traction pure (placage axial à 5,5 N.m avec Loctite 243).
3. **Transmission Genou Déportée** : Le moteur de genou RS-04 Knee entraîne un pignon GT3 20T vers l'axe du genou 50T (ratio 2,5:1). Le rotor ne subit que la tension de courroie (~50 N), l'axe du genou disposant de son propre palier structural.