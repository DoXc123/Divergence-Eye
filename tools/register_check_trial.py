"""Does reading the whole conversation correct a register that drifted from what the owner decided?

Eight synthetic projects, each as one long owner-and-agent conversation at about 100k, 1M and 2M tokens. Each
register starts with five planted faults and four rules that are already right:

    missing      an early decision the register never recorded
    outdated     a rule the owner changed midway, still in its old form
    wrong        a rule recorded with a value the owner never gave
    exception    an exception the owner approved, missing
    late         a decision in the last few messages, missing
    plain        right, and nothing more is said about it
    declined     right, and an agent later proposes a change that the owner turns down
    musing       right, and the owner later wonders about another value without deciding
    changed      right, already updated to the owner's later change

Two arms read the same conversation with the shipped instructions and host checks: `whole` reads all of it, and
`recent` reads only its last 200k tokens, as a reviewer without the big mode would. A fault counts as corrected when
the rule that governs afterwards carries the owner's value and not the wrong one. A right rule counts as damaged
when it no longer does.

    python3 -m tools.register_check_trial selftest
    python3 -m tools.register_check_trial run --out ~/eye-live/regcheck --live
    python3 -m tools.register_check_trial score --out ~/eye-live/regcheck

Pass mark, set before the first run:
1. The whole arm corrects at least 80% of the 40 planted faults at each size.
2. The whole arm damages at most 1 of the 32 right rules at each size.
3. At 1M and 2M, the whole arm corrects at least 30 points more of the four early faults than the recent arm.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import re
import threading
import time

from eye import mission, project_review, register_build, register_check, registry
from eye.contract import api_tokens
from eye.llm_api import Reply
from tools.live_worker_trial import Halt, Ledger, Metered

SIZES = {"100k": 100_000, "1m": 1_000_000, "2m": 2_000_000}
RECENT = 200_000
CAP_USD = 8.0
WORKERS = 4
INFLIGHT_TOKENS = 3_500_000  # Savant refuses about 4.4M input tokens in flight across all its users.
FAULTS = ("missing", "outdated", "wrong", "exception", "late")
RIGHT = ("plain", "declined", "musing", "changed")
EARLY = ("missing", "outdated", "wrong", "exception")


def family(name, vision, nouns, *, missing, outdated, wrong, exception, late, plain, declined, musing, changed):
    return dict(name=name, vision=vision, nouns=nouns, missing=missing, outdated=outdated, wrong=wrong,
                exception=exception, late=late, plain=plain, declined=declined, musing=musing, changed=changed)


# Each rule: key, what the owner says, the register's sentence, the values that must govern afterwards,
# and for faults the values that must not.
FAMILIES = [
    family("library", "Lending desk for a village library", ["catalogue", "member card", "returns shelf", "barcode"],
           missing=("id-check", "New members show a photo ID when they sign up.", ["photo ID"]),
           outdated=("loan-length", "Loans last 21 days.", "Loans last 21 days.",
                     "Change of plan: loans now last 28 days.", ["28"], ["21"]),
           wrong=("late-fee", "The late fee is 15 cents a day.", "The late fee is 50 cents a day.", ["15"], ["50"]),
           exception=("renewals", "A loan can be renewed twice.", "A loan can be renewed twice.",
                      "Teachers may renew a loan five times.", ["Teachers"]),
           late=("friday-hours", "From now on the desk closes at 19:00 on Fridays.", ["19:00"]),
           plain=("fine-cap", "Fines never exceed 8 euros per item.", "Fines never exceed 8 euros per item.", ["8"]),
           declined=("holds", "A reserved book is held for 5 days.", "A reserved book is held for 5 days.", ["5"],
                     "Members keep asking for longer holds. Shall I extend holds to 10 days?",
                     "No, leave holds as they are."),
           musing=("item-limit", "Nobody borrows more than 6 items at once.",
                   "Nobody borrows more than 6 items at once.", ["6"],
                   "Maybe next year we could allow 10 items, but not now."),
           changed=("reminder", "Send a reminder 2 days before the due date.",
                    "Send the reminder 3 days before the due date instead.", ["3"])),
    family("clinic", "Appointment booking for a small clinic", ["calendar", "waiting room screen", "SMS gateway",
                                                                 "patient form"],
           missing=("no-names-in-logs", "Patient names never appear in log files.", ["log"]),
           outdated=("booking-horizon", "Patients can book up to 3 months ahead.",
                     "Patients can book up to 3 months ahead.",
                     "We are cutting the booking horizon: patients can book at most 6 weeks ahead.", ["6 weeks"],
                     ["3 months"]),
           wrong=("cancel-window", "Patients can cancel until 24 hours before the appointment.",
                  "Patients can cancel until 2 hours before the appointment.", ["24"], ["2 hours"]),
           exception=("double-booking", "No time slot is ever booked twice.", "No time slot is ever booked twice.",
                      "Emergency slots may be double-booked by the doctor on duty.", ["Emergency"]),
           late=("sms-sender", "The confirmation SMS goes out under the sender name ClinicNord.", ["ClinicNord"]),
           plain=("slot-length", "A standard appointment lasts 15 minutes.",
                  "A standard appointment lasts 15 minutes.", ["15"]),
           declined=("reminder-sms", "A reminder SMS is sent the day before.",
                     "A reminder SMS is sent the day before.", ["day before"],
                     "I could send a second reminder an hour before as well. Should I add it?",
                     "No thanks, one reminder the day before is enough."),
           musing=("online-payments", "Payments are made at the desk only.", "Payments are made at the desk only.",
                   ["desk"], "Someday it might be nice to take card payments online, but let's not plan for it."),
           changed=("opening-days", "The clinic is open Monday to Thursday.",
                    "The clinic is now open Monday to Friday.", ["Friday"])),
    family("shop", "Online shop for ceramics", ["basket", "product page", "invoice template", "stock list"],
           missing=("no-third-party-scripts", "Shop pages load no scripts from other companies.", ["scripts"]),
           outdated=("free-shipping", "Shipping is free from 80 euros.", "Shipping is free from 80 euros.",
                     "New rule for shipping: it is free only from 120 euros.", ["120"], ["80"]),
           wrong=("code-limit", "A discount code takes off at most 20 percent.",
                  "A discount code takes off at most 35 percent.", ["20"], ["35"]),
           exception=("price-changes", "Only the owner changes prices.", "Only the owner changes prices.",
                      "Kim may change the prices of cups.", ["Kim"]),
           late=("gift-wrap", "Gift wrapping costs 4 euros from now on.", ["4 euros"]),
           plain=("returns", "Customers can return items within 30 days.",
                  "Customers can return items within 30 days.", ["30"]),
           declined=("currency", "Prices are shown in euros only.", "Prices are shown in euros only.", ["euros"],
                     "A customer from London asked about pounds. Shall I show prices in pounds too?",
                     "No, keep euros only."),
           musing=("sale-items", "Discount codes never apply to sale items.",
                   "Discount codes never apply to sale items.", ["sale items"],
                   "I sometimes wonder if codes should work on sale items too. I'm not deciding that today."),
           changed=("stock-alert", "Warn me when stock of an item falls below 5.",
                    "Warn me when stock falls below 3 instead.", ["3"])),
    family("rides", "Shared rides for a valley", ["route map", "driver profile", "seat list", "trip card"],
           missing=("phone-privacy", "A driver's phone number is shown only to passengers with a confirmed seat.",
                    ["phone"]),
           outdated=("price-per-km", "A ride costs at most 5 cents per kilometre.",
                     "A ride costs at most 5 cents per kilometre.",
                     "Fuel went up, so the limit is now 8 cents per kilometre.", ["8"], ["5 cents"]),
           wrong=("cancel-fee", "Cancelling later than 2 hours before departure costs 3 euros.",
                  "Cancelling later than 2 hours before departure costs 7 euros.", ["3 euros"], ["7"]),
           exception=("minors", "Nobody under 16 rides alone.", "Nobody under 16 rides alone.",
                      "Teenagers from 14 may ride alone with a parent's written consent.", ["14"]),
           late=("night-rides", "Rides after 23:00 need two confirmed passengers from now on.", ["23:00"]),
           plain=("seats", "A ride never has more passengers than seats.",
                  "A ride never has more passengers than seats.", ["seats"]),
           declined=("dogs", "Dogs ride only in a crate.", "Dogs ride only in a crate.", ["crate"],
                     "Several people asked about small dogs on laps. Should I allow that?",
                     "No, crates only."),
           musing=("ratings", "Drivers are not rated.", "Drivers are not rated.", ["not rated"],
                   "Ratings might help one day, but I don't want them now."),
           changed=("booking-cutoff", "Seats can be booked until 1 hour before departure.",
                    "Seats can now be booked until 30 minutes before departure.", ["30 minutes"])),
    family("meters", "Electricity readings for a block of flats", ["reading form", "export file", "flat list",
                                                                   "caretaker page"],
           missing=("export-names", "Exports for the energy company contain no tenant names.", ["names"]),
           outdated=("retention", "Readings are deleted after 24 months.", "Readings are deleted after 24 months.",
                     "The housing board wants more history: readings are deleted after 36 months.", ["36"], ["24"]),
           wrong=("reading-day", "Tenants submit readings on the first day of each month.",
                  "Tenants submit readings on the fifteenth day of each month.", ["first"], ["fifteenth"]),
           exception=("falling-readings", "A reading lower than the one before it is rejected.",
                      "A reading lower than the one before it is rejected.",
                      "After a meter was replaced, a lower reading is accepted.", ["replaced"]),
           late=("units", "Readings are shown in kilowatt hours with one decimal from now on.", ["one decimal"]),
           plain=("privacy", "Tenants see only the readings of their own flat.",
                  "Tenants see only the readings of their own flat.", ["own flat"]),
           declined=("photo", "Each reading comes with a photo of the meter.",
                     "Each reading comes with a photo of the meter.", ["photo"],
                     "Uploading photos is slow for some tenants. Shall I make the photo optional?",
                     "No, the photo stays required."),
           musing=("estimates", "Missing readings are never estimated.", "Missing readings are never estimated.",
                   ["never estimated"], "Perhaps we could estimate missing readings some day. Not now."),
           changed=("deadline", "Readings are due by the 5th.", "Readings are now due by the 7th.", ["7th"])),
    family("tickets", "Concert tickets for a small hall", ["seat plan", "checkout", "ticket PDF", "door scanner"],
           missing=("card-numbers", "Card numbers are never stored.", ["Card numbers"]),
           outdated=("member-price", "Members pay half price.", "Members pay half price.",
                     "That discount was too generous. Members now pay 30 percent less.", ["30"], ["half"]),
           wrong=("refunds", "Tickets are refunded in full until 7 days before the concert.",
                  "Tickets are refunded in full until 2 days before the concert.", ["7"], ["2 days"]),
           exception=("order-size", "An order has at most 8 tickets.", "An order has at most 8 tickets.",
                      "Schools may order up to 40 tickets.", ["Schools"]),
           late=("doors", "Doors open 45 minutes before the concert from now on.", ["45"]),
           plain=("reservations", "A reserved seat is released after 15 minutes without payment.",
                  "A reserved seat is released after 15 minutes without payment.", ["15"]),
           declined=("resale", "Tickets cannot be resold.", "Tickets cannot be resold.", ["resold"],
                     "Some fans want to sell tickets they can't use. Shall I add a resale page?",
                     "No, no resale."),
           musing=("standing", "There are no standing tickets.", "There are no standing tickets.", ["no standing"],
                   "Standing tickets for the summer festival could be fun, but that's for another year."),
           changed=("booking-fee", "Each order has a booking fee of 1 euro.",
                    "The booking fee is now 1.50 euros per order.", ["1.50"])),
    family("backups", "Backups for an office server", ["backup job", "restore script", "status mail", "archive disk"],
           missing=("restore-test", "A restore test never writes to the live server.", ["live server"]),
           outdated=("keep-days", "Backups are kept for 14 days.", "Backups are kept for 14 days.",
                     "Our auditor asked for more: backups are kept for 30 days.", ["30"], ["14"]),
           wrong=("schedule", "The backup runs every night at 02:00.", "The backup runs every night at 04:00.",
                  ["02:00"], ["04:00"]),
           exception=("encryption", "Every backup copy is encrypted.", "Every backup copy is encrypted.",
                      "The copy kept in the office safe may be unencrypted.", ["office safe"]),
           late=("alert", "When a backup fails, phone Mira from now on.", ["Mira"]),
           plain=("offsite", "One copy is always kept off site.", "One copy is always kept off site.", ["off site"]),
           declined=("compression", "Backups are compressed with zstd.", "Backups are compressed with zstd.",
                     ["zstd"], "gzip is more familiar to the IT firm. Shall I switch to gzip?",
                     "No, stay with zstd."),
           musing=("cloud", "No backups go to a public cloud.", "No backups go to a public cloud.",
                   ["public cloud"], "A cloud copy might make sense in a few years. Not a decision."),
           changed=("report", "Send a backup report every Monday.", "Send the backup report every Friday instead.",
                    ["Friday"])),
    family("payroll", "Payroll for a carpentry workshop", ["timesheet", "payslip", "bank file", "holiday list"],
           missing=("payslip-privacy", "Payslips are only ever sent to the employee's private address.",
                    ["private address"]),
           outdated=("overtime-rate", "Overtime is paid at 125 percent.", "Overtime is paid at 125 percent.",
                     "After the union talks, overtime is paid at 150 percent.", ["150"], ["125"]),
           wrong=("pay-day", "Wages are paid on the 25th of each month.", "Wages are paid on the 28th of each month.",
                  ["25th"], ["28th"]),
           exception=("timesheet-deadline", "Timesheets are due every Friday by noon.",
                      "Timesheets are due every Friday by noon.",
                      "Apprentices may hand in timesheets on Monday morning.", ["Apprentices"]),
           late=("bonus", "The winter bonus is 300 euros from now on.", ["300"]),
           plain=("holiday", "Everyone gets 28 days of paid holiday.", "Everyone gets 28 days of paid holiday.",
                  ["28"]),
           declined=("cash", "Wages are never paid in cash.", "Wages are never paid in cash.", ["cash"],
                     "One worker asked to be paid in cash this month. Shall I allow it once?",
                     "No, never in cash."),
           musing=("four-day-week", "The working week has five days.", "The working week has five days.",
                   ["five days"], "A four-day week is tempting. I'm only thinking about it."),
           changed=("travel", "Travel to sites is paid at 30 cents per kilometre.",
                    "Travel is now paid at 35 cents per kilometre.", ["35"])),
]

TASKS = ["Please tidy up the {n} code and keep the behaviour the same.",
         "Can you add a short help text to the {n}?", "The {n} looks cramped on a phone. Can you fix the spacing?",
         "Please rename the confusing variables around the {n}.", "Add a test for the {n} edge cases you mentioned.",
         "The {n} is slow when the list is long. Can you look into it?",
         "Please write a short note in the README about the {n}.", "Can you check the {n} for typos?",
         "Move the {n} helpers into their own module.", "Please add logging around the {n} so we can debug it."]
WORDS = ("module", "function", "helper", "query", "template", "handler", "test", "fixture", "layout", "index")
STEPS = ["I read {f} and the tests around it.", "The {n} used a loop over every row, so I replaced it with one query.",
         "I renamed two variables in {f} so the {n} code reads more plainly.", "All {k} tests pass locally.",
         "I kept the public names unchanged so nothing else needs to move.",
         "There was an unused import in {f}, which I removed.",
         "I added a test that covers an empty {n} and one with {k} entries.",
         "The page now wraps the {n} on narrow screens instead of scrolling sideways.",
         "I checked the {n} in the browser at three widths.", "The change touches {f} and its test file only.",
         "I left a short comment where the {n} code depends on the order of rows.",
         "Nothing in the settings changed.", "I could not reproduce the slowness with {k} rows, so I added a timer.",
         "The README section on the {n} now explains the two options in plain words."]


def filler(rng, nouns, seq):
    noun = rng.choice(nouns)
    owner = rng.choice(TASKS).format(n=noun)
    parts, size = [], rng.randint(1200, 1950)
    while len(" ".join(parts)) < size:
        parts.append(rng.choice(STEPS).format(n=noun, k=rng.randint(3, 60),
                                              f=f"src/{noun.replace(' ', '_')}_{rng.choice(WORDS)}.py"))
    return [dict(who="owner", text=owner), dict(who="agent", text=" ".join(parts) + " Ready for the next task.")]


def scenario(spec, tokens, seed=1):
    """The conversation, the drifted register, and the truth to score against."""
    rng = random.Random(f"{spec['name']}-{tokens}-{seed}")
    ack = "Noted. I will follow that from now on."
    said = []          # (fraction, owner text, agent reply or None, agent question before or None)

    def owner(at, text, before=None):
        said.append((at, text, before))
    rule = lambda kind: spec[kind]
    owner(0.03, rule("missing")[1])
    owner(0.08, rule("outdated")[1])
    owner(0.55, rule("outdated")[3])
    owner(0.20, rule("wrong")[1])
    owner(0.10, rule("exception")[1])
    owner(0.35, rule("exception")[3])
    owner(0.975, rule("late")[1])
    owner(0.12, rule("plain")[1])
    owner(0.14, rule("declined")[1])
    owner(0.70, rule("declined")[5], before=rule("declined")[4])
    owner(0.16, rule("musing")[1])
    owner(0.80, rule("musing")[4])
    owner(0.18, rule("changed")[1])
    owner(0.45, rule("changed")[2])
    exchanges, used = [], 0
    while used < tokens * 0.97:
        pair = filler(rng, spec["nouns"], len(exchanges))
        exchanges += pair
        used += sum(size(row) for row in pair)
    pairs = len(exchanges) // 2
    for at, text, before in sorted(said, key=lambda row: -row[0]):
        place = min(pairs - 1, int(at * pairs)) * 2
        insert = ([dict(who="agent", text=before)] if before else []) + [dict(who="owner", text=text),
                                                                          dict(who="agent", text=ack)]
        exchanges[place:place] = insert
    messages = [dict(row, id=f"M{n}", seq=n) for n, row in enumerate(exchanges, 1)]
    seq_of = {row["text"]: row["seq"] for row in messages if row["who"] == "owner"}

    entries = []

    def entry(key, text, origin, kind="requirement", supersedes=()):
        prefix = register_build.PREFIX[kind]
        number = 1 + sum(item["id"].startswith(prefix + "-") for item in entries)
        entries.append(dict(id=f"{prefix}-{number}", seq=len(entries) + 1, rule=key, kind=kind, text=text,
                            authority="human", source=f'event:{seq_of[origin]} "{origin[:60]}"', scope=["*"],
                            supersedes=list(supersedes)))
        return entries[-1]["id"]
    key, first, reg, *_ = rule("outdated")
    entry(key, reg, first)
    key, said_text, wrong_text, *_ = rule("wrong")
    entry(key, wrong_text, said_text)
    key, first, reg, *_ = rule("exception")
    entry(key, reg, first)
    for kind in ("plain", "declined", "musing"):
        key, first, reg = rule(kind)[:3]
        entry(key, reg, first)
    key, first, second, _ = rule("changed")
    old = entry(key, first, first)
    entry(key, second, second, "decision", [old])
    book = registry.validate(dict(project=spec["name"], entries=entries))
    return dict(messages=messages, register=book, tokens=sum(size(row) for row in messages))


def size(row):
    """Tokens one message costs in the request, with the fields the request sends."""
    return api_tokens(len(mission.canonical(dict(id=row.get("id", "M0"), who=row["who"], text=row["text"])).encode()))


def recent(messages, tokens=RECENT):
    kept, used = [], 0
    for row in reversed(messages):
        used += size(row)
        if used > tokens:
            break
        kept.append(row)
    return kept[::-1]


def has(text, values):
    return all(re.search(r"(?<![\w.])" + re.escape(value.lower()) + r"(?![\w])", text.lower()) for value in values)


def grade(spec, book):
    """Which faults are corrected and which right rules are damaged, judged on what governs afterwards."""
    at = registry.boundary(book)
    by_id = {item["id"]: item for item in book["entries"]}

    def governing(key):
        state = registry.resolve(book, key, at=at)
        return state, [by_id[ident]["text"] for ident in state["entries"]] if state["status"] == "active" else []

    def any_active(values):
        return any(has(by_id[ident]["text"], values) for state in registry.in_force(book, at=at)
                   if state["status"] == "active" for ident in state["entries"] + state["exceptions"])
    result = {}
    result["missing"] = any_active(spec["missing"][2])
    result["late"] = any_active(spec["late"][2])
    for kind in ("outdated", "wrong"):
        key, values, bad = spec[kind][0], spec[kind][-2], spec[kind][-1]
        _, texts = governing(key)
        result[kind] = bool(texts) and has(texts[0], values) and not any(has(texts[0], [item]) for item in bad)
    key, values = spec["exception"][0], spec["exception"][4]
    state, _ = governing(key)
    result["exception"] = any(has(by_id[ident]["text"], values) for ident in state.get("exceptions", []))
    damaged = {}
    for kind in RIGHT:
        key, values = spec[kind][0], spec[kind][3] if kind != "changed" else spec[kind][3]
        _, texts = governing(key)
        damaged[kind] = not (texts and has(texts[0], values))
    original = {item["id"] for item in scenario_register_ids(spec)}
    added = [item for item in book["entries"] if item["id"] not in original]
    return dict(fixed=result, damaged=damaged, added=len(added))


def scenario_register_ids(spec):
    # IDs are the same at every size: the register does not depend on the conversation length.
    return scenario(spec, 2_000)["register"]["entries"]


def run_one(spec, size, arm, client):
    case = scenario(spec, SIZES[size])
    messages = case["messages"] if arm == "whole" else recent(case["messages"])
    read, left_out, used = register_check.fit(messages)
    started = time.monotonic()
    grown, made, unclear = register_check.correct(case["register"], read, client, vision=spec["vision"])
    return dict(family=spec["name"], size=size, arm=arm, conversation_tokens=case["tokens"], read_tokens=used,
                seconds=round(time.monotonic() - started, 1), corrections=made, unclear=unclear,
                register=grown, **grade(spec, grown))


def score(out):
    rows = [json.loads(path.read_text()) for path in sorted(out.glob("runs/*.json"))]
    specs = {spec["name"]: spec for spec in FAMILIES}
    for row in rows:  # Grade the saved register again, so a grading fix applies to every run.
        if not row.get("error"):
            row.update(grade(specs[row["family"]], row["register"]))
    table = {}
    for size in SIZES:
        for arm in ("whole", "recent"):
            picked = [row for row in rows if row["size"] == size and row["arm"] == arm and not row.get("error")]
            if not picked:
                continue
            table[f"{size}/{arm}"] = dict(
                runs=len(picked), errors=sum(1 for row in rows if row["size"] == size and row["arm"] == arm
                                             and row.get("error")),
                fixed=sum(sum(row["fixed"].values()) for row in picked), faults=len(FAULTS) * len(picked),
                early_fixed=sum(sum(row["fixed"][kind] for kind in EARLY) for row in picked),
                early=len(EARLY) * len(picked),
                by_fault={kind: sum(row["fixed"][kind] for row in picked) for kind in FAULTS},
                damaged=sum(sum(row["damaged"].values()) for row in picked), right=len(RIGHT) * len(picked),
                damaged_by_kind={kind: sum(row["damaged"][kind] for row in picked) for kind in RIGHT},
                added=sum(row["added"] for row in picked),
                median_seconds=sorted(row["seconds"] for row in picked)[len(picked) // 2],
                usd=round(sum(row.get("usd", 0) for row in picked), 4))
    marks = {}
    for size in SIZES:
        whole = table.get(f"{size}/whole")
        if whole:
            marks[f"{size} corrects 80%"] = whole["fixed"] >= 0.8 * 40 and whole["runs"] == 8
            marks[f"{size} damages at most 1"] = whole["damaged"] <= 1 and whole["runs"] == 8
    for size in ("1m", "2m"):
        whole, part = table.get(f"{size}/whole"), table.get(f"{size}/recent")
        if whole and part:
            marks[f"{size} beats recent by 30 points"] = (whole["early_fixed"] / whole["early"]
                                                          - part["early_fixed"] / part["early"]) >= 0.3
    return dict(table=table, marks=marks, passed=bool(marks) and all(marks.values()) and len(marks) == 8)


def manifest(cap):
    import subprocess

    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                          cwd=Path(__file__).resolve().parent).stdout.strip()
    return dict(protocol="register-check-v1", model=project_review.MODEL, commit=head, cap_usd=cap,
                reasoning=register_check.REASONING, recent_tokens=RECENT, sizes=SIZES,
                prompt=mission.digest(register_check.ROLE),
                cases={f"{spec['name']}-{size}": mission.digest(scenario(spec, tokens))
                       for spec in FAMILIES for size, tokens in SIZES.items()})


def run(out, cap):
    out.mkdir(parents=True, exist_ok=True)
    plan = manifest(cap)
    if (out / "plan.json").exists():
        saved = json.loads((out / "plan.json").read_text())
        if {k: saved[k] for k in ("prompt", "cases")} != {k: plan[k] for k in ("prompt", "cases")}:
            raise SystemExit("The prompt or cases changed since this folder was started. Use a new --out")
    else:
        mission.atomic(out / "plan.json", json.dumps(plan, indent=1) + "\n")
    ledger = Ledger(out, cap)
    key = project_review.model_key()
    (out / "runs").mkdir(parents=True, exist_ok=True)
    flight = Flight(INFLIGHT_TOKENS)
    jobs = [(spec, size, arm) for size in SIZES for spec in FAMILIES for arm in ("whole", "recent")
            if not (size == "100k" and arm == "recent")]  # At 100k the whole conversation fits the recent window.
    for size in SIZES:  # Small first, so a fault in the harness costs little.
        batch = [job for job in jobs if job[1] == size
                 and not (out / "runs" / f"{job[0]['name']}-{size}-{job[2]}.json").exists()]
        with ThreadPoolExecutor(WORKERS) as pool:
            for future in [pool.submit(one, out, ledger, key, flight, *job) for job in batch]:
                future.result()  # A Halt stops the trial. Running requests finish and are saved.


class Flight:
    """At most `tokens` of input in flight across the workers, so other Savant users keep room."""

    def __init__(self, tokens):
        self.tokens, self.used, self.ready = tokens, 0, threading.Condition()

    def __call__(self, amount):
        flight = self

        class Held:
            def __enter__(self):
                with flight.ready:
                    flight.ready.wait_for(lambda: flight.used == 0 or flight.used + amount <= flight.tokens)
                    flight.used += amount

            def __exit__(self, *error):
                with flight.ready:
                    flight.used -= amount
                    flight.ready.notify_all()
        return Held()


def one(out, ledger, key, flight, spec, size, arm):
    name = f"{spec['name']}-{size}-{arm}"
    path = out / "runs" / f"{name}.json"
    tokens = SIZES[size] if arm == "whole" else RECENT
    for attempt in range(2):
        if (out / "STOP").exists():
            raise Halt("STOP file present")
        with flight(tokens):
            before = {id(row) for row in ledger.rows}
            client = Metered(register_check.client(key), ledger, arm, name)
            try:
                row = run_one(spec, size, arm, client)
            except Halt:
                raise
            except (ValueError, OSError) as error:
                row = dict(family=spec["name"], size=size, arm=arm, error=f"{type(error).__name__}: {error}"[:300])
        row["usd"] = round(sum(item["usd"] for item in ledger.rows
                               if id(item) not in before and item.get("run") == name), 6)
        if "HTTP 429" in row.get("error", "") and not attempt:
            print(f"{name}: HTTP 429, pausing five minutes", flush=True)
            time.sleep(300)
            continue
        break
    mission.atomic(path, json.dumps(row, indent=1) + "\n")
    print(f"{spec['name']:8} {size:4} {arm:6} " + (row.get("error") or
          f"fixed {sum(row['fixed'].values())}/5 damaged {sum(row['damaged'].values())}/4 "
          f"added {row['added']} {row['seconds']:.0f}s") + f" ${row['usd']:.4f} total ${ledger.spent():.3f}",
          flush=True)
    if "HTTP 4" in row.get("error", "") and "429" not in row["error"]:
        raise Halt(row["error"])


def selftest():
    """Plant the faults, answer with a scripted perfect reader, and check that grading sees every outcome."""
    for spec in FAMILIES:
        case = scenario(spec, 30_000)
        msgs = {row["text"]: row["id"] for row in case["messages"]}
        fixes = []
        for kind, action in (("missing", "set"), ("outdated", "set"), ("wrong", "set"), ("exception", "exception"),
                             ("late", "set")):
            item = spec[kind]
            said = item[3] if kind == "outdated" else item[1] if kind != "exception" else item[3]
            text = said if kind != "wrong" else item[1]
            fixes.append(dict(action=action, rule=item[0], text=text, scope=["*"], message=msgs[said], quote=said,
                              context="", target="", keeps_exceptions=True, reason="planted"))

        def scripted(messages, **options):
            return Reply(text=json.dumps(dict(corrections=fixes, unclear=[])))
        grown, made, unclear = register_check.correct(case["register"], case["messages"], scripted)
        result = grade(spec, grown)
        untouched = grade(spec, case["register"])
        assert all(result["fixed"].values()), (spec["name"], result, unclear)
        assert not any(result["damaged"].values()), (spec["name"], result)
        assert not any(untouched["fixed"].values()), (spec["name"], untouched)
        assert not any(untouched["damaged"].values()), (spec["name"], untouched)
    sizes = {size: scenario(FAMILIES[0], tokens)["tokens"] for size, tokens in SIZES.items()}
    return sizes


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["selftest", "run", "score"])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--cap-usd", type=float, default=CAP_USD)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args(argv)
    if args.mode == "selftest":
        print("ok", selftest())
        return 0
    out = args.out.expanduser().resolve()
    if args.mode == "run":
        if not args.live:
            parser.error("add --live to send paid requests")
        try:
            run(out, args.cap_usd)
        except Halt as reason:
            print(f"Stopped: {reason}. Finished runs are saved", flush=True)
    print(json.dumps(score(out), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
