# Privacy Policy

*Last updated: 2026-12-19*

SynthDrop is a free, open-source project released under the [MIT License](LICENSE). There are **no user accounts, no sign-ups, no email lists, no advertising trackers, and no payments**.

## Local CLI & MCP Server

When you run `synthdrop` or `synthdrop-mcp` on your own computer:
- All audio files, cover images, prompts, rights evidence, and generated JSON/ZIP files stay strictly on your local disk.
- SynthDrop does not send your files or metadata to any remote server.
- If you run `synthdrop generate`, requests go only to the ACE-Step 1.5 URL you configure (default: `http://localhost:8001`).

## Local Web UI (`synthdrop ui`) & Hosted Gradio Demo

When using the Gradio web checker (`synthdrop/web_ui.py` / `app.py`):
- **Data minimization:** Only the audio file, cover image, and disclosure fields you submit are processed.
- **No AI training or selling:** SynthDrop does not train AI models on uploaded files or sell user data.
- **Temporary retention:** Generated `review.json` and `disclosure-handoff.txt` files are written to temporary folders (`synthdrop-ui-*`) and older folders are automatically purged after **1 hour** on subsequent runs.
- **Analytics disabled:** SynthDrop sets `GRADIO_ANALYTICS_ENABLED=False` and `analytics_enabled=False` on `gr.Blocks`.
- **Hosted environments:** If you use a publicly hosted copy (such as a Hugging Face Space), the hosting platform manages transport security, temporary upload storage, and platform-level logs or cookies under its own privacy policy. **Do not upload confidential contracts, unreleased masters, or sensitive personal data to a public hosted demo** — use the local CLI or `synthdrop ui` instead.

## Access, Deletion & Contact

- SynthDrop does not maintain a central user database or accounts, so there is no stored profile to request or delete.
- On your local machine, delete your `releases/` folder (and any `synthdrop-ui-*` temp folder in your OS temp directory) to remove all local data.
- Privacy questions or issues: open an issue at <https://github.com/Mahantesh-075/SynthDrop/issues>.
