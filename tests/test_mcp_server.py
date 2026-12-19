"""Offline tests for the SynthDrop MCP server (supports mcp 1.x and 2.x)."""

import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from synthdrop.mcp_server import (
    check_acestep_health,
    generate_acestep_track,
    list_distributor_profiles,
    mcp,
    validate_release_disclosures,
)


class SynthDropMCPTests(unittest.TestCase):
    def test_lists_expected_tools(self) -> None:
        async def run() -> set[str]:
            try:
                from mcp import Client

                async with Client(mcp) as client:
                    result = await client.list_tools()
                    return {tool.name for tool in result.tools}
            except ImportError:
                tools = await mcp.list_tools()
                return {tool.name for tool in tools}

        tool_names = asyncio.run(run())
        self.assertTrue(
            {
                "list_distributor_profiles",
                "check_audio_and_cover",
                "validate_release_disclosures",
                "check_acestep_health",
                "generate_acestep_track",
            }.issubset(tool_names)
        )

    def test_list_distributor_profiles(self) -> None:
        profiles = list_distributor_profiles()
        self.assertEqual(
            set(profiles.keys()),
            {"routenote_free", "distrokid", "unitedmasters", "symphonic"},
        )

    def test_validate_release_disclosures_error_paths(self) -> None:
        missing = validate_release_disclosures("nonexistent-review-xyz.json")
        self.assertFalse(missing["passed"])
        self.assertTrue(any("not found" in e.lower() for e in missing["errors"]))

        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "review.json"
            bad.write_text("{not-json", encoding="utf-8")
            result = validate_release_disclosures(str(bad))
            self.assertFalse(result["passed"])
            self.assertTrue(any("Failed to read" in e for e in result["errors"]))

    def test_check_acestep_health_invalid_url(self) -> None:
        res = check_acestep_health(api_url="file:///bad")
        self.assertFalse(res["reachable"])
        self.assertIn("error", res)

    def test_generate_acestep_track_invalid_url_returns_structured_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = generate_acestep_track(
                release_dir=tmp,
                prompt="82 BPM lofi",
                api_url="file:///bad",
            )
            self.assertFalse(res["ok"])
            self.assertIn("error", res)

    def test_policy_resource_registered(self) -> None:
        async def run() -> set[str]:
            resources = await mcp.list_resources()
            return {str(r.uri) for r in resources}

        uris = asyncio.run(run())
        self.assertIn("synthdrop://policy/2026-disclosures", uris)


if __name__ == "__main__":
    unittest.main()
