"""Lightweight stdio MCP server for Claude, Cursor, and Google Antigravity.

Never call print() in an MCP stdio server — log exclusively to sys.stderr.
"""

from __future__ import annotations

import json
import logging
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

try:
    from mcp.server import MCPServer
except ImportError:
    from mcp.server.fastmcp import FastMCP as MCPServer

from synthdrop.acestep_client import AceStepClient, AceStepError, generate_and_record
from synthdrop.disclosure import render_handoff_notes, validate_review_v2
from synthdrop.profiles import PROFILES
from synthdrop.qa import inspect_audio, inspect_cover

logging.basicConfig(stream=sys.stderr, level=logging.INFO)
logger = logging.getLogger("synthdrop.mcp")

mcp = MCPServer(
    "SynthDrop",
    instructions=(
        "Local music release QA, multi-distributor profiles (RouteNote Free, "
        "DistroKid, UnitedMasters, Symphonic), 2026 AI disclosure validation "
        "(Spotify DDEX, Apple Music Transparency Tags), and local ACE-Step 1.5 generation."
    ),
)


@mcp.tool()
def list_distributor_profiles() -> dict[str, Any]:
    """Return technical limits and compliance checklists for all supported distributors."""
    return {pid: asdict(profile) for pid, profile in PROFILES.items()}


@mcp.tool()
def check_audio_and_cover(
    audio_path: str,
    cover_path: str,
    distributor: str = "routenote_free",
) -> dict[str, Any]:
    """Validate audio loudness/format (FFmpeg) and cover art specs for a distributor."""
    audio_err, audio_warn, audio_meta = inspect_audio(audio_path, profile_id=distributor)
    cover_err, cover_warn, cover_meta = inspect_cover(cover_path, profile_id=distributor)
    errors = audio_err + cover_err
    warnings = audio_warn + cover_warn
    return {
        "distributor": distributor,
        "passed": len(errors) == 0,
        "audio": audio_meta,
        "cover": cover_meta,
        "errors": errors,
        "warnings": warnings,
    }


@mcp.tool()
def validate_release_disclosures(review_json_path: str) -> dict[str, Any]:
    """Validate a v2.0 review.json file and render the copy-paste distributor note."""
    path = Path(review_json_path).expanduser().resolve()
    if not path.is_file():
        return {"passed": False, "errors": [f"File not found: {path}"], "warnings": []}

    try:
        review = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"passed": False, "errors": [f"Failed to read review JSON: {exc}"], "warnings": []}

    errors, warnings = validate_review_v2(review)
    handoff = render_handoff_notes(review) if not errors else ""
    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "handoff_notes": handoff,
    }


@mcp.tool()
def check_acestep_health(api_url: str = "http://localhost:8001") -> dict[str, Any]:
    """Check whether the local ACE-Step 1.5 REST API server is reachable."""
    try:
        client = AceStepClient(base_url=api_url)
        health = client.check_health()
        return {"reachable": True, "api_url": api_url, "details": health}
    except AceStepError as exc:
        return {"reachable": False, "api_url": api_url, "error": str(exc)}


@mcp.tool()
def generate_acestep_track(
    release_dir: str,
    prompt: str,
    lyrics: str = "",
    duration: float = 120.0,
    bpm: int | None = None,
    model: str | None = None,
    seed: int | None = None,
    api_url: str = "http://localhost:8001",
) -> dict[str, Any]:
    """Generate mix.wav via local ACE-Step 1.5 API and write acestep-provenance.json."""
    target = Path(release_dir).expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    try:
        client = AceStepClient(base_url=api_url)
        prov_path = generate_and_record(
            release_dir=target,
            client=client,
            prompt=prompt,
            lyrics=lyrics,
            duration=duration,
            bpm=bpm,
            model=model,
            seed=seed,
        )
    except AceStepError as exc:
        return {"ok": False, "error": str(exc)}
    provenance = json.loads(prov_path.read_text(encoding="utf-8"))
    return {
        "ok": True,
        "mix_wav": str(target / "mix.wav"),
        "provenance_file": str(prov_path),
        "provenance": provenance,
    }


@mcp.resource("synthdrop://policy/2026-disclosures")
def disclosure_policy_reference() -> str:
    """Summary of 2026 AI disclosure rules enforced by SynthDrop."""
    return (
        "RouteNote Free: Disclose exact AI tool URLs, commercial rights proof, "
        "no voice cloning/impersonation, exclude YouTube Content ID.\n"
        "DistroKid: 24-bit WAV/FLAC up to 1 GB, safe filenames, AI Credits, commercial rights.\n"
        "UnitedMasters: Prefer 24-bit WAV (FLAC converts to 16-bit), 3000px cover, manual AI cover tag.\n"
        "Symphonic: Zero embedded audio metadata (auto-stripped), JPEG-only cover, tool terms proof.\n"
        "Spotify DDEX: Declare AI roles separately across vocals, instrumentation, "
        "composition, lyrics, post_production, and AI Persona profile status.\n"
        "Apple Music Transparency Tags: Declare material AI use across artwork, "
        "track, composition, and music_video. Must stay consistent with Spotify DDEX."
    )


@mcp.prompt()
def audit_release_folder(release_dir: str) -> str:
    """Guide the AI agent through a full pre-upload audit of a SynthDrop release."""
    return (
        f"Audit the SynthDrop release in '{release_dir}':\n"
        "1. Call list_distributor_profiles to confirm the target distributor's limits.\n"
        "2. Run check_audio_and_cover on the release's master audio and cover art.\n"
        "3. Run validate_release_disclosures on build-v1/review.json.\n"
        "4. Report every blocker and store warning in plain language, and print "
        "the copy-paste disclosure handoff note if everything passes."
    )


def main() -> None:
    logger.info("Starting SynthDrop MCP server over stdio")
    mcp.run()


if __name__ == "__main__":
    main()
