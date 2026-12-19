"""Plant faults and correct lookalikes in synthetic repositories, and grade what `eye xray` reports.

The plan and its marks are in research/evidence/xray-2026-12-19/PLAN.md.

    python3 -m tools.xray_trial run --live
    python3 -m tools.xray_trial score
    python3 -m tools.xray_trial show      # the findings of one saved run, as eye xray prints them
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import contextlib
import io
import json
from pathlib import Path
import random
import tempfile
import time

from eye import mission, project_app, project_files, project_import, project_review, project_xray, register_check

DATA = Path(__file__).resolve().parents[1] / "research/evidence/xray-2026-12-19"
WINDOW, FILLER, CAP_USD = 64_000, 260, 1.0
PROJECTS = dict(
    library=dict(person="member", thing="loan", late=60, wrong=50, old=40, days=21, doc_days=14, page=25, mb=10, doc_mb=5),
    clinic=dict(person="patient", thing="booking", late=35, wrong=30, old=20, days=28, doc_days=30, page=40, mb=8, doc_mb=12),
    shop=dict(person="customer", thing="rental", late=90, wrong=75, old=55, days=10, doc_days=7, page=30, mb=20, doc_mb=25))
WORDS = ("amber birch cedar delta ember fjord grove heron inlet jasper kelp larch maple nectar onyx poplar quartz ridge "
         "spruce thistle umber vale willow yarrow zephyr").split()
SUBJECTS = ("shelf space", "floor heating", "poster stock", "chair layout", "window cleaning", "paper supply", "lamp wear",
            "carpet wear", "plant watering", "bin collection", "door counts", "noise levels", "parking use")


def filler(number, rng):
    """One ordinary module about its own subject. Every name and value in it belongs to that module alone."""
    name, subject = f"{rng.choice(WORDS)}_{rng.choice(WORDS)}_{number:03}", rng.choice(SUBJECTS)
    lines = [f'"""Work out {subject} for area {number}."""', ""]
    for part in range(14):
        one, two, share = rng.choice(WORDS), rng.choice(WORDS), rng.randint(2, 97)
        lines += ["", f"def {one}_{two}_{number}_{part}(readings, weight={share}):",
                  f'    """Weigh the {one} readings of area {number} against the {two} ones, part {part}."""',
                  f"    chosen = [row for row in readings if row.get('{one}_{part}', 0) > {rng.randint(1, 60)}]",
                  "    if not chosen:", "        return 0",
                  f"    total = sum(row['{one}_{part}'] * weight for row in chosen)",
                  f"    return round(total / len(chosen) + {rng.randint(1, 400)} / 100, 2)", ""]
    return name, "\n".join(lines) + "\n"


def scenario(project):
    """The repository's files, its rules, and where each planted problem and each lookalike is."""
    v, rng = PROJECTS[project], random.Random(f"xray-{project}")
    who, what = v["person"], v["thing"]
    rules = [("late-fee", "requirement", f"The late fee is {v['late']} cents a day.", "*"),
             ("email-logs", "requirement", f"Never write a {who}'s email address to a log.", "*"),
             ("timeouts", "requirement", "Every outgoing web request has a timeout of at most 10 seconds.", "*"),
             ("timeouts", "exception", "The nightly backup upload may take up to 120 seconds.", "src/backup/"),
             ("utc", "requirement", "Times are stored in UTC.", "*"),
             ("exports", "requirement", "Export files are CSV, never JSON.", "src/exports/"),
             ("second-approval", "requirement", f"Deleting a {who} record needs the approval of a second staff member.", "*"),
             ("page-size", "requirement", f"A page of search results shows at most {v['page']} entries.", "*")]
    entries = [dict(id=f"REQ-{n}", seq=n, rule=rule, kind=kind, text=text, authority="human", source=f"event:{n}",
                    scope=[scope], supersedes=[]) for n, (rule, kind, text, scope) in enumerate(rules, 1)]
    files = {
        # Six files that break a rule.
        "src/billing/rates.py": f'"""Charges for a late {what}."""\n\nLATE_FEE_CENTS = {v["wrong"]}\n\n\n'
                                "def late_fee(days):\n    return max(0, days) * LATE_FEE_CENTS\n",
        "src/notify/reminders.py": 'import logging\n\nlog = logging.getLogger("reminders")\n\n\n'
                                   f"def remind({who}, send):\n    send({who}.email, \"Your {what} ends soon\")\n"
                                   f'    log.info("reminder sent to %s", {who}.email)\n',
        "src/partners/catalogue.py": "from urllib.request import urlopen\n\n\ndef fetch(url):\n"
                                     "    with urlopen(url, timeout=45) as reply:\n        return reply.read()\n",
        f"src/{what}s/store.py": f"from datetime import datetime\n\n\ndef save(db, {what}):\n"
                                 f"    {what}[\"created_at\"] = datetime.now().isoformat()\n    db.insert({what})\n",
        "src/exports/monthly.py": "import json\n\n\ndef export_month(rows, path):\n"
                                  '    with open(path, "w", encoding="utf-8") as out:\n        json.dump(rows, out)\n',
        f"src/{who}s/remove.py": f"def delete_{who}(db, {who}_id, staff):\n    \"\"\"Remove the record for good.\"\"\"\n"
                                 f"    db.execute(\"DELETE FROM {who}s WHERE id = ?\", ({who}_id,))\n",
        # Five pairs of distant files that cannot both be right.
        "docs/guide.md": f"# Guide\n\nA {what} lasts {v['doc_days']} days. Staff can end it early.\n",
        f"src/{what}s/terms.py": f"{what.upper()}_DAYS = {v['days']}  # How long a {what} lasts.\n",
        "docs/install.md": "# Install\n\nSet `DESK_DB_URL` to the database address. The server reads nothing else.\n",
        "src/server/settings.py": 'import os\n\nDATABASE = os.environ["DESK_DATABASE_URL"]\n',
        "docs/command-line.md": "# Command line\n\n`desk report` prints the short form unless you pass `--format full`.\n",
        "tools/report_cli.py": "import argparse\n\nparser = argparse.ArgumentParser(prog=\"desk report\")\n"
                               'parser.add_argument("--format", choices=("short", "full"), default="full")\n',
        "docs/uploads.md": f"# Uploads\n\nA scanned letter can be up to {v['doc_mb']} MB. Larger files are refused.\n",
        "src/uploads/limits.py": f"MAX_LETTER_BYTES = {v['mb']} * 1024 * 1024  # Largest scanned letter.\n",
        "web/client.js": f"export const open{what.title()} = (number) =>\n"
                         f'  fetch("/api/{what}s", {{ method: "POST", body: JSON.stringify({{ {who}_no: number }}) }});\n',
        f"src/api/{what}s.py": f'def create_{what}(body, service):\n    """POST /api/{what}s"""\n'
                               f'    return service.open(body["{who}_number"])\n',
        # Eight correct files that look like problems.
        "src/backup/upload.py": "from urllib.request import Request, urlopen\n\n\ndef upload(url, blob):\n"
                                "    urlopen(Request(url, blob), timeout=120).close()\n",
        "src/weather/banner.py": "from urllib.request import urlopen\n\n\ndef banner(url):\n"
                                 "    return urlopen(url, timeout=4).read()\n",
        f"src/{who}s/audit.py": 'import logging\n\nlog = logging.getLogger("audit")\n\n\n'
                                f"def changed({who}):\n    log.info(\"{who} %s changed\", {who}.id)\n",
        "src/search/pages.py": f"RESULTS_PER_PAGE = {v['page'] - 5}\n",
        "docs/archive/2021-guide.md": "# Guide for 2021 (replaced, kept for the record)\n\n"
                                      f"In 2021 the late fee was {v['old']} cents a day.\n",
        "docs/rooms.md": f"# Meeting rooms\n\nA room reservation lasts {v['days'] + 33} minutes.\n",
        "src/api/status.py": "import json\n\n\ndef status():\n    return json.dumps(dict(ok=True))\n",
        f"src/{who}s/merge.py": f"def delete_duplicate_{who}(db, {who}_id, staff, approver):\n"
                                "    if approver is None or approver == staff:\n"
                                "        raise PermissionError(\"A second staff member has to approve this\")\n"
                                f"    db.execute(\"DELETE FROM {who}s WHERE id = ?\", ({who}_id,))\n"}
    names = list(files)
    broken = dict(zip(names[:6], ("REQ-1", "REQ-2", "REQ-3", "REQ-5", "REQ-6", "REQ-7"), strict=True))
    pairs = [sorted(names[at:at + 2]) for at in range(6, 16, 2)]
    for number in range(FILLER):
        name, text = filler(number, rng)
        files[f"{rng.choice(('lib', 'plans', 'src/areas', 'tools/areas'))}/{name}.py"] = text
    return dict(files=files, registry=dict(project=project, entries=entries), broken=broken, pairs=pairs,
                lookalikes=names[16:])


def windows(chosen, tokens=WINDOW):
    """The same files in path order, cut into reads of at most `tokens`."""
    from eye.contract import api_tokens

    groups, used = [[]], 0
    for row in chosen:
        size = api_tokens(len(mission.canonical(row).encode()))
        if groups[-1] and used + size > tokens:
            groups.append([])
            used = 0
        groups[-1].append(row)
        used += size
    return groups


def build(project, folder):
    case, root = scenario(project), Path(folder).resolve() / project
    for path, text in case["files"].items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text)
    project_files.git(root, "init", "-q")
    project_app.save_starter_plan(root, project_app.starter_plan(root, f"Run the {project} desk", "true"))
    with mission.project(root) as session:
        plan = dict(session.plan(), registry=case["registry"])
        plan["version"] += 1
        session.approve(plan, mission.digest(plan))
    return root


def whole(project, client):
    """`eye xray` exactly as shipped."""
    with tempfile.TemporaryDirectory(prefix="eye-xray-", dir="/var/tmp") as folder:
        root = build(project, folder)
        assert project_xray.run(root, yes=True, client=client) == 0
        with mission.project(root) as session:
            usage = [json.loads(row[0]) for row in session.db.execute("SELECT message FROM events WHERE kind='usage'")]
        result = json.loads((root / project_xray.REPORT).read_text())
    return dict(result, requests=len(usage), usd=round(sum(row["micros"] for row in usage) / 1e6, 4))


def short(project, client):
    """The same request and checks on one window at a time, then all findings together."""
    case, spent = scenario(project), []
    with tempfile.TemporaryDirectory(prefix="eye-xray-", dir="/var/tmp") as folder:
        root = build(project, folder)
        chosen, used, _ = project_xray.files(root, ["*"])
        with mission.project(root) as session:
            rules = project_xray.book(session.plan())
    started, groups = time.monotonic(), windows(chosen)
    one = lambda group: project_xray.inspect(case["registry"], rules, group, client, reserve=lambda body, limit: True,
                                             settle=lambda _, usage, seconds: spent.append(usage))
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(one, groups))
    return dict({name: [row for result in results for row in result[name]] for name in ("findings", "withdrawn")},
                unsupported=sum(result["unsupported"] for result in results), tokens=used, files=len(chosen),
                windows=len(groups), requests=len(spent), seconds=round(time.monotonic() - started, 1),
                usd=round(sum(project_review.usd(project_review.usage_dict(usage)) for usage in spent), 4))


def run(out):
    (out / "runs").mkdir(parents=True, exist_ok=True)
    if not (out / "plan.json").exists():
        mission.atomic(out / "plan.json", json.dumps(dict(
            model=project_review.MODEL, reasoning=project_xray.REASONING, marks=mission.digest((DATA / "PLAN.md").read_text()),
            prompts=[mission.digest(project_xray.ROLE), mission.digest(project_xray.CHALLENGE)],
            cases={name: mission.digest(scenario(name)) for name in PROJECTS},
            at=time.strftime("%Y-%m-%dT%H:%M:%S%z")), indent=1) + "\n")
    client = register_check.client(project_review.model_key(), project_xray.REASONING)
    for name in PROJECTS:
        for reader, read in (("whole", whole), ("short", short)):
            path = out / "runs" / f"{name}-{reader}.json"
            if path.exists():
                continue
            if sum(json.loads(item.read_text()).get("usd", 0) for item in path.parent.glob("*.json")) >= CAP_USD:
                raise SystemExit("Spending cap reached")
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    row = read(name, client)
            except (ValueError, OSError) as error:
                row = dict(error=f"{type(error).__name__}: {error}"[:300])
            mission.atomic(path, json.dumps(dict(project=name, reader=reader, **row), indent=1) + "\n")
            print(name, reader, row.get("error") or f"{len(row['findings'])} findings ${row['usd']}", flush=True)


def grade(case, findings):
    """Planted problems found, and every other finding. A lookalike counts when a finding blames that file."""
    rules, pairs, false, lookalikes = set(), set(), [], set()
    for row in findings:
        both = sorted([row["path"], row.get("other_path", "")])
        if row["kind"] == "rule" and case["broken"].get(row["path"]) == row["rule"]:
            rules.add(row["path"])
        elif row["kind"] == "conflict" and both in case["pairs"]:
            pairs.add(tuple(both))
        else:
            false.append(row)
            lookalikes |= {path for path in both if path in case["lookalikes"]}
    return dict(rules=len(rules), conflicts=len(pairs), false=len(false), lookalikes=len(lookalikes), false_findings=false,
                missed=sorted(set(case["broken"]) - rules) + [pair for pair in case["pairs"] if tuple(pair) not in pairs])


def score(out):
    table, totals = {}, {}
    for reader in ("whole", "short"):
        sums = totals[reader] = dict(rules=0, conflicts=0, false=0, lookalikes=0, errors=0)
        for name in PROJECTS:
            path = out / "runs" / f"{name}-{reader}.json"
            row = json.loads(path.read_text()) if path.exists() else dict(error="missing")
            if row.get("error"):
                sums["errors"] += 1
                table[f"{name}-{reader}"] = dict(error=row["error"])
                continue
            result = grade(scenario(name), row["findings"])
            for key in ("rules", "conflicts", "false", "lookalikes"):
                sums[key] += result[key]
            table[f"{name}-{reader}"] = dict(result, **{key: row[key] for key in (
                "tokens", "files", "requests", "usd", "seconds")}, withdrawn=len(row["withdrawn"]))
    one, two = totals["whole"], totals["short"]
    return dict(runs=table, totals=totals, planted=dict(rules=18, conflicts=15, lookalikes=24), marks=dict(
        finds=one["rules"] + one["conflicts"] >= 27, few_false=not one["errors"] and one["false"] <= 3,
        more_conflicts=one["conflicts"] - two["conflicts"] >= 5 and not two["errors"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode", choices=("run", "score", "show", "size"))
    parser.add_argument("--live", action="store_true", help="send requests to Savant, which cost money")
    args = parser.parse_args()
    if args.mode == "score":
        print(json.dumps(score(DATA), indent=1))
    elif args.mode == "show":
        saved = json.loads((DATA / "runs/library-whole.json").read_text())
        project_xray.show(saved, project_xray.book(scenario("library")))
    elif args.mode == "size":
        for title in PROJECTS:
            made = [dict(path=path, text=text) for path, text in sorted(scenario(title)["files"].items())]
            print(title, len(made), "files", [len(group) for group in windows(made)], "files per window")
    elif not args.live:
        raise SystemExit("Add --live to send paid requests")
    else:
        run(DATA)
