---
type: guide
title: Guide Complet — PhysCAD (Acquisition, Installation, MCP & Évaluation D-Bot)
subsystem: Outils_de_Travail
status: active
superseded_by: ""
updated: 2026-12-25
depends_on:
  - ../Export_CAO/GUIDE_Sauvegarde_Souveraine_Fusion360_vers_FreeCAD.md
  - ../MCP_Fusion360/GUIDE_COMPLET_Ecosysteme_MCP_Robotique_CAO_FEA_D-Bot.md
  - ../MCP_Fusion360/FINAL_WORKFLOW_Drafting_2D_TechDraw_MCP_FreeCAD.md
---

# Guide Complet — PhysCAD (Acquisition, MCP & Évaluation D-Bot)

> **Acquisition enregistrée le 18 décembre 2026** — **PhysCAD seul (`49,99 USD`, licence perpétuelle)**, actif en version **`v0.9.47`** (24/12/2026) sur **`MacBook Pro M1 Max 64 Go`** (et éventuellement en comparaison sur PC Windows).  
> **Règle de sécurité (DevSecOps)** : ne **jamais** inscrire la clé de licence, le fichier `.physcadlic` ni le reçu de commande dans ce dossier ou dans Git. Conserver la clé dans un gestionnaire de mots de passe et les installeurs hors dépôt Git.

## 📑 Sommaire

- [**1. Fiche d'Acquisition & Conditions de Licence**](#1-fiche-dacquisition--conditions-de-licence)
- [**2. Positionnement & Comparatif Synthétique**](#2-positionnement--comparatif-synthétique)
- [**3. Installation, Sauvegarde Souveraine & Matériaux**](#3-installation-sauvegarde-souveraine--matériaux)
  - [3.1 Installation macOS & Archivage Hors Git](#31-installation-macos--archivage-hors-git)
  - [3.2 Matériaux, Masses, Inertie & BOM](#32-matériaux-masses-inertie--bom)
- [**4. Serveur MCP Intégré & Mode Headless**](#4-serveur-mcp-intégré--mode-headless)
  - [4.1 Activation & Configuration Client MCP](#41-activation--configuration-client-mcp)
  - [4.2 Périmètre Fonctionnel & Sécurité](#42-périmètre-fonctionnel--sécurité)
  - [4.3 Proxy MCP Filtré & Intégration Kilo Code (64K)](#43-proxy-mcp-filtré--intégration-kilo-code-64k)
- [**5. Workflow Souverain D-Bot (3 Couches)**](#5-workflow-souverain-d-bot-3-couches)
  - [5.1 Architecture Modulaire Multi-Fichiers & Export URDF / MJCF](#51-architecture-modulaire-multi-fichiers--export-urdf--mjcf)
- [**6. Protocole d'Évaluation sous 30 Jours (avant le 17/01/2027)**](#6-protocole-dévaluation-sous-30-jours-avant-le-17012027)
- [**7. Note Complémentaire sur PCBPA**](#7-note-complémentaire-sur-pcbpa)
- [**8. Liens & Références**](#8-liens--références)

---

## 1. Fiche d'Acquisition & Conditions de Licence

| Champ | Valeur |
| :--- | :--- |
| **Logiciel** | **PhysCAD** (Physics Anonymous LLC — Orlando, Floride, développeur solo) |
| **Date d'achat** | **`18/12/2026`** |
| **Formule retenue** | **PhysCAD seul** — **`49,99 USD`** (paiement unique, perpétuel, zéro abonnement) |
| **Version de référence** | **`v0.9.47`** (24/12/2026) — `WebGPU` actif, `PhysFillet` hors Labs, `Edit in Place` sur pièces liées, correctif position/couleur MCP, `model_fold` / `tool_fold` (`667` outils) |
| **Postes autorisés** | **`3` machines simultanément**, tout OS (macOS, Windows, Linux) |
| **Période de mises à jour** | **`12` mois inclus** (jusqu'au **`18/12/2027`**), optionnels ensuite ; la version acquise fonctionne à vie |
| **Activation & vie privée** | 1 vérification unique en ligne (ou offline via `.physcadlic`) · **0 cloud · 0 télémétrie · 0 pub** |
| **Fenêtre de remboursement** | **`30` jours** (jusqu'au **`17/01/2027`**, sur demande à `support@physcad.io`) |
| **Écosystème compagnon** | `PCBPA` (PCB/EDA) disponible ultérieurement à **`-50 %` (`24,99 USD`)** pour tout détenteur de PhysCAD |

> [!IMPORTANT]
> **Droit de sauvegarde contractuel (§2(b) des conditions)** : la licence autorise explicitement la conservation d'une **copie de sauvegarde personnelle des installeurs**. Télécharger et archiver les binaires macOS (et Windows si utilisé) sur stockage externe hors Git à chaque jalon majeur.

---

## 2. Positionnement & Comparatif Synthétique

Points clés retenus lors de l'évaluation du `18/12/2026` (détails issus de `physcad.io/release-notes`, `guide`, `plugin-guide`, `legal`) :

* **Noyau géométrique réel** : **Open CASCADE (OCCT)** compilé en **natif multi-cœurs** par défaut (avec repli automatique WebAssembly), et non un noyau B-Rep immature.
* **Import direct** : `.f3d` / `.f3z` (Fusion 360, **hors Labs depuis `v0.9.42`** + add-in Fusion), `.FCStd` (FreeCAD), `STEP AP242` jusqu'à `700 Mo` en multi-cœurs (avec cache, noms, couleurs par face, matériaux DIN EN 10027-2, reconnaissance des perçages `Hole`), `IGES`, `BREP`, `STL/OBJ/3MF/GLB/GLTF/BLEND`.
* **Timeline hybride** : vraie **timeline paramétrique** (marqueur de rollback, `Roll Back & Edit`, groupes, verrouillage, `Suppress`, conservation des fonctions en échec en point rouge, diagnostic visuel en pointillé rouge sur arête perdue, paramètres `fx` conditionnels) **combinée** à la modélisation directe (`Push/Pull`, `Move Feature`) sur corps importés.
* **Tôlerie, assemblages, plans & FAO** : tôlerie complète (K-factor, dépliage animé, `DXF/STEP` à plat), assemblages/joints en un fichier, recherche `McMaster-Carr`, plans 2D ISO 1 clic (`PDF/SVG/DXF`), FAO CNC complète (2D/3D Adaptive Flow, 4e axe, thread mills, `PostMaker`, simulation isolée).
* **Module FEA intégré (`Ryan's PhysAN`)** : études structurelles et thermiques natives multi-cœurs (depuis `v0.9.28`, 03/12/2026) — **à utiliser uniquement en pré-dimensionnement rapide** tant qu'il n'est pas recoupé face à `CalculiX`.
* **Risques & limites à maîtriser** :
  * **Développeur unique (*bus factor = 1*)** et format natif **`.physcad` propriétaire/fermé**.
  * Branche **`v0.9.x` en stabilisation rapide** (correctifs quotidiens, plus fréquents sur Windows que sur macOS).

| Outil | Rôle dans D-Bot | Coût / Licence | Noyau & statut |
| :--- | :--- | :--- | :--- |
| **PhysCAD (`v0.9.47`)** | Atelier CAO/FAO rapide local, plans ISO/GD&T, MCP `--headless` (`667` outils) | **`49,99 USD` unique** (propriétaire, local) | OCCT natif multi-cœurs — **en évaluation** |
| **FreeCAD (`26.3.0`)** | **FEA certifiée (`CalculiX 2.23` / `Gmsh 4.15.2`)** & **TechDraw ISO automatisé** | Gratuit (LGPL, open-source) | OCCT — **référence souveraine** |
| **Fusion 360** | Assemblage maître **`Torse-123 v54` (`642` instances)** | Abo ou hobby limité (cloud) | Commercial — **conservé jusqu'au gel V1** |
| **SolidCraft + CamCraft + FieldCraft** | Pile open-source Rust future (CAO + FAO + FEA) | Gratuit (Apache-2.0) | `SolidCore` / `Flecs` — **veille 2027-2028** |

---

## 3. Installation, Sauvegarde Souveraine & Matériaux

### 3.1 Installation macOS & Archivage Hors Git

1. Télécharger l'installeur depuis [`physcad.io/download`](https://physcad.io/download) avec la clé reçue par e-mail (uniquement sur machine de confiance).
2. **Archivage hors Git** : copier le `.dmg` macOS (et, si besoin, l'installeur Windows) dans un dossier de sauvegarde locale externe (ex. volume de backup ou disque atelier dédié), **jamais dans ce dépôt Documentation**.
3. Activer la licence (en ligne une seule fois, ou via `physcad.io/activate-offline` -> `.physcadlic` pour poste isolé).
4. **Réglages initiaux recommandés pour D-Bot** :
   * `Preferences -> General` : noyau **Native** activé (WebAssembly en repli), unités **mm** (`metric`), numéros matériaux **DIN EN 10027-2** si utiles.
   * `Preferences -> Navigation` / `Keyboard` : profil **Fusion 360** pour une prise en main immédiate.
   * `Preferences -> Save` : activer le cache de reconstruction rapide (*builds for fast opening*).

### 3.2 Matériaux, Masses, Inertie & BOM

* **Matériaux personnalisés (`Material Editor`)** : créer les matériaux calibrés D-Bot (notamment **`PA12-CF` FDM** avec densité apparente calibrée, `Alu 7075-T6`, `Alu 6060-T6`, `TPU 95A`) — sauvegardés dans le fichier `.physcad` et exportés dans les `STEP`.
* **Propriétés physiques (`Inspect body and component`)** : volume, surface, masse, **centre de masse (CoM)** avec repère persistant, **moments d'inertie** (`v0.9.32`), boîte englobante (*bounding box*).
* **BOM (`v0.9.34`)** : vues *structurée / plate / top level*, colonnes `Mass`, `Total mass`, ligne `Total`, **export CSV / Excel** exploitable pour recouper avec `AUDIT_METROLOGIQUE_Torse_et_Bassin.json`.
* **Point à vérifier en test** : existence d'une surcharge directe de masse (*Mass Override*) pour moteurs (`RS-04`, `RS-06`) et batteries ; à défaut, créer un matériau dédié de densité `rho = masse_reelle / volume_CAO`.

---

## 4. Serveur MCP Intégré & Mode Headless

### 4.1 Activation & Configuration Client MCP

D'après la documentation officielle (`physcad.io/guide`) :

1. Ouvrir `Preferences -> AI` et activer **`MCP server`**.
2. Adresse locale par défaut (port modifiable dans `Preferences`) :

```text
http://127.0.0.1:47173/mcp
```

3. Copier les lignes de configuration prêtes à l'emploi depuis `Preferences -> AI` vers le client MCP souhaité (Claude Code, Claude Desktop, Codex, ou intégration Antigravity).
4. **Mode sans fenêtre (`--headless`)** — idéal pour exports en lot, CI géométrique et pilotage agentique en tâche de fond (exige une licence active sur le poste, jusqu'à `app_quit`) :

```bash
--headless --mcp-port 47173 --open chemin/vers/modele.physcad
```

### 4.2 Périmètre Fonctionnel & Sécurité

* **Exposition directe du moteur** (les outils MCP correspondent aux commandes internes documentées dans `plugin-guide`) :
  * **Modélisation & esquisses** : `sketch_create` (y compris `wrapMode: "unroll"`), `model.box`, `model.extrude`, fonctions paramétriques, `Parent joints`, rebuild groupé.
  * **Inspection & vision** : lecture du document/sélection, inspection filtrée de corps/composants, mesure, et inspection visuelle (*« look at the model »*).
  * **FAO / CAM, export & animation** : `cam.*`, `cam.post` (écrit sur disque ou paginé), exports `STEP / STL / 3MF / DXF / SVG`, `anim.get / set / key / seek / play` et `anim.export`.
* **Sécurité & hygiène LLM** :
  * Accès **strictement limité aux dossiers approuvés explicitement** par l'utilisateur dans la fenêtre principale.
  * **1 commande = 1 étape `Undo`** nommée.
  * Réponses raccourcies et filtrables pour préserver le contexte LLM.

### 4.3 Proxy MCP Filtré & Intégration Kilo Code (64K)

**Constat mesuré en direct sur `PhysCAD v0.9.45` puis confirmé en `v0.9.47` (`127.0.0.1:47173`)** : le serveur MCP natif expose **`667` outils** (`+2` en `v0.9.47` : `model_fold`, `tool_fold`), soit **`581 079` octets** de schémas JSON mesurés en `v0.9.45` (`~145 269 à 176 084` tokens **avant** le premier prompt). Cette masse dépasse largement la fenêtre **`65 536` tokens (`64K`)** configurée dans [kilo.jsonc](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/.kilo/kilo.jsonc) et pénalise le prefill local sur M1 Max.

Le proxy stdio souverain [physcad_mcp_proxy.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/scripts/physcad_bridge/physcad_mcp_proxy.py) (stdlib + `mcp_client.py`, SAST & secrets `PASSED`) découpe ce catalogue en **5 profils métier** complétés par `2` micro méta-outils (`proxy_search_tools` et `proxy_call_tool`, désactivables via `--no-fallback`) :

| Profil proxy | Outils exposés *(dont 2 méta-outils)* | Taille JSON | Tokens estimés | Réduction |
| :--- | :---: | :---: | :---: | :---: |
| **`design_lite`** | `32` | `40 332` octets | **`~10 083 à 12 221`** | **`14.4x`** |
| **`design`** | `49` | `65 754` octets | **`~16 438 à 19 925`** | **`8.8x`** |
| **`drawing`** | `28` | `43 634` octets | **`~10 908 à 13 222`** | **`13.3x`** |
| **`cam`** | `30` | `34 905` octets | **`~8 726 à 10 577`** | **`16.6x`** |
| **`timeline_export`** | `21` | `18 422` octets | **`~4 605 à 5 582`** | **`31.5x`** |

**Intégration active dans Kilo Code ([kilo.jsonc](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/.kilo/kilo.jsonc) + [AGENTS_KILO.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/.kilo/AGENTS_KILO.md))** :
- Blocage global par défaut (`"physcad-*": "deny"`, `"physcad_*": "deny"`) : **`0` token** PhysCAD sur les sessions code, RAG et documentation.
- **4 agents primaires dédiés** (`ollama/qwen4:35b-a3b-kilo`, `temperature: 0.2`, `dbot-rag` actif, `dbot-web` coupé ; *`ollama/muse-glimmer-1.5:30b-nvfp4` volontairement non ajouté*) :
  * **`cad`** -> `physcad-design` | `variant: "medium"` | `"ask"` sur `model_remove` et `timeline_delete`.
  * **`cad-lite`** -> `physcad-design-lite` | `variant: "low"` *(bascule manuelle possible vers `gemma4:26b-kilo`)* | `"ask"` sur `timeline_delete`.
  * **`cad-drawing`** -> `physcad-drawing` | `variant: "medium"` *(coupes, détails, GD&T ASME Y14.5, ISO 1302, export PDF/SVG/DXF)*.
  * **`cad-cam`** -> `physcad-cam` | `variant: "medium"` | `"ask"` sur `cam_post` avant génération de G-code `NestWorks C500`.

**Extractibilité souveraine de la timeline (vérifiée en direct)** : PhysCAD expose en lecture **`document_getJson`** (arbre `.physcad` complet en JSON), **`document_get`**, **`sketch_get`** (repère, entités et profils fermés), **`parameters_list` / `parameters_export`** (JSON/CSV) et `14` outils `timeline_*`. Combiné à l'export **`STEP / BREP`** (même noyau OpenCASCADE que `FreeCAD 26.3`), chaque pièce native peut être archivée sans verrouillage éditeur.

---

## 5. Workflow Souverain D-Bot (3 Couches)

Pour profiter de la rapidité de PhysCAD sans aucun verrouillage éditeur :

1. **Couche 1 — Vérité terrain éternelle (formats ouverts dans Git / `Exports_CAO_DBot`)** :
   * `STEP AP242` (noms, couleurs, matériaux), `3MF/STL`, `DXF/SVG` (plans ISO), `AUDIT_METROLOGIQUE_*.json`, `.FCStd` et fichiers `.inp` CalculiX pour les pièces critiques.
2. **Couche 2 — Atelier CAO / FAO rapide (local sur Mac)** :
   * **Fusion 360** conserve le maître `Torse-123 v54` tant que la validation prototype V1 est en cours.
   * **PhysCAD** est utilisé en parallèle sur les nouvelles platines/pièces `PA12-CF` et la FAO CNC, avec **export `STEP` systématique** à chaque jalon vers `Exports_CAO_DBot`.
3. **Couche 3 — Certification FEA & plans normés** :
   * **FreeCAD (`FEM / CalculiX` + `mcp_techdraw_workflow.py`)** consomme les `STEP` neutres (seule référence retenue pour valider `Sf`, déplacements et plans ISO 5457/7200). `PhysAN` sert uniquement de vérification rapide préalable.

### 5.1 Architecture Modulaire Multi-Fichiers & Export URDF / MJCF

> **Décision d'architecture (`25/12/2026`)** : **ne jamais modéliser l'intégralité du robot D-Bot (torse + bassin + 2 bras + 2 mains + 2 jambes + tête) dans un seul fichier `.physcad`.**

* **Limites techniques mesurées justifiant la modularité** :
  * **`Torse_Full_All_Master.physcad`** pèse déjà **`177,33 MiB`** (`443` `featureGroups`, `1 527` fonctions, `5 871` formes OCCT, `~0,9–1,2 s` de rebuild par édition et `~51 s` pour supprimer un lien) alors qu'il ne contient **ni bras, ni jambes, ni tête**.
  * **Plafond dur JSON V8/Electron (`~512 MiB`)** : déjà atteint et bloquant lors du test `neck_head_assembly` (`550,9 Mo`).
  * **Duplication interne du cache `pack`** : même pour des instances liées à un même fichier (ex. `4x RS04`), PhysCAD met en cache un `pack` géométrique par instance dans le `.physcad` maître (`152,48 -> 177,33 MiB` après passage aux `6` moteurs officiels liés).
  * **Projection robot complet** : `2` bras + `2` mains + `2` jambes + `1` tête représentent `~20+` moteurs RobStride supplémentaires (`~+110 MiB` rien qu'en `pack` moteurs) plus structures, roulements, visserie, capteurs et carénages, soit **`~500–750 MiB`** en fichier unique (lenteurs sévères voire impossibilité d'ouverture).

* **Découpage cible recommandé (`1` sous-ensemble = `1` fichier maître)** :

| Fichier / Dossier | Périmètre | Remarque |
| :--- | :--- | :--- |
| **`Torse_Full_All_Master.physcad`** | Torse, bassin, `EL05` cou, `2x RS04` épaules, `RS06` waist, `2x RS04` hanches, électronique interne | **Actif (`177,33 MiB`, `0` erreur)** — ne relier ici que les interfaces mécaniques |
| **`Bras_Droit_Master.physcad`** *(+ symétrie G)* | Chaîne cinématique bras complet (`RS03`/`RS02`/`RS01`/`RS00`, platines, câblage) | Fichier isolé et rapide |
| **`Main_Master.physcad`** | Mécanique main dextre (`Dynamixel` + capteurs `eFlesh`) | Réutilisé D/G |
| **`Jambe_Droite_Master.physcad`** *(+ symétrie G)* | Cuisse, genou, tibia, cheville, pied (`RS04`/`RS03`/`RS02`) | Fichier isolé et rapide |
| **`Tete_Cou_Master.physcad`** | Structure tête, `OAK-D Pro`, `ReSpeaker`, habillage | Référence interface `EL05` |
| **`_Bibliotheque_Moteurs_RobStride/`** | `8 / 8` STEPs OEM officiels calibrés (`EL05`, `RS00`–`RS04`, `RS06`, `RS10`) | **Actif** — option future `RS04_Light` (`1` solide au lieu de `98` corps) |
| **`Robot_Complet_Proxy.physcad`** *(optionnel)* | Enveloppes simplifiées / maillages décimés de chaque sous-ensemble | **`< 20 MiB`** — contrôle global posture, encombrement et CoM |

* **Avantages directs pour l'export URDF / MJCF (`ROS 2` & `MuJoCo`)** :
  * **Découpage naturel par *link* rigide** : un URDF/MJCF n'a pas besoin de `2 000` vis ni de moteurs en `98` corps, mais de **maillages visuels décimés** (`STL/OBJ/GLB`) et de **primitives de collision simples** (boîtes, cylindres, capsules, coques convexes) par corps cinématique (`torso_link`, `upper_arm_link`, `forearm_link`, `thigh_link`, `shin_link`, `foot_link`).
  * **Inerties exactes automatisables** : l'outil MCP `inspect_body` de PhysCAD expose directement `mass`, `centerOfMass` et le **tenseur d'inertie complet `inertia`**, permettant d'alimenter les balises `<inertial>` de chaque *link*.
  * **Pipeline `xacro` / `MJCF` modulaire** : chaque sous-ensemble dispose de son fichier propre (`bras.urdf.xacro`, `jambe.urdf.xacro`, `tete.urdf.xacro`) ; modifier une pièce sur un avant-bras ne nécessite de ré-exporter que ce sous-ensemble sans rouvrir ni recharger le reste du robot.

* **Validations CAO `editInPlace` enregistrées (`25/12/2026`)** :
  * `Support_RSD30L5_5V_PA12CF_729da5e8.physcad` (`38,99 g`, `valid: True`) : élargissement de l'encoche basse **`+0,45 mm`** (`0,0000 -> 0,3744 mm` de jeu FDM face à `Support Batterie Central`), rebouchage des `2` anciens avant-trous `D4184` erronés et perçage des `2` nouveaux avant-trous `M2.5` (`Ø 2,1 mm`) alignés sur le PCB `D4184_Torso` (`f5111.72` / `f5111.73` déplacées, jeu borniers `3,73 / 8,70 mm`), plus **`4` nervures `PA12-CF` (`2,20 mm`) et `4` tampons `TPU 95A` (`1,70 mm`, précontrainte `0,20 mm`)** pour caler `Panier_Batterie_Droit` et `Panier_Batterie_Gauche` tout en préservant **`91,6 %`** de la lame d'air de `3,70 mm`.

---

## 6. Protocole d'Évaluation sous 30 Jours (avant le `17/01/2027`)

### Constats réels enregistrés (tests 18-23/12/2026)

* **Test `.f3z` direct (`Torse-version-obsolete-092026.f3z`, `v0.9.42`)** : `3 / 299` corps reconstruits avec historique complet (`+ 3` partiels), `183` solides, `116` surfaces ; moteur `OpenCascade (native)` à **`36,6 ms`** de régénération (`10` threads M1 Max, `2 150` formes live).
* **Test add-in officiel `PhysCADExport` (`neck_head_assembly`, `hidden: true`)** :
  1. **Plafond `~512 MiB` JSON V8** : export monolithique de `550,9 Mo` (`json.dumps(..., indent=1)`) impossible à ouvrir dans Electron/V8.
  2. **Bug de langue** : `687 / 687` occurrences `'Acier'` non mappées par `mapping.py`.
  3. **Joints non transférés** : `collect.py` liste `allJoints / allAsBuiltJoints / allRigidGroups` dans le rapport uniquement.
  4. **Pas de bouton Annuler** dans la barre `_Progress` (export `32 min`, nécessité de `Force Quit` + purge `394 Mo` dans `/var/folders/.../T/physcad-export-*`).
* **Solution retenue — Pont modulaire `Code/scripts/physcad_bridge/`** :
  1. Script Fusion `Code/scripts/fusion360/ExportFusionModularToPhysCAD/` (symlinké dans `API/Scripts/`) -> exporte `STEP AP242` unitaires dédupliqués, archives natives `.f3d` unitaires (pièces maison) et `manifest_fusion.json` (matrices `4x4`, matériaux FR -> EN et `PA12-CF` FDM calibrés **par corps**, visibilité par corps et par occurrence, joints, `rigidGroups`) dans `~/Documents/PhysCAD/D-Bot/<slice>/`.
     * Mode **`Torse_Full_All`** (`full_all`, Option A validée le `24/12/2026`) : inclut les occurrences et corps masqués grâce au basculement temporaire `try/finally` de `occ.isLightBulbOn`, des parents (`assemblyContext`), de `comp.isBodiesFolderLightBulbOn` et de `body.isLightBulbOn`.
  2. Assemblage MCP lié avec simplification optionnelle de la visserie lourde (`--simplify-fasteners` : cylindres/bagues à masse et hauteur exactes, `~4-8 Ko` au lieu de `1,3-9,0 Mo`), renommage des corps Fusion via `bodyProps[bid]["name"]`, matériaux par corps et `retry` automatique sur timeout transitoire :

```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/scripts/physcad_bridge/02_assemble_physcad_mcp.py" --manifest "/Users/davidsergent/Documents/PhysCAD/D-Bot/Torse_Full_All/manifest_fusion.json" --simplify-fasteners
```

  3. Audit de parité automatique (`03_verify_parity.py`) -> génère `parity_report.md` (avec **`14 / 14`** tests unitaires `test_bridge_unit.py` OK).
  4. **Organisation, renommage & bibliothèque moteurs officielle (`24/12/2026`)** :
     * `04_organize_browser.py` : range les `650` occurrences dans **`11` dossiers racines** (`28` dossiers au total, `PROXIMITY_MAX_MM = 65.0`, règle `ceinture` prioritaire -> `0` vis non rattachée, `0` dossier vide).
     * `05_rename_clean.py` : renomme `650 / 650` composants (`0` suffixe hexadécimal résiduel, accents Fusion restaurés, `(Miroir)`, références McMaster `[91292A122]` préservées) et regroupe les `213` sous-pièces moteurs dans `6` sous-dossiers `Moteur_*`.
     * `06_build_robstride_library.py` (`--skip-existing --no-inspect`) : crée la bibliothèque partagée **`~/Documents/PhysCAD/D-Bot/_Bibliotheque_Moteurs_RobStride/`** contenant les **`8 / 8` STEPs officiels constructeur** (`EL05`, `RS00`, `RS01`, `RS02`, `RS03`, `RS04`, `RS06`, `RS10`, sources copiées dans `_step_sources/`, `catalog.json`).
     * `07_swap_motors.py` (`--dry-run` / `--apply`) : remplace les `213` sous-pièces moteurs, les `8` joints 100 % internes moteurs (dont `Rigide 211` orphelin) et les `58` fonctions `move` orphelines sur suffixes `.0` par **`6` instances liées officielles** calibrées en masse via volumes solides `freecadcmd` (`EL05` `228,46 g`, `RS04` `1 559,43 g`, `RS06` `550,97 g`) et alignées par rotations physiques `det = +1` (`<= 0,0001 mm` ; les `4` `RS04` partagent un seul fichier unique `RS04_RobStride.physcad`).
     * **État final vérifié de `Torse_Full_All_Master.physcad`** : **`177,33 MiB`** *(cache `pack` embarqué par lien)*, **`443` `featureGroups`**, **`1 527` fonctions**, **`183` joints structurels intacts**, **`34` dossiers (`0` vide)**, **`0` erreur timeline**, **`0` référence de joint cassée** (sauvegarde `.bak_before_official_motors` conservée).
* **Résultats réels de migration `Torse-123 v54_assainissement` (`23-24/12/2026`)** :

| Indicateur | Pilote (`Waist_Colonne`) | `Torse_Full_Visible` | **`Torse_Full_All` (Option A)** |
| :--- | :---: | :---: | :---: |
| **Composants uniques / Occurrences** | `18 / 31` | `227 / 649` | **`228 / 650`** *(dont masqués)* |
| **Taille Master (`.physcad`)** | `8,6 MiB` | `496,41 MiB` *(proche `~512 MiB`)* | **`152,48 MiB`** *(`-69 %`)* |
| **Durée assemblage MCP** | `26 s` | `40 min 56 s` | **`31 min 11 s`** |
| **Erreurs d'import / Visserie simplifiée** | `0 / 0` | `7 / 0` *(vis RS-04)* | **`0 / 39`** |
| **Timelines `.f3d` conservées** | `0` | `12` | **`12`** |
| **Corps renommés (noms Fusion)** | `0` | `0` *(horodatages STEP)* | **`750`** |
| **RigidGroups / Joints en RigidGroup** | `2 / 2` | `7 / 8` · `181 / 182` | **`8 / 8` · `182 / 183`** |
| **Masse Fusion / PhysCAD** | `1 675,22 / 1 675,25 g` | `16 757,72 / 16 700,51 g` | **`18 111,97 / 17 458,92 g`** *(`+0,07 %` hors `Torse_Haut_C1`)* |
| **Moteur OCCT (`10` threads)** | `8,1 ms` (`250` shapes) | `720,5 ms` (`5 239` shapes) | **`891,8-1 216,8 ms`** (`5 871` shapes) |

  * **Vérifications notables (`Torse_Full_All`)** :
    * `Plastron_Ventral_Torse` : **`6 / 6` corps** présents et nommés (`Torse_Haut_C2`, `Torse bassin`, `ceinture` visibles ; `Torse droit`, `Torse gauche`, `Torse_Haut_C1` masqués) avec bi-matériau **`PA12-CF` (`0,70 g/cm3`) + `Aluminium 7075` (`2,81 g/cm3`)** sur `ceinture` (`45,31 g`).
    * `Chassis_Structurel_Bassin_Last` : **`2 / 2` corps** récupérés et affichés (`Coque_Bassin_Avant` `269` faces, `Coque_Bassin_Arriere` `308` faces, `+551,52 g`) après correction du basculement de `occ.isLightBulbOn` et suppression de l'ancien doublon vide `f1457` (`0` lien obsolète sur `650`).
    * **Limites STEP/OCCT connues** : `Torse_Haut_C1` (`494` faces, masqué, `665,67 g`) et `Carenage_Dorsal_Arriere` (`0` `MANIFOLD_SOLID_BREP` exporté par Fusion) sont importés en surface ouverte (`volume = 0` pour `Torse_Haut_C1`), et `Carenage_Pectoral_Avant` (`624` surfaces B-spline) présente `-11,42 %` de volume intégré par OCCT.
    * **Points opérationnels MCP observés** : `timeline_deleteLinkedFile` sur un assemblage de `650` instances déclenche un rebuild complet (`~51 s`, timeout HTTP possible alors que l'opération aboutit) ; fermer ou redémarrer PhysCAD après une phase d'import libère les `~11 Go` de RAM retenus par les onglets temporaires ; en `v0.9.47`, `inspect_centerOfMass` bloque `PhysCAD Helper` à `100 % CPU` sur les STEPs officiels multi-surfaces (`EL05.stp`, `RS04.stp` — contourné proprement par `--no-inspect` + volumes `freecadcmd`), `document_checkLinks` retourne `0` entrée malgré les `6` liens présents dans le JSON, et la mise à jour auto Squirrel/ShipIt `0.9.45 -> 0.9.47` a nécessité une installation manuelle vérifiée (`SHA-512` + `codesign`).

### Checklist de test sous 30 jours

- [ ] **Test 1 — Import unitaire `.f3d`** : ouvrir une pièce usinée certifiée (ex. `Bride Epaule v87.f3d`), vérifier la timeline reconstruite, les cotes, le volume et la masse face à `AUDIT_METROLOGIQUE_Torse_et_Bassin.json`.
- [ ] **Test 2 — Import sous-assemblage lié `.f3z` / `STEP`** : tester un sous-assemblage D-Bot représentatif (et si possible un export `STEP` complet de `Torse-123`) — relever le temps d'ouverture, la RAM utilisée sur `M1 Max 64 Go`, la tenue des noms/couleurs/joints et la stabilité des éditions directes.
- [ ] **Test 3 — Modélisation native d'une nouvelle platine `PA12-CF`** : ex. `Platine_Dos_Jetson` ou `Support_Spresense` (voir `STUDY_Implantation_Interne_et_Ventilation_Torse_D-Bot.md`), paramétrée (`fx`), export `3MF` vers slicer et `STEP` vers Fusion/FreeCAD.
- [ ] **Test 4 — Serveur MCP & `--headless`** : *(avancement `24/12/2026` : `http://127.0.0.1:47173/mcp` actif en `v0.9.47`, `667` outils inventoriés, `document_getJson` / `sketch_get` / `parameters_export` / suite `drawing_*` confirmés, proxy `physcad_mcp_proxy.py` déployé dans Kilo)* — reste à vérifier la présence des **moments d'inertie** en JSON, la création/export d'une pièce simple en `1` commande Undo et le test A/B de *generative drafting* face à `FreeCAD 26.3` TechDraw (`Waist_Plate` ou `Bride_d'epaule_RS-04`).
- [ ] **Test 5 — Boucle FEA** : comparer un pré-calcul **`PhysAN`** sur une pièce simple face à **FreeCAD `CalculiX`** (vérifier conditions limites, maillage, unités et support éventuel de matériaux anisotropes/orthotropes).
- [ ] **Test 6 — Comparaison Windows *(optionnelle)*** : installer sur un poste Windows avec la même clé (3 postes inclus) et chronométrer l'ouverture du même `.f3z` / `.step` face au MacBook Pro M1 Max.
- [ ] **Test 7 — Sauvegarde souveraine** : vérifier la sauvegarde locale hors Git du `.dmg` et la procédure de désactivation/réactivation de licence.

---

## 7. Note Complémentaire sur PCBPA

* **Statut** : **non acheté** le `18/12/2026` — **`KiCad`** couvre gratuitement et en 100 % open-source les besoins PCB actuels de D-Bot (dont la mini-carte sécurité `Spresense` `15k/1k + Zener + D4184 + D10`).
* **Rappel tarifaire** : en tant que propriétaire d'une licence PhysCAD, **`PCBPA` (`v1.1.7`, analyses DC / chute de tension `mV`, `A/mm2` IPC-2221, thermique transitoire, estimation EMI FCC Class B, import libs KiCad/Eagle, SPICE et MCP)** reste accessible à **`24,99 USD` (`-50 %`)** sans pénalité financière si un besoin fort courant `48 V` / routage rapide apparaît plus tard.

---

## 8. Liens & Références

* Site officiel : [`https://physcad.io`](https://physcad.io)
* Release Notes : [`https://physcad.io/release-notes`](https://physcad.io/release-notes)
* Guide utilisateur (MCP, Import/Export, Timeline, Matériaux) : [`https://physcad.io/guide`](https://physcad.io/guide)
* Guide Plugins / Commandes MCP : [`https://physcad.io/plugin-guide/index.html`](https://physcad.io/plugin-guide/index.html)
* Licence & confidentialité : [`https://physcad.io/legal`](https://physcad.io/legal)
* Documentation D-Bot connexe :
  * [GUIDE_Sauvegarde_Souveraine_Fusion360_vers_FreeCAD.md](../Export_CAO/GUIDE_Sauvegarde_Souveraine_Fusion360_vers_FreeCAD.md)
  * [GUIDE_COMPLET_Ecosysteme_MCP_Robotique_CAO_FEA_D-Bot.md](../MCP_Fusion360/GUIDE_COMPLET_Ecosysteme_MCP_Robotique_CAO_FEA_D-Bot.md)
  * [FINAL_WORKFLOW_Drafting_2D_TechDraw_MCP_FreeCAD.md](../MCP_Fusion360/FINAL_WORKFLOW_Drafting_2D_TechDraw_MCP_FreeCAD.md)
  * [STUDY_Implantation_Interne_et_Ventilation_Torse_D-Bot.md](../../../01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Implantation_Interne_et_Ventilation_Torse_D-Bot.md)
