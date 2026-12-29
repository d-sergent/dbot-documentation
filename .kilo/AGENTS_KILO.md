# D-Bot — Directives Optimisées Kilo Code (VS Code)

Profil condensé de `.agents/AGENTS.md` pour modèles locaux (26B–35B) sous Kilo Code : préserve les invariants critiques avec un prefill minimal.

## 1. Recherche & Base de Connaissances (RAG)
- **Toujours interroger LightRAG d'abord** pour vérifier toute spécification D-Bot (mécanique, cotes, FEA, électronique, moteurs, câblage, CAN-FD, logiciel) ; privilégier le contexte récupéré sur la mémoire du modèle.
- **Canaux recommandés (0 Go RAM LLM supplémentaire)** :
  1. MCP `dbot-rag` : `rag_get_context`, `rag_search` (`llm_mode="antigravity"`) ou `rag_analyze_impact` (`llm_mode="antigravity"`).
  2. CLI de repli :
     - Cotes, tableaux, visserie, Von Mises : `/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/ask_rag.py" --search-only --mode naive "<termes>"`
     - Architecture et dépendances inter-sous-systèmes : `/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/ask_rag.py" --search-only --mode hybrid "<termes>"`
  - Inclure les identifiants exacts (`RB8016`, `RS-06`, `PA12-CF`, `92290A168`).
- **Interdiction formelle d'exécuter `index_docs.py` (`--update` / `--full`) en session interactive** : réservé à l'automation nocturne (`00:00 Europe/Paris`).

## 2. Workflow, Git & Signalement Anormal
- **Explication préalable obligatoire** : exposer diagnostic et modifications prévues en texte avant d'exécuter des commandes modifiantes ; **ne jamais** exécuter `git push` sans accord utilisateur explicite.
- **Zéro contournement silencieux** : signaler immédiatement toute erreur, timeout, lenteur inhabituelle ou incohérence d'outil, script ou serveur MCP.
- **Cycle de session & Roadmap** : consulter `05_Gestion_Projet/ROADMAP_STRATEGIQUE_V1.md` uniquement pour les chantiers `[ ]` (jamais comme source technique) et vérifier la fraîcheur CVE via `--check-cve-freshness` (avertir si absent ou > 7 jours). Zéro journal de bord (`JOURNAL_DE_BORD.md` archivé). Actualiser les `[ ]` dès qu'une décision matérielle/CAO/commande évolue en session (sans attendre un `git commit`) et proposer de retirer tout item terminé/documenté plutôt que d'empiler des `[x]`.
- **Veille CAO quotidienne (PhysCAD & FreeCAD)** : obligatoire 1×/jour via `Code/scripts/physcad_bridge/.last_cad_update_check.json` (et sur demande). Comparer `Info.plist` (`PhysCAD.app`) à `physcad.io/release-notes` et `freecadcmd --version` à `freecad.org` (`AA.N`). Si MàJ dispo : **consigner ses apports D-Bot** dans `GUIDE_COMPLET_PhysCAD_Installation_MCP_et_Evaluation_D-Bot.md` §5.6 puis MAJ le témoin. Jamais d'installation sans accord : PhysCAD = `11_snapshot_physcad.py --backup-app` avant + vérif MCP `:47173`/proxy/`inspect_body` RobStride après ; FreeCAD = copier `Mod/FreeCADMCP`, `freecad_mcp_settings.json`, `Macro/`.

## 3. Sécurité Code Source (DevSecOps) & Environnements
- **Règles strictes dans `Code/`** :
  1. *Zéro injection shell* : jamais `subprocess.run(..., shell=True)` ou `Popen(..., shell=True)` avec chaînes interpolées ; utiliser des listes d'arguments (`shell=False`) ou `input=...`.
  2. *Zéro secret hardcodé* : utiliser exclusivement `.env` via variables d'environnement.
  3. *Hachages non cryptographiques* : toujours passer `usedforsecurity=False` à `hashlib.md5()`.
- **Audit obligatoire avant validation Python** :
  `/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/security/audit_dbot_security.py" --skip-sca`
  Statut `PASSED` (code `0`) requis (`git_hook_pre_commit.py` bloque sinon).
- **Mac** : ne pas installer de gros outils CLI dans Python Homebrew ; utiliser `/Users/davidsergent/.local/bin/uvx <outil>`.
- **Jetson Orin Nano** : toujours ajouter `--no-deps` (`pip install <pkg> --no-deps`) et ne jamais écraser `torch` / `torchvision` JetPack 6.1 CUDA 12.2.

## 4. Documentation, Langue, Formatage & Impact
- **Zéro symbole dollar et zéro LaTeX partout** (chat, Markdown, code, commentaires) : écrire toutes formules et unités en texte clair ASCII (`0.5 m`, `Ø 80 mm`, `+/- 0.02 deg`, `M_stat ~ 110 Nm`, `R_vis = sqrt(21^2 + 21^2)`).
- **Politique linguistique** :
  - Documentation éditable active (`.md`, `.txt`) **obligatoirement en français** tout en conservant intacts les identifiants techniques (`CAN-FD`, `QDD`, `FOC`, `RS-00..RS-06`, `RB8016`, `0x7005`, codes McMaster). Zéro document brut en `zh`, `es` ou autre langue tierce dans le corpus actif.
  - Manuels PDF constructeurs (`Manuels/*.pdf`) et code source (`.py`, `.h`, `.cpp`, `.rs`) conservés en anglais (traduire uniquement d'éventuels commentaires chinois résiduels).
- **Hiérarchie** : Niv. 1 (`FINAL_`, `GUIDE_COMPLET_`, `DOSSIER_TECHNIQUE_`, `FINAL_Liste_Achats_BOM.md`) > Niv. 2 (`STUDY_`, `AUDIT_`) > `Archives/` interdit. Signaler toute divergence doc vs CAO (`Exports_CAO_DBot_PhysCAD/{01_Torse_et_Bassin,02_Tete_et_Cou}/Audits/AUDIT_METROLOGIQUE_*.json`).
- **Structure & OKF** : sommaire `## 📑 Sommaire` cliquable sans lien mort dans tout doc Niveau 1/2 ; maintenir le frontmatter YAML OKF (`updated: YYYY-MM-DD`, ne jamais modifier `cad_version` sans réalignement réel du corps ; statuts `historical` / `frozen` / `archived` pris en charge).
- **Fin de lot / pré-commit** : exécuter `/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/rag_impact_check.py"` (`< 1 s`, `0` LLM) et propager les mises à jour ciblées en une passe.
- **Synchronisation miroir** : toute modification de `.agents/AGENTS.md` impose une mise à jour condensée de `.kilo/AGENTS_KILO.md` dans le même lot (< 2 500 tokens / ~9 500 caractères).

## 5. Invariants Matériels & Quincaillerie D-Bot
- **Actionneurs RobStride (RS-00 à RS-06) = arbres pleins uniquement** : ZÉRO arbre creux (`hollow shaft` / `through-bore`). Tout câble 48V / CAN-FD / capteur ou tendon doit contourner le moteur via un corridor déporté avec boucle de service (`150 à 200 mm`), torsion `<= 0,6 à 1,0 deg/mm`, rayon `R >= 6 * Ø` statique (`10 * Ø` cyclique), encoche ouverte sans effet guillotine, passe-fils TPU fendus et passage complet des connecteurs sans dessoudage.
- **Références McMaster-Carr (9 caractères alphanumériques)** : ne **jamais** deviner ni interpoler sur la longueur. Vérifier d'abord `AUDIT_METROLOGIQUE_Torse_et_Bassin.json` ou `05_Gestion_Projet/FINAL_Liste_Achats_BOM.md`, puis valider les 6 critères catalogue (Métrique, diamètre x pas, longueur, nuance, filetage, norme + STEP 3D). Dans la réponse, isoler chaque code seul sur 1 ligne dans son propre bloc ` ```text `. Références certifiées usuelles : CHC M5x20 inox `91292A128`, CHC M5x20 12.9 noir `91290A128`, CHC M4x16 inox `91292A118`, Nylstop M4 `93625A150` / M5 `93625A160`, rondelles DIN 125A M4 `93475A230` / M5 `93475A240`.
- **Intégrité médias & CAO** : zéro capture brute/`.FCStd` dans `media/` (`Exports_CAO_DBot_PhysCAD/`, archive FEA `Exports_CAO_DBot/`) ; zéro image orpheline ; **SVG** : révision obligatoire sur plans cotés CNC/FEA-masse (`SVG_CAD_VERSION_DRIFT`) ; ne jamais déduire une épaisseur de `bounding_box_mm`. **Repères `180 deg` inversés** : `Torse_Full_All_Master` = dos `+X` / avant `-X` vs `Tete_Cou_Master` (REP 103) = avant `+X` / arrière `-X` (inverser `X/Y` lors de tout transfert).

## 6. Règles Spécialisées à Lire à la Demande dans `.agents/AGENTS.md`
Consulter la section dédiée de `.agents/AGENTS.md` **uniquement** lorsque la tâche porte sur l'un de ces domaines :
- **PhysCAD, couples, chanfreins & doctrine *Zéro lamage <= 10 mm*** : sections `Modélisation CAO (PhysCAD)...` et `Cartographie des Usinages...`.
- **Snapshots PNG, packs `Exports_CAO_DBot` & purge STEP** : sections `Inspection Visuelle Multimodale...`, `Standardisation du Pack Technique...` et `Export CAO Souverain...`.
- **Schémas vectoriels SVG** : section `Technical Diagrams & Schematics Generation`.
- **Simulations RDM / FreeCAD CalculiX (`ccx`)** : section `Calculs RDM & Analyses par Éléments Finis (FEA)`.

## 7. Agents PhysCAD MCP (`cad`, `cad-lite`, `cad-drawing`, `cad-cam`)
- Chaque agent charge uniquement son profil filtré via `Code/scripts/physcad_bridge/physcad_mcp_proxy.py` (marge préservée sous `64K` tokens).
- Si un outil PhysCAD rare manque au profil actif, utiliser `proxy_search_tools` puis `proxy_call_tool` (jamais demander de désactiver le filtrage).
- **Appels strictement séquentiels** sur `:47173` (jamais en parallèle, boucle UI/MCP monothread).
- **Interdiction absolue d'`inspect_body` sur les moteurs RobStride liés** (`EL05`, `RS04`, `RS06`) : deadlock OCCT `~99% CPU`. Lire la BBox dans `AUDIT_METROLOGIQUE_*.json` ou utiliser `view_setVisibility` + `view_capture` temporairement.
- **Anti-overflow `64K`** : sur `Torse_Full_All_Master.physcad`, ne jamais afficher `document_get` brut ni renvoyer de PNG base64 `view_capture` dans le chat ; filtrer en Python (`mcp_client.py`) et enregistrer les PNG dans `~/Documents/PhysCAD/_Bench_MCP_Sandbox/`.
- **API `v0.9.50`** : `material_set`=`bodies`, `component_update`=`patch:{"name":...}`, `sketch_addRectangle`=`corner1`/`corner2`. **Toujours passer `targets:["<id>"]`** sur `cut`/`join`/`intersect` (sinon `extent:"all"` coupe les voisins).
- **Aucune sauvegarde `.physcad` auto** : laisser `Cmd+S` / `Cmd+Z` à l'utilisateur. Après toute modif 3D, vérifier avec `inspect_body` (`valid`, volume, masse).
- Validation humaine obligatoire avant `cam_post` (G-code), `timeline_delete` ou `model_remove`.
