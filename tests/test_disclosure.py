"""Offline unit tests for 2026 AI disclosure validation (v2.0)."""

import unittest

from synthdrop.disclosure import (
    build_review_v2_template,
    render_handoff_notes,
    validate_review_v2,
)


def _valid_review(distributor_profile: str = "routenote_free") -> dict:
    review = build_review_v2_template(
        release_id="monsoon-v1",
        distributor_profile=distributor_profile,
        is_demo=False,
    )
    review["provenance"]["ai_involvement_level"] = "ai_assisted"
    review["provenance"]["tools_used"] = [
        {
            "name": "ACE-Step 1.5",
            "asset_role": "instrumentation",
            "platform_url": "https://github.com/ACE-Music/ACE-Step-1.5",
            "license_or_plan": "Apache-2.0",
            "commercial_rights_proof": "Local open-weights run SHA-256 abc123",
            "seed_or_job_id": "42",
        }
    ]
    review["provenance"]["human_contributions"] = ["Arrangement edits", "Mastering"]
    review["disclosures"]["spotify_ddex"]["instrumentation"] = True
    review["disclosures"]["spotify_ddex"]["composition"] = True
    review["disclosures"]["apple_music_transparency"]["track"] = True
    review["disclosures"]["apple_music_transparency"]["composition"] = True
    review["disclosures"]["routenote_moderation"] = {
        "ai_tools_disclosed_with_urls": True,
        "commercial_rights_verified": True,
        "no_unauthorized_voice_cloning": True,
        "no_artist_impersonation": True,
        "youtube_content_id_excluded": True,
    }
    review["review_signoff"] = {
        "audio_listened_end_to_end": True,
        "artwork_inspected_at_3000px": True,
        "reviewed_by": "tester",
        "reviewed_at_utc": "2026-12-19T00:00:00Z",
    }
    return review


class DisclosureTests(unittest.TestCase):
    def test_valid_v2_passes(self) -> None:
        errors, warnings = validate_review_v2(_valid_review())
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_demo_blocked(self) -> None:
        review = _valid_review()
        review["is_demo"] = True
        errors, _ = validate_review_v2(review)
        self.assertTrue(any("Demo" in e for e in errors))

    def test_cross_platform_audio_mismatch_fails(self) -> None:
        review = _valid_review()
        review["disclosures"]["spotify_ddex"]["vocals"] = True
        review["disclosures"]["apple_music_transparency"]["track"] = False
        errors, _ = validate_review_v2(review)
        self.assertTrue(any("apple_music_transparency.track" in e for e in errors))

    def test_cross_platform_composition_mismatch_fails(self) -> None:
        review = _valid_review()
        review["disclosures"]["spotify_ddex"]["lyrics"] = True
        review["disclosures"]["apple_music_transparency"]["composition"] = False
        errors, _ = validate_review_v2(review)
        self.assertTrue(any("apple_music_transparency.composition" in e for e in errors))

    def test_content_id_opt_out_error_on_routenote_warning_on_distrokid(self) -> None:
        rn = _valid_review("routenote_free")
        rn["disclosures"]["routenote_moderation"]["youtube_content_id_excluded"] = False
        rn_errors, _ = validate_review_v2(rn)
        self.assertTrue(any("youtube_content_id_excluded" in e for e in rn_errors))

        dk = _valid_review("distrokid")
        dk["disclosures"]["routenote_moderation"]["youtube_content_id_excluded"] = False
        dk_errors, dk_warnings = validate_review_v2(dk)
        self.assertEqual(dk_errors, [])
        self.assertTrue(any("YouTube Content ID" in w for w in dk_warnings))

    def test_fully_ai_and_persona_warnings(self) -> None:
        review = _valid_review()
        review["provenance"]["ai_involvement_level"] = "fully_ai"
        review["disclosures"]["spotify_ddex"]["ai_persona_artist_profile"] = True
        errors, warnings = validate_review_v2(review)
        self.assertEqual(errors, [])
        self.assertTrue(any("Tidal" in w for w in warnings))
        self.assertTrue(any("AI Persona" in w for w in warnings))

    def test_render_handoff_notes_contains_checklist(self) -> None:
        text = render_handoff_notes(_valid_review("symphonic"))
        self.assertIn("== Symphonic Upload Checklist ==", text)
        self.assertIn("ACE-Step 1.5", text)
        self.assertIn("instrumentation, composition", text)
        self.assertIn("track, composition", text)


if __name__ == "__main__":
    unittest.main()
