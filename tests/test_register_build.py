"""A drafted register holds only what the owner said, and changes nothing until they approve it."""
import json
from pathlib import Path
import unittest

from eye import (mission, project_advice, project_amendment, project_files, project_live, register_build, registry,
                 watch_feed)
from eye.llm_api import Reply
from eye.project_review import IncompleteSavantResponse
from tests import outside

FILE = "settings/fees.json"


def decision(message, quote, text, *, action="set", rule="late-fee", scope=("*",), **fields):
    return dict(dict(action=action, rule=rule, text=text, scope=list(scope), message=message, quote=quote,
                     context="", target="", keeps_exceptions=True), **fields)


class Scripted:
    def __init__(self, *answers):
        self.answers, self.requests = list(answers), []

    def __call__(self, messages, **options):
        self.requests.append(messages)
        decisions, unclear = self.answers.pop(0)
        return Reply(text=json.dumps(dict(decisions=decisions, unclear=unclear)))


def said(*texts):
    return [dict(id=f"M{n}", seq=n, who="agent" if text.startswith("AGENT ") else "owner", text=text)
            for n, text in enumerate(texts, 1)]


def empty():
    return dict(project="desk", entries=[])


class Rules(unittest.TestCase):
    def build(self, records, messages, *decisions, unclear=()):
        return register_build.draft(records, messages, Scripted((list(decisions), list(unclear))), owners=99)

    def refused(self, messages, item, records=None):
        client = Scripted(([item], []), ([item], []))
        records = records or empty()
        grown, unclear = register_build.draft(records, messages, client)
        self.assertEqual(grown, records)
        self.assertEqual(len(client.requests), 2)
        return unclear[0]["question"]

    def test_a_change_replaces_the_rule_and_keeps_its_history(self):
        messages = said("Late fee is 50 cents a day.", "Make that 60 cents.")
        records, unclear = self.build(empty(), messages,
                                      decision("M1", "50 cents a day", "The late fee is 50 cents a day."),
                                      decision("M2", "Make that 60 cents", "The late fee is 60 cents a day."))
        self.assertEqual([(item["id"], item["supersedes"]) for item in records["entries"]],
                         [("REQ-1", []), ("DEC-1", ["REQ-1"])])
        self.assertEqual(registry.resolve(records, "late-fee", at=2)["entries"], ["DEC-1"])
        self.assertEqual(records["entries"][1]["source"], 'event:2 "Make that 60 cents"')
        self.assertEqual(unclear, [])

    def test_an_agent_cannot_decide_and_a_quote_must_be_real(self):
        messages = said("Go on.", "AGENT I decided to use Redis.")
        self.assertIn("owner message", self.refused(messages, decision("M2", "use Redis", "Use Redis.")))
        self.assertIn("exactly as", self.refused(messages, decision("M1", "use Redis", "Use Redis.")))

    def test_a_one_letter_answer_can_be_quoted_but_a_stray_letter_cannot(self):
        messages = said("AGENT Jump height: A) 2 tiles, B) 3 tiles?", "B", "Build it.")
        item = decision("M2", "B", "The jump height is 3 tiles.", rule="jump", context="M1")
        records, _ = self.build(empty(), messages, item)
        self.assertEqual(len(records["entries"]), 1)
        self.assertIn("exactly as", self.refused(messages, dict(item, message="M3")))

    def test_a_value_nobody_wrote_is_refused_but_words_and_context_count(self):
        messages = said("Give them two days.", "AGENT Option B caps it at 1000 cents.", "Take B.")
        self.assertIn("nobody wrote 3", self.refused(messages, decision("M1", "two days", "Grace is 3 days.")))
        self.assertIn("nobody wrote 1000", self.refused(messages, decision("M3", "Take B", "The cap is 1000 cents.")))
        records, _ = self.build(empty(), messages, decision("M1", "two days", "Grace is 2 days.", rule="grace"),
                                decision("M3", "Take B", "The cap is 1000 cents.", rule="cap", context="M2"))
        self.assertEqual(len(records["entries"]), 2)

    def test_placeholders_or_weakened_quotes_cannot_replace_rules(self):
        messages = said("Only seniors pay 50 cents.")
        records, _ = self.build(empty(), messages, decision("M1", messages[0]["text"], messages[0]["text"]))
        for text in ("Unclear.", "[TBD]", "?", "Unknown"):
            self.assertIn("placeholder", self.refused(said("Change it."), decision("M1", "Change it", text), records))
        weak = decision("M1", "Only seniors pay 50 cents", "Seniors pay 50 cents.")
        self.assertIn("preserve", self.refused(messages, weak))
        self.assertEqual(len(records["entries"]), 1)

    def test_replacing_a_value_named_in_an_exception_requires_clarification(self):
        records, _ = self.build(empty(), said("Charge 50 cents.", "Waive the 50 cents for seniors."),
                                decision("M1", "Charge 50 cents", "Charge 50 cents."),
                                decision("M2", "Waive the 50 cents", "Waive the 50 cents for seniors.", action="exception"))
        change = decision("M1", "Charge 60 cents", "Charge 60 cents.")
        self.assertIn("EXC-1", self.refused(said("Charge 60 cents."), change, records))
        self.assertEqual(len(records["entries"]), 2)

    def test_a_replacement_carries_exceptions_unless_the_owner_ended_them(self):
        messages = said("Fee is 50 cents.", "Seniors pay nothing.", "Fee is 60 cents.", "Fee is 70 cents for all.")
        first = [decision("M1", "Fee is 50 cents", "The fee is 50 cents."),
                 decision("M2", "Seniors pay nothing", "Seniors pay no fee.", action="exception"),
                 decision("M3", "Fee is 60 cents", "The fee is 60 cents.")]
        records, _ = self.build(empty(), messages, *first)
        entries, exceptions = register_build.live(records, "late-fee")
        self.assertEqual([item["text"] for item in entries + exceptions],
                         ["The fee is 60 cents.", "Seniors pay no fee."])
        records, _ = self.build(empty(), messages, *first, decision(
            "M4", "70 cents for all", "Everyone pays a fee of 70 cents.", keeps_exceptions=False))
        self.assertEqual(register_build.live(records, "late-fee")[1], [])

    def test_a_setting_moved_to_its_file_stops_governing_everywhere_else(self):
        messages = said("Two grace days. Seniors get 9.", "Make it 3.")
        records, _ = self.build(
            empty(), messages, decision("M1", "Two grace days", "Grace is 2 days."),
            decision("M1", "Seniors get 9", "Seniors get 9 days.", action="exception"),
            decision("M2", "Make it 3", 'Set "grace_days": 3.', scope=[FILE]))
        entries, exceptions = register_build.live(records, "late-fee")
        self.assertEqual([item["text"] for item in entries if item["kind"] != "rescission"], ['Set "grace_days": 3.'])
        self.assertEqual([(item["text"], item["scope"]) for item in exceptions], [("Seniors get 9 days.", [FILE])])
        self.assertEqual(registry.resolve(records, "late-fee", at=registry.boundary(records))["status"], "rescinded")

    def test_withdrawing_ending_and_deciding_again(self):
        messages = said("Fee is 50 cents.", "Seniors pay nothing.", "Seniors pay too.", "Drop the fee.", "Fee is back.")
        records, _ = self.build(
            empty(), messages, decision("M1", "Fee is 50 cents", "The fee is 50 cents."),
            decision("M2", "Seniors pay nothing", "Seniors pay no fee.", action="exception"),
            decision("M3", "Seniors pay too", "Seniors pay the fee.", action="end_exception", target="EXC-1"))
        self.assertEqual([item["id"] for item in sum(register_build.live(records, "late-fee"), [])], ["REQ-1"])
        records, _ = self.build(records, messages, decision("M4", "Drop the fee", "No late fee.", action="withdraw"))
        self.assertEqual(registry.resolve(records, "late-fee", at=registry.boundary(records))["status"], "rescinded")
        records, _ = self.build(records, messages, decision("M5", "Fee is back", "The fee is 50 cents."))
        self.assertEqual(registry.resolve(records, "late-fee", at=registry.boundary(records))["status"], "active")

    def test_a_refused_decision_is_corrected_once_or_shown_to_the_owner(self):
        messages = said("Fee is 50 cents.")
        client = Scripted(([decision("M1", "Fee is 50 cents", "The fee is 5 euros.")], []),
                          ([decision("M1", "Fee is 50 cents", "The fee is 50 cents.")], []))
        records, unclear = register_build.draft(empty(), messages, client)
        self.assertEqual((len(records["entries"]), unclear), (1, []))
        self.assertIn("nobody wrote 5", client.requests[1][-1]["content"])

    def test_a_part_savant_cannot_finish_is_split_and_then_reported(self):
        def client(messages, **options):
            rows = json.loads(messages[1]["content"])["messages"]
            owners = [row["id"] for row in rows if row["who"] == "owner"]
            if len(owners) > 1 or owners == ["M2"]:
                raise IncompleteSavantResponse(Reply(text="", finish=self.finish), 9)
            return Reply(text=json.dumps(dict(decisions=[decision(owners[0], "Use", f"Use {owners[0]}.",
                                                                  rule=owners[0].lower())], unclear=[])))
        self.finish = "length"
        records, unclear = register_build.draft(empty(), said("Use 1.", "Long.", "Use 3."), client)
        self.assertEqual([item["rule"] for item in records["entries"]], ["m1", "m3"])
        self.assertEqual([item["event"] for item in unclear], [2])
        self.finish = None
        with self.assertRaises(IncompleteSavantResponse):
            register_build.draft(empty(), said("Use 1.", "Long."), client)

    def test_parts_keep_order_and_the_question_a_short_reply_answers(self):
        messages = said("Start.", "AGENT A or B?", "B.", "AGENT Done.", "Thanks.")
        parts = list(register_build.chunks(messages, owners=1))
        self.assertEqual([[row["id"] for row in part] for part in parts],
                         [["M1", "M2"], ["M2", "M3", "M4"], ["M4", "M5"]])
        self.assertEqual(list(register_build.chunks(said("AGENT Hello."))), [])


class Project(unittest.TestCase):
    def setUp(self):
        folder = outside.folder()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / "desk"
        (self.root / "settings").mkdir(parents=True)
        (self.root / FILE).write_text('{"grace_days": 2}\n')
        (self.root / "private.txt").write_text("x\n")
        project_files.git(self.root, "init", "-q")
        project_files.exclude_state(self.root)
        self.plan = dict(version=1, vision="Loan desk", constraints=["Keep loan history."], milestones=[
            dict(id="fees", title="Fees", owner="a", requires=[], checks=[], goal="Fees.", files=[FILE, "other.json"],
                 commands=[dict(argv=["true"], inputs=[FILE])])],
            policy=dict(check_hashes={}, pause_tasks=[], review_microusd=100_000))
        self.session = self.enterContext(mission.project(self.root, create=True))
        self.session.approve(self.plan, mission.digest(self.plan))

    def say(self, text, event="UserPromptSubmit", agent="parent"):
        field = "prompt" if event == "UserPromptSubmit" else "last_assistant_message"
        watch_feed.record(self.root / ".eye/watch.sqlite", dict(session="s", event=event, agent=agent,
                                                              received_at=1.0, data={field: text}), None)

    def propose(self, *answers):
        self.client = Scripted(*answers)
        return register_build.propose(self.session, self.client, ["settings/"])

    def sent(self):
        return [row["text"] for row in json.loads(self.client.requests[0][1]["content"])["messages"]]

    def test_a_draft_waits_for_approval_then_feeds_the_fast_check(self):
        self.say("Use 3 grace days.")
        self.say("I am a worker, use 9.", agent="worker-1")
        self.say("Never mind private.txt, use 5.")
        text = 'Set "grace_days": 3.'
        result = self.propose(([decision("M1", "3 grace days", text, rule="grace", scope=[FILE])], []))
        self.assertEqual(self.sent(), ["Use 3 grace days."])
        self.assertEqual((result["withheld"], [item["id"] for item in result["added"]]), (1, ["REQ-2"]))
        self.assertEqual(self.session.plan(), self.plan)
        [row] = project_amendment.proposals(self.session)
        self.assertEqual(row["state"], "pending")
        self.assertIn('event:1 "3 grace days"', row["rationale"])
        proposal = project_amendment.load(self.session, result["proposal"])
        self.session.approve(proposal, result["proposal"])
        self.assertEqual([item["text"] for item in self.session.plan()["registry"]["entries"]],
                         ["Keep loan history.", text])
        [rule] = project_live.plan_rules(self.session.plan())
        self.assertEqual((rule["path"], rule["rule"], rule["since"]), (FILE, "REQ-2", 1))
        wrong = '{"grace_days": 4}'
        check = lambda *prompts: project_live.exact_checks(self.root, FILE, [rule], wrong, list(prompts))
        self.assertEqual(check((1, "Use 3 grace days."))[0][1], "drift")
        self.assertEqual(check((1, "Use 3 grace days."), (7, "Is grace_days right?")), [])

    def test_a_warning_names_the_rule_the_owner_and_their_words(self):
        self.say("Use 3 grace days.")
        self.say("Sorry, 4 grace days.")
        result = self.propose(([
            decision("M1", "Use 3 grace days", 'Set "grace_days": 3.', rule="grace", scope=[FILE]),
            decision("M2", "Sorry, 4 grace days", 'Set "grace_days": 4.', rule="grace", scope=[FILE])], []))
        self.session.approve(project_amendment.load(self.session, result["proposal"]), result["proposal"])
        with watch_feed.journal(self.root / ".eye/watch.sqlite") as db:
            basis = project_advice.authority(self.session, db, "DEC-1")
            self.assertIn("Rule DEC-1 in plan v2, approved by the project owner on ", basis)
            self.assertIn('The owner\'s words on 1970-01-01 at 00:00 UTC: "Sorry, 4 grace days".', basis)
            self.assertIn('It replaced: "Set \\"grace_days\\": 3.".', basis)
            # A quote the journal does not hold is never presented as the owner's.
            db.execute("DELETE FROM events WHERE seq=2")
            self.assertNotIn("owner's words", project_advice.authority(self.session, db, "DEC-1"))
            self.assertIn("Keep loan history.", project_advice.authority(self.session, db, "REQ-1"))
            self.assertEqual(project_advice.authority(self.session, db, "DEC-9"), "")

    def test_the_next_draft_carries_the_unanswered_one_and_reads_only_new_messages(self):
        self.say("Use 3 grace days.")
        first = self.propose(([decision("M1", "3 grace days", "Grace is 3 days.", rule="grace")], []))
        self.say("Cap it at 1000.")
        second = self.propose(([decision("M2", "Cap it at 1000", "The fee cap is 1000.", rule="cap")], []))
        self.assertNotIn("Replaces", project_amendment.proposals(self.session)[-1]["rationale"])
        self.assertEqual(self.sent(), ["Cap it at 1000."])
        self.assertEqual([item["id"] for item in second["added"]], ["REQ-2", "REQ-3"])
        states = {row["proposal"]: row["state"] for row in project_amendment.proposals(self.session)}
        self.assertEqual((states[first["proposal"]], states[second["proposal"]]), ("superseded", "pending"))
        self.assertEqual(register_build.progress(self.session), (2, second["proposal"]))
        project_amendment.decline(self.session, second["proposal"])
        self.assertEqual(register_build.progress(self.session), (2, None))

    def test_the_owner_sees_the_wording_a_draft_replaces(self):
        self.say("Use 3 grace days. Sorry, 4.")
        self.propose(([decision("M1", "3 grace days", "Grace is 3 days.", rule="grace"),
                       decision("M1", "Sorry, 4", "Grace is 4 days.", rule="grace")], []))
        [row] = project_amendment.proposals(self.session)
        self.assertIn("Replaces REQ-2: Grace is 3 days.", row["rationale"])

    def test_messages_behind_a_lost_draft_are_read_again(self):
        self.say("Use 3 grace days.")
        self.propose(([decision("M1", "3 grace days", "Grace is 3 days.", rule="grace")], []))
        other = dict(self.plan, version=2, vision="Tool desk")
        self.session.approve(other, mission.digest(other))
        self.assertEqual(register_build.progress(self.session), (0, None))

    def test_a_conversation_without_decisions_is_not_read_twice(self):
        self.say("How is it going?")
        result = self.propose(([], []))
        self.assertIsNone(result["proposal"])
        self.assertEqual(register_build.progress(self.session), (1, None))


if __name__ == "__main__":
    unittest.main()
