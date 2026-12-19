"""Command-line entry point for SynthDrop."""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import asdict
from pathlib import Path

from . import media, prompts, release
from .acestep_client import AceStepClient, AceStepError, generate_and_record
from .profiles import PROFILES


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="synthdrop",
        description="Prepare AI-generated singles for distributor review with QA, 2026 disclosures, and ACE-Step 1.5 provenance.",
    )
    sub = parser.add_subparsers(dest="action", required=True)
    profile_choices = list(PROFILES.keys())

    for action in ("init", "demo", "generate", "build", "pack", "check"):
        p = sub.add_parser(action)
        p.add_argument("folder", type=Path)
        if action == "init":
            p.add_argument("--style", choices=prompts.STYLES, default="lofi")
            p.add_argument("--theme", required=True)
            p.add_argument("--art", choices=prompts.ART, default="scene")
            p.add_argument("--distributor", choices=profile_choices, default="routenote_free")
        if action in ("build", "check", "pack"):
            p.add_argument("revision")
            p.add_argument("--distributor", choices=profile_choices, default=None)
        if action in ("check", "pack"):
            p.add_argument(
                "--strict-v2",
                action="store_true",
                help="Enforce full v2.0 2026 AI disclosure validation before passing/packing",
            )
        if action == "generate":
            p.add_argument("--api-url", default="http://localhost:8001")
            p.add_argument("--api-key", default=os.environ.get("ACESTEP_API_KEY"))
            p.add_argument("--duration", type=float, default=120.0)
            p.add_argument("--bpm", type=int, default=None)
            p.add_argument("--model", default=None)
            p.add_argument("--seed", type=int, default=None)
            p.add_argument("--resume", dest="resume_task_id", default=None)

    p = sub.add_parser("clean")
    p.add_argument("source")
    p.add_argument("output")
    p.add_argument("--voice", action="store_true")

    p = sub.add_parser("mix")
    p.add_argument("output")
    p.add_argument("stems", nargs="+")

    p = sub.add_parser("profiles", help="List supported distributor release profiles")

    ui = sub.add_parser("ui", help="Launch the local drag-and-drop Gradio release checker")
    ui.add_argument("--host", default="127.0.0.1")
    ui.add_argument("--port", type=int, default=7860)
    ui.add_argument("--share", action="store_true", help="Create a temporary public Gradio link")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    a = parser.parse_args(argv)
    try:
        match a.action:
            case "init":
                result = release.init(a.folder, a.style, a.theme, a.art, a.distributor)
            case "demo":
                result = release.demo(a.folder)
            case "generate":
                spec = release.read(a.folder / "prompts.json")
                if not str(spec.get("lyrics", "")).strip() or "<" in str(spec.get("lyrics", "")):
                    raise ValueError("Replace lyric placeholders first.")
                client = AceStepClient(base_url=a.api_url, api_key=a.api_key)
                prov_path = generate_and_record(
                    release_dir=a.folder,
                    client=client,
                    prompt=spec["prompt"],
                    lyrics=spec.get("lyrics", ""),
                    duration=a.duration,
                    bpm=a.bpm,
                    model=a.model,
                    seed=a.seed,
                    resume_task_id=a.resume_task_id,
                )
                result = {"mix_wav": str(a.folder / "mix.wav"), "provenance_file": str(prov_path)}
            case "clean":
                media.clean(a.source, a.output, a.voice)
                result = a.output
            case "mix":
                media.mix(a.stems, a.output)
                result = a.output
            case "build":
                result = release.build(a.folder, a.revision, distributor=a.distributor)
            case "check":
                release.validate(
                    a.folder, a.revision, distributor=a.distributor, strict_v2=a.strict_v2
                )
                result = "Local checks passed. Distributor review pending."
            case "pack":
                result = release.pack(
                    a.folder, a.revision, distributor=a.distributor, strict_v2=a.strict_v2
                )
            case "profiles":
                result = {pid: asdict(prof) for pid, prof in PROFILES.items()}
            case "ui":
                try:
                    from .web_ui import launch_ui
                except ImportError as exc:
                    raise ValueError(
                        'Gradio is required for the UI. Install with: pip install "synthdrop[ui]"'
                    ) from exc
                launch_ui(host=a.host, port=a.port, share=a.share)
                return 0
    except (AceStepError, ValueError, OSError, KeyError, TypeError, IndexError) as exc:
        raise SystemExit(f"Stopped: {exc}")

    print(json.dumps(result, default=str, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
