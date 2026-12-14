from support import ProjectCase, ROOT
from archfilm import cli, scheduler, state


class Smoke(ProjectCase):
    def test_initialize_and_inventory(self):
        s = state.read(self.root)
        self.assertEqual(len(s["assets"]), 2)
        self.assertEqual(s["config"]["workers"], 3)
        self.assertTrue(all(len(x["sha256"]) == 64 for x in s["assets"].values()))
        self.assertEqual(scheduler.next_work(self.root)["shot"], "s1")

    def test_cli_json_status(self):
        import contextlib, io, json

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["--project", str(self.root), "status"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out.getvalue())["ok"])

    def test_no_live_generation_client(self):
        self.assertFalse(any((ROOT / "src").rglob("*provider_client*")))
