"""Gradio release checker UI (local `synthdrop ui` and Hugging Face Spaces)."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Disable Gradio telemetry before importing gradio.
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")

import gradio as gr

from synthdrop.disclosure import render_handoff_notes, validate_review_v2
from synthdrop.profiles import PROFILES, resolve_profile_id
from synthdrop.qa import inspect_audio, inspect_cover

_TEMP_PREFIX = "synthdrop-ui-"
_TEMP_RETENTION_SECONDS = 3600


def _cleanup_stale_ui_dirs(
    base_dir: Path | None = None,
    max_age_seconds: int = _TEMP_RETENTION_SECONDS,
) -> None:
    """Remove stale SynthDrop UI temp folders older than max_age_seconds."""
    root = base_dir or Path(tempfile.gettempdir())
    cutoff = time.time() - max_age_seconds
    for entry in root.glob(f"{_TEMP_PREFIX}*"):
        try:
            if entry.is_dir() and entry.stat().st_mtime < cutoff:
                shutil.rmtree(entry, ignore_errors=True)
        except OSError:
            continue


def run_release_check(
    distributor: str,
    audio_path: str | None,
    cover_path: str | None,
    release_id: str,
    ai_level: str,
    tool_name: str,
    tool_url: str,
    rights_proof: str,
    human_edits: str,
    ddex_roles: list[str],
    ai_persona: bool,
    apple_tags: list[str],
    rn_checks: list[str],
    signoffs: list[str],
    accept_terms: bool = False,
) -> tuple[str, str, str, str]:
    """Run audio/cover QA plus v2.0 disclosure checks and export downloadable files."""
    if not accept_terms:
        return (
            "### BLOCKED: Please accept the Terms of Service and Privacy Policy before running a check.",
            "",
            "",
            "",
        )
    try:
        profile_id = resolve_profile_id(distributor)
    except ValueError as exc:
        return f"### BLOCKED: {exc}", "", "", ""

    _cleanup_stale_ui_dirs()
    accepted_at_utc = datetime.now(timezone.utc).isoformat()
    audio_err, audio_warn, audio_meta = inspect_audio(audio_path, profile_id=profile_id)
    cover_err, cover_warn, cover_meta = inspect_cover(cover_path, profile_id=profile_id)

    tools_used: list[dict[str, Any]] = []
    if ai_level != "human_only":
        tools_used.append(
            {
                "name": tool_name.strip(),
                "asset_role": "audio_and_composition",
                "platform_url": tool_url.strip(),
                "license_or_plan": "User-declared",
                "commercial_rights_proof": rights_proof.strip(),
                "seed_or_job_id": "",
            }
        )

    review = {
        "schema_version": "2.0",
        "release_id": release_id.strip() or "untitled-v1",
        "distributor_profile": profile_id,
        "is_demo": False,
        "artifacts": {"audio_qc": audio_meta, "cover_qc": cover_meta},
        "provenance": {
            "ai_involvement_level": ai_level,
            "tools_used": tools_used,
            "human_contributions": [x.strip() for x in human_edits.split(",") if x.strip()],
        },
        "disclosures": {
            "spotify_ddex": {
                "vocals": "vocals" in ddex_roles,
                "instrumentation": "instrumentation" in ddex_roles,
                "composition": "composition" in ddex_roles,
                "lyrics": "lyrics" in ddex_roles,
                "post_production": "post_production" in ddex_roles,
                "ai_persona_artist_profile": ai_persona,
            },
            "apple_music_transparency": {
                "artwork": "artwork" in apple_tags,
                "track": "track" in apple_tags,
                "composition": "composition" in apple_tags,
                "music_video": "music_video" in apple_tags,
            },
            "routenote_moderation": {
                "ai_tools_disclosed_with_urls": "tools_disclosed" in rn_checks,
                "commercial_rights_verified": "rights_verified" in rn_checks,
                "no_unauthorized_voice_cloning": "no_voice_cloning" in rn_checks,
                "no_artist_impersonation": "no_impersonation" in rn_checks,
                "youtube_content_id_excluded": "exclude_content_id" in rn_checks,
            },
        },
        "review_signoff": {
            "audio_listened_end_to_end": "audio_checked" in signoffs,
            "artwork_inspected_at_3000px": "cover_checked" in signoffs,
            "reviewed_by": "web-ui",
            "reviewed_at_utc": "",
            "terms_accepted_at_utc": accepted_at_utc,
        },
    }

    disc_err, disc_warn = validate_review_v2(review)
    all_errors = audio_err + cover_err + disc_err
    all_warnings = audio_warn + cover_warn + disc_warn

    verdict = (
        "PASS: Ready for distributor upload"
        if not all_errors
        else f"BLOCKED: {len(all_errors)} issue(s) to fix"
    )
    lines = [
        f"### {verdict}",
        f"**Distributor:** {PROFILES[profile_id].label}",
        f"**Audio:** {audio_meta or 'Not checked'}",
        f"**Cover:** {cover_meta or 'Not checked'}",
    ]
    if all_errors:
        lines.append("\n**Blockers (Must Fix):**")
        lines.extend(f"- {e}" for e in all_errors)
    if all_warnings:
        lines.append("\n**Store Warnings:**")
        lines.extend(f"- {w}" for w in all_warnings)

    handoff_text = render_handoff_notes(review)
    out_dir = Path(tempfile.mkdtemp(prefix=_TEMP_PREFIX))
    review_file = out_dir / "review.json"
    handoff_file = out_dir / "disclosure-handoff.txt"
    review_file.write_text(json.dumps(review, indent=2), encoding="utf-8")
    handoff_file.write_text(handoff_text, encoding="utf-8")

    return "\n".join(lines), handoff_text, str(review_file), str(handoff_file)


def build_ui() -> gr.Blocks:
    with gr.Blocks(title="SynthDrop Release Checker", analytics_enabled=False) as demo:
        gr.Markdown(
            "# SynthDrop Release Checker\n"
            "Check audio loudness, cover art specs, and 2026 AI disclosures "
            "(RouteNote Free, DistroKid, UnitedMasters, Symphonic, Spotify DDEX, Apple Music) "
            "before uploading. *Files are processed in temporary storage (purged after 1 hour), "
            "Gradio analytics are disabled, and nothing is published or used for AI training.* "
            "See [PRIVACY.md](https://github.com/Mahantesh-075/SynthDrop/blob/main/PRIVACY.md) "
            "and [TERMS.md](https://github.com/Mahantesh-075/SynthDrop/blob/main/TERMS.md)."
        )

        distributor = gr.Dropdown(
            label="Target Distributor",
            choices=[(p.label, p.id) for p in PROFILES.values()],
            value="routenote_free",
        )

        with gr.Row():
            audio_in = gr.Audio(label="Master Audio (WAV / FLAC / MP3)", type="filepath")
            cover_in = gr.Image(label="Cover Art (3000x3000 RGB)", type="filepath")

        with gr.Row():
            release_id = gr.Textbox(label="Release ID", value="my-single-v1")
            ai_level = gr.Dropdown(
                label="AI Involvement Level",
                choices=["human_only", "ai_assisted", "fully_ai"],
                value="ai_assisted",
            )

        with gr.Row():
            tool_name = gr.Textbox(label="AI Tool Name", value="ACE-Step 1.5")
            tool_url = gr.Textbox(
                label="AI Platform URL",
                value="https://github.com/ACE-Music/ACE-Step-1.5",
            )
            rights_proof = gr.Textbox(
                label="Commercial Rights Evidence",
                value="Local Apache-2.0 open-weights run with commercial rights",
            )
            human_edits = gr.Textbox(
                label="Human Contributions (comma-separated)",
                value="DAW arrangement edits, manual mix and mastering",
            )

        ddex_roles = gr.CheckboxGroup(
            label="Spotify DDEX AI Credits (check where AI was used)",
            choices=["vocals", "instrumentation", "composition", "lyrics", "post_production"],
            value=["instrumentation", "composition"],
        )
        ai_persona = gr.Checkbox(
            label="Artist profile is an AI Persona (Spotify for Artists)",
            value=False,
        )
        apple_tags = gr.CheckboxGroup(
            label="Apple Music Transparency Tags (check where AI was materially used)",
            choices=["artwork", "track", "composition", "music_video"],
            value=["track", "composition"],
        )
        rn_checks = gr.CheckboxGroup(
            label="Distributor & Moderation Confirmations",
            choices=[
                ("AI tools disclosed with URLs", "tools_disclosed"),
                ("Commercial rights verified", "rights_verified"),
                ("No unauthorized voice cloning", "no_voice_cloning"),
                ("No artist impersonation", "no_impersonation"),
                ("Exclude from YouTube Content ID", "exclude_content_id"),
            ],
            value=[
                "tools_disclosed",
                "rights_verified",
                "no_voice_cloning",
                "no_impersonation",
                "exclude_content_id",
            ],
        )
        signoffs = gr.CheckboxGroup(
            label="Human Final Signoff",
            choices=[
                ("Listened to master end-to-end", "audio_checked"),
                ("Inspected cover artwork at full size", "cover_checked"),
            ],
        )
        accept_terms = gr.Checkbox(
            label="I accept the Terms of Service and Privacy Policy (temporary processing, no legal guarantee)",
            value=False,
        )

        check_btn = gr.Button("Run Distributor Readiness Check", variant="primary")
        report_out = gr.Markdown(label="Readiness Scorecard")
        handoff_out = gr.Textbox(label="Copy-Paste Distributor Disclosure Note", lines=14)

        with gr.Row():
            review_dl = gr.File(label="Download review.json")
            handoff_dl = gr.File(label="Download disclosure-handoff.txt")

        check_btn.click(
            fn=run_release_check,
            inputs=[
                distributor,
                audio_in,
                cover_in,
                release_id,
                ai_level,
                tool_name,
                tool_url,
                rights_proof,
                human_edits,
                ddex_roles,
                ai_persona,
                apple_tags,
                rn_checks,
                signoffs,
                accept_terms,
            ],
            outputs=[report_out, handoff_out, review_dl, handoff_dl],
        )

    return demo


def launch_ui(host: str = "127.0.0.1", port: int = 7860, share: bool = False) -> None:
    build_ui().launch(server_name=host, server_port=port, share=share)
