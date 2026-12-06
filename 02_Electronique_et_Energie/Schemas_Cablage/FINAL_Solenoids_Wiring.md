---
type: spec
title: Câblage des Solénoïdes de Blocage Tête (LEX-SOLEN-04)
subsystem: Electronique_et_Energie
status: active
superseded_by: ""
updated: 2026-12-06
depends_on:
  - ../FINAL_CONSOLIDE_02_Electronique_et_Energie.md
  - ../FINAL_Bilan_Tensions.md
  - ../../01_Mecanique_et_Chassis/Tete_et_Cou/STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md
---

# FINAL - Câblage des Solénoïdes (Blocage Tête)

> [!WARNING]
> **Statut : OPTIONNEL / GELÉ (en attente d'étude d'arbitrage et d'essais banc Vague 1 `MIT` + butée `EPDM`).**  
> - **Inventaire stock atelier** : **`2x LEX-SOLEN-04` sont déjà achetés et présents en stock atelier (`✅ Achetés`)**. Caractéristiques réelles Lextronic : `12 V DC`, `0,6 A`, `7,2 W` pièce (`14,4 W` la paire), course `8 mm`, force utile maximale **`40 g` (`0,39 N`)**, masse réelle **`45 g` pièce (`90 g` la paire)**.  
> - **Remise en cause de l'usage initial** : L'étude [STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md](../../01_Mecanique_et_Chassis/Tete_et_Cou/STUDY_Stabilisation_Allege_Tete_et_Benchmark_Unitree_H2.md) (§2) remet fortement en question leur emploi en blocage de tête (jeu radial `0,3-0,5 mm` -> martèlement `50-300 Hz` nocif pour l'`OAK-D Pro`, force `0,39 N` très inférieure aux `4-12 N` de frottement sous cisaillement, pénalité `+90 g` et `14,4 W` continus).  
> - **Décision BOM / Stock Atelier (`06/12/2026`)** : **`6x` modules monocanal `D4184` (`AOD4184 + PC817`, `0 - 40 VDC`, `15 A` cont. / `50 A` pic) sont déjà présents en stock atelier (`✅`, achetés le `15/05/2026`)**. Seul l'achat des `2x 1N4007` dédiés aux solénoïdes reste suspendu avant arbitrage final. Utilités identifiées : **1)** pilotage Low-Side de la **bobine `12 V` du contacteur DC depuis `Spresense D13`** (avec `1x 1N4007` sur la bobine, après test `PC817` à `3,3 V`), **2)** auxiliaires atelier `12 - 24 V` (ventilateurs, LEDs, relais) ou solénoïdes si réaffectés. **Interdiction stricte sur `48 V`** (jamais sur précharge `D10` : `V_DS_max = 40 V`). Les sections ci-dessous restent conservées comme spécification électrique de référence.

Le blocage du tilt de tête prévoyait initialement deux solénoïdes **LEX-SOLEN-04** (`12 V`, `0,6 A` chacun, soit **`1,2 A` / `14,4 W`** au total) en mode **« Power to Unlock »** (alimentés en parallèle pour débloquer ; verrouillés mécaniquement par ressort au repos ou en cas de coupure).

## 📑 Sommaire

- [**1. Composants Requis**](#1-composants-requis)
- [**2. Schéma de Câblage Parallèle**](#2-schéma-de-câblage-parallèle)
- [**3. Sécurité Critique (Roue Libre)**](#3-sécurité-critique-roue-libre)
- [**4. Logique de Contrôle**](#4-logique-de-contrôle)

---

## 1. Composants Requis
* **Module de commande MOSFET** : **`6x` modules monocanal `D4184` (`AOD4184 + PC817`, `0 - 40 VDC`, `15 A` cont. / `50 A` pic, logique `2,5 - 20 V`)** — **✅ Déjà en stock atelier** *(réutilisables aussi sur `12 V` pour la bobine `12 V` du contacteur DC `D13` + `1N4007` après test `3,3 V`, ou auxiliaires `12 - 24 V` ; strictement interdits sur `48 V`)*.
* **Protection Inductive** : `2x` Diodes de roue libre **`1N4007`** (ou diodes Schottky **`SS34`** si pilotage en PWM haute fréquence) — **⏸️ Achat gelé — en attente d'arbitrage**.
* **Solénoïdes** : `2x` **`LEX-SOLEN-04`** (`12 V DC`, `0,6 A`, `45 g` pièce, force utile `40 g` / `0,39 N`) — **✅ En stock atelier** *(usage initial gelé en attente d'arbitrage)*.
* **Alimentation** : **Rail `12 V Logique`** (`Mean Well DDR-120C-12` / `DDR-60L-12`, provision `2,0 A` libérée si abandon confirmé).
* **Commande** : GPIO `3,3 V` de la Jetson Orin Nano (ex. Pin 32).

---

## 2. Schéma de Câblage Parallèle

Les deux solénoïdes sont impérativement raccordés **strictement en parallèle** entre les bornes `OUT+` et `OUT-` du module `D4184` afin que chacun reçoive bien `12,0 V`. Un câblage en série diviserait la tension (`6 V` par bobine) et empêcherait le déverrouillage mécanique.

![Câblage parallèle des solénoïdes LEX-SOLEN-04 sur D4184](./media/cablage_solenoides_parallele_d4184.svg)

---

## 3. Sécurité Critique (Roue Libre)
> [!DANGER]
> **Diode de Roue Libre Obligatoire sur chaque Bobine** : Les solénoïdes sont des charges inductives importantes. À l'ouverture du MOSFET, le pic de surtension inverse peut détruire l'étage `D4184` et perturber le rail `12 V Logique`. Chaque diode `1N4007` (ou `SS34`) doit être soudée **en parallèle inverse** directement aux bornes de son solénoïde, avec l'**anneau gris (cathode) orienté vers `OUT+`**.

---

## 4. Logique de Contrôle
* **Signal `HIGH` (`3,3 V`)** : Libération des freins (`12 V` appliqué aux deux bobines en parallèle, mouvement Tilt autorisé).
* **Signal `LOW` / Coupure alimentation** : Verrouillage mécanique automatique par ressort (sécurité passive en cas de panne ou d'arrêt d'urgence).
* **Synchronisation** : Les deux actionneurs partagent la même sortie `OUT+ / OUT-` pour garantir un déblocage parfaitement simultané.
