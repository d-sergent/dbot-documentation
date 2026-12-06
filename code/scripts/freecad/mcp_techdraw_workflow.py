#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
mcp_techdraw_workflow.py — Workflow de Référence Generative Drafting 2D
=============================================================================
Module réutilisable (compatible FreeCAD 1.1.3 GUI via MCP `neka-nat/freecad-mcp`
et CLI macOS Python 3.11 pour le post-traitement SVG).

Standard de référence officiel D-Bot (validé le 2026-12-04 sur Waist_Plate_7075) :
  1. Isolation de la forme B-Rep dans un document dédié (zéro altération source).
  2. Mise en page ISO 5457 (A3 paysage) et cartouche ISO 7200.
  3. Attente HLR asynchrone puis introspection géométrique via getEdgeBySelection()
     (zéro index EdgeN codé en dur, repère exact de la feuille +Y vers le haut).
  4. Sommets cosmétiques centraux (makeCosmeticVertex) pour entraxes centre-à-centre.
  5. Cotation ISO Referencing (diamètres/rayons strictement horizontaux) et
     ISO Oriented (DistanceX/Y) avec contrôle systématique via getRawValue().
  6. Export TechDrawGui (SVG + PDF) et post-traitement SVG (fond blanc #ffffff,
     traits/textes #000000, purge nœuds vides #ffffff, police Helvetica).

Usage CLI (post-traitement SVG uniquement) :
  /opt/homebrew/bin/python3.11 mcp_techdraw_workflow.py --postprocess-svg plan.svg
=============================================================================
"""

from __future__ import annotations

import argparse
import re
import time
from pathlib import Path

DEFAULT_A3_TEMPLATE = (
    "/Applications/FreeCAD.app/Contents/Resources/share/Mod/TechDraw/"
    "Templates/ISO/A3_Landscape_ISO5457_advanced.svg"
)


def postprocess_techdraw_svg(src_svg: str, dst_svg: str | None = None) -> dict:
    """Normalise un SVG exporté par TechDrawGui.exportPageAsSvg().

    - Injecte un fond papier blanc opaque (#ffffff) pour l'affichage en thème sombre.
    - Uniformise #212529 -> #000000 et adoucit les faces #f1f3f5 -> #f4f6f8.
    - Purge les groupes <text> vides en #ffffff générés par Qt.
    - Remplace osifont par Helvetica, Arial, sans-serif.
    """
    src_path = Path(src_svg)
    out_path = Path(dst_svg) if dst_svg else src_path
    txt = src_path.read_text(encoding="utf-8")

    if "<svg" not in txt or "</svg>" not in txt:
        raise ValueError(f"Contenu SVG invalide dans {src_path}")

    vb_match = re.search(r'viewBox="0\s+0\s+([0-9.]+)\s+([0-9.]+)"', txt)
    vb_w = vb_match.group(1) if vb_match else "4200"
    vb_h = vb_match.group(2) if vb_match else "2970"

    if 'id="sheet_background"' not in txt:
        anchor_match = re.search(
            r'(<g\b[^>]*inkscape:label="TechDraw"[^>]*>)', txt
        )
        if not anchor_match:
            anchor_match = re.search(r"(<svg\b[^>]*>)", txt)
        if not anchor_match:
            raise ValueError(f"Balise d'ancrage SVG introuvable dans {src_path}")
        bg_rect = (
            f'\n  <rect id="sheet_background" x="0" y="0" '
            f'width="{vb_w}" height="{vb_h}" fill="#ffffff" stroke="none"/>'
        )
        anchor = anchor_match.group(1)
        txt = txt.replace(anchor, anchor + bg_rect, 1)

    txt = txt.replace('stroke="#212529"', 'stroke="#000000"')
    txt = txt.replace('fill="#212529"', 'fill="#000000"')
    txt = txt.replace('fill="#f1f3f5"', 'fill="#f4f6f8"')

    txt, n_removed = re.subn(
        r'\s*<g\b[^>]*stroke="#ffffff"[^>]*>\s*<text\b[^>]*/>\s*</g>',
        "",
        txt,
    )

    txt = txt.replace('font-family="osifont"', 'font-family="Helvetica, Arial, sans-serif"')
    txt = txt.replace("font-family:osifont", "font-family:Helvetica, Arial, sans-serif")

    out_path.write_text(txt, encoding="utf-8")
    return {
        "output": str(out_path),
        "empty_groups_removed": n_removed,
        "bytes": len(txt),
        "viewbox": f"0 0 {vb_w} {vb_h}",
    }


def prepare_centered_part(doc, shape, name: str = "Part_BRep"):
    """Copie un B-Rep, le centre en XY autour de 0 et aligne ZMin à 0."""
    import FreeCAD

    copied = shape.copy()
    bb = copied.BoundBox
    cx = (bb.XMin + bb.XMax) / 2.0
    cy = (bb.YMin + bb.YMax) / 2.0
    copied.translate(FreeCAD.Vector(-cx, -cy, -bb.ZMin))

    feat = doc.addObject("Part::Feature", name)
    feat.Shape = copied
    doc.recompute()

    bb_out = feat.Shape.BoundBox
    return feat, {
        "XLength": round(bb_out.XLength, 4),
        "YLength": round(bb_out.YLength, 4),
        "ZLength": round(bb_out.ZLength, 4),
    }


def create_iso_a3_page(
    doc,
    titleblock: dict[str, str],
    page_name: str = "Page_Drafting",
    template_path: str = DEFAULT_A3_TEMPLATE,
):
    """Crée une feuille TechDraw A3 ISO 5457 et renseigne son cartouche ISO 7200."""
    template = doc.addObject("TechDraw::DrawSVGTemplate", "Template")
    template.Template = template_path
    page = doc.addObject("TechDraw::DrawPage", page_name)
    page.Template = template
    doc.recompute()

    editable = dict(template.EditableTexts)
    for key, val in titleblock.items():
        if key in editable:
            editable[key] = val
    template.EditableTexts = editable
    doc.recompute()
    return page, template


def wait_for_hlr(views: list, max_iters: int = 25, delay_s: float = 0.15) -> None:
    """Attend la fin du calcul HLR asynchrone de TechDraw sur le thread GUI."""
    import FreeCADGui

    for _ in range(max_iters):
        FreeCADGui.updateGui()
        if all(len(v.getVisibleEdges()) > 0 for v in views):
            return
        time.sleep(delay_s)


def add_standard_views(
    doc,
    page,
    part_feat,
    ortho_scale: float = 0.55,
    iso_scale: float = 0.36,
    layout: dict | None = None,
) -> dict:
    """Crée les 4 vues ISO (Dessus, Face, Droite verticale, Isométrique) sans chevauchement."""
    import FreeCAD

    default_layout = {
        "Vue_Dessus": ((0, 0, 1), (1, 0, 0), ortho_scale, 122.0, 190.0),
        "Vue_Face": ((0, -1, 0), (1, 0, 0), ortho_scale, 122.0, 92.0),
        "Vue_Droite": ((1, 0, 0), (0, 0, 1), ortho_scale, 248.0, 190.0),
        "Vue_Iso": ((1, -1, 1), (1, 1, 0), iso_scale, 342.0, 190.0),
    }
    cfg = layout or default_layout

    views = {}
    for vname, (vdir, xdir, sc, px, py) in cfg.items():
        v = doc.addObject("TechDraw::DrawViewPart", vname)
        v.Source = [part_feat]
        v.Direction = FreeCAD.Vector(*vdir)
        v.XDirection = FreeCAD.Vector(*xdir)
        page.addView(v)
        v.ScaleType = "Custom"
        v.Scale = sc
        v.X = px
        v.Y = py
        v.LockPosition = True
        views[vname] = v

    doc.recompute()
    wait_for_hlr(list(views.values()))
    return views


def inspect_projected_geometry(view) -> dict:
    """Introspecte les sommets extrêmes et les courbes projetées dans le repère de la feuille."""
    edges = view.getVisibleEdges()
    verts = view.getVisibleVertexes()

    pts = [(i, vt.x, vt.y) for i, vt in enumerate(verts)]
    extremes = {}
    if pts:
        extremes = {
            "minX": min(pts, key=lambda t: t[1])[0],
            "maxX": max(pts, key=lambda t: t[1])[0],
            "minY": min(pts, key=lambda t: t[2])[0],
            "maxY": max(pts, key=lambda t: t[2])[0],
        }

    circles = []
    lines = []
    for i in range(len(edges)):
        e_sel = view.getEdgeBySelection(f"Edge{i}")
        curve_type = type(e_sel.Curve).__name__
        if "Circle" in curve_type:
            c = e_sel.Curve
            circles.append(
                {
                    "idx": i,
                    "r": round(c.Radius, 4),
                    "d": round(2.0 * c.Radius, 4),
                    "cx": round(c.Center.x, 4),
                    "cy": round(c.Center.y, 4),
                    "closed": e_sel.isClosed(),
                }
            )
        elif "Line" in curve_type:
            p1, p2 = e_sel.Vertexes[0].Point, e_sel.Vertexes[-1].Point
            lines.append(
                {
                    "idx": i,
                    "length": round(e_sel.Length, 4),
                    "x1": round(p1.x, 4),
                    "y1": round(p1.y, 4),
                    "x2": round(p2.x, 4),
                    "y2": round(p2.y, 4),
                }
            )

    return {
        "edge_count": len(edges),
        "vertex_count": len(verts),
        "extremes": extremes,
        "circles": circles,
        "lines": lines,
    }


def add_center_cosmetic_vertex(doc, view, cx: float, cy: float) -> str:
    """Ajoute un sommet cosmétique au centre (cx, cy) en mm réels pour cotation d'entraxe."""
    import FreeCAD

    view.makeCosmeticVertex(FreeCAD.Vector(cx, cy, 0.0))
    doc.recompute()
    return f"Vertex{len(view.getVisibleVertexes()) - 1}"


def add_iso_dimension(
    doc,
    page,
    view,
    name: str,
    dim_type: str,
    refs_2d: list[str],
    x_rel: float,
    y_rel: float,
    fmt: str = "%.2w mm",
    style: str | None = None,
    fontsize: float = 3.2,
):
    """Crée une cote TechDraw paramétrique avec orientation horizontale/verticale stricte."""
    if style is None:
        style = "ISO Referencing" if dim_type in ("Diameter", "Radius") else "ISO Oriented"

    dim = doc.addObject("TechDraw::DrawViewDimension", name)
    page.addView(dim)
    dim.Type = dim_type
    dim.MeasureType = "Projected"
    dim.References2D = [(view, ref) for ref in refs_2d]
    dim.FormatSpec = fmt
    dim.X = x_rel
    dim.Y = y_rel
    dim.LockPosition = True
    dim.ViewObject.StandardAndStyle = style
    dim.ViewObject.Fontsize = fontsize
    doc.recompute()
    return dim, round(dim.getRawValue(), 4)


def add_annotation(
    doc,
    page,
    name: str,
    text_lines: list[str],
    x: float,
    y: float,
    size: float = 3.4,
):
    """Ajoute une annotation TechDraw sans double rendu Bold."""
    anno = doc.addObject("TechDraw::DrawViewAnnotation", name)
    anno.Text = text_lines
    anno.TextSize = size
    anno.TextStyle = "Normal"
    page.addView(anno)
    anno.X = x
    anno.Y = y
    anno.LockPosition = True
    return anno


def export_plan(
    doc,
    page,
    svg_out: str,
    pdf_out: str | None = None,
    postprocess: bool = True,
) -> dict:
    """Finalise la vue TechDraw, exporte SVG/PDF et applique le post-traitement SVG."""
    import FreeCADGui
    import TechDrawGui

    doc.recompute()
    page.ViewObject.ShowFrames = False
    page.ViewObject.doubleClicked()
    FreeCADGui.updateGui()
    doc.recompute()

    TechDrawGui.exportPageAsSvg(page, svg_out)
    if pdf_out:
        TechDrawGui.exportPageAsPdf(page, pdf_out)

    result = {"svg": svg_out, "pdf": pdf_out}
    if postprocess:
        result["postprocess"] = postprocess_techdraw_svg(svg_out)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Post-traitement SVG et utilitaires TechDraw D-Bot."
    )
    parser.add_argument(
        "--postprocess-svg",
        required=True,
        help="Chemin du fichier SVG exporté par TechDrawGui à normaliser.",
    )
    parser.add_argument(
        "--out",
        default=None,
        help="Chemin de sortie optionnel (écrase la source si omis).",
    )
    args = parser.parse_args()
    res = postprocess_techdraw_svg(args.postprocess_svg, args.out)
    print(f"SVG normalisé : {res['output']} ({res['bytes']} octets, {res['empty_groups_removed']} groupes vides purgés)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
