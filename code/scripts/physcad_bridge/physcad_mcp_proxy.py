#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
physcad_mcp_proxy.py — Proxy MCP stdio filtre pour PhysCAD (modeles locaux).

Reduit la charge de schemas d'outils MCP envoyee aux modeles locaux (Ollama /
Kilo Code / Claude Desktop) en exposant uniquement un profil metier cible au
lieu des ~665 outils bruts de PhysCAD (~145k a 176k tokens).

Profils disponibles :
  - design_lite     : noyau minimal rapide pour esquisses/solides de base
  - design          : conception CAO 3D complete (sans cam/drawing/tool)
  - drawing         : mise en plan 2D, coupes, cotations, GD&T, PDF/SVG/DXF
  - cam             : usinage CNC 3 axes (setup, ops, simulation, G-code)
  - timeline_export : archivage souverain et pont PhysCAD -> FreeCAD

Deux meta-outils compacts (~250 tokens) restent actifs par defaut (desactivables
via --no-fallback) :
  - proxy_search_tools : recherche par mot-cle dans tout le catalogue PhysCAD
  - proxy_call_tool    : appelle un outil rare hors profil sans charger tout le schema

Zero dependance externe, zero shell=True, zero secret.
"""

import argparse
import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from mcp_client import PhysCADMCPClient, PhysCADMCPError

PROTOCOL_VERSION = "2025-03-26"

PROFILES = {
    "design_lite": [
        "document_get",
        "document_new",
        "document_save",
        "inspect_body",
        "inspect_measure",
        "inspect_centerOfMass",
        "view_fit",
        "view_iso",
        "view_capture",
        "parameters_list",
        "parameters_set",
        "sketch_create",
        "sketch_get",
        "sketch_finish",
        "sketch_addLine",
        "sketch_addRectangle",
        "sketch_addCircle",
        "sketch_addSlot",
        "sketch_addConstraints",
        "sketch_setDimension",
        "model_box",
        "model_cylinder",
        "model_extrude",
        "model_hole",
        "model_fillet",
        "model_chamfer",
        "model_boolean",
        "timeline_edit",
        "timeline_delete",
        "material_set",
    ],
    "design": [
        "document_get",
        "document_new",
        "document_save",
        "document_saveAs",
        "inspect_body",
        "inspect_component",
        "inspect_measure",
        "inspect_centerOfMass",
        "view_capture",
        "view_fit",
        "view_iso",
        "parameters_list",
        "parameters_set",
        "parameters_remove",
        "sketch_create",
        "sketch_get",
        "sketch_finish",
        "sketch_cancel",
        "sketch_addLine",
        "sketch_addRectangle",
        "sketch_addCircle",
        "sketch_addArc",
        "sketch_addSlot",
        "sketch_addPolygon",
        "sketch_addConstraints",
        "sketch_setDimension",
        "sketch_project",
        "model_box",
        "model_cylinder",
        "model_extrude",
        "model_revolve",
        "model_hole",
        "model_fillet",
        "model_chamfer",
        "model_shell",
        "model_boolean",
        "model_mirror",
        "model_pattern",
        "model_offsetPlane",
        "model_move",
        "model_remove",
        "timeline_edit",
        "timeline_suppress",
        "timeline_delete",
        "timeline_rollback",
        "material_set",
        "component_create",
    ],
    "drawing": [
        "document_get",
        "inspect_body",
        "inspect_measure",
        "drawing_list",
        "drawing_create",
        "drawing_enter",
        "drawing_exit",
        "drawing_addView",
        "drawing_addSectionView",
        "drawing_addDetailView",
        "drawing_addAuxiliaryView",
        "drawing_addDimension",
        "drawing_addDimensionSet",
        "drawing_centerPattern",
        "drawing_addCenterline",
        "drawing_addNote",
        "drawing_addFeatureControlFrame",
        "drawing_addDatum",
        "drawing_addSurfaceFinish",
        "drawing_partsList",
        "drawing_titleBlock",
        "drawing_update",
        "drawing_removeDimension",
        "drawing_removeView",
        "drawing_export",
        "drawing_svg",
    ],
    "cam": [
        "document_get",
        "inspect_body",
        "inspect_measure",
        "cam_enter",
        "cam_exit",
        "cam_machines",
        "cam_materials",
        "cam_setups",
        "cam_setup_get",
        "cam_setup_new",
        "cam_setup_update",
        "cam_tools_list",
        "cam_tools_add",
        "cam_op_face",
        "cam_op_adaptive",
        "cam_op_pocket",
        "cam_op_contour",
        "cam_op_slot",
        "cam_op_bore",
        "cam_op_drill",
        "cam_op_chamfer",
        "cam_op_chamferAll",
        "cam_toolpath",
        "cam_simulate",
        "cam_simulate_check",
        "cam_simulate_stockLeft",
        "cam_post",
        "cam_post_settings",
    ],
    "timeline_export": [
        "document_get",
        "document_getJson",
        "document_open",
        "document_save",
        "document_checkLinks",
        "inspect_body",
        "inspect_component",
        "inspect_centerOfMass",
        "inspect_measure",
        "sketch_get",
        "parameters_list",
        "parameters_export",
        "timeline_rebuild",
        "material_list",
        "file_export",
        "file_exportStep",
        "file_exportStl",
        "file_saveAsPhysCad",
        "bom_export",
    ],
}

META_TOOLS = [
    {
        "name": "proxy_search_tools",
        "description": (
            "Search the full PhysCAD MCP catalog by keyword when a required tool "
            "is not in the active profile. Returns matching tool names, short "
            "descriptions, and input schemas."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Case-insensitive keyword (e.g. 'loft', 'gear', 'joint', 'step').",
                },
                "limit": {
                    "type": "integer",
                    "default": 5,
                    "description": "Maximum matches to return (1 to 15).",
                },
                "include_schema": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include full inputSchema for each match.",
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "proxy_call_tool",
        "description": (
            "Invoke any valid PhysCAD MCP tool by exact name (typically after "
            "finding it with proxy_search_tools)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Exact PhysCAD MCP tool name.",
                },
                "arguments": {
                    "type": "object",
                    "default": {},
                    "description": "Arguments dictionary matching the tool schema.",
                },
            },
            "required": ["name"],
        },
    },
]


def _log(msg):
    sys.stderr.write("[physcad-mcp-proxy] {}\n".format(msg))
    sys.stderr.flush()


def _estimate_tokens(obj):
    raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    return len(raw), len(raw) // 4, int(len(raw) / 3.3)


def _text_result(payload, is_error=False):
    if isinstance(payload, str):
        text = payload
    else:
        text = json.dumps(payload, indent=2, ensure_ascii=False)
    return {
        "content": [{"type": "text", "text": text}],
        "isError": bool(is_error),
    }


def _jsonrpc_response(req_id, result):
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _jsonrpc_error(req_id, code, message):
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _write_message(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


class PhysCADFilteredProxy:
    """Proxy stdio MCP filtrant les outils PhysCAD selon un profil metier."""

    def __init__(self, host, port, profile, timeout=60.0, enable_fallback=True):
        self.client = PhysCADMCPClient(host=host, port=port, timeout=timeout)
        self.profile = profile
        self.enable_fallback = bool(enable_fallback)
        self._initialized = False
        self._all_tools = []
        self._tools_by_name = {}
        self._filtered_tools = []
        self._allowed_names = set()

    def ensure_connected(self):
        if self._initialized:
            return
        self.client.initialize()
        self._all_tools = self.client.list_tools()
        self._tools_by_name = {
            t["name"]: t for t in self._all_tools if isinstance(t, dict) and t.get("name")
        }
        allowlist = PROFILES[self.profile]
        missing = [name for name in allowlist if name not in self._tools_by_name]
        if missing:
            _log("Attention: outils absents sur ce serveur PhysCAD: {}".format(", ".join(missing)))
        selected = [self._tools_by_name[name] for name in allowlist if name in self._tools_by_name]
        if self.enable_fallback:
            selected = selected + META_TOOLS
        self._filtered_tools = selected
        self._allowed_names = {t["name"] for t in selected}
        self._initialized = True

    def _handle_search_tools(self, args):
        query = str(args.get("query", "")).strip().lower()
        if not query:
            return _text_result("Argument 'query' vide.", is_error=True)
        try:
            limit = max(1, min(15, int(args.get("limit", 5))))
        except (TypeError, ValueError):
            limit = 5
        include_schema = bool(args.get("include_schema", True))
        tokens = [tok for tok in query.split() if tok]
        matches = []
        for tool in self._all_tools:
            name = str(tool.get("name", ""))
            desc = str(tool.get("description", ""))
            hay = (name + " " + desc).lower()
            if all(tok in hay for tok in tokens):
                entry = {
                    "name": name,
                    "description": desc[:260],
                    "in_active_profile": name in self._allowed_names,
                }
                if include_schema:
                    entry["inputSchema"] = tool.get("inputSchema", {})
                matches.append(entry)
        matches.sort(key=lambda item: (not item["name"].lower().startswith(tokens[0]), item["name"]))
        return _text_result({
            "query": query,
            "total_matches": len(matches),
            "returned": matches[:limit],
        })

    def _call_upstream(self, name, arguments):
        if name not in self._tools_by_name:
            return _text_result("Outil PhysCAD inconnu: '{}'".format(name), is_error=True)
        try:
            payload = self.client.call(name, arguments if isinstance(arguments, dict) else {})
            return _text_result(payload, is_error=False)
        except PhysCADMCPError as exc:
            return _text_result(str(exc), is_error=True)

    def handle_request(self, msg):
        req_id = msg.get("id")
        method = msg.get("method", "")
        params = msg.get("params") or {}

        if method == "initialize":
            return _jsonrpc_response(req_id, {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {
                    "name": "physcad-mcp-proxy-{}".format(self.profile),
                    "version": "1.0.0",
                },
            })

        if method == "notifications/initialized" or method.startswith("notifications/"):
            return None

        if method == "ping":
            return _jsonrpc_response(req_id, {})

        if method == "tools/list":
            try:
                self.ensure_connected()
            except PhysCADMCPError as exc:
                return _jsonrpc_error(req_id, -32000, str(exc))
            return _jsonrpc_response(req_id, {"tools": self._filtered_tools})

        if method == "tools/call":
            try:
                self.ensure_connected()
            except PhysCADMCPError as exc:
                return _jsonrpc_error(req_id, -32000, str(exc))
            tool_name = params.get("name", "")
            arguments = params.get("arguments") or {}

            if tool_name == "proxy_search_tools" and self.enable_fallback:
                return _jsonrpc_response(req_id, self._handle_search_tools(arguments))

            if tool_name == "proxy_call_tool" and self.enable_fallback:
                target = str(arguments.get("name", "")).strip()
                target_args = arguments.get("arguments") or {}
                if not target or target.startswith("proxy_"):
                    return _jsonrpc_response(req_id, _text_result("Nom d'outil cible invalide.", is_error=True))
                return _jsonrpc_response(req_id, self._call_upstream(target, target_args))

            if tool_name not in self._allowed_names:
                hint = " Utilise proxy_search_tools / proxy_call_tool." if self.enable_fallback else ""
                return _jsonrpc_response(
                    req_id,
                    _text_result(
                        "Outil '{}' hors du profil actif '{}'.{}".format(tool_name, self.profile, hint),
                        is_error=True,
                    ),
                )

            return _jsonrpc_response(req_id, self._call_upstream(tool_name, arguments))

        if req_id is None:
            return None
        return _jsonrpc_error(req_id, -32601, "Methode MCP non supportee: {}".format(method))

    def serve_stdio(self):
        _log("Demarre en mode stdio (profil={}, cible={}:{}, fallback={})".format(
            self.profile, self.client.host, self.client.port, self.enable_fallback
        ))
        for raw_line in sys.stdin:
            line = raw_line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError as exc:
                _write_message(_jsonrpc_error(None, -32700, "JSON invalide: {}".format(exc)))
                continue
            if not isinstance(msg, dict):
                _write_message(_jsonrpc_error(None, -32600, "Requete JSON-RPC invalide"))
                continue
            resp = self.handle_request(msg)
            if resp is not None:
                _write_message(resp)
        return 0


def print_stats(host, port, timeout, enable_fallback):
    client = PhysCADMCPClient(host=host, port=port, timeout=timeout)
    client.initialize()
    all_tools = client.list_tools()
    by_name = {t["name"]: t for t in all_tools if isinstance(t, dict) and t.get("name")}
    full_bytes, full_t4, full_t33 = _estimate_tokens(all_tools)
    print("Catalogue complet PhysCAD : {} outils | {} octets | ~{} a {} tokens".format(
        len(all_tools), full_bytes, full_t4, full_t33
    ))
    print("-" * 88)
    for prof_name, allowlist in PROFILES.items():
        selected = [by_name[n] for n in allowlist if n in by_name]
        missing = [n for n in allowlist if n not in by_name]
        if enable_fallback:
            selected = selected + META_TOOLS
        p_bytes, p_t4, p_t33 = _estimate_tokens(selected)
        ratio = (full_bytes / p_bytes) if p_bytes else 0.0
        miss_txt = " | MANQUANTS: {}".format(",".join(missing)) if missing else ""
        print("{:16s} : {:2d} outils | {:7d} octets | ~{:5d} a {:5d} tok | reduction {:.1f}x{}".format(
            prof_name, len(selected), p_bytes, p_t4, p_t33, ratio, miss_txt
        ))
    return 0


def print_config(profile, host, port, enable_fallback):
    script_abs = os.path.abspath(__file__)
    args = [script_abs, "--profile", profile]
    if host != "127.0.0.1":
        args.extend(["--host", host])
    if port != 47173:
        args.extend(["--port", str(port)])
    if not enable_fallback:
        args.append("--no-fallback")
    cfg = {
        "mcpServers": {
            "physcad-{}".format(profile): {
                "command": "/opt/homebrew/bin/python3.11",
                "args": args,
            }
        }
    }
    print(json.dumps(cfg, indent=2, ensure_ascii=False))
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Proxy MCP stdio filtre pour PhysCAD (reduit la charge token des modeles locaux)."
    )
    parser.add_argument("--host", default="127.0.0.1", help="Hote MCP PhysCAD (defaut: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=47173, help="Port MCP PhysCAD (defaut: 47173)")
    parser.add_argument("--timeout", type=float, default=60.0, help="Timeout HTTP en secondes (defaut: 60)")
    parser.add_argument(
        "--profile",
        choices=sorted(PROFILES.keys()),
        default="design",
        help="Profil d'outils expose (defaut: design)",
    )
    parser.add_argument(
        "--no-fallback",
        action="store_true",
        help="Desactive les meta-outils proxy_search_tools et proxy_call_tool.",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Affiche les tailles exactes et facteurs de reduction par profil puis quitte.",
    )
    parser.add_argument(
        "--print-config",
        action="store_true",
        help="Affiche la configuration JSON MCP stdio pour le profil choisi puis quitte.",
    )
    args = parser.parse_args()

    enable_fallback = not args.no_fallback
    if args.host not in ("127.0.0.1", "localhost", "::1"):
        _log("Avertissement securite: hote non-loopback configure ({})".format(args.host))

    if args.print_config:
        return print_config(args.profile, args.host, args.port, enable_fallback)

    if args.stats:
        return print_stats(args.host, args.port, args.timeout, enable_fallback)

    proxy = PhysCADFilteredProxy(
        host=args.host,
        port=args.port,
        profile=args.profile,
        timeout=args.timeout,
        enable_fallback=enable_fallback,
    )
    return proxy.serve_stdio()


if __name__ == "__main__":
    sys.exit(main())
