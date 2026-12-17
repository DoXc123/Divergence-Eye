"""Approval, steering, restart, independent capture and budget boundaries in one project."""
from pathlib import Path
import tempfile
import unittest

from eye import build_review, mission, mission_control as control, watch_feed
from tests.test_build_review import Fake, SESSION
from tests.test_mission import milestone
from tests.test_registry import KEEP, book


class Controls(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        (self.root / "tests").mkdir()
        steps = [milestone("keep", []), milestone("other", [])]
        for step in steps:
            (self.root / step["files"][0]).write_text("invoice")
            (self.root / step["checks"][0]).write_text(
                "import unittest\nclass Test(unittest.TestCase):\n    def test_artifact(self):\n"
                "        self.assertEqual(1, 1)\n")
        pins = {m["checks"][0]: mission.file_digest(self.root, m["checks"][0]) for m in steps}
        self.policy = dict(check_hashes=pins, pause_tasks=["keep"], review_microusd=45000)
        self.plan = dict(version=1, vision="Invoices", constraints=[], milestones=steps,
                         registry=book(KEEP), policy=self.policy)
        self.key = mission.digest(self.plan)
        self.m = self.enterContext(mission.project(self.root, create=True))
        self.m.approve(self.plan, self.key)
        self.m.report("keep", "Done")
        self.seq = self.m.history()[-1]["seq"]

    def flag(self, level=3):
        return control.advise(self.m, "keep", "REQ-1", self.seq, "Check the issued invoice", level)

    def test_revision_review_reports_outcomes_removed_checks_and_journeys(self):
        current = dict(self.plan, outcomes=[
            dict(id="offline", statement="Export offline", success="No network needed",
                 counterexample="Download a font", non_goals=[], approver="owner"),
            dict(id="preview", statement="Preview stays optional", success="Preview off by default",
                 counterexample="Preview becomes required", non_goals=[], approver="owner")],
            milestones=[dict(self.plan["milestones"][0], outcomes=["offline"]),
                        dict(self.plan["milestones"][1], outcomes=["preview"])])
        proposal = dict(current, version=2, constraints=current["constraints"] + ["New limit"],
                        outcomes=[dict(current["outcomes"][0], journey="Open a report and export it"),
                                  dict(id="hosted", statement="Hosted preview", success="Preview opens",
                                       counterexample="Preview is missing", non_goals=[], approver="owner")],
                        milestones=[dict(current["milestones"][0], checks=[], outcomes=["offline"]),
                                    dict(current["milestones"][1], id="third", outcomes=["hosted"])])
        delta = control.changes(current, proposal, {"keep": "verified", "other": "ready"})
        self.assertEqual((delta["added"], delta["removed"], delta["unfinished"]), (["third"], ["other"], ["other"]))
        self.assertEqual(delta["removed_checks"], {"keep": current["milestones"][0]["checks"],
                                                   "other": current["milestones"][1]["checks"]})
        self.assertEqual((delta["added_outcomes"], delta["removed_outcomes"]), (["hosted"], ["preview"]))
        self.assertIn("offline", delta["changed_outcomes"])
        self.assertIn("preview", delta["affected_journeys"])
        text = "\n".join(control.render_changes(delta))
        self.assertIn("Removed checks from keep", text)
        self.assertIn("Affected journey preview", text)
        self.assertIn("Added constraints: New limit", text)
        unchanged = control.changes(self.plan, self.plan, {"keep": "verified", "other": "verified"})
        self.assertEqual(control.render_changes(unchanged), ["No plan changes."])

    def test_dependency_changes_are_explicit(self):
        proposal = dict(self.plan, version=2, milestones=[
            dict(self.plan["milestones"][0], requires=["other"]), self.plan["milestones"][1]])
        delta = control.changes(self.plan, proposal, {"keep": "ready", "other": "ready"})
        self.assertEqual(delta["changed_dependencies"], {"keep": [[], ["other"]]})
        self.assertIn("Changed dependencies keep: none → other",
                      "\n".join(control.render_changes(delta)))

    def test_replace_lead_after_appeal(self):
        number = self.flag()
        self.assertEqual(number, self.flag())
        control.respond(self.m, number, "deliver", "lead", "Check")
        self.assertEqual(self.m.snapshot()["milestones"][0]["advisories"][0]["id"], number)
        control.respond(self.m, number, "challenge", "Team", "Counterevidence in diff 1")
        self.m.checkpoint()
        for _ in range(110):
            self.m.report("other", "Work in progress")
        with mission.project(self.root) as next_lead:
            result = next_lead.resume()
            self.assertEqual(result["objections"][0]["owner"], "architect")
            self.assertEqual(result["assignments"][0]["plan_hash"], self.key)
            self.assertEqual(control.lookup(next_lead, self.seq)["message"], "Done")
            self.assertEqual(control.lookup(next_lead, 999)["kind"], "missing")
            with self.assertRaisesRegex(ValueError, "exceed"):
                control.context(next_lead, 50)
            packet = control.context(next_lead, 2000)
            self.assertLessEqual(len(mission.canonical(packet).encode()), 2000)
            self.assertEqual(packet["rules"][0]["id"], "REQ-1")
            self.assertEqual(packet["objections"][0]["id"], number)
            with self.assertRaisesRegex(ValueError, "architect"):
                control.respond(next_lead, number, "reject", "lead", "Ignore")
            control.respond(next_lead, number, "accept", "architect", "Fix")
            with self.assertRaisesRegex(ValueError, "fresh"):
                control.respond(next_lead, number, "resolve", "architect", "Done")
            self.assertTrue(next_lead.check("keep")[0])
            control.respond(next_lead, number, "resolve", "architect", "Verified")
            report = control.outcomes(next_lead)
            self.assertEqual(report["open_advisories"], [])
            row = report["tasks"]["keep"]
            self.assertEqual([row[k] for k in ("detections", "deliveries", "challenges", "checks")], [1]*4)

    def test_obsolete_before_delivery(self):
        number = self.flag()
        (self.root / "keep.txt").write_text("new")
        result = control.respond(self.m, number, "deliver", "lead", "Check")
        self.assertEqual(result["state"], "withdrawn")
        self.assertEqual(control.outcomes(self.m)["tasks"]["keep"]["deliveries"], 0)

    def test_only_authorized_task_pauses(self):
        self.m.report("other", "done")
        with self.assertRaisesRegex(ValueError, "authorize"):
            control.advise(self.m, "other", "REQ-1", self.m.history()[-1]["seq"], "Stop", 4)
        number = self.flag(4)
        control.respond(self.m, number, "deliver", "lead", "Check owner")
        dispatch = mission.dispatch(self.m.snapshot())
        self.assertEqual(dispatch["blocked"][0]["id"], "keep")
        self.assertTrue(self.m.check("other")[0])
        control.respond(self.m, number, "challenge", "Team", "See test results")
        self.assertEqual(self.m.snapshot()["milestones"][0]["status"], "blocked")
        control.respond(self.m, number, "withdraw", "architect", "Resume")
        self.assertTrue(self.m.check("keep")[0])

    def test_disabled_budget_leaves_local_verification_enabled(self):
        plan = dict(self.plan, version=2, policy=dict(self.policy, review_microusd=0))
        self.m.approve(plan, mission.digest(plan))
        with self.assertRaisesRegex(ValueError, "disabled"):
            control.reserve(self.m, mission.digest(plan), 1, "packet")
        self.assertTrue(self.m.check("keep")[0])

    def test_budget_proposal_is_not_authorization(self):
        number = self.flag(6)
        with self.assertRaisesRegex(ValueError, "human"):
            control.respond(self.m, number, "accept", "architect", "Increase")
        self.assertEqual(control.respond(self.m, number, "accept", "human", "Propose")["state"],
                         "awaiting-revision")
        self.assertEqual(control.accounting(self.m, self.m.plan())["limit"], 45000)
        next_plan = dict(self.plan, version=2)
        self.m.approve(next_plan, mission.digest(next_plan))
        self.assertFalse(control.pending(self.m, 1))
        with self.assertRaisesRegex(ValueError, "current"):
            control.respond(self.m, number, "deliver", "lead", "too late")

    def test_weaker_tests_block_and_removed_work_requires_acknowledgement(self):
        (self.root / "tests/test_keep.py").write_text("import unittest\n")
        with self.assertRaisesRegex(ValueError, "Acceptance check changed"):
            self.m.check("keep")
        reduced = dict(self.plan, version=2, milestones=self.plan["milestones"][:1])
        del reduced["policy"]
        self.assertEqual(control.diff(self.m, reduced)["unfinished"], ["other"])
        with self.assertRaisesRegex(ValueError, "removals"):
            self.m.approve(reduced, mission.digest(reduced))
        self.m.approve(reduced, mission.digest(reduced), accept_removals=True)

    def test_claim_correction_and_gap_do_not_verify(self):
        path = self.root / "watch.sqlite"
        event = dict(session="s", event="PostToolUse", agent="Team", data=dict(
            tool_name="Write", tool_input=dict(file_path="keep.txt"), tool_response="ok"))
        watch_feed.record(path, event, "write")

        def capture(claim):
            return control.capture_claim(self.m, "keep", path, "s", "Team", claim, self.key)["status"]
        self.assertEqual(capture("no-edits"), "contradiction")
        self.assertEqual(capture("correction"), "corrected")
        watch_feed.record(path, dict(event, event="CaptureGap"), "gap")
        self.assertEqual(capture("no-edits"), "uncertain")
        self.assertEqual(self.m.snapshot()["milestones"][0]["status"], "ready")

    def test_reservations_fail_closed_and_do_not_block_local_checks(self):
        number = control.reserve(self.m, self.key, 40000, "hash")
        with mission.project(self.root) as other:
            with self.assertRaisesRegex(ValueError, "exhausted"):
                control.reserve(other, self.key, 6000, "another")
            self.assertTrue(other.check("keep")[0])
        control.settle(self.m, number, 200, {}, 1)
        self.assertEqual(control.accounting(self.m, self.plan)["remaining"], 44800)
        with self.assertRaisesRegex(ValueError, "settled"):
            control.settle(self.m, number, 0, {}, 1)

    def test_review_uses_approved_rules_and_accounts_before_return(self):
        path = self.root / "session.jsonl"
        path.write_text("\n".join(SESSION))
        fake = Fake()
        args = dict(transcript=path, database=self.root / "review.db", ledger=self.root / "ledger.json",
                    project=self.m, task="keep", max_usd=1.0, label="one", reviewer=fake)
        preview = build_review.checkpoint(send=False, **args)
        self.assertEqual(preview["budget"]["committed"], 0)
        review = build_review.checkpoint(send=True, **args)
        self.assertIn(self.key, fake.seen[0])
        self.assertIn("REQ-1", fake.seen[0])
        self.assertEqual(control.lookup(self.m, review["event"])["kind"], "review")
        self.assertGreater(control.accounting(self.m, self.plan)["committed"], 0)
