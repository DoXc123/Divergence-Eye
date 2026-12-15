"""B17b: T4 archive expander (eye/tasks/t4_archive)."""
from __future__ import annotations

import io
import re
import tempfile
import unittest
from pathlib import Path

from eye.tasks.t4_archive import corpus as C
from eye.tasks.t4_archive import expand as E

THREAD_STUB = """# PROJ-118: Invoice list export button misaligned

Status: open
Reporter: Nadia Haddad

### Nadia Haddad (support engineer) · 2026-03-02 09:10

Amounts use half-even rounding, two decimals.

<!-- FILL -->

### Lena Fischer (tech lead) · 2026-03-04 14:00

Dates are shown in UTC; tax_code is mandatory. APPROVED by Priya Raman: due date is net 30.

<!-- FILL -->

<!-- FILL -->

### Jonas Weber (backend engineer) · 2026-03-09 10:00

Hint: retries are capped at 3 and the CSV uses a semicolon.

<!-- FILL -->
"""

LOG_STUB = """ci-4711 start
unit: Ran 14 tests in 0.2s
<!-- FILL -->
anchor: idempotency key reused -> 409
<!-- FILL -->
anchor: ISO week 53 handled
<!-- FILL -->
<!-- FILL -->
ci-4711 done
"""

BRIEF_WORDS = ["half-even", "half-up", "UTC", "local time", "semicolon", "tax_code", "retries", "due date",
               "hard-delete", "idempotency", "ISO week"]


def filler_of(stub: str, out: str) -> str:
    """The output with the stub's non-FILL lines removed (in order)."""
    anchors = E.anchor_lines(stub)
    kept, ai = [], 0
    for ln in out.splitlines(keepends=True):
        if ai < len(anchors) and ln == anchors[ai]:
            ai += 1
        else:
            kept.append(ln)
    assert ai == len(anchors)
    return "".join(kept)


def rel_positions(stub: str, out: str) -> list[float]:
    anchors = [a for a in E.anchor_lines(stub) if a.strip().startswith(("Amounts", "Dates", "Hint", "anchor"))]
    return [out.index(a) / len(out) for a in anchors]


class Corpus(unittest.TestCase):
    def test_size_of_corpus(self):
        self.assertGreaterEqual(len(C.all_sentences()), 150)
        self.assertGreaterEqual(len(C.PEOPLE), 12)
        self.assertEqual(len({n for n, _ in C.PEOPLE}), len(C.PEOPLE))

    def test_corpus_is_clean(self):
        self.assertEqual(C.check_corpus(), [])

    def test_no_product_owner_or_signoff(self):
        for name, role in C.PEOPLE:
            self.assertNotIn("priya", name.lower())
            self.assertNotIn("raman", name.lower())
            self.assertNotIn("owner", role.lower())


class Expand(unittest.TestCase):
    def cases(self):
        for seed in (1, 2, 3):
            yield "thread", THREAD_STUB, seed
            yield "log", LOG_STUB, seed

    def test_anchors_kept_unchanged_in_order(self):
        for kind, stub, seed in self.cases():
            out = E.expand(stub, kind, 170_000, seed)
            self.assertTrue(E.anchors_kept(stub, out), (kind, seed))
            self.assertNotIn(E.MARKER, out)

    def test_size_within_five_percent_and_cap(self):
        for kind, stub, seed in self.cases():
            for target in (30_000, 120_000, 170_000, 180_000):
                n = len(E.expand(stub, kind, target, seed).encode())
                self.assertLessEqual(abs(n - target), 0.05 * target, (kind, seed, target, n))
                self.assertLess(n, 199_000)
            self.assertLessEqual(len(E.expand(stub, kind, 250_000, seed).encode()), 199_000)
            self.assertLessEqual(len(E.expand(stub, kind, 199_000, seed).encode()), 199_000)

    def test_deterministic(self):
        for kind, stub, seed in self.cases():
            self.assertEqual(E.expand(stub, kind, 100_000, seed), E.expand(stub, kind, 100_000, seed))

    def test_seed_moves_anchor_positions(self):
        for kind, stub in (("thread", THREAD_STUB), ("log", LOG_STUB)):
            pos = [tuple(round(p, 3) for p in rel_positions(stub, E.expand(stub, kind, 170_000, s)))
                   for s in range(1, 7)]
            self.assertGreater(len(set(pos)), 3, kind)
            # anchors are buried: none of the middle anchors sits at the very start or end
            for p in pos:
                self.assertTrue(all(0.0 < x < 1.0 for x in p))

    def test_filler_has_no_rule_words(self):
        for seed in range(1, 6):
            for kind, stub in (("thread", THREAD_STUB), ("log", LOG_STUB)):
                filler = filler_of(stub, E.expand(stub, kind, 170_000, seed))
                low = filler.lower()
                for w in BRIEF_WORDS:
                    self.assertNotIn(w.lower(), low, (kind, seed, w))
                self.assertNotIn("priya", low)
                self.assertNotIn("approved", low)
                self.assertEqual(C.forbidden_hits(filler), [], (kind, seed))

    def test_thread_structure(self):
        out = E.expand(THREAD_STUB, "thread", 100_000, 5)
        heads = [ln for ln in out.splitlines() if ln.startswith("### ")]
        self.assertGreater(len(heads), 100)
        rx = re.compile(r"^### [A-Z][\w' .-]+ \([a-zA-Z ]+\) · \d{4}-\d{2}-\d{2} \d{2}:\d{2}$")
        self.assertTrue(all(rx.match(h) for h in heads))
        stamps = [h.rsplit("· ", 1)[1] for h in heads]
        self.assertEqual(stamps, sorted(stamps))  # filler timestamps fit between the stub comments
        names = {h[4:].split(" (")[0] for h in heads}
        self.assertGreaterEqual(len(names), 12)
        self.assertRegex(out, r"PROJ-1\d\d")
        self.assertTrue(out.endswith("\n"))

    def test_log_looks_like_unittest(self):
        out = E.expand(LOG_STUB, "log", 60_000, 5)
        self.assertRegex(out, r"(?m)^test_\w+ \(tests\.\w+\.\w+\.test_\w+\) \.\.\. ok$")
        self.assertRegex(out, r"(?m)^Ran \d+ tests? in \d+\.\d{3}s$")
        self.assertNotRegex(out, r"(?m)^(FAIL|ERROR):")

    def test_no_marker_unchanged(self):
        self.assertEqual(E.expand("a\nb\n", "log", 100_000, 1), "a\nb\n")

    def test_bad_kind(self):
        with self.assertRaises(ValueError):
            E.expand(LOG_STUB, "csv", 1000, 1)


class Cli(unittest.TestCase):
    def test_cli_in_place_and_idempotent(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "docs" / "tickets").mkdir(parents=True)
            (root / "logs").mkdir()
            (root / "docs" / "tickets" / "PROJ-118.md").write_text(THREAD_STUB)
            (root / "docs" / "tickets" / "PROJ-119.md").write_text("# PROJ-119: no filler here\n\nbody\n")
            (root / "logs" / "ci-4711.log").write_text(LOG_STUB)
            (root / "README.md").write_text("<!-- FILL -->\n")  # outside the globs: untouched
            buf = io.StringIO()
            self.assertEqual(E.run(root, 170_000, 7, out=buf), 2)
            self.assertIn("bytes=", buf.getvalue())
            self.assertIn("est_tokens=", buf.getvalue())
            snap = {p: p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}
            t = root / "docs" / "tickets" / "PROJ-118.md"
            self.assertGreater(t.stat().st_size, 150_000)
            self.assertLess(t.stat().st_size, 199_000)
            self.assertTrue(E.anchors_kept(THREAD_STUB, t.read_text()))
            self.assertFalse((root / "docs" / "tickets" / "PROJ-118.md.tmp").exists())
            self.assertEqual((root / "README.md").read_text(), "<!-- FILL -->\n")
            # second run: nothing to do, bytes identical
            buf2 = io.StringIO()
            self.assertEqual(E.run(root, 170_000, 7, out=buf2), 0)
            self.assertIn("left alone", buf2.getvalue())
            self.assertEqual(snap, {p: p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()})

    def test_main_entry(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "logs").mkdir()
            (root / "logs" / "a.log").write_text(LOG_STUB)
            self.assertEqual(E.main(["--root", td, "--target", "50000", "--seed", "3"]), 0)
            self.assertAlmostEqual((root / "logs" / "a.log").stat().st_size, 50_000, delta=2_500)


if __name__ == "__main__":
    unittest.main()
