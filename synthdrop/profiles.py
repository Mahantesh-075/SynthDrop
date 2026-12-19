"""Distributor release profiles for multi-platform QA and export."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DistributorProfile:
    id: str
    label: str
    delivery_format: str
    delivery_bit_depth: int
    strip_audio_metadata: bool
    max_audio_mb: float
    forbidden_filename_chars: str
    min_cover_px: int
    recommended_cover_px: int
    allowed_cover_formats: tuple[str, ...]
    max_cover_mb: float
    require_content_id_opt_out: bool
    require_tool_urls: bool
    handoff_checklist: tuple[str, ...]


PROFILES: dict[str, DistributorProfile] = {
    "routenote_free": DistributorProfile(
        id="routenote_free",
        label="RouteNote Free",
        delivery_format="flac",
        delivery_bit_depth=16,
        strip_audio_metadata=False,
        max_audio_mb=500.0,
        forbidden_filename_chars="",
        min_cover_px=3000,
        recommended_cover_px=3000,
        allowed_cover_formats=("JPEG",),
        max_cover_mb=25.0,
        require_content_id_opt_out=True,
        require_tool_urls=True,
        handoff_checklist=(
            "Paste AI tool URLs and commercial rights proof into moderation notes.",
            "Keep YouTube Content ID and Meta Rights Manager unchecked for AI tracks.",
        ),
    ),
    "distrokid": DistributorProfile(
        id="distrokid",
        label="DistroKid",
        delivery_format="wav",
        delivery_bit_depth=24,
        strip_audio_metadata=False,
        max_audio_mb=1024.0,
        forbidden_filename_chars='\\/:*?"\'<>|',
        min_cover_px=1000,
        recommended_cover_px=3000,
        allowed_cover_formats=("JPEG", "PNG"),
        max_cover_mb=200.0,
        require_content_id_opt_out=False,
        require_tool_urls=False,
        handoff_checklist=(
            "Complete DistroKid's AI Credits section during track upload.",
            "Confirm 100% commercial rights and avoid mass-generated duplicate uploads.",
        ),
    ),
    "unitedmasters": DistributorProfile(
        id="unitedmasters",
        label="UnitedMasters",
        delivery_format="wav",
        delivery_bit_depth=24,
        strip_audio_metadata=False,
        max_audio_mb=1024.0,
        forbidden_filename_chars="",
        min_cover_px=3000,
        recommended_cover_px=3000,
        allowed_cover_formats=("JPEG", "PNG"),
        max_cover_mb=50.0,
        require_content_id_opt_out=False,
        require_tool_urls=False,
        handoff_checklist=(
            "Upload 24-bit WAV (FLAC uploads are auto-converted to 16-bit WAV).",
            "Manually tag cover art as AI during submission if AI-generated.",
            "Keep DAW projects/stems on hand; UnitedMasters scans audio automatically.",
        ),
    ),
    "symphonic": DistributorProfile(
        id="symphonic",
        label="Symphonic",
        delivery_format="wav",
        delivery_bit_depth=24,
        strip_audio_metadata=True,
        max_audio_mb=1024.0,
        forbidden_filename_chars="",
        min_cover_px=1000,
        recommended_cover_px=3000,
        allowed_cover_formats=("JPEG",),
        max_cover_mb=50.0,
        require_content_id_opt_out=False,
        require_tool_urls=True,
        handoff_checklist=(
            "Upload JPEG cover only (PNG is rejected by Symphonic).",
            "Ensure audio files have zero embedded metadata (auto-stripped by SynthDrop).",
            "Disclose exact AI tool per asset and keep a screenshot of commercial-use terms.",
        ),
    ),
}

_ALIASES: dict[str, str] = {
    "routenote": "routenote_free",
    "routenote free": "routenote_free",
    "routenote_free": "routenote_free",
    "distrokid": "distrokid",
    "unitedmasters": "unitedmasters",
    "united masters": "unitedmasters",
    "symphonic": "symphonic",
}


def resolve_profile_id(value: str | None) -> str:
    """Resolve a profile id or friendly label to a canonical PROFILES key."""
    if not value:
        return "routenote_free"
    normalized = value.strip().lower()
    if normalized in _ALIASES:
        return _ALIASES[normalized]
    valid = ", ".join(sorted(PROFILES))
    raise ValueError(f"Unknown distributor profile '{value}'. Choose from: {valid}")


def get_profile(profile_id: str = "routenote_free") -> DistributorProfile:
    """Return the DistributorProfile matching profile_id."""
    return PROFILES[resolve_profile_id(profile_id)]
