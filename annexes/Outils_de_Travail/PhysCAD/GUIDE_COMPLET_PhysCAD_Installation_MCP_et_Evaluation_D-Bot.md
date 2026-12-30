---
type: guide
title: Guide Complet — PhysCAD (Acquisition, Installation, MCP & Évaluation D-Bot)
subsystem: Outils_de_Travail
status: active
superseded_by: ""
updated: 2026-12-30
depends_on:
  - ../Export_CAO/GUIDE_Sauvegarde_Souveraine_Fusion360_vers_FreeCAD.md
  - ../MCP_Fusion360/GUIDE_COMPLET_Ecosysteme_MCP_Robotique_CAO_FEA_D-Bot.md
  - ../MCP_Fusion360/FINAL_WORKFLOW_Drafting_2D_TechDraw_MCP_FreeCAD.md
---

# Guide Complet — PhysCAD (Acquisition, MCP & Évaluation D-Bot)

> **Acquisition enregistrée le 18 décembre 2026** — **PhysCAD seul (`49,99 USD`, licence perpétuelle)**, actif en version **`v0.9.52`** (30/12/2026) sur **`MacBook Pro M1 Max 64 Go`** (et éventuellement en comparaison sur PC Windows).  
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
  - [4.3 Proxy MCP Filtré & Intégration Kilo Code (64K / 128K)](#43-proxy-mcp-filtré--intégration-kilo-code-64k--128k)
- [**5. Workflow Souverain D-Bot (3 Couches)**](#5-workflow-souverain-d-bot-3-couches)
  - [5.1 Architecture Modulaire Multi-Fichiers & Export URDF / MJCF](#51-architecture-modulaire-multi-fichiers--export-urdf--mjcf)
  - [5.2 Versioning & Sauvegarde Souveraine (restic + Jalons ZIP + PhysCAD.app)](#52-versioning--sauvegarde-souveraine-restic--jalons-zip--physcadapp)
  - [5.3 Generative Drafting 2D ISO & Comparatif A/B vs FreeCAD TechDraw](#53-generative-drafting-2d-iso--comparatif-ab-vs-freecad-techdraw)
  - [5.4 Stratégie FEA Progressive et Pont IA Direct](#54-stratégie-fea-progressive-et-pont-ia-direct)
  - [5.5 Intégration Native avec D-Bot RAG UI (`rag_monitor_ui.py`)](#55-intégration-native-avec-d-bot-rag-ui-rag_monitor_uipy)
  - [5.6 Journal de Veille des Mises à Jour PhysCAD](#56-journal-de-veille-des-mises-à-jour-physcad)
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
| **Version de référence** | **`v0.9.48`** (26/12/2026) — assemblages liés sans rebuild des pièces inchangées, congés/chanfreins & motifs accélérés, CAM 4e axe / dents `Thread Mills` / MRR, `667` outils MCP |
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
| **PhysCAD (`v0.9.48`)** | **Outil CAO principal** (`Torse_Full_All_Master v58`, `17 707,58 g`, `899 / 905` inerties URDF), FAO CNC, plans ISO/GD&T, MCP `--headless` (`667` outils) | **`49,99 USD` unique** (propriétaire, local) | OCCT natif multi-cœurs — **principal actif** |
| **FreeCAD (`26.3.0`)** | **FEA certifiée (`CalculiX 2.23` / `Gmsh 4.15.2`)**, archive souveraine **`App::Link`** (`DBot_Torse_et_Bassin_Souverain.FCStd`, `50,16 Mo`) & repli TechDraw | Gratuit (LGPL, open-source) | OCCT — **référence souveraine** |
| **Fusion 360** | Assemblage historique de référence **`Torse-123 v54` (`642` instances)** | Abo ou hobby limité (cloud) | Commercial — **archive de référence** |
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

### 4.3 Proxy MCP Filtré & Intégration Kilo Code (64K / 128K)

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
- **4 agents primaires dédiés** (`temperature: 0.2`, `dbot-rag` actif, `dbot-web` coupé ; *`muse-glimmer-1.5` exclu après benchmark A/B `0/3` timeouts sur Ollama et Unsloth*) :
  * **`cad`** -> `physcad-design` | `unsloth-qwen4/unsloth/Qwen4-35B-A3B-GGUF` (`UD-Q4_K_XL`, `variant: "high"` — validé **`3/3`**, **`0/33` erreur MCP**, **`99,38 s` moy./tâche** via `13_bench_llm_physcad_mcp.py`, `27/12/2026`) | `"ask"` sur `model_remove` et `timeline_delete`.
  * **`cad-lite`** -> `physcad-design-lite` | `ollama/qwen4:35b-a3b-kilo` (`variant: "low"`, repli rapide sans Unsloth Studio ; *bascule manuelle possible vers `gemma4:26b-kilo` pour tâches triviales*) | `"ask"` sur `timeline_delete`.
  * **`cad-drawing`** -> `physcad-drawing` | `unsloth-qwen4/unsloth/Qwen4-35B-A3B-GGUF` (`variant: "high"`) *(coupes, détails, GD&T ASME Y14.5, ISO 1302, export PDF/SVG/DXF)*.
  * **`cad-cam`** -> `physcad-cam` | `unsloth-qwen4/unsloth/Qwen4-35B-A3B-GGUF` (`variant: "high"`) | `"ask"` sur `cam_post` avant génération de G-code `NestWorks C500`.
  * *Contexte `128K` & KV cache `q8_0` (`28/12/2026`)* : `unsloth/Qwen4-35B-A3B-GGUF` est configuré à **`limit.context: 131072`** (`128K`) dans [kilo.jsonc](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/.kilo/kilo.jsonc) et rechargé dans Unsloth Studio avec **`max_seq_length: 131072`** et **`cache_type_kv: "q8_0"`** (`max_context_length = 471 296`, `context_length_enforced: true`), afin d'absorber le prefill `physcad-design` + `dbot-rag` + traces `thinking: high` sur les grands assemblages (`Torse_Full_All_Master.physcad`). *Persistance* : fixer explicitement **Context Length = `131072`** et **KV Cache Type = `q8_0`** dans l'UI Unsloth Studio (`POST /v1/load` ne modifie que le processus `llama-server` courant, pas forcément le preset de `studio.db` ; par ailleurs `Code/rag/rag_studio_service.py` utilise `max_seq_length = 32768` par défaut lorsqu'il recharge Unsloth pour le RAG).
  * *Prérequis Unsloth Studio (`:8888/v1`)* : activer **`Model auto-switch`** dans `Settings > API`. En repli si Unsloth est fermé, `ollama/qwen4:35b-a3b-kilo` (`high`, `64K`) reste à `2/3` (`1/45` err MCP).

**Réglages de permissions Kilo Code (zéro invite intempestive sur `read` / scripts bridge)** :
- Dans **`~/.config/kilo/kilo.jsonc`** (global), placer **`"*": "ask"` en PREMIÈRE ligne** du bloc `"permission"` : dans Kilo Code / OpenCode, **la dernière règle correspondante l'emporte** — laisser `"*": "ask"` en fin de bloc écrase silencieusement `"read"`, `"glob"`, `"grep"`, `"list"` et `"external_directory"`.
- Conserver `"read"` au **format objet** dans les deux fichiers (global et `.kilo/kilo.jsonc`) : `{ "*": "allow", "*.env": "ask", "*.env.*": "ask", "*.env.example": "allow" }`.
- Autoriser `Code/scripts/physcad_bridge/*` dans `external_directory` de `~/.config/kilo/kilo.jsonc` (chemins macOS avec espaces échappés et non échappés).
- Conserver l'allowlist `permission.bash` en lecture seule (`grep`, `head`, `tail`, `cat`, `jq`, `wc`, `ls`, `rg`, `sed -n`, `find`, `"*": "ask"`).
- Après toute édition de `kilo.jsonc`, lancer **`Developer: Reload Window`** dans VS Code et ouvrir une **discussion neuve**.

**En-tête de prompt optimal obligatoire (à coller en tête de toute demande Kilo `cad`)** :
```text
Utilise directement /Users/Shared/Mon Google Drive Physique/Documentation/Code/scripts/physcad_bridge/mcp_client.py via /opt/homebrew/bin/python3.11 (ne lis aucun autre fichier .py du dossier).

Règles strictes d'exécution :
- Appels MCP PhysCAD (:47173) strictement séquentiels (jamais en parallèle).
- Interdiction absolue d'appeler inspect_body sur les moteurs RobStride liés (EL05, RS04, RS06).
- Ne jamais afficher document_get brut ni d'image base64 de view_capture dans le contexte : filtre en Python pour n'imprimer que les lignes utiles et enregistre toute capture PNG sur disque (/Users/davidsergent/Documents/PhysCAD/_Bench_MCP_Sandbox/, 800x600).
- Ne sauvegarde jamais le fichier .physcad sur disque (validation finale par Cmd+S / Cmd+Z).
- Signatures API PhysCAD v0.9.50 : material_set prend "bodies" (liste), component_update prend "id" + "patch": {"name": ...}, sketch_addRectangle prend "corner1"/"corner2".
- Termine par un contrôle timeline (0 erreur), inspect_body (valid == true, volume, masse) et un résumé court.
```

**Extractibilité souveraine de la timeline (vérifiée en direct)** : PhysCAD expose en lecture **`document_getJson`** (arbre `.physcad` complet en JSON), **`document_get`**, **`sketch_get`** (repère, entités et profils fermés), **`parameters_list` / `parameters_export`** (JSON/CSV) et `14` outils `timeline_*`. Combiné à l'export **`STEP / BREP`** (même noyau OpenCASCADE que `FreeCAD 26.3`), chaque pièce native peut être archivée sans verrouillage éditeur.

---

## 5. Workflow Souverain D-Bot (3 Couches)

Pour profiter de la rapidité de PhysCAD sans aucun verrouillage éditeur :

1. **Couche 1 — Vérité terrain éternelle (formats ouverts dans Git / `Exports_CAO_DBot`)** :
   * `STEP AP242` (noms, couleurs, matériaux), `3MF/STL`, `DXF/SVG` (plans ISO), `AUDIT_METROLOGIQUE_*.json`, `.FCStd` et fichiers `.inp` CalculiX pour les pièces critiques.
2. **Couche 2 — Atelier CAO / FAO principal (local sur Mac)** :
   * **PhysCAD (`v0.9.48`)** est désormais l'**outil CAO principal** de D-Bot (`Torse_Full_All_Master v58`, **`17 707,58 g`**, `441` `featureGroups`, `183` joints, sauvegardes `restic` **`d2f49f18`** + `v57.zip` **`114,06 MiB`**), avec **export `STEP` systématique** à chaque jalon vers `Exports_CAO_DBot_PhysCAD`.
   * **Fusion 360** est conservé en lecture seule comme **archive de référence** (`Torse-123 v54`, `18 111,96 g`) et pour ses captures FEA / pièces isolées historiques (`Exports_CAO_DBot`).
3. **Couche 3 — Plans d'atelier 2D, Certification FEA & Archives ouvertes** :
   * **PhysCAD (`drawing_*` MCP)** est privilégié en **première intention** pour générer rapidement les plans d'atelier 2D (ISO A3, coupes, GD&T, état de surface `Ra`, exports `PDF / SVG / DXF 1:1`, voir [Section 5.3](#53-generative-drafting-2d-iso--comparatif-ab-vs-freecad-techdraw)).
   * **FreeCAD (`FEM / CalculiX` + `mcp_techdraw_workflow.py` + `.FCStd` `App::Link`)** reste la référence 100 % open-source souveraine pour la certification FEA (seule référence retenue pour valider `Sf` et déplacements), l'archivage pérenne et le repli TechDraw, avec une **évolution cible vers le pont IA direct `PhysCAD MCP -> Gmsh -> CalculiX (ccx)` sans interface FreeCAD** (voir [Section 5.4](#54-stratégie-fea-progressive-et-pont-ia-direct)). `PhysAN` sert uniquement de vérification rapide préalable.

### 5.1 Architecture Modulaire Multi-Fichiers & Export URDF / MJCF

> **Décision d'architecture (`25/12/2026`)** : **ne jamais modéliser l'intégralité du robot D-Bot (torse + bassin + 2 bras + 2 mains + 2 jambes + tête) dans un seul fichier `.physcad`.**

* **Limites techniques mesurées justifiant la modularité** :
  * **`Torse_Full_All_Master.physcad`** pèse déjà **`177,33 MiB`** (`441` `featureGroups`, `1 527` fonctions, `5 871` formes OCCT, `~0,9–1,2 s` de rebuild par édition et `~51 s` pour supprimer un lien) alors qu'il ne contient **ni bras, ni jambes, ni tête**.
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
| **`Tete_Cou_Master.physcad`** | Tête & Cou V2 (`H2 1.08x` `PA12-CF` monobloc `f1605`, `Coque_Arriere` `f1609`, caches d'oreilles aimantés `8x S-03-01-N`, `8x CHC M3x10`, `OAK-D Pro`, `ReSpeaker XVF3800`, `4` cheminées `TPU 95A`, `100 % Alu 7075-T6`, `2x EL05`, `4x 6804-2RS`) | **Actif (`v2`, `PhysCAD 0.9.52`, `1 532.73 g` équipé CAO / `540.79 g` mobile Pitch, `0` erreur)** — `restic 2637a260` / `DBot_Tete_et_Cou_Souverain.FCStd` *(à rafraîchir)* |
| **`_Bibliotheque_Moteurs_RobStride/`** | `8 / 8` STEPs OEM officiels calibrés (`EL05`, `RS00`–`RS04`, `RS06`, `RS10`) | **Actif** — inclus dans `11_snapshot_physcad.py` (`torse` & `tete`) |
| **`_Bibliotheque_Capteurs/`** | Modèles allégés `OAK_D_Pro_Simple.physcad` (`78 KB`) & `ReSpeaker_XVF3800_Simple.physcad` (`101 KB`) | **Actif** — partagé et inclus dans `11_snapshot_physcad.py --sub tete` |
| **`_Bibliotheque_Interfaces/`** | Source unique d'interface partagée Torse <-> Tête : `Plaque_de_Cou_7075_Ref.{physcad,step}` | **Actif** — inclus dans `11_snapshot_physcad.py` (`torse` & `tete`, depuis `29/12/2026`) |
| **`Robot_Complet_Proxy.physcad`** *(optionnel)* | Enveloppes simplifiées / maillages décimés de chaque sous-ensemble | **`< 20 MiB`** — contrôle global posture, encombrement et CoM |

* **Avantages directs pour l'export URDF / MJCF (`ROS 2` & `MuJoCo`)** :
  * **Découpage naturel par *link* rigide** : un URDF/MJCF n'a pas besoin de `2 000` vis ni de moteurs en `98` corps, mais de **maillages visuels décimés** (`STL/OBJ/GLB`) et de **primitives de collision simples** (boîtes, cylindres, capsules, coques convexes) par corps cinématique (`torso_link`, `upper_arm_link`, `forearm_link`, `thigh_link`, `shin_link`, `foot_link`).
  * **Inerties exactes automatisables** : l'outil MCP `inspect_body` de PhysCAD expose directement `mass`, `centerOfMass` et le **tenseur d'inertie complet `inertia`**, permettant d'alimenter les balises `<inertial>` de chaque *link*.
  * **Pipeline `xacro` / `MJCF` modulaire** : chaque sous-ensemble dispose de son fichier propre (`bras.urdf.xacro`, `jambe.urdf.xacro`, `tete.urdf.xacro`) ; modifier une pièce sur un avant-bras ne nécessite de ré-exporter que ce sous-ensemble sans rouvrir ni recharger le reste du robot.

* **Validations CAO `editInPlace` enregistrées (`25/12/2026`)** :
  * `Support_RSD30L5_5V_PA12CF_729da5e8.physcad` (`38,99 g`, `valid: True`) : élargissement de l'encoche basse **`+0,45 mm`** (`0,0000 -> 0,3744 mm` de jeu FDM face à `Support Batterie Central`), rebouchage des `2` anciens avant-trous `D4184` erronés et perçage des `2` nouveaux avant-trous `M2.5` (`Ø 2,1 mm`) alignés sur le PCB `D4184_Torso` (`f5111.72` / `f5111.73` déplacées, jeu borniers `3,73 / 8,70 mm`), plus **`4` nervures `PA12-CF` (`2,20 mm`) et `4` tampons `TPU 95A` (`1,70 mm`, précontrainte `0,20 mm`)** pour caler `Panier_Batterie_Droit` et `Panier_Batterie_Gauche` tout en préservant **`91,6 %`** de la lame d'air de `3,70 mm`.

### 5.2 Versioning & Sauvegarde Souveraine (`restic` + Jalons ZIP + `PhysCAD.app`)

Pour sécuriser les assemblages locaux `~/Documents/PhysCAD/D-Bot/` face aux évolutions rapides de la branche `v0.9.x` sans saturer Git ni accumuler de fichiers `.bak*` manuels, la stratégie repose sur **`11_snapshot_physcad.py`** (déployée le `26/12/2026`, étendue le `29/12/2026` à **`_Bibliotheque_Interfaces/`** pour `torse` et `tete`).

* **Espace de travail local (`1,8 Go` au `29/12/2026`)** : `/Users/davidsergent/Documents/PhysCAD/D-Bot/` (`5` dossiers : `Torse_Full_All/`, `Tete_Cou/`, `_Bibliotheque_Moteurs_RobStride/`, `_Bibliotheque_Capteurs/`, `_Bibliotheque_Interfaces/`).
* **Racine des sauvegardes sur Google Drive physique (`~2,38 Go` au `30/12/2026`)** : `/Users/Shared/Mon Google Drive Physique/Exports_CAO_DBot_PhysCAD/`
* **Clé de déchiffrement `restic` (locale, hors Git et hors Drive, `chmod 600`)** : `/Users/davidsergent/.config/dbot-physcad/restic.key` — **obligatoire** pour restaurer `_Backups_Restic/` (à dupliquer aussi dans le gestionnaire de mots de passe).
* **Autosaves natifs PhysCAD (locaux)** : **`3` dernières versions cachées** gérées et écrasées automatiquement par PhysCAD à côté de chaque `.physcad` (ex. `.Tete_Cou_Master.physcad.autosave`, `.2`, `.3` ; `.Torse_Full_All_Master.physcad.autosave`, `.2`, `.3`) — **exclues** des sauvegardes `restic`/ZIP.
* **Assurance vie ouverte (Niveau 3)** : chaîne souveraine `08_audit_physcad.py` -> `09_export_sovereign_physcad.py` -> `10_rebuild_freecad_sovereign.py` (`STEP` uniques + `.FCStd` FreeCAD `26.3`).

| Couche | Chemin exact | Rétention actuelle | Rotation / purge optionnelle | État au `30/12/2026` |
| :--- | :--- | :---: | :--- | :--- |
| **Option A — Dépôt `restic` (dédupliqué & chiffré)** | `/Users/Shared/Mon Google Drive Physique/Exports_CAO_DBot_PhysCAD/_Backups_Restic/` | **Illimitée** (aucune purge auto) | `restic forget --prune` uniquement sur action manuelle explicite | **`10` snapshots** (`5` torse, `5` tête) — **`349 Mo`** |
| **Option B — Jalons `.zip` autonomes (Finder)** | `/Users/Shared/Mon Google Drive Physique/Exports_CAO_DBot_PhysCAD/_Archives_Jalons/` | **Illimitée** (`--keep-zips 0` par défaut) | Option `--keep-zips N` (ex. `--keep-zips 10`) par sous-ensemble dans `11_snapshot_physcad.py` | **`10` archives `.zip`** + `VERSIONS.json/.md` — **`805 Mo`** |
| **Installateurs macOS `PhysCAD.app` (`ditto`)** | `/Users/Shared/Mon Google Drive Physique/Exports_CAO_DBot_PhysCAD/_Installateurs_PhysCAD/` | **Illimitée** (toutes versions conservées) | Purge manuelle possible au-delà des `2` dernières versions validées (maj `SHA256SUMS.txt`) | **`4` versions** (`0.9.47`, `0.9.48`, `0.9.50`, `0.9.51`) + `SHA256SUMS.txt` — **`1.2 Go`** (`~310-318 Mo`/u) |
| **Clé locale `restic`** | `/Users/davidsergent/.config/dbot-physcad/restic.key` | Permanente (`chmod 600`) | Hors Git et hors Drive — sauvegarder dans gestionnaire de mots de passe | Active |
| **Autosaves natifs PhysCAD** | `<dossier_maitre>/.<Nom>.physcad.autosave{,.2,.3}` | **`3` versions max** (rotation native) | Automatique par PhysCAD (exclues des snapshots `restic`/ZIP) | `3` pour Torse, `3` pour Tête |

> **Politique de rétention active** : **aucune suppression automatique** sur les `3` couches Google Drive (`restic`, jalons `.zip`, installateurs `.app.zip`). Les scripts ne purgent jamais un jalon historique sans passer explicitement `--keep-zips N` ou lancer `restic forget --prune`.

**Commandes de snapshot jalon + vérification (multi-assemblages `torse` / `tete`)** :

```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/scripts/physcad_bridge/11_snapshot_physcad.py" --sub torse --rev v58-pre-0.9.51 --note "Backup total Torse avant Maj PhysCAD 0.9.51" --mode both
```

```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/scripts/physcad_bridge/11_snapshot_physcad.py" --sub tete --rev v2-monobloc-pre-0.9.51 --note "Backup total Tete monobloc avant Maj PhysCAD 0.9.51" --mode both --backup-app --verify
```

```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/scripts/physcad_bridge/11_snapshot_physcad.py" --verify --list
```

*(Pour activer une rotation des archives `.zip` à l'avenir, ajouter par exemple `--keep-zips 10`.)*

### 5.3 Generative Drafting 2D ISO & Comparatif A/B vs FreeCAD TechDraw

> **Conclusion validée (`26/12/2026`, `PhysCAD v0.9.47`)** : le **generative drafting natif de PhysCAD (`drawing_*` MCP)** est **nettement plus performant en productivité** que `FreeCAD TechDraw` pour la mise en plan d'atelier 2D courante (usinage CNC `NestWorks C500`, pièces FDM).

* **Benchmark réel exécuté sur `Waist_Plate_7075` (`176,09 x 173,03 x 9,00 mm`, `432,80 g`, `Alu 7075-T6`)** :
  * **Mise en page ISO A3 paysage (`projection="first"`, `gdtStandard="iso"`, `quality="exact"`)** : grille alphanumérique `A–E / 1–7`, symbole de projection européenne (1er dièdre), cartouche D-Bot complet (`ASV1-100-WP01`, `ALU 7075-T6`, échelle `1:2`, révision `v55`).
  * **Vues & coupe automatiques** : `4` vues exactes (`v-front`, `v-top`, `v-right`, `ISOMETRIC 2:5`) + **`1` coupe hachurée `SECTION A-A`** traversant l'alésage central `RB8016`.
  * **Cotation & reconnaissance des perçages (`thorough`)** : `32` cotes automatiques dès la création (`176,09 x 173,03 x 9,00 mm`, `10x Ø3,33 +/- 0,10 THRU`, `4x Ø4,5 +/- 0,10 THRU`, `4x Ø5,1 +/- 0,10`, rayons `R84,75 / R64,75 / R48,07 / R48,25 / R8 / R1,5`) + cercle de perçage (`drawing_centerPattern`, `R=34 mm`).
  * **Annotations métier ajoutées via MCP** : `Datum A`, `Datum B`, planéité `0,05`, parallélisme `0,05 | A`, perpendicularité `Ø0,05 | A`, état de surface ISO 1302 (`Ra 1,6`) et encadré de notes atelier CNC (`NestWorks C500`).
  * **Exports natifs générés** (dossier `Exports_CAO_DBot_PhysCAD/01_Torse_et_Bassin/Plans_2D_PhysCAD/`) :
    * `Waist_Plate_7075_PhysCAD_A3.pdf` (`209 Ko`)
    * `Waist_Plate_7075_PhysCAD_A3.svg` (`99 Ko`)
    * `Waist_Plate_7075_PhysCAD_1to1.dxf` (`144 Ko`, échelle `1:1`, calques séparés)

| Critère | **PhysCAD `v0.9.47` (`drawing_*` MCP)** | **FreeCAD `26.3` TechDraw (`mcp_techdraw_workflow.py`)** |
| :--- | :--- | :--- |
| **Vitesse & 1er jet** | **Très supérieur** (~15 s de bout en bout, `32` cotes auto dès la création) | Plus verbeux (scripts géométriques dédiés pour éviter les `EdgeN` en dur) |
| **GD&T / ISO 1302 / Coupe / Soudures** | **Natif** (cadres ASME/ISO, `Datum`, `Ra`, `Section A-A`, `centerPattern`) | Limité / post-traitement SVG souvent nécessaire |
| **Export CNC / Atelier** | **PDF + SVG + DXF 1:1 multicouche** natifs | SVG / PDF / DXF (parfois retouché) |
| **Finition automatique** | Bon à **`~95 %`** (`1` ou `2` micro-ajustements à glisser à la souris) | Très propre une fois le template calibré |
| **Licence & souveraineté** | Propriétaire (`49,99 USD` local) — exports ouverts PDF/SVG/DXF | **100 % open-source (LGPL)** — référence pérenne |

* **Pièges MCP `drawing_*` identifiés & contournements validés** :
  1. `defaultTol` passé dans `drawing_update` affiche `+/- 0,00` : utiliser l'outil dédié **`drawing_setTolerance`** (sans `key`) avec `type="symmetric"`, `tolerance=0.1`, `places=2`.
  2. `drawing_update.views` n'accepte que les vues de template (`v-front`, `v-top`, `v-right`, `v-iso`) : pour repositionner une vue de coupe à une nouvelle échelle, la recréer via `drawing_removeView` puis **`drawing_addSectionView(..., at=[x, y])`**.

### 5.4 Stratégie FEA Progressive et Pont IA Direct

> **Objectif (`26/12/2026`)** : disposer d'une chaîne de simulation mécanique **plus puissante et plus automatisée que l'interface GUI `FreeCAD FEM`**, directement pilotée par IA depuis PhysCAD en restant 100 % locale et souveraine.

* **État des lieux vérifié sur `PhysCAD v0.9.47` et `MacBook Pro M1 Max`** :
  * **`PhysAN` intégré à PhysCAD** : `23` outils MCP `analysis_*` exposés (études multi-runs, statique, thermique, contacts, `bolts`, `analysis_run`). En `v0.9.47`, `analysis_condition_add` repose encore sur la sélection interactive de faces dans la vue (non 100 % headless) et la précision du solveur reste à recaler face à `CalculiX` (support orthotrope `PA12-CF` FDM non confirmé).
  * **Solveurs industriels déjà installés localement** : les binaires natifs Apple Silicon **`gmsh` (`4.15.2`)** et **`ccx` (`CalculiX 2.23`, compatible Abaqus `.inp`)** sont déjà présents dans `/Applications/FreeCAD.app/Contents/Resources/bin/`. Les piloter directement par script Python IA permet de **court-circuiter totalement l'interface FreeCAD FEM** (qui n'expose qu'environ `20 %` des capacités de `CalculiX`).

| Option / Solveur | Forces clés pour D-Bot | Pilotage IA depuis PhysCAD | Contrainte macOS M1 Max |
| :--- | :--- | :--- | :--- |
| **`PhysAN` (intégré)** | Itération ultra-rapide en cours de dessin (0 export) | `23` outils MCP `analysis_*` (sélection faces encore interactive) | Aucune (natif) |
| **`Gmsh + CalculiX (ccx)` direct** *(Recommandé #1)* | Loi **orthotrope FDM `PA12-CF`**, contacts frottants non-linéaires, précontrainte vis, plasticité `Alu 7075-T6`, flambement, modal, convergence maillage auto | **100 % natif Python / CLI** (decks `.inp` générés depuis STEP + `inspect_body`) | **Aucune** (déjà installé, 10 threads) |
| **`code_aster` (EDF)** | Grands assemblages non-linéaires, fatigue, dynamique transitoire, composites avancés | **100 % script Python (`.comm`)** | Via **Docker / OrbStack** (ARM64) |
| **`Elmer FEM` / `OpenFOAM`** | Multiphysique & **CFD thermique** (torse : batteries + `Jetson` + `Sunon 5015` + convection) | **100 % scriptable CLI** depuis STEP PhysCAD | Via **Docker** (ou build local) |

> *(Note : `SimScale` REST API est écarté en formule gratuite car il impose des modèles publics — non compatible avec la confidentialité D-Bot.)*

* **Résultats réels validés — Palier 1 (`PhysAN` vs `CalculiX`, `Bride_Epaule` Cas 4 : traction axiale `600 N`, `Alu 7075-T651`)** :

| Indicateur | Réf. certifiée (`STUDY_`) | **`Gmsh + ccx 2.23` direct** | **`PhysAN` Standard** (`level=2`) | **`PhysAN` Verify** (`level=3`) |
| :--- | :---: | :---: | :---: | :---: |
| **Éléments / Nœuds** | `42 461` / `74 981` (`C3D10`) | `40 625` / `72 128` (`C3D10`) | `147 062` / `227 358` | `257 015` / `381 962` |
| **DDL (DOF)** | `~225 000` | `~216 000` | `652 401` | **`1 108 629`** |
| **Temps maillage + solveur** | - | **`1,52 s + 5,71 s = 7,23 s`** | `6,47 s + 1,16 s` *(`12,5 s` total)* | `14,34 s + 2,42 s` *(`31,1 s` total)* |
| **Flèche max `\|U\|_max`** | **`0,0408 mm`** | **`0,04078 mm` (`-0,04 %`)** | `0,0355 mm` (`-12,9 %`) | `0,0356 mm` (`-12,7 %`) |
| **Von Mises crête** | **`20,95 MPa`** | **`21,72 MPa` (`+3,7 %`)** | `63,25 MPa` *(singularité `f54`)* | `67,39 MPa` *(singularité `f54`)* |
| **Hors encastrement** | `P95 = 4,37 MPa` | `P95 = 3,96` / `P99 = 8,39 MPa` | `max_vm_free = 38,77 MPa` | `max_vm_free = 37,38 MPa` |
| **Équilibre réaction** | - | - | **`+599,999997 N`** | **`+599,9999995 N`** |

  * *Enseignement clé* : **`PhysAN` est finalement 100 % scriptable en JSON** (`doc["studies"]`, faces complètes via `inspect_body`, solveur multigrille `amg-cg` **1,11 M DDL en `2,42 s`**, réaction ventilée `face_reaction` par face). L'outil de capture MCP en `v0.9.47` est `view_capture` (et non `view_screenshot`).

* **Résultats réels validés — Palier 2 ([12_fea_physcad_ccx.py](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/scripts/physcad_bridge/12_fea_physcad_ccx.py), zéro UI FreeCAD)** :
  * **Étude 1 — Convergence auto Cas 4 (`600 N`, `Alu 7075-T651`)** : `L1` (`45k` nœuds, `U=0,04569 mm`, `6,36 s`) -> `L2` (`96k`, `0,04029 mm`, `16,69 s`) -> `L3` (**`181 118` nœuds / `109 875 C3D10`**, **`0,03867 mm`**, `VM=22,91 MPa`, `P99=7,60`, `dP99=2,53 %`, `48,83 s`).
  * **Étude 2 — Flexion Cas 2 (`Mx = 63,7 N.m` + `Fz = -128 N`)** : **`0,21195 mm`** vs `0,2114 mm` certifié (**`+0,26 %`**) et **`109,19 MPa`** vs `109,62 MPa` (**`-0,39 %`**) en **`11,03 s`**.
  * **Étude 3 — Analyse modale (`*FREQUENCY`, 6 modes)** : **`f1 = 2 518,08 Hz`**, `f2 = 2 538,17 Hz`, `f3 = 6 212,85 Hz` (`8,50 s`) — très loin au-dessus de la bande passante moteur `RS-04`.
  * **Étude 4 — Orthotropie FDM `PA12-CF` (`*ELASTIC, TYPE=ENGINEERING CONSTANTS`, Cas 4 `600 N`)** : démontre le vrai critère de **délaminage inter-couches Z** (`Sigma_zz = 14,68 MPa` vs `Re_z = 22 MPa` -> **`Sf_z_interlayer = 1,50`**, **`U = 1,038 mm`**, contre un `Sf_peak = 2,31` trompeur en critère classique).
  * **Exports souverains produits** (`Exports_CAO_DBot_PhysCAD/01_Torse_et_Bassin/FEA_Palier2/`) : decks `.inp`, maillages **VTK `.vtu`** (`4,6–20 Mo`, ParaView/PyVista), **dashboards PNG 3D** (`numpy + PIL`, sans matplotlib) et rapports `.json` / `.md`.

  * **Plan d'atelier `Bride_Epaule v88` (`26/12/2026`, `Torse_Full_All_Master v56`)** : **validé A/B FEA** via `12_fea_physcad_ccx.py` (2 arcs continus `Ø 120,0 mm` en Zone 1, `214,77 g`/u, `214,78 g` miroir `ee0f9f5b`, **`VM Peak -40,4 %`** et **`flèche -41,2 %`** en flexion `63,7 N.m`, `Sf_peak : 4,63 -> 7,76`) et propagé aux `4` instances (`2` épaules + `2` hanches, `183` liaisons intactes). Plan 2D ISO A3 exporté dans `Exports_CAO_DBot_PhysCAD/01_Torse_et_Bassin/Plans_2D_PhysCAD/` (`Bride_Epaule_v88_PhysCAD_A3.pdf`, `.svg`, `_1to1.dxf` — coupe `SECTION A-A`, `Ref. A : Y = -82,60`, `Ra 1,6`, `ISO 2768-mK +/- 0,10 mm`).
  * **Plan de validation progressif (statut)** :
  * [x] **Palier 1 — Calibration `PhysAN` vs `CalculiX`** : **Validé (`26/12/2026`)** sur `Bride_Epaule` Cas 4 (`PhysAN` idéal en itération rapide + `face_reaction`).
  * [x] **Palier 2 — Pont IA direct `PhysCAD MCP -> Gmsh -> CalculiX (ccx)`** : **Validé (`26/12/2026`)** via `12_fea_physcad_ccx.py` (convergence auto `C3D10` + `HighOrderOptimize=2`, moments statiquement équivalents, modale, orthotropie FDM `PA12-CF`, `.vtu` + PNG).
  * [ ] **Palier 3 — Multiphysique & Assemblages lourds *(optionnel)*** : conteneur **`Elmer FEM` / `OpenFOAM`** (Docker) pour la validation thermique/CFD réelle du torse interne (`Jetson` + batteries + ventilation `Sunon 5015`), et **`code_aster`** (EDF) si fatigue avancée ou grands assemblages non-linéaires.

### 5.5 Intégration Native avec D-Bot RAG UI (`rag_monitor_ui.py`)

Depuis le **`26/12/2026`**, le cockpit web local **D-Bot RAG UI** (`http://127.0.0.1:8765`, `Code/rag/rag_monitor_ui.py`) exploite **PhysCAD comme source de vérité CAO principale** :

* **Source métrologique & OKF prioritaire** (`resolve_primary_cad_sources()` dans `rag_quality_audit.py` et `_read_torse_cad_version_hint()` dans `rag_okf.py`) : lit automatiquement `Exports_CAO_DBot_PhysCAD/01_Torse_et_Bassin/Audits/AUDIT_METROLOGIQUE_Torse_et_Bassin.json`, `_Archives_Jalons/VERSIONS.json`, les tenseurs d'inertie URDF **`inertia_g_mm2`** (`899 / 905`), `DBot_Torse_et_Bassin_Souverain.FCStd` (`50,16 Mo`) et `dbot_cad_manifest.json` (`167` STEPs / `443` occ. / `183` joints), avec repli automatique vers Fusion (`Exports_CAO_DBot` ou `DBOT_CAD_ENGINE=fusion`).
* **Télémétrie live loopback-only (`:47173`)** : pill **`PhysCAD`** dans le bandeau haut (`tab_list` uniquement, **zéro `inspect_body`** pour éviter tout blocage OCCT).
* **Pilotage 1-clic de la chaîne souveraine** (onglet *Parite CAO / BOM / SVG*, `POST /api/cad/physcad/run`, `GET /api/cad/physcad/job-status`, `shell=False` avec validation regex stricte) : **`Audit PhysCAD (08)`**, **`Export Souverain + FreeCAD (09 -> 10)`** et **`Snapshot Jalon (11)`** (`restic` + `.zip` + `--verify`).
* **Vision CAO/FEA hybride & capture live** : navigateur `Visual_Snapshots` combinant **`PhysCAD`** (`Vues_Ensemble`) et **`Archive Fusion`** (`fusion_archive/...` pour les captures FEA / pièces isolées), complété par le bouton **`Capturer vue live PhysCAD`** (`POST /api/vlm/physcad-capture` -> `view_capture`).

### 5.6 Journal de Veille des Mises à Jour PhysCAD

> **Règle active (`26/12/2026`)** : la vérification des nouvelles versions stables PhysCAD (`physcad.io/release-notes`) et FreeCAD (`freecad.org`) est **quotidienne obligatoire** (1 fois/jour via le témoin local gitignoré `Code/scripts/physcad_bridge/.last_cad_update_check.json`). Toute nouvelle version détectée voit ses apports concrets D-Bot consignés ici. **Aucune mise à jour n'est installée sans accord explicite** (avant MàJ PhysCAD : `11_snapshot_physcad.py --backup-app` ; après MàJ : contrôle MCP `:47173` `tab_list`, `physcad_mcp_proxy.py` et bug `inspect_body` RobStride).

| Date | Version | Statut | Apports concrets pour D-Bot |
| :--- | :---: | :---: | :--- |
| `2026-12-30` | **`v0.9.52`** | **Installée** (`app_updateDownload` + `codesign` OK) | Notes officielles `app_checkForUpdates` : **1) Modélisation** — `Mesurer` conserve le total en orbite avec axes **X/Y/Z colorés** (suivent WCS en FAO), **paramètre à `0` excluant un profil** d'extrusion/révolution (réactivation auto > 0), liaisons sur **centre de plan décalé**, validation clic gauche des cotes, défilement auto au glisser-déposer ; **2) FAO** — couplage bidirectionnel **RPM <-> m/min** (SFM), `Z` WCS depuis une arête droite (X/Y/Z indépendants), lissage arêtes nettoyé, poignée hauteur finition persistante ; **3) Mises en plan** — cotes reconnaissant faces rondes, accrochage axes auto, lignes de coupe étendues hors vue ; **4) Interface & MCP** — filtrage gestes trackpad + sensibilité dédiée, **restriction MCP à une IPv4 / mode lecture seule**. Post-MàJ validé : **`671` outils MCP (`0` ajout / `0` retrait vs `0.9.51`)**, `Tete_Cou_Master.physcad` rouvert proprement (`dirty: false`), `25/25` tests `test_bridge_unit.py` OK. |
| `2026-12-29` | **`v0.9.51`** | **Archivée** (`PhysCAD_0.9.51.app.zip` conservé, `317,60 MiB`) | Notes officielles `app_checkForUpdates` : **1) Modélisation & grands assemblages** — **`Separate Disconnected Parts` (`body_separate`)** pour scinder les solides déconnectés, déplacements de grands assemblages nettement plus rapides et **calcul des propriétés de masse en arrière-plan**, images collées depuis le presse-papiers en esquisse ; **2) Plugins** — *Plugin Browser* (catalogue signé/vérifié, soumission, retrait explicite) ; **3) CAM** — perçage multi-étapes (pointage/avant-trou/final dans 1 tuile), jusqu'à **`4` étaux**, G-code manuel déplaçable, avance max de liaison, silhouette désactivable/décalable, fraises à fileter pleines en simulation + blocage collision montage, **sauvegarde des aperçus trajectoires CAM (jusqu'à `5 Mo`)** ; **4) Nesting** — *Repack all* réévalue les pièces épinglées et teste des paires emboîtées ; **5) Sauvegarde & MàJ** — télémétrie succès/échec de MàJ vers `physcad.io`. Post-MàJ validé : **`671` outils MCP (`+1` : `body_separate`, `0` retiré)**, `Tete_Cou_Master.physcad` rouvert proprement (`dirty: false`), `25/25` tests `test_bridge_unit.py` OK. |
| `2026-12-28` | **`v0.9.50`** | **Archivée** (`PhysCAD_0.9.50.app.zip` conservé, `309,90 MiB`) | Notes officielles `latest-mac.yml` (cumul `v0.9.49` + `v0.9.50`) : **1) Assemblages liés *Lightweight* par défaut (`document_setLinkedMode`)** — 1 tuile légère avec corps finis, matériaux, références et joints internes (`Linked Origin`), bascule *lightweight <-> full history* ; **2) Configurations de modèle** (jeux de paramètres multiples, ex. tailles moteurs) ; **3) Nesting hors CAM**, `Loft` 3 rails guides, `IGES` open/export, `Sketch Project` centre de masse, `Mirror` sur plan timeline ; **4) Drawings** — `Continue ordinate`, vues isométriques ombrées ; **5) MCP** — IP serveur + *access token*, zoom DoF, mises à jour auto désactivées par défaut (`Preferences -> General`) ; **6) CAM** — `Spindle dwell 3 s`, `Body stock`, `Face Climb/Conventional/Both`, mandrin `ER collet`, `Thread milling` lead-in/out séparés. Post-MàJ validé : **`670` outils MCP (`+3` vs `667`)**, `inspect_body` OK sur `EL05` lié (`f24.0`), `Tete_Cou_Master.physcad` ouvert proprement (`tab t1`). *(Correctif majeur : la `0.9.48` restée ouverte depuis le 26/12 avait désynchronisé l'onglet `t2` `Torse_Full_All_Master` en affichant `Tete_Cou_Master` ; fichiers disque vérifiés intacts.)* |
| `2026-12-26` | **`v0.9.48`** | **Archivée** (`PhysCAD_0.9.48.app.zip` conservé, `309,94 MiB`) | Notes officielles `latest-mac.yml` : **1) Assemblages liés** — modifier une pièce ne reconstruit plus les sous-pièces inchangées (gain direct sur `Torse_Full_All_Master` `443` occ.) ; **2) Congés/chanfreins & grands motifs** accélérés sur arêtes nombreuses ; **3) `Loft`** conserve chaque travée entre profils à nombre d'arêtes différent ; **4) `Drawings`** — snap direct d'un sketch placé sur extrémités/centres (`Alt`/`Option` pour glisser librement) ; **5) Vue fluide** avec multi-sélection de faces ; **6) CAM** — simulation 4e axe accélérée, dents réelles `Thread Mills`, contre-dépouilles non vertes en précision, graphique *tool load* avec MRR, posts plasma/GRBL laser/MASSO ; **7) Vérifications licence/MàJ fiabilisées**. Post-MàJ validé : `667` outils MCP (`0` ajout/`0` retrait), `physcad_mcp_proxy.py` compatible (`23/23` tests `test_bridge_unit.py` OK), `inspect_body` OK sur `EL05` (`0,08 s`) et `RS04` (`1,72 s`). *(FreeCAD `26.3.0` : à jour, prochaine release `27.1`.)* |
| `2026-12-24` | `v0.9.47` | **Archivée** (`PhysCAD_0.9.47.app.zip` conservé) | WebGPU actif, `PhysFillet` hors Labs, `Edit in Place` sur pièces liées, `Adaptive Flow 1.1`, `667` outils MCP (`model_fold` / `tool_fold`), base des jalons souverains `v55`–`v57`. |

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
     * **État final vérifié de `Torse_Full_All_Master.physcad`** : **`176,75 MiB`** *(cache `pack` embarqué par lien)*, **`441` `featureGroups`**, **`1 542` fonctions**, **`183` joints structurels intacts**, **`34` dossiers (`0` vide)**, **`0` erreur timeline**, **`0` référence de joint cassée** (historique sécurisé via `11_snapshot_physcad.py`).
  5. **Chaîne souveraine `08`–`11` & réparation `Torse_Haut_C1` (`25-26/12/2026`)** :
     * Réparation B-Rep de `Torse_Haut_C1` (`Plastron_Ventral_Torse_bfb9edfb.step`) via FreeCAD OCCT : suppression du contour interne dégénéré `Wire 1` (`4,0714 mm`, face `162`) -> solide fermé et valide (`954,20 cm3` / `667,94 g`, tenseur d'inertie calculé).
     * `08_audit_physcad.py` : parité globale **`18 129,03 g` vs `18 111,96 g` Fusion (`+17,07 g` / `+0,09 %`)**, CoM **`(61,03, 8,35, 1121,83) mm`** (écart **`0,17 mm`**), **`900 / 906` tenseurs d'inertie URDF**.
     * `09_export_sovereign_physcad.py` -> `167` STEP uniques + manifeste v2 (`0` erreur) ; `10_rebuild_freecad_sovereign.py` -> `DBot_Torse_et_Bassin_Souverain.FCStd` (`50,57 Mo`, `443 / 443` `App::Link`, `0` lien cassé).
     * `11_snapshot_physcad.py` -> jalon **`v55`** (`restic` `9da133fa` + archive `.zip` `109,27 MiB` + `PhysCAD_0.9.47.app.zip` `309,89 MiB`, **`20 / 20` tests unitaires OK**), puis jalon **`v56`** (`26/12/2026` — intégration **`4× Bride_Epaule v88`**, masse **`18 178,94 g`**, `CoM = (61,05 ; 8,35 ; 1121,82) mm`, **`0` timeout** `08_audit_physcad.py`, `167 / 167` STEPs `0` erreur `09_export`, `DBot_Torse_et_Bassin_Souverain.FCStd` `50,59 Mo` `443 / 443` `App::Link`, plan 2D ISO A3 `Bride_Epaule_v88_PhysCAD_A3`, **`restic` `972d41be`** + archive **`2026-12-26_1419_torse_v56_physcad-0.9.47.zip` `109,38 MiB`** vérifiés SHA-256/CRC).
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
    * **Limites STEP/OCCT connues** : `Torse_Haut_C1` (`494` faces, initialement ouvert à cause du `Wire 1` dégénéré de `4,0714 mm` sur la face `162`) a été **réparé et refermé en solide B-Rep valide le `25/12/2026`** (`954,20 cm3`, `667,94 g`). `Carenage_Dorsal_Arriere` (`0` `MANIFOLD_SOLID_BREP` exporté par Fusion) reste en surface ouverte, et `Carenage_Pectoral_Avant` (`624` surfaces B-spline) présente `-11,42 %` de volume intégré par OCCT.
    * **Points opérationnels MCP observés** : `timeline_deleteLinkedFile` sur un assemblage de `650` instances déclenche un rebuild complet (`~51 s`, timeout HTTP possible alors que l'opération aboutit) ; fermer ou redémarrer PhysCAD après une phase d'import libère les `~11 Go` de RAM retenus par les onglets temporaires ; en `v0.9.47`, `inspect_centerOfMass` bloque `PhysCAD Helper` à `100 % CPU` sur les STEPs officiels multi-surfaces (`EL05.stp`, `RS04.stp` — contourné proprement par `--no-inspect` + volumes `freecadcmd`), `document_checkLinks` retourne `0` entrée malgré les `6` liens présents dans le JSON, et la mise à jour auto Squirrel/ShipIt `0.9.45 -> 0.9.47` a nécessité une installation manuelle vérifiée (`SHA-512` + `codesign`).

### Checklist de test sous 30 jours

- [ ] **Test 1 — Import unitaire `.f3d`** : ouvrir une pièce usinée certifiée (ex. `Bride Epaule v87.f3d`), vérifier la timeline reconstruite, les cotes, le volume et la masse face à `AUDIT_METROLOGIQUE_Torse_et_Bassin.json`.
- [ ] **Test 2 — Import sous-assemblage lié `.f3z` / `STEP`** : tester un sous-assemblage D-Bot représentatif (et si possible un export `STEP` complet de `Torse-123`) — relever le temps d'ouverture, la RAM utilisée sur `M1 Max 64 Go`, la tenue des noms/couleurs/joints et la stabilité des éditions directes.
- [ ] **Test 3 — Modélisation native d'une nouvelle platine `PA12-CF`** : ex. `Platine_Dos_Jetson` ou `Support_Spresense` (voir `STUDY_Implantation_Interne_et_Ventilation_Torse_D-Bot.md`), paramétrée (`fx`), export `3MF` vers slicer et `STEP` vers Fusion/FreeCAD.
- [x] **Test 4 — Serveur MCP, inerties URDF & *generative drafting*** : **Validé (`24-26/12/2026`)** — `http://127.0.0.1:47173/mcp` actif en `v0.9.47` (`667` outils), proxy `physcad_mcp_proxy.py` déployé dans Kilo, tenseurs `inertia` complets extraits sur **`900 / 906` corps** (`08_audit_physcad.py`), et benchmark A/B *generative drafting* concluant sur **`Waist_Plate_7075`** (voir [Section 5.3](#53-generative-drafting-2d-iso--comparatif-ab-vs-freecad-techdraw) : PDF + SVG + DXF 1:1, coupe `A-A`, GD&T ISO, `Ra 1,6`). *(Reste à noter : `document_getJson` fait tomber le serveur MCP sur un Master de `176,75 MiB`.)*
- [x] **Test 5 — Boucle FEA progressive (Paliers 1 & 2 validés le `26/12/2026`)** : voir [Section 5.4](#54-stratégie-fea-progressive-et-pont-ia-direct) — **(1)** `PhysAN` vs `CalculiX` calibré sur `Bride_Epaule` Cas 4 (`PhysAN` `1,11 M` DDL en `2,42 s`, `face_reaction` exact à `10^-6 N`), **(2)** moteur souverain **`12_fea_physcad_ccx.py`** validé (convergence auto `181k` nœuds, flexion `63,7 N.m` à `+0,26 %` / `-0,39 %`, modale `f1 = 2 518 Hz`, orthotropie FDM `PA12-CF` `Sf_z = 1,50`, `.vtu` + PNG). *(Palier 3 optionnel : CFD thermique torse `Elmer FEM`/`OpenFOAM` & `code_aster`.)*
- [ ] **Test 6 — Comparaison Windows *(optionnelle)*** : installer sur un poste Windows avec la même clé (3 postes inclus) et chronométrer l'ouverture du même `.f3z` / `.step` face au MacBook Pro M1 Max.
- [x] **Test 7 — Sauvegarde souveraine** : **Validé (`26/12/2026`)** — `11_snapshot_physcad.py` déployé avec dépôt `restic` (`9da133fa`), archive jalon `.zip` (`109,27 MiB`) et sauvegarde macOS `ditto` de **`PhysCAD_0.9.47.app.zip`** (`309,89 MiB`, `SHA256SUMS.txt` vérifié). *(Pensez à conserver `~/.config/dbot-physcad/restic.key` dans le gestionnaire de mots de passe.)*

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
