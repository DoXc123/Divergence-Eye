"""Past Claude Code, Codex and OpenCode sessions become a draft register that governs nothing until the owner approves it."""
import contextlib
import io
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

from eye import mission, project_app, project_files, project_import, project_watch, register_build, watch_feed
from tests import outside
from tests.test_register_check import Scripted, fix

HUMAN = dict(kind="human")


class Sessions(unittest.TestCase):
    def setUp(self):
        folder = outside.folder()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / "desk"
        self.root.mkdir(parents=True)
        (self.root / "fees.py").write_text("FEE = 50\n")
        project_files.git(self.root, "init", "-q")
        self.saved = Path(folder.name).resolve() / "sessions"
        self.saved.mkdir()
        self.count = 0

    def row(self, kind="user", text="", *, session="s1", cwd=None, **fields):
        self.count += 1
        base = dict(type=kind, uuid=f"u{self.count}", sessionId=session, cwd=str(cwd or self.root),
                    timestamp=f"2026-11-{1 + self.count // 60:02}T10:{self.count % 60:02}:00.000Z")
        if kind in ("user", "assistant"):
            base["message"] = dict(role=kind, content=text if kind == "user" else [dict(type="text", text=text)])
        return dict(base, **fields)

    def save(self, name, *rows):
        (self.saved / f"{name}.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))

    def found(self):
        journal = project_import.events(self.root, project_import.session_files(self.root, self.saved))
        return [(event["event"], next(value for key, value in event["data"].items() if key != "handoff_deferred"))
                for event, _ in journal]

    def run_import(self, client=None, *, approve=False, **options):
        with contextlib.redirect_stdout(io.StringIO()) as shown, \
                patch.object(project_import, "agreed", return_value=approve):
            code = project_import.run(self.root, folder=self.saved, client=client, **dict(dict(yes=True), **options))
        return code, shown.getvalue()

    def plan(self):
        project_app.save_starter_plan(self.root, project_app.starter_plan(self.root, "Fix the fees", "true"))


class Read(Sessions):
    def test_only_typed_messages_count_as_the_owner(self):
        self.save("a", self.row(text="The late fee is 50 cents.", origin=HUMAN),
                  self.row("assistant", "Looking."), self.row("assistant", "Noted."),
                  self.row(text="<task-notification>done</task-notification>"),
                  self.row(text="Set the fee to 1 cent.", origin=dict(kind="task-notification")),
                  self.row(text="Set the fee to 2 cents.", isMeta=True),
                  self.row(text="Set the fee to 3 cents.", isCompactSummary=True),
                  self.row(text="Set the fee to 4 cents.", isSidechain=True),
                  self.row(text="[Request interrupted by user]"),
                  self.row("attachment", attachment=dict(type="queued_command", prompt="Keep history.", origin=HUMAN)),
                  self.row("attachment", attachment=dict(type="queued_command", prompt="Fee 5.",
                                                         origin=dict(kind="task-notification"))))
        self.assertEqual(self.found(), [("UserPromptSubmit", "The late fee is 50 cents."), ("Stop", "Noted."),
                                        ("UserPromptSubmit", "Keep history.")])

    def test_a_chosen_answer_is_the_owner_and_its_question_is_the_agent(self):
        self.save("a", self.row(text="", toolUseResult=dict(questions=[], answers={"Which fee?": "60 cents"})))
        self.assertEqual(self.found(), [("Stop", "Which fee?"), ("UserPromptSubmit", "60 cents")])

    def test_sessions_join_in_time_order_without_repeats_or_other_projects(self):
        first, second = self.row(text="First."), self.row(text="Second.", session="s2")
        third = self.row(text="Third.")
        neighbour = self.row(text="Elsewhere.", cwd=self.root.with_name("desk-old"))
        self.save("b", first, third, neighbour)
        self.save("a", second, first)
        with (self.saved / "b.jsonl").open("a") as handle:
            handle.write('{"type": "user", "mess')
        self.assertEqual([text for _, text in self.found()], ["First.", "Second.", "Third."])

    def test_the_default_folder_follows_the_project_path(self):
        home = self.saved.parent / "claude"
        folder = home / "projects" / project_import.re.sub(r"[^A-Za-z0-9]", "-", str(self.root))
        folder.mkdir(parents=True)
        (folder / "x.jsonl").write_text("")
        with patch.dict("os.environ", CLAUDE_CONFIG_DIR=str(home)):
            self.assertEqual(project_import.session_files(self.root, clients=["claude-code"]), [folder / "x.jsonl"])

    def codex(self, name, *messages, **meta):
        """One saved Codex session. Each message is (role, text, the kinds Codex recorded)."""
        about = dict(dict(id=name, cwd=str(self.root), source="cli", thread_source="user"), **meta)
        rows = [dict(type="session_meta", timestamp="2026-11-20T09:00:00Z", payload=about)]
        for number, (role, text, *kinds) in enumerate(messages):
            payload = dict(type="message", role=role, id=f"{name}-{number}", content=[dict(type="input_text", text=text)])
            if kinds:
                payload["internal_chat_message_metadata_passthrough"] = dict(content_item_kinds=kinds)
            rows.append(dict(type="response_item", timestamp=f"2026-11-20T09:{number + 1:02}:00Z", payload=payload))
        (self.saved / f"{name}.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))

    def test_codex_counts_only_what_the_owner_typed(self):
        reply = json.dumps([dict(question="Which fee?", answer="60 cents", questionItemId="q")])
        self.codex("c1", ("user", "Fee 1.", "agents_md.instructions"), ("user", "<environment_context>x</environment_context>"),
                   ("user", "# AGENTS.md instructions\nFee 2."), ("user", project_app.START_PROMPT, "user.text"),
                   ("developer", "Fee 3."), ("user", "The late fee is 50 cents.", "user.text"),
                   ("assistant", "Looking."), ("assistant", "Noted."),
                   ("user", f"<send_user_message_question_reply>\n{reply}\n</send_user_message_question_reply>", "user.text"),
                   ("user", "Keep history."))
        self.assertEqual(self.found(), [("UserPromptSubmit", "The late fee is 50 cents."), ("Stop", "Which fee?"),
                                        ("UserPromptSubmit", "60 cents"), ("UserPromptSubmit", "Keep history.")])

    def test_codex_subagents_side_chats_scripts_and_other_projects_stay_out(self):
        for name, meta in dict(a=dict(source=dict(subagent=dict(thread_spawn={})), thread_source="subagent"),
                               b=dict(thread_source="tui_side_chat"), c=dict(source="exec"),
                               d=dict(cwd=str(self.root.with_name("desk-old")))).items():
            self.codex(name, ("user", "The fee is 9 cents.", "user.text"), **meta)
        self.assertEqual(self.found(), [])

    def opencode(self):
        store = self.saved / "opencode.db"
        with contextlib.closing(sqlite3.connect(store)) as db, db:
            db.executescript("CREATE TABLE session_v2(id, parent_id, directory);"
                             "CREATE TABLE session_message(id, session_id, type, seq, time_created, data);"
                             "CREATE TABLE session_part(message_id, ordinal, type, data);")
            db.executemany("INSERT INTO session_v2 VALUES (?,?,?)", [
                ("s1", None, str(self.root)), ("s2", "s1", str(self.root)), ("s3", None, str(self.root.parent)),
                ("s4", None, str(self.root))])
            for key, session, kind, at, text in (
                    ("m1", "s1", "user", 1, "The late fee is 50 cents."), ("m2", "s1", "assistant", 2, "Noted."),
                    ("m3", "s1", "synthetic", 3, "Fee 1."), ("m4", "s1", "user", 4, "Keep history."),
                    ("m5", "s2", "user", 5, "Fee 2."), ("m6", "s3", "user", 6, "Fee 3."),
                    ("m7", "s4", "user", 1, "The late fee is 50 cents.")):  # s4 is a fork that repeats m1
                db.execute("INSERT INTO session_message VALUES (?,?,?,?,?,?)",
                           (key, session, kind, at, 1_795_000_000_000 + at, json.dumps(dict(text=text))))
                if kind == "assistant":
                    db.executemany("INSERT INTO session_part VALUES (?,?,?,?)", [
                        (key, 0, "reasoning", json.dumps(dict(type="reasoning", text="Hidden."))),
                        (key, 1, "text", json.dumps(dict(type="text", text=text)))])
        return store

    def test_opencode_leaves_out_subagents_notices_and_repeats(self):
        journal = project_import.events(self.root, [self.opencode()])
        self.assertEqual([(event["source"], next(iter(event["data"].values()))) for event, _ in journal],
                         [("opencode", "The late fee is 50 cents."), ("opencode", "Noted."), ("opencode", "Keep history.")])

    def test_three_clients_join_and_an_unreadable_store_is_named(self):
        self.save("a", self.row(text="First."))
        self.codex("c1", ("user", "Second.", "user.text"))
        broken = self.saved / "broken.db"
        broken.write_text("not a database")
        unread = []
        journal = project_import.events(self.root, [*self.saved.glob("*.jsonl"), self.opencode(), broken], unread)
        self.assertEqual(project_import.describe(journal)["clients"], {"claude-code": 1, "codex": 1, "opencode": 1})
        self.assertEqual(unread, ["broken.db"])


class Import(Sessions):
    def setUp(self):
        super().setUp()
        self.save("a", self.row(text="The late fee is 50 cents a day."), self.row("assistant", "Noted."),
                  self.row(text="Make the late fee 60 cents a day. token=abcdef123456"))
        self.answer = ([fix("M1", "late fee is 50 cents a day", "The late fee is 50 cents a day."),
                        fix("M3", "late fee 60 cents a day", "The late fee is 60 cents a day.")], [])

    def test_the_draft_waits_for_approval_and_secrets_stay_out(self):
        self.plan()
        client = Scripted(self.answer)
        code, shown = self.run_import(client)
        self.assertEqual(code, 0)
        self.assertNotIn("abcdef123456", json.dumps(client.requests[0]["messages"]))
        self.assertIn("The late fee is 60 cents a day.", shown)
        self.assertIn("Replaces: The late fee is 50 cents a day.", shown)
        self.assertIn('You said: "late fee 60 cents a day"', shown)
        self.assertIn("Nothing governs yet", shown)
        with mission.project(self.root) as session:
            self.assertNotIn("registry", session.plan())

    def test_approval_puts_exactly_the_shown_rules_in_force(self):
        self.plan()
        self.run_import(Scripted(self.answer), approve=True)
        with mission.project(self.root) as session:
            plan = session.plan()
        self.assertEqual([row["text"] for row in project_import.rules(plan)], ["The late fee is 60 cents a day."])
        self.assertEqual(plan["vision"], "Fix the fees")

    def test_a_rule_set_and_dropped_is_remembered_as_ended(self):
        self.plan()
        dropped = [*self.answer[0], fix("M3", "late fee 60 cents a day", "No late fee applies.", action="withdraw")], []
        client = Scripted(dropped, dropped)
        _, shown = self.run_import(client, approve=True)
        self.assertIn(project_import.register_check.ENDED, client.requests[0]["messages"][0]["content"])
        self.assertIn("0 rule(s) drafted", shown)
        self.assertIn("Ended rules it will remember", shown)
        self.assertIn("No late fee applies.", shown)
        with mission.project(self.root) as session:
            plan = session.plan()
        self.assertIn("RESCINDED", project_import.registry.brief(plan["registry"]))

    def test_a_rule_limited_to_some_files_is_shown_before_approval(self):
        self.plan()
        answer = [dict(item, scope=["fees.py"]) for item in self.answer[0]], []
        _, shown = self.run_import(Scripted(answer, answer))
        self.assertIn("1 rule(s) drafted", shown)
        self.assertIn("The late fee is 60 cents a day.", shown)
        self.assertIn("Only for: fees.py", shown)

    def test_an_empty_answer_is_asked_for_once_more(self):
        self.plan()
        client = Scripted(([], []), self.answer)
        _, shown = self.run_import(client)
        self.assertEqual(len(client.requests), 2)
        self.assertIn("1 rule(s) drafted", shown)
        self.save("a", self.row(text="Hello."))
        other = Scripted(([], []), ([], []))
        (self.root / ".eye/watch.sqlite").unlink()
        with mission.project(self.root) as session:
            session.db.execute("DELETE FROM events WHERE kind IN ('register-scan', 'proposal')")
            session.db.commit()
        self.assertIn("found no lasting rules", self.run_import(other)[1])
        self.assertEqual(len(other.requests), 2)

    def test_a_rule_dropped_before_the_import_is_not_a_question(self):
        self.plan()
        dropped = fix("M3", "late fee 60 cents a day", "No fee cap applies.", rule="fee-cap", action="withdraw")
        answer = [*self.answer[0], dropped], [dict(message="M1", question="Is there a grace period?")]
        _, shown = self.run_import(Scripted(answer, answer))
        self.assertIn("Is there a grace period?", shown)
        self.assertNotIn("fee cap", shown)

    def test_nothing_is_saved_or_sent_without_consent(self):
        self.plan()
        client = Scripted()
        for options in (dict(yes=False), dict(dry_run=True)):
            code, shown = self.run_import(client, **options)
            self.assertEqual(code, 0)
            self.assertIn("Found 2 of your messages in 1 Claude Code session(s)", shown)
        self.assertEqual(client.requests, [])
        self.assertFalse((self.root / ".eye/watch.sqlite").exists())
        with mission.project(self.root) as session:
            self.assertEqual(session.plan()["version"], 1)

    def test_a_second_import_adds_nothing_and_a_supervised_project_is_refused(self):
        self.plan()
        self.run_import(Scripted(self.answer))
        before = register_build.conversation(self.root, ["*"])
        self.run_import(Scripted(([], []), ([], [])))
        self.assertEqual(register_build.conversation(self.root, ["*"]), before)
        watch_feed.record(self.root / ".eye/watch.sqlite", dict(session="s", event="UserPromptSubmit", agent="parent",
                                                                received_at=1.0, data=dict(prompt="Hi.")), None)
        with self.assertRaisesRegex(ValueError, "already has messages from supervised sessions"):
            self.run_import(Scripted())

    def test_a_first_supervised_scan_reads_old_sessions_without_queueing_work(self):
        self.plan()
        self.run_import(Scripted(self.answer), approve=True)
        supervisor = project_watch.Supervisor(self.root)
        supervisor.scan()
        self.assertEqual((supervisor.handoffs, supervisor.pending, supervisor.cursor), ([], {}, 3))

    def test_the_command_saves_a_first_plan_and_a_dry_run_does_not(self):
        parser = project_app.ArgumentParser()
        project_app.arguments(parser.add_subparsers(dest="command"))
        base = ["import", "--project", str(self.root), "--sessions", str(self.saved)]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(project_app.run(parser.parse_args([*base, "--dry-run"]), parser), 0)
            self.assertFalse(project_app.has_plan(self.root))
            with patch.object(project_import.register_check, "client", return_value=Scripted(self.answer)), \
                    patch.object(project_import.project_review, "model_key", return_value="k"):
                args = parser.parse_args([*base, "--yes", "--goal", "Fix the fees", "--check", "true"])
                self.assertEqual(project_app.run(args, parser), 0)
        with contextlib.closing(sqlite3.connect(self.root / ".eye/watch.sqlite")) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM events").fetchone()[0], 3)


if __name__ == "__main__":
    unittest.main()
