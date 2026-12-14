from support import Path, ProjectCase, fixtures, tempfile, unittest
from archfilm import assets, evidence, export, schemas, state, timeline
import copy
import shutil


@unittest.skipUnless(
    shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg/FFprobe not installed"
)
class MediaExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="Archfilm Media 測試 ")
        cls.root = fixtures.base_project(
            Path(cls.tmp.name) / "Film With Spaces", media=True
        )
        fixtures.approve_all(cls.root, real=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_exact_endpoints_frame_mapping_and_source_unchanged(self):
        s = state.read(self.root)
        sh = s["shots"]["s1"]
        e = schemas.load(schemas.safe(self.root, sh["candidate"]["evidence"]))
        self.assertEqual(e["frames"][0]["source_frame"], 0)
        self.assertEqual(e["frames"][-1]["source_frame"], 11)
        self.assertAlmostEqual(e["frames"][-1]["timestamp"], 11 / 12, places=5)
        self.assertEqual(
            assets.digest(self.root / "assets/synthetic.mp4"), sh["candidate"]["sha256"]
        )
        self.assertTrue(e["contact_sheets"])

    def test_existing_footage_derivation(self):
        s = state.read(self.root)
        aid = next(i for i, a in s["assets"].items() if a["path"].endswith(".mp4"))
        d = evidence.reference_evidence(self.root, aid, 4)
        manifest = schemas.load(schemas.safe(self.root, d["manifest"]))
        self.assertEqual(manifest["source_hash"], s["assets"][aid]["sha256"])
        self.assertIn("not Blender", manifest["derivation"])

    def test_invalid_missing_and_unapproved_assembly(self):
        t = fixtures.film_timeline(self.root)
        with self.assertRaisesRegex(ValueError, "continuity"):
            export.assemble(self.root, t)
        timeline.continuity(self.root, fixtures.continuity_report(self.root))
        broken = copy.deepcopy(t)
        broken["clips"].pop()
        with self.assertRaisesRegex(ValueError, "missing"):
            export.assemble(self.root, broken)
        broken = copy.deepcopy(t)
        broken["width"] = 640
        with self.assertRaisesRegex(ValueError, "upscaling"):
            export.assemble(self.root, broken)

    def test_y_supplied_audio_requires_rights_and_verifies_peak(self):
        audio = self.root / "assets/owned-synthetic.wav"
        evidence.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=440:sample_rate=48000",
                "-t",
                "3",
                str(audio),
            ]
        )
        timeline.continuity(self.root, fixtures.continuity_report(self.root))
        t = fixtures.film_timeline(self.root)
        t["audio"] = {
            "path": "assets/owned-synthetic.wav",
            "rights_confirmed": False,
            "operator": "SIMULATED",
            "rights_basis": "Original offline sine wave",
        }
        with self.assertRaisesRegex(ValueError, "rights attestation"):
            export.assemble(self.root, t)
        t["audio"]["rights_confirmed"] = True
        result = export.assemble(self.root, t)
        report = schemas.load(schemas.safe(self.root, result["manifest"]))
        self.assertTrue(report["validation"]["audio_peak_db"])
        self.assertLess(max(map(float, report["validation"]["audio_peak_db"])), 0)

    def test_z_final_assembly_duration_integrity_and_reports(self):
        timeline.continuity(self.root, fixtures.continuity_report(self.root))
        result = export.assemble(self.root, fixtures.film_timeline(self.root))
        self.assertAlmostEqual(result["duration"], 3, places=1)
        meta = evidence.probe(schemas.safe(self.root, result["final"]))
        self.assertEqual(meta["streams"][0]["width"], 320)
        report = schemas.load(schemas.safe(self.root, result["manifest"]))
        self.assertEqual(len(report["reviews"]), 3)
        self.assertEqual(report["unresolved_issues"], [])
        self.assertTrue(
            all(
                x["state"] == "assembled"
                for x in state.read(self.root)["shots"].values()
            )
        )


class MediaBoundaries(ProjectCase):
    def test_corrupt_output_rejected(self):
        a = self.submit()
        fixtures.success(self.root, a)
        (self.root / "assets/broken.mp4").write_bytes(b"not a video")
        with self.assertRaises(ValueError):
            evidence.import_take(self.root, a, "assets/broken.mp4")

    def test_retrieval_before_success_rejected(self):
        a = self.submit()
        (self.root / "assets/broken.mp4").write_bytes(b"not a video")
        with self.assertRaisesRegex(ValueError, "confirmed succeeded"):
            evidence.import_take(self.root, a, "assets/broken.mp4")
