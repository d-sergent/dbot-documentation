#!/usr/bin/env python3
"""Minimal stateless CLI helper to delegate bounded tasks to local Unsloth Studio.

Usage examples:
  python3.11 Code/scripts/unsloth_worker.py --prompt "Resume en 5 puces" --input-file logs.txt
  cat report.json | python3.11 Code/scripts/unsloth_worker.py --prompt "Liste les erreurs uniques"
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import pathlib
import re
import sys
from urllib.parse import urlparse


REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
KILO_CONFIG_PATH = REPO_ROOT / ".kilo" / "kilo.jsonc"
DEFAULT_BASE_URL = "http://127.0.0.1:8888/v1"
DEFAULT_MODEL = "unsloth/Qwen4-35B-A3B-GGUF"
THINK_RE = re.compile(r"<think>.*?</think>\s*", re.DOTALL)


def _load_dotenv_value(key: str) -> str | None:
    env_path = REPO_ROOT / ".env"
    if not env_path.is_file():
        return None
    for raw_line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k.strip() == key:
            return v.strip().strip('"').strip("'")
    return None


def _resolve_api_key() -> str:
    env_val = os.environ.get("UNSLOTH_API_KEY") or _load_dotenv_value("UNSLOTH_API_KEY")
    if env_val:
        return env_val
    if KILO_CONFIG_PATH.is_file():
        cfg = json.loads(KILO_CONFIG_PATH.read_text(encoding="utf-8"))
        key = (
            cfg.get("provider", {})
            .get("unsloth-qwen4", {})
            .get("options", {})
            .get("apiKey", "")
        )
        if key:
            return key
    raise RuntimeError(
        "Missing UNSLOTH_API_KEY (set env var, .env entry, or .kilo/kilo.jsonc provider option)."
    )


def _resolve_base_url() -> str:
    return os.environ.get("UNSLOTH_BASE_URL") or _load_dotenv_value("UNSLOTH_BASE_URL") or DEFAULT_BASE_URL


def _validate_local_url(base_url: str) -> tuple[str, int, str, bool]:
    parsed = urlparse(base_url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Unsupported URL scheme: {parsed.scheme!r}")
    host = parsed.hostname or "127.0.0.1"
    is_https = parsed.scheme == "https"
    port = parsed.port or (443 if is_https else 80)
    prefix = parsed.path.rstrip("/")
    return host, port, prefix, is_https


def call_unsloth(
    prompt: str,
    context_text: str,
    system_prompt: str,
    model: str,
    temperature: float,
    top_p: float,
    max_tokens: int,
    timeout: int,
    strip_think: bool,
) -> str:
    base_url = _resolve_base_url()
    host, port, prefix, is_https = _validate_local_url(base_url)
    api_key = _resolve_api_key()

    user_content = prompt if not context_text else f"{prompt}\n\n--- CONTEXT ---\n{context_text}"
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": user_content})

    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "top_p": top_p,
        "max_tokens": max_tokens,
        "stream": False,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    conn_cls = http.client.HTTPSConnection if is_https else http.client.HTTPConnection
    conn = conn_cls(host, port, timeout=timeout)
    try:
        conn.request("POST", f"{prefix}/chat/completions", body=json.dumps(payload), headers=headers)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8", errors="replace")
        if resp.status != 200:
            raise RuntimeError(f"Unsloth HTTP {resp.status}: {raw[:400]}")
        data = json.loads(raw)
    finally:
        conn.close()

    choice = (data.get("choices") or [{}])[0]
    content = (choice.get("message") or {}).get("content") or ""
    if strip_think:
        content = THINK_RE.sub("", content).strip()
    return content


def main() -> int:
    parser = argparse.ArgumentParser(description="Stateless worker delegating bounded tasks to local Unsloth.")
    parser.add_argument("--prompt", required=True, help="Task instruction for the local model.")
    parser.add_argument("--input-file", default="", help="Optional input text/JSON/log file to attach.")
    parser.add_argument("--max-input-chars", type=int, default=60000, help="Hard cap on input context chars.")
    parser.add_argument(
        "--system",
        default="Reponds de facon factuelle, concise et directement exploitable. Zero LaTeX, zero $.",
        help="System instruction.",
    )
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Unsloth model id.")
    parser.add_argument("--temperature", type=float, default=0.6, help="Sampling temperature (0.6 recommended for Qwen4).")
    parser.add_argument("--top-p", type=float, default=0.95, help="Top-p nucleus sampling.")
    parser.add_argument("--max-tokens", type=int, default=4096, help="Max output tokens.")
    parser.add_argument("--timeout", type=int, default=120, help="HTTP timeout in seconds.")
    parser.add_argument("--keep-think", action="store_true", help="Keep <think>...</think> blocks in stdout.")
    args = parser.parse_args()

    context_text = ""
    if args.input_file:
        p = pathlib.Path(args.input_file)
        context_text = p.read_text(encoding="utf-8", errors="replace")
    elif not sys.stdin.isatty():
        context_text = sys.stdin.read()

    if len(context_text) > args.max_input_chars:
        context_text = context_text[: args.max_input_chars] + "\n...[TRONQUE]..."

    result = call_unsloth(
        prompt=args.prompt,
        context_text=context_text,
        system_prompt=args.system,
        model=args.model,
        temperature=args.temperature,
        top_p=args.top_p,
        max_tokens=args.max_tokens,
        timeout=args.timeout,
        strip_think=not args.keep_think,
    )
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
