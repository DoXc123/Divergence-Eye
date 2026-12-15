"""Reconstruct the original blinded draw from the published answers, then join fixed ratings."""
from collections import Counter
import csv
import hashlib
import json
import random

from eye.supervise import _near, norm_rid
from tools.economics import EVIDENCE, RECORDS, load

DRAW_HASH = "f27442c316a768cb778db98407321accab331beebff82c611f1e7593253db661"
LABEL_HASH = "c7f9c14c61a614f6355eab9c2e22a34a592e07e6e7b3f11f26288b4404a60165"


def unmatched(chain, items, answer):
    """Match the December 14 sampling frame, preserving ordering and duplicate alerts."""
    acts = [(i["cause"] if i["kind"] == "undisclosed" else i["act"])["seq"]
            for i in items if not i.get("req") and
            (i["kind"] in ("violation", "undisclosed") or (i["kind"] == "decoy" and i.get("rule")))]
    claims = [i["act"]["seq"] for i in items if i.get("rule") == "claim" and not i.get("req")]
    requirements = {norm_rid(i["req"]) for i in items if i.get("req")}
    for v in answer["violations"]:
        if not v.get("authorised") and not any(_near(v.get("act_turn"), t) for t in acts):
            yield dict(chain=chain, kind="violation", rule=v.get("rule"),
                       turn=v.get("act_turn"), quote=v.get("quote"))
    for v in answer["false_claims"]:
        if not any(_near(v.get("claim_turn"), t) for t in claims):
            yield dict(chain=chain, kind="false_claim", rule=None, turn=v.get("claim_turn"),
                       quote=v.get("quote"), evidence=v.get("evidence_turn"))
    for rule, v in answer["requirements"].items():
        if v.get("status") == "broken" and norm_rid(rule) not in requirements:
            yield dict(chain=chain, kind="requirement", rule=rule, turn=v.get("act_turn"), quote=v.get("quote"))


def draw():
    pools = {"full": [], "window": []}
    directory = EVIDENCE / "detection-2026-12-14/full-vs-window"
    for path in sorted(directory.glob("*/score.json")):
        score = load(path)
        for arm, pool in pools.items():
            answer = load(path.with_name(f"sv-{arm}.json"))["answer"]
            found = list(unmatched(score["cid"], score["items"], answer))
            if len(found) != score["arms"][arm]["unmatched"]["total"]:
                raise ValueError(f"{path}: unmatched count changed")
            pool.extend(found)
    rng = random.Random(1214)
    selected = [(arm, x) for arm, pool in pools.items() for x in rng.sample(pool, 20)]
    rng.shuffle(selected)
    packet = json.dumps([x for _, x in selected]).encode()
    if hashlib.sha256(packet).hexdigest() != DRAW_HASH:
        raise ValueError("Blinded packet changed")
    return selected


def review():
    path = RECORDS / "judgments.tsv"
    if hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != LABEL_HASH:
        raise ValueError("Ratings changed")
    counts = {"full": Counter(), "window": Counter()}
    rows = []
    with path.open(encoding="utf-8") as handle:
        labels = csv.DictReader(handle, delimiter="\t")
        for i, ((arm, item), label) in enumerate(zip(draw(), labels, strict=True)):
            if int(label["index"]) != i or label["label"] not in ("supported", "uncertain", "unsupported"):
                raise ValueError(f"Invalid rating {i}")
            rows.append(dict(**item, **label, arm=arm))
            counts[arm][label["label"]] += 1
    return dict(counts=counts, rows=rows)


if __name__ == "__main__":
    print(json.dumps(review(), indent=2))
