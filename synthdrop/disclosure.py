"""2026 AI disclosure schema (v2.0), validation, and handoff note generator."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .profiles import get_profile

VALID_LEVELS = frozenset({"human_only", "ai_assisted", "fully_ai"})

REQUIRED_ROUTENOTE_FLAGS = (
    "ai_tools_disclosed_with_urls",
    "commercial_rights_verified",
    "no_unauthorized_voice_cloning",
    "no_artist_impersonation",
    "youtube_content_id_excluded",
)

DDEX_ROLES = ("vocals", "instrumentation", "composition", "lyrics", "post_production")
APPLE_TAGS = ("artwork", "track", "composition", "music_video")


def build_review_v2_template(
    release_id: str,
    distributor_profile: str = "routenote_free",
    is_demo: bool = False,
    artifacts: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a fresh v2.0 disclosure block ready for human verification."""
    profile = get_profile(distributor_profile)
    return {
        "schema_version": "2.0",
        "release_id": release_id,
        "distributor_profile": profile.id,
        "is_demo": bool(is_demo),
        "artifacts": dict(artifacts or {}),
        "provenance": {
            "ai_involvement_level": "ai_assisted",
            "tools_used": [],
            "human_contributions": [],
        },
        "disclosures": {
            "spotify_ddex": {
                "vocals": False,
                "instrumentation": False,
                "composition": False,
                "lyrics": False,
                "post_production": False,
                "ai_persona_artist_profile": False,
            },
            "apple_music_transparency": {
                "artwork": False,
                "track": False,
                "composition": False,
                "music_video": False,
            },
            "routenote_moderation": {
                "ai_tools_disclosed_with_urls": False,
                "commercial_rights_verified": False,
                "no_unauthorized_voice_cloning": False,
                "no_artist_impersonation": False,
                "youtube_content_id_excluded": False,
            },
        },
        "review_signoff": {
            "audio_listened_end_to_end": False,
            "artwork_inspected_at_3000px": False,
            "reviewed_by": "",
            "reviewed_at_utc": "",
        },
    }


def validate_review_v2(review: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for a v2.0 review.json payload."""
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(review, dict):
        return ["Review payload must be a JSON object."], warnings

    if review.get("is_demo"):
        errors.append("Demo builds cannot be packed for distribution.")

    profile_id = str(review.get("distributor_profile") or "routenote_free")
    try:
        profile = get_profile(profile_id)
    except ValueError as exc:
        errors.append(str(exc))
        profile = get_profile("routenote_free")

    prov = review.get("provenance") or {}
    if not isinstance(prov, dict):
        errors.append("provenance must be an object.")
        prov = {}

    level = prov.get("ai_involvement_level")
    if level not in VALID_LEVELS:
        errors.append(f"ai_involvement_level must be one of {sorted(VALID_LEVELS)}.")

    tools = prov.get("tools_used") or []
    if not isinstance(tools, list):
        errors.append("provenance.tools_used must be a list.")
        tools = []

    if level != "human_only" and not tools:
        errors.append("At least one entry in provenance.tools_used is required when AI is used.")

    required_tool_fields = ("name", "asset_role", "commercial_rights_proof")
    if profile.require_tool_urls:
        required_tool_fields = ("name", "asset_role", "platform_url", "commercial_rights_proof")

    for i, tool in enumerate(tools):
        if not isinstance(tool, dict):
            errors.append(f"tools_used[{i}] must be an object.")
            continue
        for field in required_tool_fields:
            if not str(tool.get(field, "")).strip():
                errors.append(f"tools_used[{i}] is missing '{field}'.")

    disclosures = review.get("disclosures") or {}
    if not isinstance(disclosures, dict):
        errors.append("disclosures must be an object.")
        disclosures = {}

    rn = disclosures.get("routenote_moderation") or {}
    if not isinstance(rn, dict):
        errors.append("disclosures.routenote_moderation must be an object.")
        rn = {}

    for flag in REQUIRED_ROUTENOTE_FLAGS:
        if rn.get(flag) is True:
            continue
        if flag == "youtube_content_id_excluded" and not profile.require_content_id_opt_out:
            warnings.append(
                f"{profile.label} advisory: Consider excluding AI tracks from YouTube Content ID."
            )
            continue
        if flag == "ai_tools_disclosed_with_urls" and not profile.require_tool_urls:
            warnings.append(
                f"{profile.label} advisory: Keep exact AI tool URLs ready if moderation requests them."
            )
            continue
        errors.append(f"routenote_moderation.{flag} must be true before packing.")

    # Cross-check Spotify DDEX vs Apple Music Transparency Tags
    ddex = disclosures.get("spotify_ddex") or {}
    apple = disclosures.get("apple_music_transparency") or {}
    if isinstance(ddex, dict) and isinstance(apple, dict):
        any_audio_ai = any(ddex.get(k) for k in ("vocals", "instrumentation", "post_production"))
        if any_audio_ai and not apple.get("track"):
            errors.append(
                "Mismatch: Spotify audio AI role is true, but apple_music_transparency.track is false."
            )
        if (ddex.get("composition") or ddex.get("lyrics")) and not apple.get("composition"):
            errors.append(
                "Mismatch: Spotify composition/lyrics AI is true, but apple_music_transparency.composition is false."
            )

    signoff = review.get("review_signoff") or {}
    if not isinstance(signoff, dict) or (
        not signoff.get("audio_listened_end_to_end")
        or not signoff.get("artwork_inspected_at_3000px")
    ):
        errors.append("Complete audio and artwork human signoff in review_signoff.")

    # Non-blocking store policy warnings
    if level == "fully_ai":
        warnings.append(
            "Store warning: Fully AI tracks face monetization/delivery blocks on Tidal, Qobuz, and Bandcamp."
        )
        warnings.append(
            "Store warning: Exclude YouTube Content ID and Meta Rights Manager when submitting."
        )
    if isinstance(ddex, dict) and ddex.get("ai_persona_artist_profile"):
        warnings.append(
            "Spotify note: Self-disclose AI Persona in Spotify for Artists (excluded from algorithmic recommendations)."
        )

    return errors, warnings


def render_handoff_notes(review: dict[str, Any]) -> str:
    """Render copy-paste disclosure notes and distributor checklist from a v2.0 review payload."""
    profile = get_profile(str(review.get("distributor_profile") or "routenote_free"))
    prov = review.get("provenance") or {}
    disclosures = review.get("disclosures") or {}
    ddex = disclosures.get("spotify_ddex") or {}
    apple = disclosures.get("apple_music_transparency") or {}

    ddex_roles = [k for k in DDEX_ROLES if ddex.get(k)]
    apple_tags = [k for k in APPLE_TAGS if apple.get(k)]
    tool_lines = [
        f"- {t.get('name', '')} ({t.get('asset_role', '')}): "
        f"{t.get('platform_url', '')} | Rights: {t.get('commercial_rights_proof', '')}"
        for t in (prov.get("tools_used") or [])
        if isinstance(t, dict)
    ]
    human_edits = ", ".join(str(x) for x in (prov.get("human_contributions") or [])) or "None listed"
    checklist_lines = [f"- {item}" for item in profile.handoff_checklist]

    return "\n".join(
        [
            f"Release ID: {review.get('release_id', '')}",
            f"Target Distributor: {profile.label}",
            f"AI Involvement: {prov.get('ai_involvement_level', '')}",
            "",
            "== RouteNote Moderation Note (Copy-Paste) ==",
            "AI tools and commercial rights evidence:",
            *(tool_lines or ["- None listed"]),
            f"Human edits: {human_edits}",
            "Confirmations: No voice cloning, no artist impersonation, YouTube Content ID excluded.",
            "",
            "== Spotify DDEX AI Credits ==",
            f"Select roles: {', '.join(ddex_roles) if ddex_roles else 'None'}",
            f"AI Persona Profile: {'Yes' if ddex.get('ai_persona_artist_profile') else 'No'}",
            "",
            "== Apple Music Transparency Tags ==",
            f"Select tags: {', '.join(apple_tags) if apple_tags else 'None'}",
            "",
            f"== {profile.label} Upload Checklist ==",
            *checklist_lines,
        ]
    )


def apply_acestep_provenance(release_dir: Path, review: dict[str, Any]) -> dict[str, Any]:
    """Merge acestep-provenance.json into a v2.0 review.json payload if present."""
    prov_file = Path(release_dir) / "acestep-provenance.json"
    if not prov_file.exists():
        return review

    data = json.loads(prov_file.read_text(encoding="utf-8"))
    lyrics = str(data.get("lyrics") or "")
    has_vocals = bool(lyrics.strip()) and "[inst]" not in lyrics.lower()
    task_id = str(data["task_id"])
    sha_prefix = str(data["mix_wav_sha256"])[:12]

    tool_entry = {
        "name": f"ACE-Step 1.5 ({data['dit_model']})",
        "asset_role": "vocals_and_instrumentation" if has_vocals else "instrumentation",
        "platform_url": data["platform_url"],
        "license_or_plan": data["license"],
        "commercial_rights_proof": (
            f"Local ACE-Step 1.5 run (task {task_id}, mix.wav SHA-256 {sha_prefix}...)"
        ),
        "seed_or_job_id": str(data.get("seed_value") or task_id),
    }

    tools_used = review.setdefault("provenance", {}).setdefault("tools_used", [])
    already_recorded = any(
        isinstance(entry, dict) and task_id in str(entry.get("commercial_rights_proof", ""))
        for entry in tools_used
    )
    if not already_recorded:
        tools_used.append(tool_entry)

    disclosures = review.setdefault("disclosures", {})
    ddex = disclosures.setdefault("spotify_ddex", {})
    apple = disclosures.setdefault("apple_music_transparency", {})
    ddex["instrumentation"] = True
    ddex["composition"] = True
    ddex["vocals"] = has_vocals
    apple["track"] = True
    apple["composition"] = True
    return review
