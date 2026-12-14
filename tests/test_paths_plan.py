from support import ProjectCase, fixtures
from archfilm import assets, cli, scheduler, schemas, state
import copy


class PathsPlan(ProjectCase):
    def test_path_traversal_windows_absolute_reserved_and_ads(self):
        for p in (
            "../secret",
            "assets/../secret",
            "/tmp/x",
            r"C:\secret",
            r"\\server\share\x",
            "assets/a:stream",
            "assets/CON.txt",
            "assets/LPT1",
            "assets/a.",
            "assets//x",
            "assets/./x",
        ):
            with self.subTest(p=p), self.assertRaises(ValueError):
                schemas.safe(self.root, p)
        self.assertEqual(
            schemas.safe(self.root, "assets/Unicode 測試 space.ppm").name,
            "Unicode 測試 space.ppm",
        )

    def test_symlink_rejected(self):
        dest = self.root / "assets/link"
        try:
            dest.symlink_to(self.root / "references", target_is_directory=True)
        except OSError:
            self.skipTest("symlink privileges unavailable")
        with self.assertRaisesRegex(ValueError, "symlink"):
            schemas.safe(self.root, "assets/link/start.ppm")
        with self.assertRaisesRegex(ValueError, "symlink"):
            assets.inventory(self.root)

    def test_asset_hash_change_blocks_intent(self):
        (self.root / "references/start.ppm").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "reference changed"):
            self.submit()

    def test_missing_references_block_plan(self):
        shots = [
            {
                k: v
                for k, v in self.shot().items()
                if k not in ("state", "attempts", "candidate")
            }
        ]
        shots[0]["references"][0]["id"] = "missing"
        scheduler.plan(self.root, shots)
        self.assertEqual(self.shot()["state"], "blocked_evidence")

    def test_schema_rejects_malformed_duration_and_dependencies(self):
        sh = self.shot()
        for v in (True, -1, float("nan"), 1000):
            broken = copy.deepcopy(sh)
            broken["duration"] = v
            with self.assertRaises(ValueError):
                schemas.shot(broken)
        broken = copy.deepcopy(sh)
        broken["dependencies"] = ["s1"]
        with self.assertRaisesRegex(ValueError, "dependency"):
            scheduler.plan(self.root, [broken])

    def test_json_duplicate_keys_and_signed_urls(self):
        p = self.root / "bad.json"
        p.write_text('{"x":1,"x":2}')
        with self.assertRaisesRegex(ValueError, "duplicate"):
            schemas.load(p)
        with self.assertRaisesRegex(ValueError, "URLs"):
            schemas.no_secrets(
                {"output": "https://example.invalid/clip?signature=secret"}
            )

    def test_worker_results_are_immutable_and_not_canonical(self):
        scope = scheduler.prepare(self.root, "s1", 1)["scope"]
        revision = state.read(self.root)["revision"]
        result = {"proposal": {}, "evaluation": {}, "limitations": ["synthetic"]}
        a = scheduler.worker_result(self.root, scope, result)
        b = scheduler.worker_result(self.root, scope, result)
        self.assertNotEqual(a, b)
        self.assertEqual(state.read(self.root)["revision"], revision)
        with self.assertRaisesRegex(ValueError, "fixed pool"):
            scheduler.prepare(self.root, "s1", 4)

    def test_plan_locks_after_production(self):
        shots = list(state.read(self.root)["shots"].values())
        self.submit()
        with self.assertRaisesRegex(ValueError, "plan locked"):
            scheduler.plan(self.root, shots)

    def test_bibles_required_and_lock(self):
        s = state.read(self.root)
        b = s["bibles"]
        self.submit()
        with self.assertRaisesRegex(ValueError, "bibles locked"):
            cli.bibles(self.root, b)

    def test_worker_modified_scope_rejected(self):
        scope = scheduler.prepare(self.root, "s1", 1)["scope"]
        p = schemas.safe(self.root, scope)
        d = schemas.load(p)
        d["shot"]["room"] = "tampered"
        state.atomic(p, d)
        with self.assertRaisesRegex(ValueError, "scope unregistered or modified"):
            scheduler.worker_result(
                self.root, scope, {"proposal": {}, "evaluation": {}, "limitations": []}
            )

    def test_text_cannot_be_endpoint_evidence(self):
        (self.root / "references/fake.txt").write_text(
            "An image filename does not establish visual evidence"
        )
        assets.inventory(self.root)
        s = state.read(self.root)
        aid = next(i for i, a in s["assets"].items() if a["path"].endswith(".txt"))
        shots = list(s["shots"].values())
        shots[0]["references"][0]["id"] = aid
        scheduler.plan(self.root, shots)
        self.assertEqual(self.shot()["state"], "blocked_evidence")

    def test_resolve_missing_evidence_without_changing_geometry(self):
        s = state.read(self.root)
        shots = list(s["shots"].values())
        refs = shots[2]["references"]
        shots[2]["references"] = []
        scheduler.plan(self.root, shots)
        fixtures.submit(self.root, "s1")
        scheduler.resolve_evidence(
            self.root,
            "s3",
            {
                "references": refs,
                "operator": "SIMULATED",
                "rationale": "Existing matching views now supplied",
            },
        )
        self.assertEqual(state.read(self.root)["shots"]["s3"]["state"], "ready")
