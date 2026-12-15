# SynthDrop
**SynthDrop is a Music Generation and Distribution Guide and Custom Skill that connects Free + free Tier Music Distributors and AI Music Genaration Platforms Together**
**Prepare an AI-generated single for distributor review.** Start with a music and artwork brief, clean exported stems, measure a master, check commercial permissions and create a private handoff for RouteNote Free.

Python 3.12 · FFmpeg and ffprobe · Pillow · Optional local ACE-Step 1.5

## What zero upfront means here

The demo needs no paid account or API key. A commercial release with no upfront fee is possible only when the exact audio, art, lyrics, voices, models and other inputs have suitable rights and the distributor accepts the track. Existing hardware, storage and power are assumed. SynthDrop targets that cost constraint and asks you to confirm it. It cannot confer a licence or guarantee acceptance, earnings, copyright or sound quality.

[Evidence and research](docs/RESEARCH.md) · [Release walkthrough](docs/RELEASE.md) · [Creative playbook](docs/PROMPTS.md) · [Agent guides](skills/README.md)

## Run the demo

Install Python 3.12 and a recent [FFmpeg build](https://ffmpeg.org/download.html) with ffprobe on PATH. Extract the ZIP, then open a terminal inside SynthDrop. On Windows PowerShell run the following.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ffmpeg -version
ffprobe -version
.\.venv\Scripts\python.exe -m synthdrop demo releases/demo
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

On Linux or macOS use these commands.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m synthdrop demo releases/demo
python -m unittest discover -s tests -v
```

The demo creates an eight-second test signal and colour chart. Play at low volume. They are technical fixtures, not an AI song or commercial artwork. The pack command rejects the demo. Use a fresh directory for another run.

Open **releases/demo/build-test** and inspect the outputs.

| File | What to check |
|---|---|
| master.wav | Stereo 24-bit PCM at 44.1 kHz for your archive |
| delivery.flac | Stereo 16-bit FLAC at 44.1 kHz for RouteNote review |
| cover.jpg | 3000 × 3000 RGB JPEG under 25 MB |
| qc.json | Source and output integrated loudness, true peak and range |
| review.json | Private review checklist with file hashes and evidence references |

## Start your own single

Use the virtual environment's Python throughout. In PowerShell replace python with .\\.venv\\Scripts\\python.exe if the environment is inactive.

```bash
python -m synthdrop init releases/monsoon --style lofi --theme "Rain on the last Bengaluru bus" --art scene
```

Edit the new prompts.json and release.json. Generate the audio and artwork using authorized tools. Save the final stereo mix as mix.wav and the square flattened sRGB artwork as art.png in releases/monsoon. Read the [walkthrough](docs/RELEASE.md) before building.

```bash
python -m synthdrop build releases/monsoon v1
```

Listen, inspect the artwork and complete build-v1/review.json with genuine evidence before continuing.

```bash
python -m synthdrop check releases/monsoon v1
python -m synthdrop pack releases/monsoon v1
```

The resulting manual-handoff.zip is for the creator. Unpack it, review the metadata and enter it manually in the distributor portal. No account is accessed and no song is published by these commands.

## Push to GitHub

Create an empty repository named SynthDrop and replace YOUR_USERNAME below. Use the extracted folder containing this README. Review the staged file list before committing.

```bash
git init -b main
git add README.md .github .gitignore docs skills requirements.txt synthdrop tests
git status --short
git commit -m "Add SynthDrop music preparation and release checks"
git remote add origin https://github.com/YOUR_USERNAME/SynthDrop.git
git push -u origin main
```

Keep private work in releases/ outside the tracked files. Never commit contracts, credentials, voice consents, prompts containing private material or unreleased masters. GitHub Actions runs the offline tests. Choose a code licence before inviting reuse. Model weights and third-party software are not bundled.

Made By Mahantesh-075 By Python + ChatGPT
