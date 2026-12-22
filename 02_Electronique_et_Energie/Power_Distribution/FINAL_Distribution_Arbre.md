---
type: spec
title: Distribution de Puissance 48 V (Arbre Hiérarchique & Sécurité)
subsystem: Electronique_et_Energie
status: active
superseded_by: ""
updated: 2026-12-22
depends_on:
  - ../FINAL_CONSOLIDE_02_Electronique_et_Energie.md
  - ../FINAL_Bilan_Tensions.md
  - ../STUDY_Implantation_Electrique_Globale_et_Arbitrages_Torse_Bassin_Membres.md
  - ./STUDY_Dimensionnement_Batteries_Paniers_et_Mini_Onduleur_Logique.md
---

# FINAL - Distribution de Puissance 48 V (Arbre Hiérarchique)

L'architecture de distribution du D-Bot suit un modèle hiérarchique « en arbre » à **deux branches isolées** afin de minimiser la masse de câblage, isoler les pannes par zone et maintenir le calculateur (`Jetson`) et la supervision (`Spresense`) sous tension lors d'un arrêt d'urgence.

## 📑 Sommaire

- [**1. Topologie de Distribution (Branche A Always-On vs Branche B Puissance)**](#1-topologie-de-distribution-branche-a-always-on-vs-branche-b-puissance)
  - [Découpage des Zones de Puissance](#découpage-des-zones-de-puissance)
- [**2. Spécifications des Câbles (Silicone Souple) & Courants RS-04**](#2-spécifications-des-câbles-silicone-souple--courants-rs-04)
- [**3. Méthodes de Connexion & Routage Arbres Pleins**](#3-méthodes-de-connexion--routage-arbres-pleins)
- [**4. Composants de Distribution, Contacteur DC & Protection Bus Sans Chopper**](#4-composants-de-distribution-contacteur-dc--protection-bus-sans-chopper)

---

## 1. Topologie de Distribution (Branche A Always-On vs Branche B Puissance)

Derrière le connecteur d'entrée principal **`XT90-S`** (anti-étincelle) ou `Anderson SB50`, la distribution se scinde en deux branches distinctes :
1. **Branche A — `48 V Logique Always-On` + Mini-Onduleur Logique (*Warm-Swap* `0 ms`)** : alimentée **en amont** du contacteur DC et de l'E-Stop via un **OU à diodes `MBR20100CT` (`20 A / 100 V`)** couplant le bus principal `12S` et le **Mini-Onduleur Logique Choix A `6S1P Li-Ion 14500` sur-mesure (`62x36x68` en `2x3` / `95x26x68` en `1x6`, `18,6-25,2 V`, fusible `5 A`)**, suivi **en aval du OU** par l'interrupteur général **`APEM 631H 15 A`** (coupure 100 % le soir) et le **fusible `10 A`** (`16-18 AWG`) vers les `3x Mean Well RSD-L` (`18-72 VDC`). La prise `V_bat` (`Spresense A0`) reste **en amont du OU** (verrouille `D13 = LOW` si `V_bat < 35 V`). Recharge auto V1.5 optionnelle : **Buck `CC/CV 15-90 V -> 23,8 V / 0,3 A`** piqué sur **`Branche B` aval contacteur** (+ fusible `1 A` + diode `SS34`). Voir [STUDY_Dimensionnement_Batteries_Paniers_et_Mini_Onduleur_Logique.md](./STUDY_Dimensionnement_Batteries_Paniers_et_Mini_Onduleur_Logique.md).
2. **Branche B — `48 V Puissance Moteurs` (EN AVAL du contacteur DC)** : protégée par un **fusible `MIDI 58V 80 A`**, commutée par le **contacteur DC `100-135 A`** (avec précharge `22-47 Ohm / 25 W`) vers le **busbar central `150 A`**, qui distribue `6` départs fusionnés vers les membres.

![Architecture Puissance & Sécurité 48V](../media/architecture_puissance_securite_48v.svg)

### Découpage des Zones de Puissance

| Branche / Zone | Fusible | AWG Tronc | Connecteur | Répartiteur Local | Charges alimentées |
| :--- | :---: | :---: | :---: | :--- | :--- |
| **Branche A — Logique Always-On** *(amont E-Stop, OU `MBR20100CT`)* | **10 A** *(+ `5 A` ond.)* | `16-18 AWG` | Bornier / `XT30` | Direct `RSD-L` | `RSD-30L-5` (Spresense + Hub USB), `RSD-60L-12` (Logique / `2x Teensy` / Contacteur / `2x Sunon 5015`), `RSD-60L-12` (Jetson) |
| **Branche B — Jambe G** *(aval Contacteur)* | **50 A** *(bassin)* | **`12 AWG`** | `XT60` | **Mini-Busbar `6` bornes (OBLIGATOIRE : haut de cuisse / fémur hybride, hors bassin — vérifier calibre `>= 50 A`)** | `2x RS-04` (`14 AWG`, `0,3-0,5 m`) + `4x RS-03` (`16 AWG` chevilles `0,8 m`, `18 AWG` hanches) |
| **Branche B — Jambe D** *(aval Contacteur)* | **50 A** *(bassin)* | **`12 AWG`** | `XT60` | **Mini-Busbar `6` bornes (OBLIGATOIRE : haut de cuisse / fémur hybride, hors bassin — vérifier calibre `>= 50 A`)** | `2x RS-04` (`14 AWG`, `0,3-0,5 m`) + `4x RS-03` (`16 AWG` chevilles `0,8 m`, `18 AWG` hanches) |
| **Branche B — Bras G** *(aval Contacteur)* | **30 A** | `14 AWG` | `XT60` | `2x WAGO 221-415` | `6` RobStride (`RS-04` en `14 AWG` + `RS-03/02/10P/00` en `18 AWG`) + `DROK 25 A` + `PTC 15 A` (Main G) |
| **Branche B — Bras D** *(aval Contacteur)* | **30 A** | `14 AWG` | `XT60` | `2x WAGO 221-415` | `6` RobStride (`RS-04` en `14 AWG` + `RS-03/02/10P/00` en `18 AWG`) + `DROK 25 A` + `PTC 15 A` (Main D) |
| **Branche B — Taille Waist** *(aval Contacteur)* | **15 A** | `18 AWG` | `XT30` | Direct busbar | `1x RS-06` (`Waist Yaw`, routage déporté corridor ventral) |
| **Branche B — Cou / Tête** *(aval Contacteur)* | **5 A** | `18 AWG` | `XT30` | `WAGO 221-413` | `2x RS-05` (`Pan + Tilt`) |

---

## 2. Spécifications des Câbles (Silicone Souple) & Courants RS-04

Quatre calibres silicone souple assurent une chute de tension `< 0,2 V` sur les troncs (et `~0,31 V` sur les câbles longs de chevilles) :

* **`10 AWG` (`5,26 mm2`) — `1 m` (rouge/noir, à ajouter BOM)** :
  * *Usage (Option 2A retenue)* : Tronc commun **Branche B Torse -> Bassin (`80 A`)** protégé en tête par `MIDI 58V 80 A` (`L ~ 0,45 m`, `0,90 m` A/R, `Delta_V = 0,089 V` à `30 A` / `0,236 V` à `80 A`), éclatant dans le bassin vers les **`2x` porte-fusibles `MIDI (BF1) 58V 50 A` standards** (`Littelfuse 04980900ZXT`, posés sur le plateau `F19` libéré). Voir [STUDY_Implantation_Electrique_Globale_et_Arbitrages_Torse_Bassin_Membres.md](../STUDY_Implantation_Electrique_Globale_et_Arbitrages_Torse_Bassin_Membres.md).
* **`12 AWG` (`3,31 mm2`) — `3 m` (rouge/noir)** :
  * *Usage* : Troncs **Jambes G & D (`50 A`)** (`L = 0,30 m`, `dV = 0,156 V` à `50 A`) reliant le bassin aux **`2x Mini-Busbars` obligatoirement situés en haut des cuisses**.
* **`14 AWG` (`2,08 mm2`) — `5 m` (`✅ Acheté`)** :
  * *Usage* : Troncs **Bras G & D (`30 A`)** (`L = 0,40 m`, `dV = 0,198 V` à `30 A`) et `6x` moteurs **`RS-04`** (Épaules Pitch, Hanches Pitch, Genoux).
* **`16 AWG` (`1,31 mm2`) — `4 m` (rouge/noir)** :
  * *Usage* : Les `4` câbles longs de **chevilles `RS-03`** (`L = 0,80 m`, ramène `dV` de `0,502 V` en `18 AWG` à `~0,31 V` à `15 A` crête) et le départ **Branche A Logique (`10 A`)**.
* **`18 AWG` (`0,82 mm2`) — `15-30 m` (`✅ Acheté`)** :
  * *Usage* : Tous les autres moteurs (`RS-03` hanches/coudes, `RS-02`, `RS-10P`, `RS-00`, `RS-06`, `RS-05`). Métré recalculé sur `27` moteurs complets (`~11,2 m` bruts hors chevilles / `~14,6 m` avec marge 30 %).

> [!NOTE]
> **Clarification Courant `RS-04` (`Manuels/RS04User Manual260713.pdf` p. 11 & 15)** :  
> La valeur **`90 Apk`** spécifiée pour le `RS-04` désigne le **courant de phase moteur**, et non le courant tiré sur le bus DC `48 V`. À couple pic (`120 N.m / 95 rpm`), la puissance électrique bus DC reste d'environ `~1 450 W` soit **`~31 A` DC pendant `<= 3 s`** (et **`~11 A` DC** au nominal `40 N.m`), ce qui valide le connecteur d'origine **`AMASS XT30`** (`XT30APW-M / XT30UW-F`) présent sur les moteurs `RS-04`. Un chaînage série en `XT30` reste néanmoins strictement interdit (topologie étoile depuis les mini-busbars / WAGO).

---

## 3. Méthodes de Connexion & Routage Arbres Pleins

* **INTERDICTION de souder/étamer** les fils insérés dans les `WAGO 221` ou serrés sous les bornes à vis du busbar (cuivre nu souple ou **cosses rondes à sertir** obligatoires).
* **WAGO 221** : utilisation exclusive pour les bras et le cou (`I < 30 A`).
* **Busbar / Mini-busbars** : utilisation de cosses rondes serties à la pince et serrées avec frein-filet léger ou rondelle frein.
* **Règle matérielle RobStride (Arbres pleins — zéro passage axial)** : tous les actionneurs RobStride (`RS-00` à `RS-06`, `RS-10P`) ont un arbre plein et un carter fermé. Tout harnais 48 V et CAN traversant le Waist contourne le `RS-06` par le corridor ventral en U (`45 x 20 mm`) avec boucle de service libre (`150-200 mm`, rayon `>= 10 * D_cable`).

---

## 4. Composants de Distribution, Contacteur DC & Protection Bus Sans Chopper

* **Busbar Central (`✅ Acheté`)** : Double rail laiton étamé `12` bornes M4, certifié `150 A`, avec couvercle isolant.
* **Contacteur DC Puissance `100-135 A`** : **`TE Connectivity / Kilovac LEV100A4ANG`** (`100 A / 900 VDC`), bobine `12 V` pilotée en série par :
  * **Bouton E-Stop coup-de-poing NC (`✅ Acheté`)** : inséré uniquement sur le **`+12 V Logique` de la bobine** (jamais en coupure directe sur le tronc `80 A DC`), associé au module **`D4184_Contacteur_D13`** (+ diode de roue libre `1N4007`). Coupe la Branche B moteurs sans couper la Jetson ni la Spresense.
* **Précharge anti-étincelle** : Connecteur **`XT90-S`** en entrée source + résistance de précharge **`RX24 25W` (`33 - 47 Ohm`)** commutée en parallèle du contacteur par `Spresense D10` (`400 ms`) via **SSR `100 V / 5 A`** (`CPC1709J` / `AQZ205`).
* **Stratégie Anti-Surtension Sans Chopper (`21/12/2026`)** : le `Chopper 57-58 V`, les `2x RX24 100W`, la `Platine_Thermique_RX24_Alu` et l'alimentation `MeanWell LRS-600-48` sont **définitivement supprimés** (`~190-220 EUR` réalloués aux batteries, `-237,8 g` bruts retirés du bassin). La topologie privilégiée **`2x 6S` en série (`= 12S`, `50,4 V` plein)** garantit nativement **`+9,6 V` de marge sous `60 V`**, complétée par : **`Wanptek 42 - 44 V`** (Phases 1-3 atelier), **batterie `<= 53,2 V`** si `13S`/`6S HV` (Phase 4 dynamique, absorbant `500-1500 W` de freinage), **Watchdog `D2` Damping `300 ms` avant `D13`**, **garde-fou logiciel Spresense `A0 > 53,8 V`**, et **`Module_TVS_Condos_Bus48V` (`1x TVS 5KP58A` + `2x 1000 uF / 80 V` Low ESR)** directement sur `Busbar_150A_Neg`. *(Note historique : le `RobStride Discharge Module V1.0` déclenche à `64 +/- 0,5 V`, incompatible avec les `60 V` max des `RS-04`/`DROK`.)*
