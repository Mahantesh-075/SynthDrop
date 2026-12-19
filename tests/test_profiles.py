"""Offline tests for multi-distributor release profiles and QA rules."""

import tempfile
import unittest
from pathlib import Path

from PIL import Image

from synthdrop.profiles import get_profile, resolve_profile_id
from synthdrop.qa import check_audio_for_profile, check_cover_for_profile


class ProfileTests(unittest.TestCase):
    def test_symphonic_rejects_png_while_distrokid_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            png = Path(tmp) / "cover.png"
            Image.new("RGB", (3000, 3000), (20, 40, 60)).save(png, format="PNG")

            sym_err, _ = check_cover_for_profile(png, "symphonic")
            dk_err, dk_warn = check_cover_for_profile(png, "distrokid")

            self.assertTrue(any("JPEG" in e for e in sym_err))
            self.assertEqual(dk_err, [])
            self.assertEqual(dk_warn, [])

    def test_distrokid_flags_forbidden_filename_chars(self) -> None:
        errors, _ = check_audio_for_profile("track:v1.wav", "distrokid")
        self.assertTrue(any(":" in e for e in errors))

    def test_unitedmasters_warns_on_flac_without_error(self) -> None:
        errors, warnings = check_audio_for_profile("master.flac", "unitedmasters")
        self.assertEqual(errors, [])
        self.assertTrue(any("16-bit WAV" in w for w in warnings))

    def test_cover_rejects_non_square_and_rgba(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.png"
            Image.new("RGBA", (3000, 2000), (10, 20, 30, 128)).save(bad, format="PNG")
            errors, _ = check_cover_for_profile(bad, "distrokid")
            self.assertTrue(any("square" in e for e in errors))
            self.assertTrue(any("RGB" in e for e in errors))

    def test_aliases_and_unknown_profile(self) -> None:
        self.assertEqual(resolve_profile_id("RouteNote"), "routenote_free")
        self.assertEqual(get_profile("United Masters").id, "unitedmasters")
        with self.assertRaises(ValueError):
            get_profile("unknown_dist")


if __name__ == "__main__":
    unittest.main()
