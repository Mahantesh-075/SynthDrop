import hashlib
import json
import tempfile
import zipfile
from datetime import date
from pathlib import Path

from . import media
from .prompts import prompts


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, data):
    with path.open("x", encoding="utf8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def init(root, style, theme, art):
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
            "destination": "RouteNote",
            "stores": ["Spotify"],
            "territories": "",
            "demo": False,
        },
    )
    (root / "evidence").mkdir()
    return root


def build(root, rev):
    src = root / "mix.wav"
    art = root / "art.png"
    destination = revision(root, rev)
    if destination.exists():
        raise ValueError("Use a fresh revision.")
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        out = Path(tmp)
        media.cover(art, out / "cover.jpg")
        qc = media.master(src, out)
        save(out / "qc.json", qc)
        save(
            out / "review.json",
            {
                "files": {
                    n: digest(out / n)
                    for n in ["delivery.flac", "cover.jpg", "qc.json"]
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
            },
        )
        out.rename(destination)
    return qc


def revision(root, rev):
    if not rev.isascii() or not rev.isalnum():
        raise ValueError("Use a short alphanumeric revision.")
    return root / ("build-" + rev)


def validate(root, rev):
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
    if meta["destination"] != "RouteNote":
        raise ValueError(
            "SoundOn and other routes require manual format and eligibility review."
        )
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
    for name in ("delivery.flac", "cover.jpg", "qc.json"):
        if digest(out / name) != form["files"][name]:
            raise ValueError("Changed file. Rebuild and review.")
    if read(out / "qc.json")["pass"] is not True:
        raise ValueError("Review loudness and peak measurements.")
    return meta


def pack(root, rev):
    meta = validate(root, rev)
    out = revision(root, rev)
    target = out / "manual-handoff.zip"
    with zipfile.ZipFile(target, "x") as z:
        for name in ("delivery.flac", "cover.jpg"):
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
