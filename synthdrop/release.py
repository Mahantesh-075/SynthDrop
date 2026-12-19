import hashlib
import json
import tempfile
import zipfile
from datetime import date
from pathlib import Path

from . import media
from .disclosure import (
    apply_acestep_provenance,
    build_review_v2_template,
    render_handoff_notes,
    validate_review_v2,
)
from .profiles import get_profile, resolve_profile_id
from .prompts import prompts


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, data):
    with path.open("x", encoding="utf8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def init(root, style, theme, art, distributor="routenote_free"):
    profile = get_profile(distributor)
    destination = "RouteNote" if profile.id == "routenote_free" else profile.label
    root.mkdir(parents=True, exist_ok=False)
    save(root / "prompts.json", prompts(style, theme, art))
    save(
        root / "release.json",
        {
            "title": "",
            "artist": "",
            "genre": "",
            "language": "",
            "credits": "",
            "explicit": None,
            "generator": "",
            "model_and_plan": "",
            "generated_on": "",
            "art_tool": "",
            "ai": {
                "composition": "AI",
                "production": "AI",
                "lyrics": "N/A",
                "vocals": "N/A",
                "artwork": "AI",
            },
            "destination": destination,
            "distributor_profile": profile.id,
            "stores": ["Spotify"],
            "territories": "",
            "demo": False,
        },
    )
    (root / "evidence").mkdir()
    return root


def _profile_from_meta(meta, distributor=None):
    if distributor:
        return get_profile(distributor)
    raw = meta.get("distributor_profile") or meta.get("destination") or "routenote_free"
    return get_profile(raw)


def _delivery_name(form, profile):
    name = form.get("delivery_file")
    if name:
        return name
    return "delivery.flac" if profile.delivery_format == "flac" else "delivery.wav"


def _sync_meta_ai_to_v2(meta, v2):
    """Pre-fill v2.0 disclosure flags from release.json['ai'] and generator metadata."""
    ai_map = meta.get("ai") or {}
    active = {k: v for k, v in ai_map.items() if v in ("AI", "assisted", "human")}
    used_ai = {k for k, v in active.items() if v in ("AI", "assisted")}

    if not used_ai:
        v2["provenance"]["ai_involvement_level"] = "human_only"
    elif active and all(v == "AI" for v in active.values()):
        v2["provenance"]["ai_involvement_level"] = "fully_ai"
    else:
        v2["provenance"]["ai_involvement_level"] = "ai_assisted"

    ddex = v2["disclosures"]["spotify_ddex"]
    apple = v2["disclosures"]["apple_music_transparency"]
    if "composition" in used_ai:
        ddex["composition"] = True
        apple["composition"] = True
    if "production" in used_ai:
        ddex["instrumentation"] = True
        apple["track"] = True
    if "lyrics" in used_ai:
        ddex["lyrics"] = True
        apple["composition"] = True
    if "vocals" in used_ai:
        ddex["vocals"] = True
        apple["track"] = True
    if "artwork" in used_ai:
        apple["artwork"] = True

    generator = str(meta.get("generator") or "").strip()
    if generator and not v2["provenance"]["tools_used"]:
        v2["provenance"]["tools_used"].append(
            {
                "name": generator,
                "asset_role": "audio",
                "platform_url": "",
                "license_or_plan": str(meta.get("model_and_plan") or "").strip(),
                "commercial_rights_proof": "",
                "seed_or_job_id": "",
            }
        )


def build(root, rev, distributor=None):
    src = root / "mix.wav"
    art = root / "art.png"
    meta = read(root / "release.json")
    profile = _profile_from_meta(meta, distributor)
    destination = revision(root, rev)
    if destination.exists():
        raise ValueError("Use a fresh revision.")
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        out = Path(tmp)
        media.cover(art, out / "cover.jpg")
        qc = media.master(src, out, profile=profile)
        delivery_name = qc.get(
            "delivery_file",
            "delivery.flac" if profile.delivery_format == "flac" else "delivery.wav",
        )
        save(out / "qc.json", qc)
        v2 = build_review_v2_template(
            release_id=f"{root.name}-{rev}",
            distributor_profile=profile.id,
            is_demo=bool(meta.get("demo", False)),
            artifacts={
                "master_wav_sha256": digest(out / "master.wav"),
                "delivery_sha256": digest(out / delivery_name),
                "cover_jpg_sha256": digest(out / "cover.jpg"),
            },
        )
        _sync_meta_ai_to_v2(meta, v2)
        apply_acestep_provenance(root, v2)
        review_data = {
            **v2,
            "delivery_file": delivery_name,
            "files": {
                n: digest(out / n) for n in [delivery_name, "cover.jpg", "qc.json"]
            },
            "metadata_sha256": digest(root / "release.json"),
            "audio_commercial": False,
            "art_commercial": False,
            "lyrics_samples_voices_cleared": False,
            "credits_and_ai_checked": False,
            "listened_and_viewed": False,
            "store_terms_checked": False,
            "zero_upfront_confirmed": False,
            "audio_proof": "",
            "art_proof": "",
            "store_proof": "",
            "review_date": "",
        }
        save(out / "review.json", review_data)
        out.rename(destination)
    return qc


def revision(root, rev):
    if not rev.isascii() or not rev.isalnum():
        raise ValueError("Use a short alphanumeric revision.")
    return root / ("build-" + rev)


def validate(root, rev, distributor=None, strict_v2=False):
    out = revision(root, rev)
    meta = read(root / "release.json")
    form = read(out / "review.json")
    if meta.get("demo") is not False:
        raise ValueError("Demo cannot be submitted.")
    for key in (
        "title",
        "artist",
        "genre",
        "language",
        "credits",
        "generator",
        "model_and_plan",
        "art_tool",
        "territories",
    ):
        if not isinstance(meta.get(key), str) or not meta[key].strip():
            raise ValueError("Complete " + key)
    if (
        date.fromisoformat(meta["generated_on"]) > date.today()
        or type(meta["explicit"]) != bool
    ):
        raise ValueError("Check generation date and explicit flag.")
    if meta["generator"].strip().lower().startswith("suno") and any(
        x in meta["model_and_plan"].lower() for x in ("free", "basic")
    ):
        raise ValueError("Suno free/basic is outside this commercial workflow.")
    for key in ("composition", "production", "lyrics", "vocals", "artwork"):
        if meta["ai"][key] not in ("AI", "assisted", "human", "N/A"):
            raise ValueError("Check AI contribution fields.")
    try:
        resolve_profile_id(meta["destination"])
        profile_id = resolve_profile_id(
            distributor or meta.get("distributor_profile") or meta["destination"]
        )
    except ValueError:
        raise ValueError(
            "SoundOn and other routes require manual format and eligibility review."
        )
    profile = get_profile(profile_id)
    if (
        not isinstance(meta["stores"], list)
        or not meta["stores"]
        or any(s not in ["Spotify", "Apple Music"] for s in meta["stores"])
    ):
        raise ValueError("Supported review shortlist is Spotify and Apple Music.")
    for key in (
        "audio_commercial",
        "art_commercial",
        "lyrics_samples_voices_cleared",
        "credits_and_ai_checked",
        "listened_and_viewed",
        "store_terms_checked",
        "zero_upfront_confirmed",
    ):
        if form.get(key) is not True:
            raise ValueError("Review " + key)
    if date.fromisoformat(form["review_date"]) != date.today():
        raise ValueError("Review terms today before packing.")
    for key in ("audio_proof", "art_proof", "store_proof"):
        path = (root / "evidence" / form[key]).resolve()
        if (
            not path.is_relative_to((root / "evidence").resolve())
            or not path.is_file()
            or path.stat().st_size == 0
        ):
            raise ValueError("Provide local evidence for " + key)
    if digest(root / "release.json") != form["metadata_sha256"]:
        raise ValueError("Metadata changed. Rebuild.")
    delivery_name = _delivery_name(form, profile)
    for name in (delivery_name, "cover.jpg", "qc.json"):
        if digest(out / name) != form["files"][name]:
            raise ValueError("Changed file. Rebuild and review.")
    if read(out / "qc.json")["pass"] is not True:
        raise ValueError("Review loudness and peak measurements.")
    if strict_v2:
        v2_errors, _ = validate_review_v2({**form, "distributor_profile": profile.id})
        if v2_errors:
            raise ValueError("v2.0 disclosure check failed: " + "; ".join(v2_errors))
    return meta


def pack(root, rev, distributor=None, strict_v2=False):
    meta = validate(root, rev, distributor=distributor, strict_v2=strict_v2)
    out = revision(root, rev)
    form = read(out / "review.json")
    profile = _profile_from_meta(meta, distributor)
    delivery_name = _delivery_name(form, profile)
    target = out / "manual-handoff.zip"
    with zipfile.ZipFile(target, "x") as z:
        for name in (delivery_name, "cover.jpg"):
            z.write(out / name, name)
        public = {
            k: meta[k]
            for k in (
                "title",
                "artist",
                "genre",
                "language",
                "explicit",
                "credits",
                "ai",
                "generator",
                "model_and_plan",
                "art_tool",
                "destination",
                "stores",
                "territories",
            )
        }
        public["distributor_profile"] = profile.id
        z.writestr("metadata.json", json.dumps(public, indent=2, ensure_ascii=False))
        z.writestr(
            "disclosure.txt",
            "AI contributions for distributor review\n"
            + "\n".join(f"{k}: {v}" for k, v in meta["ai"].items())
            + "\nAudio tool: "
            + meta["generator"]
            + "\nArtwork tool: "
            + meta["art_tool"],
        )
        z.writestr(
            "disclosure-handoff.txt",
            render_handoff_notes({**form, "distributor_profile": profile.id}),
        )
    return str(target)


def demo(root):
    init(root, "lofi", "Rain on a night bus", "scene")
    p = root / "release.json"
    p.write_text(json.dumps({**read(p), "demo": True}, indent=2))
    media.ff(
        "-f",
        "lavfi",
        "-i",
        "aevalsrc=0.08*sin(2*PI*220*t)+0.04*sin(2*PI*330*t):s=44100:d=8",
        "-ac",
        "2",
        root / "mix.wav",
    )
    media.ff(
        "-f",
        "lavfi",
        "-i",
        "testsrc=size=3000x3000:rate=1",
        "-frames:v",
        "1",
        root / "art.png",
    )
    return build(root, "test")
