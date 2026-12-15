# Source review and product decisions

Research snapshot · 16 December 2026. Recheck provider terms on both the creation date and the release date. Links are reference material, not partner endorsements.

## Reading the supplied documents

| Document | Useful contribution | Change in SynthDrop |
|---|---|---|
| ai_music_publishing_guide.pdf | Compares distributors, creation platforms and cover tools. Introduces the commercial-use question | Separate access to a free generator from permission to monetize an output |
| ai_music_publishing_guide-v2.pdf | Adds stem separation, cleanup and mastering to the original workflow | Make cleanup optional. Measure the rendered files. Retain a WAV master and export a separate FLAC for RouteNote |
| ai_music_cover_art_prompt_templates.pdf | Separates style from lyric structure, gives three vocal and three instrumental directions and three artwork layouts | Provide six adapted music presets, three visual directions and a physical image check |

The first two guides overlap. Their matching tables are not independent confirmation of distributor policy. Neither their quoted model versions nor promotional allowances, processing times and royalty tables are encoded as permanent rules. The PDFs are omitted from the public repository.

## What the primary sources support

| Decision | Evidence and implications |
|---|---|
| Choose a conditional no-upfront route | [RouteNote Free pricing](https://support.routenote.com/kb-article/how-much-does-routenote-cost/) says no upfront or annual fees with 85% of the net revenue RouteNote receives going to the artist. There is a revenue share |
| Limit the store shortlist | [RouteNote AI policy](https://support.routenote.com/kb-article/can-i-upload-ai-releases/) accepts some AI material, can request creation sources and excludes content recognition services, Amazon and its Korean partner stores. Avoid imitating real artists. Additional review is possible |
| Keep SoundOn unverified | [SoundOn](https://www.soundon.global/) promotional examples do not establish universal permission for fully generated music. No definitive current India-specific acceptance and fee terms were verified. Get a written answer first |
| Check generation-time rights | [Suno support](https://help.suno.com/en/articles/2425729) says upgrading normally does not grant earlier free songs commercial use. The project conservatively blocks recognized free/basic Suno entries. Other tools still require evidence |
| Distinguish playback and delivery | [Spotify loudness guidance](https://support.spotify.com/us/artists/article/loudness-normalization/) describes −14 LUFS normal playback and peak guidance. This is a useful reference for the mix, not an eligibility test |
| Deliver by provider spec | [Audio requirements](https://support.routenote.com/kb-article/what-are-the-audio-file-requirements/) and [artwork requirements](https://support.routenote.com/kb-article/what-are-the-album-artwork-requirements/) inform the stereo 44.1 kHz 16-bit FLAC and 3000-square RGB JPEG below 25 MB |
| Record AI contributions separately | [Spotify AI protections and disclosures](https://newsroom.spotify.com/2025-09-25/spotify-strengthens-ai-protections/) discusses disclosure via a label or distributor. Capture contributions by role. Do not assume every portal has one mandatory checkbox |
| Support local generation | [ACE-Step API on GitHub](https://github.com/ACE-Music/ACE-Step-1.5/blob/main/docs/en/API.md) documents the job endpoint. Review each checkpoint, component and output grant before use. Code licensing alone does not establish clearance |
| Support local audio work | [Ultimate Vocal Remover](https://github.com/Anjok07/ultimatevocalremovergui) is an optional external separator. [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html#loudnorm) implement local cleaning, mixing and normalization |

## Boundaries and next work

FreshTunes, Dream Records, Grootin and direct SoundCloud hosting appeared in the supplied material. They remain outside the automated shortlist pending separate checks of current AI policies, fees, regional eligibility and distribution scope. No Spotify login, bulk upload, copyrighted reference recordings, voice cloning, fabricated credits or automated streaming are part of SynthDrop.

The real-world acceptance test is one authorized original single reviewed by a distributor. Start with the private evidence trail. Then verify store availability and the actual delivered audio. Future work can add job retrieval for a pinned ACE-Step release and new provider profiles after validating their current rules.
