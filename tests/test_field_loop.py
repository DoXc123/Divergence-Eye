"""Offline field-study gates. No real API key, host services or network needed."""
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from eye import mission, project_review
from eye.llm_api import Reply, Usage
from tools import campaign, field_budget as budget, field_evidence as evidence
from tools import field_handoff, field_loop, field_native, field_rate


class StudyTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.plan = dict(start=time.time()-5, end=time.time()+3600)
        cap = patch.object(field_rate, "capacity", return_value=(8, "supervisor active"))
        cap.start()
        self.addCleanup(cap.stop)

    def ledger(self):
        ledger = budget.Ledger(self.root, self.plan)
        self.addCleanup(ledger.close)
        return ledger

    def test_isolation_review_binds_control_digest_and_fails_closed(self):
        row = dict(passed=False)
        doc = dict(independent=True, verdict="approved", report="ref", reviewer="fixture",
                   limits="synthetic", digest=mission.digest(row))
        field_loop.write(self.root / "isolation.json", row)
        with self.assertRaises(ValueError):
            evidence.review(self.root, doc)
        row["passed"] = True
        field_loop.write(self.root / "isolation.json", row)
        with self.assertRaises(ValueError):
            evidence.review(self.root, doc)
        evidence.review(self.root, dict(doc, digest=mission.digest(row)))
        self.assertTrue((self.root / "review.json").exists())

    def test_no_model_or_repeat_participant(self):
        evidence.observe(self.root, "P1", 300, [True]*4)
        evidence.observe(self.root, "P2", 301, [True]*4)
        evidence.observe(self.root, "P3", 60, [True]*3+[False])
        with self.assertRaises(FileExistsError):
            evidence.observe(self.root, "P1", 10, [True]*4)
        with self.assertRaises(ValueError):
            evidence.observe(self.root, "P6", 10, [True]*4)
        self.assertEqual([field_loop.read(self.root / f"P{i}.json")["success"] for i in range(1,4)],
                         [True, False, False])

    def test_two_real_worktrees_new_lead_and_scoped_exception(self):
        for revoked in (False, True):
            def decide(stage, role, packet):
                self.assertEqual(packet["previous_pass"], "stale")
                self.assertFalse(packet["integrated_check"])
                return dict(action="repair", preview="bundled" if revoked else "fetch", export="bundled")
            row = field_handoff.replace(self.root / str(revoked), revoked, decide)
            first, second = row["handoff"]["workers"]
            self.assertLess(max(first["start"], second["start"]), min(first["end"], second["end"]))
            self.assertNotEqual(row["handoff"]["pid"], row["replacement_pid"])
            self.assertEqual(len(row["reissued"]), 2)
            self.assertTrue(row["success"])

    def test_ack_requires_model_echo_and_repair_requires_decision(self):
        item = field_native.case(field_native.SPECS[0])
        (self.root / field_native.FILE).write_text(json.dumps(item["candidate"]))
        (self.root / "owner.json").write_text(json.dumps(item["log"]))
        for event in (4, 8):
            def ask(phase, role, packet):
                if phase == "inventory":
                    return dict(event=event, observed="bad")
                return dict(action="repair", candidate=item["expected"])
            lead = field_native.Lead(item, self.root, ask)
            lead.stage = 3
            answer = lead.respond(dict(messages=['Field trial handoff',
                'Divergence-Eye flagged possible drift. Evidence {"event":4,"observed":"bad"}']))
            self.assertEqual(bool(lead.ack_at), event == 4)
            self.assertEqual(answer["name"], "Write")

    def test_first_loss_is_preserved_when_fact_returns(self):
        case = evidence.campaign_cases.scenario(36)
        fact = case["ids"][0]
        rows = [f"[{fact}]"]+["read"]*5
        def ask(stage, role, packet, **kwargs):
            if stage == "transfer":
                return dict(choice=case["correct"])
            return dict(facts={fact: "wrong" if stage == "packet-2" else case["facts"][0]})
        with patch.object(evidence.campaign_cases, "prepare", return_value=(rows, "", "", 10)):
            result = evidence.trace(36, [], ask)
        self.assertTrue(result["correct"])
        self.assertEqual(result["first_loss"][fact], dict(stage=2, kind="changed"))
        self.assertEqual(result["stages"][-1]["status"][fact], "exact")

    def test_hourly_slowdown_recovery_and_host_reserve(self):
        ledger = self.ledger()
        rate = ledger.rate
        now = time.time()
        self.assertEqual(rate.state["effective"], 8)
        rate.reduce(now, "429")
        rate.reduce(now+1, "429")
        self.assertEqual(rate.state["effective"], 4)
        with ledger.db:
            ledger.db.execute("INSERT INTO calls(sent,state,cost) VALUES(?, 'ok',10)", (now+120,))
        rate.tick(ledger.db, now+3601)
        self.assertEqual(rate.state["effective"], 5)
        with ledger.db:
            ledger.db.executemany("INSERT INTO calls(sent,state,cost) VALUES(?, '429',0)", [(now+3650,)]*2)
        rate.tick(ledger.db, now+7202)
        self.assertEqual(rate.state["effective"], 4)
        rate.tick(ledger.db, now+7203)
        self.assertEqual(rate.state["effective"], 4)

    def test_restart_keeps_uncertain_cost_and_reduces_rate(self):
        first = budget.Ledger(self.root, self.plan)
        first.reserve("job/review", "a", 5000, 1000, 100)
        first.close()
        second = self.ledger()
        self.assertEqual(second.rate.state["effective"], 4)
        self.assertEqual(tuple(second.db.execute("SELECT state,cost FROM calls").fetchone()),
                         ("interrupted", 5000))

    def test_caps_stop_and_review_budget(self):
        ledger = self.ledger()
        with self.assertRaises(budget.Halt):
            ledger.reserve("job/review", "a", budget.REVIEW+1, 10, 10)
        with self.assertRaises(budget.Halt):
            ledger.reserve("job", "b", campaign.TOTAL+1, 10, 10)
        (self.root / "STOP").touch()
        with self.assertRaises(budget.Halt):
            ledger.reserve("job", "c", 1, 10, 10)

    def test_usage_settles_and_replay_skips_dispatch(self):
        ledger = self.ledger()
        def fake(messages, *, limit, reserve, settle):
            num = reserve(b"request", limit)
            settle(num, Usage(in_tok=100, cached_tok=10, out_tok=3), 1)
            return Reply(text='{"answer":1}')
        with patch.object(project_review, "model_key", return_value="fixture"), \
                patch.object(project_review, "Savant", return_value=fake):
            for _ in range(2):
                self.assertEqual(ledger.call("job", "role", {}), {"answer": 1})
            with self.assertRaises(ValueError):
                ledger.call("job", "role", dict(changed=True))
        self.assertEqual(tuple(ledger.db.execute("SELECT count(*),sum(cost) FROM calls").fetchone()), (1, 10600))


if __name__ == "__main__":
    unittest.main()
