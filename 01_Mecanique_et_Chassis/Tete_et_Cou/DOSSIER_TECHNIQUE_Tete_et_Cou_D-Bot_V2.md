---
type: dossier_technique
title: Dossier Technique de Référence — Tête et Cou D-Bot V2 (Unitree H2 1.08x / PhysCAD)
subsystem: Tete_et_Cou
status: active
superseded_by: ""
cad_source: Tete_Cou_Master (PhysCAD)
cad_version: v2
updated: 2026-12-29
depends_on:
  - ./SYNTHESE_METROLOGIQUE_Tete_et_Cou.md
  - ./STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md
  - ../Torse_et_Bassin/DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md
  - ../../04_Perception_et_Sensors/FINAL_Architecture_Audio.md
---

# Dossier Technique de Référence : Tête et Cou D-Bot V2 (`Tete_Cou_Master v2` / PhysCAD `0.9.48`)

> **Statut** : **Référence active unique (Niveau 1)** — remplace intégralement l'ancienne architecture V1 Fusion 360 / casque Mandalorian (`FINAL_CONSOLIDE_Tete_et_Cou.md`, `AUDIT_ETUDE_Tete_et_Cou.md`, `FINAL_URDF_Cou.md`, passés en `status: obsolete`).  
> **Source de vérité CAO** : `Tete_Cou_Master v2 (PhysCAD 0.9.50)` (`~/Documents/PhysCAD/D-Bot/Tete_Cou/Tete_Cou_Master.physcad`, `0` erreur de timeline ; *session du `2026-12-28` en cours en mémoire avant `Cmd+S`, export souverain `FCStd` et snapshot `restic` à rafraîchir après sauvegarde*).  
> **Exports souverains & sauvegardes** : `Exports_CAO_DBot_PhysCAD/02_Tete_et_Cou/` (`DBot_Tete_et_Cou_Souverain.FCStd` `2.55 Mo` jalon `2026-12-27`, `28` composants uniques / `29` occurrences, `0` lien cassé, `restic 6ae68ed8`, `2026-12-27_2306_tete_v2_physcad-0.9.48.zip` `17.31 MiB`).  
> **Audit de référence** : [SYNTHESE_METROLOGIQUE_Tete_et_Cou.md](./SYNTHESE_METROLOGIQUE_Tete_et_Cou.md) | `Exports_CAO_DBot_PhysCAD/02_Tete_et_Cou/Audits/AUDIT_METROLOGIQUE_Tete_et_Cou.json`.

---

## 📑 Sommaire

- [**1. Architecture Globale V2 et Choix Morphologique**](#1-architecture-globale-v2-et-choix-morphologique)
- [**2. Chaîne Cinématique 2-DOF (Yaw -> Pitch), Moteurs EL05 / RS-05 et Spécification URDF V2**](#2-chaîne-cinématique-2-dof-yaw---pitch-moteurs-el05--rs-05-et-spécification-urdf-v2)
  - [2.1 Spécifications Actionneurs EL05 / RS-05 et Protocole MIT](#21-spécifications-actionneurs-el05--rs-05-et-protocole-mit)
  - [2.2 Convention Axes URDF (REP 103) et Table des Liens / Joints V2](#22-convention-axes-urdf-rep-103-et-table-des-liens--joints-v2)
  - [2.3 Orientation 180 deg des Moteurs et Lumière de Passage Câbles](#23-orientation-180-deg-des-moteurs-et-lumière-de-passage-câbles)
- [**3. Squelette Interne 100 % Aluminium 7075-T6 (P2.4 et P4.3)**](#3-squelette-interne-100--aluminium-7075-t6-p24-et-p43)
- [**4. Coque Crânienne H2 Démontable en 2 Parties (PA12-CF) et Visière Cyclope Organique**](#4-coque-crânienne-h2-démontable-en-2-parties-pa12-cf-et-visière-cyclope-organique)
  - [4.1 Coques Avant et Arrière H2 (Plan de Coupe X = 14.0 mm)](#41-coques-avant-et-arrière-h2-plan-de-coupe-x--140-mm)
  - [4.2 Visière Cyclope Organique (Nez Pincé, Congés et Aération)](#42-visière-cyclope-organique-nez-pincé-congés-et-aération)
- [**5. Intégration Capteurs (OAK-D Pro Affleurant et ReSpeaker XVF3800)**](#5-intégration-capteurs-oak-d-pro-affleurant-et-respeaker-xvf3800)
  - [5.1 Caméra Stéréo OAK-D Pro AF (Affleurante et Rigide)](#51-caméra-stéréo-oak-d-pro-af-affleurante-et-rigide)
  - [5.2 Module Audio ReSpeaker XVF3800 et 4 Cheminées TPU 95A Affleurantes](#52-module-audio-respeaker-xvf3800-et-4-cheminées-tpu-95a-affleurantes)
- [**6. Bilan de Masse Consolidé et Comparatif V1 vs V2**](#6-bilan-de-masse-consolidé-et-comparatif-v1-vs-v2)
- [**7. Nomenclature Locale (BOM V2), Quincaillerie et Solénoïdes**](#7-nomenclature-locale-bom-v2-quincaillerie-et-solénoïdes)
- [**8. Traçabilité CAO, Captures Visuelles et Recommandations Atelier**](#8-traçabilité-cao-captures-visuelles-et-recommandations-atelier)

---

## 1. Architecture Globale V2 et Choix Morphologique

La refonte **Tête et Cou V2** répond aux objectifs fixés par l'étude [STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md](./STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md) (Vague 2 : `P2.2`, `P2.3`, `P2.4`, `P4.3`) :

- **Gabarit morphologique retenu : Unitree H2 à l'échelle `1.08x`** (préféré au H2+ trop volumineux, au G1 trop excentré pour l'OAK-D Pro + audio, et au R1 moins harmonieux). Ce ratio `1.08x` aligne naturellement la largeur du visage (`151.25 mm` hors visière, `160.00 mm` avec pavillons d'oreilles de la visière) et la hauteur (`223.95 mm`) sur le buste `Torse_Full_All_Master v58`.
- **Conception modulaire dédiée dans PhysCAD** : la tête constitue le **2e fichier maître modulaire officiel** du robot (`Tete_Cou_Master.physcad`), séparé de `Torse_Full_All_Master.physcad` pour éviter la limite JSON V8/Electron (`512 MiB`) et permettre des rebuilds rapides (`< 2 s`).
- **Squelette 100 % Aluminium `7075-T6` découplé des peaux FDM** : aucune pièce `PLA` ou `PA12-CF` ne reprend les efforts de maintien entre la plaque de cou, les moteurs `EL05`, les `4x` roulements `6804-2RS` et la platine rigide `OAK-D Pro`.
- **Bibliothèque partagée `_Bibliotheque_Capteurs/`** : `OAK_D_Pro_Simple.physcad` (`78 KB`) et `ReSpeaker_XVF3800_Simple.physcad` (`101 KB` vs `17.8 MB` de STEPs bruts) sont maintenus comme modèles allégés réutilisables.

![Vue de face Tête et Cou V2 (H2 1.08x, visière Cyclope et OAK-D Pro affleurant)](./media/tete_v2_face.png)

---

## 2. Chaîne Cinématique 2-DOF (Yaw -> Pitch), Moteurs EL05 / RS-05 et Spécification URDF V2

### 2.1 Spécifications Actionneurs EL05 / RS-05 et Protocole MIT

Le cou conserve l'architecture série **2-DOF (`Yaw -> Pitch`)** pilotée par deux moteurs **RobStride `EL05` / `RS-05`** liés depuis `_Bibliotheque_Moteurs_RobStride/EL05_RobStride_Simple.physcad` *(proxy analytique `85.0 Ko`, `0` surface B-Spline, calibre exact **`228.46 g`** ; fichier STEP OEM `EL05_RobStride.physcad` archivé intact)*.

| Paramètre Constructeur (`RS05User Manual260713.pdf`) | Valeur Certifiée | Remarque Ingénierie |
| :--- | :---: | :--- |
| **Rapport de réduction interne (train planétaire)** | **`7.75:1`** | Corrige l'erreur historique V1 (`1:1` / `10:1` obsolètes) |
| **Masse calibrée STEP OEM (`EL05_RobStride`)** | **`228.46 g`** / unité | `2x EL05 = 456.92 g` (moteurs Yaw + Pitch) |
| **Couple nominal / crête** | **`1.6 N.m` / `5.5 N.m`** | Limite opérationnelle logicielle bridée à `5.5 N.m` |
| **Facteurs d'échelle CAN MIT (16-bit)** | **`17.0 N.m` / `33.0 rad/s`** | À utiliser obligatoirement dans l'encodeur/décodeur CAN MIT (`Code/dbot/motors/neck.py`) |
| **Vitesse opérationnelle recommandée** | **`<= 3.14 rad/s`** | Protection mécanique et optique |
| **Alimentation bus** | **`48 V DC`** | Sortie XT30 + CAN déportée (zéro arbre creux traversant) |

### 2.2 Convention Axes URDF (REP 103) et Table des Liens / Joints V2

Dans `Tete_Cou_Master.physcad`, le repère CAO est **natif REP 103** : **`+X` vers l'avant (regard)**, **`+Y` vers la gauche**, **`+Z` vers le haut**.

| Joint URDF | Type | Axe (xyz) | Position Locale (mm) | Limites Logicielles | Liens Parent -> Enfant |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `neck_yaw_joint` | `revolute` | `0 0 1` (`+Z`) | `(0.0, 0.0, 0.0)` | **`+/- 1.134 rad` (`+/- 65 deg`, FOV horizontal `~202-210 deg`, passage câbles lumière `>= 8.0 mm` bord / `14.9-27.0 mm` centre)** | `torso_link` (`Plaque_de_Cou_7075_Ref`) -> `neck_yaw_link` |
| `neck_pitch_joint` | `revolute` | `0 1 0` (`+Y`) | **`(30.0, 0.0, 130.0)`** | **`[-0.44, +0.51] rad` (`[-25, +29] deg` méca = `[-13, +41] deg` optiques ; `0.00000 cm3` collision)** | `neck_yaw_link` (`Chape_Yaw_U_7075`) -> `neck_pitch_link` |
| `oak_d_pro_optical_joint` | `fixed` | — | **`(122.3, 0.0, 135.75)`**, **`pitch +12.0 deg` bas** | **`+41 deg` bas / `-13 deg` haut** (`+68.5 deg` bord bas FOV, sol visible dès **`~0.54 m`** devant les orteils à `H = 1.566 m`) | `neck_pitch_link` -> `oak_d_pro_link` |
| `respeaker_array_joint` | `fixed` | — | **`(24.0, 0.0, 212.04)`** | — | `neck_pitch_link` -> `respeaker_link` |

### 2.3 Orientation 180 deg des Moteurs et Lumière de Passage Câbles

- **Double rotation `180 deg`** : les deux actionneurs **`EL05_Yaw`** (`Z = 0..47 mm`, face stator supérieure certifiée à **`Z = 44.00 mm`**, stator `Ø 46.0 mm` / `R = 23.0 mm`) et **`EL05_Pitch`** (axe **`(X = 30.0, Z = 130.0 mm)`**) sont orientés à **`180 deg`** afin que leurs connecteurs **XT30 + CAN pointent vers `-X` (l'arrière)**, directement dans l'alignement du couloir de câbles. *(Attention : `Torse_Full_All_Master` utilise le repère inverse `+X = dos / -X = avant`, soit `180 deg` d'écart autour de `Z` par rapport à `Tete_Cou_Master`.)*
- **Plaque de cou unique liée (`Plaque_de_Cou_7075_Ref.physcad`, `g919` / `f921`)** : exportée depuis `f61` de `Torse_Full_All_Master.physcad` vers `_Bibliotheque_Interfaces/Plaque_de_Cou_7075_Ref.{step,physcad}` (**`30.5427 cm3` / `85.83 g`**, `valid: True`, `56` faces / `94` arêtes, lumière courbe arrière **`R_in = 28.50 / R_out = 44.00 / bouts 2x R = 7.75 mm`** + congés **`R = 1.5 mm`** haut/bas + chanfrein périphérique **`2.34 mm x 45 deg`** + `4x M3` `PCD Ø 38.49 mm` calés à **`37° / 127° / 217° / 307°`** sur `EL05` réel). **Mise à jour du `2026-12-29`** : les `3x` avant-trous `M5` d'entretoises (`R = 30.0 mm`, ex-`f5656..f5658`) sont **supprimés** et les **`4x` trous périphériques `M5` (`Ø 5.031 mm`, `r = 42.55 mm` / `PCD Ø 85.10 mm`)** sont **fraisés à `90 deg` `Ø 10.00 mm`** (prof. **`2.485 mm`**, portée cylindrique restante **`2.195 mm`**, garde radiale **`+0.11 mm`** avant le chanfrein périphérique `R = 47.66 mm`) pour vis **`4x FHC M5 x 50 mm`** affleurantes sous la collerette `Cou_Rotatif_Yaw_PA12CF`. **Liée en direct** dans `Tete_Cou_Master` (`checkLinks: ok`).
- **Refonte `O2 + 12 deg` — `Carter_Fixe_Yaw_7075` Option 1 monobloc sur stator `EL05_Yaw` (`f336`, `Z = 44.0..96.5 mm`, `0` entretoise)** :
  - *Pourquoi* : les `3` entretoises `D 8x1 mm` à `R = 30.0 mm` (anciennes features `f891..f918`, `f928`, `f931..f942` désactivées) entraient en collision dès `Yaw +/- 15..35 deg` avec la paroi concave profonde du cou rotatif. Le montage direct sur les **`8x M3` supérieurs d'`EL05_Yaw`** (`PCD Ø 41.50 mm`, `R = 20.75 mm`, angles exacts **`+/- 22.5, +/- 67.5, +/- 112.5, +/- 157.5 deg`**, prof. `5.0 mm` STEP / `7.0 mm` manuel `RS-05`) libère intégralement l'enveloppe externe au-delà de `R = 24.0 mm` et réduit la masse du palier Yaw de **`~53 g`**.
  - **Cloche monobloc lisse étagée (`Alu 7075-T6`, `12.512 cm3` / `35.16 g`)** : embase **`Ø 48.0 x 5.0 mm`** (`Z = 44.0..49.0 mm`, `8x Ø 3.4 mm` traversants) + fût cylindrique lisse **`Ø 35.6 mm`** (`Z = 49.0..96.5 mm`, paroi uniforme **`1.80 mm`**, `0` cannelure, `Sf > 200` en flexion). Alésage interne étagé : `Ø 34.0 mm` (`Z = 44.0..59.5 mm`, dégageant le rotor `Ø 30 mm` et `Hub_Yaw` `Z = 47..49.5 mm`), épaulement `Ø 28.0 mm` (`Z = 59.5..61.5 mm`), alésage roulements `Ø 32.0 H7` (`Z = 61.5..96.5 mm`).
  - **Visserie `8x CHC M3x10` inox `A2-70` (`f1047..f1061`, `Loctite 243`)** : têtes `Ø 5.5 mm` descendant verticalement sans cannelure (**`+0.20 mm`** de jeu radial au fût `R = 17.8 mm`, `20.75 - 2.75 = 18.0 mm`), prise `5.0 mm` exacte dans le stator `EL05_Yaw` sans talonnage.
- **Double palier Yaw à entraxe doublé `28.0 mm` (`O2`) + `2x` entretoises `L = 21.00 mm` + fixation Option 1A (`2026-12-29`)** : les `2x` roulements **`6804-2RS`** (`Z = 61.5..68.5` et `89.5..96.5 mm`, Ø int. `20` / Ø ext. `32` / larg. `7 mm`) doublent leur entraxe (`14.0 -> 28.0 mm`), divisant par `2` les efforts radiaux de basculement en Pitch. Leur positionnement axial est garanti en **une seule prise CNC** (`Ø 32 H7` débouchant dans `Carter_Fixe_Yaw_7075`) par **deux entretoises tubulaires appairées `L = 21.00 mm` (`Z = 68.5..89.5 mm`)** en Alu `7075-T6` : **`Entretoise_Ext_Roulements_Yaw_7075`** (`f1214`, `Ø 31.8 x 28.0 mm`, `10.53 g`) et **`Entretoise_Int_Roulements_Yaw_7075`** (`f1216`, `Ø 24.0 x 20.1 mm`, `7.97 g`). **`Hub_Yaw_Double6804_7075`** (`f353`, `Z = 44.5..97.0 mm`, `14.859 cm3` / **`41.75 g`**) est recalé sur la **vraie face rotor `RS-05` (`+0.5 mm`, `EL05_RobStride_Simple` recalibré à `228.460 g`)** avec `6x Ø 4.30 mm` (`PCD Ø 24.0 mm`), **`3x` alésages tétons `Ø 4.05 H7` prof. `3.5 mm` (`PCD Ø 19.0 mm`, `90°, 210°, 330°`)** et **tête pleine `Z = 75..97 mm`**. **`Chape_Yaw_U_7075`** (`f368`, **`52.061 cm3` / `146.29 g`**) est solidarisée en **Option 1A** par **`1x FHC M5 x 18` (`12.9`, fraisure `90 deg` `Ø 10.00 mm` affleurante `Z <= 103.0 mm`, `f1219`, garde `+4.0 mm` sous `EL05_Pitch`) + `2x` goupilles rectifiées `ISO 8734 Ø 3 x 14 mm` (`91585A374`) sur `PCD Ø 14.0 mm`** (`(0, +/- 7.0)`, pont matière **`+0.50 mm`** vers la fraisure, paroi ext. **`+1.50 mm`**, couple en cisaillement pur **`> 75 Nm`**). *(Les `4x` trous `M3` à `(20, +/-18)` / `(-19, +/-18)` restent dédiés au cou rotatif `Cou_Rotatif_Yaw_PA12CF`.)*
- **Cou rotatif hyperboloïde sculpté C2 + dôme occipital télescopique `Cou_Rotatif_Yaw_PA12CF` (`f1116`, solidaire de Yaw)** : surface paramétrique loftée continue étanche (`90.375 cm3` / **`50.61 g`** après élargissement radial continu C2 quintique de la base et décimation `manifold3d` `30 118` triangles, `0` arête non-manifold, `Z = -3.35..159.67 mm`, `Ø 107.6 mm` à la collerette évasée -> `77.6 -> 83.6 mm`, épaisseur min **`2.200 mm`**, bride interne `Z = 91..97 mm` `R_in = 20.5 mm`, `4x` inserts laiton `M3` `Ø 4.6 mm`, **tunnel câbles interne `19 x 28 mm` sans encoche externe + voile plat inférieur arrière supprimé pour passage câbles `100 %` libre**). La **collerette évasée à `360 deg` (`Ø 107.6 mm`, `R_in = 51.59 mm` / `R_out = 53.80 mm`, `Z = -3.35..+2.75 mm`, transition C2 continue sans méplat ni marche jusqu'à `Z = 18.0 mm`)** recouvre **`71.6 %` de `Plaque_de_Cou_7075_Ref`** (`3.35 / 4.68 mm`, masquant `100 %` du chanfrein de `2.34 mm` + `1.01 mm` du bord vertical) avec des **jeux de rotation FDM sécurisés** : **`+1.59 mm` radial** autour de la plaque (`R = 50.00 mm`), **`+1.50 mm` axial** sur le dessus de la plaque (`Z = 0.00 mm`, distance 3D min **`1.500 mm`**), **`+1.33 mm` axial** au-dessus de `Plastron_Ventral_Torse` (`Z = -4.68 mm`), **`+0.99 mm` radial** sur l'alésage central autour de `Carter_Fixe_Yaw_7075` (`R = 24.00 mm`) et `0.00000 cm3` d'interférence sous le menton à `Pitch = +29 deg` *(attention montage : les `4x` vis `Equerre cou / Plaque_de_Cou_7075` à `r = 28.4 / 30.0 mm` doivent être en **`FHC M4` affleurantes** `Z <= 0.00 mm`)*. Le **dôme occipital télescopique invariant en Pitch** (super-ellipsoïde centré sur l'axe Pitch **`(30.0, 0.0, 130.0)`**, `rxz = 79.2 mm`, `ry = 45.0 mm`, `p = 3.6`, paroi `2.2 mm`, `Z = 93.5..159.66 mm`, `ang_hi = 22 deg`, `X <= 4.5 mm`) s'escamote à l'intérieur de `Coque_Arriere` et **ferme intégralement la nuque à `Pitch = +29 deg` (`0` fuite en raycast : `294/294` radial `az = 80..280 deg` et `320/320` latéral `X = -42..+20, Z = 97..155`)**. **Limites retenues & audit 3D `manifold3d` certifié (`Option A`, biomécanique humanoïde + faisceau libre sans pincement) : `Yaw = [-65, +65] deg` (`+/- 1.134 rad`, `f1079`, jeu `>= 8.0 mm` bord lumière / `14.9-27.0 mm` centre, FOV horizontal `~202-210 deg`), `0.00000 cm3` de collision sur `Yaw = [-65, +65] deg` (`f1079`), en montage vertical (`dz = 0..+50 mm`), au démontage `-X` (`0..-65 mm`) ET sur `Pitch = [-25, +29] deg` méca (`f1080`, `[-0.436, +0.506] rad` = `[-13, +41] deg` optiques ; butée naturelle répartie à `+29.5 deg`)**, sol visible dès **`~0.54 m` devant les orteils** (`H = 1.566 m`, bord bas FOV `+68.5 deg`).

![Vue isométrique interne du squelette 100 % Aluminium 7075-T6 et capteurs](./media/tete_v2_squelette_interne.png)

---

## 3. Squelette Interne 100 % Aluminium 7075-T6 (P2.4 et P4.3)

Toutes les cotes et masses ci-dessous proviennent directement de l'audit certifié `AUDIT_METROLOGIQUE_Tete_et_Cou.json` (`density = 2.81 g/cm3` pour `Aluminum 7075-T6/T651`, `5.2469 g/cm3` densité équivalente pour `3.4306 cm3 = 18.00 g` par roulement `6804-2RS`).

| Composant | Sous-ensemble | Matériau | Vol. (`cm3`) | Masse (`g`) | Encombrement `X x Y x Z` (`mm`) | Rôle Mécanique |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **`Plaque_de_Cou_7075_Ref` (`g919`/`f921`)** | `_Bibliotheque_Interfaces/` (liée) | Alu `7075-T6` | `30.54` | **`85.83`** | `100.0 x 100.0 x 4.7` | Source unique liée depuis `Torse f61` (lumière courbe `R = 1.5 mm`, chanfrein `2.34 mm`, `4x M3` à `37°`, `4x FHC M5` fraisurés `90 deg` `Ø 10.0 mm`, `0` trou d'entretoise `R = 30.0 mm`) — *déjà comptée dans le Torse* |
| **`Carter_Fixe_Yaw_7075` (`f336`, Option 1)** | `02_Palier_Yaw_Double6804_7075` | Alu `7075-T6` | `12.51` | **`35.16`** | `48.0 x 48.0 x 52.5` | Cloche monobloc lisse `Ø 48.0 -> Ø 35.6 mm` (`Z = 44.0..96.5 mm`, paroi `1.80 mm`), `8x Ø 3.4 mm` sur `PCD Ø 41.50 mm` |
| **`Vis_CHC_M3x10` (`x8`, `f1047..f1061`)** | `02_Palier_Yaw_Double6804_7075` | Inox `A2-70` (`304`) | `~0.90` | **`~7.20`** | `5.5 x 5.5 x 13.0` | Fixation directe sur stator supérieur `EL05_Yaw` (`8x M3`, prof. `5 mm`, `Loctite 243`, jeu `+0.20 mm` au fût) |
| **`Hub_Yaw_Double6804_7075` (`f353`)** | `02_Palier_Yaw_Double6804_7075` | Alu `7075-T6` | `14.86` | **`41.75`** | `30.0 x 30.0 x 52.5` | Moyeu rotor `EL05_Yaw` recalé à `Z = 44.5..97.0 mm`, `3x Ø 4.05 H7` (`PCD Ø 19.0 mm`), tête pleine `Z = 75..97 mm` taraudée `M5` + `2x Ø 3 H7` (`PCD Ø 14.0 mm`) |
| **`Entretoise_Ext_Roulements_Yaw_7075` (`f1214`)** | `02_Palier_Yaw_Double6804_7075` | Alu `7075-T6` | `3.75` | **`10.53`** | `31.8 x 31.8 x 21.0` | Entretoise bagues ext. (`Ø 31.8 x 28.0 x 21.00 mm`, `Z = 68.5..89.5 mm`) positionnant `6804-2RS` haut |
| **`Entretoise_Int_Roulements_Yaw_7075` (`f1216`)** | `03_Chape_Yaw_U_Pitch_7075` | Alu `7075-T6` | `2.84` | **`7.97`** | `24.0 x 24.0 x 21.0` | Entretoise bagues int. (`Ø 24.0 x 20.1 x 21.00 mm`, `Z = 68.5..89.5 mm`) pour serrage axial sain Option 1A |
| **`Roulement_6804_2RS_Yaw_Bas/Haut`** | `02_Palier_Yaw_Double6804_7075` | `6804-2RS` (`x2`) | `2x 3.43` | **`36.00`** | `32.0 x 32.0 x 7.0` | Double palier Yaw (**entraxe doublé `28.0 mm`**, `Z = 61.5..68.5` / `89.5..96.5 mm`) |
| **`Chape_Yaw_U_7075` (`f368`)** | `03_Chape_Yaw_U_Pitch_7075` | Alu `7075-T6` | `51.62` | **`145.06`** | `76.5 x 71.0 x 55.0` | Chape U décalée `(+10, +25)`, `Z = 97..152 mm`, Option 1A (`1x FHC M5` + `2x Ø 3 H7`), `4x Ø 3.4` (`M3` cou rotatif), `4x` passages stator `EL05_Pitch` alignés `37°` (`PCD Ø 38.50`) + dégagements `Ø 6.0 mm` |
| **`Roulement_6804_2RS_Pitch_G/D`** | `03_Chape_Yaw_U_Pitch_7075` | `6804-2RS` (`x2`) | `2x 3.43` | **`36.00`** | `32.0 x 7.0 x 32.0` | Paliers symétriques d'axe Pitch **`(X = 30, Z = 130)`** |
| **`Arbre_Pitch_G_7075` (`f389`)** | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | Alu `7075-T6` | `6.06` | **`17.03`** | `28.0 x 15.5 x 28.0` | Arbre suiveur/entraîneur côté `+Y` (`Y = 26.0..41.5 mm`), lamage `Ø 9.0 mm` (`1x CHC M5 x 10`), `2x Ø 3 H7` (`PCD Ø 11.5 mm`) + `4x M4` vers `Flanc_Pitch_G` (`PCD Ø 20.0 mm`) |
| **`Bride_Rotor_Pitch_G_7075` (`f1227`)** | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | Alu `7075-T6` | `3.40` | **`9.56`** | `33.0 x 5.0 x 33.0` | Bride rotor `RS-05` (`Y = 21.0..26.0 mm`, garde `+0.50 mm` chape), **`6x FHC M4 x 8` fraisurées `90 deg` `Ø 8.0 mm` (`f1240`, `PCD Ø 24.0 mm`)**, `3x Ø 4.05 H7` tétons (`PCD Ø 19.0 mm`), `1x M5` central + `2x Ø 3 H7` (`PCD Ø 11.5 mm`) |
| **`Hub_Pitch_D_7075` (`f393`)** | `03_Chape_Yaw_U_Pitch_7075` | Alu `7075-T6` | `4.16` | **`11.70`** | `28.0 x 12.0 x 28.0` | Moyeu suiveur côté palier opposé (`-Y`), `4x` avant-trous taraudés `M4` prof. `5.0 mm` (`f1245..f1248`, `PCD Ø 20.0 mm`) |
| **`Platine_OAKD_VESA_7075` (`f398`)** | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | Alu `7075-T6` | `5.70` | **`16.01`** | `9.4 x 91.0 x 26.8` | Fixation rigide `2x M4` VESA `75 mm`, inclinée `+12.0 deg` vers le bas, `4x FHC M3x8` affleurantes vers `Equerre_Platine_OAKD_G/D` (oreilles latérales supprimées) |
| **`Flanc_Pitch_G/D_7075` (`f406`/`f415`)** | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | Alu `7075-T6` | `2x 6.33` | **`35.58`** | `83.9 x 4.0 x 36.5` | Bras latéraux allégés, délardés à `12.0 deg`, `4x FHC M4` + `2x M3` pattes + `2x FHC M3` `Equerre_Platine_OAKD` + `2x FHC M3` `Equerre_Traverse` |
| **`Traverse_Superieure_7075` (`f424`)** | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | Alu `7075-T6` | `4.18` | **`11.74`** | `12.0 x 91.0 x 4.0` | Entretoise haute rigidifiant le berceau (`4x FHC M3x8` vers `Equerre_Traverse_G/D`) et portant les montants audio |
| **`Equerre_Platine_OAKD_G/D_7075` (`f1436`/`f1450`, `x2`)** | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | Alu `7075-T6` | `2x 1.06` | **`5.95`** | `15.8 x 10.0 x 24.5` | Équerres inclinées `12.0 deg` liant `Platine_OAKD_VESA` aux 2 flancs (`4x FHC M3x8`/côté, dégagement VESA `Ø 10.0 mm`, `+1.50 mm` jeu `M4`) |
| **`Equerre_Traverse_G/D_7075` (`f1464`/`f1476`, `x2`)** | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | Alu `7075-T6` | `2x 1.43` | **`8.04`** | `12.0 x 17.5 x 13.0` | Équerres liant `Traverse_Superieure` aux 2 flancs (`4x FHC M3x8`/côté, hors `Montant_Couronne`) |
| **`Entretoise_Patte_Coque_G/D_7075` (`f622`/`f630`, `x2`)** | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | Alu `7075-T6` | `2x 2.76` | **`15.49`** | `9.0 x 15.0 x 25.0` | Pièce 1 (blocs CNC 2.5D, `X = 41.5..50.5, |Y| = 45.5..60.5, Z = 124..149`), `2x CHC M3x12` lamés `Ø 6.0 x 7.0 mm` (`X = 46.0, Z = 133/140`) + `2x` taraudages `M3` borgnes (`X = 44.0, Z = 127.5/145.5`) |
| **`Plaque_Fixation_Coque_G/D_7075` (`f1259`/`f1267`, `x2`)** | `04_Berceau_Tete_et_Platine_OAKD_VESA_7075` | Alu `7075-T6` | `2x 4.38` | **`24.59`** | `45.5 x 4.0 x 25.0` | Pièce 2 (tôle plate `4.0 mm` bord à bord, `X = 5.0..50.5, |Y| = 60.5..64.5, Z = 124..149`), `2x FHC M3x10` fraisurées `90 deg Ø 6.0 mm` (`Z = 127.5/145.5`) + `4x` taraudages `M3` harmonisés (`2x` `Coque_Arriere` `X = 9.0` + `2x` `Visiere` `X = 30.0`, `Z = 128/144`) |

> **Contrôle d'alignement automatique (`AUDIT_ALIGNEMENT_Tete_et_Cou.json`)** : **`5 / 5` paires bilatérales symétriques OK** (`Flanc_Pitch`, `Patte_Fixation_Coque`, `Montant_Couronne`, `Hub_Pitch`, `Roulement_6804_Pitch`) par rapport au plan médian `Y = 0.0 mm` *(`Entretoise_Avant_G/D_7075` supprimées le `2026-12-29` avec les oreilles latérales de `f398`)*.

---

## 4. Coque Crânienne H2 Démontable en 2 Parties (PA12-CF) et Visière Cyclope Organique

### 4.1 Coques Avant et Arrière H2 (Plan de Coupe `X = 14.0 mm`)

Générées par opérations booléennes étanches (`manifold3d` / `trimesh`, script `build_h2_2part_shells.py`) sur le gabarit `H2_head_yaw_108_local` (**paroi allégée `~2.0–2.3 mm`** via EDT `0.75 mm` + lissage gaussien `sigma = 0.8`, niveau `3.00 mm`, densité FDM calibrée `PA12-CF = 0.560 g/cm3`) :

| Pièce | Fichier Maillage | Volume (`cm3`) | Masse (`g`) | Encombrement `X x Y x Z` (`mm`) | Caractéristiques |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **`Coque_Avant_H2_A4_PA12CF` (`f1131`)** | `Coque_Avant_H2_A4_PA12CF.stl` (étanche, `1` corps) | `124.72` | **`69.84`** | `109.65 x 151.25 x 223.63` | **Allégée `-67.56 g`** (`~2.0–2.3 mm`), plan `X >= 24.0 mm`, raccord sous oreille `Z = 86.0 mm`, **berceau conformant `2.2 mm` + sous-face `2.1 mm`** (butée naturelle `+29.5 deg` / `+41.5 deg` opt.), coupes `OAK-D`/`USB-C` `12.0 deg` |
| **`Coque_Arriere_H2_PA12CF` (`f659`)** | `Coque_Arriere_H2_PA12CF.{ply,stl}` (étanche, `1` corps, `30 494` tri) | `88.59` | **`49.61`** | `88.43 x 152.28 x 157.97` | **Allégée (`~2.0–2.3 mm`) + bossages d'oreilles creux coaxiaux** (`R_out = 27.60 / R_in = 25.60 mm`, contact affleurant **`0.010 mm`** sur faces internes `|Y| = 76.15 mm` de la visière, **`0.00000 cm3`** d'interférence), `X <= 23.99 mm`, `Z = 85.99..243.96 mm`, découpe 3D balayée cou + dôme `[-25, +29] deg` |

- **Imprimabilité Qidi Plus 4** : les deux coques tiennent sans découpe additionnelle dans le volume `305 x 305 x 280 mm`, et l'assemblage mécanique latéral est repris par les deux ensembles 2 pièces bord à bord **`Entretoise_Patte_Coque_G/D_7075` + `Plaque_Fixation_Coque_G/D_7075`** (`X = 5.0..50.5 mm`, `Z = 124.0..149.0 mm`, face externe à `|Y| = 64.5 mm`, jeux `>= +1.04 mm` vs `Coque_Avant`, `+2.37 mm` vs `Visiere_Cyclope` et `+5.23 mm` vs `Coque_Arriere`) avec **`2x M3` sur `Coque_Arriere` (`X = 9.0 mm`)** et **`2x M3` face au pavillon d'oreille de `Visiere_Cyclope` (`X = 30.0 mm`, `Z = 128.0 / 144.0 mm`)**.
- **Variante monobloc imprimable allégée `O2 + 12 deg` (coque avant + visière évidée `12.0 deg`)** : export **`Coque_Avant_Monobloc_Visiere_A4_PA12CF.stl`** (`239.589 cm3` / **`134.17 g`**, étanche, `1` corps). *(L'ancien export v2 droit `Coque_Avant_H2_v2_preA4.stl` est conservé en archive.)*

### 4.2 Visière Cyclope Organique (Nez Pincé, Congés et Aération)

- **Corps natif `Visiere_Cyclope_A4_12deg_PA12CF` (`f966`)** : **`123.07 cm3`**, **`68.92 g`** (`-4.69 g`, matériau natif **`dbot_pa12cf_fdm`** `0.560 g/cm3`, **2 poches cylindriques internes d'allègement d'oreilles** `Alleger_Oreille_G/D` `f1133`/`f1134`, `R = 21.5 mm`, `|Y| = 68.5..75.0 mm`, export `Visiere_Cyclope_A4_12deg_PA12CF.stl`), encombrement **`132.00 x 160.00 x 56.75 mm`** (`X = -4.90..127.10`, `Z = 104.45..161.20`). Ancienne visière horizontale `f286` masquée (réversible).
- **Façade frontale inclinée `12.0 deg` coplanaire avec l'`OAK-D Pro`** : normale **`[0.978148, 0, -0.207912]`** (coplanarité **`0.000000 deg`**, décalage **`0.0000 mm`** avec la face avant de l'`OAK-D Pro` passant par `(122.30, 0, 135.75)`). **Aucune vitre frontale** devant l'`OAK-D Pro` (incompatibilité avec les capteurs de profondeur IR/stéréo).
- **Pont nasal pincé** dissimulant intégralement la fiche **USB-C coudée** (`f87`, poche inclinée `12.0 deg` découpée avec la fenêtre `97.8 x 30.3 mm`).
- **Finitions** : congés périphériques **`r = 2.0 mm`** sur **toute la boucle de façade inclinée `12.0 deg`** (`f992 ok`) et **`r = 1.5 mm`** sur **les `360 deg` complets des deux pavillons d'oreilles `Ø 56 mm`** (`f993 ok`, `f991` ajusté à `|Y| <= 76.15 mm` ; **`Coque_Arriere_H2_PA12CF` `f659`** dotée de deux bossages creux coaxiaux `R_out = 27.60 mm` en retrait de `0.40 mm` sous le bord externe `R = 28.00 mm`, assurant un **contact affleurant `0.010 mm`** sans jour latéral en vue de dessus et `0.00000 cm3` d'interférence).

![Vue isométrique Tête et Cou V2 avec coque arrière semi-transparente et cheminées TPU bleues](./media/tete_v2_iso.png)

---

## 5. Intégration Capteurs (OAK-D Pro Affleurant et ReSpeaker XVF3800)

### 5.1 Caméra Stéréo OAK-D Pro AF (Affleurante et Rigide)

- Modèle simplifié lié : **`_Bibliotheque_Capteurs/OAK_D_Pro_Simple.physcad`** (`78 KB`, masse pesée datasheet **`91.00 g`**).
- Position certifiée : **`X = 87.40..110.30 mm`**, `Y = -48.50..+48.50 mm`, `Z = 97.50..127.00 mm` (lentilles saillantes de `+0.40 mm` à `X = 110.70 mm`, zéro obstruction optique).
- **Fixation 100 % rigide (`P4.3`)** : vissée par l'arrière sur `Platine_OAKD_VESA_7075` (`2x M4` entraxe `75 mm`, fenêtre ouverte `52 x 17.5 mm` exposant le dissipateur arrière vers le volume interne ventilé). Aucune mousse molle résonante (`8-15 Hz`).

### 5.2 Module Audio ReSpeaker XVF3800 et 4 Cheminées TPU 95A Affleurantes

L'import OCCT des fichiers STEP officiels Seeed (`1-up.stp` et `respeaker_mic_array_xvf3800_1_with-xiao-0820.stp`, capot bas `1-down.stp` écarté) a corrigé une cote critique historique de la documentation (`Ø 70 mm` -> **`Ø 100.0 mm` PCB / `Ø 106.0 x 13.0 mm` capot `1-up`**) :

- **Modèle simplifié lié** : `_Bibliotheque_Capteurs/ReSpeaker_XVF3800_Simple.physcad` (`101 KB`, masse calibrée **`50.00 g`** avec capot `1-up`), implanté en `(X = 14.0, Y = 0.0, Z = 177.5..190.5 mm)`.
- **Emplacement des 4 micros MEMS** : `( +/- 33.0, +/- 33.0 ) mm` relative au centre PCB (rayon **`R = 46.67 mm`**), `3x` fixations `M2` à `(0, +34.0)` et `(+/- 21.35, -24.5)`.
- **Support interne découplé** : `Support_Interne_ReSpeaker_PA12CF` (`f607`, `31.33 cm3`, **`17.55 g`**, contour réel H2 à 24 points, ouverture centrale `Ø 96 mm`) relié à `Traverse_Superieure_7075` par `2x Montant_Couronne_G/D_PA12CF` (`2x 1.31 g = 2.62 g`).
- **Anneau monolithique `Anneau_TPU95A_4Cheminees_Affleurantes`** (`f655`, `15.26 cm3`, **`18.32 g`** @ `1.200 g/cm3`) : `4` cheminées acoustiques évasées **`Ø 13.8 ext. / Ø 10.0 int.`** débouchant **affleurantes à l'air libre** sur le dôme H2 (`Z_max = 210.08 mm`), assurant une captation 360 deg symétrique tout en découplant les vibrations moteurs.
- **Haut-parleur TTS `5 W` (`CQRobot` JST `1.25 mm`) — Déporté dans le torse (`Plastron_Ventral_Torse`)** : **sorti de la tête** (`05_Keepout_HP_5W` `c18` inutilisé) et implanté dans le haut du torse afin de supprimer tout couplage vibratoire vers les `4` micros `ReSpeaker XVF3800` (AEC / Barge-in optimal) et de gagner **`~20–25 g`** supplémentaires sur l'axe Pitch (liaison filaire JST `~25–30 cm` descendant avec l'USB).

---

## 6. Bilan de Masse Consolidé et Comparatif V1 vs V2

Chiffres vérifiés au centième de gramme depuis `AUDIT_METROLOGIQUE_Tete_et_Cou.json` (`Tete_Cou_Master v2`) :

| Sous-ensemble | Masse V2 Auditée (`g`) | Inclusion Mobile Pitch (`g`) | Notes |
| :--- | :---: | :---: | :--- |
| **`Plaque_de_Cou_7075_Ref` (`g919`)** (Alu `7075-T6`, liée) | `85.83 g` | Non | **Déjà comptée dans `Torse_Full_All_Master`** (`f61`, `37°`, chanfrein `2.34 mm`, `4x` fraisures `FHC M5` `Ø 10.0 mm`, `0` trou d'entretoise, exclue du net ajouté) |
| **Tour fixe Yaw `O2` Option 1** (`Carter` + `Hub 52.5 mm` + `2x Entretoises 21 mm` + `2x 6804-2RS`) | `131.41 g` | Non | `35.16 + 41.75 + 10.53 + 7.97 + 36.00 g` (`+~7.20 g` avec `8x CHC M3x10` inox ; `3x Ø 4.05 H7` tétons `RS-05` + Option 1A `FHC M5 x 18` + `2x` goupilles `Ø 3 x 14 mm`) |
| **Actionneur `EL05_Yaw`** (STEP OEM) | `228.46 g` | Non | Orienté `180 deg` |
| **Chape Yaw U `O2` + `2x 6804-2RS` Pitch + `Arbre/Bride Pitch G` + `Hub Pitch D`** | `219.35 g` | Non | `145.06 + 36.00 + 17.03 + 9.56 + 11.70 g` (`4x` dégagements stator `37°`, `Pitch G` en 2 pièces `6x FHC M4`, `Hub D` `4x M4`) |
| **Cou rotatif hyperboloïde C2 + dôme télescopique `Cou_Rotatif_Yaw_PA12CF` (`f1116`)** | `50.61 g` | Non | Solidaire de Yaw (`90.375 cm3` @ `0.560 g/cm3`, collerette C2 continue `Ø 107.6 mm` `Z = -3.35..+2.75 mm`, zéro marche droite, jeux `+1.59 mm` radial / `+1.50 mm` dessus plaque / `+1.33 mm` plastron, lumière câbles arrière libre + dôme occipital `rxz = 79.2, ry = 45.0, Z = 93.5..159.66 mm`, `0` fuite nuque à `+29 deg`, vis **`4x FHC M4`** affleurantes sur plaque) |
| **Actionneur `EL05_Pitch`** (STEP OEM) | `228.46 g` | Non | Axe **`(30, 0, 130)`**, orienté `180 deg` |
| **Structure mobile Pitch Alu `7075-T6`** (12 pièces) | `117.38 g` | **`117.38 g`** | `Platine` `16.01` + `2x Flanc` `35.58` + `Traverse` `11.74` + `2x Eq_OAKD` `5.95` + `2x Eq_Traverse` `8.04` + `2x Entretoise_Patte` `15.49` + `2x Plaque_Fixation_Coque` `24.59` |
| **Support & montants `ReSpeaker` (`PA12-CF`)** | `20.17 g` | **`20.17 g`** | `17.55 + 2x 1.31 g` |
| **Anneau 4 cheminées `TPU 95A`** | `18.32 g` | **`18.32 g`** | Affleurant `Z_max = 235.08 mm` (`+25 mm` `O2`) |
| **Coques H2 2 parties allégées `PA12-CF` (`~2.0–2.3 mm`, `Z = 86 mm`)** | `119.45 g` | **`119.45 g`** | `Avant` `69.84` (`f1131`, `-67.56 g`, butée `+29.5 deg`) + `Arriere` `49.61` (`f659`, bossages oreilles affleurants `0.010 mm`, zéro fuite nuque) |
| **Visière Cyclope `O2` `12.0 deg` allégée `PA12-CF` (`f966`)** | `68.92 g` | **`68.92 g`** | Façade `12.0 deg` + **`2x` poches oreilles `R = 21.5 mm` (`f1133`/`f1134`, `-4.69 g`)** |
| **Capteurs (`OAK-D Pro` + `ReSpeaker 1-up`)** | `141.00 g` | **`141.00 g`** | `91.00 + 50.00 g` (**`HP 5 W` déporté dans le torse** ; hors visserie secondaire M2/M3/M4 ~`25-35 g`) |
| **Visserie & goupilles analytiques modélisées (`76` corps, `steel-4140` / `304`)** | `89.91 g` | **`42.09 g`** | `Visserie_Fixe_Yaw` `c1277` (`16` / `21.57 g`) + `Visserie_Mobile_Yaw` `c1299` (`17` / `26.25 g`) + `Visserie_Mobile_Pitch` `c1334` (`43` / `42.09 g`, incluant `16x FHC M3x8` équerres) |
| **TOTAL `Tete_Cou_Master v2` équipé CAO (`O2 + 12 deg` allégée + `76` vis/goupilles)** | **`1 519.27 g`** | **`527.32 g`** | **`[-25, +29] deg` méca / `[-13, +41] deg` optiques (`Yaw +/- 65 deg`, `0` fuite nuque, `0.00000 cm3`)** |
| **TOTAL NET AJOUTÉ AU ROBOT (hors plaque cou `85.83 g`, visserie incluse)** | **`1 433.44 g`** (`1 343.53 g` hors visserie) | **`527.32 g` (`0.53 kg`)** | **Comparatif V1 : mobile Pitch `~1 030 g -> 527 g` (`-48.8 %` ! Cible `< 550 g` `P2.2` respectée tout équipé)** |

> **Statut objectif `P2.2 (< 550 g)`** : **atteint** à **`527.32 g` réel équipé CAO** (incluant **`42.09 g`** de visserie/goupilles modélisées et les **`4` équerres Alu `7075-T6`**, **`485.23 g`** hors visserie) après amincissement des coques H2 à `~2.0–2.3 mm`, bossages oreilles affleurants `f659`, évidement des pavillons d'oreilles (`f1133`/`f1134`), suppression des `2x Entretoise_Avant` et des oreilles latérales de `f398` (`-2.38 g`), refonte 2 pièces bord à bord `Entretoise/Plaque_Fixation_Coque_G/D_7075`, boulonnage intégral `Equerre_Platine_OAKD` / `Equerre_Traverse` et déport du `HP 5 W` dans le haut du torse.

---

## 7. Nomenclature Locale (BOM V2), Quincaillerie et Solénoïdes

| Catégorie | Désignation | Qté | Spécification / Remarque |
| :--- | :--- | :---: | :--- |
| **Actionneurs** | `RobStride EL05 / RS-05` | `2` | `7.75:1`, `228.46 g/u`, acquis |
| **Roulements** | `6804-2RS` (`20 x 32 x 7 mm`) | `4` | `2x` double palier Yaw (entraxe `14 mm`) + `2x` Pitch |
| **Capteurs** | `Luxonis OAK-D Pro AF` | `1` | `91 g`, montage VESA `75 mm` `2x M4` |
| **Audio** | `Seeed ReSpeaker XVF3800` (`1-up` seul) | `1` | PCB `Ø 100 mm`, capot `Ø 106 x 13 mm`, `50 g`, `3x M2` |
| **Audio (TTS)** | `HP CQRobot 5W 8 Ohm` (JST `1.25 mm`) | `1` | `~20 g`, **déporté dans le haut du torse (`Plastron_Ventral_Torse`)** pour zéro couplage AEC et allègement Pitch |
| **Usinage CNC** | Alu `7075-T6` (`21` pièces incluant plaque cou liée `g919`, `2x` entretoises Yaw `21.00 mm`, `Pitch G` 2 pièces, `Entretoise/Plaque_Fixation_Coque` 2x2 pièces et `4x` équerres `OAKD`/`Traverse`) | `1 lot` | `482.14 g` total (`396.31 g` hors plaque cou `85.83 g`) |
| **Impression 3D** | `PA12-CF` (`Coque Avant / Arriere allégées`, `Visiere 12°`, `Cou_Rotatif_Yaw + Dôme`, `Support`, `2x Montant`) | `7 pcs` (ou `6` en monobloc) | `259.15 g` @ `0.560 g/cm3` (Qidi Plus 4 ; `Cou_Rotatif_Yaw_PA12CF.stl` + `4x CHC M3x12` + `4x` inserts laiton `M3x5.7`) |
| **Impression 3D** | `TPU 95A` (`Anneau_TPU95A_4Cheminees_Affleurantes`) | `1 pc` | `18.32 g` @ `1.200 g/cm3` |
| **Visserie Yaw** | **`CHC M3x10`** (`ISO 4762`, inox `A2-70`) + `1x FHC M5x18` (`12.9`) + `2x` goupilles `ISO 8734 Ø 3x14` (`91585A374`) | `8 + 1 + 2` | Fixation `Carter_Fixe_Yaw_7075` sur stator `EL05_Yaw` (`PCD Ø 41.50 mm`) + Option 1A `Chape_Yaw` -> `Hub_Yaw` (`PCD Ø 14.0 mm`, `Loctite 243`) |
| **Visserie Pitch G (2 pcs)** | **`6x FHC M4x8`** (`ISO 10642`) + `1x CHC M5x10` (`12.9`) + `2x` goupilles `ISO 8734 Ø 3x8` | `6 + 1 + 2` | `Bride_Rotor_Pitch_G_7075` -> rotor `EL05_Pitch` (`PCD Ø 24.0 mm`, affleurantes `Y <= 26.0 mm`) + liaison `Arbre_Pitch_G_7075` (`PCD Ø 11.5 mm`, `Loctite 243`) |
| **Visserie Flancs / Pattes 2 pcs** | **`4x FHC M4x10`** (G) + **`4x FHC M4x8`** (D) + **`4x CHC M3x12`** + **`4x FHC M3x10`** | `4 + 4 + 4 + 4` | `Flanc_Pitch_G/D` -> `Arbre_Pitch_G` / `Hub_Pitch_D` (`PCD Ø 20.0 mm`, fraisurées `90 deg Ø 8.0 mm`) + `Entretoise_Patte_Coque_G/D` (`X = 46.0, Z = 132/140`, lamées `Ø 6.0 x 8.0`) + `Plaque_Fixation_Coque_G/D` (`X = 44.0, Z = 126.5/145.5`, fraisurées `90 deg Ø 6.0 mm`) |
| **Visserie secondaire (est.)** | `M2`, `M3`, `M4` inox / acier `12.9` + inserts laiton `M3` | `1 lot` | `~25-35 g` (à ajouter au devis de masse final après choix des longueurs) |
| **Câble caméra** | Câble `USB-C` **coudé** (sortie basse `OAK-D Pro`) | `1` | Requis pour rester masqué sous le nez pincé de la visière (`f87`) |
| **Parking brake** | `2x LEX-SOLEN-04` (`45 g/u`, `0.39 N`) | `0` | **Écarté / gelé** pour la locomotion (remplacé par contrôle `MIT` + butée `EPDM` basse) |

---

## 8. Traçabilité CAO, Captures Visuelles et Recommandations Atelier

- **Fichier maître PhysCAD** : `~/Documents/PhysCAD/D-Bot/Tete_Cou/Tete_Cou_Master.physcad` (`10.58 MiB`, `v2`, `PhysCAD 0.9.48`).
- **Bibliothèque capteurs** : `~/Documents/PhysCAD/D-Bot/_Bibliotheque_Capteurs/` (`OAK_D_Pro_Simple.physcad`, `ReSpeaker_XVF3800_Simple.physcad`).
- **Archive souveraine FreeCAD `26.3`** : `Exports_CAO_DBot_PhysCAD/02_Tete_et_Cou/DBot_Tete_et_Cou_Souverain.FCStd` (`2.55 Mo`, `28` composants uniques / `29` `App::Link`, `0` lien cassé, écart BBox `0.00 mm`).
- **Sauvegardes vérifiées (`11_snapshot_physcad.py --sub tete`)** :
  - Snapshot `restic` : **`6ae68ed8`** (`data_added = 7.95 MiB`, `29` fichiers).
  - Archive ZIP jalon : **`2026-12-27_2306_tete_v2_physcad-0.9.48.zip`** (`17.31 MiB`, SHA-256 `4025ac6b94cb`).
- **Captures visuelles complètes (`10` PNG)** : `Exports_CAO_DBot_PhysCAD/02_Tete_et_Cou/Visual_Snapshots/Vues_Ensemble/` (`01_vue_face.png` .. `10_vue_interne_profil.png`).
- **Actions ouvertes avant usinage CNC / impression** :
  - Valider et sauvegarder (`Cmd+S`) `Tete_Cou_Master.physcad` (refonte **`O2 + 12 deg` + Option 1 `Carter_Fixe_Yaw_7075`** en mémoire, `TIMELINE_ERRORS: 0 []`, `10/10` liens `ok`), puis relancer `11_snapshot_physcad.py --sub tete` et régénérer `AUDIT_METROLOGIQUE_Tete_et_Cou.json` / `DBot_Tete_et_Cou_Souverain.FCStd`.
  - *(Fait le `2026-12-28`)* : `Plaque_de_Cou_7075` liée en source unique `_Bibliotheque_Interfaces/Plaque_de_Cou_7075_Ref.physcad` (`g919`), `Flanc_Pitch_G/D` alignés à **`12.0 deg`** sur `f398:-x`, et **abandon définitif des `3x` entretoises / `M5`** au profit de la cloche Option 1 `8x CHC M3x10` sur `EL05_Yaw` (`2x 6804-2RS` espacés `28.0 mm`).
