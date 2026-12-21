---
type: guide
title: Guide Complet — PhysCAD (Acquisition, Installation, MCP & Évaluation D-Bot)
subsystem: Outils_de_Travail
status: active
superseded_by: ""
updated: 2026-12-18
depends_on:
  - ../Export_CAO/GUIDE_Sauvegarde_Souveraine_Fusion360_vers_FreeCAD.md
  - ../MCP_Fusion360/GUIDE_COMPLET_Ecosysteme_MCP_Robotique_CAO_FEA_D-Bot.md
  - ../MCP_Fusion360/FINAL_WORKFLOW_Drafting_2D_TechDraw_MCP_FreeCAD.md
---

# Guide Complet — PhysCAD (Acquisition, MCP & Évaluation D-Bot)

> **Acquisition enregistrée le 18 décembre 2026** — **PhysCAD seul (`49,99 USD`, licence perpétuelle)**, évalué en version **`v0.9.42`** (18/12/2026) sur **`MacBook Pro M1 Max 64 Go`** (et éventuellement en comparaison sur PC Windows).  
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
- [**5. Workflow Souverain D-Bot (3 Couches)**](#5-workflow-souverain-d-bot-3-couches)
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
| **Version de référence** | **`v0.9.42`** (18/12/2026) — rythme très soutenu (`43` versions depuis `v0.9.0` le 05/11/2026) |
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
| **PhysCAD (`v0.9.42`)** | Atelier CAO/FAO rapide local, plans ISO, MCP `--headless` | **`49,99 USD` unique** (propriétaire, local) | OCCT natif multi-cœurs — **en évaluation** |
| **FreeCAD (`v1.0+`)** | **FEA certifiée (`CalculiX` / `Gmsh`)** & **TechDraw ISO automatisé** | Gratuit (LGPL, open-source) | OCCT — **référence souveraine** |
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

---

## 6. Protocole d'Évaluation sous 30 Jours (avant le `17/01/2027`)

Checklist de test factuelle pour confirmer l'adoption (ou demander un remboursement si bloquant) :

- [ ] **Test 1 — Import unitaire `.f3d`** : ouvrir une pièce usinée certifiée (ex. `Bride Epaule v87.f3d`), vérifier la timeline reconstruite, les cotes, le volume et la masse face à `AUDIT_METROLOGIQUE_Torse_et_Bassin.json`.
- [ ] **Test 2 — Import sous-assemblage lié `.f3z` / `STEP`** : tester un sous-assemblage D-Bot représentatif (et si possible un export `STEP` complet de `Torse-123`) — relever le temps d'ouverture, la RAM utilisée sur `M1 Max 64 Go`, la tenue des noms/couleurs/joints et la stabilité des éditions directes.
- [ ] **Test 3 — Modélisation native d'une nouvelle platine `PA12-CF`** : ex. `Platine_Dos_Jetson` ou `Support_Spresense` (voir `STUDY_Implantation_Interne_et_Ventilation_Torse_D-Bot.md`), paramétrée (`fx`), export `3MF` vers slicer et `STEP` vers Fusion/FreeCAD.
- [ ] **Test 4 — Serveur MCP & `--headless`** : activer `http://127.0.0.1:47173/mcp`, vérifier la liste exacte des outils exposés, la présence éventuelle des **moments d'inertie** en JSON et la création/export d'une pièce simple en `1` commande Undo.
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
