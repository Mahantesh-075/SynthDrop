"""Offline tests for the Gradio release checker UI and Spaces app.py entry point."""

import importlib
import json
import os
import tempfile
import time
import unittest
from pathlib import Path

from synthdrop.web_ui import _cleanup_stale_ui_dirs, build_ui, run_release_check


class WebUITests(unittest.TestCase):
    def test_app_module_exposes_demo_blocks(self) -> None:
        app = importlib.import_module("app")
        self.assertIsNotNone(app.demo)
        self.assertGreater(len(build_ui().blocks), 0)

    def test_terms_checkbox_required(self) -> None:
        report, handoff, rev_file, ho_file = run_release_check(
            "routenote_free",
            None,
            None,
            "rel-1",
            "ai_assisted",
            "ACE-Step 1.5",
            "https://github.com/ACE-Music/ACE-Step-1.5",
            "Apache-2.0",
            "Mastering",
            ["instrumentation"],
            False,
            ["track"],
            [],
            [],
            accept_terms=False,
        )
        self.assertIn("Terms of Service", report)
        self.assertEqual(handoff, "")
        self.assertEqual(rev_file, "")
        self.assertEqual(ho_file, "")

    def test_invalid_distributor_blocked_cleanly(self) -> None:
        report, handoff, rev_file, ho_file = run_release_check(
            "unknown_distributor",
            None,
            None,
            "rel-1",
            "ai_assisted",
            "ACE-Step 1.5",
            "https://github.com/ACE-Music/ACE-Step-1.5",
            "Apache-2.0",
            "Mastering",
            ["instrumentation"],
            False,
            ["track"],
            [],
            [],
            accept_terms=True,
        )
        self.assertIn("BLOCKED:", report)
        self.assertEqual(handoff, "")
        self.assertEqual(rev_file, "")
        self.assertEqual(ho_file, "")

    def test_valid_missing_media_generates_downloadable_artifacts(self) -> None:
        report, handoff, rev_path, ho_path = run_release_check(
            "symphonic",
            None,
            None,
            "sym-v1",
            "ai_assisted",
            "ACE-Step 1.5",
            "https://github.com/ACE-Music/ACE-Step-1.5",
            "Apache-2.0",
            "Arrangement",
            ["instrumentation", "composition"],
            False,
            ["track", "composition"],
            [
                "tools_disclosed",
                "rights_verified",
                "no_voice_cloning",
                "no_impersonation",
                "exclude_content_id",
            ],
            ["audio_checked", "cover_checked"],
            accept_terms=True,
        )
        self.assertIn("BLOCKED:", report)  # Audio and cover were not supplied.
        self.assertIn("Symphonic Upload Checklist", handoff)
        review = json.loads(Path(rev_path).read_text(encoding="utf-8"))
        self.assertEqual(review["distributor_profile"], "symphonic")
        self.assertTrue(review["review_signoff"]["terms_accepted_at_utc"])
        self.assertEqual(
            Path(ho_path).read_text(encoding="utf-8"),
            handoff,
        )

    def test_cleanup_stale_ui_dirs_keeps_fresh(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            stale = base / "synthdrop-ui-old"
            fresh = base / "synthdrop-ui-new"
            stale.mkdir()
            fresh.mkdir()
            old_ts = time.time() - 7200
            os.utime(stale, (old_ts, old_ts))

            _cleanup_stale_ui_dirs(base_dir=base, max_age_seconds=3600)

            self.assertFalse(stale.exists())
            self.assertTrue(fresh.exists())


if __name__ == "__main__":
    unittest.main()
