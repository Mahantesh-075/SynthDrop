# Single release walkthrough

## 1. Confirm feasibility before generating

Pick an audio model and an art tool. Save the exact plan, model revision, date, terms URL and a dated copy of the terms or specific grant. Confirm that commercial streaming distribution of this output is permitted without an upfront charge. Check model weights, third-party inputs, samples, typography, voice permissions and any attribution requirements separately. If a free tier only permits personal listening, keep it for experimentation. Mastering cannot change its licence.

For a local experiment, follow [ACE-Step 1.5](https://github.com/ACE-Music/ACE-Step-1.5) in a separate environment. Check the particular checkpoint and components first. Hardware requirements vary. The optional command below sends the edited prompt and lyric fields to a trusted local server on 127.0.0.1 port 8001 via /release_task. Use it only after starting the compatible service on your own machine. No cloud fallback or model installation is included.

```bash
python -m synthdrop generate releases/monsoon
```

Keep the returned task ID. Retrieve the finished WAV using the local service's documented /query_result workflow or use its UI to generate and export instead. The connector submits a job only. Use the cover prompt with a separately licensed generator and export a single flattened sRGB PNG at least 3000 pixels square. A requested size in a prompt cannot guarantee actual resolution. Avoid enlarging a low-resolution source.

## 2. Clean only when necessary

If the stereo mix sounds good, use it directly. Otherwise use stems from the generator or separate authorized material with [Ultimate Vocal Remover](https://github.com/Anjok07/ultimatevocalremovergui). Verify the model licence and listen for separation damage. Use trusted local WAV or FLAC sources.

```bash
python -m synthdrop clean releases/monsoon/vocal.wav releases/monsoon/clean.wav --voice
python -m synthdrop mix releases/monsoon/mix.wav releases/monsoon/clean.wav releases/monsoon/backing.wav
```

Voice mode applies a 65 Hz high-pass and mild FFT noise reduction. The default is a 20 Hz high-pass alone. Neither removes every metallic artifact. Compare against the original at matched loudness. Regenerate a damaged phrase if needed. Mix accepts 2–16 pre-balanced stems starting at the same time, keeps the longest duration and applies fixed equal attenuation. Check channel balance and phase in your editor.

## 3. Complete release.json before building

| Fields | Entry |
|---|---|
| title, artist, genre, language | Actual display values. Use Instrumental where appropriate |
| credits | Accurate contributor names and roles according to the portal. Never invent human credits |
| explicit | JSON true or false after listening and lyric review |
| generator, model_and_plan, generated_on, art_tool | Real tool names, versions and plan, and YYYY-MM-DD creation date |
| ai | Use AI, human, assisted or N/A per contribution. Update lyrics and vocals for vocal releases. Describe human mixing honestly |
| destination, stores, territories | RouteNote, a list selected from Spotify and Apple Music, and verified territory scope |
| demo | Leave the generated value unchanged |

Use a fresh revision whenever the assets or metadata change. The build command aims for −14 integrated LUFS with a −2.1 dBTP processing ceiling using two-pass loudnorm. FFmpeg can fall back to dynamic processing. SynthDrop remeasures the actual WAV and dithered FLAC and accepts ±0.5 LU around target with true peak at or below −1 dBTP. These are project settings. A failed check requires listening and a new mix or revision. The qc.json input_i and input_tp fields describe each measured file in LUFS and dBTP respectively.

## 4. Review and package

Listen on headphones and a phone. Check the first transient, sibilance, distortion, bass, stereo image, abrupt cuts, lyrical errors and last reverb tail. Inspect the JPEG at full size and thumbnail scale. Confirm that the art matches the release and that any title or artist text matches the metadata.

Place evidence inside the release's evidence directory. In build-v1/review.json enter relative filenames for audio_proof, art_proof and store_proof, for example audio-terms.pdf. Use the date you rechecked the terms in review_date. The tool requires today's local date. Set each boolean to true only after actually verifying it. Leave hashes untouched. Run check and pack as described in the README.

The checks confirm file presence, selected declarations and hashes. They cannot interpret contracts or prevent someone editing the review file. Keep the whole revision privately. The handoff excludes proof files, master WAV, raw prompts and review records. Metadata and disclosure are still private until reviewed.

## 5. Distributor handoff

1. Sign in at [RouteNote](https://www.routenote.com/) and confirm current Free terms, territories and AI restrictions. Create a single. Check the correct artist identity and existing profile mappings.
2. Upload delivery.flac and cover.jpg separately. Enter the verified metadata, languages, credits, explicit status, release date and any identifiers required by the portal. Never invent an ISRC or UPC. Use an existing identifier only where appropriate.
3. Use disclosure.txt to answer the actual AI questions accurately. If the interface is unclear, ask moderation how to submit the details. Supply evidence through approved private channels when requested.
4. Confirm eligible stores. The software deliberately limits its shortlist to Spotify and Apple Music. This does not establish eligibility. Review any claims and splits, then submit manually only if every declaration is true.
5. Save the submission ID, track identifier and moderation messages. After acceptance check the artist mapping, audio, art and credits. Correct errors through the distributor.

SoundOn is a separate manual inquiry. Obtain written confirmation for the account region, fully generated tracks, eligible stores, costs, terms and required formats before preparing that route. The RouteNote bundle is not an automatic SoundOn submission.
