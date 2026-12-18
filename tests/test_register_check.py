"""The whole-record check corrects the register only where the conversation supports it, and waits for the owner."""
import json
from pathlib import Path
import time
import unittest
from unittest.mock import patch

from eye import (mission, project_amendment, project_app, project_files, project_watch, register_build, register_check,
                 registry, watch_feed)
from eye.llm_api import Reply
from eye.project_review import IncompleteSavantResponse
from tests import outside


def fix(message, quote, text, *, action="set", rule="late-fee", reason="", **fields):
    return dict(dict(action=action, rule=rule, text=text, scope=["*"], message=message, quote=quote, context="",
                     target="", keeps_exceptions=True, reason=reason), **fields)


class Scripted:
    def __init__(self, *answers):
        self.answers, self.requests = list(answers), []

    def __call__(self, messages, **options):
        self.requests.append(dict(messages=messages, **options))
        corrections, unclear = self.answers.pop(0)
        return Reply(text=json.dumps(dict(corrections=corrections, unclear=unclear)))


def said(*texts):
    return [dict(id=f"M{n}", seq=n, who="agent" if text.startswith("AGENT ") else "owner", text=text)
            for n, text in enumerate(texts, 1)]


def book(*texts):
    return registry.validate(dict(project="desk", entries=[
        dict(id=f"REQ-{n}", seq=n, rule=rule, kind="requirement", text=text, authority="human",
             source=f"event:{n}", scope=["*"], supersedes=[]) for n, (rule, text) in enumerate(texts, 1)]))


class Correct(unittest.TestCase):
    def test_an_outdated_rule_is_replaced_and_the_reason_kept(self):
        messages = said("The late fee is 50 cents a day.", "AGENT ok", "Make the late fee 60 cents a day.")
        client = Scripted(([fix("M3", "late fee 60 cents a day", "The late fee is 60 cents a day.",
                                reason="The register still says 50.")], []))
        grown, made, unclear = register_check.correct(book(("late-fee", "The late fee is 50 cents a day.")),
                                                      messages, client)
        state = registry.resolve(grown, "late-fee", at=registry.boundary(grown))
        self.assertEqual(state["entries"], ["DEC-1"])
        self.assertEqual(made, [dict(entry="DEC-1", rule="late-fee", text="The late fee is 60 cents a day.",
                                     reason="The register still says 50.")])
        self.assertEqual(unclear, [])
        self.assertEqual(client.requests[0]["response_format"]["json_schema"]["name"], "register_corrections")
        packet = json.loads(client.requests[0]["messages"][1]["content"])
        self.assertEqual([row["id"] for row in packet["register"]], ["REQ-1"])

    def test_an_agent_proposal_or_an_invented_value_never_becomes_a_rule(self):
        messages = said("AGENT Shall I raise the fee to 90 cents?", "No, leave it.")
        records = book(("late-fee", "The late fee is 50 cents a day."))
        bad = [fix("M1", "raise the fee to 90 cents", "The late fee is 90 cents a day."),
               fix("M2", "No, leave it", "The late fee is 70 cents a day.")]
        client = Scripted((bad, []), (bad, []))
        grown, made, unclear = register_check.correct(records, messages, client)
        self.assertEqual((grown, made), (records, []))
        self.assertEqual(len(client.requests), 2)
        self.assertEqual(len(unclear), 2)
        self.assertTrue(all(item["question"].startswith("Not added:") for item in unclear))

    def test_an_answer_cut_off_by_its_limit_is_asked_again_once(self):
        cut = Reply(text="", finish="length")
        calls = []

        def client(messages, **options):
            calls.append(1)
            if len(calls) == 1:
                raise IncompleteSavantResponse(cut, 10)
            return Reply(text=json.dumps(dict(corrections=[], unclear=[])))
        records = book(("late-fee", "The late fee is 50 cents a day."))
        self.assertEqual(register_check.correct(records, said("Hello."), client)[0], records)
        self.assertEqual(len(calls), 2)

        def always(messages, **options):
            raise IncompleteSavantResponse(cut, 10)
        with self.assertRaises(IncompleteSavantResponse):
            register_check.correct(records, said("Hello."), always)

    def test_every_owner_message_is_kept_and_the_oldest_agent_replies_go_first(self):
        messages = said("Rule one.", "AGENT " + "a" * 4000, "Rule two.", "AGENT " + "b" * 4000)
        chosen, left, used = register_check.fit(messages, tokens=1_500)
        self.assertEqual([row["id"] for row in chosen], ["M1", "M3", "M4"])
        self.assertEqual(left, 1)
        self.assertLessEqual(used, 1_500)


class Base(unittest.TestCase):
    def setUp(self):
        folder = outside.folder()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / "desk"
        self.root.mkdir(parents=True)
        project_files.git(self.root, "init", "-q")
        project_files.exclude_state(self.root)
        self.plan = dict(version=1, vision="Loan desk", constraints=["Keep loan history."], milestones=[
            dict(id="fees", title="Fees", owner="a", requires=[], checks=[], goal="Fees.", files=["fees.py"],
                 commands=[dict(argv=["true"], inputs=["fees.py"])])],
            policy=dict(check_hashes={}, pause_tasks=[], review_microusd=100_000))
        self.session = self.enterContext(mission.project(self.root, create=True))
        self.session.approve(self.plan, mission.digest(self.plan))

    def say(self, text, event="UserPromptSubmit"):
        field = "prompt" if event == "UserPromptSubmit" else "last_assistant_message"
        watch_feed.record(self.root / ".eye/watch.sqlite", dict(session="s", event=event, agent="parent",
                                                              received_at=1.0, data={field: text}), None)



class Project(Base):
    def test_owner_messages_over_limit_do_not_send_or_advance_the_cursor(self):
        self.say("Keep the full loan history.")
        client = Scripted()
        with self.assertRaisesRegex(ValueError, "Owner messages alone"):
            register_check.check(self.session, client, ["*"], tokens=1)
        self.assertEqual(client.requests, [])
        self.assertEqual(register_build.progress(self.session), (0, None))

    def test_a_correction_waits_for_the_owner_and_the_rolling_build_continues_after_it(self):
        self.say("Grace is 3 days.")
        self.say("Noted.", "Stop")
        self.say("Change of plan: grace is 5 days.")
        client = Scripted(([fix("M1", "Grace is 3 days", "Grace is 3 days.", rule="grace"),
                            fix("M3", "grace is 5 days", "Grace is 5 days.", rule="grace",
                                reason="Missing.")], []))
        result = register_check.check(self.session, client, ["*"], trigger="owner request")
        self.assertEqual(self.session.plan(), self.plan)
        self.assertEqual((result["owner_messages"], result["through"], len(result["corrections"])), (2, 3, 2))
        [row] = project_amendment.proposals(self.session)
        self.assertEqual(row["state"], "pending")
        self.assertIn("Whole-record check (owner request) read 2 owner messages", row["rationale"])
        self.assertEqual(register_build.progress(self.session), (3, result["proposal"]))
        self.assertEqual(register_check.history(self.session)[0]["proposal"], result["proposal"])
        proposal = project_amendment.load(self.session, result["proposal"])
        self.session.approve(proposal, result["proposal"])
        grown = self.session.plan()["registry"]
        self.assertEqual(registry.resolve(grown, "grace", at=registry.boundary(grown))["entries"], ["DEC-1"])

    def test_a_register_that_matches_is_left_alone(self):
        self.say("Grace is 3 days.")
        result = register_check.check(self.session, Scripted(([], [])), ["*"])
        self.assertIsNone(result["proposal"])
        self.assertEqual(project_amendment.proposals(self.session), [])
        self.assertEqual(register_check.history(self.session)[0]["corrections"], [])


class Supervised(Base):
    def finish(self, monitor):
        end = time.monotonic() + 5
        while monitor.register_messages.empty() and time.monotonic() < end:
            time.sleep(0.01)
        monitor.scan(start_jobs=False)

    def test_an_owner_request_runs_once_and_the_panel_says_what_it_found(self):
        self.say("Grace is 3 days.")
        client = Scripted(([fix("M1", "Grace is 3 days", "Grace is 3 days.", rule="grace")], []))
        monitor = project_watch.Supervisor(self.root, allowed=["fees.py"], review_history=True,
                                           register_client=client)
        monitor.scan()
        self.assertEqual(client.requests, [], "nothing is sent before it is due or requested")
        status = monitor.latest["register_check"]
        self.assertEqual((status["enabled"], status["messages_left"]), (True, project_watch.REGISTER_PROMPTS - 1))
        project_watch.save_json(self.root / ".eye/review-request.json", {"id": "r1", "register": True})
        monitor.scan()
        self.finish(monitor)
        [job] = [job for job in monitor.jobs if job["kind"] == "register"]
        self.assertEqual((job["state"], job["reason"]), ("completed", "owner request"))
        last = monitor.latest["register_check"]["last"]
        self.assertEqual((last["corrections"], last["rules"]), (1, ["grace"]))
        self.assertEqual(project_amendment.proposals(self.session)[0]["state"], "pending")
        monitor.scan()
        self.assertEqual(len(client.requests), 1, "the same request is not run twice")
        rows = {row["key"]: row for row in project_watch.coverage(monitor.latest, dict(
            version=1, register=dict(rules=1), remaining=50_000, limit=100_000))}
        self.assertTrue(rows["register"]["on"])
        self.assertIn("found 1 difference(s)", rows["register"]["detail"])
        self.assertFalse(rows["errors"]["on"])
        self.assertEqual(rows["budget"]["detail"], "$0.05 left of $0.10")

    def test_enough_new_owner_messages_start_a_check_by_themselves(self):
        for n in range(3):
            self.say(f"Note {n}.")
        client = Scripted(([], []))
        with patch.object(project_watch, "REGISTER_PROMPTS", 3):
            monitor = project_watch.Supervisor(self.root, allowed=["fees.py"], review_history=True,
                                               register_client=client)
            monitor.scan()
            self.finish(monitor)
        [job] = [job for job in monitor.jobs if job["kind"] == "register"]
        self.assertEqual((job["reason"], job["state"]), ("3 new owner messages", "completed"))
        self.assertEqual(monitor.register_state["through"], 3)

    def test_off_says_why_and_a_request_is_refused(self):
        monitor = project_watch.Supervisor(self.root, allowed=["fees.py"], review_history=False)
        monitor.scan()
        row = {row["key"]: row for row in project_watch.coverage(monitor.latest)}["register"]
        self.assertFalse(row["on"])
        self.assertIn("needs Savant review with related conversations", row["detail"])
        with self.assertRaisesRegex(ValueError, "Enable Savant review|Turn on the whole-record"):
            project_app.queue_review(self.root, register=True)


if __name__ == "__main__":
    unittest.main()
