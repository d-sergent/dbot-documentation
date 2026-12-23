---
type: guide_complet
title: Guide Complet — Écosystème MCP Robotique, CAO, FEA & Audit Critique D-Bot
subsystem: Outils_de_Travail
status: active
superseded_by: ""
updated: 2026-12-23
depends_on:
  - ./GUIDE_COMPLET_MCP_Fusion360.md
  - ./AUDIT_Sante_Timeline_Torse-123_v49.md
---

# GUIDE COMPLET - Écosystème MCP pour D-Bot : Audit Critique et Outils à Réelle Valeur Utile

> **Statut** : Référentiel d'ingénierie système actif (Niveau 1) — Audit complet et factuel réalisé le **2026-12-04**.
> **Périmètre** : Évaluation réelle (inspection directe des dépôts GitHub, de leur code source et de l'environnement matériel/logiciel D-Bot) des **12 serveurs MCP et plugins** pertinents pour la conception du robot humanoïde bipède **D-Bot V1.0** (43 DOF, `39,04 à 40,03 kg`, `Torse-123 v52` à `16,34 kg` calibrés PA12-CF, 27 actionneurs RobStride, 16 servomoteurs Feetech, Mac M1 Pro/Max 64 Go + Jetson Orin Nano).
> **Documents compagnons** : [GUIDE_COMPLET_MCP_Fusion360.md](./GUIDE_COMPLET_MCP_Fusion360.md) · [AUDIT_Sante_Timeline_Torse-123_v49.md](./AUDIT_Sante_Timeline_Torse-123_v49.md).

## 📑 Sommaire

- [1. Synthèse Exécutive : Les Seuls MCP à Réelle Valeur Utile sur D-Bot](#1-synthèse-exécutive--les-seuls-mcp-à-réelle-valeur-utile-sur-d-bot)
- [2. Matrice d'Évaluation Complète des 12 MCP et Plugins (Audit du 2026-12-04)](#2-matrice-dévaluation-complète-des-12-mcp-et-plugins-audit-du-2026-12-04)
- [3. Socle Retenu (GO) : 3 Briques Actives + 1 Optionnelle Recommandée](#3-socle-retenu-go--3-briques-actives--1-optionnelle-recommandée)
  - [3.1 `dbot-rag` (Actif — GO Indispensable)](#31-dbot-rag-actif--go-indispensable)
  - [3.2 `fusion` — Autodesk Fusion MCP (Actif — GO Très Haute Valeur)](#32-fusion--autodesk-fusion-mcp-actif--go-très-haute-valeur)
  - [3.3 Plugin Officiel Antigravity `Robotics` (Actif — GO Très Haute Valeur)](#33-plugin-officiel-antigravity-robotics-actif--go-très-haute-valeur)
  - [3.4 `neka-nat/freecad-mcp` (GO Conditionnel — Seul MCP FreeCAD Retenu)](#34-neka-natfreecad-mcp-go-conditionnel--seul-mcp-freecad-retenu)
  - [3.5 Workflow Validé : Generative Drafting 2D TechDraw via MCP FreeCAD](#35-workflow-validé--generative-drafting-2d-techdraw-via-mcp-freecad)
- [4. Serveurs Qualifiés mais Différés (WAIT — Valeur Nulle Aujourd'hui)](#4-serveurs-qualifiés-mais-différés-wait--valeur-nulle-aujourdhui)
  - [4.1 `robotmcp/ros-mcp-server` (Phase ROS 2 sur Jetson uniquement)](#41-robotmcpros-mcp-server-phase-ros-2-sur-jetson-uniquement)
  - [4.2 `oaslananka/kicad-mcp-pro` (Uniquement si PCB custom sous KiCad)](#42-oaslanankakicad-mcp-pro-uniquement-si-pcb-custom-sous-kicad)
- [5. Serveurs Écartés après Audit du Code et du Matériel (NO-GO)](#5-serveurs-écartés-après-audit-du-code-et-du-matériel-no-go)
  - [5.1 `sandraschi/freecad-mcp` (Écarté : Windows-centric, BIM/CFD hors sujet et FEM mono-solide)](#51-sandraschifreecad-mcp-écarté--windows-centric-bimcfd-hors-sujet-et-fem-mono-solide)
  - [5.2 `theosib/FreeCAD-MCP-Server` & `sathyavikram/freecad-mcp` (Écartés : non maintenus ou redondants)](#52-theosibfreecad-mcp-server--sathyavikramfreecad-mcp-écartés--non-maintenus-ou-redondants)
  - [5.3 `casys-ai/mcp-calculix` / `superWorldSavior/mcp-calculix` (Écarté : 1 seul volume STEP, stack absente)](#53-casys-aimcp-calculix--superworldsaviormcp-calculix-écarté--1-seul-volume-step-stack-absente)
  - [5.4 `ros-claw/mjlab-mcp-server` (Écarté : prototype 4 outils redondant avec `Robotics`)](#54-ros-clawmjlab-mcp-server-écarté--prototype-4-outils-redondant-avec-robotics)
  - [5.5 `whats2000/isaacsim-mcp-server` & `omni-mcp/isaac-sim-mcp` (NO-GO Matériel : RTX x86_64 requis)](#55-whats2000isaacsim-mcp-server--omni-mcpisaac-sim-mcp-no-go-matériel--rtx-x86_64-requis)
- [6. Plan d'Action Prioritaire & Gouvernance DevSecOps](#6-plan-daction-prioritaire--gouvernance-devsecops)

---

## 1. Synthèse Exécutive : Les Seuls MCP à Réelle Valeur Utile sur D-Bot

Une première prospection d'écosystème avait recensé un ensemble large de serveurs MCP prometteurs sur le papier. L'audit réel du **4 décembre 2026** (vérification de l'activité GitHub, lecture du code source des serveurs et confrontation à l'état concret du Mac M1 Pro/Max 64 Go et du code existant dans `Code/`) permet de trier le **signal utile** du **bruit marketing** :

- **4 briques à réelle valeur utile immédiate (`GO`)** :
  1. **`dbot-rag`** (actif) : mémoire souveraine LightRAG du projet.
  2. **`fusion`** (actif, port `27182`) : liaison directe avec la CAO maîtresse Fusion 360 (`Torse-123 v52`).
  3. **Plugin officiel Antigravity `Robotics`** (actif) : toute la chaîne MuJoCo / MJX / Studio / Sim2Real Gauntlet pour le modèle `robot.xml` 43 DOF.
  4. **`neka-nat/freecad-mcp`** (**GO actif**) : seul serveur MCP FreeCAD mature (`3 598 stars`), natif macOS via `uvx` et réellement utile en complément de vos scripts existants `Code/scripts/freecad/simulate_*.py`, actif sur `/Applications/FreeCAD.app` (**`FreeCAD 26.3.0`** + Python `3.13.18` + `ccx 2.23` + `gmsh 4.15.2`, `version_check: "ok"`).
  *(Complément en évaluation depuis le `18/12/2026` : serveur MCP natif **PhysCAD `v0.9.45`** à `665` outils filtré par `physcad_mcp_proxy.py` pour Kilo Code — voir [GUIDE_COMPLET_PhysCAD_Installation_MCP_et_Evaluation_D-Bot.md](../PhysCAD/GUIDE_COMPLET_PhysCAD_Installation_MCP_et_Evaluation_D-Bot.md).)*
- **2 serveurs sérieux mais prématurés aujourd'hui (`WAIT`)** :
  - **`robotmcp/ros-mcp-server`** (`1 551 stars`) : aucun nœud ROS 2 n'existe encore sur disque (`Code/` tourne en Python pur + USB CDC vers `2x Teensy 4.1`). Utile uniquement quand ROS 2 Humble + `rosbridge` tourneront sur la Jetson.
  - **`oaslananka/kicad-mcp-pro`** (`262 stars`) : aucun projet KiCad dans le dépôt (électronique 48V en modules COTS, micro-PCB doigts `MLX90393` sous EasyEDA/JLCPCB).
- **6 serveurs écartés (`NO-GO`)** : `sandraschi/freecad-mcp` (code Windows-centric, > 35/60 outils hors sujet, FEM limité à un seul solide), `theosib/FreeCAD-MCP-Server` et `sathyavikram/freecad-mcp` (immatures/redondants), `casys-ai/mcp-calculix` (1 star, limité à un seul solide STEP), `ros-claw/mjlab-mcp-server` (1 star, redondant avec `Robotics`), et `isaacsim-mcp-server` / `isaac-sim-mcp` (incompatibles matériellement avec Mac ARM et Jetson Orin Nano).

![Architecture Retenue de l'Écosystème MCP D-Bot](./media/architecture_ecosysteme_mcp_dbot.svg)

---

## 2. Matrice d'Évaluation Complète des 12 MCP et Plugins (Audit du 2026-12-04)

| # | Brique / Dépôt GitHub | Maturité (Stars / Licence / Dernier push) | Compatibilité Mac M1 / Jetson | Adéquation Réelle aux Besoins D-Bot | Verdict |
| :---: | :--- | :--- | :--- | :--- | :---: |
| **1** | **`dbot-rag`** (`Code/rag/mcp_lightrag_server.py`) | Interne D-Bot (LightRAG + BGE Reranker) | Natif Mac M1 | Source de vérité documentaire obligatoire avant toute décision mécanique/électrique. | **GO (ACTIF)** |
| **2** | **`fusion`** (Serveur MCP officiel Autodesk Fusion) | Natif Fusion `2706.1.17` (`127.0.0.1:27182`) | Natif Mac M1 | Métrologie en direct, audit timeline, inventaire McMaster-Carr vs BOM, captures PNG pour SVG. | **GO (ACTIF)** |
| **3** | **Plugin `Robotics` Antigravity** (`antigravity-plugins-official/plugin/robotics`) | Officiel Antigravity | Natif Mac M1 (`mujoco`, `mjx`) | Génère, audite (10 scénarios) et visualise `robot.xml` 43 DOF dans MuJoCo Studio + Sim2Real Gauntlet. | **GO (ACTIF)** |
| **4** | **`neka-nat/freecad-mcp`** | `3 598 stars` · MIT · `2026-11-29` | Natif macOS via `uvx` (`FreeCAD 26.3.0` + `ccx 2.23` + `gmsh 4.15.2` installés) | `execute_code_headless`, `execute_code_async`, `get_view`, `run_fem_analysis` : complète `Code/scripts/freecad/`. | **GO (ACTIF)** |
| **5** | **`robotmcp/ros-mcp-server`** | `1 551 stars` · Apache-2.0 · `2026-12-04` | Mac -> réseau `rosbridge` sur Jetson | Excellent via `rosbridge`, mais 0 nœud ROS 2 actif aujourd'hui sur D-Bot. | **WAIT** |
| **6** | **`oaslananka/kicad-mcp-pro`** | `262 stars` · AGPL-3.0 · `2026-12-04` | Python + `kicad-cli` (KiCad absent du Mac) | Parité KiCad `84,4 %`, CI/CodeQL, mais 0 schéma/PCB KiCad dans le projet D-Bot. | **WAIT** |
| **7** | **`sandraschi/freecad-mcp`** | `34 stars` · `2026-12-02` | Chemins Windows en dur (`FreeCAD.exe`, `TEMP`) | > 35/60 outils hors sujet (BIM/OpenFOAM/FluidX3D), FEM mono-solide `Solid1` et sélection aveugle `Face1`. | **NO-GO** |
| **8** | **`theosib/FreeCAD-MCP-Server`** | `38 stars` · Aucune licence · `2026-03-05` | Pont TCP GUI uniquement (pas de headless) | Projet figé depuis mars 2026, redondant avec `neka-nat/freecad-mcp` + Fusion MCP. | **NO-GO** |
| **9** | **`sathyavikram/freecad-mcp`** | `0 star` · Aucune licence · `2026-11-14` | Mac/Linux headless | Redondant avec `neka-nat` (`execute_code_headless`) et `Code/scripts/cad_tools/export_all_fea_snapshots.py`. | **NO-GO** |
| **10** | **`casys-ai/mcp-calculix`** (`superWorldSavior`) | `1 star` · MIT · `2026-12-04` · TypeScript Deno/Node | Deno/Node requis (`gmsh`/`ccx` non exposés dans PATH global, uniquement dans `FreeCAD.app`) | Contrat limité à **1 pièce / 1 volume (`PART`)** ; nos études critiques sont multi-corps via `freecadcmd`. | **NO-GO** |
| **11** | **`ros-claw/mjlab-mcp-server`** | `1 star` · Aucune licence · `2026-04-15` | Python / `uv` | Prototype 4 outils (« e-URDF Safety Firewall »), 100 % redondant avec le plugin `Robotics`. | **NO-GO** |
| **12** | **`whats2000/isaacsim-mcp-server`** & **`omni-mcp/isaac-sim-mcp`** | `72 stars` (MIT, `2026-12-02`) / `205 stars` (`2026-10-13`) | **Incompatible Mac M1 & Jetson Orin Nano** | Isaac Sim 5.1–6.0 exige un poste x86_64 Linux/Windows avec GPU NVIDIA RTX. | **NO-GO** |

---

## 3. Socle Retenu (GO) : 3 Briques Actives + 1 Optionnelle Recommandée

### 3.1 `dbot-rag` (Actif — GO Indispensable)

- **Rôle** : base de connaissances souveraine LightRAG (`/Users/Shared/dbot_rag_local/lightrag_dbot_db`) interrogeable en mode sans coût RAM LLM (`llm_mode="antigravity"`).
- **Valeur réelle** : garantit qu'aucune modification CAO, BOM ou électrique ne viole les invariants du projet (arbres pleins RobStride sans passage axial, cotes `Torse-123`, tolérances `H7`, sécurité `48V`).

### 3.2 `fusion` — Autodesk Fusion MCP (Actif — GO Très Haute Valeur)

- **Point d'entrée** : `http://127.0.0.1:27182/mcp` dans `/Users/davidsergent/.gemini/antigravity/mcp_config.json`.
- **Valeur réelle immédiate** sur les chantiers actifs de `05_Gestion_Projet/ROADMAP_STRATEGIQUE_V1.md` :
  - **Métrologie et synchronisation documentaire** : mesure directe des masses, volumes, centres de gravité et encombrements de `Torse-123 v52` (`16,34 kg` calibrés PA12-CF) sans export manuel.
  - **Audit quincaillerie vs BOM** : comptage par script `readOnly=true` des références McMaster-Carr et détection des liens non résolus à `0 g`.
  - **Calibration des schémas SVG** : captures PNG du viewport à la demande (`front`, `top`, `iso`).
  - **Assainissement de la timeline** : diagnostic et réparation encadrée (sur copie dédiée uniquement) des `28` défauts identifiés dans [AUDIT_Sante_Timeline_Torse-123_v49.md](./AUDIT_Sante_Timeline_Torse-123_v49.md), ainsi que vérification du plan de symétrie `Y = 9,36 mm` de la butée Waist.

### 3.3 Plugin Officiel Antigravity `Robotics` (Actif — GO Très Haute Valeur)

- **Rôle** : remplace définitivement l'ancien projet `Isaac Gym` (arrêté par NVIDIA) sur votre Mac M1 Pro/Max 64 Go.
- **Valeur réelle immédiate** sur le chantier `robot.xml / URDF 43 DOF` :
  - **`mujoco-spec-editing`** : construction et paramétrage programmatique de `robot.xml` (MJCF) à partir des matrices d'inertie et masses issues de Fusion 360.
  - **`mujoco-audit`** : contrôle statique en 7 points et banc physique en **10 scénarios** (`audit_scenarios.py`) pour détecter auto-collisions, glissements de contact et butées articulaires (`+/- 95 deg` Waist Yaw).
  - **`mujoco-studio` & `mujoco-studio-sidecar`** : inspection interactive 3D temps réel dans Antigravity avec rechargement à chaud.
  - **`mujoco-accelerated` & `sim2real-gauntlet`** : préparation des entraînements parallèles sous `MJX` (JAX) et validation de robustesse par paliers `T0` à `T4` avant déploiement avec `Pinocchio` et `LeRobot`.

### 3.4 `neka-nat/freecad-mcp` (GO Conditionnel — Seul MCP FreeCAD Retenu)

Parmi les 4 serveurs MCP FreeCAD évalués, **`neka-nat/freecad-mcp`** (`3 598 stars`, licence `MIT`, actif au `2026-11-29`, tests unitaires et `uv.lock` présents) est le **seul serveur mature, sobre et réellement compatible avec votre chaîne existante**.

#### Pourquoi lui et pas les autres ?
- Vous disposez déjà d'une chaîne souveraine éprouvée dans `Code/scripts/freecad/` (`simulate_torse_global_assembly.py`, `simulate_colonne_complete_assembly.py`, `generate_bride_fcstd.py`, `import_sovereign_cad.py`, `Animer_Deformation_FEA.FCMacro`) exécutée sous `FreeCAD 26.3.0` + `Gmsh` + `CalculiX (ccx)`.
- Contrairement à `sandraschi/freecad-mcp`, `neka-nat/freecad-mcp` ne cherche pas à réinventer un mauvais wrapper autour de la CAO : il offre un **pont propre et réactif** entre Antigravity et votre FreeCAD réel :
  - `execute_code_headless` : lance et débogue vos scripts dans `freecadcmd` sans bloquer l'interface.
  - `execute_code_async` + `get_async_status` : exécute des calculs longs (maillages `C3D10` à `82 000+` éléments, résolutions CalculiX modales) en tâche de fond sans geler le thread GUI.
  - `reload_document` + `get_view` : recharge un `.FCStd` mis à jour et capture des vues multi-angles (`Front`, `Top`, `Isometric`, ou zoom `focus_object`) directement retournées à l'agent.
  - `run_fem_analysis` : exécute `CalculiX` sur un conteneur `Fem::FemAnalysis` existant, **avec garde-fou explicite sur les unités de force** (refus des valeurs sans unité qui causent un facteur `1000x` dans FreeCAD, et relecture post-recalcul des charges appliquées).
  - **Mode restreint optionnel** (`restricted-mode`) : permet de désactiver l'exécution Python arbitraire si l'on souhaite limiter l'agent aux opérations typées.

#### Environnement vérifié sur votre Mac (`2026-12-23`)
- **Installation confirmée** : `/Applications/FreeCAD.app` -> **`FreeCAD 26.3.0 Revision: 20261203`** (Python embarqué `3.13.18` ; migration propre depuis `1.1.3`).
- **Binaires vérifiés dans `/Applications/FreeCAD.app/Contents/Resources/bin/`** : `freecadcmd` (headless), `ccx` (CalculiX `2.23`), `gmsh` (Gmsh `4.15.2`) et `python` embarqué.
- **Dossier utilisateur actif** : `~/Library/Application Support/FreeCAD/v26-3/` (contient `Mod/FreeCADMCP`, `freecad_mcp_settings.json`, `Macro/`, `Material/`, `SavedPreferencePacks/` ; l'ancien `v1-1/` est conservé intact).
- **Procédure d'activation en 2 étapes (migrée le `2026-12-23` sur `FreeCAD 26.3.0`, `v0.1.33`, `version_check: "ok"`)** :
  1. Addon `FreeCADMCP` (`v0.1.33`) actif dans `~/Library/Application Support/FreeCAD/v26-3/Mod/FreeCADMCP` (serveur RPC `127.0.0.1:9875`, `auto_start_rpc: true`, `remote_enabled: false`).
  2. Entrée isolée `uvx` configurée dans `/Users/davidsergent/.gemini/antigravity/mcp_config.json` (avec `--freecadcmd` requis sur macOS car absent du `PATH` par défaut) :

```json
"freecad": {
  "command": "/Users/davidsergent/.local/bin/uvx",
  "args": [
    "freecad-mcp==0.1.33",
    "--freecadcmd",
    "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"
  ]
}
```

### 3.5 Workflow Validé : Generative Drafting 2D TechDraw via MCP FreeCAD

> **Standard de référence officiel D-Bot** : ce workflow constitue la méthode retenue de référence pour générer les plans d'atelier 2D cotés (usinage CNC C500). Voir le référentiel dédié [FINAL_WORKFLOW_Drafting_2D_TechDraw_MCP_FreeCAD.md](./FINAL_WORKFLOW_Drafting_2D_TechDraw_MCP_FreeCAD.md), le module pérenne [`mcp_techdraw_workflow.py`](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/scripts/freecad/mcp_techdraw_workflow.py) et le skill `.agents/skills/dbot-techdraw-drafting/SKILL.md`.

Testé et validé le **2026-12-04** sur la pièce réelle `Waist_Plate_7075 [ASV1_100_02A]` extraite en lecture seule de `DBot_Torse_et_Bassin_Souverain.FCStd`, ce workflow lève les deux limites historiques du mode headless `freecadcmd` (`EdgeN` codés en dur dans [generative_drafting.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/scripts/freecad/generative_drafting.py) et absence de `TechDrawGui`).

1. **Isolation et mise en page ISO 5457 / ISO 7200** : copier la forme B-Rep dans un document dédié (sans toucher ni sauvegarder l'assemblage source), centrer en XY, créer la feuille `A3_Landscape_ISO5457_advanced.svg`, renseigner le cartouche ISO 7200 et créer les 4 vues (`Dessus`, `Face`, `Droite` orientée `XDirection=(0,0,1)`, `Isométrique`).
2. **Attente HLR et découverte géométrique des arêtes 2D (zéro index en dur)** : le moteur HLR de TechDraw calculant de façon asynchrone, exécuter une courte boucle `FreeCADGui.updateGui()` jusqu'au peuplement de `getVisibleEdges()` / `getVisibleVertexes()`. Pour l'orientation exacte sur la feuille (`+Y` vers le haut, en millimètres réels), interroger les cercles et arêtes via `view.getEdgeBySelection(f"Edge{i}")` (contrairement à `getVisibleEdges()` dont l'axe Y peut être inversé selon la vue), placer chaque cote dans le même quadrant que sa cible pour éviter tout croisement, et poser des sommets cosmétiques centraux (`makeCosmeticVertex`) pour coter les **entraxes centre-à-centre** (`DistanceX` entre deux arêtes circulaires mesurant sinon l'écart bord-à-bord).
3. **Cotation paramétrique vérifiée (`getRawValue()`) et textes horizontaux/verticaux** : créer les `TechDraw::DrawViewDimension` en `MeasureType = "Projected"` (position `(X, Y)` relative au centre de chaque vue parente), appliquer `d.ViewObject.StandardAndStyle = "ISO Referencing"` sur les cotes de diamètres et rayons afin d'imposer des **textes strictement horizontaux** (zéro texte penché) avec étagement hors pièce (`ISO Oriented` pour `DistanceX`/`DistanceY`), et contrôler par script toutes les cotes retournées par FreeCAD :
   - Encombrement : `176,09 mm` × `173,03 mm` (`Waist_Plate_7075`)
   - Entraxes : `98,19 mm` (`M5`) et `48,08 mm` (`M4`)
   - Perçages et congés : `4x Ø 7,49`, `4x Ø 4,50`, `4x R48,25`
   - Épaisseurs en vue de face : `9,00 mm` (total) et `6,00 mm` (platine)
4. **Export `TechDrawGui`, post-traitement SVG et boucle d'inspection visuelle** : exporter en SVG et PDF (`TechDrawGui.exportPageAsSvg` / `exportPageAsPdf`), puis appliquer le **post-traitement SVG obligatoire** après `exportPageAsSvg()` (injection d'un rectangle de fond opaque `#ffffff` en tête de calque car l'export brut FreeCAD est transparent et rend les traits noirs illisibles en thème sombre, uniformisation `#212529` -> `#000000`, purge des nœuds `<text>` vides `#ffffff`, et substitution `osifont -> Helvetica, Arial, sans-serif` pour éviter la fonte serif trop large sur macOS), avant inspection visuelle finale pour éliminer tout chevauchement de vues, croisement de flèches ou débordement de cartouche.

![Plan 2D TechDraw généré via MCP FreeCAD sur Waist_Plate_7075](./media/plan_2d_techdraw_mcp_waist_plate_7075.svg)

---

## 4. Serveurs Qualifiés mais Différés (WAIT — Valeur Nulle Aujourd'hui)

Ces deux serveurs sont techniquement solides, mais les installer aujourd'hui ajouterait du bruit sans aucun cas d'usage actif sur vos fichiers actuels.

### 4.1 `robotmcp/ros-mcp-server` (Phase ROS 2 sur Jetson uniquement)

- **Audit technique** : `1 551 stars`, licence `Apache-2.0`, actif (`2026-12-04`), architecture propre via le nœud standard `rosbridge_server` (WebSocket). Aucune modification du code C++/Python du robot requise.
- **Pourquoi `WAIT` aujourd'hui** : comme l'a confirmé [AUDIT_ETUDE_03_Intelligence_et_Logiciel.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/03_Intelligence_et_Logiciel/AUDIT_ETUDE_03_Intelligence_et_Logiciel.md), **aucun nœud ROS 2 ni launchfile n'existe encore sur disque**. L'architecture temps réel actuelle repose sur des scripts Python directs (`Code/scripts/motors/`, `web_ui.py`) et un futur protocole série USB CDC binaire `COBS + CRC-16` vers `2x Teensy 4.1`.
- **Quand l'activer** : lorsque ROS 2 Humble + `rosbridge_suite` tourneront sur la **Jetson Orin Nano**. Le serveur MCP tournera avantageusement **sur le Mac** (via `uvx`) en se connectant en réseau au `rosbridge` de la Jetson — ce qui évite même toute installation supplémentaire sur la Jetson.

### 4.2 `oaslananka/kicad-mcp-pro` (Uniquement si PCB custom sous KiCad)

- **Audit technique** : `262 stars`, licence `AGPL-3.0`, très actif (`2026-12-04`), parité programmatique KiCad mesurée à `84,4 %`, intégration CI/CodeQL/OpenSSF.
- **Pourquoi `WAIT` aujourd'hui** : KiCad n'est pas installé sur votre Mac (`kicad-cli` absent, aucune app KiCad dans `/Applications`) et le projet D-Bot ne contient aucun schéma/PCB KiCad. La distribution `48V` est basée sur des modules COTS (contacteur DC `>= 100 A`, précharge `XT90-S`, `2x DROK 25 A`, `BMS 13S`, isolateurs USB `ADuM3160`), et le seul micro-PCB custom documenté ([GUIDE_PCB_MLX90393_et_Recyclage_WowRobo.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/03_Electronique_Capteurs/GUIDE_PCB_MLX90393_et_Recyclage_WowRobo.md)) a été décrit sous EasyEDA/JLCPCB.
- **Quand l'activer** : uniquement si vous décidez de concevoir une carte `PDB 48V` ou une carte capteurs custom sous **KiCad**.

---

## 5. Serveurs Écartés après Audit du Code et du Matériel (NO-GO)

Cette section corrige explicitement les recommandations initiales trop optimistes du 2026-11-20 après lecture effective des codes sources.

### 5.1 `sandraschi/freecad-mcp` (Écarté : Windows-centric, BIM/CFD hors sujet et FEM mono-solide)

L'inspection directe de `server.py`, `tools/fem.py` et `tools/model_tools.py` révèle quatre défauts rédhibitoires pour D-Bot :
1. **Bloat hors sujet** : sur 60 outils annoncés, plus de 35 concernent l'architecture BIM/IFC, la CFD OpenFOAM/FluidX3D ou un pipeline `toy_car` sans rapport avec un humanoïde.
2. **Chemins Windows hardcodés** : `server.py` pointe par défaut vers `D:\Dev\repos\FreeCAD\...\FreeCAD.exe`, la variable `TEMP` (absente de macOS), et opère des remplacements de chaînes `.replace("FreeCAD.exe", "FreeCADCmd.exe")`.
3. **Module FEM insuffisant face à vos besoins** : `fem.py` ne maille que le premier solide trouvé (`Solid1`), ne gère que la statique linéaire (ni analyse modale `f_0 > 30 Hz`, ni flambement des colonnes `20x20`), et exige des noms exacts de faces topologiques (`"Face1"`, `"Face12"`...) inexploitables à l'aveugle sur des pièces CNC à centaines de faces.
4. **Inférieur à l'existant** : vos scripts natifs `Code/scripts/freecad/simulate_*.py` gèrent déjà le multi-corps (`82 000+` éléments `C3D10`), les contacts assemblés et les modes propres.

### 5.2 `theosib/FreeCAD-MCP-Server` & `sathyavikram/freecad-mcp` (Écartés : non maintenus ou redondants)

- **`theosib/FreeCAD-MCP-Server`** (`38 stars`, aucune licence, figé depuis le `2026-03-05`) : impose la GUI active (aucun mode `freecadcmd` headless) ; ses fonctions d'inspection B-Rep et captures sont couvertes par `neka-nat/freecad-mcp` et le MCP Fusion 360.
- **`sathyavikram/freecad-mcp`** (`0 star`, aucune licence, dernier push `2026-11-14`) : simple wrapper script + rendu PNG sans communauté ni garantie de suivi, redondant avec `execute_code_headless` / `get_view` de `neka-nat/freecad-mcp` et votre outil existant `Code/scripts/cad_tools/export_all_fea_snapshots.py`.

### 5.3 `casys-ai/mcp-calculix` / `superWorldSavior/mcp-calculix` (Écarté : 1 seul volume STEP, stack absente)

- **Audit réel de `docs/analysis-contracts.md`** : bien que l'architecture contractuelle soit rigoureuse (empreinte SHA-256 du STEP, maillage `C3D10`, statique/modal/flambement/thermique), le projet reste très confidentiel (`1 star`), exige **Deno ou Node.js** ainsi que les binaires CLI `gmsh` et `ccx` exposés séparément (absents de `/opt/homebrew/bin` et du `PATH` global, uniquement embarqués dans `/Applications/FreeCAD.app/Contents/Resources/bin/`), et impose une contrainte bloquante :
  - **Contrat strictement limité à 1 pièce et 1 seul volume (`volume 1 as PART`)**.
- **Conséquence** : inutilisable pour vos études critiques multi-corps (`simulate_torse_global_assembly.py`, `simulate_colonne_complete_assembly.py`, `simulate_bride_epaule.py`), déjà résolues proprement via `freecadcmd` embarquant Gmsh et CalculiX.

### 5.4 `ros-claw/mjlab-mcp-server` (Écarté : prototype 4 outils redondant avec `Robotics`)

- **Correction d'une erreur du guide précédent** : l'inspection réelle du dépôt montre que `ros-claw/mjlab-mcp-server` (`1 star`, aucune licence, figé au `2026-04-15`) n'est **pas** un convertisseur généraliste `URDF -> MJCF`, mais un micro-prototype à 4 outils (`load_model`, `verify_action_safety`, `get_model_info`, `list_available_models`) agissant comme pare-feu de trajectoire.
- Il est **100 % redondant et très inférieur** au plugin officiel Antigravity **`Robotics`** déjà installé (`mujoco-spec-editing`, `mujoco-audit`, `sim2real-gauntlet`).

### 5.5 `whats2000/isaacsim-mcp-server` & `omni-mcp/isaac-sim-mcp` (NO-GO Matériel : RTX x86_64 requis)

- Ces deux dépôts (`72` et `205 stars`) pilotent **NVIDIA Isaac Sim 5.1 à 6.0**, qui exige obligatoirement un processeur `x86_64` (Linux ou Windows) et un GPU **NVIDIA RTX**.
- Ils sont **matériellement inutilisables** sur votre station de développement **Mac M1 Pro/Max (Apple Silicon)** comme sur la **Jetson Orin Nano (ARM64 8 Go)**, et font doublon avec **MuJoCo / MJX** retenu dans [AUDIT_ETUDE_03_Intelligence_et_Logiciel.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/03_Intelligence_et_Logiciel/AUDIT_ETUDE_03_Intelligence_et_Logiciel.md).

---

## 6. Plan d'Action Prioritaire & Gouvernance DevSecOps

### Actions à fort retour immédiat (sans aucun nouveau MCP à installer)

1. **Exploiter `fusion` (`readOnly=true`)** sur `Torse-123 v52` :
   - Inventaire complet de la quincaillerie McMaster-Carr vs `FINAL_BOM_Torse_et_Waist_D-Bot.md`.
   - Vérification et préparation du plan de symétrie `Y = 9,36 mm` de la butée Waist Gauche.
   - Assainissement des `28` défauts de timeline sur copie `Torse-123 v53_test`.
2. **Exploiter le plugin `Robotics`** :
   - Générer `robot.xml` (43 DOF) avec les inerties réelles extraites de Fusion 360, le valider via `mujoco-audit` (10 scénarios) et le visualiser dans `MuJoCo Studio`.
3. **Actif (`neka-nat/freecad-mcp`)** :
   - Opérationnel sur `/Applications/FreeCAD.app` (`26.3.0`, dossier `~/Library/Application Support/FreeCAD/v26-3/Mod/FreeCADMCP`, `version_check: "ok"`, port `127.0.0.1:9875`) pour piloter les `.FCStd`, `mcp_techdraw_workflow.py` et scripts `Code/scripts/freecad/` depuis Antigravity.

### Rappel des 4 garde-fous DevSecOps

> [!CAUTION]
> Tout serveur MCP exécute du code localement. Aucune installation ne doit contourner les règles de sécurité du dépôt `Documentation/`.

1. **Isolation `uvx` sur macOS** : ne jamais installer de serveur MCP Python dans `/opt/homebrew/bin/python3.11` via `pip install`. Utiliser uniquement `/Users/davidsergent/.local/bin/uvx`.
2. **Protection PyTorch GPU sur Jetson (`--no-deps`)** : toute installation Python sur la Jetson Orin Nano (JetPack 6.1, CUDA 12.2) impose `pip install <paquet> --no-deps`.
3. **Mode `readOnly = true` par défaut sur la CAO** : aucune écriture dans Fusion 360 ou FreeCAD sans copie dédiée et validation explicite.
4. **Conformité SAST et Secrets** : zéro secret en clair dans `mcp_config.json`, zéro `subprocess(..., shell=True)`, et passage obligatoire de `/opt/homebrew/bin/python3.11 Code/security/audit_dbot_security.py --skip-sca` pour tout code ajouté dans `Code/`.
