# SynthDrop

![CI](https://github.com/Mahantesh-075/SynthDrop/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12%2B-blue)
![FFmpeg](https://img.shields.io/badge/Dependency-FFmpeg-green)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

**Prepare AI-generated singles for music distributor review — with zero upfront software fees.**

SynthDrop is a Python CLI, local Gradio web UI, and stdio MCP server that turns raw AI music exports into distributor-spec masters, validates cover artwork and loudness targets, cross-checks 2026 AI disclosures (**RouteNote Free**, **DistroKid**, **UnitedMasters**, **Symphonic**, **Spotify DDEX**, **Apple Music Transparency Tags**), logs SHA-256 **ACE-Step 1.5** provenance, and bundles a private manual handoff — without ever logging into or automating distributor accounts.

<!-- Replace with a 20-second terminal GIF showing: demo -> build -> check -> pack -->

## Pipeline Overview

```mermaid
flowchart LR
    A["ACE-Step 1.5 API\n(localhost:8001)"] --> B["mix.wav +\nacestep-provenance.json"]
    B --> C["synthdrop build\n(FFmpeg + Pillow)"]
    D["art.png\n(3000x3000 sRGB)"] --> C
    C --> E["master.wav (24-bit)\ndelivery.flac / .wav\ncover.jpg + qc.json\nreview.json (v2.0)"]
    E --> F["synthdrop check / pack\n(or Web UI / MCP Server)"]
    F --> G["manual-handoff.zip +\ndisclosure-handoff.txt"]
```

## What SynthDrop Does

- **Formats audio to distributor spec:** Exports a 24-bit/44.1 kHz archive WAV (`master.wav`) and a profile-matched delivery file — 16-bit FLAC (`delivery.flac`) for RouteNote Free or 24-bit WAV (`delivery.wav`) for DistroKid, UnitedMasters, and Symphonic (auto-stripping embedded metadata for Symphonic).
- **Validates artwork:** Checks and outputs a 3000 × 3000 RGB JPEG under 25 MB (`cover.jpg`), plus profile-specific format, dimension, and file-size rules.
- **Measures loudness:** Two-pass FFmpeg `loudnorm` targeting −14 LUFS / −2.1 dBTP with post-render verification in `qc.json`.
- **Cross-checks 2026 AI disclosures (`review.json` v2.0):** Prevents mismatches between Spotify DDEX AI credits and Apple Music's 4 Transparency Tags, enforces RouteNote's Content ID opt-out, warns about store restrictions (Tidal, Qobuz, Bandcamp), and generates copy-paste `disclosure-handoff.txt`.
- **Logs local ACE-Step 1.5 provenance:** Calls `localhost:8001` with Python stdlib `urllib` (`/health` → `/release_task` → `/query_result` → `/v1/audio`), hashes `mix.wav`, and auto-fills `review.json`.
- **Runs everywhere:** CLI (`synthdrop`), drag-and-drop Gradio checker (`synthdrop ui` / Hugging Face Spaces), and MCP server (`synthdrop-mcp`) for Google Antigravity, Cursor, and Claude.

## Supported Distributor Profiles

| Profile ID | Distributor | Delivery Format | Metadata Stripped | Cover Rules | Content ID Opt-Out |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `routenote_free` | RouteNote Free | 16-bit/44.1 kHz FLAC | No | 3000×3000 RGB JPEG, ≤ 25 MB | Required (error) |
| `distrokid` | DistroKid | 24-bit/44.1 kHz WAV | No | 1000–3000 px RGB JPEG/PNG, ≤ 200 MB | Advisory (warning) |
| `unitedmasters` | UnitedMasters | 24-bit/44.1 kHz WAV | No | 3000×3000 RGB JPEG/PNG, ≤ 50 MB | Advisory (warning) |
| `symphonic` | Symphonic | 24-bit/44.1 kHz WAV | Yes (`-map_metadata -1`) | 1000–3000 px RGB JPEG only, ≤ 50 MB | Advisory (warning) |

## Requirements

- Python 3.12+
- [FFmpeg and ffprobe](https://ffmpeg.org/download.html) available on `PATH`
- Optional: Local [ACE-Step 1.5](https://github.com/ACE-Music/ACE-Step-1.5) for offline music generation

## Quickstart

### One-line install (after PyPI release)

```bash
pip install synthdrop              # Core CLI
pip install "synthdrop[ui]"        # CLI + local Gradio web checker
pip install "synthdrop[mcp]"       # CLI + stdio MCP server
```

Or run directly with [`uvx`](https://docs.astral.sh/uv/) (zero permanent install):

```bash
uvx synthdrop demo releases/demo
uvx --from "synthdrop[ui]" synthdrop ui
```

### From source — Windows (PowerShell)

```powershell
git clone https://github.com/Mahantesh-075/SynthDrop.git
cd SynthDrop

py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,ui,mcp]"

ffmpeg -version
ffprobe -version

.\.venv\Scripts\synthdrop.exe demo releases/demo
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

### From source — Linux / macOS

```bash
git clone https://github.com/Mahantesh-075/SynthDrop.git
cd SynthDrop

python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev,ui,mcp]"

ffmpeg -version
ffprobe -version

synthdrop demo releases/demo
python -m unittest discover -s tests -v
```

The demo generates an 8-second test tone and color chart in `releases/demo/build-test` (play at low volume). `pack` intentionally rejects demo outputs so test fixtures cannot be shipped by mistake.

| Output File | Purpose |
| :--- | :--- |
| `master.wav` | Stereo 24-bit PCM at 44.1 kHz for archiving |
| `delivery.flac` / `delivery.wav` | Distributor-specific upload master (16-bit FLAC or 24-bit WAV) |
| `cover.jpg` | 3000 × 3000 RGB JPEG under 25 MB |
| `qc.json` | Source and output integrated loudness, true peak, and range |
| `review.json` | Private v2.0 compliance checklist with SHA-256 hashes and disclosure fields |
| `disclosure-handoff.txt` | Ready-to-paste RouteNote, Spotify DDEX, Apple Music, and distributor checklist |

## Prepare Your Own Single

1. **Initialize a release folder (choose a target distributor):**

```bash
synthdrop init releases/monsoon --style lofi --theme "Rain on the last Bengaluru bus" --art scene --distributor routenote_free
```

2. **Optional — generate locally via ACE-Step 1.5 REST API:**

```bash
# Terminal 1: start local ACE-Step 1.5 server
uv run acestep-api --port 8001

# Terminal 2: generate mix.wav and write acestep-provenance.json
synthdrop generate releases/monsoon --duration 120
```

Set `ACESTEP_API_KEY` in your environment if your local server requires Bearer auth. Use `--resume <task_id>` if a long generation times out.

3. **Add artwork, build, and measure:**

Save your square sRGB cover as `releases/monsoon/art.png` (at least 3000 × 3000 px), edit `release.json`, and run:

```bash
synthdrop build releases/monsoon v1
```

4. **Verify rights evidence and pack:**

Listen to the master end-to-end, inspect `cover.jpg`, place dated commercial rights proof in `releases/monsoon/evidence/`, and complete `build-v1/review.json` before running:

```bash
synthdrop check releases/monsoon v1
synthdrop pack releases/monsoon v1
```

Unpack `manual-handoff.zip` and upload the assets and `disclosure-handoff.txt` notes manually in your distributor portal.

## Local Web UI & Hugging Face Spaces

Launch the drag-and-drop checker locally at `http://127.0.0.1:7860`:

```bash
synthdrop ui
```

The repo root includes `app.py`, `packages.txt`, and `requirements.txt` so it deploys directly to a free CPU Hugging Face Space (Gradio SDK). See [docs/LAUNCH_KIT.md](docs/LAUNCH_KIT.md) for deployment steps.

## MCP Server (Google Antigravity, Cursor, Claude)

Add `synthdrop` to your MCP configuration to expose `list_distributor_profiles`, `check_audio_and_cover`, `validate_release_disclosures`, `check_acestep_health`, and `generate_acestep_track`:

```json
{
  "mcpServers": {
    "synthdrop": {
      "command": "uvx",
      "args": ["--from", "synthdrop[mcp]", "synthdrop-mcp"]
    }
  }
}
```

For a local editable install, replace `command` with the full path to `.venv/Scripts/synthdrop-mcp.exe` (Windows) or `.venv/bin/synthdrop-mcp` (Linux/macOS) and omit `args`.

- **Google Antigravity:** `~/.gemini/config/mcp_config.json` (global) or `.agents/mcp_config.json` (workspace)
- **Cursor:** `.cursor/mcp.json` (project) or `~/.cursor/mcp.json` (global)
- **Claude Desktop:** `%APPDATA%\Claude\claude_desktop_config.json` (Windows) or `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS)
- **Claude Code:** `claude mcp add synthdrop -- C:\path\to\SynthDrop\.venv\Scripts\synthdrop-mcp.exe`

## Documentation

- [Evidence & Research](docs/RESEARCH.md) — Policy sources and design decisions
- [Release Walkthrough](docs/RELEASE.md) — Step-by-step single preparation guide
- [Creative Playbook](docs/PROMPTS.md) — Music and cover art prompt presets
- [Launch Kit & Publish Guide](docs/LAUNCH_KIT.md) — Hugging Face Space deploy, PyPI release, Reddit posts, Awesome ACE-Step PR, and Reel script
- [Agent Skills](skills/README.md) — Reusable instructions for AI coding agents

## Scope & Zero-Upfront Note

- **Stores modeled:** Automated store shortlist currently covers **Spotify** and **Apple Music** (plus **YouTube Content ID** opt-out checks and non-blocking policy warnings for **Tidal**, **Qobuz**, and **Bandcamp**). Other streaming apps (e.g., Amazon Music, Deezer, SoundCloud, JioSaavn) are not validated.
- **Distributors modeled:** 4 manual-handoff profiles (**RouteNote Free**, **DistroKid**, **UnitedMasters**, **Symphonic**). SynthDrop never logs into, scrapes, or automates distributor portals, and other distributors (e.g., SoundOn, TuneCore, CD Baby, Ditto) are not supported.
- Running the demo requires no paid account or API key. Commercial distribution with no upfront fee depends on using inputs (audio, lyrics, vocals, artwork, models) that carry valid commercial rights and pass distributor moderation. SynthDrop checks technical readiness and organizes your evidence — it does not grant licenses or guarantee acceptance, monetization, or copyright.

Keep all private projects inside `releases/` (git-ignored). Never commit contracts, credentials, voice consents, or unreleased masters. See [PRIVACY.md](PRIVACY.md) and [TERMS.md](TERMS.md).

## Roadmap

- [x] 2026 AI disclosure pack (Spotify DDEX credits + Apple Music Transparency Tags + RouteNote moderation)
- [x] Direct local ACE-Step 1.5 REST API generation with SHA-256 provenance logging
- [x] Local drag-and-drop Gradio web UI + Hugging Face Spaces config
- [x] Multi-distributor profiles (RouteNote Free, DistroKid, UnitedMasters, Symphonic)
- [x] Lightweight Python MCP server (Google Antigravity, Cursor, Claude)
- [x] `pyproject.toml` packaging, unified GitHub Actions CI, and PyPI Trusted Publishing workflow

## License & Third-Party Notices

MIT — see [LICENSE](LICENSE). Model weights and third-party software are not bundled.

- `Pillow` (`MIT-CMU`) — core dependency
- `gradio` (`Apache-2.0`) — optional `ui` extra
- `mcp` (`MIT`) — optional `mcp` extra
- `FFmpeg` / `ffprobe` — external user-installed dependency (check your build's LGPL/GPL license)

Issues & contact: <https://github.com/Mahantesh-075/SynthDrop/issues>
