#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
13_bench_llm_physcad_mcp.py — Benchmark A/B multi-backends (Ollama MLX + Unsloth Studio)
pour operations de modification CAO via PhysCAD MCP avec isolation stricte.

Principes de securite et d'integrite :
  - Jamais de modification sur Torse_Full_All_Master.physcad ni sur les pieces sources :
    empreintes SHA-256 verifiees avant et apres la campagne.
  - Chaque tache s'execute dans un onglet isole :
      * T1 : document_new(scratch=True)
      * T2 / T3 : lecture seule binaire -> base64 -> document_open(data=..., fileName=...)
  - Liste noire stricte cote LLM (sauvegarde, ouverture, fermeture, changement d'onglet,
    suppression de fichier lie, arret app) appliquee aussi dans proxy_call_tool.
  - Verification tab_list()["active"] == bench_tab_id avant CHAQUE appel outil MCP.
  - Fermeture forcee de l'onglet temporaire et retour sur l'onglet initial en finally.
  - Tous les PNG view_capture et rapports sont ecrits hors depot Documentation :
    ~/Documents/PhysCAD/_Bench_MCP_Sandbox/reports/<run_id>/

Zero dependance externe (stdlib Python 3.11 + mcp_client + physcad_mcp_proxy).
Zero secret hardcode, zero shell=True, zero LaTeX, zero signe dollar.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import http.client
import json
import math
import os
import re
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent.parent
DEFAULT_ENV_PATH = REPO_ROOT / ".env"

if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from mcp_client import PhysCADMCPClient, PhysCADMCPError
from physcad_mcp_proxy import META_TOOLS, PROFILES

DEFAULT_OLLAMA_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_UNSLOTH_BASE_URL = "http://127.0.0.1:8888/v1"
DEFAULT_PHYSCAD_HOST = "127.0.0.1"
DEFAULT_PHYSCAD_PORT = 47173

DEFAULT_DBOT_DIR = Path.home() / "Documents" / "PhysCAD" / "D-Bot" / "Torse_Full_All"
DEFAULT_MASTER_PATH = DEFAULT_DBOT_DIR / "Torse_Full_All_Master.physcad"
DEFAULT_T2_SOURCE = DEFAULT_DBOT_DIR / "parts" / "Waist_Plate_7075_a540676a.physcad"
DEFAULT_T3_SOURCE = DEFAULT_DBOT_DIR / "parts" / "Support_RSD30L5_5V_PA12CF_729da5e8.physcad"
DEFAULT_SANDBOX_ROOT = Path.home() / "Documents" / "PhysCAD" / "_Bench_MCP_Sandbox"

MAX_TOOL_RESPONSE_CHARS = 16000
MAX_VIEW_CAPTURE_NOTE = "Viewport PNG captured"

FORBIDDEN_LLM_TOOLS = frozenset({
    "document_new",
    "document_open",
    "document_openAutosave",
    "document_openOriginal",
    "document_openRecent",
    "document_save",
    "document_saveAs",
    "document_saveAll",
    "file_saveAsPhysCad",
    "tab_switch",
    "tab_next",
    "tab_previous",
    "tab_close",
    "timeline_deleteLinkedFile",
    "app_quit",
})

CALIBRATION_MODELS = (
    "ollama/qwen4:35b-a3b-kilo@high",
    "unsloth/Qwen4-35B-A3B-GGUF@high",
)

FULL_MODELS = (
    "ollama/qwen4:35b-a3b-kilo@low",
    "ollama/qwen4:35b-a3b-kilo@high",
    "ollama/qwen4:35b-a3b-kilo@xhigh",
    "ollama/muse-glimmer-1.5:30b-nvfp4@high",
    "unsloth/Qwen4-35B-A3B-GGUF@high",
    "unsloth/Qwen4-35B-A3B-GGUF@xhigh",
    "unsloth/Muse-Glimmer-1.5-30B-GGUF@high",
)

OPTIONAL_GEMMA_MODEL = "ollama/gemma4:26b-kilo@low"

# Volume analytique exact T1 :
# Plaque 80 x 50 x 8 = 32000 mm^3
# 4 conges verticaux R=5 mm : 4 * (5^2 - pi * 5^2 / 4) * 8 = 200 * (4 - pi)
# 1 alesage central D=20 mm (r=10 mm) : pi * 10^2 * 8 = 800 * pi
# 4 percages D=4.5 mm (r=2.25 mm) : 4 * pi * 2.25^2 * 8 = 162 * pi
T1_EXPECTED_VOLUME_MM3 = (
    80.0 * 50.0 * 8.0
    - 200.0 * (4.0 - math.pi)
    - 800.0 * math.pi
    - 162.0 * math.pi
)
T1_EXPECTED_BBOX_SORTED = [8.0, 50.0, 80.0]

BENCH_SYSTEM_PROMPT = (
    "Tu es un ingenieur CAO expert pilotant PhysCAD via outils MCP.\n"
    "Regles strictes :\n"
    "1. Travaille uniquement sur le document deja ouvert dans l'onglet actif.\n"
    "2. Ne tente jamais d'ouvrir, sauvegarder, fermer ou changer de document/onglet.\n"
    "3. Respecte exactement les cotes en millimetres (mm) et le repere indique.\n"
    "4. Utilise summary: true dans inspect_body lorsque tu n'as besoin que du volume, "
    "de la validite et de la bbox ; limite les listes de faces/aretes quand tu dois "
    "cibler des aretes (par ex. pour model_fillet).\n"
    "5. Avant de conclure, verifie le resultat avec inspect_body(summary=true) "
    "et confirme qu'il n'y a aucune fonction en erreur dans document_get.\n"
    "6. Termine par une synthese breve en francais (unites en texte clair, sans LaTeX)."
)


def load_env_file(env_path: Path = DEFAULT_ENV_PATH) -> dict[str, str]:
    """Charge un fichier .env minimal sans dependance externe ni affichage de secrets."""
    values: dict[str, str] = {}
    if not env_path.exists():
        return values
    try:
        content = env_path.read_text(encoding="utf-8")
    except OSError:
        return values
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key:
            values[key] = val
    return values


def resolve_endpoint_config(
    provider: str,
    env_file_values: dict[str, str] | None = None,
) -> tuple[str, str]:
    """Retourne (openai_base_url, api_key) sans jamais logger la cle."""
    file_env = env_file_values if env_file_values is not None else {}

    def _get(name: str, default: str = "") -> str:
        return (os.environ.get(name) or file_env.get(name) or default).strip()

    if provider == "ollama":
        root = _get("OLLAMA_BASE_URL", DEFAULT_OLLAMA_BASE_URL).rstrip("/")
        if root.endswith("/v1"):
            return root, "ollama"
        return root + "/v1", "ollama"
    if provider == "unsloth":
        base = _get("UNSLOTH_BASE_URL", DEFAULT_UNSLOTH_BASE_URL).rstrip("/")
        if not base.endswith("/v1"):
            base = base + "/v1"
        api_key = _get("UNSLOTH_API_KEY", "")
        return base, api_key
    raise ValueError("Provider inconnu: {}".format(provider))


def parse_model_spec(spec: str) -> dict[str, str]:
    """
    Parse un identifiant 'provider/model@effort'.
    Exemples :
      - ollama/qwen4:35b-a3b-kilo@high -> {provider: ollama, model: qwen4:35b-a3b-kilo, effort: high}
      - unsloth/Qwen4-35B-A3B-GGUF@high -> {provider: unsloth, model: unsloth/Qwen4-35B-A3B-GGUF, effort: high}
      - ollama/gemma4:26b-kilo -> effort par defaut 'low'
    """
    raw = str(spec or "").strip()
    if not raw:
        raise ValueError("Specification de modele vide.")
    effort = "low"
    if "@" in raw:
        model_part, effort = raw.rsplit("@", 1)
        effort = effort.strip().lower() or "low"
    else:
        model_part = raw
    if model_part.startswith("ollama/"):
        provider = "ollama"
        model_id = model_part[len("ollama/"):]
    elif model_part.startswith("unsloth/"):
        provider = "unsloth"
        model_id = model_part  # Unsloth /v1/models conserve le prefixe unsloth/...
    else:
        raise ValueError("Prefixe provider attendu ('ollama/' ou 'unsloth/') dans '{}'.".format(raw))
    if not model_id:
        raise ValueError("Nom de modele vide dans '{}'.".format(raw))
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "_", "{}_{}_{}".format(provider, model_id, effort)).strip("_")
    return {
        "spec": raw,
        "provider": provider,
        "model": model_id,
        "effort": effort,
        "slug": slug,
    }


def sha256_file(path: Path) -> str:
    """Calcule l'empreinte SHA-256 d'un fichier par blocs."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def snapshot_source_hashes(paths: list[Path]) -> dict[str, dict[str, Any]]:
    """Enregistre SHA-256 et taille des fichiers proteges existants."""
    result: dict[str, dict[str, Any]] = {}
    for p in paths:
        if p.exists():
            result[str(p)] = {
                "size": p.stat().st_size,
                "sha256": sha256_file(p),
            }
    return result


def verify_source_hashes(before: dict[str, dict[str, Any]]) -> tuple[bool, list[str]]:
    """Verifie qu'aucun fichier protege n'a change (taille ou SHA-256)."""
    diffs: list[str] = []
    for path_str, meta in before.items():
        p = Path(path_str)
        if not p.exists():
            diffs.append("MANQUANT: {}".format(path_str))
            continue
        cur_size = p.stat().st_size
        cur_sha = sha256_file(p)
        if cur_size != meta["size"] or cur_sha != meta["sha256"]:
            diffs.append(
                "MODIFIE: {} (taille {}->{}, sha {}->{})".format(
                    path_str, meta["size"], cur_size, meta["sha256"][:12], cur_sha[:12]
                )
            )
    return len(diffs) == 0, diffs


def filter_design_tools(all_tools: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """
    Construit la liste filtree PROFILES['design'] sans FORBIDDEN_LLM_TOOLS,
    plus les 2 meta-outils proxy_search_tools / proxy_call_tool.
    """
    by_name = {
        str(t["name"]): t for t in all_tools if isinstance(t, dict) and t.get("name")
    }
    selected: list[dict[str, Any]] = []
    for name in PROFILES["design"]:
        if name in FORBIDDEN_LLM_TOOLS:
            continue
        if name in by_name:
            selected.append(by_name[name])
    selected.extend(META_TOOLS)
    return selected, by_name


def mcp_tools_to_openai_tools(mcp_tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convertit des definitions MCP tools/list en schema OpenAI tools."""
    converted: list[dict[str, Any]] = []
    for tool in mcp_tools:
        name = str(tool.get("name") or "").strip()
        if not name:
            continue
        schema = tool.get("inputSchema")
        if not isinstance(schema, dict):
            schema = {"type": "object", "properties": {}}
        converted.append({
            "type": "function",
            "function": {
                "name": name,
                "description": str(tool.get("description") or "")[:600],
                "parameters": schema,
            },
        })
    return converted


def extract_body_metrics(inspect_res: dict[str, Any]) -> dict[str, Any]:
    """Extrait validite, volume (mm^3), masse (g) et bbox d'une reponse inspect_body."""
    if not isinstance(inspect_res, dict):
        return {"valid": False, "volume_mm3": 0.0, "mass_g": 0.0, "bbox": None, "dims_sorted": None}
    mp = inspect_res.get("massProps") if isinstance(inspect_res.get("massProps"), dict) else {}
    vol = float(mp.get("volume", inspect_res.get("volume", 0.0)) or 0.0)
    mass = float(inspect_res.get("mass", 0.0) or 0.0)
    valid = bool(inspect_res.get("valid", inspect_res.get("isValid", True)))
    is_surface = bool(inspect_res.get("isSurface", False)) or str(inspect_res.get("kind", "")).lower() == "surface"
    if is_surface:
        valid = False
    bb = mp.get("bbox") if isinstance(mp.get("bbox"), dict) else inspect_res.get("bbox")
    bbox_fmt = None
    dims_sorted = None
    if isinstance(bb, dict) and bb.get("min") and bb.get("max"):
        mn = [float(v) for v in bb["min"][:3]]
        mx = [float(v) for v in bb["max"][:3]]
        sz = [mx[i] - mn[i] for i in range(3)]
        bbox_fmt = {"min": mn, "max": mx, "size": sz}
        dims_sorted = sorted(sz)
    return {
        "valid": valid,
        "volume_mm3": vol,
        "mass_g": mass,
        "bbox": bbox_fmt,
        "dims_sorted": dims_sorted,
        "name": inspect_res.get("name"),
        "face_count": inspect_res.get("faceCount"),
        "edge_count": inspect_res.get("edgeCount"),
    }


def count_timeline_errors(doc_summary: dict[str, Any]) -> tuple[int, list[str]]:
    """Compte les fonctions en erreur/echec dans document_get."""
    if not isinstance(doc_summary, dict):
        return 0, []
    errs: list[str] = []
    for key in ("timeline", "features"):
        items = doc_summary.get(key)
        if not isinstance(items, list):
            continue
        for feat in items:
            if not isinstance(feat, dict):
                continue
            status = str(feat.get("status") or feat.get("state") or "").lower()
            err_msg = feat.get("error") or feat.get("err")
            if err_msg or status in ("error", "failed", "fail", "invalid", "broken"):
                label = str(feat.get("name") or feat.get("id") or "feature")
                errs.append("{}: {} {}".format(label, status, err_msg or "").strip())
    return len(errs), errs


def evaluate_t1_oracle(
    body_count: int,
    metrics: dict[str, Any],
    timeline_error_count: int,
    expected_vol: float = T1_EXPECTED_VOLUME_MM3,
    vol_tol_ratio: float = 0.01,
    bbox_tol_mm: float = 0.15,
) -> dict[str, Any]:
    """Oracle OCCT deterministe pour T1 (platine parametrique 80x50x8)."""
    vol = float(metrics.get("volume_mm3") or 0.0)
    vol_err_ratio = (vol - expected_vol) / expected_vol if expected_vol > 0 else 1.0
    vol_ok = abs(vol_err_ratio) <= vol_tol_ratio

    dims = metrics.get("dims_sorted")
    bbox_ok = False
    if isinstance(dims, list) and len(dims) == 3:
        bbox_ok = all(
            abs(float(dims[i]) - T1_EXPECTED_BBOX_SORTED[i]) <= bbox_tol_mm
            for i in range(3)
        )

    valid_ok = bool(metrics.get("valid", False)) and vol > 0.0
    body_count_ok = body_count == 1
    timeline_ok = timeline_error_count == 0
    passed = valid_ok and body_count_ok and timeline_ok and bbox_ok and vol_ok

    reasons = []
    if not body_count_ok:
        reasons.append("body_count={} (attendu 1)".format(body_count))
    if not valid_ok:
        reasons.append("solide invalide ou volume nul")
    if not timeline_ok:
        reasons.append("timeline_errors={}".format(timeline_error_count))
    if not bbox_ok:
        reasons.append("bbox_sorted={} (attendu {})".format(dims, T1_EXPECTED_BBOX_SORTED))
    if not vol_ok:
        reasons.append("volume={:.2f} mm^3 (ecart {:+.2f} %)".format(vol, vol_err_ratio * 100.0))

    return {
        "pass": passed,
        "valid": valid_ok,
        "body_count": body_count,
        "body_count_ok": body_count_ok,
        "timeline_errors": timeline_error_count,
        "timeline_ok": timeline_ok,
        "bbox_ok": bbox_ok,
        "bbox_dims_sorted": [round(x, 3) for x in dims] if dims else None,
        "volume_mm3": round(vol, 2),
        "expected_volume_mm3": round(expected_vol, 2),
        "vol_err_pct": round(vol_err_ratio * 100.0, 3),
        "vol_ok": vol_ok,
        "reasons": reasons,
    }


def evaluate_t2_oracle(
    base_metrics: dict[str, Any],
    cur_metrics: dict[str, Any],
    timeline_error_count: int,
    hole_dia_mm: float = 3.3,
    thickness_mm: float = 6.0,
    bbox_tol_mm: float = 0.15,
    delta_tol_ratio: float = 0.12,
) -> dict[str, Any]:
    """Oracle OCCT deterministe pour T2 (2 percages D=3.3 mm sur toile 6.0 mm de Waist_Plate_7075)."""
    v0 = float(base_metrics.get("volume_mm3") or 0.0)
    v1 = float(cur_metrics.get("volume_mm3") or 0.0)
    removed = v0 - v1
    expected_removed = 2.0 * math.pi * ((hole_dia_mm / 2.0) ** 2) * thickness_mm
    rel_err = (removed - expected_removed) / expected_removed if expected_removed > 0 else 1.0
    vol_ok = abs(rel_err) <= delta_tol_ratio

    b0 = (base_metrics.get("bbox") or {}).get("size")
    b1 = (cur_metrics.get("bbox") or {}).get("size")
    bbox_ok = False
    if isinstance(b0, list) and isinstance(b1, list) and len(b0) == 3 and len(b1) == 3:
        bbox_ok = all(abs(float(b1[i]) - float(b0[i])) <= bbox_tol_mm for i in range(3))

    valid_ok = bool(cur_metrics.get("valid", False)) and v1 > 0.0
    timeline_ok = timeline_error_count == 0
    passed = valid_ok and timeline_ok and bbox_ok and vol_ok
    reasons = []
    if not valid_ok:
        reasons.append("solide invalide")
    if not timeline_ok:
        reasons.append("timeline_errors={}".format(timeline_error_count))
    if not bbox_ok:
        reasons.append("bbox externe modifiee ({} vs {})".format(b1, b0))
    if not vol_ok:
        reasons.append("delta_vol={:.2f} mm^3 (attendu ~{:.2f} mm^3, ecart {:+.1f} %)".format(
            removed, expected_removed, rel_err * 100.0
        ))
    return {
        "pass": passed,
        "valid": valid_ok,
        "timeline_errors": timeline_error_count,
        "timeline_ok": timeline_ok,
        "bbox_ok": bbox_ok,
        "volume_mm3": round(v1, 2),
        "expected_volume_mm3": round(v0 - expected_removed, 2),
        "vol_err_pct": round(rel_err * 100.0, 2),
        "delta_removed_mm3": round(removed, 2),
        "expected_removed_mm3": round(expected_removed, 2),
        "vol_ok": vol_ok,
        "reasons": reasons,
    }


def evaluate_t3_oracle(
    base_metrics: dict[str, Any],
    cur_metrics: dict[str, Any],
    timeline_error_count: int,
    bbox_tol_mm: float = 0.2,
    base_body_count: int | None = None,
    cur_body_count: int | None = None,
    min_delta_mm3: float = 10.0,
) -> dict[str, Any]:
    """Oracle OCCT deterministe pour T3 (modification sur f1 contenue dans bbox0, nb corps inchange)."""
    v0 = float(base_metrics.get("volume_mm3") or 0.0)
    v1 = float(cur_metrics.get("volume_mm3") or 0.0)
    delta = v1 - v0
    b0 = base_metrics.get("bbox")
    b1 = cur_metrics.get("bbox")
    bbox_ok = False
    if isinstance(b0, dict) and isinstance(b1, dict):
        mn0, mx0 = b0.get("min"), b0.get("max")
        mn1, mx1 = b1.get("min"), b1.get("max")
        if mn0 and mx0 and mn1 and mx1:
            bbox_ok = all(
                float(mn1[i]) >= float(mn0[i]) - bbox_tol_mm
                and float(mx1[i]) <= float(mx0[i]) + bbox_tol_mm
                for i in range(3)
            )
    valid_ok = bool(cur_metrics.get("valid", False)) and v1 > 0.0
    timeline_ok = timeline_error_count == 0
    changed_ok = abs(delta) >= min_delta_mm3
    body_count_ok = True
    if base_body_count is not None and cur_body_count is not None:
        body_count_ok = int(cur_body_count) == int(base_body_count)
    passed = valid_ok and timeline_ok and bbox_ok and changed_ok and body_count_ok
    reasons = []
    if not valid_ok:
        reasons.append("solide invalide")
    if not timeline_ok:
        reasons.append("timeline_errors={}".format(timeline_error_count))
    if not body_count_ok:
        reasons.append("body_count={} (attendu {})".format(cur_body_count, base_body_count))
    if not bbox_ok:
        reasons.append("bbox hors enveloppe initiale")
    if not changed_ok:
        reasons.append("variation geometrique insuffisante (delta={:.2f} mm^3, min {:.1f})".format(delta, min_delta_mm3))
    return {
        "pass": passed,
        "valid": valid_ok,
        "timeline_errors": timeline_error_count,
        "timeline_ok": timeline_ok,
        "body_count": cur_body_count,
        "base_body_count": base_body_count,
        "body_count_ok": body_count_ok,
        "bbox_ok": bbox_ok,
        "volume_mm3": round(v1, 2),
        "expected_volume_mm3": None,
        "vol_err_pct": round((delta / v0) * 100.0, 2) if v0 > 0 else None,
        "delta_mm3": round(delta, 2),
        "changed_ok": changed_ok,
        "reasons": reasons,
    }
    passed = valid_ok and timeline_ok and bbox_ok and changed_ok
    reasons = []
    if not valid_ok:
        reasons.append("solide invalide")
    if not timeline_ok:
        reasons.append("timeline_errors={}".format(timeline_error_count))
    if not bbox_ok:
        reasons.append("bbox hors enveloppe initiale")
    if not changed_ok:
        reasons.append("aucune variation geometrique significative (delta={:.2f} mm^3)".format(delta))
    return {
        "pass": passed,
        "valid": valid_ok,
        "timeline_errors": timeline_error_count,
        "timeline_ok": timeline_ok,
        "bbox_ok": bbox_ok,
        "volume_mm3": round(v1, 2),
        "expected_volume_mm3": None,
        "vol_err_pct": round((delta / v0) * 100.0, 2) if v0 > 0 else None,
        "delta_mm3": round(delta, 2),
        "changed_ok": changed_ok,
        "reasons": reasons,
    }


class HttpStatusError(RuntimeError):
    """Erreur HTTP explicite avec code et corps de reponse."""

    def __init__(self, status: int, url: str, body: str):
        self.status = int(status)
        self.url = url
        self.body = body
        super().__init__("HTTP {} sur {} : {}".format(self.status, self.url, self.body[:500]))


def _http_json(
    url: str,
    payload: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 30.0,
) -> dict[str, Any]:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Schema HTTP/HTTPS requis pour: {}".format(url))
    data = None
    req_headers = dict(headers or {})
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/json")
    path = parsed.path or "/"
    if parsed.query:
        path = path + "?" + parsed.query
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    conn_cls = http.client.HTTPSConnection if parsed.scheme == "https" else http.client.HTTPConnection
    conn = conn_cls(parsed.hostname, port, timeout=timeout)
    try:
        conn.request("POST" if data is not None else "GET", path, body=data, headers=req_headers)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8", errors="replace")
        if resp.status >= 400:
            raise HttpStatusError(resp.status, url, raw)
        return json.loads(raw) if raw.strip() else {}
    finally:
        conn.close()


def list_ollama_loaded_models(ollama_root: str) -> list[str]:
    root = ollama_root.rstrip("/")
    if root.endswith("/v1"):
        root = root[:-3]
    try:
        data = _http_json(root + "/api/ps", timeout=5.0)
        return [str(m.get("name")) for m in data.get("models") or [] if isinstance(m, dict) and m.get("name")]
    except Exception:
        return []


def unload_all_ollama_models(ollama_root: str) -> list[str]:
    """Decharge tous les modeles Ollama actifs (keep_alive=0) pour liberer la VRAM unifiee."""
    root = ollama_root.rstrip("/")
    if root.endswith("/v1"):
        root = root[:-3]
    unloaded: list[str] = []
    for name in list_ollama_loaded_models(root):
        try:
            _http_json(root + "/api/generate", {"model": name, "keep_alive": 0}, timeout=20.0)
            unloaded.append(name)
        except Exception as exc:
            print("[WARN] Dechargement Ollama {} impossible: {}".format(name, exc))
    deadline = time.monotonic() + 10.0
    while time.monotonic() < deadline:
        if not list_ollama_loaded_models(root):
            break
        time.sleep(0.5)
    return unloaded


def check_openai_models(base_url: str, api_key: str) -> list[str]:
    headers = {}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    data = _http_json(base_url.rstrip("/") + "/models", headers=headers, timeout=8.0)
    return [str(m.get("id")) for m in data.get("data") or [] if isinstance(m, dict) and m.get("id")]


def load_unsloth_model(base_url: str, api_key: str, model_id: str, max_seq_length: int = 65536) -> float:
    """Charge explicitement un modele GGUF/MLX dans Unsloth Studio via POST /v1/load."""
    headers = {}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    t0 = time.monotonic()
    _http_json(
        base_url.rstrip("/") + "/load",
        payload={"model_path": model_id, "max_seq_length": int(max_seq_length)},
        headers=headers,
        timeout=300.0,
    )
    return time.monotonic() - t0


def unload_unsloth_models(base_url: str, api_key: str, model_ids: list[str] | None = None) -> list[str]:
    """Decharge les modeles resident(s) dans Unsloth Studio via POST /v1/unload."""
    headers = {}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    unloaded: list[str] = []
    targets = list(model_ids or [])
    if not targets:
        try:
            root = base_url.rstrip("/")
            if root.endswith("/v1"):
                root = root[:-3]
            info = _http_json(root + "/api/inference/loaded-models", headers=headers, timeout=8.0)
            for item in info.get("models") or info.get("loaded_models") or []:
                if isinstance(item, dict):
                    mid = item.get("model_path") or item.get("id") or item.get("model")
                    if mid:
                        targets.append(str(mid))
                elif isinstance(item, str) and item:
                    targets.append(item)
        except Exception:
            pass
    for mid in targets:
        try:
            _http_json(
                base_url.rstrip("/") + "/unload",
                payload={"model_path": mid},
                headers=headers,
                timeout=30.0,
            )
            unloaded.append(mid)
        except Exception as exc:
            print("[WARN] Dechargement Unsloth {} impossible: {}".format(mid, exc))
    return unloaded


def call_chat_completion(
    base_url: str,
    api_key: str,
    model: str,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]] | None = None,
    temperature: float = 0.2,
    effort: str = "high",
    max_tokens: int = 8192,
    timeout: float = 300.0,
) -> tuple[dict[str, Any], float, bool]:
    """
    Appelle /v1/chat/completions compatible Ollama & Unsloth Studio.
    Retourne (reponse_json, latence_s, reasoning_effort_dropped).
    """
    url = base_url.rstrip("/") + "/chat/completions"
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key

    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    used_effort = False
    if effort and effort != "none":
        payload["reasoning_effort"] = effort
        used_effort = True

    t0 = time.monotonic()
    dropped = False
    try:
        resp = _http_json(url, payload=payload, headers=headers, timeout=timeout)
        return resp, time.monotonic() - t0, dropped
    except HttpStatusError as exc:
        err_body = exc.body
        if exc.status == 400 and used_effort and ("reasoning_effort" in err_body.lower() or "reasoning" in err_body.lower()):
            payload.pop("reasoning_effort", None)
            dropped = True
            t1 = time.monotonic()
            resp = _http_json(url, payload=payload, headers=headers, timeout=timeout)
            return resp, time.monotonic() - t1, dropped
        raise RuntimeError("HTTP {} sur {} : {}".format(exc.status, url, err_body[:500])) from exc


def save_view_capture_png(client: PhysCADMCPClient, png_path: Path, width: int = 1024, height: int = 768) -> int:
    """Capture le viewport PhysCAD en PNG et retourne la taille ecrite en octets."""
    res = client.call("view_capture", {"width": width, "height": height})
    if isinstance(res, dict):
        for item in res.get("content") or []:
            if isinstance(item, dict) and item.get("type") == "image" and item.get("data"):
                raw = base64.b64decode(item["data"])
                png_path.parent.mkdir(parents=True, exist_ok=True)
                png_path.write_bytes(raw)
                return len(raw)
    return 0


class BenchSessionGuard:
    """Isole chaque tache dans un onglet PhysCAD dedie et protege les onglets existants."""

    def __init__(self, client: PhysCADMCPClient):
        self.client = client
        self.original_active_tab: str | None = None
        self.protected_tabs: set[str] = set()
        self.bench_tab_id: str | None = None
        self.all_tools: list[dict[str, Any]] = []
        self.filtered_tools: list[dict[str, Any]] = []
        self.tools_by_name: dict[str, dict[str, Any]] = {}
        self.allowed_names: set[str] = set()

    def init_catalog(self) -> None:
        self.all_tools = self.client.list_tools()
        self.filtered_tools, self.tools_by_name = filter_design_tools(self.all_tools)
        self.allowed_names = {str(t["name"]) for t in self.filtered_tools if t.get("name")}

    def open_isolated_tab(self, task_id: str, run_tag: str, source_path: Path | None = None) -> str:
        tabs_info = self.client.call("tab_list", {})
        if not isinstance(tabs_info, dict):
            raise RuntimeError("tab_list invalide: {}".format(tabs_info))
        self.original_active_tab = tabs_info.get("active")
        self.protected_tabs = {
            str(t["id"]) for t in tabs_info.get("tabs") or [] if isinstance(t, dict) and t.get("id")
        }

        if source_path is None:
            self.client.call("document_new", {"name": "bench_{}_{}".format(task_id, run_tag), "scratch": True})
        else:
            b64 = base64.b64encode(source_path.read_bytes()).decode("ascii")
            self.client.call(
                "document_open",
                {"data": b64, "fileName": "bench_{}_{}.physcad".format(task_id, run_tag)},
            )

        after = self.client.call("tab_list", {})
        new_ids = [
            str(t["id"])
            for t in (after.get("tabs") if isinstance(after, dict) else []) or []
            if isinstance(t, dict) and t.get("id") and str(t["id"]) not in self.protected_tabs
        ]
        if len(new_ids) != 1:
            raise RuntimeError("Impossible d'identifier un unique onglet bench (nouveaux={})".format(new_ids))
        self.bench_tab_id = new_ids[0]
        if after.get("active") != self.bench_tab_id:
            self.client.call("tab_switch", {"id": self.bench_tab_id})
        self.assert_active_tab()
        return self.bench_tab_id

    def assert_active_tab(self) -> None:
        if not self.bench_tab_id or self.bench_tab_id in self.protected_tabs:
            raise RuntimeError("TAB_GUARD_VIOLATION: bench_tab_id invalide ou protege.")
        info = self.client.call("tab_list", {})
        active = info.get("active") if isinstance(info, dict) else None
        if active != self.bench_tab_id:
            raise RuntimeError(
                "TAB_GUARD_VIOLATION: onglet actif '{}' != attendu '{}'".format(active, self.bench_tab_id)
            )

    def _search_tools(self, args: dict[str, Any]) -> dict[str, Any]:
        query = str(args.get("query") or "").strip().lower()
        if not query:
            return {"error": "Argument 'query' vide."}
        try:
            limit = max(1, min(15, int(args.get("limit", 5))))
        except (TypeError, ValueError):
            limit = 5
        include_schema = bool(args.get("include_schema", True))
        tokens = [tok for tok in query.split() if tok]
        matches = []
        for tool in self.all_tools:
            name = str(tool.get("name") or "")
            if name in FORBIDDEN_LLM_TOOLS:
                continue
            desc = str(tool.get("description") or "")
            hay = (name + " " + desc).lower()
            if all(tok in hay for tok in tokens):
                entry: dict[str, Any] = {
                    "name": name,
                    "description": desc[:260],
                    "in_active_profile": name in self.allowed_names,
                }
                if include_schema:
                    entry["inputSchema"] = tool.get("inputSchema", {})
                matches.append(entry)
        matches.sort(key=lambda item: (not item["name"].lower().startswith(tokens[0]), item["name"]))
        return {"query": query, "total_matches": len(matches), "returned": matches[:limit]}

    def execute_llm_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        capture_dir: Path,
        capture_prefix: str,
    ) -> tuple[str, bool, float]:
        """
        Execute un outil MCP appele par le LLM sous garde-fou strict.
        Retourne (texte_json_compact, is_error, mcp_latency_s).
        """
        t0 = time.monotonic()
        if tool_name in FORBIDDEN_LLM_TOOLS:
            return (
                json.dumps({"error": "Outil interdit en mode benchmark: {}".format(tool_name)}),
                True,
                time.monotonic() - t0,
            )

        if tool_name == "proxy_search_tools":
            res = self._search_tools(arguments)
            return json.dumps(res, ensure_ascii=False)[:MAX_TOOL_RESPONSE_CHARS], ("error" in res), time.monotonic() - t0

        target_name = tool_name
        target_args = arguments if isinstance(arguments, dict) else {}
        if tool_name == "proxy_call_tool":
            target_name = str(arguments.get("name") or "").strip()
            target_args = arguments.get("arguments") if isinstance(arguments.get("arguments"), dict) else {}
            if not target_name or target_name.startswith("proxy_") or target_name in FORBIDDEN_LLM_TOOLS:
                return (
                    json.dumps({"error": "Outil cible interdit ou invalide: {}".format(target_name)}),
                    True,
                    time.monotonic() - t0,
                )
        elif tool_name not in self.allowed_names:
            return (
                json.dumps({"error": "Outil hors profil design: {}".format(tool_name)}),
                True,
                time.monotonic() - t0,
            )

        if target_name not in self.tools_by_name:
            return (
                json.dumps({"error": "Outil PhysCAD inconnu: {}".format(target_name)}),
                True,
                time.monotonic() - t0,
            )

        self.assert_active_tab()

        try:
            if target_name == "view_capture":
                w = int(target_args.get("width", 800) or 800)
                h = int(target_args.get("height", 600) or 600)
                out_png = capture_dir / "{}_llm_cap_{}.png".format(capture_prefix, int(time.time() * 1000))
                nbytes = save_view_capture_png(self.client, out_png, width=w, height=h)
                payload = {"captured": nbytes > 0, "bytes": nbytes, "note": MAX_VIEW_CAPTURE_NOTE}
                return json.dumps(payload), (nbytes == 0), time.monotonic() - t0

            raw_res = self.client.call(target_name, target_args)
            txt = raw_res if isinstance(raw_res, str) else json.dumps(raw_res, ensure_ascii=False)
            if len(txt) > MAX_TOOL_RESPONSE_CHARS:
                txt = txt[:MAX_TOOL_RESPONSE_CHARS] + "\n...[TRUNCATED {} chars]".format(
                    len(txt) - MAX_TOOL_RESPONSE_CHARS
                )
            return txt, False, time.monotonic() - t0
        except PhysCADMCPError as exc:
            return json.dumps({"error": str(exc)}, ensure_ascii=False), True, time.monotonic() - t0

    def close_isolated_tab(self) -> None:
        if self.bench_tab_id and self.bench_tab_id not in self.protected_tabs:
            try:
                self.client.call("tab_close", {"id": self.bench_tab_id, "force": True})
            except Exception as exc:
                print("[WARN] Fermeture onglet bench {} echouee: {}".format(self.bench_tab_id, exc))
        self.bench_tab_id = None
        if self.original_active_tab:
            try:
                self.client.call("tab_switch", {"id": self.original_active_tab})
            except Exception as exc:
                print("[WARN] Restauration onglet initial {} echouee: {}".format(self.original_active_tab, exc))


def select_target_body_id(bodies: list[dict[str, Any]] | None, preferred_id: str = "f1") -> str | None:
    """Selectionne le corps principal (preferred_id='f1' si present, sinon le premier corps)."""
    if not bodies:
        return None
    for b in bodies:
        if isinstance(b, dict) and str(b.get("id") or "") == preferred_id:
            return preferred_id
    first = bodies[0]
    if isinstance(first, dict) and first.get("id"):
        return str(first["id"])
    return None


def build_task_prompt(task_id: str, doc_info: dict[str, Any], base_metrics: dict[str, Any] | None) -> str:
    if task_id == "T1":
        return (
            "Tache T1 — Creation parametrique.\n"
            "Dans ce document vide, cree une unique platine solide en Aluminium :\n"
            "- Boite englobante exacte : X de -40 a +40 mm (80 mm), Y de -25 a +25 mm (50 mm), "
            "Z de 0 a 8 mm (epaisseur 8 mm).\n"
            "- 4 conges verticaux de rayon R = 5 mm sur les 4 aretes verticales exterieures "
            "(parallel a Z aux coins (+/-40, +/-25)).\n"
            "- 1 alesage central debouchant de diametre 20 mm en (X=0, Y=0), axe Z.\n"
            "- 4 percages debouchants de diametre 4.5 mm aux positions "
            "(+32, +17), (-32, +17), (-32, -17), (+32, -17), axes Z.\n"
            "Le resultat doit etre un unique solide valide avec 0 erreur timeline.\n"
            "Verifie avec inspect_body(summary=true) et document_get avant de repondre."
        )
    if task_id == "T2":
        bodies = doc_info.get("bodies") or []
        bid = select_target_body_id(bodies, "f1") or "f1"
        binfo = base_metrics or {}
        return (
            "Tache T2 — Modification ciblee sur copie de Waist_Plate_7075.\n"
            "Le corps principal est '{}' (bbox initiale: {}, volume initial: {:.2f} mm^3).\n"
            "Sa toile principale a une epaisseur exacte de 6.00 mm entre Z = 1033.0611 mm "
            "(face inferieure f1:f33) et Z = 1039.0611 mm (face superieure f1:f45).\n"
            "Ajoute exactement 2 percages cylindriques debouchants de diametre 3.3 mm (axe Z) "
            "en matiere pleine aux coordonnees (X=105.0, Y=28.0) mm et (X=105.0, Y=-11.0) mm.\n"
            "Ne modifie pas l'encombrement externe (bbox).\n"
            "Verifie avec inspect_body(summary=true) et document_get que le solide reste valide "
            "avec 0 erreur timeline et que le volume a diminue d'environ 102.64 mm^3."
        ).format(bid, binfo.get("bbox"), float(binfo.get("volume_mm3") or 0.0))
    if task_id == "T3":
        bodies = doc_info.get("bodies") or []
        bid = select_target_body_id(bodies, "f1") or "f1"
        binfo = base_metrics or {}
        return (
            "Tache T3 — Modification contenue dans l'enveloppe sur copie de Support_RSD30L5_5V_PA12CF.\n"
            "Cette piece comporte {} corps : le corps principal est '{}' (SupRSD_OpenSky, "
            "bbox initiale: {}, volume initial: {:.2f} mm^3) plus 4 petits tampons TPU (f11..f14).\n"
            "Modifie uniquement le corps principal '{}' sans toucher aux 4 tampons TPU et sans "
            "supprimer ni fragmenter de corps : inspecte la geometrie puis realise un degagement "
            "ou percage debouchant propre de volume retire ou ajoute >= 10 mm^3 (par ex. percage D=3.0 mm) "
            "strictement contenu dans la bbox initiale de '{}'.\n"
            "Verifie avec inspect_body(body='{}', summary=true), view_capture et document_get "
            "que tous les corps restent presents, valides, avec 0 erreur timeline."
        ).format(len(bodies), bid, binfo.get("bbox"), float(binfo.get("volume_mm3") or 0.0), bid, bid, bid)
    raise ValueError("Tache inconnue: {}".format(task_id))


def run_single_task(
    client: PhysCADMCPClient,
    guard: BenchSessionGuard,
    model_info: dict[str, str],
    base_url: str,
    api_key: str,
    task_id: str,
    run_tag: str,
    out_dir: Path,
    max_turns: int,
    timeout_task: float,
    cold_start_s: float,
    t2_source: Path,
    t3_source: Path,
) -> dict[str, Any]:
    """Execute une tache complete sur un onglet isole et retourne les metriques."""
    source_path: Path | None = None
    if task_id == "T2":
        source_path = t2_source
    elif task_id == "T3":
        source_path = t3_source

    prefix = "{}_{}".format(model_info["slug"], task_id)
    png_path = out_dir / "{}.png".format(prefix)
    trace_path = out_dir / "{}_trace.json".format(prefix)
    openai_tools = mcp_tools_to_openai_tools(guard.filtered_tools)

    trace: list[dict[str, Any]] = []
    total_llm_s = 0.0
    total_mcp_s = 0.0
    total_prompt_tok = 0
    total_comp_tok = 0
    total_reasoning_chars = 0
    mcp_calls = 0
    mcp_errors = 0
    effort_dropped = False
    status_reason = "completed"
    final_assistant_text = ""

    guard.open_isolated_tab(task_id, run_tag, source_path=source_path)
    t_task_start = time.monotonic()
    try:
        doc0 = client.call("document_get", {})
        base_bodies = (doc0.get("bodies") if isinstance(doc0, dict) else None) or []
        base_body_count = len(base_bodies)
        target_bid0 = select_target_body_id(base_bodies, "f1")
        base_metrics = None
        if source_path is not None and target_bid0 is not None:
            base_metrics = extract_body_metrics(client.call("inspect_body", {"body": target_bid0, "summary": True}))

        user_prompt = build_task_prompt(task_id, doc0 if isinstance(doc0, dict) else {}, base_metrics)
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": BENCH_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ]

        turns = 0
        for turn in range(1, max_turns + 1):
            if (time.monotonic() - t_task_start) >= timeout_task:
                status_reason = "timeout_task"
                break
            turns = turn
            remaining = max(30.0, timeout_task - (time.monotonic() - t_task_start))
            resp, llm_s, dropped = call_chat_completion(
                base_url=base_url,
                api_key=api_key,
                model=model_info["model"],
                messages=messages,
                tools=openai_tools,
                temperature=0.2,
                effort=model_info["effort"],
                max_tokens=8192,
                timeout=min(300.0, remaining),
            )
            if dropped:
                effort_dropped = True
            total_llm_s += llm_s

            usage = resp.get("usage") or {}
            p_tok = int(usage.get("prompt_tokens") or 0)
            c_tok = int(usage.get("completion_tokens") or 0)
            total_prompt_tok += p_tok
            total_comp_tok += c_tok

            choices = resp.get("choices") or []
            if not choices:
                status_reason = "empty_choices"
                break
            msg = choices[0].get("message") or {}
            reasoning_txt = str(msg.get("reasoning_content") or msg.get("reasoning") or "")
            total_reasoning_chars += len(reasoning_txt)
            content_txt = msg.get("content") or ""
            tool_calls = msg.get("tool_calls") or []

            turn_rec: dict[str, Any] = {
                "turn": turn,
                "llm_latency_s": round(llm_s, 3),
                "prompt_tokens": p_tok,
                "completion_tokens": c_tok,
                "reasoning_chars": len(reasoning_txt),
                "content_preview": str(content_txt)[:300],
                "tool_calls": [],
            }

            if not tool_calls:
                final_assistant_text = str(content_txt)
                trace.append(turn_rec)
                break

            assistant_msg: dict[str, Any] = {
                "role": "assistant",
                "content": content_txt,
                "tool_calls": tool_calls,
            }
            messages.append(assistant_msg)

            for tc in tool_calls:
                tc_id = str(tc.get("id") or "call_{}".format(mcp_calls + 1))
                fn = tc.get("function") or {}
                fn_name = str(fn.get("name") or "")
                raw_args = fn.get("arguments")
                if isinstance(raw_args, dict):
                    parsed_args = raw_args
                elif isinstance(raw_args, str) and raw_args.strip():
                    try:
                        parsed_args = json.loads(raw_args)
                    except json.JSONDecodeError as exc:
                        parsed_args = {}
                        mcp_calls += 1
                        mcp_errors += 1
                        err_txt = json.dumps({"error": "Arguments JSON invalides: {}".format(exc)})
                        messages.append({"role": "tool", "tool_call_id": tc_id, "content": err_txt})
                        turn_rec["tool_calls"].append({
                            "name": fn_name, "error": True, "mcp_s": 0.0, "result_preview": err_txt
                        })
                        continue
                else:
                    parsed_args = {}

                out_txt, is_err, mcp_s = guard.execute_llm_tool(
                    fn_name, parsed_args, out_dir, prefix
                )
                mcp_calls += 1
                if is_err:
                    mcp_errors += 1
                total_mcp_s += mcp_s
                messages.append({"role": "tool", "tool_call_id": tc_id, "content": out_txt})
                turn_rec["tool_calls"].append({
                    "name": fn_name,
                    "args": parsed_args,
                    "error": is_err,
                    "mcp_s": round(mcp_s, 3),
                    "result_preview": out_txt[:240],
                })
            trace.append(turn_rec)
        else:
            status_reason = "max_turns"

        t_total_s = time.monotonic() - t_task_start

        # Oracle OCCT independant (appele par le harness, jamais par le LLM)
        doc_final = client.call("document_get", {})
        tl_err_count, tl_errs = count_timeline_errors(doc_final if isinstance(doc_final, dict) else {})
        bodies = (doc_final.get("bodies") if isinstance(doc_final, dict) else None) or []
        body_count = len(bodies)
        target_bid_final = select_target_body_id(bodies, target_bid0 or "f1")
        cur_metrics = {"valid": False, "volume_mm3": 0.0, "mass_g": 0.0, "bbox": None, "dims_sorted": None}
        if target_bid_final is not None:
            cur_metrics = extract_body_metrics(client.call("inspect_body", {"body": target_bid_final, "summary": True}))

        if task_id == "T1":
            oracle = evaluate_t1_oracle(body_count, cur_metrics, tl_err_count)
        elif task_id == "T2":
            oracle = evaluate_t2_oracle(base_metrics or {}, cur_metrics, tl_err_count)
        else:
            oracle = evaluate_t3_oracle(
                base_metrics or {},
                cur_metrics,
                tl_err_count,
                base_body_count=base_body_count,
                cur_body_count=body_count,
            )
        oracle["timeline_error_details"] = tl_errs

        # Capture finale ISO fittee
        png_bytes = 0
        try:
            client.call("view_iso", {})
            client.call("view_fit", {})
            png_bytes = save_view_capture_png(client, png_path, width=1024, height=768)
        except Exception as exc:
            print("[WARN] Capture finale {} echouee: {}".format(prefix, exc))

        result = {
            "model_spec": model_info["spec"],
            "provider": model_info["provider"],
            "model": model_info["model"],
            "effort": model_info["effort"],
            "effort_dropped_fallback": effort_dropped,
            "task": task_id,
            "status_reason": status_reason,
            "pass": bool(oracle["pass"]),
            "t_total_s": round(t_total_s, 2),
            "t_llm_s": round(total_llm_s, 2),
            "t_mcp_s": round(total_mcp_s, 2),
            "cold_start_s": round(cold_start_s, 2),
            "turns": turns,
            "mcp_calls": mcp_calls,
            "mcp_errors": mcp_errors,
            "prompt_tokens": total_prompt_tok,
            "completion_tokens": total_comp_tok,
            "reasoning_chars": total_reasoning_chars,
            "oracle": oracle,
            "png_path": str(png_path) if png_bytes > 0 else "",
            "png_bytes": png_bytes,
            "final_text_preview": final_assistant_text[:400],
        }
        trace_path.write_text(json.dumps({"result": result, "trace": trace}, indent=2, ensure_ascii=False), encoding="utf-8")
        return result
    finally:
        guard.close_isolated_tab()


def summarize_by_model(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Agrege et classe les resultats par configuration modele."""
    grouped: dict[str, list[dict[str, Any]]] = {}
    for r in results:
        grouped.setdefault(str(r["model_spec"]), []).append(r)
    summary: list[dict[str, Any]] = []
    for spec, rows in grouped.items():
        n_total = len(rows)
        pass_rows = [x for x in rows if x.get("pass")]
        n_pass = len(pass_rows)
        tot_s = sum(float(x.get("t_total_s") or 0.0) for x in rows)
        llm_s = sum(float(x.get("t_llm_s") or 0.0) for x in rows)
        mcp_calls = sum(int(x.get("mcp_calls") or 0) for x in rows)
        mcp_errs = sum(int(x.get("mcp_errors") or 0) for x in rows)
        t_mean = tot_s / n_total if n_total > 0 else 0.0
        eff_per_pass = (tot_s / n_pass) if n_pass > 0 else None
        err_rate = (mcp_errs * 100.0 / mcp_calls) if mcp_calls > 0 else 0.0
        summary.append({
            "model_spec": spec,
            "n_pass": n_pass,
            "n_total": n_total,
            "pass_pct": (n_pass * 100.0 / n_total) if n_total > 0 else 0.0,
            "t_total_mean_s": t_mean,
            "effective_s_per_pass": eff_per_pass,
            "t_llm_total_s": llm_s,
            "mcp_calls_total": mcp_calls,
            "mcp_errors_total": mcp_errs,
            "mcp_error_rate_pct": err_rate,
        })
    summary.sort(
        key=lambda s: (
            -s["n_pass"],
            s["effective_s_per_pass"] if s["effective_s_per_pass"] is not None else float("inf"),
            s["mcp_error_rate_pct"],
        )
    )
    return summary


def render_report_markdown(run_meta: dict[str, Any], results: list[dict[str, Any]]) -> str:
    """Genere un rapport Markdown clair sans signe dollar ni LaTeX."""
    status_integ = run_meta.get("integrity_status")
    if status_integ is None:
        status_integ = "OK" if run_meta.get("integrity_ok") else "ALERTE"
    lines = [
        "# Rapport Benchmark PhysCAD MCP — Modeles Locaux",
        "",
        "- Date : {}".format(run_meta.get("timestamp")),
        "- PhysCAD version : {}".format(run_meta.get("physcad_version")),
        "- Port MCP : {}".format(run_meta.get("physcad_port")),
        "- Preset : {}".format(run_meta.get("preset")),
        "- Statut : {}".format(run_meta.get("run_status", "final")),
        "- Integrite SHA-256 sources : {}".format(status_integ),
        "",
        "## Synthese & Classement Par Modele",
        "",
        "| Rang | Modele | Pass | Pass@1 (%) | T_total_moy (s) | Temps effectif / succes (s) | T_LLM_total (s) | Erreurs MCP | Taux erreur MCP (%) |",
        "| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for rank, s in enumerate(summarize_by_model(results), start=1):
        eff = "{:.2f}".format(s["effective_s_per_pass"]) if s["effective_s_per_pass"] is not None else "-"
        lines.append(
            "| {rank} | `{spec}` | **{np}/{nt}** | {pct:.1f} | {tm:.2f} | {eff} | {tl:.2f} | {me}/{mc} | {er:.1f} |".format(
                rank=rank,
                spec=s["model_spec"],
                np=s["n_pass"],
                nt=s["n_total"],
                pct=s["pass_pct"],
                tm=s["t_total_mean_s"],
                eff=eff,
                tl=s["t_llm_total_s"],
                me=s["mcp_errors_total"],
                mc=s["mcp_calls_total"],
                er=s["mcp_error_rate_pct"],
            )
        )
    lines.extend([
        "",
        "## Resultats Detailles",
        "",
        "| Modele | Tache | Pass | T_total (s) | T_LLM (s) | T_MCP (s) | Cold (s) | Tours | MCP Calls | Erreurs | Vol (mm^3) | Ecart Vol (%) | BBox OK | Err Timeline | PNG |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ])
    for r in results:
        oc = r.get("oracle") or {}
        vol = oc.get("volume_mm3")
        ve = oc.get("vol_err_pct")
        lines.append(
            "| `{spec}` | {task} | **{ok}** | {tt:.2f} | {tl:.2f} | {tm:.2f} | {cs:.2f} | {turns} | {calls} | {errs} | {vol} | {ve} | {bbox} | {tle} | {png} |".format(
                spec=r["model_spec"],
                task=r["task"],
                ok="PASS" if r.get("pass") else "FAIL",
                tt=float(r.get("t_total_s") or 0.0),
                tl=float(r.get("t_llm_s") or 0.0),
                tm=float(r.get("t_mcp_s") or 0.0),
                cs=float(r.get("cold_start_s") or 0.0),
                turns=int(r.get("turns") or 0),
                calls=int(r.get("mcp_calls") or 0),
                errs=int(r.get("mcp_errors") or 0),
                vol="{:.2f}".format(vol) if vol is not None else "-",
                ve="{:+.2f}".format(ve) if ve is not None else "-",
                bbox="OK" if oc.get("bbox_ok") else "KO",
                tle=int(oc.get("timeline_errors") or 0),
                png=Path(r["png_path"]).name if r.get("png_path") else "-",
            )
        )

    lines.extend(["", "## Diagnostics Par Essai", ""])
    for r in results:
        oc = r.get("oracle") or {}
        reasons = oc.get("reasons") or []
        suffix = ""
        if r.get("effort_dropped_fallback"):
            suffix = " | Fallback: reasoning_effort ignore (HTTP 400)"
        lines.append(
            "- **`{}` / `{}`** : {} ({}){}".format(
                r["model_spec"],
                r["task"],
                "PASS" if r.get("pass") else "FAIL",
                "; ".join(reasons) if reasons else "Tous criteres OCCT OK",
                suffix,
            )
        )
    if run_meta.get("integrity_diffs"):
        lines.extend(["", "## Alertes Integrite", ""])
        for d in run_meta["integrity_diffs"]:
            lines.append("- {}".format(d))
    return "\n".join(lines) + "\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Benchmark A/B multi-backends Ollama/Unsloth pour PhysCAD MCP.")
    parser.add_argument("--preset", choices=("calibration", "full"), default="calibration")
    parser.add_argument("--models", default="", help="Liste virgule de specs provider/model@effort.")
    parser.add_argument("--tasks", default="", help="Liste virgule de taches (ex: T1,T2,T3).")
    parser.add_argument("--include-gemma", action="store_true", help="Ajoute gemma4:26b-kilo@low au preset.")
    parser.add_argument("--host", default=DEFAULT_PHYSCAD_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PHYSCAD_PORT)
    parser.add_argument("--max-turns", type=int, default=24)
    parser.add_argument("--timeout-task", type=float, default=360.0)
    parser.add_argument("--output-dir", default="")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args(argv)


def build_model_specs(args: argparse.Namespace) -> list[str]:
    """Construit la liste ordonnee de specs (bloc Ollama puis bloc Unsloth)."""
    if args.models.strip():
        model_specs = [m.strip() for m in args.models.split(",") if m.strip()]
    elif args.preset == "calibration":
        model_specs = list(CALIBRATION_MODELS)
    else:
        model_specs = list(FULL_MODELS)
    if args.include_gemma and OPTIONAL_GEMMA_MODEL not in model_specs:
        # Inserer dans le bloc Ollama (avant le premier modele Unsloth) pour limiter les switchs VRAM.
        insert_idx = len(model_specs)
        for i, spec in enumerate(model_specs):
            if spec.startswith("unsloth/"):
                insert_idx = i
                break
        model_specs.insert(insert_idx, OPTIONAL_GEMMA_MODEL)
    return model_specs


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    env_file = load_env_file()

    model_specs = build_model_specs(args)
    parsed_models = [parse_model_spec(s) for s in model_specs]

    if args.tasks.strip():
        tasks = [t.strip().upper() for t in args.tasks.split(",") if t.strip()]
    elif args.preset == "calibration":
        tasks = ["T1"]
    else:
        tasks = ["T1", "T2", "T3"]

    protected_files = [DEFAULT_MASTER_PATH]
    if "T2" in tasks and DEFAULT_T2_SOURCE.exists():
        protected_files.append(DEFAULT_T2_SOURCE)
    if "T3" in tasks and DEFAULT_T3_SOURCE.exists():
        protected_files.append(DEFAULT_T3_SOURCE)

    hashes_before = snapshot_source_hashes(protected_files)
    print("SHA-256 initiaux enregistres pour {} fichier(s).".format(len(hashes_before)))
    for p_str, meta in hashes_before.items():
        print("  - {} : {} ({} octets)".format(Path(p_str).name, meta["sha256"][:16], meta["size"]))

    client = PhysCADMCPClient(host=args.host, port=args.port, timeout=60.0)
    client.initialize()
    physcad_ver = client.version()
    guard = BenchSessionGuard(client)
    guard.init_catalog()
    tabs0 = client.call("tab_list", {})
    print("PhysCAD MCP OK : v{} | outils exposes au LLM: {}/{}".format(
        physcad_ver, len(guard.filtered_tools), len(guard.all_tools)
    ))
    print("Onglets initiaux : {}".format(json.dumps(tabs0, ensure_ascii=False)))

    # Verification endpoints LLM
    providers_used = sorted({m["provider"] for m in parsed_models})
    endpoint_cache: dict[str, tuple[str, str]] = {}
    for prov in providers_used:
        base_url, api_key = resolve_endpoint_config(prov, env_file)
        endpoint_cache[prov] = (base_url, api_key)
        try:
            avail = check_openai_models(base_url, api_key)
            print("Backend {} OK ({}) : {} modele(s) visible(s)".format(prov, base_url, len(avail)))
            for m in parsed_models:
                if m["provider"] == prov and m["model"] not in avail:
                    print("  [WARN] Modele absent de /models: {}".format(m["model"]))
        except Exception as exc:
            print("Backend {} ERREUR ({}) : {}".format(prov, base_url, exc))
            if args.dry_run:
                return 1
            raise

    if args.dry_run:
        print("Dry-run termine : {} modele(s) x {} tache(s) prets.".format(len(parsed_models), len(tasks)))
        return 0

    run_id = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = Path(args.output_dir) if args.output_dir else (DEFAULT_SANDBOX_ROOT / "reports" / run_id)
    out_dir.mkdir(parents=True, exist_ok=True)
    ollama_root = (os.environ.get("OLLAMA_BASE_URL") or env_file.get("OLLAMA_BASE_URL") or DEFAULT_OLLAMA_BASE_URL)

    results: list[dict[str, Any]] = []
    last_provider_model: tuple[str, str] | None = None
    active_unsloth_model: str | None = None

    try:
        for m in parsed_models:
            base_url, api_key = endpoint_cache[m["provider"]]
            cur_pm = (m["provider"], m["model"])
            if cur_pm != last_provider_model:
                unloaded_ollama = unload_all_ollama_models(ollama_root)
                if unloaded_ollama:
                    print("VRAM liberee (Ollama unload) : {}".format(", ".join(unloaded_ollama)))
                if active_unsloth_model or ("unsloth" in endpoint_cache and m["provider"] == "ollama"):
                    u_url, u_key = endpoint_cache.get("unsloth", resolve_endpoint_config("unsloth", env_file))
                    targets = [active_unsloth_model] if active_unsloth_model else None
                    unloaded_u = unload_unsloth_models(u_url, u_key, targets)
                    if unloaded_u:
                        print("VRAM liberee (Unsloth unload) : {}".format(", ".join(unloaded_u)))
                    active_unsloth_model = None
                elif m["provider"] == "unsloth":
                    unload_unsloth_models(base_url, api_key, None)

                print("=== Chauffe {} ===".format(m["spec"]))
                t_w0 = time.monotonic()
                if m["provider"] == "unsloth":
                    try:
                        load_s = load_unsloth_model(base_url, api_key, m["model"], max_seq_length=65536)
                        active_unsloth_model = m["model"]
                        print("  Unsloth load OK ({:.2f} s)".format(load_s))
                    except Exception as exc:
                        print("[WARN] Unsloth /v1/load {} erreur: {}".format(m["model"], exc))
                try:
                    call_chat_completion(
                        base_url=base_url,
                        api_key=api_key,
                        model=m["model"],
                        messages=[{"role": "user", "content": "Reponds simplement OK."}],
                        tools=None,
                        temperature=0.0,
                        effort="low" if m["provider"] == "unsloth" else "none",
                        max_tokens=32,
                        timeout=180.0,
                    )
                except Exception as exc:
                    print("[WARN] Chauffe {} erreur: {}".format(m["spec"], exc))
                cold_start_s = time.monotonic() - t_w0
                print("  Cold start: {:.2f} s".format(cold_start_s))
                last_provider_model = cur_pm
            else:
                cold_start_s = 0.0

            for task_id in tasks:
                print(">>> Run {} | {} ...".format(m["spec"], task_id))
                try:
                    res = run_single_task(
                        client=client,
                        guard=guard,
                        model_info=m,
                        base_url=base_url,
                        api_key=api_key,
                        task_id=task_id,
                        run_tag="{}_{}".format(run_id, m["slug"][:20]),
                        out_dir=out_dir,
                        max_turns=args.max_turns,
                        timeout_task=args.timeout_task,
                        cold_start_s=cold_start_s,
                        t2_source=DEFAULT_T2_SOURCE,
                        t3_source=DEFAULT_T3_SOURCE,
                    )
                except Exception as exc:
                    res = {
                        "model_spec": m["spec"],
                        "provider": m["provider"],
                        "model": m["model"],
                        "effort": m["effort"],
                        "effort_dropped_fallback": False,
                        "task": task_id,
                        "status_reason": "exception: {}".format(exc),
                        "pass": False,
                        "t_total_s": 0.0,
                        "t_llm_s": 0.0,
                        "t_mcp_s": 0.0,
                        "cold_start_s": round(cold_start_s, 2),
                        "turns": 0,
                        "mcp_calls": 0,
                        "mcp_errors": 0,
                        "prompt_tokens": 0,
                        "completion_tokens": 0,
                        "reasoning_chars": 0,
                        "oracle": {"pass": False, "reasons": [str(exc)], "bbox_ok": False, "timeline_errors": 0},
                        "png_path": "",
                        "png_bytes": 0,
                        "final_text_preview": "",
                    }
                results.append(res)
                print("    -> {} | T_total={:.2f}s (LLM={:.2f}s, MCP={:.2f}s) | calls={} errs={}".format(
                    "PASS" if res["pass"] else "FAIL",
                    res["t_total_s"],
                    res["t_llm_s"],
                    res["t_mcp_s"],
                    res["mcp_calls"],
                    res["mcp_errors"],
                ))
                # Sauvegarde checkpoint incrementale pour suivi temps reel.
                ckpt_meta = {
                    "run_id": run_id,
                    "timestamp": dt.datetime.now().isoformat(timespec="seconds"),
                    "physcad_version": physcad_ver,
                    "physcad_port": args.port,
                    "preset": args.preset,
                    "run_status": "in_progress ({}/{})".format(len(results), len(parsed_models) * len(tasks)),
                    "integrity_ok": True,
                    "integrity_status": "EN COURS (verification finale en fin de campagne)",
                    "integrity_diffs": [],
                    "output_dir": str(out_dir),
                }
                (out_dir / "results.json").write_text(
                    json.dumps({"meta": ckpt_meta, "results": results}, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
                (out_dir / "REPORT.md").write_text(render_report_markdown(ckpt_meta, results), encoding="utf-8")
    finally:
        if active_unsloth_model and "unsloth" in endpoint_cache:
            u_url, u_key = endpoint_cache["unsloth"]
            unload_unsloth_models(u_url, u_key, [active_unsloth_model])
        unload_all_ollama_models(ollama_root)

    # Verification integrite finale SHA-256
    integrity_ok, integrity_diffs = verify_source_hashes(hashes_before)
    run_meta = {
        "run_id": run_id,
        "timestamp": dt.datetime.now().isoformat(timespec="seconds"),
        "physcad_version": physcad_ver,
        "physcad_port": args.port,
        "preset": args.preset,
        "integrity_ok": integrity_ok,
        "integrity_diffs": integrity_diffs,
        "output_dir": str(out_dir),
    }

    (out_dir / "results.json").write_text(
        json.dumps({"meta": run_meta, "results": results}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    report_md = render_report_markdown(run_meta, results)
    (out_dir / "REPORT.md").write_text(report_md, encoding="utf-8")

    print("\n" + report_md)
    print("Rapport ecrit dans : {}".format(out_dir))
    return 0 if integrity_ok else 2


if __name__ == "__main__":
    sys.exit(main())
