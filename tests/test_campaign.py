from pathlib import Path
import sqlite3
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from tools import campaign


class FakeCampaign(campaign.Campaign):
    def __init__(self, workers, target):
        self.plan = {"workers": workers, "start": 0, "end": time.time() + 60}
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
        CREATE TABLE state(id INTEGER PRIMARY KEY, plan TEXT, episode INTEGER, failures INTEGER,
                           next_send REAL, deadline REAL);
        CREATE TABLE attempts(id INTEGER PRIMARY KEY, episode INTEGER, job TEXT, day INTEGER, sent REAL,
                              hash TEXT, cost INTEGER, result TEXT, duration REAL, error TEXT);
        CREATE TABLE outcomes(episode INTEGER PRIMARY KEY, data TEXT);
        INSERT INTO state VALUES(1, '', 0, 0, 0, 0);
        """)
        self.lock = threading.RLock()
        self.budget = threading.RLock()
        self.status_lock = threading.Lock()
        self.local = threading.local()
        self.target = target
        self.guard = threading.Lock()
        self.running = self.peak = 0
        self.done = []

    def permission(self, job, amount):
        with self.lock:
            if self.db.execute("SELECT count(*) FROM outcomes").fetchone()[0] >= self.target:
                raise campaign.Finished
        return 0

    def status(self, *args, **kwargs):
        pass

    def episode(self, index):
        with self.guard:
            self.running += 1
            self.peak = max(self.peak, self.running)
        time.sleep(0.02)
        with self.guard:
            self.running -= 1
            self.done.append(index)
        return {"index": index}


@patch.object(campaign, "report", lambda: None)
class CampaignConcurrencyTest(unittest.TestCase):
    def setUp(self):
        # The runner reads STOP and disk space from its working folder. Keep a local
        # campaign's leftover STOP file out of these tests.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = patch.object(campaign, "ROOT", Path(folder.name))
        root.start()
        self.addCleanup(root.stop)

    def test_workers_run_episodes_at_once_and_advance_contiguously(self):
        fake = FakeCampaign(3, target=6)
        fake.run()
        self.assertGreaterEqual(fake.peak, 2)
        self.assertGreaterEqual(len(fake.done), 6)
        self.assertEqual(sorted(fake.done), list(range(len(fake.done))))
        self.assertEqual(fake.state()["episode"], len(fake.done))
        rows = [row[0] for row in fake.db.execute("SELECT episode FROM outcomes ORDER BY episode")]
        self.assertEqual(rows, list(range(len(fake.done))))

    def test_one_worker_keeps_the_sequential_path(self):
        fake = FakeCampaign(1, target=3)
        fake.run()
        self.assertEqual(fake.peak, 1)
        self.assertEqual(sorted(fake.done), [0, 1, 2])
        self.assertEqual(fake.state()["episode"], 3)

    def test_concurrent_calls_cannot_overrun_the_budget(self):
        from concurrent.futures import ThreadPoolExecutor

        fake = FakeCampaign(1, target=1)
        fake.plan.update(start=time.time(), daily=1, total=1)
        payload = campaign.canonical(dict(
            model=campaign.MODEL, max_tokens=8192, reasoning_effort="low", stream=True,
            stream_options={"include_usage": True},
            messages=[dict(role="system", content="s"), dict(role="user", content="t")])).encode()
        amount = campaign.reserve(payload)
        outcomes = []

        def call(number):
            try:
                outcomes.append(fake.call(f"job-{number}", "s", "t"))
            except campaign.Finished:
                outcomes.append("finished")

        entered, release = threading.Semaphore(0), threading.Event()

        def held_ask(_):
            entered.release()
            release.wait(5)
            return dict(raw='{"ok":1}', finish="stop", usage=dict(prompt_tokens=100, completion_tokens=10))

        with patch.object(campaign, "ask", held_ask), \
                patch.object(campaign, "TOTAL", amount * 2), patch.object(campaign, "DAILY", amount * 10):
            with ThreadPoolExecutor(max_workers=3) as pool:
                for number in range(3):
                    pool.submit(call, number)
                self.assertTrue(entered.acquire(timeout=5))
                self.assertTrue(entered.acquire(timeout=5))
                deadline = time.time() + 5
                while "finished" not in outcomes and time.time() < deadline:
                    time.sleep(0.01)
                release.set()
        self.assertEqual(outcomes.count("finished"), 1)
        self.assertEqual(outcomes.count({"ok": 1}), 2)
        self.assertEqual(fake.db.execute("SELECT count(*) FROM attempts").fetchone()[0], 2)

    def test_worker_count_is_bounded(self):
        fake = FakeCampaign(1, target=1)
        self.assertEqual(fake.workers(), 1)
        fake.plan["workers"] = 8
        self.assertEqual(fake.workers(), 8)
        for value in (0, 9, "2", True):
            fake.plan["workers"] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "1 to 8"):
                fake.workers()


if __name__ == "__main__":
    unittest.main()
