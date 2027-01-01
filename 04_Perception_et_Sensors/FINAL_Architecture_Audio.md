---
type: final
title: 08 - Architecture Audio (XVF-3800 & Stack dbot_next)
subsystem: 04_Perception_et_Sensors
status: active
superseded_by: ''
updated: '2026-12-31'
depends_on:
- ../02_Electronique_et_Energie/STUDY_Watchdog_Robot.md
- ../01_Mecanique_et_Chassis/Tete_et_Cou/DOSSIER_TECHNIQUE_Tete_et_Cou_D-Bot_V2.md
---

# 08 - Architecture Audio (XVF-3800 & Stack dbot_next)


## 📑 Sommaire

- [**1. Cerveau IA & Pipeline Audio Conversationnel (dbot_next)**](#1-cerveau-ia-pipeline-audio-conversationnel-dbotnext)
  - [Modes d'Architecture Déployés :](#modes-darchitecture-déployés)
- [**2. Architecture Audio Simplifiée (ReSpeaker XVF-3800)**](#2-architecture-audio-simplifiée-respeaker-xvf-3800)
  - [2.1 Module Unique : Seeed ReSpeaker XVF-3800](#21-module-unique-seeed-respeaker-xvf-3800)
  - [2.2 Haut-Parleur Externe (TTS)](#22-haut-parleur-externe-tts)
  - [2.3 Placement dans le Robot](#23-placement-dans-le-robot)
  - [2.4 Intégration Logicielle et Tests Système (Validés sur Banc)](#24-intégration-logicielle-et-tests-système-validés-sur-banc)
  - [2.5 Schéma de Routage Audio](#25-schéma-de-routage-audio)
  - [2.6 Comparatif Ancien vs Nouveau Système](#26-comparatif-ancien-vs-nouveau-système)

---

## 1. Cerveau IA & Pipeline Audio Conversationnel (dbot_next)
Le traitement audio et cognitif de D-Bot s'appuie sur une **Architecture Hybride Master Déportée (Jetson Orin Nano 8 Go ↔ Mac M1 Max 64 Go)** via WebSocket bidirectionnel ultra-basse latence :
- **ASR (Speech-to-Text)** : **Groq Cloud Whisper Large v3 Turbo** (< 300 ms) avec Fallback local **Faster-Whisper** (modèle `small` sur CPU Mac, ~900 ms).
- **Cerveau (LLM)** : **Google Gemini 2.0 Flash** (Cloud ultra-rapide en streaming, premier token < 500 ms) + Fallback local **Ollama** (Qwen 2.5 0.5B).
- **TTS (Text-to-Speech)** : **Qwen3-TTS VoiceDesign MLX 8-bit** (GPU Metal Mac, streaming 24 kHz) sécurisé par vidange dynamique du cache Metal (`mx.metal.clear_cache()`), `gc.collect()` et verrou `asyncio.Lock` pour éliminer toute fuite RAM / crash GPU.
- **Détection Vocale (VAD)** : VAD logicielle RMS avec calibration automatique du bruit de fond (seuil adaptatif 150 RMS min), pre-roll 5 chunks et verrouillage anti-auto-interruption (anti-self-barge-in) pendant la réponse vocale.

### Modes d'Architecture Déployés :
1. 🏆 **Mode 3 — Jetson Edge Cloud (MODE PRODUCTION PAR DÉFAUT)** : ASR (Groq Cloud API) + LLM (Gemini 2.0 Flash API) + TTS (Microsoft Edge-TTS `fr-FR-HenriNeural`) s'exécutant intégralement sur la Jetson (`test_jetson_edge_cloud.py`). **Avantages** : 0€, illimité, conversion automatique MP3 ➔ WAV 24 kHz mono pour l'enceinte ReSpeaker JST 5W, aucune dépendance serveur Mac et latence ~350 ms.
2. **Mode 2 — Jetson Direct Cloud (Port 8002)** : ASR (Groq) et LLM (Gemini 2.0 Flash) sur Jetson, sollicitant Qwen3-TTS MLX 8-bit sur le Mac (`companion_server_tts_mac.py`).
3. **Mode 1 — Compagnon Centralisé (Port 8001)** : ASR + LLM + TTS exécutés en bloc sur le Mac (`companion_server.py`).

> *Performance Validée (Juillet 2026) : Latence totale fin de parole ➔ 1er paquet audio HP : **~350 ms** avec Jetson Edge Cloud (Mode 3 par défaut) / **~750 ms** avec TTS Mac déporté.*

## 2. Architecture Audio Simplifiée (ReSpeaker XVF-3800)

> [!NOTE]
> **Simplification V1 (Mars 2026)** : L'ancienne architecture "Luxe" (8 micros PDM + Spresense DSP + Jabra Speak 510) a été remplacée par un **module unique** ReSpeaker XVF-3800. Cette décision s'aligne sur les pratiques de l'industrie (Unitree G1 : 4 micros, Figure 02 : micros intégrés, 1X NEO : micros + LLM).

### 2.1 Module Unique : Seeed ReSpeaker XVF-3800

| Caractéristique | Détail |
| :--- | :--- |
| **Chip** | XMOS XVF-3800 |
| **Microphones** | 4× MEMS numériques (arrangement circulaire) |
| **DoA (Direction of Arrival)** | ✅ 360° (traitement on-chip) |
| **Beamforming** | ✅ (on-chip, focalisation sur la voix cible) |
| **AEC (Annulation d'Écho)** | ✅ Matériel (élimine la voix TTS du HP) |
| **Suppression de Bruit** | ✅ (on-chip, moteurs + environnement) |
| **Dé-réverbération** | ✅ (on-chip) |
| **VAD** | ✅ Détection d'activité vocale |
| **Haut-parleur intégré** | ❌ Non — Sortie JST amplifiée 5W |
| **Sortie audio** | Jack 3.5mm + **connecteur JST 5W** |
| **Interface** | **USB** (Plug-and-play Jetson, PulseAudio natif) |
| **Dimensions** | **PCB `Ø 100.0 x 1.1 mm`** / capot supérieur **`1-up` `Ø 106.0 x 13.0 mm`** *(mesuré sur STEPs officiels Seeed ; capot `1-down` exclu ; corrige l'ancienne mention `Ø 70 mm`)* |
| **Masse** | **`~50 g`** (PCB + capot supérieur `1-up` calibré dans `Tete_Cou_Master v1`) |
| **Prix** | ~35 € |

**Achat (France)** :
- [Gotronic.fr](https://www.gotronic.fr) — Distributeur français, stock local
- [Seeed Studio](https://www.seeedstudio.com) — Direct fabricant, livraison internationale
- [AliExpress](https://www.aliexpress.com) — Alternative économique

**Ressources Techniques & CAO (STEP) :**
- [Wiki Officiel ReSpeaker XVF-3800](https://wiki.seeedstudio.com/respeaker_xvf3800_introduction/#resources) (Inclut les fichiers 3D)

### 2.2 Haut-Parleur Externe (TTS)

> [!IMPORTANT]
> **Ouverture du Boîtier Obligatoire** : Pour utiliser le haut-parleur suggéré, il est nécessaire de dévisser le boîtier en plastique du ReSpeaker. Le connecteur JST (1.25mm) est situé directement sur le PCB.
> 
> **Lien AEC (Hardware Echo Cancellation)** : Le HP **doit** être branché sur le port JST interne du ReSpeaker. Si vous branchez un HP séparé sur la Jetson, la fonction d'annulation d'écho matérielle (AEC) ne fonctionnera pas, empêchant ainsi le robot de vous entendre pendant qu'il parle.

| Composant | Spécification | Prix |
| :--- | :--- | :---: |
| HP 5W 8 Ohm (`CQRobot`) | Hypothèse **`70 x 31 x 17 mm`**, entraxe `63 x 24 mm`, `~24 g`, **`JST-PH 2,0 mm`** *(à vérifier au pied à coulisse vs `1,25 mm` / `~20 g` avant impression)* | ~5 EUR |

### 2.3 Placement dans le Robot

```
                    ┌─────────────────────────┐
                    │       CRÂNE (top)        │
                    │                          │
                    │   ┌──────────────────┐   │
                    │   │  ReSpeaker Ø70mm │   │ ← 4 micros DoA 360°
                    │   │  (USB → Jetson)  │   │
                    │   └──────────────────┘   │
                    │                          │
                    │ ~~~~~~~~ MOUSSE ~~~~~~~~ │ ← Isolation acoustique
                    │                          │
                    │   ┌──────────────────┐   │
                    │   │  HP 5W (JST)     │   │ ← Zone buccale (grille)
                    │   └──────────────────┘   │
                    │                          │
                    │       OAK-D Pro (FF)     │ ← Vision (front)
                    └──────────┬───────────────┘
                                │ Cou (USB dans tube)
                              TORSE
```

- **ReSpeaker** : Sommet du crâne (intérieur de la coque). Les 4 micros circulaires captent le son à 360° sans obstruction via les `4` cheminées `TPU 95A` affleurantes.
- **HP 5W (`CQRobot`) — Déporté et modélisé dans `Carenage_Pectoral_Haut` (`v59`, `31/12/2026`)** : retiré de la tête pour éliminer le couplage mécanique/vibratoire vers les `4` micros (AEC / Barge-in optimal) et alléger l'axe Pitch de **`~24 g`** (+ visserie/joints). Implanté derrière la grille acoustique `16` losanges `45 deg` (`6-4-6`) en **`P_seat = (-45,5 ; +8,7 ; 1303,0) mm`**, incliné **`+21,5 deg`** vers le haut (vise les oreilles d'un interlocuteur à `1 m`). Liaison audio vers la prise du `ReSpeaker` par **paire torsadée blindée `~58–62 cm`** descendant dans la lumière arrière du cou, avec **connecteur inline débrochable** dans le haut du torse pour dépose rapide du carénage. *(Hypothèse `70 x 31 x 17 mm` / `JST-PH 2,0 mm` à vérifier sur pièce réelle avant impression.)*

#### 2.3.1 Intégration Acoustique dans le Crâne (Guide Complet)

![Schéma d'intégration ReSpeaker dans le crâne](./assets/respeaker_skull_integration.png)

##### A. Les 4 Ouvertures Acoustiques dans le Crâne

Pour que le beamforming et la DoA fonctionnent, les 4 micros doivent "entendre" le son dans des conditions **symétriques**. Si un micro est étouffé par rapport aux autres, l'algorithme calcule mal la direction de la voix.

**Spécifications des ouvertures :**
- **Nombre** : 4 trous individuels (pas une grande ouverture commune)
- **Diamètre** : **Ø10 mm** chacun — trop petit (< 5 mm) coupe les fréquences basses de la voix
- **Forme** : **Évasée vers l'extérieur** (chanfrein 45° sur la face externe, ~1 mm de profondeur). Ce pavillon acoustique miniature guide les ondes vers le micro
- **Position** : alignés à 90° les uns des autres, en face exacte de chaque micro MEMS sur le PCB
- **Protection extérieure** : coller un petit disque de **tissu acoustique** (mousse fine type "ear pad" ou grille de smartphone) sur la face externe de chaque trou. Protège contre la poussière et atténue les plosives ("P", "B") qui saturent les micros

> [!CAUTION]
> **Ne jamais boucher les trous avec du PETG plein** en pensant que "le son passe quand même". Les micros MEMS sont des capteurs de pression — ils exigent un chemin d'air direct vers l'extérieur.

##### B. Support Anti-Vibration TPU (Anneau Amortisseur)

Les moteurs RS-05 du cou transmettent des vibrations mécaniques au crâne. Sans découplage, les micros captent le bruit mécanique du robot au lieu de la voix.

**Architecture recommandée (vue en coupe) :**

```
Extérieur    Crâne PETG-CF    Anneau TPU 95A     ReSpeaker PCB
   │        │░░░░░░░░░│      │████████████│     │══════════│
   │ son →  │ ○ 10mm  │ 3mm  │  espace    │     │  🎤 MEMS │
   │        │ chanfr. │ air  │  souple    │     │          │
   │        │░░░░░░░░░│      │████████████│     │══════════│
```

**Intégration mécanique validée V2 (`Tete_Cou_Master v1`) :**
- **Positionnement** : sommet du crâne H2 `1.08x` en `(X = 14.0, Y = 0.0, Z = 177.5..190.5 mm)`, porté par `Support_Interne_ReSpeaker_PA12CF` (`17.55 g`, ouverture `Ø 96 mm`) + `2x Montant_Couronne_G/D_PA12CF` (`2.62 g`).
- **4 micros MEMS** : implantés à `( +/- 33.0, +/- 33.0 ) mm` du centre PCB (`R = 46.67 mm`). Fixation PCB par `3x M2` en `(0, +34.0)` et `( +/- 21.35, -24.5 )`.
- **Anneau monolithique TPU 95A affleurant (`Anneau_TPU95A_4Cheminees_Affleurantes`, `18.32 g`)** : `4` cheminées acoustiques évasées **`Ø 13.8 ext. / Ø 10.0 int.`** débouchant **affleurantes à l'air libre** sur le dôme H2 (`Z_max = 210.08 mm`) pour une directivité 360 deg symétrique et un découplage vibratoire complet (voir [DOSSIER_TECHNIQUE_Tete_et_Cou_D-Bot_V2.md](../01_Mecanique_et_Chassis/Tete_et_Cou/DOSSIER_TECHNIQUE_Tete_et_Cou_D-Bot_V2.md#52-module-audio-respeaker-xvf3800-et-4-cheminées-tpu-95a-affleurantes)).

**Conception de l'anneau TPU (spécifications acoustiques génériques) :**
- **Matériau** : TPU 95A-HF Qidi (✅ déjà en stock) — assez souple pour absorber les vibrations, assez rigide pour maintenir le PCB
- **Forme** : anneau circulaire épousant le contour réel du ReSpeaker (`Ø 106.0 mm` capot `1-up`), avec `4` cheminées acoustiques intégrées en face des micros MEMS (`R = 46.67 mm`)
- **Épaisseur** : **3 mm** — compromis entre isolation et proximité micro↔ouverture
- **Fixation anneau → crâne** : **4× vis nylon M2** à travers l'anneau souple → inserts heat-set dans le crâne
- **Fixation PCB → anneau** : **entretoises TPU imprimées** (pas métalliques) + **vis nylon M2** (les vis nylon transmettent moins de vibrations que les vis métal)

> [!IMPORTANT]
> **Règle d'or : AUCUN contact rigide direct** entre le PCB du ReSpeaker et le crâne en PETG-CF. Tout contact mécanique doit passer par le TPU souple.

##### C. Espace d'Air Micro ↔ Ouverture

- **Distance optimale** : **3 à 5 mm** d'air libre entre le port du micro MEMS et l'ouverture dans le crâne
- **Pas de mousse dans cet espace** (sauf la grille fine côté extérieur) — l'air doit circuler librement
- **Étanchéité inter-micros** : l'anneau TPU doit créer des joints souples autour de chaque zone micro, empêchant le son de fuiter entre les 4 canaux (sinon le beamforming perd sa directivité)
- Si cet espace est trop profond (> 10 mm), il crée un tube qui colore le son ("voix dans un tuyau")

##### D. Réduction du Bruit Interne

- **Tapisser l'intérieur du crâne** avec une fine couche de mousse acoustique adhésive (type mousse de calage smartphone, 2-3 mm) pour absorber les réflexions et résonances internes
- **Ne pas obstruer** les zones en face des 4 ouvertures des micros avec cette mousse !

##### E. Position du Haut-Parleur

> [!WARNING]
> Le HP CQRobot 5W (✅ acheté) **ne doit PAS être directement au-dessus des micros** dans le crâne. Malgré l'AEC (Acoustic Echo Cancellation) logiciel du XVF-3800, les vibrations mécaniques du HP satureraient les micros par couplage structurel.

- **Position retenue et modélisée (`Torse_Full_All_Master v59`, `31/12/2026`)** : face interne de **`Carenage_Pectoral_Haut`** (`P_seat = (-45,5 ; +8,7 ; 1303,0) mm`, inclinaison **`+21,5 deg`**), grille acoustique **`16` losanges `45 deg` (`6-4-6`)** imprimable sans support, découplage intégral par joints `EPDM` avant (`2,0 mm`) et arrière isolant (`1,5 mm` face aux `Busbar_150A` `48 V`), `0,000 mm3` d'interférence (`+37,31 g` CAO hors câble). *(Vérifier au pied à coulisse les cotes hypothèses `70 x 31 x 17 mm`, entraxe `63 x 24 mm`, masse `~24 g` et pas `JST-PH 2,0 mm` vs `1,25 mm` avant impression Qidi Plus 4.)*
- **Câblage** : le câble USB et la **paire torsadée blindée audio (`~58–62 cm` au lieu de `25–30 cm`)** descendent ensemble par la lumière arrière du cou vers le torse (`Hub USB Jetson` + `HP 5 W`), avec **connecteur inline débrochable** en haut du torse pour démonter rapidement `Carenage_Pectoral_Haut`.

### 2.4 Intégration Logicielle et Tests Système (Validés sur Banc)

> [!IMPORTANT]
> **Guide de Configuration Détaillé** : Pour le dépannage des grésillements et l'activation du haut-parleur sur Jetson, consultez l'annexe [45 - Configuration Audio ReSpeaker](./annexes/jetson/installation/45_Configuration_Audio_ReSpeaker_XVF3800.md).

- **Routage Audio Mixte (ALSA / PulseAudio)** : Le système utilise une approche hybride pour garantir une stabilité maximale, même lorsque NoMachine bloque les ports audio.
- **Capture Audio (Les Oreilles)** : Le pipeline Python (`audio_io_v2.py`) capture la voix via **ALSA Direct (`arecord plughw:0,0`)** et un pipe `sox` pour le mono. Cela court-circuite totalement PulseAudio et garantit un flux constant à 16kHz sans les conflits de l'interface graphique.
- **Lecture Audio (La Bouche)** : Le TTS (Piper) continue d'utiliser **PulseAudio (`paplay`)** car il permet un meilleur mixage logiciel et une gestion du volume simplifiée sans verrouiller le matériel ALSA de façon exclusive.
- **Test Indépendant du Haut-Parleur** : Pour envoyer un signal vers l'amplificateur JST :
  ```bash
  paplay /usr/share/sounds/alsa/Front_Center.wav
  ```
- **Démutage et Volume Matériel (ALSA)** : Pour forcer l'activation de l'amplificateur JST (souvent muté sur l'index 1 par défaut) :
  ```bash
  amixer -c 0 cset numid=3 on && amixer -c 0 cset numid=4 on
  amixer -c 0 cset numid=5 60 && amixer -c 0 cset numid=6 60
  ```
- **Optimisation Sensibilité VAD** : Le ratio `dynamic_energy_ratio` a été abaissé dans le code Python pour compenser le bruit du ventilateur Jetson, tout en utilisant le flux numérique filtré matériellement.

- **DoA via ROS2** : Le ReSpeaker publie les données DoA sur **`/audio/doa`** (via un nœud ROS2 léger). Le cou Pan/Tilt s'orientera automatiquement vers la source sonore.

### 2.5 Schéma de Routage Audio

```
                           ┌──────────────────┐
                           │  ReSpeaker USB   │
                           │  (XMOS XVF-3800) │
                           │                  │
[4 Micros MEMS] ─────────┤  DoA 360°        ├──── USB ──→ Jetson (PulseAudio)
                           │  Beamforming     │              │
                           │  AEC + NS        │              ├─→ Riva ASR → ROS2 /audio/command
                           │                  │              ├─→ DoA → ROS2 /audio/doa → Cou Pan/Tilt
                           │  Sortie JST 5W ──┼──→ HP 5W    ├─← Riva TTS (Voix)
                           └──────────────────┘
```

### 2.6 Comparatif Ancien vs Nouveau Système

| Critère | Ancien (8-mic + Jabra) | **Nouveau (ReSpeaker)** |
| :--- | :---: | :---: |
| **Coût** | ~180 € | **~40 €** |
| **Masse** | ~250 g | **~50 g** (ReSpeaker + HP) |
| **Câblage** | 10+ fils blindés | **1 câble USB + 1 JST** |
| **EMI à gérer** | Critique (8 lignes PDM) | **Aucun** (traitement on-chip) |
| **DoA 360°** | ✅ | ✅ |
| **AEC** | ✅ (Jabra) | ✅ (on-chip) |
| **Complexité montage** | Très élevée | **Très faible** |

> [!IMPORTANT]
> **Impact sur la Spresense** : La Spresense **ne gère plus l'audio**. Ses rôles restants sont : Watchdog (heartbeat Jetson), Power Management (surveillance batterie 12S, MOSFET 48V), IMU BMI270 (équilibre bipède 416 Hz), lecture des FSR plantaires (ADC), et thermistances moteurs. Les deux cartes (Main Board + Extension Board) restent nécessaires pour ces fonctions critiques. Voir [Guide Watchdog](../02_Electronique_et_Energie/STUDY_Watchdog_Robot.md).

---
*Document réorganisé en Avril 2026 — Extraction de la documentation IMU vers le document 18 dédié.*