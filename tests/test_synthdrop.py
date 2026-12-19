import json
import shutil
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from synthdrop import media as m
from synthdrop import prompts as p
from synthdrop import release as r


def write(path, data):
    path.write_text(json.dumps(data))


class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.base = Path(cls.tmp.name) / "sample"
        cls.result = r.demo(cls.base)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "copy"
        shutil.copytree(self.base, self.root)
        self.out = self.root / "build-test"
        self.meta = self.root / "release.json"
        self.review = self.out / "review.json"

    def fixture(self, **changes):
        meta = r.read(self.meta)
        meta.update(
            title="Sample",
            artist="Fixture",
            genre="test",
            language="Instrumental",
            credits="Example",
            explicit=False,
            generator="Example",
            model_and_plan="mock",
            generated_on="2025-01-01",
            art_tool="Fixture",
            territories="IN",
            demo=False,
        )
        meta.update(changes)
        write(self.meta, meta)
        form = r.read(self.review)
        for key, value in form.items():
            if value is False:
                form[key] = True
            if key.endswith("_proof"):
                form[key] = "test.txt"
        (self.root / "evidence" / "test.txt").write_text("Private test data")
        form.update(
            metadata_sha256=r.digest(self.meta), review_date=date.today().isoformat()
        )
        write(self.review, form)

    def test_outputs(self):
        self.assertTrue(self.result["pass"])
        self.assertEqual(m.probe(self.out / "master.wav")["bits_per_sample"], 24)
        self.assertEqual(
            m.probe(self.out / "delivery.flac")["bits_per_raw_sample"], "16"
        )
        with Image.open(self.out / "cover.jpg") as im:
            self.assertEqual(
                (im.size, im.mode, im.format), ((3000, 3000), "RGB", "JPEG")
            )

    def test_demo_blocked(self):
        with self.assertRaisesRegex(ValueError, "Demo"):
            r.pack(self.root, "test")

    def test_bad_cover(self):
        img = self.root / "small.png"
        Image.new("RGB", (800, 700)).save(img)
        with self.assertRaises(ValueError):
            m.cover(img, self.out / "bad.jpg")

    def test_unchanged(self):
        with self.assertRaises(ValueError):
            r.build(self.root, "test")

    def test_clean_and_mix(self):
        wav = self.root / "mix.wav"
        m.clean(wav, self.root / "stem.wav", True)
        m.mix([wav, self.root / "stem.wav"], self.root / "sum.wav")
        self.assertEqual(m.probe(self.root / "sum.wav")["channels"], 2)

    def test_silence(self):
        silent = self.root / "zero.wav"
        m.ff("-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", "2", silent)
        with self.assertRaisesRegex(ValueError, "measurable"):
            m.measure(silent)

    def test_suno(self):
        self.fixture(generator="Suno", model_and_plan="Basic Free")
        with self.assertRaisesRegex(ValueError, "Suno"):
            r.pack(self.root, "test")

    def test_store(self):
        self.fixture(stores=["Amazon"])
        with self.assertRaisesRegex(ValueError, "shortlist"):
            r.pack(self.root, "test")

    def test_route(self):
        self.fixture(destination="SoundOn")
        with self.assertRaisesRegex(ValueError, "manual"):
            r.pack(self.root, "test")

    def test_missing_proof(self):
        self.fixture()
        (self.root / "evidence" / "test.txt").unlink()
        with self.assertRaisesRegex(ValueError, "evidence"):
            r.pack(self.root, "test")

    def test_tamper(self):
        self.fixture()
        (self.out / "delivery.flac").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Changed"):
            r.pack(self.root, "test")

    def test_changed_metadata(self):
        self.fixture()
        write(self.meta, {**r.read(self.meta), "title": "Revised"})
        with self.assertRaisesRegex(ValueError, "Metadata"):
            r.pack(self.root, "test")

    def test_handoff(self):
        self.fixture()
        with zipfile.ZipFile(r.pack(self.root, "test")) as z:
            self.assertEqual(
                set(z.namelist()),
                {
                    "delivery.flac",
                    "cover.jpg",
                    "metadata.json",
                    "disclosure.txt",
                    "disclosure-handoff.txt",
                },
            )
            self.assertIsNone(z.testzip())
        with self.assertRaises(FileExistsError):
            r.pack(self.root, "test")

    def test_review(self):
        self.fixture()
        write(self.review, {**r.read(self.review), "art_commercial": False})
        with self.assertRaisesRegex(ValueError, "art_commercial"):
            r.pack(self.root, "test")

    def test_prompt(self):
        for s in p.STYLES:
            for a in p.ART:
                self.assertIn("3000", p.prompts(s, "Moon", a)["cover"])
        with self.assertRaisesRegex(ValueError, "placeholders"):
            p.submit(p.prompts("pop", "Moon", "type"))

    @patch("synthdrop.prompts.http.client.HTTPConnection")
    def test_local_task(self, conn):
        response = conn.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"data":{"task_id":"abc"}}'
        self.assertEqual(p.submit(p.prompts("score", "Rain", "scene")), "abc")
        conn.assert_called_once_with("127.0.0.1", 8001, timeout=60)
