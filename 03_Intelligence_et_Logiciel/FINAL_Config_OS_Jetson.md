---
type: spec
title: Configuration OS Jetson Orin Nano Super & Exploitation
subsystem: Intelligence_et_Logiciel
status: active
superseded_by: ""
updated: 2026-12-06
depends_on:
  - ./FINAL_CONSOLIDE_03_Intelligence_et_Logiciel.md
---

# Logiciel & Configuration OS — Jetson Orin Nano Super

## 📑 Sommaire

- [**0. Installation de Base (JetPack 6, PyTorch CUDA & Accès Distant)**](#0-installation-de-base-jetpack-6-pytorch-cuda--accès-distant)
- [**1. Système d'Exploitation, Sécurité Pip & Sauvegarde**](#1-système-dexploitation-sécurité-pip--sauvegarde)
  - [Protection PyTorch GPU CUDA 12.2 (--no-deps Obligatoire)](#protection-pytorch-gpu-cuda-122---no-deps-obligatoire)
  - [Prérequis Linux & Outils Banc](#prérequis-linux--outils-banc)
  - [Couche Jetson (Embarqué Natif Headless, 25 W Super Mode)](#couche-jetson-embarqué-natif-headless-25-w-super-mode)
  - [Couche Spresense (Watchdog & Capteurs I2C)](#couche-spresense-watchdog--capteurs-i2c)
  - [Maintenance et Sauvegarde Système (dd démonté)](#maintenance-et-sauvegarde-système-dd-démonté)
  - [Activation du Bus CAN sur Banc Atelier (SocketCAN)](#activation-du-bus-can-sur-banc-atelier-socketcan)
  - [Dépannage](#dépannage)
- [**2. Architecture Logicielle & Contrôle Temps Réel (43 DOF)**](#2-architecture-logicielle--contrôle-temps-réel-43-dof)
  - [Pile Python Opérationnelle & Cible ROS 2](#pile-python-opérationnelle--cible-ros-2)
  - [Règles Algorithmiques Clés](#règles-algorithmiques-clés)
- [**3. Outils de Développement**](#3-outils-de-développement)

---

## 0. Installation de Base (JetPack 6, PyTorch CUDA & Accès Distant)

La configuration initiale du cerveau embarqué du D-Bot (**NVIDIA Jetson Orin Nano Super 8 Go**, `Ubuntu 22.04 LTS`, **JetPack 6 `JP6.2.1` / `L4T R36.x`**, **Kernel `5.15`**, démarrage sur **microSD / NVMe M.2**) est documentée dans les annexes suivantes :
- **[40 — Installation JetPack 6 (BalenaEtcher)](../Annexes/jetson/installation/40_Installation_JetPack_6.md)** : flashage de l'image `JP6.2.1` et premier démarrage.
- **[41 — Accès Distant Headless (NoMachine & SSH)](../Annexes/jetson/installation/41_Acces_Distant_NoMachine.md)** : prise de contrôle du bureau Ubuntu à distance depuis le Mac.
- **[42 — Configuration Bus CAN Banc (InnoMaker + RS-05)](../Annexes/jetson/liaison_can/42_Configuration_CAN_InnoMaker_RS05.md)** : câblage et activation `SocketCAN` pour les essais unitaires sur banc.
- **[43 — Configuration PyTorch CUDA JetPack 6](../Annexes/jetson/installation/43_Configuration_PyTorch_CUDA_JetPack6.md)** : installation et préservation de la wheel NVIDIA PyTorch GPU.

---

## 1. Système d'Exploitation, Sécurité Pip & Sauvegarde

### Protection PyTorch GPU CUDA 12.2 (`--no-deps` Obligatoire)
> [!CAUTION]
> **Règle Inviolable JetPack 6** : Sur la Jetson Orin Nano, PyTorch et Torchvision sont compilés spécifiquement pour CUDA `12.2 / 12.6` (ARM64 Tegra). L'exécution d'un simple `pip install <paquet>` sans isolation des dépendances réinstalle une wheel PyPI générique CPU et détruit l'accélération GPU (`Faster-Whisper`, `YOLO-World`, `Kokoro-ONNX`).
> - Toujours installer tout package Python additionnel avec **`--no-deps`** :
>   ```bash
>   pip install <nom_du_paquet> --no-deps
>   ```
> - **Ne jamais** exécuter `pip install torch` ou `pip install torchvision` hors wheel officielle NVIDIA JetPack 6.1/6.2.

### Prérequis Linux & Outils Banc
```bash
sudo apt-get update
sudo apt-get install -y can-utils python3-serial
```

### Couche Jetson (Embarqué Natif Headless, 25 W Super Mode)
* **Mode d'alimentation** : profil `MAXN Super` **`25 W`** (`67 TOPS`, `~31 - 35 W` système avec `OAK-D Pro` et `ReSpeaker XVF-3800`).
* **Exécution V1 sans Docker** : pour maintenir la consommation mémoire sous **`5,5 Go / 8 Go`** (et préserver `~1,5 - 2,0 Go`), la pile embarquée tourne nativement en mode **headless** (`sudo systemctl isolate multi-user.target`, libérant également `~1,5 Go` de RAM et le verrou PulseAudio sur le `ReSpeaker`).
* **Passerelle Cervelet (`2x Teensy 4.1`)** : en configuration embarquée sur robot, la Jetson dialogue en USB CDC binaire (**`COBS + CRC-16` à `100 - 200 Hz`**) à travers **`2x` isolateurs USB `ADuM3160` (`2,5 kV`, `12 Mbps`)** vers `Teensy Lower` (`13` axes) et `Teensy Upper` (`14` axes).

### Couche Spresense (Watchdog & Capteurs I2C)
* **Lien physique retenu** : **USB série** (`/dev/dbot_spresense` via Hub USB) pour la télémétrie (`V_bat`, état contacteur, `8x FSR` sur `2x ADS1115`, `BMI270` `416 Hz`) + **GPIO Jetson `3,3 V` natif (header 40 pins)** vers **`Pin D12`** Spresense (signal carré **`5 Hz`** détecté sur fronts `CHANGE`).
* **Secours UART** : le port `/dev/ttyTHS0` (pins `8/10` du header 40 pins) fonctionne nativement en **`3,3 V`** (translateurs intégrés sur Jetson Orin Nano, compatible avec le cavalier **`JP1 = 3,3 V`** de la Spresense).
* **Watchdog matériel** : en cas de freeze Jetson ou sous-tension `< 39,0 V`, la Spresense déclenche `D2` (`Damping < 1 ms` sur les Teensys) et ouvre le **contacteur DC puissance `48 V` (`D13`)**, tout en maintenant la Jetson alimentée sur le rail `48 V Logique Always-On`.

### Maintenance et Sauvegarde Système (dd démonté)
Avant toute mise à jour majeure de JetPack ou des pilotes, cloner la carte `microSD` / SSD `NVMe` vers le SSD externe `SK Hynix P310` (`2 To`) depuis un lecteur hôte (Linux ou macOS) **après démontage complet des partitions** :

```bash
# 1. Identifier le disque (ex. /dev/sdX sous Linux, /dev/diskN sous macOS)
# 2. Démonter toutes les partitions AVANT lecture brute :
sudo umount /dev/sdX*

# 3. Clonage bit-à-bit sécurisé avec synchronisation disque :
sudo dd if=/dev/sdX of=backup_dbot_<YYYY-MM-DD>.img bs=4M conv=fsync status=progress
sync
```
*(Sous macOS, remplacer `umount` par `diskutil unmountDisk /dev/diskN` et lire `/dev/rdiskN` avec `bs=4m` pour accélérer le transfert.)*

### Activation du Bus CAN sur Banc Atelier (SocketCAN)
Les adaptateurs **InnoMaker USB2CAN-C** et **CANable Pro** (`SocketCAN / gs_usb`, `1 Mbps`) servent sur **banc d'essai unitaire** (configuration IDs moteurs, calibration, OTA, diagnostic `candump`) et ne sont plus embarqués dans la topologie finale du robot :

```bash
sudo ip link set can0 up type can bitrate 1000000
candump can0
```

### Dépannage
* **Erreur `Bus-off` sur banc** : vérifier les résistances de terminaison `120 Ohm` aux deux extrémités, le torsadage `CAN_H / CAN_L` et la continuité `GND`.
* **Adaptateur USB-CAN absent** : vérifier `lsusb` (`1d50:606f`) puis `sudo modprobe gs_usb`.
* **OOM / Saturation RAM** : vérifier `tegrastats` et `free -m`, s'assurer que GDM est arrêté (`multi-user.target`), que `Faster-Whisper` utilise `compute_type="int8"` et que `OLLAMA_KEEP_ALIVE=0` est bien exporté.

---

## 2. Architecture Logicielle & Contrôle Temps Réel (43 DOF)

### Pile Python Opérationnelle & Cible ROS 2
* **Modules Python actifs (`Code/dbot/` & `Code/dbot_next/`)** :
  * `Code/dbot/audio/` (`audio_io_v2.py`, `stt.py`, `tts.py`, `respeaker_sdk.py`) + `Code/dbot_next/audio/tts_kokoro.py` (`Kokoro-ONNX` `ff_siwis`).
  * `Code/dbot/brain/llm_client.py` + `Code/dbot_next/brain/llm_client_streaming.py`.
  * `Code/dbot/vision/` (`oak_camera.py`, `yolo_world.py`, `spatial_fusion.py`, `depth_reflex.py`, `face_tracker.py`).
  * `Code/dbot/behaviors/` (`audio_gaze.py`, `active_gaze.py`, `greet.py`, `idle.py`).
  * `Code/dbot/motors/` (`can_bus.py`, `neck.py`, `arm.py`, `legs.py`, `web_ui.py`) + `Code/dbot/balance/` (`imu.py`, `stabilizer.py`).
* **Évolution temps réel & ROS 2 Humble** : découplage strict entre les boucles rapides sur les `2x Teensy 4.1` (`500 Hz` jambes/taille, `250 Hz` bras, `100 Hz` cou) et les consignes haut niveau sur Jetson (`100 - 200 Hz` via `COBS + CRC-16`, politique RL à `50 Hz`).

### Règles Algorithmiques Clés
* **Beamforming & Regard Immédiat (`Audio Gaze`)** : dès la détection de direction d'arrivée (`DoA`) sur le `ReSpeaker XVF-3800`, `audio_gaze.py` oriente les `2x RS-05` du cou en `< 100 ms` pendant le traitement STT/LLM.
* **Équilibre (`IMU Torse`)** : utiliser exclusivement le `BMI270` fixe du torse (via Spresense) pour l'estimation d'assiette — **jamais** l'IMU de la caméra `OAK-D Pro` située dans la tête mobile.
* **Proprioception (`43 DOF`)** : exploiter les doubles encodeurs `14-bit` et le retour de couple/température natif des `27` RobStride sur CAN + retour tactile `eFlesh MLX90393` des `2` mains (`16` Feetech).

---

## 3. Outils de Développement
* **CAO & Métrologie** : Fusion 360 + FreeCAD (`1.1.3`) + scripts d'audit (`Code/scripts/fusion360/AuditTorse/`).
* **Simulation locale (Poste Mac M1 Max `64 Go`)** : **MuJoCo / MJX** + **Pinocchio** + **LeRobot** (remplace Isaac Gym ; export optionnel vers **NVIDIA Isaac Lab** sur GPU RTX).
* **Conteneurisation (V2 / Dev uniquement)** : Docker réservé au poste de dev ou à une future V2 (`Jetson AGX Orin / Thor`), désactivé en production V1 sur `8 Go`.
