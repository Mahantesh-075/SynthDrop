"""Hugging Face Spaces entry point for SynthDrop Release Checker."""

from synthdrop.web_ui import build_ui

demo = build_ui()

if __name__ == "__main__":
    demo.launch()
