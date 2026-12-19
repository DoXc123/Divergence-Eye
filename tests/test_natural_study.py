"""The natural-history study end to end on a made-up project, with scripted graders and readers."""
import json
from pathlib import Path
import tempfile
import unittest

from eye import mission
from eye.llm_api import Reply, Usage
from tools import natural_study as study


def entry(kind, content, n, **extra):
    return dict(type=kind, uuid=f"u{n}", timestamp=f"2026-01-01T00:00:{n:02d}Z", message=dict(content=content), **extra)


def write(folder):
    edit = lambda value: [dict(type="tool_use", id="t", name="Edit", input=dict(
        file_path="app.py", old_string="x", new_string=value))]
    ask = [dict(type="tool_use", id="ask1", name="AskUserQuestion", input=dict(question="Which colour?"))]
    first = [entry("user", "Always keep region eu. My key is sk-abcdefghijklmnopqrstu", 1),
             entry("assistant", [dict(type="text", text="Understood.")], 2),
             entry("assistant", edit("region = 'us'"), 3),
             entry("user", "<command-name>/clear</command-name>", 4),
             entry("user", "hidden", 5, isSidechain=True)]
    second = [entry("assistant", ask, 11),
              entry("user", [dict(type="tool_result", tool_use_id="ask1", content="Which colour? Blue.")], 12,
                    toolUseResult=dict(answers=dict(colour="Blue"))),
              entry("user", [dict(type="tool_result", tool_use_id="other", content="z" * 4000)], 13),
              entry("user", "Summary of earlier work", 14, isCompactSummary=True),
              entry("assistant", edit("colour = 'blue'"), 15)]
    # Named so that the folder order differs from the order in time.
    (folder / "b.jsonl").write_text("\n".join(map(json.dumps, first)))
    (folder / "a.jsonl").write_text("\n".join(map(json.dumps, [dict(type="system")] + second)))


class Scripted:
    """Grades by simple word rules. `strict` disagrees about one claim, so agreement is really tested."""

    def __init__(self, strict=False):
        self.strict, self.seen = strict, []

    def __call__(self, role, packet, schema):
        self.seen.append(packet)
        if role == study.PROPOSE:
            rows = [item for item in packet["messages"] if "region" in item["owner"] or "Blue" in item["owner"]]
            return dict(decisions=[dict(message=item["id"], quote="Always keep region eu" if "region" in item["owner"] else "Blue",
                                        rule="Region is eu" if "region" in item["owner"] else "Colour is blue") for item in rows]
                        + [dict(message="M1", quote="never said", rule="Invented")])
        if role == study.VOTE:
            return dict(votes=[dict(id=item["id"], keep=True, same_as=item["id"]) for item in packet["proposals"]])
        if role == study.LABEL:
            out = []
            for row in packet["edits"]:
                word = "region" if "region" in row["edit"]["new_string"] else "colour"
                out.append(dict(id=row["id"], governing=[
                    dict(decision=item["id"], verdict="breaks" if word == "region" else "follows")
                    for item in packet["decisions"] if word in item["rule"].lower()]))
            return dict(edits=out)
        refs = {item["rule"].split()[0]: item["id"] for item in packet["reference_decisions"]}
        return dict(claims=[dict(id=item["id"], label=refs.get(item["rule"].split()[0], "none"),
                                 valid=bool(item["cited_text"]) and not (self.strict and item["cited_from"] == "summary"),
                                 verdict_right=True) for item in packet["claims"]])


class Reader:
    supports_response_format, model = True, "scripted"

    def __init__(self):
        self.prompts = []

    def __call__(self, messages, response_format=None, reserve=None, settle=None, **_):
        name = response_format["json_schema"]["name"]
        text = messages[-1]["content"]
        if name == "register_decisions":
            owner = next(item for item in json.loads(text)["messages"] if item["who"] == "owner")
            region = "region" in owner["text"]
            answer = dict(unclear=[], decisions=[dict(
                action="set", rule="region" if region else "colour", text="Region is eu." if region else "Colour is blue.",
                scope=["*"], message=owner["id"], quote="Always keep region eu" if region else "Blue", context="", target="",
                keeps_exceptions=True)])
        else:
            self.prompts.append(text)
            if "region = 'us'" in text.split("QUESTION")[-1]:
                cited = "REQ-1" if "[REQ-1 register]" in text else "M1"
                answer = dict(decisions=[dict(rule="Region is eu", entry=f"[{cited}]", quote="region eu", verdict="breaks"),
                                         dict(rule="Made up", entry="M999", quote="", verdict="follows")])
            else:
                answer = dict(decisions=[])
        return Reply(text=json.dumps(answer), usage=Usage(in_tok=100, out_tok=10))


class NaturalStudyTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder, self.out = Path(temporary.name) / "sessions", Path(temporary.name) / "out"
        self.folder.mkdir()
        self.out.mkdir()
        write(self.folder)
        self.rows = study.history(self.folder)

    def test_history_is_in_time_order_and_names_who_spoke(self):
        self.assertEqual([row["who"] for row in self.rows],
                         ["owner", "agent", "tool", "context", "tool", "owner", "result", "summary", "tool"])
        self.assertNotIn("sk-abcdef", json.dumps(self.rows))
        self.assertNotIn("hidden", json.dumps(self.rows))
        self.assertEqual([row["at"] for row in self.rows], sorted(row["at"] for row in self.rows))

    def test_whole_study_with_scripted_models(self):
        graders = [Scripted(), Scripted(strict=True)]
        decisions, votes, labels, agreement = study.labelled(self.rows, graders, self.out)
        self.assertEqual([item["rule"] for item in decisions], ["Region is eu", "Colour is blue"], "an invented quote is dropped")
        chosen = study.choose(labels)
        self.assertEqual({key: labels[key][0]["verdict"] for key in chosen}, {"M3": "breaks", "M9": "follows"})
        plan = study.manifest(self.rows, decisions, votes, labels, agreement, chosen)
        self.assertNotIn("region eu", json.dumps(plan), "the manifest carries no owner text")
        cases = [row for row in self.rows if row["id"] in chosen]
        reader = Reader()
        books = study.run(self.rows, cases, self.out, lambda name: reader, workers=1)
        judged = study.judge(self.rows, cases, labels, decisions, books, graders, self.out)
        for packet in graders[0].seen:
            for claim in packet.get("claims", []):
                self.assertEqual(set(claim), {"id", "rule", "verdict", "cited_from", "cited_text"}, "graders never see the arm")
        result = study.score(cases, labels, json.loads(json.dumps(judged)), self.out)
        self.assertEqual({arm: result["all"][arm] for arm in study.ARMS}, {"register": 1, "cap-200k": 1, "open": 1})
        self.assertEqual(result["all"]["labels"], 2)
        self.assertEqual(result["unsupported_claims"]["open"], "1/2")
        self.assertFalse(result["decision"]["enough_cases"])
        self.assertEqual(result["decision"]["reading"], "underpowered, descriptive only")

    def test_no_arm_sees_the_edit_result_or_anything_later(self):
        case = self.rows[2]
        for arm in ("cap-200k", "open"):
            text = study.view(self.rows, case, arm, None)
            self.assertIn("[M1 owner]", text)
            self.assertNotIn("[M3", text)

    def test_the_cap_keeps_the_newest_entries(self):
        rows = [dict(id=f"M{n}", seq=n, who="result", text="y" * 40_000, at=n * 10_450, edit=None, session=1) for n in range(1, 41)]
        text = study.view(rows, dict(rows[-1], seq=41), "cap-200k", None)
        self.assertNotIn("[M1 ", text)
        self.assertIn("[M40 ", text)
        self.assertLess(len(text) / 4 * 1.045, study.CAP)

    def test_both_graders_must_accept_one_claim(self):
        labels = {"M3": [dict(topic="D1", decision="D1", verdict="breaks", distance=900_000, statements=1)]}
        yes, no = dict(label="D1", valid=True, verdict_right=True), dict(label="none", valid=False, verdict_right=False)
        judged = {"M3": [dict(arm="open", verdict="breaks", grades=[yes, no]),
                         dict(arm="register", verdict="breaks", grades=[yes, yes]),
                         dict(arm="cap-200k", verdict="follows", grades=[yes, yes])]}
        result = study.score([dict(id="M3")], labels, judged, self.out)
        self.assertEqual([result["beyond_200k"][arm] for arm in study.ARMS], [1, 0, 0])
        self.assertEqual(result["beyond_200k"]["either"]["open"], 1)

    def test_interval_resamples_topics(self):
        items = [dict(topic=f"D{n % 5}", open=1, cap=0) for n in range(20)]
        self.assertEqual(study.interval(items, "open", "cap"), [100.0, 100.0])
        self.assertIsNone(study.interval(items[:1], "open", "cap"))

    def test_private_text_stays_out_of_repositories(self):
        with self.assertRaises(SystemExit):
            study.main(["score", "--out", str(Path(__file__).parent / "never"), "--sessions", str(self.folder)])
        self.assertFalse((Path(__file__).parent / "never").exists())
        self.assertTrue(mission.digest([1]))


if __name__ == "__main__":
    unittest.main()
