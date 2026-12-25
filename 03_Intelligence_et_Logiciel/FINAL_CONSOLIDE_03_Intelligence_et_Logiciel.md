---
type: spec
title: Spécifications Finales — 03 Intelligence et Logiciel (D-Bot V1.x)
subsystem: Intelligence_et_Logiciel
status: active
superseded_by: ""
cad_source: Torse-123 v54_assainissement
cad_version: v13
updated: 2026-12-25
depends_on:
  - ./FINAL_Config_OS_Jetson.md
  - ./STUDY_LLM_Conversationnel.md
  - ./STUDY_Simulation_Isaac_Gym.md
  - ./STUDY_Configuration_IA_Locale.md
  - ./STUDY_Comparatif_Orin_Thor.md
  - ../02_Electronique_et_Energie/FINAL_CONSOLIDE_02_Electronique_et_Energie.md
---

# 🦾 Spécifications Finales : 03 Intelligence et Logiciel (D-Bot V1.x)

> **Version du document :** V1.4 – 16 décembre 2026  
> **Portée :** Architecture logicielle embarquée (`Jetson Orin Nano Super + 2x Teensy 4.1 + Sony Spresense + 2x XIAO ESP32-S3`), protocole temps réel `COBS + CRC-16`, budget mémoire `8 Go`, et poste d'ingénierie atelier (`MacBook Pro M1 Max 64 Go` : `MuJoCo / MJX`, `LightRAG`, `Ollama MLX`).  
> **Vérité terrain cinématique :** **`43 DOF`** acquis à `100 %` (`27` actionneurs RobStride dont **`Waist Yaw RS-06`** et **`2x RS-10P`** + **`16` servos Feetech** `10x STS3250 + 6x HL-3915`).  
> **Vérité terrain CAO (Torse + Bassin) :** **`Torse-123 v54_assainissement v13`** (`15869.02 g` / `15.87 kg`, `628` instances, `129` références uniques).

---

## 📑 Sommaire

- [**1. Vue d'Ensemble (Embarqué vs Atelier Mac)**](#1-vue-densemble-embarqué-vs-atelier-mac)
- [**2. Spécifications Matérielles & Logicielles Validées**](#2-spécifications-matérielles--logicielles-validées)
  - [2.1 Budget Mémoire Unifiée 8 Go (&lt; 5,5 Go — Prévention OOM)](#21-budget-mémoire-unifiée-8-go--55-go--prévention-oom)
  - [2.2 Protocole Temps Réel Jetson &lt;-&gt; 2x Teensy 4.1 (COBS + CRC-16) &amp; Lien Spresense](#22-protocole-temps-réel-jetson---2x-teensy-41-cobs--crc-16--lien-spresense)
  - [2.3 Stack IA Locale, LightRAG (dbot-rag) &amp; Poste Atelier (MacBook Pro M1 Max 64 Go)](#23-stack-ia-locale-lightrag-dbot-rag--poste-atelier-macbook-pro-m1-max-64-go)
- [**3. Nomenclature (BOM Logicielle & Contrôle)**](#3-nomenclature-bom-logicielle--contrôle)
- [**4. État Réel du Code & de la Simulation (Vérité Terrain sur Disque)**](#4-état-réel-du-code--de-la-simulation-vérité-terrain-sur-disque)
- [**5. Instructions de Déploiement & Exploitation Critiques**](#5-instructions-de-déploiement--exploitation-critiques)
- [**6. Backlog Technique & Questions en Suspens**](#6-backlog-technique--questions-en-suspens)
- [**7. Roadmap & Itérations Futures (Optionnel)**](#7-roadmap--itérations-futures-optionnel)

---

## 1. Vue d'Ensemble (Embarqué vs Atelier Mac)

L'architecture logicielle du D-Bot V1.x sépare strictement les calculs temps réel, la perception embarquée et la simulation/IA lourde d'atelier :

### A. Pile Embarquée sur le Robot (`43 DOF`)
* **Cerveau IA (`NVIDIA Jetson Orin Nano Super`, `8 Go` RAM unifiée)** : Ubuntu `22.04 LTS` headless (`multi-user.target`, zéro Docker en V1 pour préserver `~1,5 - 2,0 Go` de RAM), **JetPack 6 (`L4T R36.x`, Kernel `5.15`)**, stockage **`microSD / NVMe M.2`** (pas d'eMMC 1 To), profil **`25 W` Super Mode (`67 TOPS`)** (`~31 - 35 W` système avec USB).
* **Cervelet Temps Réel (`2x Teensy 4.1 + 2x SK Pang Triple CAN`)** : reliés à la Jetson via Hub USB et **`2x` isolateurs USB `ADuM3160` (`2,5 kV`, `12 Mbps`)** en protocole binaire **`COBS + CRC-16`** (`100 - 200 Hz` Jetson <-> Teensys ; boucles locales CAN à `500 Hz` jambes/taille, `250 Hz` bras, `100 Hz` cou). Les adaptateurs `InnoMaker / CANable Pro` servent uniquement d'outils de debug sur banc.
* **Moelle Épinière & Sécurité (`Sony Spresense Always-On`, `JP1 = 3,3 V`)** : reliée à la Jetson par **USB série** (`/dev/dbot_spresense`) + **GPIO `3,3 V` -> `Pin D12`** (heartbeat `5 Hz` sur front) ; commande le contacteur DC (`D13`), la précharge (`D10`), le réflexe Damping (`D2 -> Pin 2 Teensys` `< 1 ms`), et lit l'IMU `BMI270` (`0x68`) + `2x ADS1115` (`8x FSR 402`).
* **Ganglions Mains (`2x Seeed XIAO ESP32-S3 + 2x Waveshare 25514`)** : bus TTL half-duplex vers `16x` Feetech (`STS3250 / HL-3915`) et acquisition tactile `eFlesh MLX90393`.
* **Perception & Dialogue** : caméra stéréo **`OAK-D Pro FF`** (`USB 3.0`), microphone **`ReSpeaker XVF-3800`** (VAD/AEC/DoA matériel `< 100 ms`), STT `Faster-Whisper small int8` (`beam_size=1`), LLM hybride `Gemini 3.1 Flash Lite` (cloud) / `Ollama Qwen2.5:0.5b` (`OLLAMA_KEEP_ALIVE=0` + routeur déterministe hors-ligne), TTS `Piper-TTS` / **`Kokoro-ONNX` (`ff_siwis`)**.

### B. Poste d'Ingénierie Atelier (`MacBook Pro M1 Max 64 Go`, hors robot)
* **Simulation & Contrôle Sim2Real** : **`MuJoCo / MJX`** (remplace NVIDIA Isaac Gym, déprécié et incompatible ARM64/Metal) avec modèle `43 DOF` (`robot.xml` + `robot.urdf` dérivés de `Torse-123 v54_assainissement v13` via `AUDIT_METROLOGIQUE_Torse_et_Bassin.json`, masse Torse + Bassin `15869.02 g` / `15.87 kg`), dynamique inverse `Pinocchio` (`tau_ff = G(q)`), imitation `LeRobot`, export optionnel vers `NVIDIA Isaac Lab` (RTX/cloud).
* **Base de Connaissance & IA Locale** : pipeline **LightRAG (`dbot-rag`)** sur SSD `/Users/Shared/dbot_rag_local/lightrag_dbot_db` (`Qwen/Qwen3-Embedding-0.6B-Q` `32K` tokens + index lexical `SQLite FTS5` BM25/RRF + `BAAI/bge-reranker-v2-m3-int8` borné à `pool=20`), **Ollama MLX** (`qwen4:35b-a3b-dflash2-nvfp4`, `gemma4:26b`), **Unsloth Studio** (`unsloth/Qwen4-35B-A3B-GGUF`) et repli **1min.ai / Gemini** (détails en §2.3).

![Architecture Logicielle et Temps Réel D-Bot V1](./media/architecture_logicielle_temps_reel_dbot.svg)

---

## 2. Spécifications Matérielles & Logicielles Validées

| Élément | Référence / Modèle | Fonction | Interface | Paramètres clés | Statut réel |
|---|---|---|---|---|---|
| **Cerveau IA** | **NVIDIA Jetson Orin Nano Super** (`8 Go`, `67 TOPS`) | Perception, dialogue, politique RL `50 Hz` | PCIe NVMe / microSD / USB 3.0 | **TDP `25 W` Super Mode**, stockage **microSD / NVMe M.2** | ✅ **Acquise & Active** |
| **OS & Noyau** | Ubuntu `22.04 LTS` + **JetPack 6 (`L4T R36.x`)** | OS embarqué headless (`multi-user.target`) | — | **Kernel `5.15`**, PyTorch CUDA protégé (`--no-deps`) | ✅ **Installé** |
| **Cervelet (27 RobStride)** | **`2x Teensy 4.1`** + **`2x SK Pang Triple CAN`** | Boucles MIT `500 / 250 / 100 Hz` + Damping | USB via **`2x ADuM3160`** (`12 Mbps`) | **`COBS + CRC-16` (`100 - 200 Hz`)**, `6` bus CAN | ⏳ **Code pont à implémenter** |
| **Debug CAN (Banc)** | `InnoMaker USB2CAN-C` + `4x CANable Pro` | Config ID, OTA, `candump` sur banc | `SocketCAN / gs_usb` (`can0`) | `1 Mbps` — **outils banc uniquement (hors robot)** | ✅ **Acquis & Opérationnels** |
| **Moelle Épinière** | **Sony Spresense** (`CXD5602PWBEXT1`, **`JP1 = 3,3 V`**) | Watchdog front `5 Hz`, `V_bat`, Damping `< 1 ms` | **USB série** + **GPIO `D12` (`3,3 V`)** | `D2 -> Pin 2` Teensys ; `UART /dev/ttyTHS0` (`3,3 V`) secours | ✅ **Acquise** (FW V2 à flasher) |
| **IMU & Pieds (I2C)** | `SparkFun BMI270` (`0x68`) + `2x ADS1115` (`0x48/0x49`) | Équilibre `416 Hz` + `8x FSR 402` (`4/pied`) | I2C Qwiic `3,3 V` (Spresense) | Températures `RS-04` lues via CAN (`0x3006`) | ✅ `BMI270` acquise / ⏳ `ADS1115` |
| **Mains (16 Feetech)** | `2x Seeed XIAO ESP32-S3` + `2x Waveshare 25514` | Commande TTL `16x` Feetech + tactile `eFlesh` | USB via Hub -> TTL Half-Duplex | `10x STS3250 + 6x HL-3915` + `MLX90393` | ✅ `ESP32-S3` acquis / ⏳ `25514` |
| **Caméra Vision** | **Luxonis OAK-D Pro FF** | Vision stéréo, profondeur, YOLO-World | USB `3.0` direct Jetson | `1280x800`, `30 fps`, VPU Myriad X embarqué | ✅ **Acquise & Testée** |
| **Audio** | **Seeed ReSpeaker XVF-3800** + HP `5 W` | Capture voix, DoA `360 deg`, VAD/AEC HW | USB `2.0` (`PulseAudio` headless) | `16 kHz`, orientation `audio_gaze.py` `< 100 ms` | ✅ **Acquis & Testé** |
| **STT** | **Faster-Whisper `small` (`int8`, CUDA)** | Transcription voix -> texte | GPU CUDA Jetson | `beam_size=1`, `~0,6 - 0,8 Go` VRAM, `~0,5 - 0,7 s` | ✅ Intégré (`int8` à généraliser) |
| **TTS** | **Piper-TTS** / **Kokoro-ONNX** (`ff_siwis`) | Synthèse vocale neuronale française | GPU ONNX / CPU | `< 150 ms`, `~0,2 - 0,3 Go` RAM | ✅ Opérationnel (`dbot` & `dbot_next`) |
| **LLM Hybride** | `Gemini 3.1 Flash Lite` (cloud) / `Ollama Qwen2.5:0.5b` | Dialogue, `Function Calling` + repli offline | HTTPS streaming / Socket local | **`OLLAMA_KEEP_ALIVE=0`** + routeur déterministe | ✅ Intégré (`routeur` à tester) |
| **Backup Système** | **SSD externe SK Hynix P310 (`2 To`)** | Clonage intégral microSD / NVMe | USB `3.0` | `umount` + `dd bs=4M conv=fsync` | ✅ **En place** |

### 2.1 Budget Mémoire Unifiée 8 Go (< 5,5 Go — Prévention OOM)

Sur la Jetson Orin Nano Super, les `8,0 Go` LPDDR5 sont partagés entre CPU et GPU (`~7,4 à 7,6 Go` réellement exploitables après réservation noyau/framebuffer). L'ancien empilement documenté (`Docker 2 Go + Whisper fp16 2 Go + Ollama permanent 1,5 Go + Vision 2 Go`) atteignait `7,8 - 9,5 Go` et provoquait un crash `OOM Killer`.

**Arbitrage V1 retenu (`< 5,5 Go` strict en pic) :**
1. **Exécution native headless (zéro Docker en production V1)** + arrêt GDM (`systemctl isolate multi-user.target`) : économie totale de `~3,0 à 3,5 Go` de RAM.
2. **Quantisation STT `int8` (`compute_type="int8"`, `beam_size=1`)** sur `Faster-Whisper small` (réduit la VRAM de `2,0 Go` à `~0,6 - 0,8 Go` et divise par `~2` la latence).
3. **`OLLAMA_KEEP_ALIVE=0`** : `Qwen2.5:0.5b` n'est chargé qu'en cas de coupure réseau `> 2 s` et libéré immédiatement dès le retour du cloud.

| Composant actif simultanément | Mode Nominal (Cloud Gemini) | Mode Secours Hors-Ligne (Ollama) | Mesure de maîtrise RAM/VRAM |
| :--- | :---: | :---: | :--- |
| **OS Ubuntu `22.04` headless** (Kernel `5.15`) | `0,8 Go` | `0,8 Go` | GDM désactivé (`multi-user.target`), zéro Docker |
| **STT `Faster-Whisper small int8`** (`beam_size=1`) | `0,7 Go` | `0,7 Go` | Passage `fp16 -> int8` dans `Code/dbot/audio/stt.py` |
| **TTS (`Kokoro-ONNX` / `Piper-TTS`)** | `0,3 Go` | `0,3 Go` | Modèle ONNX léger (`~0,2 - 0,3 Go`) |
| **Vision (`OAK-D Pro` + `YOLO-World` / `depth`)** | `1,5 Go` | `1,3 Go` | Inférence VPU OAK-D déportée + budget CUDA borné |
| **Contrôle Python (`dbot` + `teensy_bridge` / ROS 2)** | `0,5 Go` | `0,5 Go` | Processus natifs légers |
| **LLM Fallback (`Ollama Qwen2.5:0.5b`)** | `0,0 Go` | `1,2 - 1,5 Go` | **`OLLAMA_KEEP_ALIVE=0`** (déchargement immédiat) |
| **TOTAL SIMULTANÉ** | **`~3,8 Go`** | **`~4,8 - 5,1 Go`** | **Marge garantie `>= 2,3 Go` sous `7,5 Go` utiles (`< 5,5 Go`)** |

*(Action de validation atelier restante : mesurer le profil réel sous charge simultanée via `tegrastats` + `free -m` sur la Jetson physique.)*

### 2.2 Protocole Temps Réel Jetson <-> 2x Teensy 4.1 (COBS + CRC-16) & Lien Spresense

#### A. Passerelle `Jetson <-> 2x Teensy 4.1` (`COBS + CRC-16` sur USB CDC)
* **Couche physique** : USB CDC `12 Mbps` Full Speed à travers les **`2x` isolateurs galvaniques `ADuM3160` (`2,5 kV`)**, avec règles `udev` fixes (`/dev/dbot_teensy_lower`, `/dev/dbot_teensy_upper`).
* **Cadrage & intégrité** : chaque paquet binaire est encodé en **COBS** (*Consistent Overhead Byte Stuffing*, délimiteur `0x00` unique, resynchronisation instantanée sans perte d'alignement) et protégé par **`CRC-16/CCITT-FALSE`** (polynôme `0x1021`, init `0xFFFF`, little-endian).
* **Cadences découplées** :
  * **Jetson -> Teensys** : **`100 - 200 Hz`** (piloté par la politique RL `50 Hz` avec interpolation linéaire/cubique côté Teensy).
  * **Teensy Lower -> `3` bus CAN (`13` axes)** : **`500 Hz`** (`CAN1` `4x` hanche/genou G, `CAN2` `4x` hanche/genou D, `CAN3` `4x` cheville + `Waist Yaw RS-06`).
  * **Teensy Upper -> `3` bus CAN (`14` axes)** : **`250 Hz`** (`CAN1` `6x` bras G, `CAN2` `6x` bras D) et **`100 Hz`** (`CAN3` `2x RS-05` cou).
* **Format de trame binaire compacte (avant encodage COBS)** :
  * **En-tête (`6` octets)** : `magic` (`uint8 = 0xDB`), `version` (`uint8 = 0x01`), `msg_type` (`uint8` : `0x01` Cmd MIT, `0x02` State Feedback, `0x03` System Mode/Fault, `0x04` Ping/Sync), `seq` (`uint16`), `n_joints` (`uint8`, `<= 14`).
  * **Charge utile par axe (`12` octets x `n_joints`)** : `motor_id` (`uint8`), `flags` (`uint8` : enable / reset / damping / fault), `q` (`int16`, `-4*pi..+4*pi rad`), `dq` (`int16`, `-15..+15 rad/s`), `kp` (`uint16`, `0..5000`), `kd` (`uint16`, `0..100`), `tau` (`int16`, `-120..+120 N.m`). *(En retour `0x02`, `kp/kd` sont remplacés par `temp_motor_x10` `int16` et `vbus_mv` `uint16`.)*
  * **Pied de trame (`2` octets)** : `crc16` (`uint16`).
  * **Bande passante consommée** : pour `14` axes, taille max = `6 + 14*12 + 2 = 176` octets (~`180` octets après COBS). À `200 Hz` bidirectionnel (`TX + RX`), le débit utile est de `180 * 8 * 2 * 200 = 576 kbps` (`< 5 %` des `12 Mbps` offerts par l'`ADuM3160`).
* **Sécurités temps réel côté Teensy** :
  * Timeout USB `> 50 ms` sans paquet Jetson valide -> passage autonome de tous les axes du Teensy en **mode amortisseur (`Damping`)**.
  * Interruption matérielle **`Pin 2`** (`<- Spresense D2`) -> passage en `Damping` en **`< 1 ms`**, indépendamment de Linux et de l'USB.

#### B. Lien Physique Tranché `Spresense <-> Jetson`
* **Canal de télémétrie & diagnostic** : **USB Série via Hub** (`/dev/dbot_spresense`, `115200 bps` ou `921600 bps`) — transporte `V_bat`, état contacteur, `8x` valeurs `FSR`, `BMI270` et logs de défaut, sans dépendre du bus UART matériel pour la mise au point.
* **Canal Watchdog matériel dédié** : **GPIO header 40 pins Jetson (`3,3 V` natif) -> `Pin D12` Spresense** en signal carré **`5 Hz`** (`2 - 10 Hz`) détecté sur fronts (`CHANGE`). *(Correction critique : le header 40 pins de la Jetson Orin Nano fonctionne nativement en **`3,3 V`** grâce à ses translateurs de niveau intégrés, et non en `1,8 V` ; il est directement compatible avec la Spresense configurée sur `JP1 = 3,3 V`. L'UART `/dev/ttyTHS0` pins `8/10` reste disponible en secours à `3,3 V`.)*

### 2.3 Stack IA Locale, LightRAG (dbot-rag) & Poste Atelier (MacBook Pro M1 Max 64 Go)

L'infrastructure d'ingénierie locale sur **MacBook Pro M1 Max (`64 Go` RAM unifiée)** remplace l'ancien socle `LM Studio / DeepSeek-R1 / Khoj / Qdrant` par un pipeline unifié sans swap SSD (consolidé depuis [STUDY_Configuration_IA_Locale.md](./STUDY_Configuration_IA_Locale.md) et [00_GUIDE_IA_Locale_M1Max_64Go.md](../Annexes/Outils_de_Travail/IA_sur_Mac_M1_Pro_Max_64Go/00_GUIDE_IA_Locale_M1Max_64Go.md)) :

* **Hiérarchie documentaire & exclusions (`EXCLUDE_DIRS`)** : `00_Architecture_Centrale/` (synthèses transversales), `01_` à `04_` (`FINAL_` / `DOSSIER_TECHNIQUE_` = vérité Niveau 1 ; `STUDY_` / `AUDIT_` = études et audits Niveau 2). Les dossiers `Archives/` et `00_Archives_Recherche/` sont exclus automatiquement de l'indexation.
* **Pipeline LightRAG (`Code/rag/rag_runtime.py`)** :
  * **Base active (SSD local rapide)** : `/Users/Shared/dbot_rag_local/lightrag_dbot_db` (le chemin `/Users/Shared/Mon Google Drive Physique/lightrag_dbot_db` sert uniquement de miroir de sauvegarde).
  * **Embeddings, Lexical BM25 & Reranking locaux** : `Qwen/Qwen3-Embedding-0.6B-Q` (`32K` tokens, `1024d`, asymétrique `Instruct:`, repli `intfloat/multilingual-e5-large`, FastEmbed ONNX local dans `Code/rag/models_cache/`), index lexical exact **`SQLite FTS5` (`BM25` + fusion `RRF`)** synchronisé sur `kv_store_text_chunks.json`, et cross-encoder **`BAAI/bge-reranker-v2-m3-int8`** (`8192` tokens, `pool=20`, repli `BAAI/bge-reranker-base`).
  * **Indexation** : [index_docs.py](../Code/rag/index_docs.py) (`--provider auto`, exécution réservée à l'automation nocturne `Nightly RAG Reindex` à `00:00 Europe/Paris` ou aux outils agent `rag_prepare_agent_index` / `rag_commit_agent_index`).
  * **Serveur MCP (`dbot-rag`)** : [mcp_lightrag_server.py](../Code/rag/mcp_lightrag_server.py) configuré dans [kilo.jsonc](../.kilo/kilo.jsonc) avec modes `antigravity` (zéro LLM local, `0 Go` RAM supplémentaire), `auto` et `internal`.
* **Stratégie des modèles & moteurs actifs** :

| Moteur / Passerelle | Endpoint / Configuration | Modèles actifs | Rôle atelier & contraintes RAM |
|---|---|---|---|
| **Ollama MLX** | `http://127.0.0.1:11434` | `qwen4:35b-a3b-dflash2-nvfp4` (`25 Go`) | Indexation LightRAG (`DEFAULT_OLLAMA_INDEX_MODEL`) & code lourd |
| **Ollama MLX** | `http://127.0.0.1:11434` | `gemma4:26b` (`16 Go`) | QA, synthèse rapide (`DEFAULT_OLLAMA_QA_MODEL`), commits & agent `fast` Kilo |
| **Unsloth Studio** | `http://127.0.0.1:8888/v1` | `unsloth/Qwen4-35B-A3B-GGUF` | Agents, QA & audit **Vision CAO** *(NO-GO en indexation LightRAG GGUF)* |
| **Passerelle Cloud** | `1min.ai` / Cascade Gemini | `mistral-small-2603` / `Gemini` | Synthèses et arbitrages cloud *(anciens modèles `qwen3.8:27b-*`, `qwen3.5:9b-*`, `flint-1.1:40b-a2b-nvfp4` retirés le `2026-12-12`)* |

* **Workflow d'exécution & hygiène atelier** :
  * **Interrogation zéro RAM LLM (`llm_mode="antigravity"` / `--search-only`)** : extraction directe des cotes, références McMaster-Carr et calculs RDM via `rag_search`, `rag_get_context` et `rag_analyze_impact` sans charger de modèle de `18 - 27 Go`.
  * **Audit Vision CAO & MCP Atelier** : recoupement visuel sur [Visual_Snapshots](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Exports_CAO_DBot/01_Torse_et_Bassin/Visual_Snapshots), couplé aux serveurs MCP `dbot-rag`, `fusion` (`:27182`) et `freecad` (`neka-nat/freecad-mcp` sur `/Applications/FreeCAD.app` `1.1.3`).
  * **Sécurité DevSecOps** : validation systématique de `Code/` via `Code/security/audit_dbot_security.py` (Bandit SAST + scan secrets + fraîcheur CVE hebdomadaire).

---

## 3. Nomenclature (BOM Logicielle & Contrôle)

| # | Référence | Désignation | Fournisseur | Statut / Qté | Remarques |
|---|---|---|---|---|---|
| 1 | **JETSON-ORIN-NANO-SUPER-8G** | Jetson Orin Nano Super `8 Go` (`67 TOPS`, `25 W`) | NVIDIA | ✅ **Acquise (1x)** | Ubuntu `22.04`, JetPack `6` (`Kernel 5.15`), microSD/NVMe |
| 2 | **TEENSY-4.1 + SK-PANG-TRIPLE-CAN** | Cervelet temps réel `2x Teensy 4.1 + 2x Shields CAN` | PJRC / SK Pang | ⏳ **À commander (2+2)** | `1x Lower` (`13` axes) + `1x Upper` (`14` axes) |
| 3 | **ADUM3160-USB-ISOLATOR** | Isolateurs USB galvaniques `2,5 kV` (`12 Mbps`) | Mouser / Amazon | ⏳ **À commander (2x)** | `1` devant chaque `Teensy 4.1` |
| 4 | **INNOMAKER-USB2CAN-C / CANABLE-PRO** | Adaptateurs USB-CAN isolés (`1d50:606f`) | InnoMaker / OpenLightLabs | ✅ **Acquis (1+4)** | **Outils de debug banc / OTA uniquement (hors robot)** |
| 5 | **SPRESENSE-DEV-KIT** | Sony Spresense Main + Ext (`CXD5602PWBEXT1`) | Sony | ✅ **Acquise (1x)** | `JP1 = 3,3 V`, USB série + `D12` watchdog |
| 6 | **BMI270-SEN-22397 + 2x ADS1115** | IMU `6-DOF` torse (`0x68`) + `2x` ADC I2C `16-bit` | SparkFun / Adafruit | ✅ `BMI270` / ⏳ `ADS1115` | Bus I2C Qwiic `3,3 V` (`8x FSR 402` sur `0x48/0x49`) |
| 7 | **XIAO-ESP32-S3 + WAVESHARE-25514** | Micro-hubs mains `eFlesh` + adaptateurs TTL Feetech | Seeed / Waveshare | ✅ `ESP32-S3` / ⏳ `25514` | Remplace définitivement `U2D2 / Dynamixel` |
| 8 | **OAK-D-PRO-FF** | Caméra stéréo + profondeur + VPU | Luxonis | ✅ **Acquise (1x)** | USB `3.0` direct Jetson |
| 9 | **RESPEAKER-XVF-3800** | Microphone array `4-mic` + HP `5 W` | Seeed Studio | ✅ **Acquis (1x)** | USB `2.0`, DoA/VAD/AEC matériel |
| 10 | **HYNIX-P310-SSD-2TB** | SSD externe pour sauvegarde clone `dd` | SK Hynix | ✅ **Acquis (1x)** | USB `3.0` |
| 11 | **CONTACTEUR-DC-LEV100A4ANG** | Contacteur puissance `100 A` + précharge (`RX24 25W` + SSR) + `TVS 5KP58A / 2x 1000 uF` *(sans chopper)* | TE Connectivity / Mouser | ⏳ **À commander (1)** | Piloté par `E-Stop` + `D13` (`D4184_Contacteur_D13`) ; chopper & `LRS-600-48` supprimés (`21/12/2026`) |
| 12 | **PILE-IA-EMBARQUEE** | `Faster-Whisper int8` + `Kokoro/Piper` + `Gemini` / `Ollama` | Open-source / Google | ✅ **En code** | Budget RAM `< 5,5 Go` sur `8 Go` |

*(Les anciens éléments erronés `1 TB eMMC`, `Kernel 5.10`, `INNOMAKER-RS05`, `RESPONSER-XVF-3800`, `Ouster L2` et `RS-07` ont été purgés.)*

---

## 4. État Réel du Code & de la Simulation (Vérité Terrain sur Disque)

> [!IMPORTANT]
> **Rectification audit (`06/12/2026`)** : Les `7` chemins précédemment déclarés `✔︎` (`robot.urdf.xacro`, `sim/isaac_gym/robot_gym.py`, `launch/robot_launch.py`, `launch/vision_launch.py`, `docker/Dockerfile`, `tests/test_can_interface.py`, `tests/test_micro_ros.py`) n'existaient pas sur disque et ont été retirés. Le tableau ci-dessous recense uniquement le **code réel vérifié** dans `Code/` et les livrables restant à créer.

| Sous-système | Statut réel | Chemins vérifiés sur disque | Commentaire / Suite |
|---|---|---|---|
| **Configuration centrale** | ✅ Opérationnel | `Code/dbot/config.py` | Constantes `RS-05` cou, limites logicielles, OAK-D, ReSpeaker, BMI270 (à étendre aux `27` IDs) |
| **Pipeline Audio & Streaming** | ✅ Opérationnel | `Code/dbot/audio/` (`audio_io_v2.py`, `stt.py`, `tts.py`, `respeaker_sdk.py`) + `Code/dbot_next/audio/` (`tts_kokoro.py`, `stt_streaming.py`) | Passer `stt.py` sur `int8` + `beam_size=1` ; déployer `Kokoro-ONNX` (`ff_siwis`) |
| **Cerveau IA & Streaming** | ✅ Opérationnel | `Code/dbot/brain/llm_client.py` + `Code/dbot_next/brain/` (`llm_client_streaming.py`, `async_conversation.py`) | Hybride `Gemini 3.1 Flash Lite` / `Ollama` ; ajouter routeur offline + tests auto |
| **Vision & Comportements** | ✅ Opérationnel | `Code/dbot/vision/` (`oak_camera.py`, `yolo_world.py`, `spatial_fusion.py`, `depth_reflex.py`, `face_tracker.py`) + `Code/dbot/behaviors/` (`audio_gaze.py`, `active_gaze.py`, `greet.py`, `idle.py`) | Suivi visuel & regard vers locuteur (`DoA`) actifs |
| **Pilotes Moteurs & Équilibre (V1 banc)** | ✅ Opérationnel (banc) | `Code/dbot/motors/` (`can_bus.py`, `neck.py`, `arm.py`, `legs.py`, `web_ui.py`) + `Code/dbot/balance/` (`imu.py`, `stabilizer.py`) | Interface `SocketCAN` actuelle ; étendre `web_ui.py` aux `27` moteurs |
| **Scripts & Tests existants** | ✅ Opérationnel | `Code/scripts/{audio,behaviors,motors,system}/` + `Code/tests/motors/test_neck_limits.py` | Scripts `start_autonomous.sh`, `ota_update.py`, tests limites cou |
| **Outils IA & Sécurité (Atelier Mac)** | ✅ Opérationnel | `Code/rag/` (`ask_rag.py`, `rag_runtime.py`, `mcp_lightrag_server.py`) + `Code/security/audit_dbot_security.py` | LightRAG SSD, audit SAST Bandit + secrets + CVE |
| **Passerelle `Jetson <-> Teensy` (`COBS+CRC16`)** | ⏳ **À créer** | `Code/dbot/motors/teensy_bridge.py` + firmware `Teensy 4.1` (`FlexCAN_T4`) | Spécification figée en §2.2 ; implémentation & qualification MIT ouvertes |
| **Modèle `MuJoCo / MJX` & `URDF 43 DOF`** | ⏳ **À créer** | `robot.xml` (MuJoCo) + `robot.urdf` (`Pinocchio` / `LeRobot`) | Générer depuis inerties réelles `Torse-123 v54_assainissement v13` (`15.87 kg`, remplace Isaac Gym) |
| **Tests `Function Calling` offline & `ROS 2`** | ⏳ **À créer** | Tests bascule réseau + nœuds ROS 2 production | Validation coupure Wi-Fi `> 2 s` et intégration finale |

---

## 5. Instructions de Déploiement & Exploitation Critiques

| Étape | Action | Risques / Points de vigilance |
|---|---|---|
| **1. Installation JetPack 6** | Flasher l'image `JP6.2.1` (`Kernel 5.15`) sur microSD / NVMe (voir [40_Installation_JetPack_6.md](../Annexes/jetson/installation/40_Installation_JetPack_6.md)) | Vérifier le checksum ; ne pas brancher de périphériques USB au premier boot. |
| **2. Protection PyTorch GPU CUDA** | Installer tout package Python additionnel sur Jetson **exclusivement** avec `pip install <paquet> --no-deps` | **CRITIQUE** : un `pip install` standard écrase le PyTorch compilé CUDA 12.2 de JetPack 6 par une wheel CPU. |
| **3. Bus Moteurs (Banc vs Embarqué)** | **Banc atelier** : `SocketCAN` (`can0` `1 Mbps`) via `InnoMaker` / `CANable Pro`. **Embarqué** : `2x Teensy 4.1` via `2x ADuM3160` (`COBS + CRC-16`) | Ne jamais utiliser `InnoMaker` seul en locomotion embarquée (`6` bus requis sur `2x Teensy`). |
| **4. Couplage `Spresense <-> Jetson`** | Raccorder `Spresense` en **USB série** (`/dev/dbot_spresense`) + GPIO `3,3 V` Jetson -> `Pin D12` (`5 Hz`) | Vérifier **`JP1 = 3,3 V`** sur Spresense avant toute liaison vers Teensys ; header 40 pins Jetson = **`3,3 V`** natif. |
| **5. Activation & Test Watchdog** | Flasher le firmware [STUDY_Watchdog_Robot.md](../02_Electronique_et_Energie/STUDY_Watchdog_Robot.md) (`BOOT_GRACE_MS = 60 s`) | Tester arrêt du signal `5 Hz` sur `D12` -> `D2` Damping `< 1 ms` -> coupure contacteur `D13` **sans éteindre la Jetson**. |
| **6. Audio & Mode Headless (`< 5,5 Go`)** | Lancer `./Code/scripts/audio/start_autonomous.sh` (`systemctl isolate multi-user.target`) | Libère `~1,5 Go` RAM et déverrouille le `ReSpeaker XVF-3800` bloqué par GDM/PulseAudio ; configurer `OLLAMA_KEEP_ALIVE=0`. |
| **7. Sauvegarde microSD / NVMe** | Démonter les partitions (`sudo umount /dev/sdX*`) puis `sudo dd if=/dev/sdX of=backup_dbot_<YYYY-MM-DD>.img bs=4M conv=fsync status=progress` | Toujours démonter avant `dd` et exécuter `sync` à la fin pour éviter une image corrompue. |
| **8. LLM Cloud & Fallback** | Configurer `.env` (`GEMINI_API_KEY`) pour `Code/dbot/brain/llm_client.py` | Valider la bascule automatique vers `Qwen2.5:0.5b` + routeur déterministe en cas de perte Wi-Fi. |

---

## 6. Backlog Technique & Questions en Suspens

| N° | Sujet / Action | Priorité | État / Commentaire |
|---|---|---|---|
| 1 | **Codage passerelle `Jetson <-> 2x Teensy 4.1` (`COBS + CRC-16`) & calibration zéro `14-bit`** | **Haute** | Spécification figée (§2.2) ; à coder dans `Code/dbot/motors/` + firmware Teensy et étendre `web_ui.py` aux `27` moteurs. |
| 2 | **Génération modèle `MuJoCo / MJX` (`robot.xml`) & `URDF` `43 DOF`** | **Haute** | À construire depuis `Torse-123 v54_assainissement v13` (`15869.02 g`) + `AUDIT_METROLOGIQUE_Torse_et_Bassin.json` (`Pinocchio` + `LeRobot`). |
| 3 | **Benchmark RAM/VRAM réel & profil thermique `25 W` Super Mode dans le torse fermé** | **Haute** | Mesurer `tegrastats` + `free -m` (`< 5,5 Go` cible) pendant `20 min` en charge vision + audio (`ouïes` torse). |
| 4 | **Déploiement `Kokoro-ONNX` (`ff_siwis`) + Whisper `int8` + `streaming` (`< 1,2 s`)** | Moyenne | Baisser la latence conversationnelle de `~2,1 s` à `< 1,2 s` avec `audio_gaze.py` `< 100 ms`. |
| 5 | **Tests automatisés `Function Calling` hors-ligne (`Qwen2.5:0.5b` + routeur déterministe)** | Moyenne | Valider la robustesse en coupure Wi-Fi `> 2 s` dans `Code/dbot/brain/llm_client.py`. |
| 6 | **OTA RobStride depuis macOS (`gs_usb` / `AT`)** | Basse | Étendre `Code/scripts/motors/ota_update.py` puis homogénéiser les `27` moteurs en `V26.05.19`. |
| – | *Points résolus documentairement (`06/12/2026`)* | ✅ Clos | Vérité terrain `43 DOF`, correction `microSD/NVMe` / `Kernel 5.15` / `25 W` / `3,3 V` UART, purge des `7` fichiers fictifs `✔︎`, spécification `COBS + CRC-16` & lien Spresense, budget RAM `< 5,5 Go`. |

---

## 7. Roadmap & Itérations Futures (Optionnel)

| Version cible | Nouveaux éléments prévus | Source / Remarques |
|---|---|---|
| **V2** | - Ajout **Waist Pitch** *(si retenu après validation V1 ; note : `Waist Yaw RS-06` est déjà présent en V1 !)* <br> - Intégration d'un **LiDAR `Unitree L2`** (perception 3D) <br> - Bascule optionnelle du lien `Jetson <-> Teensys` sur **Ethernet UDP** (ports RJ45 des shields `SK Pang`) | `STUDY_LiDAR_Slam.md`, `FINAL_CONSOLIDE_02` |
| **V2 / V3** | - Upgrade calculateur vers **Jetson AGX Orin (`64 Go`, `60 W`)** ou **Jetson AGX Thor (`128 Go`, `2070 TFLOPS FP4`, `130 W`)** <br> - **Note alimentation** : le passage à `AGX Thor (130 W)` imposera la refonte complète du convertisseur `19 V` (actuellement limité à `95 W`) et du refroidissement torse | `STUDY_Comparatif_Orin_Thor.md` |
| **V3** | - Entraînement RL massif sur poste/cloud GPU RTX via **NVIDIA Isaac Lab** (export depuis le modèle `MuJoCo 43 DOF`) <br> - Politiques *Whole-Body Dexterous Control* exploitant `eFlesh` + `16x` Feetech | `STUDY_Simulation_Isaac_Gym.md` |

*Toutes les itérations futures sont **excluses** des tableaux principaux et ne concernent pas la version V1.x décrite dans ce document.*
