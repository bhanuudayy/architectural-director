import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
import fixtures
from archfilm import state


class ProjectCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="Film Unicode 測試 ")
        self.addCleanup(self.tmp.cleanup)
        self.root = fixtures.base_project(Path(self.tmp.name) / "Synthetic Film")

    def shot(self):
        return state.read(self.root)["shots"]["s1"]

    def fake_candidate(self):
        return fixtures.candidate(self.root)

    def request(self):
        return fixtures.request(self.root)

    def submit(self):
        return fixtures.submit(self.root)
