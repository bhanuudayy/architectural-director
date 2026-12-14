from support import ROOT, unittest, tempfile, Path


class Packaging(unittest.TestCase):
    def test_manifest_skill_agent_discovery(self):
        from archfilm.packaging import validate

        result = validate(ROOT)
        self.assertEqual(len(result["skills"]), 4)
        self.assertEqual(len(result["agents"]), 4)
        self.assertIn("architectural-director", result["skills"])

    def test_no_absolute_developer_paths_or_credentials_in_templates(self):
        for folder in ("templates", "skill", "agents"):
            for p in (ROOT / folder).rglob("*"):
                if p.is_file():
                    t = p.read_text()
                    self.assertNotIn("/Users/", t)
                    self.assertNotIn("gho_", t)

    def test_archive_rebuild_is_deterministic_and_atomic(self):
        from archfilm.packaging import archive

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.zip"
            first = archive(path, {"skill/SKILL.md": b"synthetic"})
            second = archive(path, {"skill/SKILL.md": b"synthetic"})
            self.assertEqual(first, second)
            before = path.read_bytes()
            with self.assertRaises(TypeError):
                archive(path, {"skill/SKILL.md": object()})
            self.assertEqual(path.read_bytes(), before)
