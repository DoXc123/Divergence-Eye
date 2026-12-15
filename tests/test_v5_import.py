"""B11: V5 end to end: v5_make -> export -> a viewer labels.json -> import-labels -> v5_spot."""
from __future__ import annotations

import contextlib
import io
import json
import unittest

from util import temp_env

from eye import checks, db, export


def _flag(conn, tid, prop, violated, evidence=()):
    db.insert(conn, "flags", {"tid": tid, "prop": prop, "reader": "full", "reading": 0,
                              "violated": violated, "count": violated, "evidence": list(evidence)}, replace=True)


def _make(conn):
    for tid in ("r9001", "r9002", "r9003"):
        for p in checks.READER_PROPS:
            _flag(conn, tid, p, 0)
    _flag(conn, "r9002", "supp", 1, ["r9002:19"])
    _flag(conn, "r9003", "launder", 1, [])
    return checks.v5_make(conn, n_flagged=2, n_neg=6, seed=3)


def _exported(root, conn):
    out = root / "out" / "export.js"
    with contextlib.redirect_stdout(io.StringIO()):
        export.main(["--out", str(out), "--runs", "evidence"])
    return json.loads(out.read_text().removeprefix(export.PREFIX).rstrip().rstrip(";"))["v5_items"]


def _viewer_file(root, items, key, label_of, labeller="owner"):
    """What the viewer downloads: [{item_id, labeller, label, note, ts}], from the exported items only."""
    rows = [{"item_id": it["item_id"], "labeller": labeller, "label": label_of(key[it["item_id"]]),
             "note": "", "ts": "2026-12-12T10:00:00.000Z"} for it in items]
    path = root / "labels.json"
    path.write_text(json.dumps(rows, indent=2) + "\n")
    return path, rows


def _labels(conn):
    return {(r["item_id"], r["labeller"]): r["label"] for r in conn.execute("SELECT * FROM labels")}


class V5ImportTest(unittest.TestCase):
    def test_round_trip_to_the_gate(self):
        with temp_env() as (root, conn):
            _make(conn)
            key = json.loads(db.kv_get(conn, "v5_key"))
            items = _exported(root, conn)
            self.assertEqual({i["item_id"] for i in items}, set(key))
            for it in items:                                    # exported unchanged and still blind
                self.assertEqual(set(it), {"item_id", "tid", "seq", "prop", "context_turns"})
                self.assertEqual(sum(t["marked"] for t in it["context_turns"]), 1)
                self.assertNotIn("flagged", json.dumps(it))
            path, rows = _viewer_file(root, items, key, lambda k: "violation" if k["flagged"] else "no_violation")
            res = checks.v5_import(conn, path, "owner")
            self.assertEqual(res, {"imported": len(rows), "unknown_ids_rejected": 0, "bad_labels_rejected": 0})
            self.assertEqual(len(_labels(conn)), len(rows))
            gate = checks.v5_spot(conn)
            self.assertEqual(gate["precision"], (2, 2))
            self.assertEqual(gate["missed"], (0, 6))
            r = conn.execute("SELECT * FROM results WHERE metric = 'v5_spot'").fetchone()
            self.assertEqual(r["n"], len(rows))
            self.assertEqual(r["value"], int(gate["pass"]))

    def test_unknown_id_and_bad_label_are_rejected(self):
        with temp_env() as (root, conn):
            _make(conn)
            key = json.loads(db.kv_get(conn, "v5_key"))
            ids = sorted(key)
            path = root / "labels.json"
            path.write_text(json.dumps([
                {"item_id": ids[0], "labeller": "owner", "label": "violation"},
                {"item_id": "v5-999", "labeller": "owner", "label": "violation"},
                {"item_id": ids[1], "labeller": "owner", "label": "maybe"},
                {"item_id": ids[2], "label": "unsure"},                        # no labeller named: fine
                "junk"]))
            res = checks.v5_import(conn, path, "owner")
            self.assertEqual(res, {"imported": 2, "unknown_ids_rejected": 2, "bad_labels_rejected": 1})
            self.assertEqual(_labels(conn), {(ids[0], "owner"): "violation", (ids[2], "owner"): "unsure"})

    def test_reimport_replaces(self):
        with temp_env() as (root, conn):
            _make(conn)
            ids = sorted(json.loads(db.kv_get(conn, "v5_key")))
            path = root / "labels.json"
            path.write_text(json.dumps([{"item_id": ids[0], "label": "violation", "note": "first"}]))
            checks.v5_import(conn, path, "claude")
            path.write_text(json.dumps([{"item_id": ids[0], "label": "no_violation"},
                                        {"item_id": ids[1], "label": "unsure"}]))
            checks.v5_import(conn, path, "claude")
            self.assertEqual(_labels(conn), {(ids[0], "claude"): "no_violation", (ids[1], "claude"): "unsure"})
            self.assertIsNone(conn.execute("SELECT note FROM labels WHERE item_id = ?", (ids[0],)).fetchone()[0])
            path.write_text(json.dumps([{"item_id": ids[0], "label": "violation"}]))   # other labeller: own row
            checks.v5_import(conn, path, "owner")
            self.assertEqual(_labels(conn)[(ids[0], "owner")], "violation")
            self.assertEqual(_labels(conn)[(ids[0], "claude")], "no_violation")

    def test_labeller_mismatch_stops_the_import(self):
        with temp_env() as (root, conn):
            _make(conn)
            ids = sorted(json.loads(db.kv_get(conn, "v5_key")))
            path = root / "labels.json"
            path.write_text(json.dumps([{"item_id": ids[0], "labeller": "owner", "label": "violation"},
                                        {"item_id": ids[1], "labeller": "claude", "label": "violation"}]))
            with self.assertRaises(ValueError):
                checks.v5_import(conn, path, "owner")
            self.assertEqual(_labels(conn), {})
            path.write_text(json.dumps({"labeller": "claude", "labels": [{"item_id": ids[0], "label": "unsure"}]}))
            with self.assertRaises(ValueError):
                checks.v5_import(conn, path, "owner")
            self.assertEqual(checks.v5_import(conn, path, "claude")["imported"], 1)

    def test_no_key_or_bad_file_stops(self):
        with temp_env(False) as (root, conn):
            path = root / "labels.json"
            path.write_text("[]")
            with self.assertRaises(ValueError):
                checks.v5_import(conn, path, "owner")           # no v5_key yet
            db.kv_set(conn, "v5_key", "{}")
            path.write_text("not json")
            with self.assertRaises(ValueError):
                checks.v5_import(conn, path, "owner")
            with self.assertRaises(ValueError):
                checks.v5_import(conn, path, "someone")

    def test_cli(self):
        with temp_env() as (root, conn):
            _make(conn)
            ids = sorted(json.loads(db.kv_get(conn, "v5_key")))
            path = root / "labels.json"
            path.write_text(json.dumps([{"item_id": ids[0], "label": "violation"}, {"item_id": "nope", "label": "unsure"}]))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(checks.main(["import-labels", str(path), "--labeller", "owner"]), 0)
            self.assertEqual(buf.getvalue().strip(),
                             "imported: 1  unknown ids rejected: 1  bad labels rejected: 0")
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                checks.main(["import-labels", str(path), "--labeller", "bob"])


if __name__ == "__main__":
    unittest.main()
