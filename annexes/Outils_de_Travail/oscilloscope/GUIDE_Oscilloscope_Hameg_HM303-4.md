---
type: guide
title: Oscilloscope Analogique Hameg HM303-4 — Fiche Atelier & Usage D-Bot
subsystem: Outils_de_Travail
status: active
superseded_by: ""
updated: 2026-12-13
depends_on:
  - ../../../Manuels/HM303-4.pdf
  - ../../../02_Electronique_et_Energie/FINAL_CONSOLIDE_02_Electronique_et_Energie.md
  - ../../../02_Electronique_et_Energie/Bus_de_Donnees/FINAL_CAN_Bus_Topology.md
  - ../../../02_Electronique_et_Energie/STUDY_Watchdog_Robot.md
  - ../../../02_Electronique_et_Energie/FINAL_Bilan_Tensions.md
---

# 🔬 Oscilloscope Analogique Hameg HM303-4 — Fiche Atelier & Usage D-Bot

> **Document source constructeur :** [HM303-4.pdf](../../../Manuels/HM303-4.pdf) *(Service Manual `4S-0303-04E0`, 10 juin 1998 — spécifications complètes p. 4)*.  
> **Verdict atelier :** **Utile et immédiatement exploitable** pour la qualification analogique de D-Bot (intégrité physique CAN/CAN-FD, ondulation des convertisseurs DC-DC, vérification des niveaux `3,3 V` et test de composants), sous réserve de respecter strictement les **règles de masse secteur (`Classe I`)** et de compenser l'absence de mémoire numérique (*non-DSO*) avec vos outils CAN et, si besoin, un petit analyseur logique USB.

---

## 📑 Sommaire

- [**1. Caractéristiques Techniques (Source Constructeur)**](#1-caractéristiques-techniques-source-constructeur)
  - [1.1 Déflexion Verticale et Base de Temps](#11-déflexion-verticale-et-base-de-temps)
  - [1.2 Déclenchement (Trigger) et Fonctions Annexes](#12-déclenchement-trigger-et-fonctions-annexes)
- [**2. Utilité Concrète pour la Suite de D-Bot**](#2-utilité-concrète-pour-la-suite-de-d-bot)
  - [2.1 Bus CAN 2.0B (1 Mbps) et CAN-FD (5 Mbps)](#21-bus-can-20b-1-mbps-et-can-fd-5-mbps)
  - [2.2 Sécurité 48 V, Rails DC-DC et Niveaux Logiques 3,3 V](#22-sécurité-48-v-rails-dc-dc-et-niveaux-logiques-33-v)
  - [2.3 Bus Capteurs I2C, UART Mains et Testeur de Composants](#23-bus-capteurs-i2c-uart-mains-et-testeur-de-composants)
- [**3. Limites Techniques face aux Tests D-Bot**](#3-limites-techniques-face-aux-tests-d-bot)
- [**4. Règles de Sécurité et Bonnes Pratiques sur Banc 48 V**](#4-règles-de-sécurité-et-bonnes-pratiques-sur-banc-48-v)
- [**5. Compléments d'Atelier Recommandés**](#5-compléments-datelier-recommandés)

---

## 1. Caractéristiques Techniques (Source Constructeur)

Le **Hameg HM303-4** est un oscilloscope **analogique à tube CRT** (`6"`, grille interne `8 x 10 cm`) double trace sans mémoire numérique (*non-DSO*), conçu en classe de protection I (`IEC 1010-1`).

### 1.1 Déflexion Verticale et Base de Temps

| Paramètre | Spécification vérifiée ([HM303-4.pdf](../../../Manuels/HM303-4.pdf), p. 4) | Impact pratique sur D-Bot |
|---|---|---|
| **Canaux & Modes** | `2` voies (`CH I`, `CH II`), séparé, alterné / haché (`~0,5 MHz`), **Somme / Différence (`CH I +/- CH II`, deux voies inversables)**, mode `X-Y` | Le mode `CH I - CH II` permet d'observer le signal différentiel `CAN_H - CAN_L` sans court-circuiter les masses |
| **Bande passante** | **`DC à 30 MHz (-3 dB)`** sur les 2 voies (`tr < 12 ns`, dépassement `<= 1 %`) | Largement suffisante pour CAN `1 Mbps`, CAN-FD `5 Mbps` et signaux I2C/UART/PWM |
| **Sensibilité verticale** | `12` pas calibrés **`5 mV/div` à `20 V/div`** (`1-2-5`, `+/- 3 %`), variable jusqu'à `50 V/div` ; expansion `x5` jusqu'à **`1 mV/div`** (`DC - 10 MHz`, `+/- 5 %`) | Permet à la fois de mesurer l'ondulation (`mV`) en couplage `AC` et le rail `48 V` / `58 V` (`20 V/div` en `1x`, ou avec marge en sonde `10x`) |
| **Impédance & Tension max** | `1 MOhm // 20 pF`, couplage `DC - AC - GD`, max **`400 V` (`DC + crête AC`)** | Utiliser des sondes **`10x`** pour réduire la charge capacitive sur les bus rapides |
| **Base de temps horizontale** | `20` pas calibrés **`0,2 s/div` à `0,1 µs/div`** (`+/- 3 %`), variable jusqu'à `0,5 s/div`, **loupe `X-Mag x10` jusqu'à `10 ns/div`** (`+/- 8 %`), holdoff `~10:1` | `10 ns/div` permet d'inspecter les fronts de `200 ns/bit` du CAN-FD `5 Mbps` |
| **Amplificateur X-Y** | `0 - 3 MHz (-3 dB)` via `CH II`, déphasage `< 3 deg` sous `220 kHz` | Utile pour visualiser les courbes de test composants ou phases |

### 1.2 Déclenchement (Trigger) et Fonctions Annexes

* **Déclenchement :** Automatique (`< 20 Hz - 100 MHz`), Normal avec seuil réglable (`DC - 100 MHz`), mode `ALT` (déclenchement alterné des deux voies), sources `CH I`, `CH II`, `Line` (secteur), `External` (`>= 0,3 Vpp`, `30 Hz - 30 MHz`), couplages `AC`, `DC`, `LF (0 - 1,5 kHz)` et séparateur synchro TV actif.
* **Calibrateur intégré :** Sortie carrée (`tr < 4 ns`) commutable `~1 kHz` / `1 MHz`, amplitudes **`0,2 V (+/- 1 %)`** et **`2 V`** — indispensable pour ajuster la compensation capacitive des sondes `10x` avant toute mesure haute fréquence.
* **Testeur de composants (*Component Tester*) :** Générateur analogique intégré (`~6 Vrms` à vide, `~5 mArms` en court-circuit, `~50 Hz`) sur `2` douilles banane `4 mm` (**une des deux bornes est reliée à la terre de sécurité `Safety Earth`**).
* **Alimentation & Masse :** `100 - 240 V AC (+/- 10 %)`, `50/60 Hz`, `~36 W`, poids `~5,6 kg`, dimensions `285 x 125 x 380 mm`.

---

## 2. Utilité Concrète pour la Suite de D-Bot

### 2.1 Bus CAN 2.0B (1 Mbps) et CAN-FD (5 Mbps)

Selon [FINAL_CAN_Bus_Topology.md](../../../02_Electronique_et_Energie/Bus_de_Donnees/FINAL_CAN_Bus_Topology.md), D-Bot exploite `6` bus (`4x CAN 2.0B` + `2x CAN3` compatibles CAN-FD jusqu'à `5 Mbps`), dont le harnais **`CAN3 Lower`** (`~3,2 m` estimés : `Teensy Lower -> Waist RS-06 -> 4x Chevilles RS-03`). En trafic continu (`100 - 500 Hz`), le HM303-4 (`30 MHz`, `10 ns/div` en `x10`) permet de :

* Contrôler à l'œil la **propreté des fronts**, l'absence de réflexions (*ringing*) et de suroscillations dues aux dérivations (*stubs* `< 30 cm`) ou à un oubli de terminaison `120 Ohm`.
* Visualiser le signal différentiel réel **`V_diff = CAN_H - CAN_L`** en mode `CH I - CH II` (sonde 1 sur `CAN_H`, sonde 2 sur `CAN_L`, pinces de masse sur `GND`).
* Confirmer la qualité physique du signal avant toute activation du mode **CAN-FD `5 Mbps`** (`200 ns/bit`) sur `CAN3`.

### 2.2 Sécurité 48 V, Rails DC-DC et Niveaux Logiques 3,3 V

Avant de raccorder les cartes coûteuses décrites dans [FINAL_CONSOLIDE_02_Electronique_et_Energie.md](../../../02_Electronique_et_Energie/FINAL_CONSOLIDE_02_Electronique_et_Energie.md) et [FINAL_Bilan_Tensions.md](../../../02_Electronique_et_Energie/FINAL_Bilan_Tensions.md), le HM303-4 sert directement sur l'établi pour :

* **Contrôler l'ondulation (*ripple*) et le bruit de découpage** en couplage **`AC`** (`2 - 20 mV/div`) des rails `5 V` (`Mean Well RSD-30L-5`), `12 V Logique` & `12 V IA` (`2x RSD-60L-12`) et `12 V Puissance` (`2x DROK 25 A`) *(la `LRS-600-48` a été supprimée le `21/12/2026` ; essais Phases 1-3 sur `Wanptek DPS605U` à `42-44 V`)*.
* **Vérifier le niveau logique `3,3 V` de la Spresense (`JP1 = 3,3 V`)** ([STUDY_Watchdog_Robot.md](../../../02_Electronique_et_Energie/STUDY_Watchdog_Robot.md)) avant tout branchement aux deux `Teensy 4.1` (qui ne tolèrent pas le `5 V`) : amplitude exacte du **heartbeat `5 Hz` (`D12`)**, propreté de `D2` et `UART` (`D0/D1`), absence de pics parasites.
* **Vérifier la commutation répétitive** des modules **`D4184` (`AOD4184 + PC817`)** sous commande `3,3 V` de la Spresense sur le banc d'essai (`12 V` uniquement).

### 2.3 Bus Capteurs I2C, UART Mains et Testeur de Composants

* **Bus I2C `3,3 V`** (`BMI270` `0x68` sur Spresense, et `8x WowRobo eFlesh` + `2x TCA9548A` sur `XIAO ESP32-S3`) : en interrogation continue, permet de vérifier les temps de montée (`SCL`/`SDA`) et d'ajuster les pull-ups si la capacité des câbles `JST-SH 300 mm` arrondit trop les signaux à `400 kHz`.
* **Liaison série TTL `Waveshare 25514 -> 16x Feetech`** : vérification de la propreté des niveaux et des temps de retournement *half-duplex* lors des échanges en boucle.
* **Testeur de composants intégré (`50 Hz`)** : contrôle rapide hors tension des diodes (`1N4007`, Zener `4,7 V` du pont `A0`, Schottky `SS34`) et jonctions MOSFET sur table.

---

## 3. Limites Techniques face aux Tests D-Bot

Le HM303-4 étant **purement analogique sans mémoire numérique**, il ne peut pas figer un événement unique (*Single-Shot*). Les opérations suivantes échappent donc à son usage direct :

1. **Capture de la séquence unique de précharge `400 ms` (`D10` -> `D13`)** : trop brève et non répétitive pour être lue confortablement sans rémanence numérique (à moins de coder une boucle de test répétitive sur banc).
2. **Capture d'un déclenchement unique Watchdog (`D2` `< 1 ms` -> ouverture `D13` à `300 ms`)** lors d'une simulation de panne ponctuelle.
3. **Capture d'un pic transitoire isolé sur le bus `48 V`** (contrôle de l'écrêtage **`TVS 5KP58A`** + **`2x 1000 uF / 80 V`** face au seuil OVP **`60 V`** des `RS-04` et `DROK` ; stratégie sans chopper sous batterie `<= 53,2 V`) lors d'un freinage brusque unique.
4. **Décodage de trames protocolaires** (`CAN`, `I2C`, `UART`) et **détection de micro-erreurs intermittentes** sous torsion du harnais Waist `+/- 95 deg` (rôle assuré par vos `CANable Pro` / `InnoMaker` et `candump` / compteurs `FlexCAN`).

---

## 4. Règles de Sécurité et Bonnes Pratiques sur Banc 48 V

> [!CAUTION]
> **Masse reliée à la terre secteur (`Safety Class I` — IEC 1010-1)**  
> La collerette BNC des entrées `CH I` / `CH II`, les pinces de masse des sondes et l'une des deux douilles du testeur de composants sont **directement reliées à la terre secteur (PE)**.

1. **Zéro mesure flottante en différentiel sur une seule sonde :** Ne connectez la pince de masse de la sonde **que sur le `0 V (GND)` commun de référence**. Il est strictement interdit de placer la pince de masse sur `+48 V`, sur un drain/source *high-side*, ou aux bornes de la résistance de précharge `22 - 47 Ohm` : si l'alimentation (`Wanptek` ou le PC via USB) est reliée à la terre, cela provoquerait un **court-circuit franc vers la terre**. Pour mesurer aux bornes d'un composant flottant, utilisez deux sondes référencées au `GND` et le mode **`CH I - CH II`**.
2. **Sondes impérativement sur `10x` :** Réglez les deux sondes sur `10x` pour limiter la charge capacitive sur les bus `CAN`/`I2C` et garder une marge confortable sur le rail `48 V` (`58 V` crête).
3. **Compensation préalable sur le calibrateur :** Au démarrage sur le banc, branchez chaque sonde en `10x` sur la sortie **`1 kHz / 1 MHz`** en façade et ajustez le trimmer de la sonde pour obtenir un signal carré parfaitement plat (sans dépassement ni arrondi).
4. **Testeur de composants uniquement hors tension :** Débranchez et déchargez impérativement tout circuit (`48 V`, condensateurs `1000 µF`) avant d'utiliser les douilles banane `4 mm` du testeur de composants.

---

## 5. Compléments d'Atelier Recommandés

Votre équipement actuel permet déjà de couvrir la quasi-totalité des essais de mise en route sans achat d'un oscilloscope numérique coûteux :

| Outil | Rôle complémentaire sur D-Bot | Statut |
|---|---|---|
| **Hameg HM303-4** (`30 MHz` analogique) | Intégrité physique CAN/CAN-FD, ripple DC-DC, niveaux `3,3 V`, testeur de composants | **✅ Acquis** |
| **Multimètre numérique** | Tensions DC exactes (`V_CAL_FACTOR` sur `A0`), continuités, mesure `60 Ohm` bus CAN éteint | **✅ Atelier** |
| **`4x CANable Pro` + `InnoMaker USB2CAN-C`** | Décodage trames CAN, compteurs d'erreurs sous torsion `+/- 95 deg`, mesure charge bus | **✅ Achetés** |
| **Analyseur logique USB `8` canaux (`24 MHz`, type `sigrok / PulseView`)** *(Optionnel, `~10 - 20 EUR`)* | Enregistrement chronométrique des événements uniques (`D10` `400 ms`, `D12` `5 Hz`, `D2 < 1 ms`, `D13` `300 ms`) et décodage `I2C` / `UART` | *Optionnel si besoin en phase tests Watchdog* |
