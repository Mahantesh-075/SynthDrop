"""Non-destructive stereo audio preparation with explicit output measurements."""

import json
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageOps


def run(*args):
    p = subprocess.run(
        list(map(str, args)),
        check=False,
        capture_output=True,
        text=True,
        encoding="utf8",
        errors="replace",
    )
    if p.returncode:
        raise ValueError(p.stderr[-900:])
    return p


def ff(*args):
    return run("ffmpeg", "-nostdin", "-hide_banner", "-n", *args)


def probe(path):
    return json.loads(
        run(
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_streams",
            "-of",
            "json",
            Path(path).resolve(),
        ).stdout
    )["streams"][0]


def clean(src, dst, voice=False):
    src, dst = Path(src).resolve(strict=True), Path(dst).resolve()
    if src.suffix.lower() not in (".wav", ".flac") or dst.suffix.lower() != ".wav":
        raise ValueError("Use a lossless input and new .wav output.")
    filters = "highpass=f=65,afftdn=nr=6:nf=-48" if voice else "highpass=f=20"
    ff("-i", src, "-map", "0:a:0", "-af", filters, "-c:a", "pcm_s24le", dst)


def mix(stems, dst):
    if not 2 <= len(stems) <= 16 or Path(dst).suffix.lower() != ".wav":
        raise ValueError("Provide 2–16 aligned stems and a WAV target.")
    args = []
    for item in stems:
        path = Path(item).resolve(strict=True)
        if path.suffix.lower() not in (".wav", ".flac"):
            raise ValueError("Use WAV or FLAC stems.")
        args.extend(["-i", path])
    ff(
        *args,
        "-filter_complex",
        f"amix=inputs={len(stems)}:duration=longest:normalize=0,volume={1 / len(stems)}",
        "-ac",
        "2",
        "-c:a",
        "pcm_s24le",
        Path(dst).resolve(),
    )


BASE = "loudnorm=I=-14:LRA=11:TP=-2.1"


def measure(path):
    log = ff(
        "-i",
        path,
        "-map",
        "0:a:0",
        "-af",
        BASE + ":print_format=json",
        "-f",
        "null",
        "-",
    ).stderr
    stats = json.loads(log[log.rindex("{") : log.rindex("}") + 1])
    keys = ["input_i", "input_tp", "input_lra", "input_thresh", "target_offset"]
    vals = {k: float(stats[k]) for k in keys}
    if not all(map(math.isfinite, vals.values())):
        raise ValueError("No measurable programme. Check silence and duration.")
    return vals


def master(src, out, profile=None):
    if probe(src)["channels"] != 2:
        raise ValueError("Supply a stereo WAV mix.")
    m = measure(src)
    filt = (
        BASE
        + ":measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}:linear=true:print_format=json".format(
            **m
        )
    )
    wav = out / "master.wav"
    ff(
        "-i",
        src,
        "-map",
        "0:a:0",
        "-map_metadata",
        "-1",
        "-af",
        filt,
        "-ar",
        "44100",
        "-c:a",
        "pcm_s24le",
        wav,
    )
    delivery_format = profile.delivery_format if profile else "flac"
    delivery_bit_depth = profile.delivery_bit_depth if profile else 16
    strip_metadata = profile.strip_audio_metadata if profile else False

    if delivery_format == "flac":
        delivery = out / "delivery.flac"
        ff_args = ["-i", wav]
        if strip_metadata:
            ff_args.extend(["-map_metadata", "-1"])
        ff_args.extend(
            [
                "-af",
                "aresample=osf=s16:dither_method=triangular",
                "-c:a",
                "flac",
                "-sample_fmt",
                "s16",
                delivery,
            ]
        )
        ff(*ff_args)
        fmt = probe(delivery)
        if (
            fmt["codec_name"],
            fmt["sample_rate"],
            fmt["channels"],
            fmt["bits_per_raw_sample"],
        ) != ("flac", "44100", 2, "16"):
            raise ValueError("Delivery format mismatch.")
        delivery_key = "flac"
    else:
        delivery = out / "delivery.wav"
        codec = "pcm_s24le" if delivery_bit_depth == 24 else "pcm_s16le"
        ff_args = ["-i", wav]
        if strip_metadata:
            ff_args.extend(["-map_metadata", "-1"])
        ff_args.extend(["-c:a", codec, "-ar", "44100", delivery])
        ff(*ff_args)
        fmt = probe(delivery)
        if (
            fmt["codec_name"],
            fmt["sample_rate"],
            fmt["channels"],
            fmt["bits_per_sample"],
        ) != (codec, "44100", 2, delivery_bit_depth):
            raise ValueError("Delivery format mismatch.")
        delivery_key = "delivery"

    readings = {"source": m, "wav": measure(wav), delivery_key: measure(delivery)}
    readings["delivery_file"] = delivery.name
    readings["pass"] = all(
        abs(readings[k]["input_i"] + 14) <= 0.5 and readings[k]["input_tp"] <= -1.0
        for k in ("wav", delivery_key)
    )
    return readings


def cover(src, dst):
    with Image.open(src) as image:
        if image.width != image.height or image.width < 3000:
            raise ValueError(
                "Provide a square image of at least 3000 px per side. No enlargement."
            )
        if image.mode != "RGB" or getattr(image, "n_frames", 1) != 1:
            raise ValueError("Use a single flattened RGB image.")
        result = ImageOps.exif_transpose(image).resize(
            (3000, 3000), Image.Resampling.LANCZOS
        )
        result.info.clear()
        with dst.open("xb") as f:
            result.save(f, format="JPEG", quality=95, subsampling=0)
    if dst.stat().st_size >= 25000000:
        raise ValueError("JPEG must be under 25 MB.")
