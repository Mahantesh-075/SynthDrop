"""Lightweight audio and cover art QA checks shared by CLI, Web UI, and MCP."""

from __future__ import annotations

import json
import math
import re
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image

from .profiles import get_profile


def _parse_float(value: Any) -> float | None:
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def check_audio_for_profile(
    audio_path: str | Path,
    profile_id: str = "routenote_free",
) -> tuple[list[str], list[str]]:
    """Validate audio file constraints specific to the target distributor profile."""
    profile = get_profile(profile_id)
    path = Path(audio_path)
    errors: list[str] = []
    warnings: list[str] = []

    if profile.forbidden_filename_chars:
        bad = [c for c in profile.forbidden_filename_chars if c in path.name]
        if bad:
            errors.append(
                f"Filename '{path.name}' contains characters rejected by {profile.label}: {''.join(bad)}"
            )

    if path.exists():
        size_mb = path.stat().st_size / (1024 * 1024)
        if size_mb > profile.max_audio_mb:
            errors.append(
                f"Audio is {size_mb:.1f} MB ({profile.label} max is {profile.max_audio_mb:.0f} MB)."
            )

    if profile.id == "unitedmasters" and path.suffix.lower() == ".flac":
        warnings.append(
            "UnitedMasters converts FLAC uploads to 16-bit WAV; upload 24-bit WAV to preserve quality."
        )

    if profile.strip_audio_metadata:
        warnings.append(
            f"{profile.label} rejects embedded audio metadata; run 'synthdrop build --distributor symphonic' to strip tags."
        )

    return errors, warnings


def check_cover_for_profile(
    image_path: str | Path,
    profile_id: str = "routenote_free",
) -> tuple[list[str], list[str]]:
    """Validate cover art constraints specific to the target distributor profile."""
    profile = get_profile(profile_id)
    path = Path(image_path)
    errors: list[str] = []
    warnings: list[str] = []

    size_mb = path.stat().st_size / (1024 * 1024)
    with Image.open(path) as img:
        w, h = img.size
        fmt = (img.format or "").upper()
        mode = img.mode

    if w != h:
        errors.append(f"Cover art must be square (got {w}x{h}).")
    if w < profile.min_cover_px:
        errors.append(
            f"Cover art is {w}x{h} ({profile.label} minimum is {profile.min_cover_px}x{profile.min_cover_px})."
        )
    elif w < profile.recommended_cover_px:
        warnings.append(
            f"Cover art is {w}x{h} ({profile.label} recommends {profile.recommended_cover_px}x{profile.recommended_cover_px})."
        )
    if fmt not in profile.allowed_cover_formats:
        errors.append(
            f"Cover format is {fmt or 'unknown'} ({profile.label} accepts: {', '.join(profile.allowed_cover_formats)})."
        )
    if mode != "RGB":
        errors.append(f"Color mode is {mode} ({profile.label} requires RGB).")
    if size_mb > profile.max_cover_mb:
        errors.append(
            f"Cover is {size_mb:.2f} MB ({profile.label} max is {profile.max_cover_mb:.0f} MB)."
        )

    return errors, warnings


def inspect_audio(
    audio_path: str | None,
    profile_id: str = "routenote_free",
) -> tuple[list[str], list[str], dict[str, Any]]:
    """Run ffprobe, FFmpeg loudnorm, and profile checks on an audio file."""
    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, Any] = {}

    if not audio_path:
        errors.append("No audio file uploaded.")
        return errors, warnings, metrics

    prof_errors, prof_warnings = check_audio_for_profile(audio_path, profile_id)
    errors.extend(prof_errors)
    warnings.extend(prof_warnings)

    try:
        probe = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "a:0",
                "-show_entries",
                "stream=sample_rate,channels,codec_name,bits_per_sample",
                "-show_entries",
                "format=duration",
                "-of",
                "json",
                str(audio_path),
            ],
            capture_output=True,
            text=True,
            encoding="utf8",
            errors="replace",
            check=True,
            timeout=30,
        )
        info = json.loads(probe.stdout)
        stream = (info.get("streams") or [{}])[0]
        fmt = info.get("format") or {}

        sr = int(stream.get("sample_rate") or 0)
        channels = int(stream.get("channels") or 0)
        duration = _parse_float(fmt.get("duration")) or 0.0
        metrics.update({"sample_rate": sr, "channels": channels, "duration_sec": round(duration, 1)})

        if sr < 44100:
            errors.append(f"Sample rate is {sr} Hz (minimum required: 44100 Hz).")
        if channels != 2:
            errors.append(f"Audio has {channels} channel(s) (distributors expect 2-channel stereo).")
        if duration < 30:
            warnings.append(f"Track duration is {duration:.1f}s (some stores flag tracks under 30s).")

        loud = subprocess.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-nostats",
                "-i",
                str(audio_path),
                "-af",
                "loudnorm=I=-14:TP=-1:LRA=11:print_format=json",
                "-f",
                "null",
                "-",
            ],
            capture_output=True,
            text=True,
            encoding="utf8",
            errors="replace",
            check=False,
            timeout=90,
        )
        match = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", loud.stderr, re.DOTALL)
        if match:
            stats = json.loads(match.group(0))
            lufs = _parse_float(stats.get("input_i"))
            tp = _parse_float(stats.get("input_tp"))
            metrics["integrated_lufs"] = lufs
            metrics["true_peak_dbtp"] = tp

            if tp is not None and tp > -1.0:
                warnings.append(
                    f"True peak is {tp:.2f} dBTP (aim for -1.0 dBTP or lower to prevent clipping)."
                )
            if lufs is not None and (lufs > -8.0 or lufs < -20.0):
                warnings.append(
                    f"Integrated loudness is {lufs:.1f} LUFS (typical streaming range: -14 to -9 LUFS)."
                )
    except FileNotFoundError:
        errors.append("FFmpeg/ffprobe is not installed or missing from PATH.")
    except (subprocess.SubprocessError, json.JSONDecodeError, ValueError) as exc:
        errors.append(f"Audio analysis failed: {exc}")

    return errors, warnings, metrics


def inspect_cover(
    image_path: str | None,
    profile_id: str = "routenote_free",
) -> tuple[list[str], list[str], dict[str, Any]]:
    """Validate cover art dimensions, format, color mode, and file size."""
    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, Any] = {}

    if not image_path:
        errors.append("No cover artwork uploaded.")
        return errors, warnings, metrics

    path = Path(image_path)
    if not path.is_file():
        errors.append(f"Cover file not found: {path}")
        return errors, warnings, metrics

    try:
        size_mb = path.stat().st_size / (1024 * 1024)
        with Image.open(path) as img:
            w, h = img.size
            mode = img.mode
            fmt = (img.format or "").upper()
        metrics.update(
            {"dimensions": f"{w}x{h}", "format": fmt, "color_mode": mode, "size_mb": round(size_mb, 2)}
        )
        prof_errors, prof_warnings = check_cover_for_profile(path, profile_id)
        errors.extend(prof_errors)
        warnings.extend(prof_warnings)
    except OSError as exc:
        errors.append(f"Cover analysis failed: {exc}")

    return errors, warnings, metrics
