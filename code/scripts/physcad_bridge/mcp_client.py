# -*- coding: utf-8 -*-
"""
mcp_client.py — Client HTTP JSON-RPC/SSE minimal (stdlib uniquement) pour PhysCAD MCP.

Aucune dependance externe requise. Compatible JSON direct et Server-Sent Events (text/event-stream).
Zero LaTeX, zero shell=True, zero secret.
"""

import argparse
import http.client
import json
import sys


class PhysCADMCPError(RuntimeError):
    """Erreur explicite renvoyee par le serveur MCP PhysCAD."""


def parse_mcp_response(content_type, raw_body):
    """Decode une reponse MCP (JSON direct ou flux SSE text/event-stream)."""
    body = (raw_body or "").strip()
    if not body:
        return {}
    ctype = (content_type or "").lower()
    if "text/event-stream" in ctype or body.startswith("event:") or body.startswith("data:"):
        objs = []
        for line in body.splitlines():
            stripped = line.strip()
            if stripped.startswith("data:"):
                payload = stripped[5:].strip()
                if payload:
                    objs.append(json.loads(payload))
        return objs[-1] if objs else {}
    return json.loads(body)


def extract_tool_payload(rpc_response):
    """Extrait le contenu utile d'une reponse tools/call (JSON parse si possible)."""
    if "error" in rpc_response and rpc_response["error"]:
        err = rpc_response["error"]
        raise PhysCADMCPError("JSON-RPC error {}: {}".format(err.get("code"), err.get("message")))

    result = rpc_response.get("result", {})
    if result.get("isError"):
        texts = [c.get("text", "") for c in result.get("content", []) if c.get("type") == "text"]
        raise PhysCADMCPError("MCP tool error: {}".format(" | ".join(texts) or result))

    contents = result.get("content", [])
    if len(contents) == 1 and contents[0].get("type") == "text":
        txt = (contents[0].get("text") or "").strip()
        if txt.startswith("{") or txt.startswith("["):
            try:
                return json.loads(txt)
            except json.JSONDecodeError:
                return txt
        return txt
    return result


class PhysCADMCPClient:
    """Client HTTP local pour le serveur MCP integre de PhysCAD."""

    def __init__(self, host="127.0.0.1", port=47173, timeout=60.0):
        self.host = str(host)
        self.port = int(port)
        self.path = "/mcp"
        self.url = "http://{}:{}{}".format(self.host, self.port, self.path)
        self.timeout = float(timeout)
        self.session_id = None
        self._next_id = 1

    def _post(self, payload):
        data = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
        conn = http.client.HTTPConnection(self.host, self.port, timeout=self.timeout)
        try:
            conn.request("POST", self.path, body=data, headers=headers)
            resp = conn.getresponse()
            sid = resp.getheader("Mcp-Session-Id")
            if sid:
                self.session_id = sid
            ctype = resp.getheader("Content-Type", "")
            raw = resp.read().decode("utf-8", errors="replace")
            if resp.status >= 400:
                raise PhysCADMCPError("HTTP {} sur {} : {}".format(resp.status, self.url, raw[:300]))
            return ctype, raw
        except OSError as exc:
            raise PhysCADMCPError("Connexion impossible a {} : {}".format(self.url, exc)) from exc
        finally:
            conn.close()

    def _next_req_id(self):
        rid = self._next_id
        self._next_id += 1
        return rid

    def initialize(self):
        ctype, raw = self._post({
            "jsonrpc": "2.0",
            "id": self._next_req_id(),
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "dbot-physcad-bridge", "version": "1.0.0"},
            },
        })
        parsed = parse_mcp_response(ctype, raw)
        try:
            self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        except Exception:
            pass
        return parsed.get("result", parsed)

    def list_tools(self):
        ctype, raw = self._post({
            "jsonrpc": "2.0",
            "id": self._next_req_id(),
            "method": "tools/list",
            "params": {},
        })
        parsed = parse_mcp_response(ctype, raw)
        return parsed.get("result", {}).get("tools", [])

    def call(self, tool_name, arguments=None):
        ctype, raw = self._post({
            "jsonrpc": "2.0",
            "id": self._next_req_id(),
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments if arguments is not None else {},
            },
        })
        parsed = parse_mcp_response(ctype, raw)
        return extract_tool_payload(parsed)

    def version(self):
        res = self.call("app_version", {})
        if isinstance(res, dict):
            return str(res.get("version", ""))
        return str(res)


def _cli():
    parser = argparse.ArgumentParser(description="Test de connexion lecture seule au MCP PhysCAD.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=47173)
    parser.add_argument("--check-connection", action="store_true")
    args = parser.parse_args()

    client = PhysCADMCPClient(host=args.host, port=args.port)
    init = client.initialize()
    ver = client.version()
    stats = client.call("inspect_stats", {})
    print(json.dumps({
        "url": client.url,
        "server": init.get("serverInfo", {}),
        "version": ver,
        "stats": stats,
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(_cli())
