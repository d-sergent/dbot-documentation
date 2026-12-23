# -*- coding: utf-8 -*-
"""
03_verify_parity.py — Audit automatique de parite Fusion 360 vs PhysCAD (parity_report.md).

Zero dependance externe, zero LaTeX, zero signe dollar.
"""

import argparse
import json
import os
import sys
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from geometry_math import distance_mm
from mcp_client import PhysCADMCPClient, PhysCADMCPError


def main():
    parser = argparse.ArgumentParser(description="Genere parity_report.md en comparant manifest_fusion.json et PhysCAD.")
    parser.add_argument("--manifest", required=True, help="Chemin vers manifest_fusion.json")
    parser.add_argument("--state", default=None, help="Chemin vers bridge_state.json (defaut: meme dossier)")
    parser.add_argument("--out", default=None, help="Chemin de sortie parity_report.md (defaut: meme dossier)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=47173)
    parser.add_argument("--offline", action="store_true", help="N'interroge pas le MCP PhysCAD en direct")
    args = parser.parse_args()

    out_dir = os.path.dirname(os.path.abspath(args.manifest))
    state_path = args.state or os.path.join(out_dir, "bridge_state.json")
    report_path = args.out or os.path.join(out_dir, "parity_report.md")

    with open(args.manifest, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    state = {}
    if os.path.exists(state_path):
        with open(state_path, "r", encoding="utf-8") as f:
            state = json.load(f)

    live_stats = None
    live_bom = None
    live_com = None
    live_ver = "offline"
    if not args.offline:
        client = PhysCADMCPClient(host=args.host, port=args.port)
        client.initialize()
        live_ver = client.version()
        live_stats = client.call("inspect_stats", {})
        try:
            live_bom = client.call("bom_get", {"mode": "flat"})
        except PhysCADMCPError:
            live_bom = None
        try:
            doc = client.call("document_get", {})
            bids = [b["id"] for b in (doc.get("bodies") or []) if isinstance(b, dict) and b.get("id")]
            if bids:
                live_com = client.call("inspect_centerOfMass", {"bodies": bids})
        except PhysCADMCPError:
            live_com = None

    comps = manifest.get("components") or {}
    c_states = state.get("components") or {}
    timeline_ok = sum(1 for v in c_states.values() if v.get("status") in ("timeline_ok", "f3d_timeline_ok"))
    step_solid = sum(1 for v in c_states.values() if v.get("status") == "step_solid")
    simplified = sum(1 for v in c_states.values() if v.get("status") == "simplified_fastener")
    surfaces = sum(1 for v in c_states.values() if v.get("is_all_solid") is False)
    errors = sum(1 for v in c_states.values() if v.get("status") == "error")
    renamed_bodies = sum(int(v.get("renamed_body_count") or 0) for v in c_states.values())
    hidden_bodies = sum(int(v.get("hidden_body_count") or 0) for v in c_states.values())
    hidden_occs = sum(1 for o in (manifest.get("occurrences") or []) if o.get("is_visible") is False)

    master_path = state.get("master_path") or os.path.join(
        out_dir, "{}_Master.physcad".format(manifest["metadata"].get("slice_name"))
    )
    master_mib = (os.path.getsize(master_path) / (1024.0 * 1024.0)) if os.path.exists(master_path) else None

    fusion_mass_g = 0.0
    fusion_visible_mass_g = 0.0
    for occ in manifest.get("occurrences") or []:
        cinfo = comps.get(occ["component_id"], {})
        fusion_mass_g += float(cinfo.get("total_mass_g") or 0.0)
        if occ.get("is_visible", True):
            fusion_visible_mass_g += float(cinfo.get("visible_mass_g", cinfo.get("total_mass_g")) or 0.0)

    physcad_mass_g = None
    if isinstance(live_bom, dict):
        if isinstance(live_bom.get("totalMass"), (int, float)):
            physcad_mass_g = float(live_bom["totalMass"])
        else:
            rows = live_bom.get("rows") or []
            tot = 0.0
            found = False
            for r in rows:
                if isinstance(r, dict) and isinstance(r.get("totalMass", r.get("mass")), (int, float)):
                    tot += float(r.get("totalMass", r.get("mass")))
                    found = True
            if found:
                physcad_mass_g = tot

    joints_st = state.get("joints") or []
    j_created = sum(1 for j in joints_st if j.get("status") == "created")
    j_rg = sum(1 for j in joints_st if j.get("status") in ("covered_by_rigid_group", "created_as_rigid_group"))
    j_manual = sum(1 for j in joints_st if j.get("status") in ("manual_review", "missing_occurrence"))

    # CoM global Fusion (pondere par volume/masse d'occurrence)
    wsum = 0.0
    fx = fy = fz = 0.0
    for occ in manifest.get("occurrences") or []:
        cm = occ.get("world_com_mm")
        cinfo = comps.get(occ["component_id"], {})
        w = float(cinfo.get("total_mass_g") or cinfo.get("total_volume_mm3") or 0.0)
        if cm and w > 0:
            wsum += w
            fx += cm[0] * w
            fy += cm[1] * w
            fz += cm[2] * w
    fusion_com = [round(fx / wsum, 3), round(fy / wsum, 3), round(fz / wsum, 3)] if wsum > 0 else None
    com_delta_mm = None
    if fusion_com and isinstance(live_com, dict):
        pc_pt = live_com.get("center") or live_com.get("centerOfMass")
        if isinstance(pc_pt, list) and len(pc_pt) == 3:
            com_delta_mm = round(distance_mm(fusion_com, pc_pt), 3)

    lines = [
        "# Rapport de Parite Fusion 360 -> PhysCAD",
        "",
        "- Date : `{}`".format(datetime.now().isoformat(timespec="seconds")),
        "- Document source : `{}` (`{}`)".format(
            manifest["metadata"].get("source_document"),
            manifest["metadata"].get("slice_name"),
        ),
        "- Version PhysCAD MCP : `{}`".format(live_ver),
        "",
        "## Synthese Globale",
        "",
        "| Indicateur | Valeur | Cible |",
        "| :--- | :---: | :---: |",
        "| Composants uniques (Fusion) | `{}` | — |".format(len(comps)),
        "| Timeline conservee | `{}` | max |".format(timeline_ok),
        "| Fallback STEP solide | `{}` | propre |".format(step_solid),
        "| Visserie simplifiee (masse exacte) | `{}` | propre |".format(simplified),
        "| Composants avec surface(s) | `{}` | `0` |".format(surfaces),
        "| Erreurs import | `{}` | `0` |".format(errors),
        "| Corps renommes / corps masques | `{} / {}` | — |".format(renamed_bodies, hidden_bodies),
        "| Occurrences masquees (manifeste) | `{}` | — |".format(hidden_occs),
        "| Instances dans manifeste | `{}` | — |".format(len(manifest.get("occurrences") or [])),
        "| Taille Master (.physcad) | `{}` | `< 450 MiB` |".format(
            "{:.2f} MiB".format(master_mib) if master_mib is not None else "n/a"
        ),
        "| Masse totale Fusion (incl. masques) | `{:.2f} g` | — |".format(fusion_mass_g),
        "| Masse visible Fusion | `{:.2f} g` | — |".format(fusion_visible_mass_g),
        "| Masse totale PhysCAD | `{}` | `< +/- 1 %` |".format(
            "{:.2f} g".format(physcad_mass_g) if physcad_mass_g is not None else "n/a"
        ),
        "| Delta CoM global | `{}` | `< 1.5 mm` |".format(
            "{:.3f} mm".format(com_delta_mm) if com_delta_mm is not None else "n/a"
        ),
        "| Joints crees / RigidGroup / Manuel | `{} / {} / {}` | — |".format(j_created, j_rg, j_manual),
        "",
    ]

    if isinstance(live_stats, dict):
        lines.extend([
            "## Statistiques Moteur Live",
            "",
            "- Noyau : `{}` ({} threads)".format(live_stats.get("kernel"), live_stats.get("threads")),
            "- `liveShapes` : `{}` | `regenMs` : `{}` ms".format(live_stats.get("liveShapes"), live_stats.get("regenMs")),
            "",
        ])

    lines.extend([
        "## Detail par Composant Unique",
        "",
        "| Composant | Statut | Solide | Vol Fusion (mm3) | Vol PhysCAD (mm3) | Delta % | Materiau |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
    ])
    for cid, cinfo in comps.items():
        st = c_states.get(cid, {})
        verdict = "PASS" if st.get("is_all_solid") and abs(float(st.get("volume_delta_pct") or 0.0)) <= 0.5 else (
            "FAIL" if st.get("status") == "error" or st.get("is_all_solid") is False else "WARN"
        )
        lines.append("| `{}` | {} ({}) | {} | `{}` | `{}` | `{}` | `{}` |".format(
            cinfo.get("component_name", cid),
            verdict,
            st.get("status", "missing"),
            "Oui" if st.get("is_all_solid") else ("Non" if st.get("is_all_solid") is False else "?"),
            cinfo.get("total_volume_mm3", 0.0),
            st.get("physcad_volume_mm3", "n/a"),
            st.get("volume_delta_pct", "n/a"),
            st.get("material_id", cinfo.get("material_name", "")),
        ))

    if joints_st:
        lines.extend(["", "## Joints Cinematiques", "", "| Joint | Type | Statut | Detail |", "| :--- | :---: | :---: | :--- |"])
        for j in joints_st:
            detail = j.get("reason") or (
                "a={} / b={}".format(j["a"]["dist_mm"], j["b"]["dist_mm"]) if "a" in j and "b" in j else ""
            )
            lines.append("| `{}` | `{}` | `{}` | {} |".format(j.get("name"), j.get("kind"), j.get("status"), detail))

    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("Rapport ecrit : {}".format(report_path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
