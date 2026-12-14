from support import ProjectCase, fixtures
from archfilm import approval, recovery, scheduler, schemas, state
import copy


class ApprovalRecovery(ProjectCase):
    def test_pilot_requires_human_even_excellent(self):
        self.fake_candidate()
        r = fixtures.review(self.root)
        self.assertEqual(
            approval.approve(self.root, "s1", r)["decision"], "needs_human"
        )
        self.assertEqual(
            approval.approve(self.root, "s1", r, human=fixtures.HUMAN)["decision"],
            "approved",
        )
        with self.assertRaisesRegex(ValueError, "all pilots"):
            approval.lock_pilots(self.root, "SIMULATED", "offline")

    def test_bulk_blocked_before_pilot_lock(self):
        sh = copy.deepcopy(self.shot())
        sh.update(id="bulk", pilot=None, position=3)
        shots = list(state.read(self.root)["shots"].values()) + [sh]
        scheduler.plan(self.root, shots)
        with self.assertRaisesRegex(ValueError, "bulk generation"):
            fixtures.submit(self.root, "bulk")

    def test_pilot_lock_allows_bulk_auto_approval(self):
        sh = copy.deepcopy(self.shot())
        sh.update(id="bulk", pilot=None, position=3)
        scheduler.plan(self.root, list(state.read(self.root)["shots"].values()) + [sh])
        fixtures.approve_all(self.root)
        fixtures.candidate(self.root, "bulk")
        self.assertEqual(
            approval.approve(self.root, "bulk", fixtures.review(self.root, "bulk"))[
                "decision"
            ],
            "approved",
        )

    def test_hard_reject_despite_perfect_scores(self):
        self.fake_candidate()
        r = fixtures.review(self.root)
        r["hard_gates"]["structure"] = "fail"
        self.assertEqual(approval.approve(self.root, "s1", r)["decision"], "rejected")

    def test_unknown_evidence_not_renormalized(self):
        self.fake_candidate()
        r = fixtures.review(self.root)
        r["scores"]["end"] = None
        self.assertEqual(
            approval.approve(self.root, "s1", r)["decision"], "needs_human"
        )

    def test_not_viewing_images_never_auto_pass(self):
        self.fake_candidate()
        r = fixtures.review(self.root)
        r["viewed_images"] = []
        self.assertEqual(
            approval.verdict(self.root, state.read(self.root), self.shot(), r)[0],
            "needs_human",
        )

    def test_fabricated_evidence_rejected(self):
        self.fake_candidate()
        r = fixtures.review(self.root)
        r["viewed_images"].append("references/fabricated.png")
        with self.assertRaisesRegex(ValueError, "fabricated"):
            approval.approve(self.root, "s1", r)

    def test_stale_hash_and_constraints_rejected(self):
        self.fake_candidate()
        r = fixtures.review(self.root)
        r["candidate_hash"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "stale candidate"):
            approval.approve(self.root, "s1", r)
        r = fixtures.review(self.root)
        r["context_hash"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "stale candidate"):
            approval.approve(self.root, "s1", r)

    def test_tampered_evidence_and_review_detected(self):
        self.fake_candidate()
        r = fixtures.review(self.root)
        e = schemas.load(schemas.safe(self.root, self.shot()["candidate"]["evidence"]))
        schemas.safe(self.root, e["frames"][0]["path"]).write_bytes(b"altered")
        with self.assertRaisesRegex(ValueError, "image changed"):
            approval.approve(self.root, "s1", r)

    def test_unknown_hard_gate_escalates(self):
        self.fake_candidate()
        r = fixtures.review(self.root)
        r["hard_gates"]["layout"] = "unknown"
        self.assertEqual(
            approval.verdict(self.root, state.read(self.root), self.shot(), r)[0],
            "needs_human",
        )

    def test_major_finding_rejects_with_timestamp_evidence(self):
        self.fake_candidate()
        r = fixtures.review(self.root)
        r["findings"] = [
            {
                "timestamp": 0.5,
                "severity": "major",
                "reference_ids": r["reference_ids"],
                "evidence": r["viewed_images"],
                "description": "SYNTHETIC opening missing",
            }
        ]
        self.assertEqual(approval.approve(self.root, "s1", r)["decision"], "rejected")

    def test_second_review_disagreement_escalates(self):
        self.fake_candidate()
        r = fixtures.review(self.root)
        second = copy.deepcopy(r)
        second["reviewer_id"] = "SIMULATED_SECOND"
        second["hard_gates"]["layout"] = "fail"
        self.assertEqual(
            approval.approve(self.root, "s1", r, second=second)["decision"],
            "needs_human",
        )

    def test_human_override_requires_rationale_and_cannot_override_integrity(self):
        self.fake_candidate()
        r = fixtures.review(self.root)
        with self.assertRaisesRegex(ValueError, "rationale"):
            approval.approve(
                self.root, "s1", r, human={"operator": "x", "decision": "approve"}
            )
        r["hard_gates"]["integrity"] = "fail"
        with self.assertRaisesRegex(ValueError, "integrity"):
            approval.approve(self.root, "s1", r, human=fixtures.HUMAN)

    def test_blind_context_excludes_generator_prompt(self):
        self.fake_candidate()
        ctx = approval.review_context(self.root, "s1")
        import json

        self.assertNotIn("SYNTHETIC REQUEST NOT FOR SUBMISSION", json.dumps(ctx))
        self.assertIn("bibles", ctx)

    def test_creative_retake_hypothesis_and_identical_request(self):
        self.fake_candidate()
        r = fixtures.review(self.root)
        r["hard_gates"]["camera"] = "fail"
        approval.approve(self.root, "s1", r)
        bad = fixtures.retake_proposal(self.root)
        bad["hypothesis"] = ""
        with self.assertRaisesRegex(ValueError, "hypothesis"):
            recovery.retake(self.root, "s1", bad)
        recovery.retake(self.root, "s1", fixtures.retake_proposal(self.root))
        with self.assertRaisesRegex(ValueError, "identical creative"):
            self.submit()
        fixtures.submit(self.root, "s1", "SYNTHETIC changed simpler move")

    def test_creative_attempt_budget_exhaustion(self):
        self.fake_candidate()
        r = fixtures.review(self.root)
        r["hard_gates"]["camera"] = "fail"
        approval.approve(self.root, "s1", r)
        state.mutate(
            self.root,
            "test-budget",
            lambda s: s["config"].update(max_creative_attempts=1),
        )
        self.assertEqual(
            recovery.retake(self.root, "s1", fixtures.retake_proposal(self.root))[
                "decision"
            ],
            "needs_human",
        )

    def test_repeated_failure_fingerprint_escalates(self):
        for idx in range(3):
            fixtures.candidate(self.root, "s1", prompt=f"SYNTHETIC revision {idx}")
            r = fixtures.review(self.root)
            r["hard_gates"]["camera"] = "fail"
            approval.approve(self.root, "s1", r)
            result = recovery.retake(
                self.root, "s1", fixtures.retake_proposal(self.root)
            )
        self.assertEqual(result["decision"], "needs_human")

    def test_split_preserves_duration_evidence_lineage(self):
        sh = copy.deepcopy(self.shot())
        sh.update(id="bulk", pilot=None, position=3)
        scheduler.plan(self.root, list(state.read(self.root)["shots"].values()) + [sh])
        children = []
        for idx in range(2):
            c = copy.deepcopy(sh)
            c.update(id=f"child{idx}", duration=0.5, position=idx + 3)
            children.append(c)
        # Match an existing endpoint as intermediate, explicitly synthetic.
        children[1]["references"][0]["id"] = children[0]["references"][1]["id"]
        children[1]["references"][1]["id"] = children[0]["references"][0]["id"]
        recovery.split(
            self.root, "bulk", children, "SIMULATED", "offline split approval"
        )
        s = state.read(self.root)
        self.assertNotIn("bulk", s["shots"])
        self.assertEqual(len(s["split_history"]), 1)
        self.assertEqual(
            sum(s["shots"][x]["duration"] for x in ("child0", "child1")), 1
        )
        self.assertEqual(s["shots"]["child1"]["dependencies"], ["child0"])

    def test_split_without_intermediate_or_duration_denied(self):
        sh = copy.deepcopy(self.shot())
        sh.update(id="bulk", pilot=None, position=3)
        scheduler.plan(self.root, list(state.read(self.root)["shots"].values()) + [sh])
        cs = []
        for idx in range(2):
            c = copy.deepcopy(sh)
            c.update(id=f"child{idx}", duration=0.5)
            cs.append(c)
        with self.assertRaisesRegex(ValueError, "intermediate"):
            recovery.split(self.root, "bulk", cs, "SIMULATED", "offline")
        cs[0]["duration"] = 0.7
        with self.assertRaisesRegex(ValueError, "duration"):
            recovery.split(self.root, "bulk", cs, "SIMULATED", "offline")
