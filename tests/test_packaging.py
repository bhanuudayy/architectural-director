from support import ROOT, unittest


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
