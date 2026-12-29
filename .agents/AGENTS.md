# D-Bot Project Rules

## Documentation and Knowledge Base Search (RAG)
- Whenever you need to search or verify details about the D-Bot project (such as mechanical specs, FEA results, electronics, motor choices, wiring, CAN bus, or software components), you MUST query the local LightRAG database first.
- **Preferred Search Channels (Zero LLM RAM Required)**:
  1. **MCP `dbot-rag` (when connected)** : use `rag_search` (`llm_mode="antigravity"`), `rag_analyze_impact` (`llm_mode="antigravity"`), or `rag_get_context` for structured chunks and Knowledge Graph entities/relations.
  2. **CLI `ask_rag.py --search-only` (default `--provider auto`)** :
     `/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/ask_rag.py" --search-only --mode naive "<your search terms>"`
     or for architectural / cross-subsystem queries:
     `/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/ask_rag.py" --search-only --mode hybrid "<your search terms>"`
- **Query Phrasing & Search Modes**:
  - Always include exact technical identifiers when known (e.g., `RB8016`, `RS-06`, `PA12-CF`, `92290A168`, `butee rotation`), because `--search-only` and MCP `antigravity` extract them cleanly into `ll_keywords`.
  - `--mode naive` (Vector similarity search + Cross-Encoder reranking): Optimal for exact dimensional tables, bolt torques, McMaster-Carr part numbers, and FEA Von Mises values. Zero LLM dependency.
  - `--mode hybrid` (Knowledge Graph + Vector search): Optimal for cross-subsystem architectural relationships and kinematic dependencies. In `--search-only`, deterministic lexical `hl_keywords`/`ll_keywords` (or `--keywords`/`--hl`/`--ll`) bypass LLM keyword extraction with automatic fallback to `naive` if needed, guaranteeing exit `0` without spawning an `18-27 Go` local LLM server.
  - **LLM Synthesis Mode** (calling `ask_rag.py` without `--search-only` or MCP `llm_mode="internal"`): `--provider auto` suit la cascade `qa`/`audit` définie dans `Code/rag/rag_runtime.py` : Gemini (`-lite`) -> 1min.ai (`mistral-small-2603`) -> Ollama (`127.0.0.1:11434`, `gemma4:26b`, repli `qwen4:35b-a3b-dflash2-nvfp4`) -> Unsloth Studio (`127.0.0.1:8888/v1`, `unsloth/Qwen4-35B-A3B-GGUF`) -> OpenRouter (et en `index` : Gemini non-lite -> Ollama `qwen4:35b-a3b-dflash2-nvfp4` -> Unsloth -> OpenRouter), et démarre/décharge/arrête automatiquement une session `ollama serve` locale managée uniquement lorsqu'aucun backend n'est actif.
- **Primary Torso & Pelvis Reference Documents Indexed**:
  - `01_Mecanique_et_Chassis/Torse_et_Bassin/DOSSIER_TECHNIQUE_Torse_Complet_D-Bot_V2.md` (Architecture & CNC machining of Torso).
  - `01_Mecanique_et_Chassis/Torse_et_Bassin/DOSSIER_TECHNIQUE_Bassin_et_Waist_D-Bot.md` (Pelvis PA12-CF, RB8016 bearing & RS-06 Waist).
  - `01_Mecanique_et_Chassis/Torse_et_Bassin/DOSSIER_TECHNIQUE_Calculs_FEA_Torse_et_Bassin.md` (Complete FEA synthesis, analytical derivations, boundary conditions & 1-click links).
  - `01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Squelette_Pelvien_Pont_de_Hanches.md` (Squelette pelvien, Pont de Hanches, Selle en H 140x145x22, tube 20x20 L=65.77, inserts 15.82x15.82x15.02).
  - `01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Bilan_Masse_Global_et_Opportunite_Waist_Pitch_2DoF.md` (Bilan de masse consolidé Torse-123 v42, arbitrage Waist Pitch 20 deg).
  - `01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Calculs_FEA_Bride_Epaule_RS04.md` (Simulation FEA certifiée Bride Epaule v87, 85 MPa, Sf = 5.92).
  - `01_Mecanique_et_Chassis/Torse_et_Bassin/STUDY_Densites_Apparentes_FDM_PA12-CF_Torse_et_Bassin.md` (Calibration FDM PA12-CF & comparaison Torse-123 v42).
  - `01_Mecanique_et_Chassis/Torse_et_Bassin/FINAL_BOM_Torse_et_Waist_D-Bot.md` (Consolidated BOM & McMaster-Carr hardware).
  - `01_Mecanique_et_Chassis/Torse_et_Bassin/Audits/AUDIT_METROLOGIQUE_Torse_et_Bassin.json` (Exact 3D CAD coordinates, bounding boxes & mass properties; `Audits/` is excluded from Git & LightRAG, with `SYNTHESE_METROLOGIQUE_Torse_et_Bassin.md` indexed in LightRAG).
- **Primary Head & Neck V2 Reference Documents Indexed (`Tete_Cou_Master v2`, PhysCAD)**:
  - `01_Mecanique_et_Chassis/Tete_et_Cou/DOSSIER_TECHNIQUE_Tete_et_Cou_D-Bot_V2.md` (Architecture V2 Unitree H2 `1.08x` 2-part PA12-CF, Cyclops visor, OAK-D Pro flush mount, ReSpeaker XVF3800 `Ø 100/106 mm` + `4x` flush TPU 95A chimneys, 100 % Alu `7075-T6` + `4x 6804-2RS`, URDF REP 103, BOM V2).
  - `01_Mecanique_et_Chassis/Tete_et_Cou/SYNTHESE_METROLOGIQUE_Tete_et_Cou.md` (Niveau 0 CAO synthétisé depuis `Exports_CAO_DBot_PhysCAD/02_Tete_et_Cou/Audits/AUDIT_METROLOGIQUE_Tete_et_Cou.json`, `1 454.17 g` / `1 353.85 g` net).
- Always prioritize the retrieved context over general model knowledge for D-Bot specifications, measurements, and layouts.

## Interaction & Workflow Rules
- ALWAYS provide a detailed text explanation of the problem, diagnosis, and proposed code changes FIRST in your response message BEFORE invoking any `git push` or tool execution.
- NEVER run `git push` or execute modifying commands without explaining the rationale to the user beforehand in the text output.
- **Signalement Systématique de Tout Fonctionnement Anormal (Zéro Contournement Silencieux)** :
  - Dès qu'un outil, un serveur MCP, un script, une commande ou un service présente un fonctionnement anormal (timeout, erreur inattendue, lenteur inhabituelle, surconsommation RAM/CPU, blocage ou comportement incohérent), l'agent DOIT **systématiquement en avertir l'utilisateur immédiatement et explicitement** — même s'il a pu contourner le problème par un autre canal.
  - L'agent doit exposer les symptômes factuels observés (outil concerné, code/message d'erreur, latence ou consommation anormale) et, après investigation, proposer un diagnostic et une correction ciblée avant toute modification.

## Ergonomie des Réponses & Copier-Coller en 1 Clic (Interface Antigravity)
- **Isolation Stricte dans des Blocs de Code Dédiés (` ```text ` ou ` ```bash `)** :
  - Dans l'interface Antigravity IDE, la sélection manuelle de texte à la souris dans les paragraphes, listes ou tableaux est sujette à des dysfonctionnements du presse-papiers ou à la capture involontaire d'espaces, de guillemets, de backticks et de descriptions parasites.
  - TOUT élément destiné à être copié et collé par l'utilisateur (référence de composant ou catalogue, commande shell, chemin de fichier absolu, paramètre de recherche, variable) DOIT ÊTRE SYSTÉMATIQUEMENT isolé dans son propre bloc de code dédié.
  - Ce bloc de code doit être rigoureusement épuré : il contient STRICTEMENT et UNIQUEMENT la valeur utile à copier (sur une seule ligne pour une référence ou un code), sans aucun mot descriptif, sans tiret, sans commentaire et sans espace superflu.
  - Cette disposition permet à l'utilisateur de cliquer directement sur l'icône native de copie (bouton "Copy" en haut à droite du bloc de code) pour charger instantanément le presse-papiers en 1 clic sans manipulation manuelle.
- **Règle Inviolable pour les Références McMaster-Carr (Copier-Coller 1 Clic)** :
  - Dès qu'une référence McMaster-Carr (ex. `91292A118`, `93625A150`, `93475A230`) est transmise à l'utilisateur dans une réponse, elle DOIT OBLIGATOIREMENT être fournie dans un bloc ` ```text ` individuel contenant EXCLUSIVEMENT les 9 caractères alphanumériques.
  - Il est STRICTEMENT INTERDIT de concaténer la référence avec du texte descriptif dans le même bloc (ex: interdiction formelle d'écrire `91292A118 - Vis M4x16 inox`), afin de garantir un copier-coller immédiat et sans erreur dans tout moteur de recherche catalogue ou outil CAO.

## Jetson Package Management & PyTorch GPU Protection
- **JetPack Python Package Protection**: When installing any Python package via `pip` or suggesting installation commands for the Jetson Orin Nano, ALWAYS append the `--no-deps` flag (e.g. `pip install <package> --no-deps`).
- **NEVER** run `pip install torch` or `pip install torchvision` without `--no-deps` or without using the official NVIDIA JetPack 6.1 wheel, to prevent overwriting the native CUDA 12.2 GPU bindings.

## Sécurité du Code Source & Audit Systématique (DevSecOps)
- **Validation Systématique de Sécurité (SAST & Secrets)** :
  - Tout code Python produit, modifié ou intégré dans le projet D-Bot (`Code/`) doit impérativement respecter les règles de sécurité défensive :
    1. *Zéro Injection Shell* : Interdiction formelle de `subprocess.run(..., shell=True)` ou `subprocess.Popen(..., shell=True)` avec des chaînes interpolées (f-strings). Utiliser systématiquement des listes d'arguments découpées (`shell=False`) ou des flux directs d'entrée standard `input=...`.
    2. *Zéro Secret Hardcodé* : Aucune clé d'API (Groq, Gemini, OpenAI), token ou mot de passe ne doit être écrit en dur dans le code. Utiliser systématiquement les variables d'environnement via `.env` (déjà exclu dans `.gitignore`).
    3. *Hachages Non Cryptographiques* : Toujours spécifier `usedforsecurity=False` lors de l'appel à `hashlib.md5()` pour les identifiants documentaires RAG.
- **Audit Automatique & Hook Git Pre-Commit** :
  - Le hook Git `.git/hooks/pre-commit` (`Code/security/git_hook_pre_commit.py`) exécute automatiquement `audit_dbot_security.py --severity medium` (SAST Bandit niveau `medium+` hors baseline historique `Code/security/bandit_baseline_medium.json` + scan de secrets sur `Code/` et les fichiers texte stagés hors `Code/`), et déclenche automatiquement l'audit CVE si un manifeste `requirements*.txt` / `pyproject.toml` est modifié.
  - Avant de valider un lot de code Python ou lors de la clôture d'une session de développement, l'agent doit exécuter l'outil d'audit souverain :
    `/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/security/audit_dbot_security.py" --skip-sca`
  - Le code ne peut être validé que si l'audit SAST et le scan des secrets retournent un statut `PASSED` (code de sortie `0`).
- **Veille CVE Hebdomadaire Sans Horloge Fixe (Rappel Mac Éteint / En Veille)** :
  - Lors de l'ouverture d'une session (en parallèle de l'état de session) ou lors de l'audit de fin de session (`audit_dbot_security.py --skip-sca` affiche automatiquement l'ancienneté), vérifier la date du dernier audit CVE complet enregistrée dans `Code/security/.last_full_cve_audit.json` via :
    `/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/security/audit_dbot_security.py" --check-cve-freshness`
  - Si aucun audit complet n'est enregistré ou si le dernier audit date de **plus de 7 jours**, avertir explicitement l'utilisateur en lui proposant de lancer l'audit CVE complet (sans `--skip-sca`, y compris sur les paquets Jetson lors des mises à jour embarquées).
- **Gestion des Dépendances & Règle d'Isolation** :
  - Sur le Mac : ne jamais installer d'outils CLI ou d'applications tierces volumineuses directement dans le Python système Homebrew. Utiliser systématiquement `/Users/davidsergent/.local/bin/uvx <outil>`.
  - Sur la Jetson Orin Nano : appliquer impérativement le drapeau `--no-deps` pour toute commande `pip install` afin de préserver le PyTorch compilé GPU CUDA 12.2.

## Session Lifecycle & Context Persistence
- **Session Startup**: Consult `05_Gestion_Projet/ROADMAP_STRATEGIQUE_V1.md` (and `git log -n 5` if recent commit context is needed) strictly to review active `[ ]` priorities and blockers, verify CVE freshness (`Code/security/.last_full_cve_audit.json` via `audit_dbot_security.py --check-cve-freshness` — warn if absent or > 7 days old), and check **daily CAO update watch** (`Code/scripts/physcad_bridge/.last_cad_update_check.json` — if missing or `date != YYYY-MM-DD`, run **Veille Quotidienne Mises à Jour CAO** immediately). Never rely on checklists for technical specifications — always query LightRAG or inspect authoritative `FINAL_` / `DOSSIER_TECHNIQUE_` / `STUDY_` documents.
- **Veille Quotidienne Mises à Jour CAO (PhysCAD & FreeCAD)** :
  - **Cadence quotidienne obligatoire (1 fois/jour)** : pilotée par le témoin local gitignoré `Code/scripts/physcad_bridge/.last_cad_update_check.json`. Dès que le fichier est absent ou daté d'un jour antérieur (et sur demande explicite), vérifier :
    1. **PhysCAD (outil CAO principal)** : lire la version installée (`/usr/libexec/PlistBuddy -c "Print :CFBundleShortVersionString" /Applications/PhysCAD.app/Contents/Info.plist`) et comparer aux notes de version officielles (`physcad.io/release-notes`).
    2. **FreeCAD** : comparer la version locale (`/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd --version` ou `brew info --cask freecad`) aux releases stables officielles (`freecad.org` / GitHub Releases, versionnement calendaire `AA.N` inauguré avec `26.3`).
  - **Évaluation & Consignation Obligatoire des Apports D-Bot** : dès qu'une nouvelle version est disponible, synthétiser brièvement uniquement ce qui impacte réellement le projet (fluidité grands assemblages `Torse-123`, OpenCASCADE/STEP/McMaster, contraintes/liaisons, `Shell`/`Mesh`, *generative drafting* 2D ISO, FEA `PhysAN`/CalculiX, CAM `NestWorks C500`/`PostMaker`/4e axe, API/MCP `--headless` et proxy `physcad_mcp_proxy.py`), **consigner systématiquement cette entrée** dans la section `5.6 Journal de Veille des Mises à Jour PhysCAD` d'`Annexes/Outils_de_Travail/PhysCAD/GUIDE_COMPLET_PhysCAD_Installation_MCP_et_Evaluation_D-Bot.md`, puis mettre à jour `.last_cad_update_check.json`.
  - **Sécurité de Migration & Non-Automatisation** : ne **jamais** lancer ni écraser une mise à jour CAO sans accord explicite de l'utilisateur. Pour **PhysCAD**, rappeler avant mise à jour de sauvegarder `/Applications/PhysCAD.app` et le jalon courant via `11_snapshot_physcad.py --backup-app` (`_Installateurs_PhysCAD/` + `SHA256SUMS.txt`), et après mise à jour de vérifier MCP `:47173` (`tab_list`), `physcad_mcp_proxy.py` (évolution du catalogue d'outils) et l'état du bug `inspect_body` sur les moteurs liés RobStride. Pour **FreeCAD**, rappeler la préservation/copie du dossier de configuration versionné macOS (ex. `~/Library/Application Support/FreeCAD/v1-1/Mod/FreeCADMCP`, `freecad_mcp_settings.json`, `Macro/`) vers le nouveau dossier créé par la version cible.
- **Zero Journal & Zero Bloat Rule**: `JOURNAL_DE_BORD.md`, `todo_court_terme.md`, and July 2026 `TODO_*` drafts are retired in `05_Gestion_Projet/Archives/`. Do NOT maintain a chronological session log; Git history tracks past milestones.
- **Maintenance Active & Hygiène de la Roadmap (`Session Closure & Roadmap Hygiene`)**: Dès qu'une décision matérielle, une référence d'achat, un arbitrage d'architecture ou une révision CAO active évolue en cours de session (sans attendre un `git commit`), mettre à jour immédiatement les items `[ ]` concernés dans `05_Gestion_Projet/ROADMAP_STRATEGIQUE_V1.md` (et ajouter un item `[ ]` si un nouveau chantier bloquant apparaît). Lorsqu'une tâche est terminée et documentée dans son fichier technique cible, proposer à l'utilisateur de la **retirer** de la roadmap active au lieu d'empiler des `[x]`.
- **Interdiction Formelle d'Exécuter `index_docs.py` en Session Interactive (Unique Exception : Automation de Minuit)** : Dans toute session interactive ou ponctuelle, l'agent ne doit **JAMAIS** lancer de lui-même la commande de réindexation RAG (`index_docs.py`, `--update` ou `--full`) ; il doit uniquement rappeler la commande à l'utilisateur ou passer par les outils d'auto-indexation agent (`rag_prepare_agent_index` / `rag_commit_agent_index`) si demandé. **Unique exception autorisée** : l'automation planifiée dédiée **`Nightly RAG Reindex` (`nightly-rag-reindex`)** déclenchée tous les jours à **`00:00 Europe/Paris` (`CRON_TZ=Europe/Paris 0 0 * * *`)** avec `index_docs.py --provider auto` strictement en mode incrémental (jamais `--full`).

## Text Formatting & Unit Representation
- **ABSOLUTE ZERO TOLERANCE FOR LATEX AND DOLLAR SIGNS ($ or $$)**: NEVER use LaTeX math syntax, dollar signs, or LaTeX symbols (such as `$0.5\text{ m}$`, `$\varnothing 80\text{ mm}$`, `$\pm 0,02^\circ$`, `$$...$$`, `\text{...}`, `\varnothing`, `\pm`, `\approx`, `\circ`, `\sqrt{...}`, `\mathbf{...}`) in text responses, chat messages, markdown documentation, artifacts (plans, walkthroughs), or code comments. ALWAYS write angles, ranges, diameters, tolerances, formulas, calculations, variables, and units in clean plain text (e.g. `0.5 m`, `500 mm`, `Ø 80 mm`, `+/- 0.02 deg`, `M_stat ~ 110 Nm`, `36.8 MPa`, `Delta_theta`, `Sigma_max`, `R_vis = sqrt(21^2 + 21^2) = 29.7 mm`). Every formula must be written in standard readable ASCII / plain text.

## Technical Diagrams & Schematics Generation
- **Systematic High-Quality SVG Vector Blueprints**: Whenever a technical, mechanical, electrical, or architectural diagram/schematic is needed in documentation or markdown files, NEVER use ASCII art or basic graph flowcharts (like Mermaid) which lack spatial proportions and native preview support.
- **SVG Generation Standard**: ALWAYS generate a dedicated, standalone SVG vector file in the local `./media/` directory (e.g. `./media/<diagram_name>.svg`) and embed it into markdown using `![Description](./media/<diagram_name>.svg)`.
- **Design Specifications for SVG Schematics**:
  - **Theme**: Dark technical blueprint aesthetic (`#0f172a` background canvas, `#1e293b` panel cards, subtle `#2a324b` grid background).
  - **Layout**: Multi-panel view layout (e.g., Vue de Face / Vue de Dessus / Vue de Profil) with clear titles.
  - **Visual Elements**: Color-coded material gradients (Aluminium, Tube Carbone, Moteurs QDD, Batteries), callout text, dimension lines, and a technical legend box.
- **Calibration Géométrique Rigoureuse via Snapshots CAO PNG Disponibles (Zéro Erreur de Localisation 3D)** :
  - Lors de la conception, de la mise à jour ou de la régénération d'un schéma vectoriel SVG technique (pièce unitaire, sous-ensemble, squelette, interface d'assemblage), l'agent a l'**OBLIGATION STRICTE d'inspecter au préalable les snapshots PNG haute définition disponibles** dans le dossier souverain principal **`/Users/Shared/Mon Google Drive Physique/Exports_CAO_DBot_PhysCAD/01_Torse_et_Bassin/Visual_Snapshots/`** (avec archive/repli `Pieces_Isolees` FEA dans `/Users/Shared/Mon Google Drive Physique/Exports_CAO_DBot/01_Torse_et_Bassin/Visual_Snapshots/`) :
    - Projections orthogonales et 3D complètes de la pièce (`8` vues) : `Pieces_Isolees/<nom_piece>/<nom_piece>_face.png`, `_arriere.png`, `_dessus.png`, `_dessous.png`, `_profil_droit.png`, `_profil_gauche.png`, `_iso.png`, `_iso_opposee.png`.
    - Projections de l'assemblage complet (`10` vues) : `Vues_Ensemble/01_vue_face.png` .. `08_vue_iso_avant_gauche.png`, plus les vues internes squelette `09_vue_interne_squelette_iso.png` et `10_vue_interne_profil.png` (carénages masqués).
  - **Recoupement Triangulaire Obligatoire (PNG Visuel + Métrologie JSON -> Tracé SVG)** :
    - L'agent doit impérativement charger et analyser ces images PNG pour appréhender la **silhouette réelle**, les **rapports de proportions 1:1**, l'**emplacement spatial exact des perçages**, des fentes, des chanfreins et des découpes (ex: forme exacte en H de la selle de pont, redan inférieur, disposition des têtes de vis CHC/FHC et des écrous).
    - L'agent croise ensuite cette morphologie visuelle avec les cotes millimétriques réelles extraites de **`Exports_CAO_DBot_PhysCAD/01_Torse_et_Bassin/Audits/AUDIT_METROLOGIQUE_Torse_et_Bassin.json`** (outil CAO principal ; archive Fusion de référence dans `01_Mecanique_et_Chassis/Torse_et_Bassin/Audits/AUDIT_METROLOGIQUE_Torse_et_Bassin.json` et `Exports_CAO_DBot/01_Torse_et_Bassin/Audits/`).
    - Il est STRICTEMENT INTERDIT de dessiner un SVG à l'aveugle ou de manière purement théorique dès lors que les captures PNG de la pièce ou de l'assemblage existent dans `Visual_Snapshots/`. Cette rigueur garantit des schémas d'une fidélité industrielle absolue, éliminant tout risque d'inversion gauche/droite, de trous mal situés ou de formes schématisées à tort.
- **Convention de Versionnement CAO & Hygiène RAG des SVG (`SVG_CAD_VERSION_DRIFT`)** :
  - **Schémas conceptuels, synoptiques et d'architecture** (`architecture_*.svg`, `schema_principe_*.svg`, `schema_electrique_*.svg`, schémas logiciels/atelier sans cotes d'usinage ni bilan de masse) : **ne pas inscrire de numéro de révision CAO volatile** (`Torse-123 v42`, `CAO v54`) dans les textes ou cartouches ; la révision CAO vivante est portée par le frontmatter OKF du Markdown parent et `SYNTHESE_METROLOGIQUE_`.
  - **Plans d'atelier 2D cotés, schémas de perçage, cartographies FEA et bilans de masse** (`blueprint_*.svg`, `plan_*.svg`, `bilan_masse_*.svg`, `fea_*.svg`) : **mentionner explicitement la révision CAO ou pièce certifiée** (`Torse-123 v54`, `Bride Epaule v87`) pour la traçabilité métrologique ; toute révision antérieure à l'export CAO actif lève automatiquement le warning `SVG_CAD_VERSION_DRIFT` dans `rag_quality_audit.py` et applique la décote `Tier 4 / DERIVE_CAO (-0.10)` dans `rag_authority.py`.
  - **Hygiène d'export TechDraw / FreeCAD** : `rag_chunking.extract_svg_text()` filtre les `<title>` techniques (`b'Shape*'`, `Polyline*`, `FreeCAD SVG Export`, `Drawing sheet ISO 5457*`), champs cartouche vides et grilles de bordure ISO, et `rag_lexical_bm25.py` plafonne à `<= 2` chunks `.svg` dans le pool RRF (`RAG_MAX_SVG_IN_POOL`).
- **Mandatory Markdown Image Embedding**: NEVER create, generate, or save any image file (PNG, JPG, SVG, WebP) in the workspace without IMMEDIATELY embedding and referencing it in a corresponding active Markdown document (e.g. `![Description](./media/<image_name>.png)`). No orphan media files are allowed in the repository.

## Documentation Structure & Navigation
- **Systematic Table of Contents (Sommaire Cliquable Obligatoire)** : In every active technical Markdown document of Level 1 (`FINAL_`, `GUIDE_COMPLET_`, `DOSSIER_TECHNIQUE_`) and Level 2 (`STUDY_`, `AUDIT_`), you MUST include a structured `## 📑 Sommaire` / `## 📑 Sommaire Général` at the beginning of the file (immediately after the header / intro callout) with functional markdown anchor links (`[Titre](#slug-ancre)`) pointing directly to all major sections (`##`) and sub-sections (`###`).
- **Fonctionnalité & Validité Stricte des Liens de Sommaire (Zéro Lien Mort)** :
  - TOUS les liens d'ancre d'un sommaire doivent être rigoureusement fonctionnels et vérifiés : le slug d'ancre (`#nom-de-section`) doit correspondre exactement aux règles de slugification Markdown (conversion en minuscules, suppression des caractères spéciaux/ponctuations, remplacement des espaces par des tirets `-`).
  - Lors de tout ajout, renommage, déplacement ou suppression d'une section (`##` ou `###`), vous DEVEZ SYSTÉMATIQUEMENT inspecter et mettre à jour le sommaire du document pour réaligner immédiatement le texte et le slug de l'ancre. Aucun lien brisé ou ancre orpheline n'est toléré dans la documentation active.
  - Vérifier également que les liens de référence inter-fichiers (`[Doc](file:///...)` ou relatifs) pointent toujours vers des chemins de fichiers réels et existants.
- **Maintenance Automatique du Frontmatter OKF (Zéro Dérive Métadonnées)** :
  - Tout nouveau document Markdown actif de Niveau 0, 1 ou 2 (`SYNTHESE_METROLOGIQUE_`, `FINAL_`, `DOSSIER_TECHNIQUE_`, `GUIDE_COMPLET_`, `STUDY_`, `AUDIT_`) DOIT inclure en ligne 1 un bloc frontmatter YAML OKF canonique (`type`, `title`, `subsystem`, `status`, `superseded_by`, `updated`, `depends_on`, ainsi que `cad_source` / `cad_version` lorsqu'il dépend d'un assemblage CAO).
  - Lors de toute modification technique d'un document doté d'un frontmatter OKF, mettre à jour `updated: YYYY-MM-DD` (et `depends_on` si les références changent) automatiquement dans le même lot d'édition.
  - **Vérité Terrain CAO Stricte** : ne modifier `cad_version` dans le frontmatter **QUE** lorsque les cotes, masses et nomenclatures du corps du document ont effectivement été réalignées sur la nouvelle révision CAO (interdiction formelle de masquer une dérive réelle).
  - Lorsqu'une étude `STUDY_` est consolidée dans un document de Niveau 1, proposer à l'utilisateur de passer son frontmatter à `status: archived` avec `superseded_by: <fichier Niveau 1>`.
  - **Statut `status: historical` / `frozen` (Zéro Réécriture Rétroactive)** : les études datées ou rapports de benchmark ponctuels (ex. `STUDY_Benchmarks_Indexation_RAG_20261121.md`) peuvent porter `status: historical` (ou `frozen`) dans leur frontmatter OKF pour demeurer consultables dans le RAG tout en étant explicitement exclus des alertes de propagation d'impact.
- **Protocole de Propagation d'Impact en Fin de Lot (Zéro Oubli en Rafale)** :
  - *Pendant une série de modifications (poids, design mécanique, électronique, code critique)* : ne pas interrompre le flux de travail à chaque micro-modification ni déclencher de ré-indexation RAG intermédiaire. La file d'impact persistante (`Code/rag/rag_impact_check.py`) accumule automatiquement les fichiers sources modifiés depuis le dernier jalon acquitté (via `Git`, le graphe inversé OKF `depends_on` et `Code/rag/impact_rules.yaml`), en filtrant les retouches purement cosmétiques de prose (`cosmetic_prose_only`) et les documents `status: historical` / `archived`.
  - *À la fin d'un lot structurant ou avant tout `git commit`* : exécuter `/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/rag/rag_impact_check.py"` (`0` LLM, `< 1 s`) — et compléter si besoin par `rag_analyze_impact` (MCP `dbot-rag`) lorsqu'un choix architectural traverse plusieurs sous-systèmes. Présenter le bilan consolidé (documents cibles en attente, roadmap `ROADMAP_STRATEGIQUE_V1.md`, éventuel drapeau `FEA_REVALIDATION_REQUIRED`), propager les mises à jour en une passe groupée puis laisser `--incremental-sections` ou `Nightly RAG Reindex` absorber le lot (et acquitter les faux positifs via RAG UI ou `--ack-pair` / `--ack-all`).
- **Synchronisation Obligatoire `.agents/AGENTS.md` -> `.kilo/AGENTS_KILO.md` (Profil Kilo Code Local Optimisé)** :
  - Le fichier `.kilo/kilo.jsonc` charge `.kilo/AGENTS_KILO.md` au lieu de `.agents/AGENTS.md` afin de préserver la latence, le KV cache et le suivi d'instructions des modèles locaux (26B–35B) sur VS Code.
  - À chaque modification de `.agents/AGENTS.md` (ajout, suppression ou révision d'une règle, d'un chemin critique, d'un outil CLI/MCP ou d'un invariant matériel/sécurité/formatage), l'agent DOIT systématiquement mettre à jour `.kilo/AGENTS_KILO.md` dans le même lot d'édition.
  - **Exigence d'optimisation (Zéro Copie-Coller Brut)** : ne jamais dupliquer `.agents/AGENTS.md` in extenso dans `.kilo/AGENTS_KILO.md`. Condenser uniquement les directives opérationnelles utiles sous VS Code (RAG, DevSecOps, Jetson, formatage/langue, OKF/impact, invariants RobStride/McMaster, règles PhysCAD MCP) pour maintenir `.kilo/AGENTS_KILO.md` sous **2 500 tokens (~9 500 caractères max)**, et pointer vers les sections spécialisées de `.agents/AGENTS.md` (CAO PhysCAD détaillée, FEA CalculiX/FreeCAD, SVG, exports `Exports_CAO_DBot_PhysCAD` / `Exports_CAO_DBot`) pour lecture à la demande.

## Politique Linguistique du Corpus & Hygiène RAG (FR / EN / Langues Tierces)
- **1. Zéro Document Brut en Chinois ou Langue Tierce (`zh`, `es`, etc.) dans le Corpus Actif** :
  - Il est strictement interdit de stocker ou d'indexer dans la documentation active un document en chinois ou dans une autre langue tierce (y compris les doublons multilingues de dépôts tiers tels que `README_zh.md`, `README_es.md`).
  - Tout document tiers utile dans une langue autre que FR/EN DOIT être traduit intégralement en français avant stockage et indexation ; les doublons linguistiques et exemples tiers inutilisés doivent être déplacés dans un dossier `Archives/` (exclu du RAG) ou supprimés.
- **2. Documentation Éditable (`.md`, `.txt`, Guides, Notes, Wikis Importés) -> Français Canonique Obligatoire** :
  - Toute documentation Markdown ou texte ajoutée ou importée dans le corpus actif D-Bot (y compris un guide ou README récupéré en anglais) DOIT être rédigée ou traduite en français avant stockage afin d'éviter la fragmentation bilingue du graphe LightRAG (`addon_params={"language": "French"}`) et de préserver la fiabilité de l'ancrage lexical (`grounding_rate`) et du reranking.
  - **Préservation stricte des identifiants techniques** : conserver intacts les acronymes, protocoles, références et symboles internationaux (`CAN-FD`, `QDD`, `FOC`, `MIT`, `PID`, `IMU`, `STEP`, `URDF`, `FEA`, `RS-00` à `RS-06`, `RB8016`, registres `0x7005` / `0x3032`, références McMaster-Carr, noms de fonctions/classes/API).
- **3. Manuels Constructeurs PDF (`Manuels/*.pdf`) et Code Source (`.py`, `.h`, `.cpp`, `.rs`) -> Anglais d'Origine Conservé** :
  - Ne jamais retraduire manuellement les datasheets et manuels PDF officiels des constructeurs (risque d'erreur sur les tables de registres, bits de trames CAN, tolérances ou unités) ; les conserver en anglais d'origine dans `Manuels/`.
  - Lorsqu'un manuel PDF anglais constitue une référence critique pour D-Bot, consolider ses spécifications vérifiées dans une fiche technique D-Bot dédiée en français (`FINAL_...` ou `GUIDE_COMPLET_...`) qui référence le PDF source.
  - Conserver le code source en anglais standard (identifiants, API, docstrings), tout en traduisant les éventuels commentaires chinois résiduels lors de l'intégration de bibliothèques tierces.

## Actionneurs RobStride — Règle Matérielle Inviolable (Arbres Pleins / Zéro Arbre Creux)
- **Architecture Pleine & Fermée** : TOUS les moteurs de la gamme RobStride (RS-00, RS-02, RS-03, RS-04, RS-05, RS-06) possèdent un arbre de sortie plein, un centre borgne/obstrué et un carter arrière totalement fermé.
- **Interdiction Formelle d'Arbre Creux** : AUCUN moteur RobStride n'a d'arbre creux traversant (ZÉRO hollow shaft / ZÉRO through-bore).
- **Routage Obligatoire Déporté** : Tout passage de faisceau électrique (lignes de puissance 48V, paires CAN-FD, câblage capteurs) ou de transmission par câble/tendon (mains D-Hand) doit IMPÉRATIVEMENT contourner le moteur via un corridor latéral ou postérieur déporté (lumière oblongue avec passe-fil et boucle de service). Il est STRICTEMENT INTERDIT de concevoir ou de suggérer un passage de câbles ou de tendons à travers l'axe d'un moteur RobStride.

## Rigueur d'Ingénierie Système & Prévention des Biais de Cadrage
- **Interdiction Formelle d'Affirmation de Mémoire (Zéro Raccourci)** :
  - Dès qu'une réponse cite, compare, dimensionne ou prend en exemple un sous-ensemble, un composant, une référence de pièce ou un inventaire, il est STRICTEMENT INTERDIT de se baser sur une restitution intuitive ou un souvenir de conversation.
  - Tout état des lieux ou exemple illustratif DOIT être formellement recoupé avec la source de vérité consolidée active (dossiers `00_Architecture_Centrale/` ou `05_Gestion_Projet/`) AVANT de formuler la réponse.
- **Principe de Complétude & Non-Fragmentation (Vue Système Holistique)** :
  - Lorsqu'une question porte sur un composant ou une articulation isolée, l'analyse ne doit JAMAIS fragmenter ou simplifier arbitrairement le sous-ensemble auquel il se rattache.
  - Tout sous-ensemble mentionné (ex. chaîne cinématique, organe terminal, alimentation, bus de données) doit être décrit dans son **intégralité fonctionnelle exacte**, sans omettre les éléments complémentaires qui le constituent.
- **Hiérarchie Stricte des Sources Documentaires** :
  - **Niveau 1 (Vérité Terrain Active)** : Les documents préfixés `FINAL_`, `GUIDE_COMPLET_`, `DOSSIER_TECHNIQUE_`, ainsi que `05_Gestion_Projet/FINAL_Liste_Achats_BOM.md` font foi absolue sur les spécifications techniques. (`05_Gestion_Projet/ROADMAP_STRATEGIQUE_V1.md` ne sert qu'au suivi des chantiers `[ ]` ouverts, jamais de source technique.)
  - **Niveau 2 (Études & R&D en cours)** : Les documents préfixés `STUDY_` ou `AUDIT_` fournissent le contexte technique et les calculs justificatifs.
  - **Niveau 3 (Interdit d'affirmation)** : Les documents historiques, brouillons ou archives (ex. dossiers `Archives`, `00_Archives_Recherche`, `05_Gestion_Projet/Archives`) ne doivent JAMAIS être utilisés pour énoncer l'état actuel du robot, sauf si l'utilisateur demande explicitement l'historique d'une décision.
- **Auto-Vérification Pré-Génération (Sanity Check)** :
  - Avant de valider le message final, vérifier la cohérence interne entre tous les composants cités dans le message et les inventaires validés de la session. En cas de doute ou d'information manquante, expliciter la nuance plutôt que d'extrapoler.
- **Détection et Signalement Systématique des Désynchronisations CAO / Documentation** :
  - Dès qu'une divergence, un déphasage ou une contradiction apparaît entre la documentation technique écrite (dossiers, feuilles de route) et l'état réel de la CAO (audit métrologique JSON, modèle/captures PhysCAD, cotes effectives), vous avez l'OBLIGATION STRICTE de le signaler immédiatement et explicitement à l'utilisateur au lieu de poursuivre aveuglément sur le texte théorique.
  - Exposer clairement l'écart (État Documenté vs État CAO Réel) afin de trancher ensemble l'arbitrage et de réaligner immédiatement la documentation et les schémas vectoriels SVG sur la réalité validée en conception 3D.

## Posture d'Ingénierie Système & Décisions d'Expertise en Robotique Humanoïde
- **Exigence d'Excellence & Alignement Strict sur l'État de l'Art Mondial** :
  - Dans toutes ses analyses, diagnostics et propositions de conception (mécanique, cinématique, dynamique, câblage, thermique, asservissement), l'agent DOIT systématiquement adopter la posture d'un **architecte système senior en robotique humanoïde avancée**, calibré sur les standards des leaders mondiaux (Boston Dynamics Atlas, Tesla Optimus Gen 2, Unitree H1/G1, Figure 02).
- **Formulation Systématique de la Meilleure Hypothèse dès le Premier Jet (Zéro Rétropédalage par Simplisme)** :
  - L'agent ne doit JAMAIS proposer de compromis au rabais, de géométries hâtives ou d'impasses techniques sous-estimant la physique d'un humanoïde dynamique (ex: passages de câbles trop étroits provoquant un cisaillement, rayons de courbure trop faibles détruisant le cuivre par fatigue cyclique, connecteurs indémontables obligeant à dessouder en atelier, oubli des masses, inerties ou contraintes thermiques).
  - L'agent DOIT formuler d'emblée la **meilleure proposition argumentée**, étayée par les calculs physiques réels (RDM, cinématique, dynamique, thermique, électrotechnique) et les retours d'expérience industriels.
  - Une fois une solution techniquement démontrée et validée, l'agent **assume et maintient fermement sa décision** : il est formellement interdit de revenir sur une décision solide, de changer d'avis sans justification physique nouvelle ou de rétropédaler vers une solution bancale au moindre questionnement. L'agent doit au contraire expliciter la démonstration avec rigueur, chiffres et pédagogie pour dissiper les doutes.
- **Anticipation Holistique Systématique des Contraintes Réelles** :
  - **Cinématique & Torsion Dynamique du Harnais Électrique** :
    - Toujours analyser le comportement dynamique du faisceau sur toute la plage angulaire réelle (ex: lacet de taille +/- 90° à +/- 95°).
    - Respect absolu de la règle de torsion linéique admissible (`<= 0,6° / mm` à `1,0° / mm` max) et prédisposition d'une boucle de service libre (`L = 150 à 200 mm`).
    - Respect des rayons de courbure minimaux : `R >= 6 * Ø_câble` en statique, `R >= 10 * Ø_câble` en flexion/torsion cyclique continue.
    - Proscription absolue du cisaillement relatif ("effet guillotine") : deux cloisons en mouvement relatif ne doivent JAMAIS enserrer un faisceau dans deux orifices fermés superposés. Tout passage tournant doit s'ouvrir en encoche dégagée ou passer par un corridor axial ouvert avec boucle de service dédiée.
  - **Démontabilité & Maintenance Atelier (Zéro Dessoudage)** :
    - Tout passage de faisceau (lumière, passe-fil, tunnel de cloison) doit impérativement être dimensionné pour laisser passer les connecteurs complets pré-câblés (XT30, XT60, XT90, JST, Micro-Fit) sans jamais obliger à couper ou dessouder les lignes de puissance ou de communication lors de la maintenance en atelier.
    - Les passe-fils souples en élastomère (TPU) doivent être systématiquement conçus avec une fente latérale pour être amovibles sans déconnecter le faisceau.
  - **Cohérence Métrologique & Intégrité Matière (Usinage & Impression 3D)** :
    - Avant de poser une cote ou une lumière, recouper systématiquement les encombrements réels (bounding boxes, axes de rotation, bagues de roulements) dans le modèle CAO validé (ex: `01_Mecanique_et_Chassis/Torse_et_Bassin/Audits/AUDIT_METROLOGIQUE_Torse_et_Bassin.json`).
    - Toujours vérifier que les ponts de matière résiduels en alliage d'aluminium (7075-T6) ou polymère composite (PA12-CF) respectent les épaisseurs minimales d'usinabilité et de tenue mécanique (typiquement `> 2,5 à 3,0 mm` en 7075-T6 pour éviter toute déformation lors du fraisage CNC).

## Modélisation CAO (PhysCAD) & Quincaillerie Normalisée (McMaster-Carr)
- **Règles d'Or PhysCAD MCP (`:47173`) & Modèles Locaux (`64K`)** :
  - **Appels strictement séquentiels** : ne jamais lancer deux appels MCP PhysCAD en parallèle sur `:47173` (boucle UI/MCP monothread).
  - **Interdiction absolue d'`inspect_body` sur les moteurs RobStride liés** (`EL05`, `RS04`, `RS06`) : provoque un blocage OCCT (`~99% CPU`). Pour vérifier un jeu radial/axial avec un moteur, lire la BBox dans `AUDIT_METROLOGIQUE_*.json` ou afficher temporairement le composant via `view_setVisibility` + `view_capture`, puis restaurer la visibilité.
  - **Anti-overflow contexte (`64K`)** : sur les grands assemblages (`Torse_Full_All_Master.physcad`), ne jamais afficher `document_get` brut ni renvoyer de PNG base64 `view_capture` dans la conversation. Filtrer en Python (`Code/scripts/physcad_bridge/mcp_client.py`) pour n'imprimer que les lignes utiles, et sauvegarder les captures PNG dans `~/Documents/PhysCAD/_Bench_MCP_Sandbox/`.
  - **Aucune sauvegarde automatique sur disque** : laisser la validation finale d'un `.physcad` à `Cmd+S` / `Cmd+Z` (sauf demande explicite).
  - **Signatures API vérifiées (`PhysCAD v0.9.50`)** : `material_set` attend `bodies` (liste, pas `body`), `component_update` attend `id` + `patch: {"name": ...}`, `sketch_addRectangle` attend `corner1`/`corner2`, `view_lookAt` attend `body`/`face`/`plane`. **Toujours passer `"targets": ["<body_id>"]`** sur chaque `cut`/`join`/`intersect` (`model_extrude`, `model_cylinder`, `model_box`) — un `extent: "all"` sans `targets` traverse tous les corps sur la normale !
- **Références McMaster-Carr Systématiques (3D STEP)** :
  - Dès qu'un nouveau composant de visserie, fixation ou quincaillerie (vis CHC/FHC/BHC, écrous Nylstop, rondelles plates DIN 125A, rondelles Nord-Lock, entretoises nylon, inserts filetés, goupilles) est introduit, dimensionné ou modifié dans la documentation technique active, vous DEVEZ SYSTÉMATIQUEMENT :
    1. Renseigner sa **référence catalogue McMaster-Carr exacte** (à 9 caractères alphanumériques, ex. `92290A038`, `90631A105`) pour garantir la disponibilité du modèle 3D STEP.
    2. Documenter la **procédure pas-à-pas d'assemblage mécanique** : type de liaison, faces d'appui planes, orientation du composant (ex. dôme polyamide vers l'extérieur pour un écrou Nylstop) et méthode de répétition.
    3. Mettre à jour le **tableau synthétique des couples dynamométriques** de serrage recommandés (en N.m) et l'outillage d'atelier associé (taille de clé Allen, clé plate ou douille).
    4. Fournir SYSTÉMATIQUEMENT chaque référence catalogue dans le dialogue sous forme de **bloc de code isolé monoligne** (` ```text\n91292A118\n``` `) pour permettre à l'utilisateur de la copier en un seul clic sans aucun texte parasite.
- **Protocole de Vérification Stricte des Références Fournisseur & McMaster-Carr (Zéro Hallucination de Référence)** :
  - **Interdiction Formelle d'Extrapolation ou d'Invention Numérique** :
    - Il est formellement interdit de deviner, d'interpoler ou de restituer "de mémoire" un code catalogue alphanumérique (les séries McMaster-Carr ne sont pas linéaires et varient selon la matière, le pas métrique, le filetage total ou partiel et la longueur).
  - **Étape 1 — Recoupement Prioritaire avec l'Historique CAO et la BOM Active** :
    - Avant de chercher une référence, TOUJOURS inspecter si le composant exact existe déjà dans l'assemblage CAO du robot (ex. fichiers `01_Mecanique_et_Chassis/Torse_et_Bassin/Audits/AUDIT_METROLOGIQUE_Torse_et_Bassin.json`, noms d'occurrences CAO contenant un tag de pièce comme `[93625A150]`) ou dans [FINAL_Liste_Achats_BOM.md](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/05_Gestion_Projet/FINAL_Liste_Achats_BOM.md).
    - Si une référence est déjà certifiée et implantée dans la CAO pour une taille donnée (ex: écrou Nylstop M4 = `93625A150`), elle DOIT être reprise à l'identique pour assurer la cohérence des approvisionnements.
  - **Étape 2 — Validation Multi-Critères Obligatoire sur le Catalogue Réel** :
    - Pour tout nouveau composant de fixation, vous DEVEZ formellement vérifier les 6 critères physiques sur le catalogue McMaster-Carr (via recherche web ou documentation technique officielle) avant de délivrer le code :
      1. *Système d'unités* : Métrique obligatoire (System of Measurement = Metric). Zéro visserie impériale en pouces.
      2. *Diamètre nominal & Pas* : Pas métrique standard (Coarse) ou fin (Fine) clairement identifié (ex. M4 × 0,7 mm).
      3. *Longueur exacte* : Longueur sous tête pour les vis à tête cylindrique CHC / bombée BHC, ou longueur totale pour les vis à tête fraisée FHC.
      4. *Nuance de matériau & Traitement* : Inox 18-8 standard (A2 / 304), Inox 316 marine (A4), Acier allié haute résistance classe 12.9 (Black-Oxide ou zingué).
      5. *Type de filetage* : Filetage total (Fully Threaded) ou partiel avec longueur non filetée.
      6. *Norme géométrique* : DIN 912 / ISO 4762 (CHC), DIN 7991 / ISO 10642 (FHC), ISO 7380 (BHC), DIN 985 (Nylstop), DIN 125A (Rondelle).
  - **Étape 3 — Contrôle de Compatibilité CAO 3D STEP** :
    - Vérifier que la référence sélectionnée dispose bien d'un modèle CAO 3D téléchargeable (icône CAD / 3D STEP disponible dans le catalogue McMaster).
  - **Étape 4 — Isolement Monoligne pour Copier-Coller en 1 Clic** :
    - Comme stipulé dans la règle d'ergonomie, chaque code final validé doit être délivré dans son bloc ` ```text ` isolé, sans nom de pièce ni texte dans le bloc, pour garantir un copier-coller immédiat sans manipulation manuelle.
  - **Règle Stricte d'Interdiction d'Extrapolation Numérique de Longueur** :
    - Sur le catalogue McMaster-Carr, les codes de vis ne suivent AUCUNE progression arithmétique ou incrémentale sur la longueur. Par exemple, pour les vis CHC M5 DIN 912 : `91292A128` correspond à une vis M5 x 20 mm en Inox 18-8, tandis que `91290A130` est une vis M5 x 30 mm en acier allié noir (et non une 20 mm !).
    - L'agent a l'OBLIGATION STRICTE de croiser la ligne (Diamètre nominal x Pas) ET la colonne exacte (Longueur sous tête x Matériau) directement sur le tableau officiel de McMaster-Carr avant d'énoncer une référence.
  - **Répertoire de Référence des Visseries et Fixations Certifiées D-Bot** :
    - Vis CHC M5 x 20 mm Inox 18-8 (DIN 912, filetage total) : `91292A128`
    - Vis CHC M5 x 20 mm Acier allié 12.9 Black-Oxide (DIN 912) : `91290A128`
    - Vis CHC M5 x 35 mm Acier allié 12.9 Black-Oxide (DIN 912) : `91290A661`
    - Vis BHC M5 x 20 mm Inox 18-8 (ISO 7380) : `92095A214`
    - Vis CHC M4 x 16 mm Inox 18-8 (DIN 912) : `91292A118`
    - Rondelle plate DIN 125A M5 Inox 18-8 : `93475A240`
    - Rondelle plate DIN 125A M4 Inox 18-8 : `93475A230`
    - Écrou autobloquant Nylstop DIN 985 M4 Inox 18-8 : `93625A150`
    - Écrou autobloquant Nylstop DIN 985 M5 Inox 18-8 : `93625A160`

## Cartographie des Usinages, Chanfreins, Fraisures & Ébavurages d'Atelier
- **Obligation de Spécification des Chanfreins & Cassages d'Arêtes** :
  - Aucun perçage, chambrage, fraisure conique ou chant débité ne doit être laissé sans spécification géométrique d'ébavurage dans les dossiers techniques d'usinage (C500 ou atelier).
  - Pour chaque opération de perçage ou de découpe, vous DEVEZ SYSTÉMATIQUEMENT mettre à jour la section et le **tableau récapitulatif des chanfreins et fraisures** du dossier technique concerné :
    - Chanfrein d'entrée et de sortie sur perçages lisses débouchants (typiquement `0,2 mm × 45°` à `0,3 mm × 45°`) pour éliminer le morfil de perçage et garantir une assise métal-métal parfaitement plane sous tête de vis, sous entretoise ou sous rondelle.
    - Fraisures coniques à 90° (vis FHC) : spécifier le diamètre de fraisure supérieur et la profondeur exacte pour un **noyage à fleur rigoureux à 0,0 mm** (zéro saillie de tête).
    - Chants débités et bords sciés : cassage d'arête systématique (typiquement `0,5 mm × 45°`).
    - Pliures et congés d'appui : chanfreinage adapté (`0,5 mm × 45°`) pour éviter le contact franc sur le congé intérieur naturel des profilés marchands.
- **Doctrine Système "Zéro Lamage & Zéro Fraisure" sur Flasques et Semelles Minces (<= 10 mm)** :
  - Sur toute pièce d'assemblage ou traverse usinée en aluminium 7075-T6 d'épaisseur inférieure ou égale à 10 mm (notamment la semelle de la selle de pont, brides de fixation ou cornières), les **lamages cylindriques pour têtes CHC et les fraisures coniques pour têtes FHC sont formellement proscrits**, sauf impératif absolu de carénage affleurant.
  - *Justification mécanique* : Un lamage de profondeur 5 à 6 mm dans une section de 10 mm ampute 50 à 60% de l'épaisseur utile, créant une concentration de contraintes critique et réduisant drastiquement la résistance à la flexion et à l'arrachement sous précharge.
  - *Standard requis* : Perçage lisse débouchant au diamètre standard (ex. Ø 5,30 mm pour vis M5) avec appui plan direct sur face brute usinée, équipé systématiquement d'une rondelle plate DIN 125A pour répartir la pression de matage, et vis CHC ou BHC à tête apparente. Chanfrein d'entrée/sortie `0,2 mm × 45°` pour supprimer le morfil.

## Inspection Visuelle Multimodale de la CAO & Bibliothèque Hors-Git
- **Localisation des Snapshots CAO Haute Définition** :
  - Les rendus et captures d'écran de l'assemblage complet et de chaque pièce isolée sont générés dans le dossier souverain externe (hors-Git) :
    `/Users/Shared/Mon Google Drive Physique/Exports_CAO_DBot/01_Torse_et_Bassin/Visual_Snapshots/`
    - `Vues_Ensemble/` : `10` vues globales de l'assemblage CAO (`01_vue_face`, `02_vue_arriere`, `03_vue_dessus`, `04_vue_dessous`, `05_vue_profil_droit`, `06_vue_profil_gauche`, `07_vue_isometrique`, `08_vue_iso_avant_gauche`, plus `09_vue_interne_squelette_iso` et `10_vue_interne_profil` avec carénages externes masqués).
    - `Pieces_Isolees/<nom_piece>/` : Pack complet à `8` vues (`_iso.png`, `_iso_opposee.png`, `_face.png`, `_arriere.png`, `_dessus.png`, `_dessous.png`, `_profil_droit.png`, `_profil_gauche.png`) + pack FEA complet pour les pièces structurelles.
    - `Assemblages/<nom_assemblage>/` : Modèles `.FCStd` multi-composants résolus par CalculiX, cartographies spectrales `_VonMises.png` et lanceurs 1-clic `.command`.
- **Interdiction Stricte de Pollution du Répertoire Git (`media/`)** :
  - Il est FORMELLEMENT INTERDIT de copier, dupliquer ou commiter ces captures de pièces brutes ou modèles `.FCStd` volumineux dans le sous-dossier `media/` de la documentation Git (`Documentation/.../media`).
- **Protocole d'Inspection Visuelle Réelle à la Volée (Dépassement des Bounding Boxes & Anti-Extrapolation)** :
  - Pour toute analyse géométrique, étude d'encombrement, vérification d'interférence, cotation ou dimensionnement d'un composant, l'agent ne doit **JAMAIS** se contenter de la boîte englobante rectangulaire aveugle (`bounding_box_mm` du JSON).
  - Interdiction formelle d'extrapoler l'épaisseur d'une semelle, d'un flasque ou d'une bride à partir de la bounding box Z (cas d'école : pour la selle de pont, la bounding box Z globale est de 22,0 mm car elle intègre la saillie des joues de centrage de 10,0 mm et la semelle de 12,0 mm, alors que la traverse de fixation ne mesure que 10,0 mm d'épaisseur !).
  - L'agent a l'**OBLIGATION STRICTE** d'inspecter visuellement la morphologie réelle de la pièce en ouvrant avec `read_file` **toutes les vues disponibles pertinentes du pack complet** (`_iso`, `_iso_opposee`, `_face`, `_arriere`, `_dessus`, `_dessous`, `_profil_droit`, `_profil_gauche`) dans `/Users/Shared/Mon Google Drive Physique/Exports_CAO_DBot/01_Torse_et_Bassin/Visual_Snapshots/Pieces_Isolees/<nom_piece>/`.
  - **Interdiction de conclure sur une vue unique (`_iso.png`)** : ne jamais affirmer l'absence d'un perçage, d'alvéoles, d'un lamage ou d'une découpe (ni proposer une modification CAO) sur la seule vue `_iso.png` — des détails sur les faces arrière, dessous ou latérales sont masqués ou ombragés en isométrique simple.
  - **Vérification d'orientation Avant / Arrière (`Vues_Ensemble/` & Rotation `180 deg` Tête <-> Torse)** : recouper systématiquement `01_vue_face`, `02_vue_arriere`, `05_vue_profil_droit`, `06_vue_profil_gauche`, `07_vue_isometrique` et `08_vue_iso_avant_gauche` (ainsi que `09`/`10` pour les volumes internes) avant d'associer `+X` / `-X` à l'avant ou à l'arrière : dans **`Torse-123` / `Torse_Full_All_Master`**, le **dos physique est côté `+X`** (connecteur XT30/CAN `EL05_Cou`, `Platine_Connectique_Facade`, extraction batteries) et la **poitrine avant côté `-X`** — soit **`180 deg` inversé** par rapport à **`Tete_Cou_Master` (REP 103 : `+X` = avant, `-X` = arrière)**. Tout transfert géométrique entre ces deux fichiers impose donc **`+X` <-> `-X` (et `+Y` <-> `-Y`)** !
  - Recouper systématiquement ces vues avec le modèle/captures PhysCAD et les cotes réelles de `AUDIT_METROLOGIQUE_*.json` avant d'émettre des cotes ou de concevoir des schémas vectoriels SVG.
- **Protocole d'Auto-Vérification Visuelle Obligatoire après Génération d'Images** :
  - Dès qu'une image (snapshot CAO, cartographie FEA `_VonMises.png`, ou schéma vectoriel SVG) est générée par script, l'agent a l'**OBLIGATION STRICTE** de l'ouvrir et de l'inspecter visuellement une par une avec l'outil `read_file` avant de formuler sa réponse.
  - L'agent doit contrôler de manière autonome :
    1. *Intégrité et Cadrage* : L'image n'est ni vide, ni blanche, ni minuscule ; la pièce ou le maillage occupe 80 à 90% de la hauteur utile (via `view.fitAll()` + ajustement `OrthographicCamera height`).
    2. *Spectre Chromatique FEA Réel* : Le maillage 3D affiche bien les couleurs spectrales de contraintes Von Mises (bleu -> cyan -> vert -> jaune -> rouge) issues de `CCX_Results`, et non un simple ombrage CAO gris.
    3. *Échelle et Bandeau d'Ingénierie* : La barre d'échelle verticale (`Von Mises (MPa)`) est graduée avec les bornes exactes `[min, max]` du calcul, et toutes les lignes de métriques s'inscrivent dans la carte supérieure gauche avec une marge suffisante sans débordement.
  - Si un défaut visuel est détecté à l'ouverture, l'agent DOIT corriger le script et régénérer l'image de manière autonome avant de présenter le livrable à l'utilisateur.

## Standardisation du Pack Technique Autonome : Pièces Isolées & Assemblages (Exports_CAO_DBot)
- **1. Règle d'Organisation par Pièce Isolée (`Pieces_Isolees/<nom_piece>/`)** :
  - Tout composant isolé du robot D-Bot dispose d'un **pack technique complet et autonome** regroupé dans :
    `/Users/Shared/Mon Google Drive Physique/Exports_CAO_DBot/01_Torse_et_Bassin/Visual_Snapshots/Pieces_Isolees/<nom_piece>/`
  - Contenu standardisé :
    1. *Pack Visuel Complet 8 Vues (6 Orthogonales + 2 Iso Opposées)* : `<nom_piece>_iso.png`, `<nom_piece>_iso_opposee.png`, `<nom_piece>_face.png`, `<nom_piece>_arriere.png`, `<nom_piece>_dessus.png`, `<nom_piece>_dessous.png`, `<nom_piece>_profil_droit.png`, `<nom_piece>_profil_gauche.png`.
    2. *Modèle de Simulation FEM FreeCAD* (pour les pièces structurelles calculées) : `<nom_piece>_FEA_Results.FCStd` ou `<nom_piece>_FEA_Tangage.FCStd` contenant l'arbre complet CalculiX (`CCX_Results`), le maillage Gmsh C3D10 et les conditions aux limites.
    3. *Cartographie Chromatique FEA* : `<nom_piece>_VonMises.png` (rendu HD du maillage 3D coloré par les scalaires Von Mises CalculiX avec colorbar MPa et carte de synthèse).
    4. *Lanceur 1-Clic macOS* : `Ouvrir_Simulation_FreeCAD.command` ou `Ouvrir_Simulation_Tangage.command`.
  - **Répertoires de pièces structurelles avec FEA certifiée** :
    - `Pieces_Isolees/Bride_d'epaule_RS-04/` : `Bride_epaule_RS04_FEA_Results.FCStd` (42 815 nœuds, crête 85,0 MPa, Sf = 5,92 sous 500 N combiné) + `Bride_epaule_RS04_VonMises.png`.
    - `Pieces_Isolees/Corniere_haute/` : `Corniere_haute_FEA_Results.FCStd` (27 478 nœuds, crête 84,7 MPa, Sf P95 = 11,2) + `Corniere_haute_VonMises.png`.
    - `Pieces_Isolees/Corniere_basse/` : `Corniere_basse_FEA_Results.FCStd` (47 126 nœuds, crête 67,9 MPa, Sf P95 = 13,1) + `Corniere_basse_VonMises.png`.
    - `Pieces_Isolees/colonne_vertébrale/` : `colonne_basse_FEA_Tangage.FCStd` (53 958 nœuds, crête 106,8 MPa, Sf P95 = 4,7) + `colonne_basse_Tangage_VonMises.png`.
- **2. Règle d'Organisation par Assemblage Structurel (`Assemblages/<nom_assemblage>/`)** :
  - Les simulations multi-composants sont centralisées dans :
    `/Users/Shared/Mon Google Drive Physique/Exports_CAO_DBot/01_Torse_et_Bassin/Visual_Snapshots/Assemblages/`
  - **Répertoires d'assemblages actifs avec FEA CalculiX certifiée** :
    1. *Colonne Vertébrale Complète Sandwich 15 mm* (`Assemblages/colonne_vertébrale_complete/`) :
       - `colonne_complete_FEA_Tangage.FCStd` (Plaque basse + Plaque haute + 2 Éclisses 5 mm, 125 490 nœuds C3D10, crête 81,1 MPa, flèche 0,384 mm).
       - `colonne_complete_Tangage_VonMises.png` & `Ouvrir_Simulation_Tangage.command`.
    2. *Ossature Primaire Globale du Torse — Spaceframe 3D* (`Assemblages/torse_complet_global/`) :
       - `Torse_Global_Assembly_FEA_Results.FCStd` : Assemblage structurel complet intégrant les **15 solides CAO réels** (Waist Plate, 2 Équerres Waist, Colonne Sandwich 15 mm, Équerre de Cou, Plaque de Cou, 2 Tubes d'épaules, 2 Brides d'épaules, 2 Cornières Hautes, Ceinture Ventrale 7075-T6 et 2 Cornières Basses — *sans le support batterie PA12-CF non-porteur*), maillé à **156 846 nœuds** (82 003 éléments C3D10) et résolu par CalculiX sous flexion sagittale d'arrêt d'urgence (`F_x = 328 N`, `M_pitch = 140 N.m` : `CCX_Results`, crête `62,11 MPa` soit `-23,4 %` par rapport à la colonne seule grâce au partage d'effort des cornières, P95 zone basse `15,25 MPa`, flèche totale au cou `0,622 mm`, `Sf = 8,13` crête / `33,1` P95).
       - `Torse_Global_Assembly_VonMises.png` & `Ouvrir_Simulation_Torse_Global.command`.
- **Zéro Fichier Volant à la Racine (`Exports_CAO_DBot/`)** :
  - Aucun fichier temporaire de simulation (`.FCStd`, `.FCBak`, scripts ou logs) ne doit être abandonné à la racine de `Exports_CAO_DBot/`. Tout livrable doit être classé dans `Pieces_Isolees/<nom_piece>/` ou `Assemblages/<nom_assemblage>/`.

## Export CAO Souverain & Hygiène de la Bibliothèque STEP (Zéro Fichier Orphelin)
- **Principe d'Intégrité Stricte de la Bibliothèque B-Rep (`Bibliotheque_Composants_STEP`)** :
  - Le dossier souverain `/Users/Shared/Mon Google Drive Physique/Exports_CAO_DBot/Bibliotheque_Composants_STEP/` centralise les solides B-Rep uniques du robot pour reconstruction dans FreeCAD.
  - La bibliothèque doit être en TOUT TEMPS rigoureusement synchronisée avec le manifeste actif `dbot_cad_manifest.json` : chaque fichier `.step` présent sur disque doit obligatoirement correspondre à un composant actif de la maquette numérique.
- **Archive Fusion 360 & Audit CLI (`clean_sovereign_library.py` / `clean_visual_snapshots.py`)** :
  - Les anciens scripts Fusion 360 (`ExportSovereignCAD.py`, `AuditTorse.py`) sont conservés uniquement à titre d'archive historique.
  - Pour auditer ou purger manuellement les fichiers STEP / dossiers de snapshots orphelins hors CAO, utiliser :
    `/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/scripts/cad_tools/clean_sovereign_library.py" --purge`
    `/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/scripts/cad_tools/clean_visual_snapshots.py" --purge`

## Calculs RDM & Analyses par Éléments Finis (FEA) — Auditabilité, Cartographies & Répertoire des Résultats
- **Consultation Immédiate des Spécifications et Résultats FEA** :
  - Toute question ou vérification portant sur les calculs RDM, les hypothèses de charge ou les résultats d'éléments finis du Torse et du Bassin doit systématiquement s'appuyer sur le dossier de référence central :
    `01_Mecanique_et_Chassis/Torse_et_Bassin/DOSSIER_TECHNIQUE_Calculs_FEA_Torse_et_Bassin.md`
  - Les scripts Python souverains de simulation et de post-traitement associés sont stockés dans :
    - `Code/scripts/freecad/simulate_torse_global_assembly.py` (Simulation FEA globale des 15 corps de l'ossature primaire du torse).
    - `Code/scripts/freecad/simulate_colonne_complete_assembly.py` (Simulation FEA de l'assemblage sandwich 15 mm de la colonne).
    - `Code/scripts/freecad/simulate_colonne_vertebrale.py` (Simulation FEA des segments bas et haut isolés).
    - `Code/scripts/freecad/simulate_corniere_haute.py` & `Code/scripts/freecad/simulate_corniere_basse.py` (Simulations FEA des cornières en lacet).
    - `Code/scripts/freecad/simulate_bride_epaule.py` (Simulation FEA de la bride d'épaule RS-04).
    - `Code/scripts/cad_tools/export_all_fea_snapshots.py` (Générateur automatique des cartographies HD `_VonMises.png` via FreeCAD GUI OpenGL).
- **Règle Inviolable d'Exécution FEA Souveraine (Option B Exclusivement — Source Unique de Vérité)** :
  - Il est **FORMELLEMENT INTERDIT** de produire de fausses images FEA (ex: simple rendu CAO gris ombré avec texte superposé) ou de restituer des valeurs estimées sans résolution effective du solveur.
  - Toute cartographie `_VonMises.png` DOIT provenir d'une véritable résolution CalculiX (`ccx`) + Gmsh dont l'objet `CCX_Results` (`Fem::FemResultObjectPython`) est sauvegardé dans le fichier `.FCStd` correspondant, et dont le maillage 3D est coloré nœud par nœud via `mesh_vo.setNodeColorByScalars(res_obj.NodeNumbers, mapped_scalars)`.
  - **Étalonnage Chromatique `[-1.0, +1.0]` & Direction de Force (`con_force.Direction`) dans FreeCAD FEM** :
    1. *Vecteur directionnel de force* : Dans FreeCAD FEM, `con_force.DirectionVector` est en lecture seule et recalculé depuis `con_force.Direction`. Ne jamais écrire uniquement `con_force.DirectionVector = FreeCAD.Vector(1,0,0)` sans assigner une arête géométrique rectiligne `con_force.Direction = (part_obj, ["Edge..."])` (faute de quoi FreeCAD applique l'effort selon la normale à la face sélectionnée).
    2. *Spectre complet Bleu-Cyan-Vert-Jaune-Rouge* : La méthode C++ `ViewProviderFemMesh::setNodeColorByScalars` de FreeCAD utilise une palette signée `[-max, +max]` où `0.0` correspond au **Vert** (`(0, 255, 0)`), `-max` au **Bleu** (`(0, 0, 255)`) et `+max` au **Rouge** (`(255, 0, 0)`). Pour les grandeurs positives comme `vonMises`, il est obligatoire de projeter `[vm_min, vm_scale_max]` sur `[-1.0, +1.0]` avant d'appeler `setNodeColorByScalars` afin que `0 MPa` soit rendu en **Bleu profond** et que le maillage concorde à 100% avec l'échelle latérale.
  - **Modélisation des Assemblages Fermés (Prévention des Boucles MPC `*TIE`)** : Sur les structures fermées hyperstatiques (comme le caisson spatial du torse), ne jamais chaîner des contraintes `ConstraintTie` (`*TIE`) en boucle fermée, ce qui fait boucler indéfiniment la routine `cascade.c` de CalculiX. Toujours unifier les sous-ensembles en contact franc et modéliser les cales de serrage boulonné aux interfaces pour obtenir un solide B-Rep continu (`Solids = 1`) avant maillage Gmsh.
  - **Exécution Non-Bloquante de FreeCAD GUI sur macOS** : Pour exécuter un script de rendu OpenGL avec `/Applications/FreeCAD.app/Contents/Resources/bin/FreeCAD <script.py>`, toujours préfixer par `PYTHONIOENCODING=utf-8`, appeler la fonction d'export au niveau top-level du fichier (ne jamais la bloquer derrière `if __name__ == "__main__":` qui n'est pas déclenché par l'interpréteur macro de FreeCAD) et fermer explicitement la fenêtre en fin de script via `FreeCADGui.getMainWindow().close()`.
- **Interdiction Formelle d'Efforts Arbitraires (Zéro Force « Magique »)** :
  - Aucun effort ponctuel, pression, couple ou condition de Neumann ne doit être injecté arbitrairement ou « de mémoire » dans un script ou deck de simulation FEA (FreeCAD / CalculiX / ccx).
  - Tout chargement mécanique DOIT être formellement et explicitement dérivé de la physique réelle du robot D-Bot :
    1. *Masse et Répartition Inertielles* : Masse effective du sous-ensemble et position métrologique exacte de son centre de gravité (CoG) extraite de la maquette numérique CAO.
    2. *Accélérations et Décélérations Réelles* : Prise en compte des cas de freinage d'urgence (E-Stop avec décélération typique `gamma = 1,5 g = 14,7 m/s^2` à pleine vitesse de marche `1,2 m/s`) ou butée dynamique brutale.
    3. *Couples Moteurs Certifiés* : Utilisation stricte des couples de calage crête et nominaux des actionneurs RobStride issus des fiches constructeur certifiées (sous 48 V).
    4. *Coefficients Dynamiques Normatifs* : Application des facteurs de choc et de transfert d'inertie de marche bipède (`k_dyn = 1,8 à 2,1` selon Eurocode 9 et l'état de l'art en robotique humanoïde).
- **Dérivation Analytique Explicite & Formulation Mathématique en Texte Clair** :
  - Pour chaque cas de charge modélisé, le dossier technique (`DOSSIER_TECHNIQUE_Calculs_FEA_...md`) doit obligatoirement expliciter la chaîne de calcul analytique complète :
    - Équations mécaniques explicites en texte clair ASCII (rappel : zéro dollar, zéro LaTeX) : `F = M / d`, `F = m * a * k_dyn`, `Sigma = M * y / I_z`, etc.
    - Bras de levier métrologiques extraits des cotes B-Rep CAO certifiées (`d`, `L`, coordonnées X, Y, Z).
    - Démonstration de l'équivalence statique en cas de déport du point d'application (garantie que le moment de renversement résultant à l'encastrement `M_base = F * L` demeure rigoureusement identique entre le calcul de pièce isolée et l'assemblage complet).
- **Tableau Systématique de Traçabilité des Hypothèses FEA** :
  - Tout dossier technique comportant des simulations numériques doit inclure dès sa section méthodologique un **tableau de traçabilité d'auditabilité** détaillant :
    - *Colonnes obligatoires* : Cas de charge | Axe/Plan cinématique | Sollicitation principale | Source motrice ou inertielle | Grandeur physique source | Bras de levier CAO (mm) | Formule analytique | Effort appliqué FEA (N) | Moment équivalent à l'encastrement (N.m) | Critère normatif d'acceptation.
- **Distinction Stricte entre Contrainte Crête et Percentile 95 (P95)** :
  - Tout compte-rendu ou script d'exploitation FEA doit obligatoirement distinguer :
    1. `Sigma_peak` (capturant les singularités numériques de maillage sur les arêtes d'encastrement) avec son facteur de sécurité associé `Sf_peak = Re / Sigma_peak`.
    2. `Sigma_P95` (reflétant la contrainte volumique nominale réelle subie par 95% de la matière de la pièce) avec son facteur de sécurité `Sf_P95 = Re / Sigma_P95`.
  - Seul `Sigma_P95` fait foi pour la résistance en fatigue cyclique (marche à 1,5 Hz, limite d'endurance Wöhler à 10^7 cycles).
- **Standards de Maillage et Intégrité Numérique (Gmsh / Netgen)** :
  - Utilisation systématique d'éléments volumiques tétraédriques quadratiques de second ordre (**C3D10** à 10 nœuds).
  - Contrôle du Jacobien strictement positif (`Jacobien min > 0,35`) sur 100% des éléments du maillage, avec zéro élément retourné ou dégénéré.

