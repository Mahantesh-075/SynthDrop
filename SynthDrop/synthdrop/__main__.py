import argparse
import json
from pathlib import Path

from . import media, prompts, release


def main():
    parser = argparse.ArgumentParser(prog="python -m synthdrop")
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("init", "demo", "generate", "build", "pack", "check"):
        p = sub.add_parser(action)
        p.add_argument("folder", type=Path)
        if action == "init":
            p.add_argument("--style", choices=prompts.STYLES, default="lofi")
            p.add_argument("--theme", required=True)
            p.add_argument("--art", choices=prompts.ART, default="scene")
        if action in ("build", "check", "pack"):
            p.add_argument("revision")
    p = sub.add_parser("clean")
    p.add_argument("source")
    p.add_argument("output")
    p.add_argument("--voice", action="store_true")
    p = sub.add_parser("mix")
    p.add_argument("output")
    p.add_argument("stems", nargs="+")
    a = parser.parse_args()
    match a.action:
        case "init":
            result = release.init(a.folder, a.style, a.theme, a.art)
        case "demo":
            result = release.demo(a.folder)
        case "generate":
            result = {
                "local_task_id": prompts.submit(release.read(a.folder / "prompts.json"))
            }
        case "clean":
            media.clean(a.source, a.output, a.voice)
            result = a.output
        case "mix":
            media.mix(a.stems, a.output)
            result = a.output
        case "build":
            result = release.build(a.folder, a.revision)
        case "check":
            release.validate(a.folder, a.revision)
            result = "Local checks passed. Distributor review pending."
        case "pack":
            result = release.pack(a.folder, a.revision)
    print(json.dumps(result, default=str, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, IndexError) as e:
        raise SystemExit(f"Stopped: {e}")
