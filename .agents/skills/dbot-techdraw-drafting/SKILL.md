---
name: dbot-techdraw-drafting
description: >-
  Génère des plans d'atelier 2D cotés (ISO 5457 / ISO 7200) dans FreeCAD TechDraw
  via le serveur MCP `freecad` (`neka-nat/freecad-mcp`) et le module pérenne
  `Code/scripts/freecad/mcp_techdraw_workflow.py`, avec introspection géométrique
  sans index EdgeN en dur, textes horizontaux/verticaux et post-traitement SVG.
---

# Workflow de Référence — Generative Drafting 2D TechDraw D-Bot

Utiliser cette compétence dès que l'utilisateur demande un plan 2D coté, une mise en plan TechDraw ou une fiche d'usinage CNC C500 pour une pièce du robot D-Bot.

**Document de référence complet** : `Annexes/Outils_de_Travail/MCP_Fusion360/FINAL_WORKFLOW_Drafting_2D_TechDraw_MCP_FreeCAD.md`
**Module Python à importer** : `Code/scripts/freecad/mcp_techdraw_workflow.py`

## 1. Prérequis

1. Vérifier que le serveur MCP `freecad` GUI est actif (`get_rpc_status` -> `rpc_server: running`, `gui_dispatch.ready: true`).
2. Ne **jamais** modifier ni sauvegarder le `.FCStd` maître source : toujours copier `Shape` dans un nouveau document dédié via `prepare_centered_part()`.

## 2. Séquence Obligatoire en 5 Étapes

1. **Isolation & feuille ISO A3** :
   - Importer `mcp_techdraw_workflow as td` depuis `/Users/Shared/Mon Google Drive Physique/Documentation/Code/scripts/freecad`.
   - Créer le document isolé, appeler `td.prepare_centered_part()`, `td.create_iso_a3_page()` (répartir les libellés longs entre `supplementary_title_1` et `supplementary_title_2`), puis `td.add_standard_views()`.
2. **Introspection géométrique (`getEdgeBySelection`)** :
   - `add_standard_views()` attend automatiquement la fin du calcul HLR asynchrone (`wait_for_hlr`).
   - Appeler `geo = td.inspect_projected_geometry(view)` : ne **jamais** coder en dur d'index `EdgeN` ou `VertexN`, et toujours utiliser les coordonnées `(cx, cy)` retournées par `inspect_projected_geometry()` (issue de `getEdgeBySelection()`, dont `+Y` correspond au haut de la feuille, contrairement à `getVisibleEdges()`).
3. **Entraxes centre-à-centre & cotes sans texte penché** :
   - Pour tout entraxe entre perçages, créer deux sommets cosmétiques centraux avec `td.add_center_cosmetic_vertex(doc, view, cx, cy)` et coter entre ces deux `Vertex` (sinon `DistanceX`/`DistanceY` entre cercles mesure l'écart bord-à-bord).
   - Utiliser `td.add_iso_dimension(...)` : `ISO Referencing` est appliqué par défaut sur `Diameter` / `Radius` (textes strictement horizontaux) et `ISO Oriented` sur `DistanceX` / `DistanceY`.
   - Placer chaque cote radiale dans le **même quadrant** que son cercle/arc cible et étager les `DistanceX` hors de la vue pour éviter tout croisement ou chevauchement.
   - Contrôler chaque tuple `(dim, raw_val)` retourné face au `BoundBox` et aux diamètres nominaux.
4. **Export & post-traitement SVG** :
   - Appeler `td.export_plan(doc, page, svg_out, pdf_out, postprocess=True)` (injecte le fond `#ffffff`, unifie `#000000`, purge les groupes `#ffffff` vides et remplace `osifont` par `Helvetica, Arial, sans-serif`).
5. **Boucle d'inspection visuelle obligatoire** :
   - Lire le PDF exporté avec `read_file` **et** rasteriser le SVG normalisé (`qlmanage -t -s 1600 -o /tmp <svg>`) pour inspection visuelle avant livraison. Ajuster `(X, Y)` ou raccourcir un libellé de cote en 1 passe si un recouvrement subsiste, puis supprimer les fichiers temporaires de `/tmp/`.

## 3. Règles d'Hygiène du Dépôt

- Zéro symbole dollar et zéro syntaxe LaTeX dans la documentation et les réponses.
- Ne créer aucun fichier image/SVG orphelin dans le dépôt : tout SVG conservé doit être immédiatement référencé dans un document Markdown actif.
