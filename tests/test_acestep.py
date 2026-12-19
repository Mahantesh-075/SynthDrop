"""Offline mock tests for ACE-Step 1.5 REST client and provenance merging."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from synthdrop.acestep_client import AceStepClient, AceStepError, generate_and_record
from synthdrop.disclosure import apply_acestep_provenance, build_review_v2_template


class AceStepClientTests(unittest.TestCase):
    def test_generate_and_apply_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            release_dir = Path(tmp)
            dummy_wav = b"RIFFfakewavbytes"
            expected_sha = hashlib.sha256(dummy_wav).hexdigest()

            client = AceStepClient(base_url="http://localhost:8001")

            def fake_request(method, endpoint, payload=None):
                if endpoint == "/health":
                    return {"code": 200, "data": {"status": "ok"}}
                if endpoint == "/release_task":
                    self.assertEqual(payload["audio_format"], "wav")
                    return {"code": 200, "data": {"task_id": "job-123"}}
                if endpoint == "/query_result":
                    return {
                        "code": 200,
                        "data": [
                            {
                                "task_id": "job-123",
                                "status": 1,
                                "result": json.dumps(
                                    [
                                        {
                                            "file": "/v1/audio?path=out.wav",
                                            "dit_model": "acestep-v15-turbo",
                                            "lm_model": "acestep-lm-1.7b",
                                            "seed_value": 9876,
                                        }
                                    ]
                                ),
                            }
                        ],
                    }
                raise AssertionError(f"Unexpected endpoint: {endpoint}")

            def fake_download(url, dest):
                dest.write_bytes(dummy_wav)
                return dest

            with (
                patch.object(client, "_request_json", side_effect=fake_request),
                patch.object(client, "download_audio", side_effect=fake_download),
            ):
                prov_path = generate_and_record(
                    release_dir=release_dir,
                    client=client,
                    prompt="82 BPM lofi rain",
                    lyrics="[inst]",
                    duration=30.0,
                )

            prov = json.loads(prov_path.read_text(encoding="utf-8"))
            self.assertEqual(prov["task_id"], "job-123")
            self.assertEqual(prov["dit_model"], "acestep-v15-turbo")
            self.assertEqual(prov["seed_value"], "9876")
            self.assertEqual(prov["mix_wav_sha256"], expected_sha)

            review = build_review_v2_template("monsoon-v1")
            apply_acestep_provenance(release_dir, review)
            # Calling twice must not duplicate the tool entry.
            apply_acestep_provenance(release_dir, review)

            self.assertEqual(len(review["provenance"]["tools_used"]), 1)
            self.assertTrue(review["disclosures"]["apple_music_transparency"]["track"])
            self.assertTrue(review["disclosures"]["apple_music_transparency"]["composition"])
            self.assertTrue(review["disclosures"]["spotify_ddex"]["instrumentation"])
            self.assertFalse(review["disclosures"]["spotify_ddex"]["vocals"])

    def test_download_does_not_leak_bearer_token_cross_origin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "mix.wav"
            client = AceStepClient(base_url="http://localhost:8001", api_key="secret-token")

            captured_requests = []

            def fake_urlopen(req, timeout=120):
                captured_requests.append(req)
                resp = MagicMock()
                resp.read.return_value = b"ok"
                resp.__enter__.return_value = resp
                resp.__exit__.return_value = False
                return resp

            with patch("synthdrop.acestep_client.urllib.request.urlopen", side_effect=fake_urlopen):
                client.download_audio("/v1/audio?path=local.wav", dest)
                client.download_audio("https://other.example.com/audio.wav", dest)

            self.assertEqual(captured_requests[0].get_header("Authorization"), "Bearer secret-token")
            self.assertIsNone(captured_requests[1].get_header("Authorization"))

    def test_rejects_non_http_base_url(self) -> None:
        with self.assertRaises(AceStepError):
            AceStepClient(base_url="file:///etc/passwd")


if __name__ == "__main__":
    unittest.main()
