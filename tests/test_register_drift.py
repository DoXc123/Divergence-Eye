"""Owner messages and published review evidence can schedule, never approve, a register check."""
import json
import threading
import time
import unittest
from unittest.mock import patch

from eye import mission, project_amendment, project_review, project_watch, register_drift as drift
from eye.llm_api import Reply
from tests.test_register_check import Base, Scripted, book, fix, said
from tools import drift_trigger_replay as replay


class Signals(unittest.TestCase):
    def setUp(self):
        self.records = book(("slot-length", "Slots last 15 minutes."), ("fee", "The fee is small."))
        self.records["entries"][0]["source"] = 'event:7 "allow a quarter hour"'

    def test_owner_only_after_cursor_and_one_revert_per_message(self):
        for phrase in ("Go back to", "the original", "as we set at the start", "like before", "undo that"):
            events = said("Undo that", "AGENT go back to", phrase + " like before")
            result = drift.score(self.records, events, 1)
            self.assertEqual(result["signals"], {"revert": 1})
            self.assertEqual(result["reasons"], ["revert phrase in M3"])

    def test_best_live_match_and_nearby_change(self):
        for text in ("slot length", "quarter hour", "slots last 15 minutes"):
            result = drift.score(self.records, said(text))
            self.assertEqual(result["signals"], {"match": 1})
            self.assertIn("slot length", result["reasons"][0])
        for word in ("instead", "no longer", "change", "from now on", "except", "drop", "only"):
            self.assertIn("change", drift.score(self.records, said(f"{word} the slot length"))["signals"])
        self.assertNotIn("change", drift.score(self.records, said("drop a b c d e f g slot length"))["signals"])

    def test_disputed_not_acknowledged_and_open_questions_do_not_loop(self):
        events = [dict(seq=i, kind=k) for i, k in enumerate(
            ("acknowledged", "rejected", "disputed", "dismissed", "overridden"), 1)]
        questions = [{"question": "How long?"}, {"resolved": True}]
        scored = drift.score(self.records, events, unclear=questions)
        self.assertEqual(scored["signals"], dict(dispute=4, unclear=1))
        self.assertEqual(drift.score(self.records, events, 5, unclear=questions)["score"], 0)

    def test_replay_never_constructs_a_client(self):
        with patch.object(project_review, "Savant", side_effect=AssertionError), \
                patch.object(project_review, "model_key", side_effect=AssertionError):
            drift.score(self.records, said("Go back to the original slot length"))
            stream = replay.Stream(replay.trial.scenario("library", 40_000))
            counts = stream.replay(10)
            self.assertEqual(len(counts["delays"]) + counts["missed"], 18)
            self.assertEqual(stream.replay(10, 1_000), counts)
            self.assertEqual(stream.replay(20, 1_000, False)["missed"], 18)
            self.assertEqual(replay.summarize([stream.replay(10, 3)])["tokens"], stream.tokens)
            self.assertTrue(set(replay.TRAIN).isdisjoint(replay.HELD))


class Supervision(Base):
    def monitor(self, client=None):
        return project_watch.Supervisor(self.root, allowed=["fees.py"], review_history=True,
                                        client=self.fail, register_client=client or Scripted(([], [])))

    def finish(self, monitor):
        end = time.monotonic() + 5
        while monitor.register_messages.empty() and time.monotonic() < end:
            time.sleep(0.01)
        self.assertFalse(monitor.register_messages.empty())
        monitor.scan(start_jobs=False)

    def test_score_visible_off_by_default_enabled_once_and_reset(self):
        self.say("Go back to the original loan history.")
        monitor = self.monitor(Scripted(([], [dict(message="M1", question="How long?")])))
        monitor.scan(start_jobs=False)
        self.assertIsNone(drift.DRIFT_THRESHOLD)
        self.assertIsNone(monitor.next_job("register"))
        panel = next(row for row in project_watch.coverage(monitor.latest) if row["key"] == "register")
        self.assertIn("drift score", panel["detail"])
        self.assertIn("revert phrase in M1", panel["detail"])
        with patch.object(drift, "DRIFT_THRESHOLD", 3):
            monitor.scan()
            self.finish(monitor)
            self.assertEqual(monitor.drift["score"], 0)
            self.assertIn("revert phrase in M1", monitor.register_state["last"]["trigger"])
            self.say("What about this?")
            monitor.scan(start_jobs=False)
            self.assertEqual(monitor.drift["signals"], {"unclear": 1})
            self.assertEqual(len([j for j in monitor.jobs if j["kind"] == "register"]), 1)

    def test_backstops_and_no_duplicate(self):
        monitor = self.monitor()
        monitor.handoffs_archived = 8
        monitor.scan(start_jobs=False)
        monitor.scan(start_jobs=False)
        self.assertEqual([j["reason"] for j in monitor.jobs if j["kind"] == "register"],
                         ["8 handoffs since the last check"])
        for i in range(30):
            self.say(f"Thanks {i}")
        monitor.jobs.clear()
        monitor.handoffs_archived = 0
        monitor.register_count = (0, 0, 0)
        monitor.scan(start_jobs=False)
        self.assertEqual(monitor.next_job("register")["reason"], "30 new owner messages")

    def test_warning_sources_and_restart(self):
        self.say("Hello.")
        monitor = self.monitor()
        with self.session.db:
            for kind, data in [("response", dict(state="rejected")), ("repair", dict(action="dispute")),
                               ("repair", dict(action="acknowledge"))]:
                self.session.event(1, kind, json.dumps(data))
        project_watch.save_json(monitor.dismiss_path, dict(id="d1", findings=["F1"]))
        (monitor.folder / "acceptance-log.jsonl").write_text(json.dumps(dict(
            decision="accept", override=True, evidence=dict(findings=[{}]))) + "\n")
        monitor.scan(start_jobs=False)
        self.assertEqual(monitor.drift["signals"], {"dispute": 4})
        monitor.enqueue_register(monitor.revision, "owner request")
        monitor.scan()
        self.finish(monitor)
        resumed = self.monitor()
        resumed.scan(start_jobs=False)
        self.assertEqual(resumed.drift["score"], 0)

    def review(self, monitor, quotes=(), corrections=(), stale=False):
        result = project_review.ReviewResult([dict(rule="C1", path="fees.py", message=f"Check {q}", quote=q)
                                              for q in quotes], set(), set(), corrections=list(corrections))
        job = monitor.enqueue("review", "stale" if stale else monitor.revision, "test")
        monitor.flight = job, {}, {}, time.monotonic()
        monitor.messages.put((True, result))
        monitor.scan(start_jobs=False)

    def test_staircase_report_before_dispatch_and_inflight_carry(self):
        self.say("Keep loan history.")
        monitor = self.monitor()
        monitor.scan(start_jobs=False)
        self.review(monitor, ["one", "one"])
        self.review(monitor)
        self.review(monitor, ["one", "two"])
        self.assertIsNone(monitor.next_job("register"))
        resumed = self.monitor()
        self.review(resumed, ["three"])
        self.assertEqual(resumed.register_status()["overview"]["steps"], [1, 3, 4])
        job = resumed.next_job("register")
        self.assertEqual(job["overview"]["count"], 3)
        self.assertEqual(len(job["overview"]["groups"]), 1)
        self.assertFalse(resumed.register_client.requests)
        resumed.scan()
        self.finish(resumed)
        self.assertEqual(resumed.register_status()["overview"]["steps"], [])
        self.assertEqual(resumed.register_state["last"]["overview"]["count"], 3)
        more = drift.overview(monitor.overview, [dict(id="new", rule="C2", path="b", message="review")], [])
        self.assertEqual(drift.remaining(more, 3)["items"][0]["review"], 1)

    def test_stale_review_and_local_finding_have_no_step(self):
        monitor = self.monitor()
        monitor.scan(start_jobs=False)
        monitor.add_finding(dict(rule="Protected path", path="fees.py", message="local"), {}, monitor.revision)
        self.review(monitor, ["old"], stale=True)
        self.assertEqual(monitor.register_status()["overview"]["steps"], [])

    def test_plan_change_drops_previous_reviews_even_after_restart(self):
        self.say("Keep loan history.")
        monitor = self.monitor()
        monitor.scan(start_jobs=False)
        self.review(monitor, ["one", "two", "three"])
        self.assertIsNotNone(monitor.next_job("register"))
        plan = dict(self.plan, version=2, vision="New loan desk")
        self.session.approve(plan, mission.digest(plan))
        resumed = self.monitor()
        resumed.scan(start_jobs=False)
        self.assertIsNone(resumed.next_job("register"))
        self.assertEqual(resumed.register_status()["overview"]["steps"], [])

    def test_failed_check_pauses_until_manual_retry_without_delaying_other_reviews(self):
        self.say("Keep loan history.")
        monitor = self.monitor()
        monitor.handoffs_archived = 8
        with patch.object(project_watch.register_check, "check", side_effect=ValueError("budget exhausted")):
            monitor.scan()
            self.finish(monitor)
        self.assertEqual(monitor.retry_after, 0)
        resumed = self.monitor()
        resumed.scan()
        self.assertIsNone(resumed.register_flight)
        self.assertIsNone(resumed.next_job("register"))
        self.assertIn("budget exhausted", resumed.register_status()["error"])
        project_watch.save_json(resumed.request_path, dict(id="retry", register=True))
        resumed.scan()
        self.finish(resumed)
        self.assertIsNone(resumed.register_status()["error"])
        self.assertEqual(len(resumed.register_client.requests), 1)

    def test_revoking_sharing_during_a_check_prevents_retry_and_proposal(self):
        self.say("Grace is 3 days.")
        started, release = threading.Event(), threading.Event()
        scripted = Scripted(([fix("M1", "Grace is 3 days", "Grace is 3 days.", rule="grace")], []))

        def delayed(*args, **kwargs):
            started.set()
            release.wait(5)
            return scripted(*args, **kwargs)

        monitor = self.monitor(delayed)
        monitor.handoffs_archived = 8
        monitor.scan()
        self.assertTrue(started.wait(5))
        monitor.settings_path = monitor.folder / "settings.json"
        project_watch.save_json(monitor.settings_path, dict(id="off", settings={}))
        monitor.scan(start_jobs=False)
        release.set()
        self.finish(monitor)
        self.assertEqual(project_amendment.proposals(self.session), [])
        self.assertIsNone(monitor.next_job("register"))
        self.assertNotIn("through", monitor.register_state)

    def test_deviation_only_prompts_register_and_approval_stays_manual(self):
        self.say("Grace is 3 days.")
        monitor = self.monitor(Scripted(([fix("M1", "Grace is 3 days", "Grace is 3 days.", rule="grace")], [])))
        monitor.scan(start_jobs=False)
        row = dict(seq=1, obligation="M:fees", quote="Grace is 3 days", implication="Recheck overdue dates.")
        self.review(monitor, corrections=[dict(row, verdict="aligned")])
        self.assertIsNone(monitor.next_job("register"))
        self.review(monitor, corrections=[dict(row, obligation="C1", verdict="deviation", suggestion="Allow grace.")])
        self.assertIn("Correction from User", monitor.next_job("register")["reason"])
        monitor.scan()
        self.finish(monitor)
        [proposal] = project_amendment.proposals(self.session)
        self.assertEqual(proposal["state"], "pending")
        self.assertEqual([item["seq"] for item in proposal["impacts"]], [1])
        self.assertEqual(self.session.plan(), self.plan)

    def test_focused_review_requires_owner_quote_and_traces_dependencies(self):
        outcome = dict(id="o", statement="Accurate balances", success="Agrees with the ledger")
        plan = dict(self.plan, outcomes=[outcome], milestones=[*self.plan["milestones"],
                    dict(self.plan["milestones"][0], id="billing", requires=["fees"], outcomes=["o"])])
        item = dict(id="H3", quote="Allow grace", obligation="M:fees")
        history = [dict(id="H3", text="Allow grace please.", event="UserPromptSubmit"),
                   dict(id="H4", text="Allow grace", event="Stop")]
        def review(messages, **options):
            if messages[0]["content"] == project_review.IMPACT_ROLE:
                packet = json.loads(messages[1]["content"])
                self.assertIn("billing", str(packet["milestones"]))
                self.assertIn("ledger", str(packet["candidates"]))
                self.assertEqual(options["response_format"], project_review.IMPACT_FORMAT)
                return Reply(text=json.dumps(dict(impacts=[dict(number=1, verdict="deviation",
                    implication="Billing must start later.", suggestion="Add a grace period.")])))
            return Reply(text=json.dumps(dict(findings=[], corrections=[
                item, item, dict(item, quote="invented"), dict(item, id="H4"), dict(item, obligation="M:fake")])))
        result = project_review.review(self.root, plan, {}, {}, ["*"], review, history=history, corrections_after=2)
        [change] = result.corrections
        self.assertEqual(change["milestones"], ["billing", "fees"])
        self.assertEqual(change["verdict"], "deviation")
        self.assertEqual(project_review.review(self.root, plan, {}, {}, ["*"], review,
                                               history=history, corrections_after=3).corrections, [])
