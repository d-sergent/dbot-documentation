---
type: final
title: Workflow de Référence — Generative Drafting 2D TechDraw via MCP FreeCAD
subsystem: Outils_de_Travail
status: active
superseded_by: ""
updated: 2026-12-26
depends_on:
  - ./GUIDE_COMPLET_Ecosysteme_MCP_Robotique_CAO_FEA_D-Bot.md
  - ../Export_CAO/GUIDE_Sauvegarde_Souveraine_Fusion360_vers_FreeCAD.md
  - ../PhysCAD/GUIDE_COMPLET_PhysCAD_Installation_MCP_et_Evaluation_D-Bot.md
---

# FINAL - Workflow de Référence : Generative Drafting 2D TechDraw via MCP FreeCAD

> **Statut** : **Standard de référence officiel D-Bot (Niveau 1)** — Meilleur résultat validé à ce jour pour la génération automatisée de plans d'atelier 2D cotés (usinage CNC C500, format ISO 5457 / ISO 7200).
> **Validation** : Testé et certifié le **2026-12-04** sur `Waist_Plate_7075 [ASV1_100_02A]` sous **FreeCAD 1.1.3** piloté par **`neka-nat/freecad-mcp` (`v0.1.33`)**.
> **Outillage pérenne** : [`mcp_techdraw_workflow.py`](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/Code/scripts/freecad/mcp_techdraw_workflow.py) · Skill [`.agents/skills/dbot-techdraw-drafting/SKILL.md`](file:///Users/Shared/Mon%20Google%20Drive%20Physique/Documentation/.agents/skills/dbot-techdraw-drafting/SKILL.md).

## 📑 Sommaire

- [1. Positionnement : Pourquoi ce Workflow est la Référence Officielle D-Bot](#1-positionnement--pourquoi-ce-workflow-est-la-référence-officielle-d-bot)
- [2. Architecture du Pipeline Validé en 5 Étapes](#2-architecture-du-pipeline-validé-en-5-étapes)
- [3. Les 7 Règles d'Or Immuables (Pièges Résolus)](#3-les-7-règles-dor-immuables-pièges-résolus)
- [4. Utilisation du Module Pérenne `mcp_techdraw_workflow.py`](#4-utilisation-du-module-pérenne-mcp_techdraw_workflowpy)
- [5. Résultat de Référence Validé : `Waist_Plate_7075` (`ASV1_100_02A`)](#5-résultat-de-référence-validé--waist_plate_7075-asv1_100_02a)
- [6. Checklist de Validation avant Livraison Atelier C500](#6-checklist-de-validation-avant-livraison-atelier-c500)

---

## 1. Positionnement : Pourquoi ce Workflow est la Référence Officielle D-Bot

Avant le déploiement du serveur MCP FreeCAD GUI (`neka-nat/freecad-mcp`), deux approches coexistaient avec des compromis importants. Ce tableau acte le choix de référence pour toutes les pièces prismatiques et usinées C500 :

| Critère d'Ingénierie | Ancienne voie `freecadcmd` headless (`generative_drafting.py`) | Pipeline SVG pur (`dxf_to_dimensioned_drawing.py`) | **Workflow Référence MCP FreeCAD GUI (`mcp_techdraw_workflow.py`)** |
| :--- | :--- | :--- | :--- |
| **Source géométrique** | `.STEP` B-Rep | `.DXF` 2D exporté de Fusion | **B-Rep 3D natif** (`.FCStd` ou `.STEP`) |
| **Accrochage des cotes** | Fragile (`Edge24`, `Edge83` codés en dur) | Calcul analytique sur courbes DXF | **Introspection dynamique `getEdgeBySelection()`** (zéro index en dur) |
| **Vérification des cotes** | Aucune en headless | Lecture scriptée | **Contrôle direct via `dim.getRawValue()`** en mm |
| **Export `TechDrawGui` (PDF/SVG)** | Bloqué (`has_gui = False`) | SVG natif uniquement | **Complet** (`exportPageAsPdf` + `exportPageAsSvg` normalisé) |
| **Reprise manuelle dans FreeCAD** | Limitée (cotes souvent décalées) | Impossible (SVG figé, pas de `.FCStd`) | **100 % éditable** (feuille TechDraw + `.FCStd` natif) |
| **Boucle de contrôle visuel** | Aucune | Manuelle | **Fermée par l'agent** (PDF + SVG rasterisé) |

> [!NOTE]
> Les scripts historiques (`generative_drafting.py`, `generate_expert_technical_drawing.py`) restent conservés en support, mais toute nouvelle mise en plan d'atelier 2D D-Bot doit suivre ce workflow de référence.

> [!TIP]
> **Mise à jour `26/12/2026` — Complémentarité avec PhysCAD `v0.9.47`** : suite au benchmark A/B réalisé sur `Waist_Plate_7075`, le **generative drafting natif de PhysCAD (`drawing_*` MCP)** est désormais recommandé en **première intention** pour la production rapide de plans d'atelier 2D courants (vues exactes, coupe hachurée `A-A`, `32` cotes auto, GD&T ISO, état de surface `Ra 1,6` et exports natifs `PDF + SVG + DXF 1:1` en `~15 s` — voir [Section 5.3 du Guide PhysCAD](../PhysCAD/GUIDE_COMPLET_PhysCAD_Installation_MCP_et_Evaluation_D-Bot.md#53-generative-drafting-2d-iso--comparatif-ab-vs-freecad-techdraw)). Le présent workflow **`mcp_techdraw_workflow.py`** demeure la **référence 100 % open-source souveraine (LGPL)**, sans dépendance à un logiciel propriétaire.

---

## 2. Architecture du Pipeline Validé en 5 Étapes

1. **Isolation de la pièce B-Rep** : copier le solide depuis l'assemblage source (`Shape.copy()`), le recentrer autour de `XY = (0, 0)` et `ZMin = 0` dans un document temporaire ou dédié, sans jamais modifier ni sauvegarder l'assemblage maître (ex. `DBot_Torse_et_Bassin_Souverain.FCStd`).
2. **Mise en page ISO 5457 / ISO 7200 et attente HLR** : instancier la feuille A3 `A3_Landscape_ISO5457_advanced.svg`, renseigner le cartouche (`title`, `supplementary_title_1`, `supplementary_title_2`, `drawing_number`, `part_material`, `scale`, `general_tolerances`), créer les 4 vues (`Vue_Dessus`, `Vue_Face`, `Vue_Droite` avec `XDirection=(0,0,1)`, `Vue_Iso`) puis attendre la fin du calcul HLR asynchrone (`wait_for_hlr`).
3. **Introspection géométrique et sommets cosmétiques centraux** : interroger `inspect_projected_geometry(view)` (appuyé sur `getEdgeBySelection()`), identifier les familles de perçages par rayon réel, puis poser les sommets cosmétiques centraux (`add_center_cosmetic_vertex`) pour coter les entraxes centre-à-centre.
4. **Cotation normalisée sans texte penché et contrôle `getRawValue()`** : créer les `DrawViewDimension` via `add_iso_dimension` (`ISO Referencing` sur diamètres/rayons, `ISO Oriented` sur `DistanceX`/`DistanceY`), étagées à l'extérieur de la vue dans le quadrant exact de chaque cible, et vérifier chaque valeur numérique retournée.
5. **Export `TechDrawGui`, post-traitement SVG et contrôle visuel** : exporter PDF + SVG via `export_plan()`, qui applique automatiquement `postprocess_techdraw_svg()` (fond `#ffffff`, noir `#000000`, purge des balises vides `#ffffff`, police `Helvetica, Arial, sans-serif`), puis inspecter visuellement le PDF et le SVG rasterisé.

---

## 3. Les 7 Règles d'Or Immuables (Pièges Résolus)

Chaque règle ci-dessous correspond à un piège réel rencontré et résolu lors de la mise au point sur FreeCAD 1.1.3 :

| # | Règle d'Or | Cause Technique Constatée | Solution Pérenne Implémentée |
| :---: | :--- | :--- | :--- |
| **1** | **Zéro index `EdgeN` ou `VertexN` en dur** | Les index changent à chaque révision CAO (`v42 -> v52`). | Découverte dynamique par rayon, longueur et position via `inspect_projected_geometry()`. |
| **2** | **Attendre le calcul HLR après `recompute()`** | `getVisibleEdges()` renvoie `0` arête juste après `doc.recompute()` (HLR asynchrone). | Boucle `wait_for_hlr()` avec `FreeCADGui.updateGui()`. |
| **3** | **Utiliser `getEdgeBySelection()` pour le repère feuille** | `getVisibleEdges()` a l'axe Y inversé par rapport à la feuille TechDraw, provoquant des flèches qui traversent la pièce. | `getEdgeBySelection(f"Edge{i}")` donne le repère exact `+Y` vers le haut en mm réels ; cibler le trou du même quadrant que le texte. |
| **4** | **`makeCosmeticVertex` pour tous les entraxes** | `DistanceX` entre deux arêtes circulaires mesure l'écart **bord-à-bord** (`90,70 mm`) et non **centre-à-centre** (`98,19 mm`). | Poser `add_center_cosmetic_vertex()` aux centres `(cx, cy)` des deux cercles et coter entre ces deux `Vertex`. |
| **5** | **`ISO Referencing` sur diamètres et rayons** | Le style par défaut incline les textes le long du rayon (textes penchés illisibles). | `StandardAndStyle = "ISO Referencing"` impose des **textes 100 % horizontaux** sur ligne de repère avec coude ; conserver `ISO Oriented` sur `DistanceX`/`DistanceY`. |
| **6** | **Étagement hors pièce et orientation `Vue_Droite`** | Les cotes internes chevauchent les trous ; `XDirection=(0,1,0)` sur `Vue_Droite` couche la vue sur `Vue_Iso`. | Étager `DistanceX` en 3 paliers au-dessus de la vue (ex. `Y = 55 / 66 / 77 mm`) et orienter `Vue_Droite` avec `Direction=(1,0,0)` et `XDirection=(0,0,1)`. |
| **7** | **Post-traitement SVG obligatoire** | L'export brut `exportPageAsSvg()` est transparent (traits `#000000`/`#212529` invisibles en thème sombre), contient 5 groupes `#ffffff` vides et utilise `osifont` (substitué par Times trop large sur macOS). | `postprocess_techdraw_svg()` injecte `<rect id="sheet_background" fill="#ffffff"/>`, unifie `#000000`, purge les groupes vides et passe en `Helvetica, Arial, sans-serif`. |

---

## 4. Utilisation du Module Pérenne `mcp_techdraw_workflow.py`

### 4.1 Recette type via `freecad:execute_code`

```python
import sys
import FreeCAD

sys.path.insert(0, "/Users/Shared/Mon Google Drive Physique/Documentation/Code/scripts/freecad")
import mcp_techdraw_workflow as td

# 1. Copier la pièce depuis le document source sans le modifier
src_shape = FreeCAD.getDocument("DBot_Torse_et_Bassin_Souverain").getObject("Waist_Plate_7075_1").Shape
doc = FreeCAD.newDocument("Drafting_Piece")
part_feat, bbox = td.prepare_centered_part(doc, src_shape, "Waist_Plate_7075")

# 2. Créer la feuille A3 ISO 5457 + cartouche ISO 7200 + 4 vues
page, _ = td.create_iso_a3_page(doc, {
    "title": "Waist_Plate_7075",
    "supplementary_title_1": "Platine Waist Yaw",
    "supplementary_title_2": "Ref. ASV1_100_02A",
    "drawing_number": "DBOT-01-WAIST-PLATE",
    "part_material": "Aluminium 7075-T6",
    "scale": "0.55:1",
    "general_tolerances": "ISO 2768-mK",
    "creator": "D-Bot / MCP FreeCAD",
    "date_of_issue": "2026-12-04",
})
views = td.add_standard_views(doc, page, part_feat, ortho_scale=0.55, iso_scale=0.36)

# 3. Introspecter et coter dynamiquement puis exporter
geo = td.inspect_projected_geometry(views["Vue_Dessus"])
# ... sélection par rayon / quadrant + td.add_center_cosmetic_vertex + td.add_iso_dimension ...
td.export_plan(doc, page, "/tmp/plan.svg", "/tmp/plan.pdf", postprocess=True)
```

### 4.2 Post-traitement SVG autonome en ligne de commande

```bash
/opt/homebrew/bin/python3.11 "/Users/Shared/Mon Google Drive Physique/Documentation/Code/scripts/freecad/mcp_techdraw_workflow.py" --postprocess-svg /chemin/vers/plan.svg
```

---

## 5. Résultat de Référence Validé : `Waist_Plate_7075` (`ASV1_100_02A`)

Contrôle complet des `9` cotes générées dynamiquement et vérifiées par `dim.getRawValue()` et inspection visuelle croisée (PDF + SVG rasterisé) :

| Cote TechDraw | Type & Style | Référence Découverte | Valeur Mesurée (`getRawValue`) | Orientation Texte |
| :--- | :--- | :--- | :---: | :---: |
| **`Dim_Largeur_X`** | `DistanceX` (`ISO Oriented`) | Sommets `minX -> maxX` (`Vue_Dessus`) | **`176,09 mm`** (`176.0895`) | Horizontal |
| **`Dim_Profondeur_Y`** | `DistanceY` (`ISO Oriented`) | Sommets `minY -> maxY` (`Vue_Dessus`) | **`173,03 mm`** (`173.0289`) | Vertical |
| **`Dim_Entraxe_M5_X`** | `DistanceX` (`ISO Oriented`) | 2 sommets cosmétiques centraux M5 hauts | **`98,19 mm`** (`98.1854`) | Horizontal |
| **`Dim_Entraxe_M4_X`** | `DistanceX` (`ISO Oriented`) | 2 sommets cosmétiques centraux M4 hauts | **`48,08 mm`** (`48.0833`) | Horizontal |
| **`Dim_Dia_M5`** | `Diameter` (`ISO Referencing`) | Trou M5 haut-droit (`R = 3,74 mm`) | **`4x Ø 7,49`** (`7.4880`) | Horizontal |
| **`Dim_Dia_M4`** | `Diameter` (`ISO Referencing`) | Trou M4 bas-droit (`R = 2,25 mm`) | **`4x Ø 4,50`** (`4.5000`) | Horizontal |
| **`Dim_Rayon_Coin`** | `Radius` (`ISO Referencing`) | Congé extérieur bas-gauche | **`4x R48,25`** (`48.2502`) | Horizontal |
| **`Dim_Epaisseur_Totale`** | `DistanceY` (`ISO Oriented`) | Sommets `minY -> maxY` (`Vue_Face`) | **`9,00 mm`** (`9.0000`) | Vertical |
| **`Dim_Epaisseur_Platine`** | `DistanceY` (`ISO Oriented`) | Arête droite de collerette (`Vue_Face`) | **`6,00 mm`** (`6.0000`) | Vertical |

![Plan 2D TechDraw de référence généré via MCP FreeCAD sur Waist_Plate_7075](./media/plan_2d_techdraw_mcp_waist_plate_7075.svg)

---

## 6. Checklist de Validation avant Livraison Atelier C500

- [ ] Document source (`.FCStd` maître) laissé **intact et non sauvegardé**.
- [ ] Toutes les cotes contrôlées via `dim.getRawValue()` face au `BoundBox` et aux diamètres nominaux de la pièce.
- [ ] Entraxes cotés **centre-à-centre** via `makeCosmeticVertex` (jamais bord-à-bord).
- [ ] Zéro texte penché (`ISO Referencing` sur tous diamètres/rayons), zéro texte dans la géométrie et zéro superposition sur l'aperçu PDF + SVG rasterisé.
- [ ] Post-traitement SVG appliqué (`sheet_background` `#ffffff`, `#000000`, `Helvetica, Arial, sans-serif`) avant toute intégration dans la documentation D-Bot.
