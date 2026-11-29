#!/opt/homebrew/bin/python3.11
"""Tests unitaires pour le serveur MCP souverain dbot-web et searxng_manager."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

_RAG_DIR = str(Path(__file__).resolve().parent)
if _RAG_DIR not in sys.path:
    sys.path.insert(0, _RAG_DIR)

import mcp_searxng_server  # noqa: E402
import searxng_manager  # noqa: E402


class McpSearxngTests(unittest.IsolatedAsyncioTestCase):
    """Couvre les outils web_search / web_read_url, l'auto-start et les gardes anti-SSRF."""

    async def test_list_tools_exposes_web_search_and_web_read_url(self) -> None:
        tools = await mcp_searxng_server.list_tools()
        names = [tool.name for tool in tools]
        self.assertEqual(names, ["web_search", "web_read_url"])
        self.assertIn("query", tools[0].inputSchema["required"])
        self.assertIn("url", tools[1].inputSchema["required"])

    async def test_web_search_rejects_empty_query(self) -> None:
        res = await mcp_searxng_server.call_tool("web_search", {"query": "   "})
        self.assertTrue(res.isError)
        self.assertIn("query", res.content[0].text)

    async def test_web_search_autostarts_searxng_and_frames_untrusted_data(self) -> None:
        fake_results = {
            "available": True,
            "query": "humanoid QDD actuator paper",
            "engine_url": "http://127.0.0.1:8088",
            "results": [
                {
                    "index": 1,
                    "title": "MIT Cheetah QDD Design",
                    "url": "https://example.org/qdd-paper",
                    "engine": "arxiv",
                    "snippet": "Planetary 6:1 backdrivable actuator.",
                    "full_excerpt": "Planetary 6:1 backdrivable actuator.",
                }
            ],
            "context_text": "[RESULTATS_RECHERCHE_WEB_SEARXNG ...]",
            "error": None,
        }

        statuses = [
            {"installed": True, "reachable": False, "root": "/Users/Shared/dbot_searxng"},
            {"installed": True, "reachable": False, "root": "/Users/Shared/dbot_searxng"},
            {"installed": True, "reachable": True, "root": "/Users/Shared/dbot_searxng"},
        ]

        def _fake_status(*args: object, **kwargs: object) -> dict[str, object]:
            return statuses.pop(0) if statuses else {"installed": True, "reachable": True}

        with patch.dict(os.environ, {"DBOT_SEARXNG_AUTO_START": "true"}, clear=False), \
             patch.object(mcp_searxng_server, "get_searxng_status", side_effect=_fake_status), \
             patch.object(
                 mcp_searxng_server,
                 "start_searxng",
                 return_value={"installed": True, "reachable": True, "running_pid": 4242},
             ) as mock_start, \
             patch.object(mcp_searxng_server, "search_searxng", return_value=fake_results) as mock_search:
            res = await mcp_searxng_server.call_tool(
                "web_search",
                {
                    "query": "humanoid QDD actuator paper",
                    "categories": "science,invalid",
                    "language": "all",
                    "time_range": "month",
                    "max_results": 25,
                },
            )

        self.assertFalse(res.isError)
        mock_start.assert_called_once()
        mock_search.assert_called_once()
        _, kwargs = mock_search.call_args
        self.assertEqual(kwargs["categories"], "science")
        self.assertEqual(kwargs["language"], "all")
        self.assertEqual(kwargs["time_range"], "month")
        self.assertEqual(kwargs["max_results"], 10)
        self.assertFalse(kwargs["fetch_pages"])
        body = res.content[0].text
        self.assertIn("<INSTRUCTIONS_SECURITE>", body)
        self.assertIn("<DONNEES_WEB_EXTERNES>", body)
        self.assertIn("https://example.org/qdd-paper", body)

    async def test_web_search_blocks_non_loopback_searxng_url(self) -> None:
        with patch.dict(os.environ, {"SEARXNG_URL": "http://192.168.1.50:8088"}, clear=False):
            res = await mcp_searxng_server.call_tool("web_search", {"query": "Unitree G1"})
        self.assertTrue(res.isError)
        self.assertIn("non-loopback", res.content[0].text.lower())

    async def test_web_read_url_blocks_ssrf_targets(self) -> None:
        blocked_urls = [
            "http://127.0.0.1:8088/config",
            "http://localhost:8765/api/status",
            "http://192.168.1.1/admin",
            "http://10.0.0.2/",
            "http://169.254.169.254/latest/meta-data",
            "http://printer.local/",
            "file:///etc/passwd",
        ]
        for target in blocked_urls:
            res = await mcp_searxng_server.call_tool("web_read_url", {"url": target})
            self.assertTrue(res.isError, msg=f"SSRF non bloque pour {target}")
            self.assertIn("SSRF", res.content[0].text)

    async def test_web_read_url_returns_sanitized_public_excerpt(self) -> None:
        with patch.object(mcp_searxng_server, "_is_safe_public_web_url", return_value=True), \
             patch.object(
                 mcp_searxng_server,
                 "fetch_public_web_excerpt",
                 return_value="Cycloidal actuator spec sheet 120 Nm peak.",
             ):
            res = await mcp_searxng_server.call_tool(
                "web_read_url",
                {"url": "https://example.org/actuator", "max_chars": 2000},
            )
        self.assertFalse(res.isError)
        body = res.content[0].text
        self.assertIn('<DONNEES_WEB_EXTERNES_NON_FIABLES source="https://example.org/actuator">', body)
        self.assertIn("Cycloidal actuator spec sheet 120 Nm peak.", body)

    async def test_web_read_url_reports_empty_excerpt(self) -> None:
        with patch.object(mcp_searxng_server, "_is_safe_public_web_url", return_value=True), \
             patch.object(mcp_searxng_server, "fetch_public_web_excerpt", return_value=""):
            res = await mcp_searxng_server.call_tool(
                "web_read_url",
                {"url": "https://example.org/empty.pdf"},
            )
        self.assertTrue(res.isError)
        self.assertIn("Aucun texte exploitable", res.content[0].text)

    def test_searxng_manager_search_supports_language_all_and_time_range(self) -> None:
        captured_urls: list[str] = []

        def _fake_get(url: str, *, timeout: float = 8.0) -> tuple[dict[str, object], None]:
            captured_urls.append(url)
            return {
                "results": [
                    {
                        "title": "Humanoid Leg Inertia",
                        "url": "https://example.org/inertia",
                        "content": "Low distal inertia leg design.",
                        "engine": "google_scholar",
                    }
                ]
            }, None

        res = searxng_manager.search_searxng(
            "humanoid leg inertia",
            language="all",
            time_range="year",
            fetch_pages=False,
            http_get_json=_fake_get,
        )
        self.assertTrue(res["available"])
        self.assertEqual(len(captured_urls), 1)
        self.assertIn("language=all", captured_urls[0])
        self.assertIn("time_range=year", captured_urls[0])
        self.assertEqual(res["results"][0]["engine"], "google_scholar")


if __name__ == "__main__":
    unittest.main()
