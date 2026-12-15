"""H1: Savant client coordination (no network: _post is patched)."""
import email.message
import fcntl
import io
import os
import tempfile
import time
import unittest
import urllib.error
from unittest import mock

from offline_clock import open_fake_window as setUpModule
from util import temp_env

from eye import gate, llm
from eye.llm_api import CutoffReached, Reply, Usage, LLMError


def http_error(code, retry_after=None):
    h = email.message.Message()
    if retry_after is not None:
        h["retry-after"] = str(retry_after)
    return urllib.error.HTTPError("u", code, "x", h, io.BytesIO(b'{"error":"x"}'))


class TestSavant(unittest.TestCase):
    def setUp(self):
        self.locks = tempfile.mkdtemp()
        os.environ["EYE_LOCKS"] = self.locks

    def tearDown(self):
        os.environ.pop("EYE_LOCKS", None)
        os.environ.pop("EYE_CUTOFF", None)

    def test_retry_429_sets_backoff_and_ledger(self):
        with temp_env(with_fixtures=False) as (_, conn):
            s = llm.Savant(conn=conn, key="k")
            ok = Reply(text="hi", usage=Usage(in_tok=10, out_tok=2), ms=5)
            seq = [http_error(429, retry_after=0.2), ok]

            def post(body, est=0):
                r = seq.pop(0)
                if isinstance(r, Exception):
                    raise r
                return r
            with mock.patch.object(s, "_post", side_effect=post):
                t0 = time.time()
                r = s.chat([{"role": "user", "content": "x"}], job="t", tid="r0001", agent="w1")
            self.assertEqual(r.text, "hi")
            self.assertGreaterEqual(time.time() - t0, 0.15)
            rows = conn.execute("SELECT http, in_tok, tid FROM calls ORDER BY ts").fetchall()
            self.assertEqual(sorted(r[0] for r in rows), [200, 429])
            self.assertGreater(float(conn.execute("SELECT value FROM kv WHERE key='backoff_until'").fetchone()[0]), 0)
            self.assertEqual(conn.execute("SELECT SUM(tokens) FROM tpm").fetchone()[0], 10)

    def test_non_retryable(self):
        with temp_env(with_fixtures=False) as (_, conn):
            s = llm.Savant(conn=conn, key="k")
            with mock.patch.object(s, "_post", side_effect=http_error(400)):
                with self.assertRaises(LLMError):
                    s.chat([{"role": "user", "content": "x"}])

    def test_cutoff(self):
        os.environ["EYE_CUTOFF"] = "2020-01-01T00:00:00+00:00"
        self.assertFalse(gate.call_allowed())
        self.assertFalse(gate.run_allowed())
        with temp_env(with_fixtures=False) as (_, conn):
            s = llm.Savant(conn=conn, key="k")
            with mock.patch.object(s, "_post") as p:
                with self.assertRaises(CutoffReached):
                    s.chat([{"role": "user", "content": "x"}])
                p.assert_not_called()

    def test_run_margin(self):
        from datetime import timedelta
        os.environ["EYE_CUTOFF"] = (gate.now() + timedelta(minutes=20)).isoformat()
        self.assertTrue(gate.call_allowed())
        self.assertTrue(gate.run_allowed())

    def test_read_pool_uses_read_slots(self):
        # hold every run slot from another file description; a read-pool call still goes through
        held = []
        for i in llm.POOLS["run"]:
            fh = open(os.path.join(self.locks, f"slot{i}.lock"), "a")
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            held.append(fh)
        try:
            with temp_env(with_fixtures=False) as (_, conn):
                s = llm.Savant(pool="read", conn=conn, key="k")
                with mock.patch.object(s, "_post", return_value=Reply(text="ok", usage=Usage(in_tok=1))):
                    self.assertEqual(s.chat([{"role": "user", "content": "x"}]).text, "ok")
        finally:
            for fh in held:
                fh.close()

    def test_estimate(self):
        self.assertGreater(llm.estimate_in([{"role": "user", "content": "x" * 4000}], None), 1000)


if __name__ == "__main__":
    unittest.main()
