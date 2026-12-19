"""Offline end-to-end integration tests for release.py (no FFmpeg required)."""

import json
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path
from unittest.mock import patch

from synthdrop import __main__ as cli
from synthdrop import disclosure, release


class ReleaseIntegrationTests(unittest.TestCase):
    def _make_release(self, tmp: str, distributor: str = "routenote_free") -> tuple[Path, Path]:
        root = Path(tmp) / "monsoon"
        release.init(root, "lofi", "Rain on a night bus", "scene", distributor=distributor)
        meta = release.read(root / "release.json")
        meta.update(
            title="Monsoon",
            artist="Test Artist",
            genre="lofi",
            language="Instrumental",
            credits="Test Artist",
            explicit=False,
            generator="ACE-Step 1.5",
            model_and_plan="Apache-2.0 local",
            generated_on="2026-12-01",
            art_tool="Manual design",
            territories="IN",
            demo=False,
        )
        (root / "release.json").write_text(json.dumps(meta), encoding="utf-8")

        out = root / "build-v1"
        out.mkdir()
        delivery_name = "delivery.flac" if distributor == "routenote_free" else "delivery.wav"
        (out / "master.wav").write_bytes(b"master")
        (out / delivery_name).write_bytes(b"delivery")
        (out / "cover.jpg").write_bytes(b"cover")
        release.save(out / "qc.json", {"pass": True, "delivery_file": delivery_name})
        (root / "evidence" / "proof.txt").write_text("commercial rights proof", encoding="utf-8")

        v2 = disclosure.build_review_v2_template(
            release_id="monsoon-v1",
            distributor_profile=distributor,
            is_demo=False,
        )
        release._sync_meta_ai_to_v2(meta, v2)
        v2["provenance"]["tools_used"][0]["platform_url"] = "https://github.com/ACE-Music/ACE-Step-1.5"
        v2["provenance"]["tools_used"][0]["commercial_rights_proof"] = "Local Apache-2.0 run"
        v2["disclosures"]["routenote_moderation"] = {
            "ai_tools_disclosed_with_urls": True,
            "commercial_rights_verified": True,
            "no_unauthorized_voice_cloning": True,
            "no_artist_impersonation": True,
            "youtube_content_id_excluded": True,
        }
        v2["review_signoff"] = {
            "audio_listened_end_to_end": True,
            "artwork_inspected_at_3000px": True,
            "reviewed_by": "tester",
            "reviewed_at_utc": "2026-12-19T00:00:00Z",
        }
        form = {
            **v2,
            "delivery_file": delivery_name,
            "files": {n: release.digest(out / n) for n in (delivery_name, "cover.jpg", "qc.json")},
            "metadata_sha256": release.digest(root / "release.json"),
            "audio_commercial": True,
            "art_commercial": True,
            "lyrics_samples_voices_cleared": True,
            "credits_and_ai_checked": True,
            "listened_and_viewed": True,
            "store_terms_checked": True,
            "zero_upfront_confirmed": True,
            "audio_proof": "proof.txt",
            "art_proof": "proof.txt",
            "store_proof": "proof.txt",
            "review_date": date.today().isoformat(),
        }
        release.save(out / "review.json", form)
        return root, out

    def test_strict_v2_pack_and_handoff_for_symphonic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, _ = self._make_release(tmp, distributor="symphonic")
            zip_path = release.pack(root, "v1", strict_v2=True)
            with zipfile.ZipFile(zip_path) as z:
                self.assertEqual(
                    set(z.namelist()),
                    {
                        "delivery.wav",
                        "cover.jpg",
                        "metadata.json",
                        "disclosure.txt",
                        "disclosure-handoff.txt",
                    },
                )
                handoff = z.read("disclosure-handoff.txt").decode("utf-8")
                self.assertIn("== Symphonic Upload Checklist ==", handoff)
                self.assertIn("ACE-Step 1.5", handoff)
                meta = json.loads(z.read("metadata.json").decode("utf-8"))
                self.assertEqual(meta["distributor_profile"], "symphonic")

    def test_sync_meta_ai_maps_roles_and_involvement_level(self) -> None:
        meta = {
            "generator": "LocalModel",
            "model_and_plan": "Apache-2.0",
            "ai": {
                "composition": "AI",
                "production": "assisted",
                "lyrics": "human",
                "vocals": "human",
                "artwork": "AI",
            },
        }
        v2 = disclosure.build_review_v2_template("r-1")
        release._sync_meta_ai_to_v2(meta, v2)
        self.assertEqual(v2["provenance"]["ai_involvement_level"], "ai_assisted")
        self.assertTrue(v2["disclosures"]["spotify_ddex"]["composition"])
        self.assertTrue(v2["disclosures"]["spotify_ddex"]["instrumentation"])
        self.assertFalse(v2["disclosures"]["spotify_ddex"]["lyrics"])
        self.assertTrue(v2["disclosures"]["apple_music_transparency"]["artwork"])
        self.assertEqual(v2["provenance"]["tools_used"][0]["name"], "LocalModel")

    def test_strict_v2_rejects_mismatched_disclosures(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, out = self._make_release(tmp)
            review_path = out / "review.json"
            form = release.read(review_path)
            form["disclosures"]["apple_music_transparency"]["track"] = False
            review_path.write_text(json.dumps(form), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "v2.0 disclosure check failed"):
                release.validate(root, "v1", strict_v2=True)

    def test_soundon_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, _ = self._make_release(tmp)
            meta_path = root / "release.json"
            meta = release.read(meta_path)
            meta["destination"] = "SoundOn"
            meta_path.write_text(json.dumps(meta), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "manual"):
                release.validate(root, "v1")

    def test_suno_free_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, _ = self._make_release(tmp)
            meta_path = root / "release.json"
            meta = release.read(meta_path)
            meta["generator"] = "Suno"
            meta["model_and_plan"] = "Free tier"
            meta_path.write_text(json.dumps(meta), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Suno"):
                release.validate(root, "v1")

    def test_cli_check_strict_v2_and_profiles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, _ = self._make_release(tmp)
            with patch("builtins.print") as mock_print:
                self.assertEqual(cli.main(["check", str(root), "v1", "--strict-v2"]), 0)
                self.assertEqual(cli.main(["profiles"]), 0)
            self.assertEqual(mock_print.call_count, 2)


if __name__ == "__main__":
    unittest.main()
