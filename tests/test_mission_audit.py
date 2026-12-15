"""Additional v2 audit checks, separate from the archived release candidate's pinned suites."""
import unittest

from eye import mission, mission_control as control, watch_feed
from tests import test_mission_compare as comparison, test_mission_control as controls
from tools import mission_compare as trial


class TrialAudit(unittest.TestCase):
    checkout = comparison.Comparison.checkout

    def setUp(self):
        self.protocol = trial.design(60, 2000, 7)

    def test_pass_earned_then_lost_inside_run_is_a_regression(self):
        session = self.checkout()
        run = trial.start(session, self.protocol, "A")
        self.assertTrue(session.check("keep")[0])
        (session.root / "keep.txt").write_text("changed after passing")
        result = trial.finish(session, run, 20, 0)
        self.assertEqual(result["accepted"], [])
        self.assertEqual(result["regressions"], ["keep"])

    def test_existing_pass_is_not_incremental_work(self):
        session = self.checkout()
        self.assertTrue(session.check("keep")[0])
        run = trial.start(session, self.protocol, "A")
        self.assertTrue(session.check("keep")[0])
        result = trial.finish(session, run, 20, 0)
        self.assertEqual(result["accepted"], [])
        self.assertEqual(result["regressions"], [])

    def test_comparison_requires_finished_runs(self):
        runs = [trial.start(self.checkout(), self.protocol, arm) for arm in self.protocol["order"]]
        with self.assertRaises(ValueError):
            trial.compare(runs)

    def test_old_settlement_does_not_count_as_new_spend(self):
        s = self.checkout()
        plan = dict(s.plan(), version=2)
        plan["policy"]["review_microusd"] = 400
        s.approve(plan, mission.digest(plan))
        prior = control.reserve(s, mission.digest(plan), 100, "prior")
        run = trial.start(s, self.protocol, "A")
        control.settle(s, prior, 40, {}, 1)
        fresh = control.reserve(s, mission.digest(plan), 100, "fresh")
        control.settle(s, fresh, 25, {}, 1)
        self.assertEqual(trial.finish(s, run, 20, 0)["review_microusd"], 25)


class CaptureAudit(unittest.TestCase):
    setUp = controls.Controls.setUp

    def test_incomplete_response_stays_uncertain_alongside_confirmed_write(self):
        path = self.root / "watch.sqlite"
        for index, response in enumerate((None, {}, "")):
            with self.subTest(response=response):
                source = f"session-{index}"
                for value in ({"success": True}, response):
                    data = dict(tool_name="Write", tool_input=dict(file_path="keep.txt"))
                    if value is not None:
                        data["tool_response"] = value
                    event = dict(session=source, event="PostToolUse", agent="Team", data=data)
                    watch_feed.record(path, event, None)
                result = control.capture_claim(self.m, "keep", path, source, "Team", "no-edits", self.key)
                self.assertEqual(result["status"], "uncertain")
                self.assertTrue(result["gap"])
                self.assertEqual(len(result["writes"]), 1)

    def test_overrun_preserves_real_cost_and_stops_further_reservations(self):
        number = control.reserve(self.m, self.key, 100, "packet")
        control.settle(self.m, number, 110, {}, 1)
        budget = control.accounting(self.m, self.plan)
        self.assertEqual(budget["committed"], 110)
        self.assertEqual(budget["overrun"], 10)
        self.assertEqual(budget["remaining"], 0)
        with self.assertRaisesRegex(ValueError, "exhausted"):
            control.reserve(self.m, self.key, 1, "next")
        self.assertTrue(self.m.check("keep")[0])

    def test_failed_write_is_not_a_contradiction(self):
        path = self.root / "watch.sqlite"
        event = dict(session="s", event="PostToolUse", agent="Team", data=dict(
            tool_name="Write", tool_input=dict(file_path="keep.txt"), tool_response={"is_error": True}))
        watch_feed.record(path, event, "failed")
        result = control.capture_claim(self.m, "keep", path, "s", "Team", "no-edits", self.key)
        self.assertEqual(result["status"], "uncertain")

    flag = controls.Controls.flag

    def test_delivery_cannot_be_bypassed(self):
        for action in ("accept", "resolve"):
            with self.subTest(action=action):
                number = self.flag()
                self.m.check("keep")
                with self.assertRaisesRegex(ValueError, "delivery"):
                    control.respond(self.m, number, action, "lead", "Reviewed")

    def test_paused_assignment_carries_reason_owner_and_remedy(self):
        number = self.flag(4)
        control.respond(self.m, number, "deliver", "lead", "Review the invoice")
        state = self.m.snapshot()
        self.assertIn("Paused", mission.brief(state, "keep")["guidance"])
        row = mission.dispatch(state)["blocked"][0]
        self.assertEqual(row["owner"], "Team")
        self.assertEqual(row["advisories"][0]["id"], number)

    def test_interrupted_check_is_stale_after_unpause(self):
        from unittest.mock import patch
        number = self.flag(4)

        def pause(*args):
            control.respond(self.m, number, "deliver", "lead", "Review the invoice")
            return True, "ok"

        with patch.object(mission, "run_tests", side_effect=pause):
            self.assertFalse(self.m.check("keep")[0])
        control.respond(self.m, number, "withdraw", "lead", "Resume")
        self.assertEqual(mission.task(self.m.snapshot(), "keep")["status"], "stale")

    def test_revision_diff_discloses_retired_open_warnings(self):
        number = self.flag(4)
        control.respond(self.m, number, "deliver", "lead", "Check")
        delta = control.diff(self.m, dict(self.plan, version=2))
        self.assertEqual(delta["retiring_advisories"][0]["id"], number)

    def test_partial_policy_cannot_drop_pins(self):
        plan = dict(self.plan, version=2, policy={"review_microusd": 45000})
        with self.assertRaises(ValueError):
            self.m.approve(plan, mission.digest(plan))


class PilotReplays(unittest.TestCase):
    def test_four_conditions_against_current_checks(self):
        from tools import handoff_trial
        handoff_trial.replay()

    def test_disclosing_the_override_closes_the_blind_spot(self):
        from tools import recheck_trial
        partial = recheck_trial.summary(recheck_trial.measure())
        complete = recheck_trial.summary(recheck_trial.measure(include_override=True))
        self.assertEqual(partial["cached"]["bad_releases"], 4)
        self.assertEqual(partial["selective"]["bad_releases"], 1)
        self.assertEqual(complete["selective"], dict(bad_releases=0, valid_held=0, rechecks=7))
        self.assertEqual(complete["fresh"], dict(bad_releases=0, valid_held=0, rechecks=10))
