---
type: study
title: "Étude d'Ingénierie : Stabilisation, Allégement de la Tête D-Bot et Benchmark Unitree H2"
subsystem: Tete_et_Cou
status: active
superseded_by: ""
cad_source: Tete_Cou_Master (PhysCAD)
cad_version: v2
updated: 2026-12-27
depends_on:
  - ./DOSSIER_TECHNIQUE_Tete_et_Cou_D-Bot_V2.md
  - ./SYNTHESE_METROLOGIQUE_Tete_et_Cou.md
---

# Étude d'Ingénierie : Stabilisation, Allégement de la Tête D-Bot et Benchmark Unitree H2

> **Date** : 28 novembre 2026  
> **Statut** : Étude de Niveau 2 — Plan d'évaluation incrémental actif  
> **Périmètre** : `01_Mecanique_et_Chassis/Tete_et_Cou` et interface `04_Perception_et_Sensors`  
> **Références principales** : [AUDIT_ETUDE_Tete_et_Cou.md](./AUDIT_ETUDE_Tete_et_Cou.md) | [FINAL_CONSOLIDE_Tete_et_Cou.md](./FINAL_CONSOLIDE_Tete_et_Cou.md) | [AUDIT_ETUDE_04_Perception_et_Sensors.md](../../04_Perception_et_Sensors/AUDIT_ETUDE_04_Perception_et_Sensors.md)

> [!IMPORTANT]
> **Synthèse Exécutive**  
> 1. **Unitree H2 (`.usdz` / `.usd`)** : Pas de `.STEP` paramétrique extractible (maillages triangulés de simulation uniquement), mais extraction `.OBJ`/`.STL` 1:1 en mm possible comme gabarit Fusion 360. La tête H2 pèse **`3.12 kg`** (`1.82 kg` cou + `1.30 kg` crâne), soit plus du double du D-Bot actuel (`~1.41 kg` total, `~1.03 kg` mobile). Il faut **conserver la cinématique D-Bot (`Yaw -> Pitch`)** et ne s'inspirer que de la **compacité du volume crânien H2** pour diviser l'inertie de la tête par 6 à 8.  
> 2. **Solénoïdes `LEX-SOLEN-04`** : **À écarter pour la marche et la course.** Leur jeu radial (`0.3 à 0.5 mm` -> `+/- 0.6 à 1.0 deg`), leur force utile dérisoire (`40 g` = `0.39 N` face à `4 à 12 N` de frottement sous cisaillement) et l'absence de blocage en Yaw génèrent des chocs secs `50 à 300 Hz` destructeurs pour l'`OAK-D Pro` (`IMX378` Rolling Shutter) et empêchent le VOR.  
> 3. **Plan d'action en 4 niveaux (`P1.1` à `P4.3`)** : Commencer par le logiciel (migration en mode `MIT` `200 à 250 Hz`, zéro `Ki`, amortissement critique `Kd` + précharge gravitaire), puis alléger/centrer la coque et renforcer le palier Yaw (`double 6804-2RS` ou `RB3010`), et enfin verrouiller la chaîne perception (`OV9282` Global Shutter + feedforward `BMI270`).

---

## 📑 Sommaire

- [**1. Benchmark Unitree H2 et Exploitation des Fichiers USD et USDZ**](#1-benchmark-unitree-h2-et-exploitation-des-fichiers-usd-et-usdz)
  - [1.1 Faisabilité d'extraction STEP face aux maillages OBJ et STL pour Fusion 360](#11-faisabilité-dextraction-step-face-aux-maillages-obj-et-stl-pour-fusion-360)
  - [1.2 Inventaire technique des trois fichiers récupérés](#12-inventaire-technique-des-trois-fichiers-récupérés)
  - [1.3 Données géométriques, cinématiques et massiques : Unitree H2 vs D-Bot actuel](#13-données-géométriques-cinématiques-et-massiques--unitree-h2-vs-d-bot-actuel)
  - [1.4 Enseignements architecturaux du benchmark](#14-enseignements-architecturaux-du-benchmark)
- [**2. Audit Critique des Solénoïdes LEX-SOLEN-04 pour la Locomotion**](#2-audit-critique-des-solénoïdes-lex-solen-04-pour-la-locomotion)
  - [2.1 Spécifications constructeur vérifiées](#21-spécifications-constructeur-vérifiées)
  - [2.2 Analyse physique des quatre défauts rédhibitoires en marche et course](#22-analyse-physique-des-quatre-défauts-rédhibitoires-en-marche-et-course)
  - [2.3 Arbitrage et alternatives pour le repos hors tension](#23-arbitrage-et-alternatives-pour-le-repos-hors-tension)
- [**3. Diagnostic Racine des Cinq Sources d'Oscillation du Design Actuel**](#3-diagnostic-racine-des-cinq-sources-doscillation-du-design-actuel)
  - [3.1 Cause 1 : Moment d'inertie quadratique et déport des capteurs](#31-cause-1--moment-dinertie-quadratique-et-déport-des-capteurs)
  - [3.2 Cause 2 : Transparence QDD et jeu du réducteur planétaire RS-05](#32-cause-2--transparence-qdd-et-jeu-du-réducteur-planétaire-rs-05)
  - [3.3 Cause 3 : Excitation par la loi de commande actuelle](#33-cause-3--excitation-par-la-loi-de-commande-actuelle)
  - [3.4 Cause 4 : Rotulage parasite du palier Yaw mono-roulement 6804-2RS](#34-cause-4--rotulage-parasite-du-palier-yaw-mono-roulement-6804-2rs)
  - [3.5 Cause 5 : Souplesse structurelle en série et sensibilité optique de l'OAK-D Pro FF](#35-cause-5--souplesse-structurelle-en-série-et-sensibilité-optique-de-loak-d-pro-ff)
- [**4. État de l'Art Mondial en Robotique Humanoïde**](#4-état-de-lart-mondial-en-robotique-humanoïde)
- [**5. Plan d'Optimisation Hiérarchisé en Quatre Niveaux**](#5-plan-doptimisation-hiérarchisé-en-quatre-niveaux)
  - [5.1 Niveau 1 : Contrôle et asservissement à coût nul](#51-niveau-1--contrôle-et-asservissement-à-coût-nul)
  - [5.2 Niveau 2 : Refonte mécanique compacte et rigidification](#52-niveau-2--refonte-mécanique-compacte-et-rigidification)
  - [5.3 Niveau 3 : Refonte de l'actionnement pour la course dynamique](#53-niveau-3--refonte-de-lactionnement-pour-la-course-dynamique)
  - [5.4 Niveau 4 : Chaîne vision, IMU et perception dynamique](#54-niveau-4--chaîne-vision-imu-et-perception-dynamique)
- [**6. Matrice de Suivi et Plan d'Évaluation Incrémental**](#6-matrice-de-suivi-et-plan-dévaluation-incrémental)
  - [6.1 Tableau de suivi des propositions](#61-tableau-de-suivi-des-propositions)
  - [6.2 Ordre d'exécution recommandé par vagues](#62-ordre-dexécution-recommandé-par-vagues)
- [**7. Désynchronisations Documentaires Identifiées**](#7-désynchronisations-documentaires-identifiées)
- [**8. Références et Sources**](#8-références-et-sources)

---

## 1. Benchmark Unitree H2 et Exploitation des Fichiers USD et USDZ

### 1.1 Faisabilité d'extraction STEP face aux maillages OBJ et STL pour Fusion 360

Les trois fichiers récupérés sur le dépôt Unitree sont des conteneurs binaires **OpenUSD (`PXR-USDC`)** générés pour la simulation physique (NVIDIA Isaac Sim / PhysX).

* **Extraction d'un vrai fichier `.STEP` CAO natif : Non.** Les fichiers `.usd` et `.usdz` de simulation ne contiennent **aucune surface B-Rep / NURBS**, aucun historique paramétrique, ni aucune mécanique interne (pas de moteurs, roulements, visserie ou épaisseurs de paroi internes). Ils ne décrivent que des enveloppes surfaciques triangulées (`Mesh`) associées à des paramètres inertiels et articulaires.
* **Extraction de maillages 3D exploitables dans Fusion 360 (`.OBJ` / `.STL`, échelle 1:1 en millimètres) : Oui, immédiatement.** L'outil système natif `/usr/bin/usdcat` disponible sur macOS permet de convertir ces binaires en texte `.usda` et d'en extraire les sommets et triangles exacts des mailles visuelles (`head_pitch_link`, `head_yaw_link`, `torso_link`).
* **Usage recommandé dans Fusion 360** : Importer le maillage extrait via `Insert > Insert Mesh` comme **gabarit volumique externe** pour redessiner par-dessus une coque paramétrique mince et évidée. Une conversion directe `Mesh > Convert Mesh` vers solide `.STEP` est techniquement possible mais produit un solide facetté lourd (~`19 352` à `22 458` triangles pour le crâne), dépourvu d'architecture interne et peu adapté à la modification CAO propre.

### 1.2 Inventaire technique des trois fichiers récupérés

| Fichier analysé | Format et taille | Contenu utile pour la tête | Verdict d'exploitation |
| :--- | :--- | :--- | :--- |
| `H2_with_sharpa.usdz` | Archive Zip `54 Mo` (6 fichiers internes : `main.usdc`, `H2_with_sharpa.usd`, `H2_with_sharpa_base.usd`, `H2_with_sharpa_physics.usd`, `H2_with_sharpa_robot.usd`, `H2_with_sharpa_sensor.usd`) | Maillages complets + cinématique PhysX complète (`head_pitch_joint`, `head_yaw_joint`, masses, centres de gravité, inerties, limites angulaires). `sensor.usd` ne fait que 11 lignes (aucun capteur interne modélisé). | **Source principale** pour le gabarit et l'analyse inertielle |
| `H2_dae_base.usd` | USD Crate `v0.9.0`, `35 Mo` | Géométrie visuelle seule, sans couche physique (`788` triangles pour `head_pitch_link`, `22 458` triangles pour `head_yaw_link`). Cou légèrement plus fin et crâne légèrement plus compact. | **Secondaire** (comparaison de silhouette) |
| `h1_base.usd` | USD Crate `v0.8.0`, `25 Mo` | Modèle Unitree H1 : **zéro tête articulée** (`0` lien `head` ou `neck`). Les repères capteurs (`d435_left_imager_link`, `d435_rgb_module_link`, `mid360_link`) sont portés rigidement par `torso_link`. | **À écarter** pour une cinématique de cou |

Chemins locaux des fichiers inspectés (copie 1 clic) :

```text
/Users/davidsergent/Downloads/H2_with_sharpa.usdz
```

```text
/Users/davidsergent/Downloads/H2_dae_base.usd
```

```text
/Users/davidsergent/Downloads/h1_base.usd
```

### 1.3 Données géométriques, cinématiques et massiques : Unitree H2 vs D-Bot actuel

Les grandeurs ci-dessous sont extraites directement de `SubUSDs/H2_with_sharpa_physics.usd` et `SubUSDs/H2_with_sharpa_base.usd`, mises en regard du D-Bot actuel ([AUDIT_ETUDE_Tete_et_Cou.md](./AUDIT_ETUDE_Tete_et_Cou.md#L92-L125), [AUDIT_ETUDE_Tete_et_Cou.md](./AUDIT_ETUDE_Tete_et_Cou.md#L274-L296) et [DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md](../Torse_et_Bassin/DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md)).

| Paramètre | Unitree H2 (`H2_with_sharpa.usdz`) | Unitree H2 (`H2_dae_base.usd`) | D-Bot V1 actuel (`neck_head_assembly v158` + `Torse-123`) |
| :--- | :--- | :--- | :--- |
| **Ordre cinématique 2-DOF** | `torso_link` -> **Pitch (`Y`)** en bas -> **Yaw (`Z`)** `+133.5 mm` plus haut | `torso_link` -> Pitch -> Yaw | `Plaque_de_Cou_7075` -> **Yaw (`Z`)** en bas -> **Pitch (`Y`)** en chape U |
| **Position joint bas** | `(-0.1, -18.9, +421.8) mm` relatif `torso_link` | Idem (`Z = 544.8 mm` absolu) | `EL05_ASM_1_ASM` (`228.49 g` avec carter) sur `Plaque_de_Cou_7075` (`100 x 100 x 4.7 mm`, `89.63 g`) |
| **Amplitude Pitch (`Y`)** | `-30.0 deg` à `+48.0 deg` | — | **`[-25, +29] deg` méca (`[-0.436, +0.506] rad` = `[-13, +41] deg` optiques ; V2 & `dbot/config.py`)** |
| **Amplitude Yaw (`Z`)** | `-100.0 deg` à `+100.0 deg` | — | **`+/- 65 deg` (`+/- 1.134 rad` ; V2 `Option A` & `dbot/config.py`, faisceau libre lumière arrière)** |
| **Cou (`head_pitch_link`)** | `102.9 x 83.6 x 168.5 mm` (`3 360` triangles) | `72.0 x 78.2 x 168.5 mm` (`788` triangles) | Chape U Alu + hubs + `2 x RS-05` + `3 x 6804-2RS` (`250 mm` enveloppe globale) |
| **Crâne (`head_yaw_link`)** | `174.3 (X) x 146.8 (Y) x 214.9 (Z) mm` (`19 352` triangles) | `165.7 x 135.0 x 202.7 mm` (`22 458` triangles) | Casque Mandalorian PLA `1 565 cm3` (`~595 g` à `0.38 g/cm3`) |
| **Masse cou (`head_pitch_link`)** | **`1.82 kg`** (CoM `(0.1, 18.8, 52.9) mm`, `I_diag = (0.00539, 0.00532, 0.00141) kg.m2`) | Non renseignée | `~0.38 kg` pour la base Yaw / bras fixe (`191 g` moteur + palier/support) |
| **Masse crâne (`head_yaw_link`)** | **`1.30 kg`** (CoM `(23.7, -0.7, 42.3) mm`, `I_diag = (0.00472, 0.00535, 0.00378) kg.m2`) | Non renseignée | **`~1.03 kg` en mouvement** (Casque `~595 g` + `RS-05` + `OAK-D Pro` `91-115 g` + `XVF-3800` + `HP` + `ESP32`) |
| **Masse totale Tête + Cou** | **`3.12 kg`** | Non renseignée | **`~1.41 kg`** (enveloppe budget haut `~2.0 kg`) |

### 1.4 Enseignements architecturaux du benchmark

1. **Ne pas copier la mécanique lourde de l'Unitree H2 (`3.12 kg`)** : Le sous-ensemble D-Bot actuel (`~1.41 kg`) est déjà **plus de deux fois plus léger** que celui de la H2.
2. **Ne pas copier l'ordre cinématique de la H2 (`Pitch` en bas -> `Yaw` en haut)** : Sur la H2, le déport vertical entre le Pitch et le CoM du crâne atteint `133.5 + 42.3 = 175.8 mm` (avec en plus `23.7 mm` en X). Appliqué à un actionneur `RS-05` (`1.6 N.m` nominal), ce bras de levier générerait plus de `1.1 N.m` de couple statique dès `45 deg` d'inclinaison sur une tête de `1 kg`, tout en compliquant le routage des câbles (rappel inviolable : tous les actionneurs RobStride ont un **arbre plein** sans passage axial). **L'ordre actuel du D-Bot (`Yaw` en bas dans le torse, `Pitch` en haut près du CoM) reste nettement supérieur.**
3. **Exploiter exclusivement la compacité du volume crânien H2** : La coque H2 (`174 x 147 x 215 mm` voire `166 x 135 x 203 mm`) loge tout juste les capteurs sans porte-à-faux inutile. Sur le D-Bot, le casque Mandalorian pèse `~595 g` pour un volume CAO de `1 565 cm3`, soit **58 % de la masse en mouvement**, alors que l'ensemble des capteurs (`OAK-D Pro` + `ReSpeaker XVF-3800` + `HP 5W`) ne pèse que `141 g`. Une coque mince creuse (`1.8 à 2.0 mm` en `PA12-CF`) calibrée sur la compacité H2 ramène la coque à `160 à 220 g`, soit un gain net de **`375 à 435 g`** au sommet du robot.

---

## 2. Audit Critique des Solénoïdes LEX-SOLEN-04 pour la Locomotion

### 2.1 Spécifications constructeur vérifiées

L'inspection de la fiche technique Lextronic du solénoïde `LEX-SOLEN-04` révèle des caractéristiques incompatibles avec une fonction de verrouillage dynamique en marche ou course :

| Paramètre | Spécification réelle Lextronic | Écart éventuel avec documentation antérieure |
| :--- | :--- | :--- |
| **Type** | Électro-aimant linéaire Push-Pull avec ressort de rappel | Conforme |
| **Tension / Courant / Puissance** | `12 V DC`, `0.6 A`, `7.2 W` (soit `14.4 W` la paire en continu) | Conforme |
| **Facteur de marche** | `100 %` (service continu possible) | — |
| **Course utile** | `8 mm` | Conforme |
| **Force maximale d'actionnement** | **`40 g` (`0.39 N`)** | Non documentée dans `AUDIT_ETUDE_Tete_et_Cou.md` |
| **Dimensions** | `50 x 16 x 19 mm` | Conforme |
| **Masse unitaire** | **`45 g` par solénoïde (`90 g` la paire)** | `30 g` mentionnés à tort en §8.2 de `AUDIT_ETUDE_Tete_et_Cou.md` |

### 2.2 Analyse physique des quatre défauts rédhibitoires en marche et course

En robotique humanoïde de pointe (Boston Dynamics Atlas, Figure 02, Tesla Optimus, Unitree G1/H1/H2, Agility Digit), **aucun robot n'utilise de solénoïde à goupille pour immobiliser sa tête pendant la locomotion**, pour quatre raisons physiques fondamentales :

1. **Jeu mécanique -> Martèlement haute fréquence destructeur pour l'OAK-D Pro** :  
   Pour que le plongeur coulisse sans coincement, le guidage interne du solénoïde plus l'ajustement goupille/alésage imposent un jeu radial cumulé minimal de `0.3 à 0.5 mm`. Sur un rayon d'engagement de `25 à 35 mm`, cela autorise **`+/- 0.6 à 1.0 deg` de battement libre pur**. Lors des chocs de pose du pied (`1.5 à 3 g`), la tête percute alternativement les deux bords du perçage entre `50 et 300 Hz`. Ces chocs secs sont bien plus nocifs pour la vision qu'une oscillation douce à `3 Hz` : ils provoquent un flou instantané et un effet *jello* massif sur le capteur couleur `IMX378` (Rolling Shutter) de l'OAK-D Pro.
2. **Force utile (`0.39 N`) très inférieure aux efforts de frottement sous cisaillement (`4 à 12 N`)** :  
   Sous un couple dynamique de marche de `0.5 à 1.5 N.m` sur un rayon de `30 mm`, la goupille subit un effort de cisaillement latéral de **`15 à 50 N`**. Avec un coefficient de frottement métal/métal `mu ~ 0.25`, l'effort requis pour rétracter la goupille atteint **`4 à 12 N`**, soit **10 à 30 fois** la force maximale du `LEX-SOLEN-04` (`0.39 N`). Résultat : le verrou reste mécaniquement bloqué dès que le moindre couple résiduel appuie sur la goupille. Inversement, le faible ressort de rappel risque de rebondir ou de décrocher sous choc vertical en course.
3. **Verrouillage incomplet (Pitch uniquement) et perte du VOR** :  
   L'axe `Yaw` reste totalement libre d'osciller, et bloquer le `Pitch` empêche la stabilisation active du regard (VOR) qui compense le tangage du torse à chaque foulée.
4. **Pénalité masse, encombrement et dissipation thermique** :  
   Ajouter `90 g` de solénoïdes + platine + câblage en haut du cou alourdit la partie mobile, tout en consommant `14.4 W` en continu dès que la tête doit rester déverrouillée (logique *Power to Unlock*).

### 2.3 Arbitrage et alternatives pour le repos hors tension

* **Décision proposée** : **Abandonner les `LEX-SOLEN-04` pour la stabilisation en marche et en course** (et même pour le simple maintien hors tension).
* **Alternative simple hors tension (`2 g`, `0 W`)** : Une **butée mécanique basse en élastomère souple** (`EPDM` ou `Sorbothane`) calée à `-20 deg` absorbe sans rebond ni bruit l'inclinaison naturelle de la tête lorsque le bus `48 V` est coupé.
* **Alternative haut niveau si un vrai blocage mécanique zéro jeu était exigé en V2+** : Un **frein électromagnétique à friction à manque de courant** monté sur disque (sans jeu angulaire de goupille).

---

## 3. Diagnostic Racine des Cinq Sources d'Oscillation du Design Actuel

![Architecture de Stabilisation et Benchmark Tête D-Bot vs Unitree H2](./media/architecture_stabilisation_tete_dbot_vs_h2.svg)

L'oscillation observée dès les mouvements lents à l'arrêt — et qui deviendra critique en marche (`1.5 Hz`) ou en course (`3 Hz`, `2 à 3 g`) — provient de la superposition de **cinq causes physiques et logicielles identifiées** dans les dossiers mécaniques et le code source réel ([neck.py](../../Code/dbot/motors/neck.py) et [config.py](../../Code/dbot/config.py)).

### 3.1 Cause 1 : Moment d'inertie quadratique et déport des capteurs

Le moment d'inertie croît proportionnellement à la masse et au **carré** de la distance à l'axe de rotation :

`I = Somme(m_i * r_i^2)`

Dans le design actuel :
* Le casque Mandalorian en PLA représente à lui seul **`~595 g`** (`1 565 cm3`), alors que la totalité des capteurs utiles ne pèse que **`141 g`** (`OAK-D Pro` `91 g`, `ReSpeaker XVF-3800` `~30 g`, haut-parleur `5 W` `~20 g`, voir [AUDIT_ETUDE_04_Perception_et_Sensors.md](../../04_Perception_et_Sensors/AUDIT_ETUDE_04_Perception_et_Sensors.md#L54-L56)).
* Le placement avancé de l'OAK-D Pro et haut perché du `XVF-3800` place ces masses à un rayon de giration `r ~ 80 à 110 mm` de l'axe de Pitch. Doubler le rayon de placement multiplie l'inertie vue par le `RS-05` par **4**.

### 3.2 Cause 2 : Transparence QDD et jeu du réducteur planétaire RS-05

Selon le manuel constructeur officiel ([RS05User Manual260713.pdf](../../Manuels/RS05User%20Manual260713.pdf), page 11), le `RobStride RS-05` intègre un **réducteur planétaire de rapport `7.75:1`** (et non `1:1` ou `10:1`).

* **Faible rapport de réduction (`N = 7.75`, `N^2 = 60.06`)** : Contrairement à un réducteur harmonique `50:1` (`N^2 = 2 500`), l'inertie de la tête réfléchie sur le rotor reste élevée, ce qui rend le système très sensible aux résonances de charge.
* **Jeu de denture planétaire (*backlash*)** : Un train planétaire QDD compact présente typiquement `10 à 20 arcmin` (`0.17 à 0.35 deg`) de jeu mort. Lorsque la tête passe près de sa position d'équilibre vertical (couple gravitationnel proche de `0 N.m`), la denture flotte librement entre les flancs avant et arrière et rebondit au moindre mouvement.

### 3.3 Cause 3 : Excitation par la loi de commande actuelle

L'analyse directe de [neck.py](../../Code/dbot/motors/neck.py#L179-L311) et [config.py](../../Code/dbot/config.py#L43-L56) montre que l'asservissement actuel **entretient et amplifie** les oscillations :

* **Pilotage en mode `Position` par marches d'escalier à `50 Hz`** : `NeckController.enable()` configure `run_mode = RunMode.Position` et `look_at_rad()` envoie uniquement `loc_ref` toutes les `0.02 s` (`50 Hz`), sans consigne de vitesse (`dq_ref`) ni compensation de gravité (`t_ff`).
* **Gains sur-agressifs vis-à-vis des défauts usine** (manuel `RS-05` page 52) :
  * `PAN_LOC_KP = 50.0` et `TILT_LOC_KP = 50.0` (défaut constructeur : `40.0`).
  * `PAN_SPD_KI = 0.05` et `TILT_SPD_KI = 0.05` (soit **2.5 fois** le défaut constructeur de `0.02`).
  * `TILT_SPD_KP = 9.0` (défaut : `6.0`), combiné au filtre de vitesse par défaut `spd_filt_gain = 0.1` (`0x7021`), qui introduit un **retard de phase** notable.
* **Mécanisme du pompage (cycle limite)** : Pendant la traversée du jeu planétaire (`0.2 à 0.3 deg`), l'erreur de position reste non nulle et le terme intégral `spd_ki = 0.05` accumule du couple. Dès que la dent rattrape le flanc opposé, l'excès de couple projette la tête au-delà de la consigne et le cycle repart en oscillation entretenue.

### 3.4 Cause 4 : Rotulage parasite du palier Yaw mono-roulement 6804-2RS

D'après la coupe validée de la Solution 4 ([AUDIT_ETUDE_Tete_et_Cou.md](./AUDIT_ETUDE_Tete_et_Cou.md#L465-L500)), l'intégralité du cou et de la tête repose sur **un seul roulement à billes radial `6804-2RS` de `7 mm` de largeur** (`Ø 20 x Ø 32 x 7 mm`).

* Un roulement rigide à une seule rangée de billes et de seulement `7 mm` d'épaisseur n'est **pas conçu pour reprendre seul un moment de renversement sans jeu angulaire**.
* Son jeu interne radial normal (`CN`, `5 à 20 um`) autorise un léger basculement conique (rotulage de `0.15 à 0.3 deg`), qui se traduit par un flottement en tangage et roulis au sommet de la tête (`~150 mm` plus haut), **totalement hors du contrôle du moteur de Pitch**.

### 3.5 Cause 5 : Souplesse structurelle en série et sensibilité optique de l'OAK-D Pro FF

* **Souplesse mécanique en série** : L'empilement d'une coque PLA à `20 %` de remplissage et de supports en porte-à-faux abaisse la fréquence propre structurelle dans la bande **`5 à 15 Hz`**, en couplage direct avec la bande passante de la boucle de position moteur et les harmoniques des impacts de marche (`1.5 à 3 Hz`).
* **Comportement asymétrique de l'OAK-D Pro FF** :
  * Les deux caméras stéréo de profondeur (`OV9282`) sont **Global Shutter** : elles ne subissent pas d'effet *jello*, uniquement du flou de bougé si le temps d'exposition est trop long.
  * La caméra couleur centrale (`IMX378`) est **Rolling Shutter** : toute vibration angulaire au-dessus de `15 à 20 Hz` (et tout choc sec de butée/goupille) distord l'image par vagues.
  * Le choix d'une optique **Fixed Focus (FF)** déjà acté sur le D-Bot protège heureusement contre la dérive d'autofocus VCM sous vibrations.

---

## 4. État de l'Art Mondial en Robotique Humanoïde

L'analyse comparée des principaux humanoïdes industriels (Unitree H1/G1/H2, Agility Digit, Figure 02, Tesla Optimus Gen 2, Boston Dynamics Atlas électrique) montre une convergence nette :

1. **Séparation stricte entre perception de locomotion et regard actif** : Pour la marche dynamique et la course, la perception critique d'odométrie/SLAM est **fixée rigidement sur le torse (`0-DOF`)** (Unitree H1, G1 base, Digit). Le D-Bot respecte déjà cette règle d'or en montant le **LiDAR Unitree L2** et l'**IMU `BMI270` (`416 Hz`)** directement sur le torse.
2. **Rigidité des têtes articulées sans verrou mécanique** : Sur les robots dotés d'un cou mobile (Figure 02, Optimus Gen 2, Atlas, H2), la stabilité repose simultanément sur quatre piliers :
   * **Minimisation de `I = m * r^2`** (capteurs groupés autour des axes, coque cosmétique `< 200 g`).
   * **Transmissions sans jeu ou précontraintes** (réducteurs harmoniques `50:1 à 80:1`, ou courroies/câbles tendus, ou mécanismes parallèles à bielles déportant les moteurs dans le torse comme Optimus Gen 2).
   * **Contrôle couple/impédance haute fréquence (`>= 200 à 500 Hz`)** avec amortissement critique et *feedforward* inertiel depuis l'IMU du buste (réflexe vestibulo-oculaire VOR).
   * **Global Shutter + exposition courte + EIS/VIO** (jamais de blocage par goupille).

---

## 5. Plan d'Optimisation Hiérarchisé en Quatre Niveaux

### 5.1 Niveau 1 : Contrôle et asservissement à coût nul

Ces améliorations sont 100 % logicielles (ou d'équilibrage gratuit) et testables directement sur le matériel existant dans [neck.py](../../Code/dbot/motors/neck.py) et [config.py](../../Code/dbot/config.py).

#### P1.1 — Migration en mode `MIT` (`Operation Control Mode`) à `200 à 250 Hz`
* **Principe** : Remplacer `RunMode.Position` + escaliers `loc_ref` à `50 Hz` par le mode `MIT` natif du `RS-05` (`tau_ref = Kp * (q_ref - q) + Kd * (dq_ref - dq) + t_ff`).
* **Suppression de l'intégrateur `Ki`** : En mode MIT, l'absence de terme intégral élimine immédiatement l'effet d'accumulation dans le jeu du réducteur (fin du cycle limite).
* **Feedforward complet** :
  * Trajectoire lissée *minimum-jerk* (ou S-curve C2) fournissant simultanément `q_ref(t)` et `dq_ref(t)`.
  * Terme `t_ff` incluant la compensation gravitaire du Pitch : `t_ff_grav = m_head * g * L_com * sin(theta + theta_0)`.
* **Verrouillage actif logiciel en locomotion** : Au lieu d'un solénoïde mécanique, basculer les gains vers un profil **haute raideur / amortissement critique (`zeta ~ 0.9 à 1.0`)**, typiquement `Kp = 25 à 45 N.m/rad` et `Kd = 0.8 à 1.5 N.m.s/rad` (à ajuster sur banc). Le moteur agit comme un amortisseur visqueux pur qui dissipe l'énergie oscillatoire sans choc.
* **Vigilance protocole CAN MIT** : Respecter impérativement les bornes d'encodage constructeur du `RS-05` (`17.0 N.m` / `33.0 rad/s` ou `KP_MAX = 500`, `KD_MAX = 5` selon le mode/table firmware utilisé) tout en bridant les consignes logicielles aux limites opérationnelles (`5.5 N.m`, `3.14 rad/s`).

#### P1.2 — Correctif transitoire en `RunMode.Position` (test immédiat comparatif)
* Si un test rapide est mené avant la migration MIT : réduire `PAN_LOC_KP` et `TILT_LOC_KP` de `50.0` à `20.0 à 25.0`, réduire `PAN_SPD_KI` et `TILT_SPD_KI` de `0.05` à `0.005` (voire `0.0`), baisser `TILT_SPD_KP` vers `5.0 à 6.0` et augmenter `spd_filt_gain` (`0x7021`) de `0.1` à `0.35 à 0.50` pour réduire le déphasage de la boucle vitesse interne.

#### P1.3 — Précharge gravitaire volontaire anti-backlash
* **Principe** : Concevoir l'équilibrage mécanique de la tête avec un léger déport volontaire du centre de gravité de **`+10 à +15 mm` vers l'avant** de l'axe de Pitch.
* **Effet physique** : Génère un micro-couple permanent unidirectionnel de `0.08 à 0.12 N.m` (soit **`< 8 %` du couple nominal `1.6 N.m`** du `RS-05`, échauffement négligeable). Ce couple maintient en permanence les dents du train planétaire `7.75:1` en appui sur le même flanc, supprimant le battement libre autour de l'horizontale (`0 deg`).

### 5.2 Niveau 2 : Refonte mécanique compacte et rigidification

Cette vague conserve les **2 moteurs `RS-05` existants** et l'architecture générale `Yaw -> Pitch`, tout en attaquant les deux défauts mécaniques majeurs (inertie et palier Yaw).

#### P2.1 — Extraction des maillages `.OBJ` et `.STL` de la tête Unitree H2 pour gabarit Fusion 360
* **Statut** : Réalisé le `2026-11-29` via le script souverain [extract_usd_head_meshes.py](../../Code/scripts/cad_tools/extract_usd_head_meshes.py) (`/usr/bin/usdcat` en mode `shell=False`, application des `xformOp` exactes dont la rotation `+90 deg` autour de `X` sur le torse de `H2_dae_base.usd`).
* **Dossier de sortie souverain (hors-Git, échelle 1:1 en mm, `Z-up`, regard `X+`)** :

```text
/Users/Shared/Mon Google Drive Physique/Exports_CAO_DBot/02_Tete_et_Cou/Benchmark_Unitree_H2
```

* **Inventaire des maillages extraits (`.stl` binaire + `.obj` dédupliqué)** :

| Variante | Fichier (`.stl` et `.obj`) | Repère d'origine | Dimensions (`X x Y x Z` mm) | Triangles |
| :--- | :--- | :--- | :--- | :---: |
| `H2_with_sharpa` | `head_yaw_link_mm` | `head_yaw_joint = (0, 0, 0)` | `174.27 x 146.80 x 214.86` | `19 352` |
| `H2_with_sharpa` | `head_pitch_link_mm` | `head_pitch_joint = (0, 0, 0)` | `102.93 x 83.58 x 168.50` | `3 360` |
| `H2_with_sharpa` | `torso_link_mm` / `torso_upper_mm` | `torso_link = (0, 0, 0)` (`Z-up`) | `195.89 x 255.05 x 467.00` | `21 617` / `12 969` |
| `H2_with_sharpa` | `H2_head_neck_assembled_mm` | `head_pitch_joint = (0, 0, 0)` | `174.27 x 146.80 x 288.12` | `22 712` |
| `H2_with_sharpa` | `H2_head_neck_upper_torso_assembled_mm` | `head_pitch_joint = (0, 0, 0)` | `199.97 x 255.05 x 603.98` | `35 681` |
| `H2_dae_base` | `head_yaw_link_mm` | `head_yaw_joint = (0, 0, 0)` | `165.70 x 134.96 x 202.73` | `22 458` |
| `H2_dae_base` | `head_pitch_link_mm` | `head_pitch_joint = (0, 0, 0)` | `72.00 x 78.20 x 168.50` | `788` |
| `H2_dae_base` | `torso_link_mm` / `torso_upper_mm` | `torso_link = (0, 0, 0)` (`Z-up`) | `195.85 x 255.05 x 467.00` | `33 812` / `18 206` |
| `H2_dae_base` | `H2_head_neck_assembled_mm` | `head_pitch_joint = (0, 0, 0)` | `165.70 x 134.96 x 286.63` | `23 246` |

* **Procédure pas-à-pas d'import dans Fusion 360** :
  1. Ouvrir l'assemblage `neck_head_assembly` (ou `Torse-123`), puis sélectionner **`Insert > Insert Mesh`**.
  2. Choisir **`H2_head_neck_assembled_mm.stl`** (ou `.obj`) depuis le sous-dossier `H2_with_sharpa/` (gabarit principal recommandé) ou `H2_dae_base/`.
  3. **Vigilance critique sur l'unité d'import** : régler impérativement **`Unit Type = Millimeter`** dans la fenêtre `Insert Mesh`. Fusion 360 importe parfois les fichiers `.OBJ` en **`Centimeter` par défaut**, ce qui multiplierait le gabarit par `10`.
  4. Vérifier l'orientation (`Z-up`, face avant regardant vers `X+`), valider, puis contrôler avec **`Inspect > Measure`** que l'enveloppe du crâne mesure bien `~174.3 x 146.8 x 214.9 mm` (ou `165.7 x 135.0 x 202.7 mm` pour `H2_dae_base`).
  5. Passer le corps maillé en semi-transparence (**clic droit sur le Mesh Body > `Opacity Control` > `30 %` à `40 %`**) et aligner l'origine `head_pitch_joint (0, 0, 0)` du maillage assemblé sur l'axe du moteur `RS-05 Pitch` du D-Bot afin de modéliser la nouvelle coque compacte `PA12-CF` (`P2.2`) par-dessus.

#### P2.2 — Tête compacte type H2 à centre de masse recentré (`~480 à 550 g` mobile)
* **Platines capteurs rapprochées de l'axe** :
  * Fixer l'`OAK-D Pro` (`91 g`) sur une **platine rigide directement solidaire de l'armature interne** à **`<= 35 mm`** devant l'axe de Pitch (plus de montage suspendu sur la coque plastique).
  * Positionner le `ReSpeaker XVF-3800` (`30 g`) et l'électronique annexe (`ESP32-S3`, `BNO085`) juste au-dessus ou légèrement en arrière de l'axe de Pitch pour contrebalancer l'OAK-D tout en gardant le déport net `+10 à +15 mm` de `P1.3`.
* **Coque mince en `PA12-CF`** : Remplacer le casque Mandalorian (`~595 g`) par une coque creuse à paroi `1.8 à 2.0 mm` nervurée de **`160 à 220 g`**.
* **Gain attendu** : Masse en mouvement ramenée de `~1.03 kg` à **`~480 à 550 g`**, rayon de giration divisé par ~`2` -> **moment d'inertie divisé par `6 à 8`**, fréquence propre mécanique multipliée par **`2.5 à 3`**.

#### P2.3 — Suppression du rotulage du palier Yaw (`double 6804-2RS` ou rouleaux croisés)
* **Option A (économique, réutilise les références connues)** : Remplacer le roulement unique `6804-2RS` (`7 mm`) par une **paire de `6804-2RS` espacée de `12 à 15 mm`** via une entretoise rectifiée et une légère précharge axiale (rondelle ressort ondulée) -> bras de levier de reprise de moment multiplié par `~3`, jeu angulaire annulé.
* **Option B (SOTA compacité/rigidité)** : Utiliser un **mini roulement à rouleaux croisés** (`RB3010` ou `RU28`, même principe haute rigidité sans jeu que le `RB8016` du waist) ou un roulement double rangée à contact oblique (type `3204`).

#### P2.4 — Chaîne porteuse 100 % métallique et routage câbles déporté
* **Zéro PLA structurel** : Toute la chaîne entre `Plaque_de_Cou_7075`, le hub Yaw, la chape en U Pitch et la platine porte-OAK-D doit être usinée en **Alu `7075-T6` / `6061-T6`** (épaisseurs respectant `>= 2.5 à 3.0 mm` pour usinabilité CNC) ou composite rigide boulonné sans jeu.
* **Contrainte matérielle RobStride** : Les `RS-05` ayant un **arbre plein sans perçage traversant**, le faisceau (`XT30` puissance `48 V`, `CAN` 2 fils, `USB-3` ultra-souple de l'OAK-D et audio) doit contourner les moteurs via une lumière latérale/postérieure dédiée avec boucle de service libre évitant toute torsion ou contrainte parasite sur les axes.

### 5.3 Niveau 3 : Refonte de l'actionnement pour la course dynamique

À déclencher uniquement si les Niveaux 1 + 2 montrent encore une limite physique de la motorisation QDD `7.75:1` lors d'impacts de course (`2 à 3 g`).

#### P3.1 — Déport des `2 x RS-05` dans le torse + transmission par courroies `GT2`/`GT3` (`2:1` à `3:1`)
* Les deux `RS-05` sont fixés dans le haut du torse (`0 g` d'actionneur dans la tête mobile).
* Une réduction par courroie crantée pré-tendue `2:1` à `3:1` divise l'inertie réfléchie par **`4 à 9`**, réduit le jeu angulaire en sortie d'un facteur `2 à 3` et apporte un amortissement viscoélastique naturel sans à-coup de denture.

#### P3.2 — Cou différentiel parallèle à deux bielles (type Tesla Optimus Gen 2)
* Deux actionneurs fixes en haut du torse pilotent la tête par deux bielles à rotules sans jeu autour d'un cardan central (architecture déjà maîtrisée sur le D-Bot pour les chevilles `DIN 808` + 2 bielles).
* Offre une triangulation rigide exceptionnelle, zéro flexion de chape en U et une masse mobile `< 400 g`. (Donne nativement `Pitch + Roll` ; conserver l'étage `Yaw` dessous pour garder `Yaw + Pitch`.)

#### P3.3 — Micro-actionneurs à réducteur harmonique (`Strain Wave` `50:1 à 80:1`)
* Remplacer les `RS-05` du cou par deux micro-actionneurs harmoniques (jeu `< 1 arcmin`, rigidité torsionnelle maximale, forte irréversibilité naturelle sous charge). Option possible d'un frein électromagnétique à friction à manque de courant si un maintien absolu hors tension est requis.
* Les `2 x RS-05` libérés peuvent être réaffectés ailleurs sur le robot (ex. axes distaux de poignets).

### 5.4 Niveau 4 : Chaîne vision, IMU et perception dynamique

#### P4.1 — Ségrégation des capteurs selon le régime de locomotion
* En marche rapide et course : baser la navigation/V-SLAM exclusivement sur le **LiDAR `Unitree L2` fixe sur le torse** et la paire **stéréo `OV9282` Global Shutter** de l'OAK-D Pro avec **temps d'exposition manuel bridé (`<= 4 à 6 ms`)** pour éliminer le flou de bougé.
* Réserver le flux couleur **`IMX378` Rolling Shutter** aux phases statiques ou de marche lente (reconnaissance fine d'objets, interaction HRI).

#### P4.2 — Boucle VOR prédictive depuis l'IMU torse (`BMI270` à `416 Hz`)
* Ne pas attendre que l'IMU tête (`BNO085` à `100 Hz`) subisse et mesure la secousse : injecter en **feedforward temps réel** la vitesse angulaire du torse (`BMI270` `416 Hz`) dans la consigne `dq_ref` du contrôleur `MIT` du cou pour contre-braquer dès l'impact du pied au sol, complété par l'EIS/VIO logiciel en aval.

#### P4.3 — Règle d'interface mécanique sous l'OAK-D Pro
* **Interdiction formelle des mousses souples** sous la caméra : elles créent un filtre passe-bas mou qui résonne justement entre `8 et 15 Hz` (dans la pire zone pour l'`IMX378`).
* Privilégier soit un **montage 100 % rigide** sur la tête allégée (mode propre `> 60 Hz`), soit des mini-plots élastomères calibrés spécifiquement pour n'amortir qu'au-dessus de `35 à 40 Hz` sans fléchissement basse fréquence.

---

## 6. Matrice de Suivi et Plan d'Évaluation Incrémental

### 6.1 Tableau de suivi des propositions

Cette table sert de grille de pilotage pour évaluer, tester et trancher chaque proposition une par une au fil des sessions.

| ID | Niveau | Proposition | Coût / Complexité | Impact anti-oscillation | Critère de validation sur banc / robot | Statut |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **P1.1** | Niv. 1 | Migration contrôleur cou en mode `MIT` `200-250 Hz` (`Ki = 0`, `Kd` critique, `t_ff` gravité) + profil verrouillage actif | `0 EUR` / Logiciel (`neck.py`) | **Très élevé** (supprime le pompage) | Dépassement `< 2 %`, temps de stabilisation `< 0.25 s`, zéro oscillation entretenue à `0 deg` et `+20 deg` | `[ ] À tester` |
| **P1.2** | Niv. 1 | Correctif gains `RunMode.Position` (`loc_kp = 20-25`, `spd_ki = 0.005`, `spd_filt_gain = 0.4`) | `0 EUR` / Config (`config.py`) | **Moyen** (solution d'attente) | Réduction visible du rebond en séquence `test_neck.py` | `[ ] À tester` |
| **P1.3** | Niv. 1 | Précharge gravitaire anti-backlash (déport CoM volontaire `+10 à +15 mm` avant) | `0 EUR` / CAO ou lest test | **Élevé** (supprime zone morte jeu) | Zéro battement libre autour de `0 deg` ; courant maintien Pitch `< 0.25 A` | `[ ] À évaluer` |
| **P2.1** | Niv. 2 | Extraction `.OBJ`/`.STL` 1:1 mm tête/cou H2 depuis `H2_with_sharpa.usdz` et `H2_dae_base.usd` pour Fusion 360 | `0 EUR` / Script `extract_usd_head_meshes.py` | **Prérequis CAO** | Maillages extraits dans `Exports_CAO_DBot/02_Tete_et_Cou/Benchmark_Unitree_H2/` (`174.27 x 146.80 x 214.86 mm`), prêts à importer en `Millimeter` dans Fusion 360 | `[x] Extrait (à importer Fusion 360)` |
| **P2.2** | Niv. 2 | Refonte tête compacte type H2 (`~480-550 g` mobile, OAK-D `<= 35 mm`, coque `PA12-CF` `160-220 g`) | Impression `PA12-CF` + CAO | **Très élevé** (`I` divisée par `6 à 8`) | Masse mobile mesurée `<= 550 g`, tenue mécanique `OAK-D Pro` + `XVF-3800` validée | `[x] Réalisé CAO v2 (604.28 g mobile, -41.3 % vs V1 ; option 2.0 mm -> < 550 g)` |
| **P2.3** | Niv. 2 | Renforcement palier Yaw (`double 6804-2RS` espacé `12-15 mm` ou rouleaux croisés `RB3010`) | `10 à 60 EUR` / Usinage hub/carter | **Très élevé** (supprime rotulage Yaw) | Jeu angulaire en sommet de tête sous effort latéral `10 N` `< 0.03 deg` | `[x] Réalisé CAO v1 (double 6804-2RS espacé 14.0 mm)` |
| **P2.4** | Niv. 2 | Chaîne porteuse 100 % Alu `7075-T6` + routage câbles déporté hors axe moteur | Usinage CNC | **Élevé** (mode propre `> 60 Hz`) | Zéro pièce PLA porteuse entre torse et platine OAK-D ; harnais libre sur `+/- 65 deg` (`Option A`) | `[x] Réalisé CAO v1 (14 pièces 7075-T6 + EL05 180 deg)` |
| **P3.1** | Niv. 3 | Déport des `2 x RS-05` dans le torse + courroies `GT2`/`GT3` (`2:1 à 3:1`) | Refonte mécanique lourde | **Très élevé** (course) | Évaluation uniquement si Niv. 1 + 2 insuffisants sous secousses `2 à 3 g` | `[ ] Option conditionnelle` |
| **P3.2** | Niv. 3 | Cou différentiel parallèle 2 bielles (type Optimus Gen 2) sur cardan | Refonte mécanique lourde | **Maximal** (rigidité triangulée) | Option avancée V2/V3 si besoin haute dynamique course | `[ ] Option conditionnelle` |
| **P3.3** | Niv. 3 | Remplacement par micro-actionneurs harmoniques `50:1-80:1` (+ frein friction optionnel) | `300 à 600 EUR` | **Maximal** (`< 1 arcmin` jeu) | Option avancée si exigence de blocage mécanique zéro jeu | `[ ] Option conditionnelle` |
| **P4.1** | Niv. 4 | Priorité stéréo `OV9282` Global Shutter (`exp <= 4-6 ms`) + `L2` fixe en course | `0 EUR` / Driver `oak_camera.py` | **Élevé** (qualité vision) | Zéro flou ni effet *jello* sur nuage de points/V-SLAM lors de marche rapide | `[ ] À implémenter` |
| **P4.2** | Niv. 4 | Feedforward VOR depuis `BMI270` (`416 Hz`) vers contrôleur MIT cou | `0 EUR` / ROS 2 + `neck.py` | **Élevé** (suivi horizon) | Latence boucle IMU -> RS-05 `< 15 à 20 ms`, gain stabilisation mesuré sur banc secoueur | `[ ] À implémenter` |
| **P4.3** | Niv. 4 | Fixation rigide `OAK-D Pro` (suppression toute mousse molle résonante `8-15 Hz`) | `0 à 10 EUR` / CAO | **Moyen à élevé** | Spectre accéléromètre tête sans pic de résonance dans `5 à 25 Hz` | `[x] Réalisé CAO v1 (Platine_OAKD_VESA_7075 4 mm Alu 7075)` |

### 6.2 Ordre d'exécution recommandé par vagues

1. **Vague 1 — Validation sur banc (`P1.2` puis `P1.1` + test `P1.3` provisoire)** : Isoler dès maintenant la part logicielle de la part mécanique des oscillations sans rien réusiner.
2. **Vague 2 — Refonte mécanique ciblée (`P2.1` -> `P2.2` + `P2.3` + `P2.4` + `P1.3` natif)** : Diviser l'inertie par `6 à 8`, supprimer le rotulage du palier Yaw et reconstruire une coque légère inspirée du volume H2.
3. **Vague 3 — Verrouillage perception dynamique (`P4.1` + `P4.2` + `P4.3`)** : Stabiliser l'image en marche rapide et en course grâce au Global Shutter `OV9282`, au `L2` fixe et au feedforward `BMI270`.
4. **Vague 4 (conditionnelle) — Refonte actionnement (`P3.1` / `P3.2` / `P3.3`)** : À activer uniquement si les essais de course réelle (`2 à 3 g`) après la Vague 3 révèlent une saturation ou un battement du train `7.75:1`.

---

## 7. Désynchronisations Documentaires Identifiées

Au cours de cette étude, deux écarts factuels ont été relevés entre la documentation active de `Tete_et_Cou` et les fiches constructeurs réelles (à réaligner lors de la prochaine mise à jour des documents `FINAL_` / `AUDIT_`) :

| Point concerné | État documenté actuel | Vérité constructeur / physique vérifiée | Action de réalignement prévue |
| :--- | :--- | :--- | :--- |
| **Réduction interne du `RobStride RS-05`** | [AUDIT_ETUDE_Tete_et_Cou.md](./AUDIT_ETUDE_Tete_et_Cou.md#L98) indique `Direct : 1 : 1` en §1 puis `10:1` en §12.1 | [RS05User Manual260713.pdf](../../Manuels/RS05User%20Manual260713.pdf) p. 11 certifie **`Deceleration ratio: 7.75:1`** (train planétaire) | Corriger `1:1` et `10:1` vers `7.75:1` dans `FINAL_CONSOLIDE_Tete_et_Cou.md` et `AUDIT_ETUDE_Tete_et_Cou.md` |
| **Solénoïdes `LEX-SOLEN-04` (`Parking Brake`)** | [AUDIT_ETUDE_Tete_et_Cou.md](./AUDIT_ETUDE_Tete_et_Cou.md#L284) compte `2 x 30 g = 60 g` et retient la goupille de blocage en §12 | Fiche Lextronic : masse **`45 g`/pièce (`90 g` la paire)**, force **`40 g` (`0.39 N`)** ; inapte en marche/course et sujet au grippage sous cisaillement | Statuer sur le retrait définitif des `LEX-SOLEN-04` après validation de la Vague 1 (`MIT` + butée `EPDM`) |

---

## 8. Références et Sources

* **Documentation mécanique cou et torse** :
  * [AUDIT_ETUDE_Tete_et_Cou.md](./AUDIT_ETUDE_Tete_et_Cou.md)
  * [FINAL_CONSOLIDE_Tete_et_Cou.md](./FINAL_CONSOLIDE_Tete_et_Cou.md)
  * [STUDY_Montage_Cou.md](./STUDY_Montage_Cou.md)
  * [DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md](../Torse_et_Bassin/DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md)
  * [FINAL_Dimensions_et_Leviers.md](../../00_Architecture_Centrale/FINAL_Dimensions_et_Leviers.md)
* **Perception, logiciel et outillage CAO** :
  * [AUDIT_ETUDE_04_Perception_et_Sensors.md](../../04_Perception_et_Sensors/AUDIT_ETUDE_04_Perception_et_Sensors.md)
  * [neck.py](../../Code/dbot/motors/neck.py)
  * [config.py](../../Code/dbot/config.py)
  * [extract_usd_head_meshes.py](../../Code/scripts/cad_tools/extract_usd_head_meshes.py)
* **Manuels constructeurs et fichiers externes Unitree** :
  * [RS05User Manual260713.pdf](../../Manuels/RS05User%20Manual260713.pdf)
  * `/Users/davidsergent/Downloads/H2_with_sharpa.usdz`
  * `/Users/davidsergent/Downloads/H2_dae_base.usd`
  * `/Users/davidsergent/Downloads/h1_base.usd`
