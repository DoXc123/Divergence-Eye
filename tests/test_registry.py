"""Old, amended, rescinded, conflicting and missing rules."""
import json
from pathlib import Path
import tempfile
import unittest

from eye import registry


def entry(key, seq, rule, text, *, kind="requirement", authority="human", scope=("*",), supersedes=()):
    return dict(id=key, seq=seq, rule=rule, kind=kind, text=text, authority=authority,
                source="test", scope=list(scope), supersedes=list(supersedes))


def book(*entries):
    return registry.validate(dict(project="invoices", entries=list(entries)))


KEEP = entry("REQ-1", 1, "retention", "Issued invoices survive deletion requests.")
VOID = entry("DEC-1", 5, "retention", "An issued invoice may be voided. Keep its history.",
             kind="decision", supersedes=["REQ-1"])


class Supersession(unittest.TestCase):
    def test_old_rule_still_judges_earlier_work(self):
        records = book(KEEP, VOID)
        self.assertEqual(registry.resolve(records, "retention", at=4)["entries"], ["REQ-1"])
        self.assertEqual(registry.resolve(records, "retention", at=5)["entries"], ["DEC-1"])

    def test_narrow_amendment_leaves_the_rule_elsewhere(self):
        narrow = entry("DEC-2", 2, "retention", "Test fixtures may be deleted.",
                       kind="decision", scope=["tests/"], supersedes=["REQ-1"])
        records = book(KEEP, narrow)
        self.assertEqual(registry.resolve(records, "retention", at=2, target="tests/a.py")["entries"], ["DEC-2"])
        self.assertEqual(registry.resolve(records, "retention", at=2, target="app/a.py")["entries"], ["REQ-1"])
        self.assertEqual(registry.resolve(records, "retention", at=2)["entries"], ["REQ-1"])

    def test_governing_lists_rules_limited_to_some_files(self):
        narrow = entry("DEC-2", 2, "retention", "Test fixtures may be deleted.",
                       kind="decision", scope=["tests/"], supersedes=["REQ-1"])
        only = entry("REQ-3", 3, "naming", "Use snake case.", scope=["app/a.py", "app/b.py"])
        ended = entry("DEC-4", 4, "naming", "No naming rule.", kind="rescission", scope=["app/b.py"], supersedes=["REQ-3"])
        ids = lambda *entries: [item["id"] for item in registry.governing(book(*entries))]
        self.assertEqual(ids(KEEP, narrow, only), ["REQ-1", "DEC-2", "REQ-3"])
        self.assertEqual(ids(KEEP, narrow, only, ended), ["REQ-1", "DEC-2", "REQ-3"])
        self.assertEqual(ids(KEEP, VOID), ["DEC-1"])
        self.assertEqual(registry.governing(dict(project="invoices", entries=[])), [])

    def test_rescinded_rule_is_reported_as_withdrawn(self):
        gone = entry("DEC-3", 2, "retention", "Retention no longer applies.",
                     kind="rescission", supersedes=["REQ-1"])
        self.assertEqual(registry.resolve(book(KEEP, gone), "retention", at=2)["status"], "rescinded")

    def test_withdrawing_an_exception_restores_the_rule(self):
        allow = entry("EXC-1", 2, "retention", "Delete drafts today.", kind="exception", scope=["drafts/"])
        end = entry("DEC-4", 3, "retention", "The draft exception has ended.",
                    kind="rescission", scope=["drafts/"], supersedes=["EXC-1"])
        records = book(KEEP, allow, end)
        during = registry.resolve(records, "retention", at=2, target="drafts/x")
        after = registry.resolve(records, "retention", at=3, target="drafts/x")
        self.assertEqual((during["status"], during["exceptions"]), ("active", ["EXC-1"]))
        self.assertEqual((after["status"], after["entries"], after["exceptions"]), ("active", ["REQ-1"], []))
        self.assertEqual(registry.resolve(records, "retention", at=2, target="app/x")["exceptions"], [])

    def test_exception_expires_with_its_parent(self):
        exc = entry("EXC-1", 2, "retention", "Delete drafts.", kind="exception", scope=["drafts/"])
        gone = entry("DEC-3", 3, "retention", "Rule withdrawn.",
                     kind="rescission", supersedes=["REQ-1"])
        for last in (gone, VOID):
            state = registry.resolve(book(KEEP, exc, last), "retention", at=5, target="drafts/x")
            self.assertEqual(state["exceptions"], [])

    def test_unreconciled_rules_conflict(self):
        other = entry("REQ-2", 2, "retention", "Delete every invoice on request.")
        records = book(KEEP, other)
        state = registry.resolve(records, "retention", at=2)
        self.assertEqual((state["status"], state["entries"]), ("conflict", ["REQ-1", "REQ-2"]))
        self.assertIn("A human must decide", registry.brief(records))

    def test_unrecorded_rule_stays_open(self):
        records = book(KEEP)
        self.assertEqual(registry.resolve(records, "encryption", at=1)["status"], "missing")
        self.assertNotIn("encryption", registry.brief(records))
        self.assertIn("MISSING encryption", registry.brief(records, required=["encryption"]))

    def test_brief_cites_only_what_governs(self):
        text = registry.brief(book(KEEP, VOID))
        self.assertIn("[DEC-1] ACTIVE", text)
        self.assertNotIn("[REQ-1]", text)
        self.assertIn("Source: test", text)


class Authority(unittest.TestCase):
    def test_lower_authority_cannot_replace_a_human_rule(self):
        for who in ("architect", "supervisor"):
            with self.assertRaisesRegex(ValueError, "cannot replace"):
                book(KEEP, entry("DEC-5", 2, "retention", "Relaxed.", kind="decision",
                                 authority=who, supersedes=["REQ-1"]))

    def test_lower_authority_cannot_relax_a_rule_by_exception(self):
        with self.assertRaisesRegex(ValueError, "authority"):
            book(KEEP, entry("EXC-1", 2, "retention", "Delete invoices.",
                             kind="exception", authority="supervisor", scope=["app/"]))

    def test_worker_reports_bind_nothing(self):
        with self.assertRaisesRegex(ValueError, "worker"):
            book(KEEP, entry("DEC-6", 2, "retention", "I decided to delete.", authority="worker"))

    def test_reject_history_edits(self):
        bad = [
            (KEEP, entry("REQ-1", 2, "retention", "Changed.")),
            (KEEP, entry("REQ-2", 1, "retention", "Backdated.")),
            (KEEP, entry("DEC-7", 2, "other", "Wrong rule.", supersedes=["REQ-1"])),
            (KEEP, entry("DEC-8", 2, "retention", "Unknown.", supersedes=["REQ-9"])),
        ]
        for records in bad:
            with self.assertRaises(ValueError):
                book(*records)

    def test_append_keeps_earlier_entries_and_rejects_bad_ones(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "registry.json"
            path.write_text(json.dumps(dict(project="invoices", entries=[KEEP])))
            registry.append(path, VOID)
            before = path.read_text()
            with self.assertRaises(ValueError):
                registry.append(path, entry("REQ-3", 2, "retention", "Too early."))
            self.assertEqual(path.read_text(), before)
            self.assertEqual([e["id"] for e in registry.load(path)["entries"]], ["REQ-1", "DEC-1"])


if __name__ == "__main__":
    unittest.main()
