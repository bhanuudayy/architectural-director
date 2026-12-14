from support import ProjectCase, ROOT, fixtures, sys
from archfilm import diagnostics, provider_state, schemas, state
from datetime import datetime, timedelta


class StateProvider(ProjectCase):
    def test_atomic_write_revision_and_snapshot_recovery(self):
        s = state.read(self.root)
        state.atomic(self.root / "state/current.json", {"bad": "stale snapshot"})
        diagnostics.resume(self.root)
        self.assertEqual(schemas.load(self.root / "state/current.json"), s)
        with self.assertRaisesRegex(ValueError, "stale revision"):
            state.mutate(self.root, "test", lambda s: None, revision=-1)

    def test_journal_committed_before_snapshot(self):
        from unittest.mock import patch

        orig = state.atomic

        def failing(p, v):
            if p.name == "current.json":
                raise PermissionError("locked snapshot")
            orig(p, v)

        before = state.read(self.root)["revision"]
        with patch("archfilm.state.atomic", side_effect=failing):
            with self.assertRaises(PermissionError):
                self.submit()
        s = state.read(self.root)
        self.assertEqual(s["revision"], before + 1)
        self.assertEqual(len(s["jobs"]), 1)
        with self.assertRaisesRegex(ValueError, "slot occupied"):
            self.submit()
        diagnostics.resume(self.root)

    def test_partial_journal_fails_closed(self):
        with (self.root / "state/events.jsonl").open("a") as f:
            f.write("{")
        with self.assertRaisesRegex(ValueError, "partial journal"):
            state.read(self.root)

    def test_single_slot_and_ambiguous_submission(self):
        a = self.submit()
        provider_state.record_status(
            self.root, a, "submission_unknown", category="submission"
        )
        with self.assertRaisesRegex(ValueError, "slot occupied"):
            fixtures.submit(self.root, "s2")
        diagnostics.resume(self.root)
        with self.assertRaisesRegex(ValueError, "slot occupied"):
            fixtures.submit(self.root, "s2")
        with self.assertRaisesRegex(ValueError, "terminal resolution"):
            provider_state.record_status(self.root, a, "failed")
        provider_state.record_job(self.root, a, "real-looking-fake-id")
        provider_state.record_status(self.root, a, "queued")
        self.assertEqual(state.read(self.root)["jobs"][a]["state"], "queued")

    def test_queued_running_keeps_slot(self):
        a = self.submit()
        provider_state.record_job(self.root, a, "FAKE_ID")
        for st in ("queued", "running", "status_unknown"):
            provider_state.record_status(self.root, a, st)
            with self.assertRaisesRegex(ValueError, "slot occupied"):
                fixtures.submit(self.root, "s2")

    def test_provider_failure_releases_slot(self):
        a = self.submit()
        provider_state.record_job(self.root, a, "FAKE_ID")
        provider_state.record_status(self.root, a, "running")
        provider_state.record_status(self.root, a, "failed", category="transient")
        self.assertEqual(self.shot()["state"], "rejected")
        fixtures.submit(self.root, "s2")

    def test_terminal_job_immutable(self):
        a = self.submit()
        fixtures.success(self.root, a)
        with self.assertRaisesRegex(ValueError, "illegal provider"):
            provider_state.record_status(self.root, a, "running")

    def test_job_id_required_unique(self):
        a = self.submit()
        with self.assertRaisesRegex(ValueError, "job ID"):
            provider_state.record_status(self.root, a, "succeeded")
        provider_state.record_job(self.root, a, "FAKE_ID")
        with self.assertRaisesRegex(ValueError, "identity"):
            provider_state.record_job(self.root, a, "OTHER")

    def test_cancellation_needs_confirmation(self):
        a = self.submit()
        provider_state.record_status(self.root, a, "submission_unknown")
        with self.assertRaisesRegex(ValueError, "terminal resolution"):
            provider_state.record_status(self.root, a, "canceled")
        provider_state.record_status(
            self.root,
            a,
            "canceled",
            resolution={
                "operator": "SIMULATED",
                "rationale": "offline UI confirmed cancellation",
                "confirmed_terminal": True,
            },
        )
        self.assertEqual(self.shot()["state"], "rejected")

    def test_billing_must_be_explicit_bound_and_single_use(self):
        q = self.request()
        q["billing_authorization"]["approved"] = False
        with self.assertRaisesRegex(ValueError, "billing approval"):
            provider_state.record_intent(self.root, "s1", q)
        q = self.request()
        q["prompt"] = "changed after approval"
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            provider_state.record_intent(self.root, "s1", q)
        q = self.request()
        a = provider_state.record_intent(self.root, "s1", q)["attempt_id"]
        fixtures.success(self.root, a)
        q2 = fixtures.request(self.root, "s2")
        q2["billing_authorization"]["authorization_id"] = q["billing_authorization"][
            "authorization_id"
        ]
        with self.assertRaisesRegex(ValueError, "already consumed"):
            provider_state.record_intent(self.root, "s2", q2)

    def test_unknown_model_and_settings_blocked(self):
        q = self.request()
        q["model_id"] = "other"
        with self.assertRaises(ValueError):
            provider_state.record_intent(self.root, "s1", q)
        q = self.request()
        q["settings"]["quality"] = "guessed"
        with self.assertRaisesRegex(ValueError, "unsupported setting"):
            provider_state.record_intent(self.root, "s1", q)

    def test_mock_contract_forbidden_in_real_project(self):
        c = state.read(self.root)["capabilities"]
        state.mutate(
            self.root, "test-real-mode", lambda s: s["config"].update(synthetic=False)
        )
        with self.assertRaisesRegex(ValueError, "mock capabilities"):
            provider_state.capabilities(self.root, c)

    def test_stalled_queue_thresholds_and_retry_after(self):
        a = self.submit()
        provider_state.record_job(self.root, a, "FAKE")
        provider_state.record_status(self.root, a, "queued", retry_after=400)
        s = state.read(self.root)
        j = s["jobs"][a]
        start = datetime.fromisoformat(j["last_progress"])
        for mins, level in ((16, "warning"), (61, "stalled"), (121, "polling_stopped")):
            d = diagnostics.job_diagnostic(
                j, s["config"], s["capabilities"], start + timedelta(minutes=mins)
            )
            self.assertEqual(d["level"], level)
            self.assertTrue(d["slot_preserved"])
            self.assertGreaterEqual(d["next_poll_delay_seconds"], 400)
        self.assertFalse(d["poll_due"])

    def test_technical_retry_exhaustion(self):
        a = self.submit()
        provider_state.record_status(
            self.root, a, "submission_unknown", category="transient"
        )
        for i in range(3):
            provider_state.technical_retry(self.root, a)
        with self.assertRaisesRegex(ValueError, "budget exhausted"):
            provider_state.technical_retry(self.root, a)

    def test_auth_error_not_retryable(self):
        a = self.submit()
        provider_state.record_status(
            self.root, a, "submission_unknown", category="authentication"
        )
        with self.assertRaisesRegex(ValueError, "confirmed transient"):
            provider_state.technical_retry(self.root, a)

    def test_upload_account_and_source_hash(self):
        a = self.submit()
        s = state.read(self.root)
        aid = next(iter(s["assets"]))
        data = {
            "asset_id": "FAKE_UPLOAD",
            "source_id": aid,
            "source_hash": s["assets"][aid]["sha256"],
            "account_scope": "WRONG",
        }
        with self.assertRaisesRegex(ValueError, "account mismatch"):
            provider_state.upload_record(self.root, a, data)
        data["account_scope"] = "FAKE_WORKSPACE"
        provider_state.upload_record(self.root, a, data)

    def test_cross_process_lock(self):
        import subprocess, os

        env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
        code = (
            "from archfilm.state import lock; import sys;\nwith lock(sys.argv[1]): pass"
        )
        with state.lock(self.root):
            p = subprocess.run(
                [sys.executable, "-c", code, str(self.root)],
                env=env,
                capture_output=True,
                text=True,
            )
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("another writer", p.stderr)

    def test_concurrent_submit_only_one_wins(self):
        import subprocess, os

        q = self.request()
        state.atomic(self.root / "request.json", q)
        code = 'from archfilm.provider_state import record_intent; from archfilm.schemas import load; import sys; record_intent(sys.argv[1],"s1",load(sys.argv[1]+"/request.json"))'
        env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
        ps = [
            subprocess.Popen(
                [sys.executable, "-c", code, str(self.root)],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            for _ in range(2)
        ]
        for p in ps:
            p.communicate(timeout=20)
        self.assertEqual(sorted(p.returncode for p in ps), [0, 1])
        self.assertEqual(len(state.read(self.root)["jobs"]), 1)

    def test_reference_contract_and_duration_must_match_discovery(self):
        q = self.request()
        q["reference_bindings"] = {k: "guessed_role" for k in q["reference_bindings"]}
        with self.assertRaisesRegex(ValueError, "role binding"):
            provider_state.record_intent(self.root, "s1", q)
        s = state.read(self.root)
        c = s["capabilities"]
        c["settings_options"]["duration"] = [1, 2]
        provider_state.capabilities(self.root, c)
        q = self.request()
        q["settings"]["duration"] = 2
        with self.assertRaisesRegex(ValueError, "duration must match"):
            provider_state.record_intent(self.root, "s1", q)

    def test_capability_and_billing_expiry(self):
        c = state.read(self.root)["capabilities"]
        c["checked_at"] = "2020-01-01T00:00:00+00:00"
        provider_state.capabilities(self.root, c)
        with self.assertRaisesRegex(ValueError, "capabilities expired"):
            self.submit()

    def test_policy_change_is_validated_and_authorized(self):
        state.configure_policy(
            self.root,
            {
                "operator": "SIMULATED",
                "rationale": "offline policy test",
                "workers": 5,
                "max_creative_attempts": 6,
            },
        )
        self.assertEqual(state.read(self.root)["config"]["workers"], 5)
        with self.assertRaisesRegex(ValueError, "one"):
            state.configure_policy(
                self.root,
                {"operator": "SIMULATED", "rationale": "offline", "slot_limit": 2},
            )
        with self.assertRaisesRegex(ValueError, "increase"):
            state.configure_policy(
                self.root,
                {
                    "operator": "SIMULATED",
                    "rationale": "offline",
                    "poll_warn_minutes": 70,
                },
            )

    def test_confirmed_transient_generation_retry_preserves_creative_request(self):
        a = self.submit()
        provider_state.record_job(self.root, a, "FAKE_FAILED")
        provider_state.record_status(self.root, a, "running")
        provider_state.record_status(
            self.root,
            a,
            "failed",
            category="transient",
            message="SYNTHETIC confirmed temporary provider failure",
        )
        decision = provider_state.technical_retry(self.root, a)
        self.assertFalse(decision["generation_resubmission"])
        q = self.request()
        b = provider_state.record_intent(self.root, "s1", q)["attempt_id"]
        self.assertEqual(state.read(self.root)["jobs"][b]["kind"], "technical_retry")
        self.assertEqual(
            state.read(self.root)["jobs"][a]["fingerprint"],
            state.read(self.root)["jobs"][b]["fingerprint"],
        )
