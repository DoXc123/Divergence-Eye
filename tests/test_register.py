"""The compact register is deterministic, cited and honest about coverage."""
import json
from pathlib import Path
import tempfile
import unittest

from eye import register
from tests.test_mission import milestone
from tests.test_registry import KEEP, VOID, book, entry


def plan_with(records, *steps):
    return dict(version=1, vision="Invoices", constraints=[], milestones=list(steps),
                registry=records)


class Projection(unittest.TestCase):
    def test_scopes_amendments_exceptions_and_rescissions_keep_their_rule(self):
        narrow = entry("DEC-2", 2, "retention", "Fixtures may be deleted.",
                       kind="decision", scope=["tests/"], supersedes=["REQ-1"])
        allow = entry("EXC-1", 3, "retention", "Drafts today.", kind="exception", scope=["drafts/"])
        records = book(KEEP, narrow, allow)
        view = register.project(records, targets=["app/a.py", "tests/a.py", "drafts/x"])
        rule = view["rules"][0]
        self.assertEqual(rule["statuses"], {"app/a.py": "active", "drafts/x": "active", "tests/a.py": "active"})
        by_id = {item["id"]: item for item in rule["entries"]}
        self.assertEqual(by_id["REQ-1"]["applies_to"], ["app/a.py", "drafts/x"])
        self.assertEqual(by_id["DEC-2"]["applies_to"], ["tests/a.py"])
        self.assertEqual(rule["exceptions"][0]["id"], "EXC-1")
        self.assertEqual(rule["exceptions"][0]["exception_of"], "REQ-1")
        self.assertEqual(rule["exceptions"][0]["applies_to"], ["drafts/x"])
        gone = entry("DEC-3", 4, "retention", "Withdrawn.", kind="rescission", supersedes=["REQ-1"])
        after = register.project(book(KEEP, narrow, allow, gone), targets=["drafts/x"])["rules"][0]
        self.assertEqual((after["status"], after["exceptions"]), ("rescinded", []))

    def test_entry_text_is_deduplicated_while_applicability_stays_explicit(self):
        records = book(entry("REQ-1", 1, "retention", "Keep issued invoices.", scope=["app/"]))
        view = register.project(records, targets=["app/a.py", "app/b.py"])
        self.assertEqual(len(view["rules"][0]["entries"]), 1)
        self.assertEqual(view["rules"][0]["entries"][0]["applies_to"], ["app/a.py", "app/b.py"])
        self.assertEqual(view["entries"], 1)

    def test_historical_boundary_rebuilds_the_old_answer(self):
        records = book(KEEP, VOID)
        old = register.project(records, at=1, targets=["keep.txt"])
        now = register.project(records, targets=["keep.txt"])
        self.assertEqual(old["rules"][0]["entries"][0]["id"], "REQ-1")
        self.assertEqual(now["rules"][0]["entries"][0]["id"], "DEC-1")
        with self.assertRaisesRegex(ValueError, "boundary"):
            register.project(records, at=99)

    def test_conflict_and_required_missing_are_surfaced(self):
        other = entry("REQ-2", 2, "retention", "Delete every invoice on request.")
        view = register.project(book(KEEP, other), targets=["keep.txt"], required=["encryption"])
        self.assertEqual(view["rules"][0]["status"], "conflict")
        self.assertEqual(view["conflicts"], [dict(rule="retention", target="keep.txt", entries=["REQ-1", "REQ-2"])])
        self.assertEqual(view["missing"], [dict(rule="encryption", target="keep.txt")])
        text = register.render(view)
        self.assertIn("CONFLICT retention", text)
        self.assertIn("A human must decide", text)
        self.assertIn("MISSING encryption", text)

    def test_every_binding_line_traces_back_to_an_approved_entry(self):
        records = book(KEEP, VOID)
        view = register.project(records, targets=["keep.txt"])
        approved = {item["id"]: item for item in records["entries"]}
        for rule in view["rules"]:
            for item in rule["entries"] + rule["exceptions"]:
                self.assertEqual(item["text"], approved[item["id"]]["text"])
                self.assertEqual(item["source"], approved[item["id"]]["source"])
        self.assertIn("[DEC-1]", register.render(view))
        self.assertNotIn("[REQ-1]", register.render(view))

    def test_rename_and_deletion_targets_both_resolve(self):
        records = book(entry("REQ-1", 1, "layout", "Keep the report route.", scope=["reports/"]))
        view = register.project(records, targets=["reports/old.py", "reports/new.py", "reports/removed.py"])
        self.assertEqual(view["rules"][0]["entries"][0]["applies_to"],
                         ["reports/new.py", "reports/old.py", "reports/removed.py"])

    def test_restart_reproduces_the_view_and_cache_rejects_stale_keys(self):
        records = book(KEEP, VOID)
        plan = plan_with(records, milestone("keep", []))
        key = "a" * 64
        first = register.from_plan(plan, plan_hash=key, targets=["keep.txt"])
        second = register.from_plan(json.loads(json.dumps(plan)), plan_hash=key, targets=["keep.txt"])
        self.assertEqual(first, second)
        with tempfile.TemporaryDirectory() as folder:
            cache = Path(folder)
            cache_key = register.cache_key(key, ["keep.txt"], None)
            self.assertNotEqual(cache_key, register.cache_key(key, ["keep.txt"], None,
                                                             required=["encryption"]))
            register.write_cache(cache, cache_key, first)
            self.assertEqual(register.read_cache(cache, cache_key), first)
            self.assertIsNone(register.read_cache(cache, register.cache_key("b" * 64, ["keep.txt"], None)))
            stored = json.loads((cache / f"{cache_key}.json").read_text())
            stored["view"]["format"] = register.FORMAT + 1
            (cache / f"{cache_key}.json").write_text(json.dumps(stored))
            self.assertIsNone(register.read_cache(cache, cache_key))
            text = register.text_for(plan, plan_hash=key, targets=["keep.txt"], cache=cache)
            self.assertIn("DEC-1", text)


class Starter(unittest.TestCase):
    def setUp(self):
        self.plan = dict(version=3, vision="Export reports offline", constraints=["No network"],
                         outcomes=[dict(id="offline", statement="Export without a network",
                                        success="A file appears", counterexample="A download starts",
                                        non_goals=[], approver="owner")],
                         milestones=[dict(milestone("export", []), outcomes=["offline"])])

    def test_legacy_plan_is_read_only_and_points_at_exact_fields(self):
        view = register.starter(self.plan, plan_hash="c" * 64)
        self.assertTrue(view["legacy"])
        self.assertEqual(view["plan_version"], 3)
        self.assertEqual(view["registry_boundary"], 0)
        entries = [item for rule in view["rules"] for item in rule["entries"]]
        sources = {item["source"]: item for item in entries}
        self.assertIn("plan v3 vision", sources)
        self.assertIn("plan v3 constraints[0]", sources)
        self.assertIn("plan v3 outcomes[0].statement", sources)
        self.assertIn("plan v3 milestones[0].goal", sources)
        self.assertEqual(sources["plan v3 outcomes[0].statement"]["milestones"], ["export"])
        self.assertEqual(sources["plan v3 milestones[0].goal"]["checks"], ["tests/test_export.py"])
        self.assertIn("read-only starter register", register.render(view))
        from_registry = register.from_plan(dict(self.plan, registry=book(KEEP)), targets=["x.py"])
        self.assertFalse(from_registry["legacy"])


class CockpitArchive(unittest.TestCase):
    def test_an_old_handoff_shows_its_rule_beside_the_current_direction(self):
        from eye import mission, project_board, project_files

        with tempfile.TemporaryDirectory() as folder:
            root = project_files.workspace(Path(folder), init=True)
            first = plan_with(book(KEEP), milestone("keep", []))
            with mission.project(root, create=True) as project:
                project.approve(first, mission.digest(first))
            (root / "keep.txt").write_text("invoice")
            snapshot = project_files.snapshot(root, {})
            finding = dict(id="F-archive", rule="retention", path="keep.txt",
                           message="The invoice was deleted.", quote="invoice",
                           revision=mission.digest(first), at="2026-12-16T00:00:00+00:00",
                           guard={"keep.txt": project_files.identity(snapshot["keep.txt"])},
                           events=[], receipt=dict(candidate="c" * 64))
            (root / ".eye/supervision.json").write_text(json.dumps(dict(findings=[finding])))
            second = dict(first, version=2, registry=book(KEEP, VOID))
            with mission.project(root) as project:
                project.approve(second, mission.digest(second))
            board = project_board.Board(root, "codex", None)
            result = board.register(dict(hash=mission.digest(first)))
            self.assertEqual(result["at"], 1)
            self.assertIn("[REQ-1]", result["archived"]["text"])
            self.assertNotIn("[DEC-1]", result["archived"]["text"])
            self.assertIn("[DEC-1]", result["current"]["text"])
            old = board.reopen_finding(dict(id="F-archive"))
            self.assertEqual(old["at"], 1)
            self.assertEqual(old["finding"]["status"], "Archived")
            self.assertIn("[REQ-1]", old["archived"]["text"])
            self.assertIn("[DEC-1]", old["current"]["text"])
            state = board.snapshot()
            self.assertEqual([row["version"] for row in state["plan_history"]], [2, 1])
            self.assertTrue(state["plan_history"][0]["current"])
            self.assertEqual(state["register_archive"]["plan_hash"], mission.digest(first))
            self.assertEqual(state["finding_archive"]["finding"]["id"], "F-archive")
            with self.assertRaisesRegex(ValueError, "Unknown or ambiguous"):
                board.register(dict(hash="f" * 64))
            with self.assertRaisesRegex(ValueError, "Unknown archived finding"):
                board.reopen_finding(dict(id="missing"))


class CockpitSummary(unittest.TestCase):
    def test_board_plan_carries_the_register_summary(self):
        from eye import mission, project_board

        for records, legacy in ((book(KEEP, VOID), False), (None, True)):
            with tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                plan = dict(version=1, vision="Invoices", constraints=["Offline"],
                            milestones=[milestone("keep", [])])
                if records:
                    plan["registry"] = records
                with mission.project(root, create=True) as project:
                    project.approve(plan, mission.digest(plan))
                board = project_board.Board(root, "codex", None)
                info = board.plan()
                self.assertEqual(info["register"]["legacy"], legacy)
                self.assertEqual(info["register"]["targets"], 1 if legacy else 2)
                self.assertEqual(info["register"]["conflicts"], 0)
                self.assertEqual(info["register"]["missing"], 0)
                self.assertTrue(info["revision"])


class ReviewPacket(unittest.TestCase):
    def test_registry_packet_uses_the_scoped_view_and_a_plan_pointer(self):
        from eye import mission, project_review

        records = book(*[entry(f"REQ-{n}", n, f"rule-{n}", f"Decision number {n} with its original wording.")
                         for n in range(1, 41)])
        plan = plan_with(records, milestone("keep", []))
        key = mission.digest(plan)
        packet = project_review.review_packet(plan, key, reason="change", evidence=[], shareable_paths=0)
        self.assertNotIn("approved_plan", packet)
        self.assertEqual(packet["plan"], dict(version=1, vision="Invoices"))
        self.assertEqual(packet["register"]["plan_hash"], key)
        self.assertEqual(packet["register"]["boundary"], 40)
        self.assertIn("[REQ-1]", packet["register"]["text"])
        self.assertIn("[REQ-40]", packet["register"]["text"])
        self.assertIn("Source: test", packet["register"]["text"])
        old = dict(revision=key, approved_obligations=project_review.obligations(plan), approved_plan=plan,
                   reason="change", evidence=[], shareable_paths=0)
        self.assertLess(len(mission.canonical(packet)), len(mission.canonical(old)))
        legacy = dict(plan)
        legacy.pop("registry")
        kept = project_review.review_packet(legacy, mission.digest(legacy), reason="change",
                                            evidence=[], shareable_paths=0)
        self.assertEqual(kept["approved_plan"], legacy)


class RegistryDiff(unittest.TestCase):
    def test_a_proposed_decision_shows_the_entries_and_the_effect(self):
        from eye import mission_control

        current = plan_with(book(KEEP), milestone("keep", []))
        proposal = dict(plan_with(book(KEEP, VOID), milestone("keep", [])), version=2)
        delta = mission_control.changes(current, proposal, {"keep": "ready"})
        self.assertEqual([item["id"] for item in delta["registry"]["added"]], ["DEC-1"])
        self.assertEqual(delta["registry"]["boundary"], [1, 5])
        effect = next(item for item in delta["registry"]["affected"]
                      if item["rule"] == "retention" and item["target"] == "*")
        self.assertEqual((effect["before"], effect["after"], effect["entries"]),
                         ("active", "active", ["DEC-1"]))
        text = "\n".join(mission_control.render_changes(delta))
        self.assertIn("Added rule DEC-1 (decision, human; supersedes REQ-1)", text)
        self.assertIn("Registry effect retention at *", text)
        same = mission_control.changes(current, current, {"keep": "ready"})
        self.assertNotIn("registry", same)
        self.assertEqual(mission_control.render_changes(same), ["No plan changes."])


class Budget(unittest.TestCase):
    def test_a_partial_view_reports_omissions_and_smaller_jobs(self):
        records = book(KEEP, entry("REQ-2", 2, "encryption", "Encrypt at rest.", scope=["app/"]), VOID)
        view = register.project(records, targets=["app/a.py", "tests/a.py"])
        packet = register.fit(view, 200)
        self.assertFalse(packet["complete"])
        self.assertTrue(packet["omitted"])
        self.assertEqual(packet["splits"], ["app/a.py", "tests/a.py"])
        self.assertLessEqual(packet["bytes"], 200)
        whole = register.fit(view, 100_000)
        self.assertTrue(whole["complete"])
        self.assertEqual(whole["omitted"], [])
        with self.assertRaisesRegex(ValueError, "budget"):
            register.fit(view, 0)


if __name__ == "__main__":
    unittest.main()
