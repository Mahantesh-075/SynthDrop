# SynthDrop — Publishing & Social Launch Kit

Everything needed to flatten the GitHub repository, ship `v1.0.0`, deploy the free Hugging Face Space checker, and launch across developer and AI music communities.

## 1. Flatten & Push the GitHub Repository (PowerShell)

Because `github.com/Mahantesh-075/SynthDrop` currently has `LICENSE` at root and the project nested inside `SynthDrop/`, flatten the remote repository before pushing the upgraded files:

```powershell
# Clone your existing GitHub repo into a clean folder
git clone https://github.com/Mahantesh-075/SynthDrop.git SynthDrop-repo
cd SynthDrop-repo

# Copy all upgraded files from this folder into SynthDrop-repo root, then:
git rm -r SynthDrop
git add -A
git status
git commit -m "feat: flatten repo, add v2.0 disclosures, ACE-Step client, Gradio UI, MCP server, and multi-distributor profiles"
git tag v1.0.0
git push origin main --tags
```

In GitHub **About**, add topics:
`ai-music`, `music-distribution`, `ace-step`, `routenote`, `ddex`, `ffmpeg`, `audio-mastering`, `python`, `mcp`.

## 2. One-Time PyPI Trusted Publishing Setup

1. On `pypi.org` → **Your projects** → **Publishing** → **Add a new pending publisher**:
   - **PyPI Project Name:** `synthdrop`
   - **Owner:** `Mahantesh-075`
   - **Repository name:** `SynthDrop`
   - **Workflow name:** `publish.yml`
2. Pushing tag `v1.0.0` triggers `.github/workflows/publish.yml` automatically (no API tokens stored in secrets).

## 3. Deploy Free to Hugging Face Spaces

1. Go to `https://huggingface.co/new-space`.
2. Name: `SynthDrop-Checker`, SDK: **Gradio**, Hardware: **CPU basic (free)**.
3. Push directly from your repo root:

```powershell
git remote add hf https://huggingface.co/spaces/<your-hf-username>/SynthDrop-Checker
git push hf main
```

4. Add a **Try Live Web Checker (No Install)** badge to the top of `README.md` with your live Space URL.

## 4. r/LocalLLaMA Post

- **Suggested Flair:** Resources or Showoff
- **Best Timing:** Tuesday–Thursday, 6:30 PM–9:30 PM IST (attach a 20-second terminal GIF natively)

```markdown
Title: I built SynthDrop: an open-source Python CLI + local Web UI + MCP server that connects to ACE-Step 1.5 and preps tracks for 2026 music distributor review

Getting audio out of ACE-Step 1.5 locally is the easy part now. Actually shipping a single to Spotify or Apple Music without hitting moderation rejections is where everything breaks down—loudness/true-peak failures, wrong cover dimensions, missing provenance logs, or mismatched Spotify DDEX and Apple Music Transparency Tags.

I built **SynthDrop** to automate the boring QA and compliance prep locally with zero paid tools or account logins.

### What it does
* **Direct local ACE-Step 1.5 API hook:** Calls `localhost:8001` (`/health` -> `/release_task` -> `/query_result` -> `/v1/audio`), saves lossless `mix.wav`, and logs the exact `dit_model`, `seed_value`, task ID, prompt, and SHA-256 hash into `acestep-provenance.json`.
* **Multi-distributor mastering & QA:** Profiles for RouteNote Free, DistroKid, UnitedMasters, and Symphonic (16-bit FLAC or 24-bit WAV, metadata stripping for Symphonic, filename checks, 3000x3000 RGB cover validation, and FFmpeg loudness metrics).
* **2026 AI disclosure validation (`review.json` v2.0):** Cross-checks Spotify DDEX roles, Apple Music's 4 Transparency Tags, and RouteNote moderation flags.
* **MCP server (`synthdrop-mcp`):** Connect directly from Google Antigravity, Cursor, or Claude.

### Quick try
* **CLI (Python 3.12+ + FFmpeg):** `uvx synthdrop demo releases/demo` or `pip install synthdrop`
* **Local Gradio UI:** `pip install "synthdrop[ui]"` then `synthdrop ui`
* **No-install browser checker (HF Space):** [HF_SPACE_URL]
* **GitHub:** https://github.com/Mahantesh-075/SynthDrop
```

## 5. r/SunoAI Post

- **Suggested Flair:** Tools or Resources

```markdown
Title: I made a free browser tool to check if your AI track passes 2026 distributor specs (loudness, cover art, Spotify DDEX & Apple Music AI tags)

A lot of releases have been getting bounced in moderation this year—not because AI is banned, but because of mismatched disclosures (Spotify DDEX roles vs. Apple Music Transparency Tags), missing commercial rights proof, clipping true peaks, or forgetting to opt out of YouTube Content ID on free distributors like RouteNote.

I built a free, open-source checker called **SynthDrop** so you can sanity-check a single before uploading:

**Try it in your browser (no install, no login):** [HF_SPACE_URL]

### What it checks in ~15 seconds
1. **Audio technical specs:** Sample rate (44.1 kHz+), stereo check, integrated loudness (LUFS), true peak warnings, and distributor filename/format rules.
2. **Cover art specs:** Square dimensions, format rules (e.g., JPEG-only for Symphonic & RouteNote), RGB color mode, and file size limits.
3. **2026 disclosure consistency:** Catches mismatches between Spotify's AI credits and Apple Music's 4 Transparency Tags, warns about store restrictions (Tidal, Qobuz, Bandcamp), and generates a ready-to-paste moderation note.

It does **not** connect to your distributor account or upload anything—it just checks your files and gives you a downloadable `review.json` and copy-paste disclosure note.

Full open-source code: https://github.com/Mahantesh-075/SynthDrop
```

## 6. Awesome ACE-Step Pull Request

- **PR Title:** `Add SynthDrop (local distributor QA & 2026 AI disclosure pipeline)`
- **Entry Line:**

```markdown
- [SynthDrop](https://github.com/Mahantesh-075/SynthDrop) - Python CLI, Gradio UI, and MCP server that generates tracks via the local ACE-Step 1.5 REST API, runs FFmpeg loudness and 3000x3000 artwork QA across 4 distributor profiles, and auto-fills 2026 AI disclosure packs (RouteNote, Spotify DDEX, Apple Music Transparency Tags) with SHA-256 provenance.
```

## 7. 45-Second Reel / YouTube Short Script

- **Format:** 9:16 vertical screen recording, fast cuts every 4–6 seconds.
- **0:00–0:04 | Hook:** Close-up showing `BLOCKED: 3 issues to fix` in red. VO: *"Your AI track isn't getting rejected because it's AI—it's failing three hidden checks before it even reaches Spotify."*
- **0:04–0:13 | Problem:** Highlight true peak clipping, wrong cover specs, and Spotify DDEX vs. Apple Music tag mismatch.
- **0:13–0:24 | Local Generation + Provenance:** Terminal running `synthdrop generate` → `synthdrop build` outputting `master.wav`, `delivery.flac`, and `qc.json`.
- **0:24–0:36 | Browser Checker + Handoff:** Drag fixed audio + cover into Gradio checker → flips to `PASS` → highlight `disclosure-handoff.txt`.
- **0:36–0:45 | CTA:** GitHub repo (`Mahantesh-075/SynthDrop`) + `pip install synthdrop`. VO: *"No subscriptions, no distributor logins, 100% open source."*

## 8. Launch Order

1. **Day 1:** Push flattened repo + `v1.0.0` tag + live Hugging Face Space, record 20-second terminal GIF for `README.md`.
2. **Day 2:** Submit the Awesome ACE-Step PR and share in ACE-Step Discord / GitHub Discussions.
3. **Day 3:** Post on `r/LocalLLaMA` (6:30–9:30 PM IST) and reply to comments for the first 3 hours.
4. **Day 5:** Post on `r/SunoAI` (leading with the browser checker) and publish the 45-second Reel/Short.
