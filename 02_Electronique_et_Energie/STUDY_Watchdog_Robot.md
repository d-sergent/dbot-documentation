---
type: study
title: Guide IMU & Watchdog (Sécurité 48 V & Équilibre)
subsystem: Electronique_et_Energie
status: active
superseded_by: ""
updated: 2026-12-06
depends_on:
  - ./FINAL_CONSOLIDE_02_Electronique_et_Energie.md
---

# 11 - Guide IMU & Watchdog (Sécurité 48 V & Équilibre)

Ce guide détaille l'intégration de l'**IMU torse** (SparkFun BMI270) et l'architecture de **Sécurité Active** (Watchdog + Power Manager 48 V + Précharge + Acquisition FSR) pilotée par la **Sony Spresense (`CXD5602PWBEXT1`)**.

> [!NOTE]
> **Mise à jour Décembre 2026** : La Spresense **ne gère plus l'audio** (remplacé par le [ReSpeaker XVF-3800](../04_Perception_et_Sensors/FINAL_Architecture_Audio.md)) et ne coupe plus l'alimentation de la Jetson lors d'un défaut puissance. Ses rôles validés sont :
> - **Watchdog sur front (`D12`)** : surveillance du heartbeat `5 Hz` de la Jetson + réflexe Damping (`D2` `< 1 ms`) + coupure du **contacteur DC puissance `48 V` (`D13`)** en maintenant la Jetson allumée (logs/SSH préservés)
> - **Power Manager 48 V (`A0` + `D10` + `D13`)** : surveillance tension batterie `39,0 - 54,6 V` (pont basse impédance + Zener `4,7 V` + capa `100 nF`) et séquence de précharge (`400 ms`)
> - **IMU BMI270 (`0x68`)** : équilibre bipède (`416 Hz`) et détection de chute matérielle sur bus I2C Qwiic `3,3 V` (`A1..A5` libres en réserve)
> - **Capteurs plantaires** : basculés vers les `2x XIAO ESP32-S3 + 2x TCA9548A` (tibia) avec `8x WowRobo eFlesh` + `40x S-08-03-N` (remplace l'ancien montage `8x FSR 402 + 2x ADS1115`)
> - **Températures moteurs `RS-04`** : remontées nativement via la télémétrie CAN (`0x3006` / Type 2), sans thermistances externes supplémentaires

> [!WARNING]
> **Migration SensiEDGE → BMI270** : La carte SensiEDGE CommonSense initialement prévue **n'est pas disponible au grand public** (réservée aux professionnels). Ce guide utilise la **SparkFun 6DoF IMU Breakout - BMI270 (SEN-22397)** couplée au câble Qwiic **Adafruit 4209**.

## 📑 Sommaire

- [**1. Matériel : IMU Torse & Bus I2C Capteurs**](#1-matériel--imu-torse--bus-i2c-capteurs)
  - [Option Recommandée : SparkFun BMI270 (SEN-22397)](#option-recommandée--sparkfun-bmi270-sen-22397)
  - [Alternative Haute Précision : Sony Spresense Multi-IMU Add-on Board](#alternative-haute-précision--sony-spresense-multi-imu-add-on-board)
  - [SensiEDGE CommonSense (Indisponible)](#sensiedge-commonsense-indisponible)
  - [Montage Mécanique & Bus I2C 3,3 V](#montage-mécanique--bus-i2c-33-v)
- [**2. Architecture Power Manager & Sécurité 48 V**](#2-architecture-power-manager--sécurité-48-v)
  - [Précautions Matérielles Spresense (JP1 = 3,3 V vs Entrée A0 0-5,0 V)](#précautions-matérielles-spresense-jp1--33-v-vs-entrée-a0-0-50-v)
  - [Pont Diviseur Basse Impédance & Table des Tensions](#pont-diviseur-basse-impédance--table-des-tensions)
  - [Chaîne Contacteur DC, E-Stop NC, Précharge & Watchdog](#chaîne-contacteur-dc-e-stop-nc-précharge--watchdog)
- [**3. Code Spresense (C++)**](#3-code-spresense-c)
  - [Firmware Watchdog sur Front, Précharge & Surveillance V_bat](#firmware-watchdog-sur-front-précharge--surveillance-v_bat)
  - [Intégration du Capteur I2C (BMI270) & Déport Pieds eFlesh](#intégration-du-capteur-i2c-bmi270--déport-pieds-eflesh)

---

## 1. Matériel : IMU Torse & Bus I2C Capteurs

### Option Recommandée : SparkFun BMI270 (SEN-22397)
* **Connexion** : Se câble sur le port I2C (`3,3 V`) de la **Spresense Extension Board** via le câble adaptateur **Qwiic vers Pins Mâles (Adafruit 4209)**.
* **Capteur** : **Bosch BMI270** — Accéléromètre + Gyroscope 6 axes (`0x68`).
* **Rôle primaire** : **IMU d'équilibre** du robot (`416 Hz`, transfert vers Teensy/Jetson pour contrôle du centre de masse).
* **Rôle secondaire** : Détection de chute indépendante de Linux pour déclenchement `< 1 ms` du mode amortisseur (*Damping*) via `D2`.
* **Bibliothèque Arduino** : `Arduino_BMI270_BMM150` ou `BMI270-Sensor-API`.

### Alternative Haute Précision : Sony Spresense Multi-IMU Add-on Board
* **Principe** : 16 MEMS IMUs fusionnées pour une précision angulaire élevée.
* **Interface** : SPI (optionnelle si la marche dynamique sur terrain complexe l'exige).

### SensiEDGE CommonSense (Indisponible)
* **Statut** : Non disponible au grand public.
* **Remplacement** : Les capteurs environnementaux ne sont pas requis en V1. La surveillance thermique des actionneurs `RS-04` est assurée directement par les registres internes CAN (`motorTemp` `0x3006` et trame retour Type 2), sans ajout de thermistances externes sur l'ADC Spresense.

### Montage Mécanique & Bus I2C 3,3 V
L'empilement (*Stack*) dans le torse suit l'ordre suivant :
1. **Base** : Spresense Extension Board (`CXD5602PWBEXT1`, cavalier **`JP1` impérativement verrouillé sur `3,3 V`**).
2. **Milieu** : Spresense Main Board (`CXD5602PWBMAIN1`).
3. **Périphérique I2C Qwiic (`3,3 V`, bus dédié Spresense)** :
   * **`0x68`** : SparkFun **BMI270** (`SEN-22397`, IMU torse). *(Les capteurs plantaires sont désormais gérés en USB par `2x XIAO ESP32-S3 + 2x TCA9548A` sur `8x WowRobo eFlesh`, laissant le bus I2C Spresense dédié à l'IMU et `A1..A5` libres.)*

---

## 2. Architecture Power Manager & Sécurité 48 V

La Spresense est alimentée en permanence par le rail **Branche A — `48 V Logique Always-On`** (dérivé **en amont** du contacteur DC et de l'E-Stop via un fusible `10 A` et le convertisseur `Mean Well DDR-30L-5` / `DDR-15L-5`, plage d'entrée `18 - 75 VDC`). Elle supervise le bus puissance et commande la fermeture du **contacteur DC hermétique `100-135 A`** (`TE/Kilovac LEV100A4ANG` ou `TE AMP+ EVC135`) de la **Branche B**.

![Architecture Puissance 48 V et Sécurité Spresense](./media/architecture_puissance_securite_48v.svg)

### Précautions Matérielles Spresense (JP1 = 3,3 V vs Entrée A0 0-5,0 V)
1. **Protection Teensy 4.1 (`JP1 = 3,3 V`)** : Le cavalier `JP1` de la carte d'extension Spresense règle le niveau logique des **GPIO numériques** (`D0/D1` UART, `D2` Interrupt, `D10`, `D12`, `D13`). Il doit **impérativement rester sur `3,3 V`** afin de ne jamais détruire les broches `3,3 V` des deux `Teensy 4.1`.
2. **Plage native des entrées analogiques `A0..A5` (`0 - 5,0 V`)** : Sur la carte d'extension `CXD5602PWBEXT1`, les entrées analogiques `A0..A5` intègrent des ponts résistifs embarqués câblés en dur pour accepter **`0 à 5,0 V`** indépendamment de `JP1` (`analogRead()` mappe `0..5,0 V` sur `0..1023`). Utiliser `3.3` au lieu de `5.0` dans le calcul logiciel introduirait une erreur de `-34 %`.
3. **Impédance d'entrée de `A0..A3` (`R_in ~ 72 kOhm`)** : À cause de ce diviseur interne (ramenant `5,0 V` à `0,7 V` sur le microcontrôleur `CXD5602`), `A0..A3` présentent une résistance d'entrée d'environ **`72 kOhm`** (`~37 kOhm` sur `A4..A5`). L'ancien pont haute impédance `150 kOhm / 10 kOhm` subissait une chute de charge de `-11,6 %` (`R2_eff = 8,78 kOhm`) et faussait la détection de seuil bas.

### Pont Diviseur Basse Impédance & Table des Tensions
Pour garantir une lecture directe sur **`A0`** sans dépendance au bus I2C ni tampon AOP, le pont diviseur retenu utilise des résistances à **1 %** de faible valeur :
* **`R1` (côté `+48 V` source)** : **`15 kOhm`**, précision `1 %`, `0,5 W` film métallique (dissipation à `54,6 V` : `0,175 W`, courant `3,41 mA`).
* **`R2` (côté `GND`)** : **`1,0 kOhm`**, précision `1 %`, `0,25 W`.
* **Protection & Filtrage (en parallèle de `R2` vers `GND`)** : **Diode Zener `4,7 V` (`0,5 W`, ex. `1N5230B` / `BZX55C4V7`)** + **condensateur céramique `100 nF` (`X7R`)**.
* **Compensation exacte de `R_in = 72 kOhm`** :
  * `R2_eff = (1 000 * 72 000) / (1 000 + 72 000) = 986,30 Ohm`
  * `K_eff = (15 000 + 986,30) / 986,30 = 16,2083` (vs `16,00` à vide, écart compensé dans le firmware et ajusté par `V_CAL_FACTOR` au multimètre).

| Tension Bus `V_bat` | Tension théorique `A0` (`K_eff = 16,2083`) | Valeur brute `analogRead(A0)` | État / Action Watchdog |
| :---: | :---: | :---: | :--- |
| **39,0 V** (Seuil critique bas) | `2,406 V` | `~492` | **Coupure puissance** après `5` lectures consécutives |
| **41,0 V** (Hystérésis réarm.) | `2,530 V` | `~518` | Tension minimale requise pour autoriser `wakeupPowerBus()` |
| **46,8 V** (Nominal 48 V) | `2,887 V` | `~591` | Nominal |
| **53,2 V** (Plafond charge) | `3,282 V` | `~672` | Charge max recommandée (`88-90 %` sur `13S`, stratégie sans chopper) |
| **53,8 V** (Garde-fou regen) | `3,319 V` | `~680` | Alerte / bridage dynamique (absorbe freinage sans chopper) |
| **54,6 V** (Pleine charge abs.) | `3,369 V` | `~689` | Max absolu contrat batterie (`< 4,7 V` Zener et `< 5,0 V` ADC) |
| **58,0 V** (Clamp TVS) | `3,578 V` | `~732` | Seuil d'écrêtage `TVS 5KP58A` (`Module_TVS_Condos_Bus48V`) |
| **59,0 V** (Alerte OVP) | `3,640 V` | `~745` | Alerte télémétrie surtension (`RS-04` / `DROK` à `60 V` max) |

### Chaîne Contacteur DC, E-Stop NC, Précharge & Watchdog
* **Boucle matérielle « ET » sur bobine `12 V` du contacteur (`D13`)** : Le bouton coup-de-poing **E-Stop NC** ne coupe jamais le courant moteur `80 A`. Il est câblé en série sur le **`+12 V Logique`** alimentant la bobine du contacteur DC (`TE/Kilovac LEV100A4ANG` ou `TE AMP+ EVC135`), dont le retour passe par un **MOSFET Low-Side** (`IRL540N` ou l'un des **`6x` modules monocanal `D4184` (`AOD4184 + PC817`, `40 V max`) déjà en stock atelier** + **diode de roue libre `1N4007` obligatoire sur la bobine**, après validation sur table de la commutation du `PC817` à `3,3 V`) piloté par **`PIN_CONTACTOR_EN = D13`**. *(⚠️ Attention : ces modules `D4184` plafonnant à `40 VDC` sont strictement interdits sur la précharge `48 V` `D10` ci-dessous, qui exige `>= 100 V`.)*
* **Circuit de précharge (`D10`)** : Résistance **`22 - 47 Ohm / 25 W`** en parallèle du contacteur, commutée pendant **`400 ms`** par un MOSFET/relais `100 V / 5 A` (`PIN_PRECHARGE = D10`) avant la fermeture de `D13`.
* **Heartbeat sur front (`D12`) & grâce de démarrage (`60 s`)** : La Jetson bascule son GPIO à **`5 Hz`** (`2 - 10 Hz`). L'interruption matérielle `CHANGE` sur `D12` réarme `lastHeartbeatEdgeMs`. Une coupure moteur par perte heartbeat ne s'arme qu'après `BOOT_GRACE_MS = 60 000 ms` (ou dès réception du premier front valide).
* **Séquence d'arrêt sécurisée (`emergencyPowerCutoff`)** :
  1. Passage immédiat à `HIGH` de **`PIN_TEENSY_DAMPING` (`D2`)** -> interruption `< 1 ms` sur `Pin 2` des `2x Teensy 4.1` -> mise en mode amortisseur (*Damping*) des `27` moteurs.
  2. Temporisation **`300 ms`** (`DAMPING_DELAY_MS`) pour absorber l'énergie cinétique avant coupure du bus.
  3. Ouverture du contacteur **`D13 = LOW`** (`D10 = LOW`), verrouillage logiciel (*latch*). **La Jetson Orin Nano reste alimentée** pour conserver les logs, le lien SSH et éviter toute corruption SD/NVMe.

---

## 3. Code Spresense (C++)

### Firmware Watchdog sur Front, Précharge & Surveillance V_bat

```cpp
/*
 * D-Bot Power Manager & Watchdog — Sony Spresense (CXD5602PWBEXT1)
 *
 * Configuration matérielle obligatoire :
 *  - Cavalier JP1 Extension Board VERROUILLE sur 3,3 V (protection Teensy 4.1)
 *  - Entrée A0 : plage native 0-5,0 V (R_in ~ 72 kOhm) avec pont R1 = 15 kOhm / R2 = 1 kOhm
 *                + Zener 4,7 V + condensateur 100 nF en parallèle de R2
 *  - Bus I2C Qwiic (3,3 V) : BMI270 (0x68) seul (pieds eFlesh déportés sur 2x ESP32-S3 USB)
 */

#include <Arduino.h>

// --- Brochage Spresense Extension Board (JP1 = 3.3V) ---
const int PIN_TEENSY_DAMPING = 2;   // D2 -> Pin 2 des 2x Teensy 4.1 (HIGH = Damping < 1 ms)
const int PIN_PRECHARGE      = 10;  // D10 -> MOSFET/Relais résistance précharge 22-47 Ohm 25W
const int PIN_WAKEUP         = 11;  // D11 -> Bouton armement / réveil puissance (actif LOW)
const int PIN_HEARTBEAT      = 12;  // D12 <- Signal carré 5 Hz depuis Jetson Orin Nano (3,3 V)
const int PIN_CONTACTOR_EN   = 13;  // D13 -> MOSFET Low-Side bobine contacteur DC (E-Stop en série)
const int PIN_BATTERY        = A0;  // A0  <- Pont diviseur V_bat (echelle native 0 - 5.0 V)

// --- Calibration Pont Diviseur & Impédance A0 ---
const float ADC_VREF         = 5.0f;      // Fixe sur CXD5602PWBEXT1 (indépendant de JP1)
const float ADC_MAX_COUNTS   = 1023.0f;   // Résolution Arduino analogRead() 10 bits
const float R1_OHM           = 15000.0f;  // 15 kOhm, 1 %, 0,5 W
const float R2_OHM           = 1000.0f;   // 1,0 kOhm, 1 %, 0,25 W
const float R_ADC_IN_OHM     = 72000.0f;  // Impédance d'entrée LPADC Spresense A0..A3
const float R2_EFF_OHM       = (R2_OHM * R_ADC_IN_OHM) / (R2_OHM + R_ADC_IN_OHM);
const float DIVIDER_K_EFF    = (R1_OHM + R2_EFF_OHM) / R2_EFF_OHM; // ~16.2083
const float V_CAL_FACTOR     = 1.000f;    // Ajuster après mesure multimètre sur busbar

// --- Seuils de Sécurité Contrat Bus 48 V ---
const float V_PRESENT_MIN    = 10.0f;     // Évite faux déclenchement si USB seul sans 48 V
const float V_CRIT_LOW       = 39.0f;     // Coupure décharge profonde obligatoire
const float V_REARM_MIN      = 41.0f;     // Hystérésis réarmement puissance
const float V_DYN_GUARD_HIGH = 53.8f;     // Alerte / bridage dynamique (batterie <= 53,2 V, sans chopper)
const float V_WARN_HIGH      = 59.0f;     // Alerte avant seuil OVP 60 V (RS-04 / DROK)
const int   LOW_VOLT_CONFIRM = 5;         // Nombre de cycles consécutifs < 39.0 V

// --- Temporisations ---
const unsigned long BOOT_GRACE_MS       = 60000UL; // Grâce boot Linux Jetson (60 s)
const unsigned long WATCHDOG_TIMEOUT_MS = 5000UL;  // Timeout perte front heartbeat
const unsigned long PRECHARGE_MS        = 400UL;   // Précharge condensateurs 27 ESC + bucks
const unsigned long DAMPING_DELAY_MS    = 300UL;   // Délai amortissement avant ouverture contacteur

// --- État Interruption Heartbeat ---
volatile uint32_t lastHeartbeatEdgeMs = 0;
volatile bool     heartbeatSeen       = false;

// --- Variables d'État ---
bool          isPowerBusOn   = false;
bool          isFaultLatched = false;
unsigned long powerOnMs      = 0;
int           lowVoltCount   = 0;

void onHeartbeatEdge() {
  lastHeartbeatEdgeMs = millis();
  heartbeatSeen = true;
}

float readBatteryVoltage() {
  uint32_t sum = 0;
  const int SAMPLES = 16;
  for (int i = 0; i < SAMPLES; ++i) {
    sum += (uint32_t)analogRead(PIN_BATTERY);
    delayMicroseconds(200);
  }
  float rawAvg = (float)sum / (float)SAMPLES;
  float vPin   = (rawAvg * ADC_VREF) / ADC_MAX_COUNTS;
  return vPin * DIVIDER_K_EFF * V_CAL_FACTOR;
}

void emergencyPowerCutoff(const char* reason) {
  // 1. Ordre immédiat d'amortissement aux 2x Teensy 4.1 (< 1 ms)
  digitalWrite(PIN_TEENSY_DAMPING, HIGH);
  delay(DAMPING_DELAY_MS);

  // 2. Ouverture contacteur puissance 48 V (la Jetson reste alimentée sur Branche A)
  digitalWrite(PIN_CONTACTOR_EN, LOW);
  digitalWrite(PIN_PRECHARGE, LOW);

  isPowerBusOn   = false;
  isFaultLatched = true;

  Serial.print("ARRET PUISSANCE [");
  Serial.print(reason);
  Serial.println("] — Damping actif, Contacteur 48V ouvert, Jetson maintenue.");
}

void wakeupPowerBus(float vBat) {
  if (vBat < V_REARM_MIN) {
    Serial.print("Refus allumage : V_bat trop basse (");
    Serial.print(vBat, 2);
    Serial.println(" V < 41.0 V).");
    return;
  }

  Serial.println("Precharge bus 48 V (400 ms)...");
  digitalWrite(PIN_TEENSY_DAMPING, LOW);
  digitalWrite(PIN_CONTACTOR_EN, LOW);
  digitalWrite(PIN_PRECHARGE, HIGH);
  delay(PRECHARGE_MS);

  digitalWrite(PIN_CONTACTOR_EN, HIGH);
  delay(50);
  digitalWrite(PIN_PRECHARGE, LOW);

  noInterrupts();
  lastHeartbeatEdgeMs = millis();
  heartbeatSeen       = false;
  interrupts();

  powerOnMs      = millis();
  isPowerBusOn   = true;
  isFaultLatched = false;
  lowVoltCount   = 0;

  Serial.print("Contacteur 48 V FERME | V_bat = ");
  Serial.print(vBat, 2);
  Serial.println(" V | Grace boot Jetson active (60 s).");
}

void setup() {
  pinMode(PIN_TEENSY_DAMPING, OUTPUT);
  pinMode(PIN_PRECHARGE, OUTPUT);
  pinMode(PIN_CONTACTOR_EN, OUTPUT);
  pinMode(PIN_WAKEUP, INPUT_PULLUP);
  pinMode(PIN_HEARTBEAT, INPUT);

  digitalWrite(PIN_TEENSY_DAMPING, HIGH); // Sécurité au boot
  digitalWrite(PIN_PRECHARGE, LOW);
  digitalWrite(PIN_CONTACTOR_EN, LOW);

  attachInterrupt(digitalPinToInterrupt(PIN_HEARTBEAT), onHeartbeatEdge, CHANGE);

  Serial.begin(115200);
  Serial.println("--- D-Bot Security Sentinel V2 (Edge Watchdog + 48V Contactor) ---");
}

void loop() {
  float vBat = readBatteryVoltage();

  // 1. Surveillance tension batterie (filtrage 5 lectures consécutives)
  if (vBat >= V_PRESENT_MIN) {
    if (vBat < V_CRIT_LOW) {
      lowVoltCount++;
      if (lowVoltCount >= LOW_VOLT_CONFIRM && (isPowerBusOn || !isFaultLatched)) {
        emergencyPowerCutoff("SOUS-TENSION < 39.0 V");
      }
    } else {
      lowVoltCount = 0;
    }

    if (vBat >= V_WARN_HIGH) {
      Serial.print("ALERTE SURTENSION BUS : ");
      Serial.print(vBat, 2);
      Serial.println(" V (Couper charge / verifier marge batterie <= 53,2 V ou Wanptek 42-44 V).");
    } else if (vBat >= V_DYN_GUARD_HIGH) {
      Serial.print("GARDE-FOU HAUTE TENSION (sans chopper) : ");
      Serial.print(vBat, 2);
      Serial.println(" V > 53.8 V — brider dynamique regen.");
    }
  }

  // 2. Réveil / réarmement manuel si bus coupé
  if (!isPowerBusOn && digitalRead(PIN_WAKEUP) == LOW) {
    delay(30); // Anti-rebond simple
    if (digitalRead(PIN_WAKEUP) == LOW) {
      wakeupPowerBus(vBat);
      while (digitalRead(PIN_WAKEUP) == LOW) { delay(10); }
    }
  }

  // 3. Surveillance Watchdog par fronts sur D12 (après fenêtre de grâce boot)
  if (isPowerBusOn) {
    noInterrupts();
    uint32_t lastEdge = lastHeartbeatEdgeMs;
    bool     seen     = heartbeatSeen;
    interrupts();

    unsigned long now = millis();
    if (seen) {
      if (now - lastEdge > WATCHDOG_TIMEOUT_MS) {
        emergencyPowerCutoff("FREEZE JETSON — PERTE FRONT HEARTBEAT");
      }
    } else if (now - powerOnMs > BOOT_GRACE_MS) {
      emergencyPowerCutoff("TIMEOUT BOOT JETSON > 60 S");
    }
  }

  delay(50);
}
```

### Intégration du Capteur I2C (BMI270) & Déport Pieds eFlesh
* **IMU Torse (`BMI270`, adresse `0x68`)** : `Arduino_BMI270_BMM150` ou `BMI270-Sensor-API` sur le bus `Wire` (`3,3 V`).
* **Capteurs plantaires (`8x WowRobo eFlesh`, `40x MLX90393` + `40x S-08-03-N`)** : lus localement dans chaque bas de tibia via **`2x Seeed XIAO ESP32-S3`** + **`2x TCA9548A`** (remontée `CoP` et cisaillement `< 10 ms` en USB CDC vers la Jetson, voir `FINAL_CONSOLIDE_Jambes_et_Pieds.md` §8). Les broches `A1..A5` de la Spresense restent libres *(remplace l'ancien montage `8x FSR 402 + 2x ADS1115`)*.
