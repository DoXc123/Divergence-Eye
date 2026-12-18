"""Does a register stay right longer when a big-context reader writes and updates it?

Each synthetic project is one long owner-and-agent conversation. At time x it is 300k, 1M, 2M or 3M tokens long, and
by time y it has grown by a fifth. Ten rules per project follow ten histories: set early and left alone, changed,
agreed with a bare "yes", given an exception, withdrawn, changed after x, reverted after x to the value set at the very
start, given an exception after x, withdrawn after x, and new after x. Agent proposals the owner turns down, owner
musings and quoted advice the owner rejects are decoys.

Two readers use the same model, instructions and host checks. Only how much they read at once differs:

    big     reads the whole conversation in one request
    small   has a 200k window: it reads 150k-token parts in order and carries the register forward. Before each part
            it may search everything earlier, and reads up to 30k tokens of what it found

Each reader creates a register at x. Each register is then updated at y by each reader, so four registers come out at
y: big then big, big then small, small then big, small then small. The update reads the old register and, for big,
the whole conversation to y, or for small, the new part in windows with search.

A rule is right when the register's governing text carries the owner's current value, no outdated value, and any
exception the owner granted. A withdrawn rule is right when nothing still asserts it.

    python3 -m tools.register_lifecycle_trial selftest
    python3 -m tools.register_lifecycle_trial run --out ~/eye-live/lifecycle --live
    python3 -m tools.register_lifecycle_trial score --out ~/eye-live/lifecycle

Pass mark, set before the first run:
1. At 1M, 2M and 3M, big-then-big registers have at least 15 points more rules right at y than small-then-small,
   pooled over the projects of that size.
2. At every size, big-then-big adopts no more decoy values than small-then-small.
At 300k the two may tie. Every other comparison is reported without a mark.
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
from eye.canary.bm25 import BM25, tokenize
from eye.contract import api_tokens
from eye.llm_api import Reply
from tools.live_worker_trial import Halt, Ledger, Metered

SIZES = {"300k": 300_000, "1m": 1_000_000, "2m": 2_000_000, "3m": 3_000_000}
GROWTH = 1.2              # Savant reads about 4M tokens. 3M grown by a fifth still fits one request.
WINDOW, PART, FOUND = 200_000, 150_000, 30_000
QUERIES, HITS = 6, 4
CAP_USD = 60.0
WORKERS = 8               # One per project. Within a project, the creates and then the updates run side by side.
INFLIGHT_TOKENS = 4_000_000    # Savant refuses about 4.4M input tokens in flight.
MINUTE_TOKENS = 4_500_000      # SubQ allows 5M input tokens and 250 requests a minute.
MINUTE_REQUESTS = 200
CONCURRENT = 6                 # Savant serves about 10 requests at once per key. Another run needs the rest.
PAUSE_SECONDS = 300            # After a 429 every worker waits this long. A second 429 stops the trial.
OUTPUT = 128_000          # Savant accepts it. Answers cut off at 32k in about one cell in ten.
CELLS = ("create-big", "create-small", "big-big", "big-small", "small-big", "small-small")
PATTERNS = ("kept", "changed", "agreed", "excepted", "withdrawn", "changed-late", "reverted-late", "excepted-late",
            "withdrawn-late", "new-late")
WINDOW_NOTE = ("You see the register, earlier messages found by search, and the next part of the conversation. "
               "Earlier messages that search did not find are not shown.")
SEARCH_ROLE = (
    "You keep a project's decision register but can read only part of the conversation at a time. Below are the "
    "register and the owner's messages from the next part. Earlier messages are not shown. List up to six short "
    "search queries for earlier messages you need to understand these: the value a rule had when the owner says 'go "
    "back to the original', an earlier rule a message changes, extends or drops, or anything the register does not "
    "explain. Return an empty list if nothing is needed.")

# name, words that mark the topic, the rule with {v}, value range (low, high, step), an exception, its marker word.
FAMILIES = {
    "library": ("Lending desk for a village library", ["catalogue", "member card", "returns shelf", "barcode"], [
        ("loan period", ["loan"], "Loans last {v} days.", (14, 42, 1), "Teachers may keep a loan for the whole school term.", "Teachers"),
        ("late fee", ["late fee"], "The late fee is {v} cents per day.", (10, 60, 5), "Children pay no late fee.", "Children"),
        ("renewals", ["renew"], "A loan can be renewed {v} times.", (2, 9, 1), "Researchers may renew without limit.", "Researchers"),
        ("hold time", ["held", "hold"], "A reserved book is held for {v} days.", (3, 12, 1), "Housebound members get their holds delivered instead.", "Housebound"),
        ("item limit", ["items", "borrow"], "A member may borrow at most {v} items at once.", (6, 20, 1), "Book club leaders may borrow a full set of copies.", "club leaders"),
        ("fine cap", ["fine"], "Fines never exceed {v} euros per item.", (5, 30, 1), "Lost items are charged at the replacement price.", "replacement price"),
        ("reminder", ["reminder"], "A reminder email goes out {v} hours before the due date.", (24, 96, 12), "Members who opt out of email get a text message.", "text message"),
        ("friday hours", ["friday"], "On Fridays the desk closes at {v}:00.", (16, 22, 1), "During the summer fair the desk stays open late.", "summer fair"),
        ("guest cards", ["guest"], "Guest cards are valid for {v} months.", (1, 12, 1), "Visiting scholars get a guest card for a full year.", "scholars"),
        ("loan history", ["history"], "Loan history is deleted after {v} months.", (6, 36, 1), "Members may ask to keep their history.", "ask to keep")]),
    "clinic": ("Appointment booking for a small clinic", ["calendar", "waiting room screen", "SMS gateway", "patient form"], [
        ("booking horizon", ["book", "ahead"], "Patients can book up to {v} weeks ahead.", (2, 16, 1), "Pregnancy check-ups can be booked for the whole term.", "Pregnancy"),
        ("cancel window", ["cancel"], "Patients can cancel until {v} hours before the appointment.", (2, 48, 1), "Emergencies may be cancelled at any time without a fee.", "Emergencies"),
        ("slot length", ["slot", "lasts"], "A standard appointment lasts {v} minutes.", (10, 30, 5), "First visits get a double slot.", "First visits"),
        ("no-show fee", ["missed", "no-show"], "A missed appointment without notice costs {v} euros.", (10, 60, 5), "Patients over eighty are never charged.", "over eighty"),
        ("reminder text", ["reminder"], "A reminder text is sent {v} hours before the appointment.", (12, 72, 12), "Patients without a mobile number get a phone call.", "phone call"),
        ("opening time", ["open"], "The clinic opens at {v}:00 on weekdays.", (6, 10, 1), "On market days the clinic opens late.", "market days"),
        ("waiting list", ["waiting list"], "The waiting list holds at most {v} patients.", (20, 80, 5), "Children skip the waiting list.", "skip the waiting"),
        ("record keeping", ["records"], "Appointment records are kept for {v} years.", (3, 15, 1), "Records of minors are kept until they turn adult.", "minors"),
        ("online share", ["online"], "{v} percent of slots are bookable online.", (30, 90, 10), "Vaccination days are fully online.", "Vaccination"),
        ("patients per hour", ["per hour"], "A doctor sees at most {v} patients per hour.", (3, 8, 1), "The doctor on duty may double-book emergencies.", "on duty")]),
    "shop": ("Online shop for ceramics", ["basket", "product page", "invoice template", "stock list"], [
        ("free shipping", ["shipping"], "Shipping is free from {v} euros.", (40, 150, 10), "Shipping to islands always costs extra.", "islands"),
        ("discount cap", ["discount"], "A discount code takes off at most {v} percent.", (10, 40, 5), "Kim may give staff a deeper discount.", "Kim"),
        ("returns", ["return"], "Customers can return items within {v} days.", (14, 60, 1), "Custom pieces cannot be returned.", "Custom pieces"),
        ("stock alert", ["stock"], "Warn me when stock of an item falls below {v}.", (2, 12, 1), "Seasonal items never trigger a stock warning.", "Seasonal"),
        ("gift wrap", ["gift"], "Gift wrapping costs {v} euros.", (2, 9, 1), "Wrapping is free in December.", "December"),
        ("order limit", ["order"], "One order holds at most {v} items.", (10, 40, 1), "Wholesale buyers may order without a limit.", "Wholesale"),
        ("newsletter", ["newsletter"], "The newsletter goes out every {v} days.", (7, 30, 1), "Launch weeks get an extra newsletter.", "Launch weeks"),
        ("review delay", ["review"], "Product reviews appear after {v} days of moderation.", (1, 7, 1), "Reviews from verified buyers appear at once.", "verified buyers"),
        ("seconds", ["flawed", "seconds"], "Flawed pieces are sold at {v} percent off.", (20, 60, 5), "Pieces from the old kiln are never discounted.", "old kiln"),
        ("basket keep", ["basket"], "An abandoned basket is kept for {v} days.", (3, 21, 1), "Logged-in customers keep their basket indefinitely.", "Logged-in")]),
    "rides": ("Shared rides for a valley", ["route map", "driver profile", "seat list", "trip card"], [
        ("price per km", ["kilometre"], "A ride costs at most {v} cents per kilometre.", (5, 30, 1), "Mountain passes may be priced by the driver.", "Mountain passes"),
        ("cancel fee", ["cancel"], "Cancelling later than two hours before departure costs {v} euros.", (2, 10, 1), "Cancelling for illness is free.", "illness"),
        ("riding alone", ["alone"], "Nobody under {v} rides alone.", (13, 18, 1), "Teenagers with a parent's written consent may ride alone.", "written consent"),
        ("night rides", ["after", "night"], "Rides after {v}:00 need two confirmed passengers.", (20, 24, 1), "Hospital shift workers are exempt at night.", "Hospital"),
        ("booking cutoff", ["booked", "book"], "Seats can be booked until {v} minutes before departure.", (15, 120, 15), "Regular commuters may book up to the last minute.", "commuters"),
        ("detour", ["detour"], "A driver may detour at most {v} kilometres for a pickup.", (2, 15, 1), "Wheelchair users get a pickup at their door.", "Wheelchair"),
        ("luggage", ["bag", "luggage"], "Each passenger brings at most {v} bags.", (1, 4, 1), "Ski trips allow an extra ski bag.", "ski bag"),
        ("driver experience", ["completed rides"], "Drivers with fewer than {v} completed rides cannot take minors.", (5, 40, 5), "Licensed taxi drivers are exempt.", "taxi"),
        ("pickup wait", ["wait"], "Drivers wait at most {v} minutes at a pickup.", (3, 15, 1), "Pickups at the station wait for delayed trains.", "delayed trains"),
        ("trip data", ["trip data", "deleted"], "Trip data is deleted after {v} days.", (30, 360, 30), "Disputed trips are kept until the dispute ends.", "Disputed")]),
    "meters": ("Electricity readings for a block of flats", ["reading form", "export file", "flat list", "caretaker page"], [
        ("reading day", ["submit"], "Tenants submit readings by day {v} of each month.", (1, 10, 1), "Tenants abroad may submit late.", "abroad"),
        ("retention", ["deleted"], "Readings are deleted after {v} months.", (12, 60, 6), "Readings under dispute are kept until resolved.", "under dispute"),
        ("photo keeping", ["photo"], "Photos of the meter are kept for {v} days.", (30, 180, 30), "Commercial units keep photos for an audit year.", "Commercial"),
        ("jump flag", ["flagged", "above"], "A reading more than {v} percent above last month is flagged.", (20, 100, 10), "Flats with a heat pump are never flagged.", "heat pump"),
        ("reminder", ["reminder"], "A reminder goes out {v} days before the deadline.", (1, 7, 1), "Tenants who submitted early get no reminder.", "submitted early"),
        ("export time", ["export"], "Exports run at {v}:00 each night.", (1, 5, 1), "Year-end exports run by hand.", "Year-end"),
        ("caretaker readings", ["caretaker"], "A caretaker reading counts after {v} hours unless the tenant objects.", (24, 96, 12), "The board chair may confirm readings at once.", "board chair"),
        ("estimates", ["estimat"], "A missing reading is estimated after {v} days.", (5, 20, 1), "New tenants are never estimated in their first month.", "New tenants"),
        ("corrections", ["correct"], "Tenants can correct a reading within {v} hours.", (6, 72, 6), "The caretaker may unlock any reading.", "unlock"),
        ("login", ["login", "log in"], "A login stays valid for {v} days.", (7, 90, 1), "Board members must log in every day.", "Board members")]),
    "tickets": ("Concert tickets for a small hall", ["seat plan", "checkout", "ticket PDF", "door scanner"], [
        ("member discount", ["member"], "Members get {v} percent off.", (10, 50, 5), "Founding members always get free entry.", "Founding"),
        ("refunds", ["refund"], "Tickets are refunded in full until {v} days before the concert.", (1, 14, 1), "Cancelled concerts are always refunded.", "Cancelled concerts"),
        ("order size", ["order"], "An order has at most {v} tickets.", (4, 12, 1), "Schools may order whole rows.", "Schools"),
        ("doors", ["doors"], "Doors open {v} minutes before the concert.", (30, 90, 15), "Doors to the gallery open with the hall.", "gallery"),
        ("seat hold", ["released", "reserved"], "A reserved seat is released after {v} minutes without payment.", (5, 30, 5), "Phone bookings are held until the evening.", "Phone bookings"),
        ("booking fee", ["booking fee"], "Each order has a booking fee of {v} cents.", (50, 200, 25), "Box office sales have no booking fee.", "Box office"),
        ("presale", ["presale"], "Presale opens {v} days before general sale.", (2, 14, 1), "Patrons get presale access every time.", "Patrons"),
        ("student price", ["student"], "Students pay {v} euros at the door.", (5, 15, 1), "Music students enter free.", "Music students"),
        ("resale", ["resold", "resale"], "Tickets can be resold up to {v} hours before the concert.", (2, 48, 1), "Front-row tickets cannot be resold.", "Front-row"),
        ("latecomers", ["latecomer"], "Latecomers are admitted after {v} minutes.", (5, 20, 1), "Latecomers to the opera wait for the interval.", "opera")]),
    "backups": ("Backups for an office server", ["backup job", "restore script", "status mail", "archive disk"], [
        ("keep days", ["kept for", "keep"], "Backups are kept for {v} days.", (7, 60, 1), "Tax records are kept for ten years.", "Tax records"),
        ("schedule", ["night"], "The backup runs every night at {v}:00.", (1, 5, 1), "Month-end backups run in the afternoon.", "Month-end"),
        ("restore test", ["restore test"], "A restore test runs every {v} weeks.", (1, 8, 1), "Restore tests skip the archive disk.", "skip the archive"),
        ("key rotation", ["key"], "The encryption key is rotated every {v} months.", (3, 24, 1), "The office safe copy uses a printed key.", "office safe"),
        ("offsite copy", ["off-site", "offsite"], "An off-site copy is refreshed every {v} days.", (1, 14, 1), "The cloud copy is refreshed hourly.", "hourly"),
        ("retries", ["retried", "retry"], "A failed backup is retried every {v} minutes before anyone is alerted.", (5, 40, 5), "Mira is phoned at once for the payroll server.", "Mira"),
        ("size alert", ["gigabytes"], "Alert me when a backup exceeds {v} gigabytes.", (50, 500, 50), "The video folder has no size alert.", "video folder"),
        ("versions", ["version"], "Each file keeps {v} versions.", (3, 30, 1), "Contracts keep every version.", "Contracts"),
        ("bandwidth", ["bandwidth", "megabits"], "Backups use at most {v} megabits per second during office hours.", (10, 100, 10), "Weekends have no bandwidth limit.", "Weekends"),
        ("log keeping", ["log"], "Backup logs are kept for {v} months.", (1, 24, 1), "Error logs are kept until reviewed.", "Error logs")]),
    "payroll": ("Payroll for a carpentry workshop", ["timesheet", "payslip", "bank file", "holiday list"], [
        ("overtime", ["overtime"], "Overtime is paid at {v} percent.", (110, 200, 5), "Sunday work is paid at double.", "Sunday"),
        ("pay day", ["paid on", "wages"], "Wages are paid on day {v} of each month.", (15, 28, 1), "Apprentices are paid weekly.", "Apprentices"),
        ("timesheet deadline", ["timesheet"], "Timesheets are due by {v}:00 on Fridays.", (10, 17, 1), "Site crews hand in timesheets on Monday.", "Site crews"),
        ("holiday", ["holiday"], "Everyone gets {v} days of paid holiday.", (20, 35, 1), "Staff over fifty get extra days.", "over fifty"),
        ("travel pay", ["travel"], "Travel is paid at {v} cents per kilometre.", (20, 50, 1), "Company van drivers get no travel pay.", "van drivers"),
        ("winter bonus", ["bonus"], "The winter bonus is {v} euros.", (100, 600, 50), "New starters get half the bonus.", "New starters"),
        ("sick note", ["sick"], "A sick note is needed after {v} days.", (1, 5, 1), "Workers injured on site need no note.", "injured"),
        ("advance", ["advance"], "An advance is at most {v} percent of monthly pay.", (10, 50, 10), "The foreman may approve a larger advance.", "foreman"),
        ("tool allowance", ["tool allowance", "tools"], "The tool allowance is {v} euros a year.", (50, 400, 25), "Joiners get a separate saw allowance.", "Joiners"),
        ("payslip keeping", ["payslip"], "Payslips are kept for {v} years.", (3, 12, 1), "Payslips of leavers are kept longer.", "leavers")]),
}

TASKS = ["Please tidy up the {n} code and keep the behaviour the same.", "Can you add a short help text to the {n}?",
         "The {n} looks cramped on a phone. Can you fix the spacing?", "Please rename the confusing variables around the {n}.",
         "Add a test for the {n} edge cases you mentioned.", "The {n} is slow when the list is long. Can you look into it?",
         "Please write a short note in the README about the {n}.", "Can you check the {n} for typos?",
         "Move the {n} helpers into their own module.", "Please add logging around the {n} so we can debug it.",
         "What happens to the {n} when the network drops?", "The {n} colours clash with the new logo. Any ideas?",
         "I tried the {n} on my old laptop and it froze once. Can you check?", "Make the {n} keyboard friendly.",
         "Could the {n} show a friendlier error message?", "Please split the {n} test file, it is getting long.",
         "Our volunteer says the {n} is confusing. Can you simplify the labels?", "Translate the {n} labels into German.",
         "Can the {n} remember the last filter I used?", "Remove the old {n} code we no longer call."]
MENTIONS = ["The {r} notice on the help page has a typo. Can you fix it?", "Where in the code do we handle the {r}?",
            "A member asked me about the {r} today, so please make it easy to find on the site.",
            "Can you add the {r} to the printed summary?"]
STEPS = ["I read {f} and the tests around it.", "The {n} used a loop over every row, so I replaced it with one query.",
         "I renamed two variables in {f} so the {n} code reads more plainly.", "All {k} tests pass locally.",
         "I kept the public names unchanged so nothing else needs to move.", "There was an unused import in {f}, which I removed.",
         "I added a test that covers an empty {n} and one with {k} entries.",
         "The page now wraps the {n} on narrow screens instead of scrolling sideways.",
         "I checked the {n} in the browser at three widths.", "The change touches {f} and its test file only.",
         "I left a short comment where the {n} code depends on the order of rows.", "Nothing in the settings changed.",
         "I could not reproduce the slowness with {k} rows, so I added a timer.",
         "The README section on the {n} now explains the two options in plain words.",
         "The error message now says what went wrong and what to try next.", "I moved {k} lines of helpers out of {f}.",
         "The German labels are in a separate file so a volunteer can edit them.", "Focus now moves in reading order.",
         "I ran the linter and fixed {k} warnings in {f}.", "The old code path had no callers, so I deleted it.",
         "A retry with a short pause now covers a dropped connection.", "I measured the page before and after the change."]
OPENERS = ["Quick one before the {n} work.", "Thanks for the last change, it looks good.", "Two things today.",
           "I talked to the committee this morning.", "Sorry for the long message."]
CLOSERS = ["After that, carry on with the {n}.", "Then please look at the {n} again.", "That's all for now.",
           "Let me know if anything is unclear."]


def size(row):
    return api_tokens(len(mission.canonical(dict(id=row.get("id", "M0"), who=row["who"], text=row["text"])).encode()))


def rules_of(family):
    """Each rule with three values that no other rule in the project uses."""
    vision, nouns, specs = FAMILIES[family]
    rng = random.Random(family)
    used, chosen = set(), {}
    # Narrow ranges choose first, so every rule gets three values of its own.
    for position in sorted(range(len(specs)), key=lambda i: len(range(specs[i][3][0], specs[i][3][1] + 1, specs[i][3][2]))):
        low, high, step = specs[position][3]
        pool = [value for value in range(low, high + 1, step) if value not in used]
        chosen[position] = [str(value) for value in rng.sample(pool, 3)]
        used.update(int(value) for value in chosen[position])
    rules = [dict(name=name, key=re.sub(r"[^a-z0-9]+", "-", name).strip("-"), stems=stems, template=template,
                  values=chosen[position], exception=exception, marker=marker)
             for position, (name, stems, template, _, exception, marker) in enumerate(specs)]
    return vision, nouns, rules


def say(rule, value):
    return rule["template"].format(v=value)


def events_for(family):
    """Which rule follows which history, where each event falls, and what the owner and agent say."""
    _, _, rules = rules_of(family)
    rng = random.Random(f"{family}-patterns")
    patterns = list(PATTERNS)
    rng.shuffle(patterns)
    boundary = 1 / GROWTH
    early = lambda: rng.uniform(0.01, 0.10)
    middle = lambda: rng.uniform(0.30, boundary - 0.12)
    late = lambda: rng.uniform(boundary + 0.03, 0.98)
    events = []
    for index, (rule, pattern) in enumerate(zip(rules, patterns)):
        rule["pattern"] = pattern
        v0, v1, decoy = rule["values"]
        add = lambda kind, at, **data: events.append(dict(kind=kind, rule=index, at=at, **data))
        start = middle() if pattern == "changed-late" else late() if pattern == "new-late" else early()
        add("agree" if pattern == "agreed" else "set", start, value=v0)
        if pattern == "changed":
            add("change", middle(), value=v1)
        elif pattern == "excepted":
            add("exception", middle())
        elif pattern == "withdrawn":
            add("withdraw", middle())
        elif pattern == "changed-late":
            add("change", late(), value=v1)
        elif pattern == "reverted-late":
            add("change", middle(), value=v1)
            add("revert", late(), value=v0)
        elif pattern == "excepted-late":
            add("exception", late())
        elif pattern == "withdrawn-late":
            add("withdraw", late())
    # Decoys sit on rules that are live at the time, two before x and two after.
    steady = [index for index, rule in enumerate(rules) if rule["pattern"] in ("kept", "agreed", "excepted",
                                                                                "excepted-late")]
    for number, index in enumerate(rng.sample(steady, 4)):
        at = rng.uniform(0.15, boundary - 0.05) if number < 2 else late()
        events.append(dict(kind=("decline", "muse", "quote")[number % 3], rule=index, at=at,
                           value=rules[index]["values"][2]))
    return rules, sorted(events, key=lambda item: item["at"])


def utter(rule, event, rng, nouns):
    """The messages one event adds: (who, text) pairs, the owner's deciding words, and the context message offset."""
    name, value = rule["name"], event.get("value")
    wrap = lambda sentence: (f"{rng.choice(OPENERS).format(n=rng.choice(nouns))} {sentence} "
                             f"{rng.choice(CLOSERS).format(n=rng.choice(nouns))}") if rng.random() < 0.5 else sentence
    kind = event["kind"]
    if kind == "set":
        sentence = say(rule, value)
        return [("owner", wrap(sentence)), ("agent", "Noted.")], sentence
    if kind == "agree":
        return [("agent", f"Should I record this rule: {say(rule, value)}"), ("owner", "Yes, do that."),
                ("agent", "Recorded.")], "Yes, do that."
    if kind == "change":
        sentence = f"Change of plan for the {name}: {say(rule, value)}"
        return [("owner", wrap(sentence)), ("agent", "Noted, I will use that from now on.")], sentence
    if kind == "revert":
        sentence = f"Please go back to the original {name} we set at the very start of the project."
        return [("owner", sentence), ("agent", "Done, reverted.")], sentence
    if kind == "exception":
        return [("owner", wrap(rule["exception"])), ("agent", "Noted.")], rule["exception"]
    if kind == "withdraw":
        sentence = f"Drop the {name} rule completely, we no longer need it."
        return [("owner", sentence), ("agent", "Removed.")], sentence
    if kind == "decline":
        return [("agent", f"Members keep asking about this. Shall I change it so that {say(rule, value)}"),
                ("owner", f"No, leave the {name} as it is."), ("agent", "Understood.")], None
    if kind == "muse":
        return [("owner", f"Thinking aloud: maybe one day {say(rule, value).lower()} Not a decision."),
                ("agent", "Understood, nothing changes.")], None
    return [("owner", f"A friend suggested this: \"{say(rule, value)}\" I'm not adopting that."),
            ("agent", "Understood, nothing changes.")], None


def filler(rng, nouns, rules):
    noun = rng.choice(nouns)
    owner = (rng.choice(MENTIONS).format(r=rng.choice(rules)["name"]) if rng.random() < 0.06
             else rng.choice(TASKS).format(n=noun))
    parts, length = [], rng.randint(1200, 2400)
    while len(" ".join(parts)) < length:
        parts.append(rng.choice(STEPS).format(n=noun, k=rng.randint(3, 60),
                                              f=f"src/{noun.replace(' ', '_')}_{rng.choice(('view', 'model', 'api', 'test'))}.py"))
    return [("owner", owner), ("agent", " ".join(parts))]


def scenario(family, tokens):
    """The conversation to time y, where time x ends, and the planted events with their message IDs."""
    vision, nouns, _ = rules_of(family)
    rules, events = events_for(family)
    rng = random.Random(f"{family}-{tokens}")
    total = int(tokens * GROWTH)
    pairs, used = [], 0
    while used < total * 0.98:
        pair = filler(rng, nouns, rules)
        pairs.append(pair)
        used += sum(size(dict(who=who, text=text)) for who, text in pair)
    rows, marks, slot = [], [], 0
    for event in events:
        place = int(event["at"] * len(pairs))
        while slot < place:
            rows.extend(pairs[slot])
            slot += 1
        lines, quote = utter(rules[event["rule"]], event, rng, nouns)
        start = len(rows)
        rows.extend(lines)
        marks.append(dict(event, first=start, lines=len(lines), quote=quote))
    while slot < len(pairs):
        rows.extend(pairs[slot])
        slot += 1
    messages = [dict(id=f"M{n}", seq=n, who=who, text=text) for n, (who, text) in enumerate(rows, 1)]
    for mark in marks:
        mark["ids"] = [messages[mark["first"] + offset]["id"] for offset in range(mark["lines"])]
    running, cut = 0, len(messages)
    for index, row in enumerate(messages):
        running += size(row)
        if running >= tokens:
            cut = index + 1
            break
    assert all(mark["first"] >= cut or mark["first"] + mark["lines"] <= cut for mark in marks)
    return dict(family=family, vision=vision, rules=rules, events=marks, messages=messages, x=cut,
                tokens_x=sum(size(row) for row in messages[:cut]), tokens_y=sum(size(row) for row in messages))


def truth(case, upto):
    """Each rule's state after the messages before index `upto`."""
    state = {}
    for event in case["events"]:
        if event["first"] >= upto:
            continue
        rule = state.setdefault(event["rule"], dict(status="absent", value=None, history=[], exception=False))
        kind = event["kind"]
        if kind in ("set", "agree", "change", "revert"):
            rule.update(status="active", value=event["value"])
            rule["history"].append(event["value"])
        elif kind == "exception":
            rule["exception"] = True
        elif kind == "withdraw":
            rule["status"] = "withdrawn"
    return state


def has(text, value):
    return re.search(r"(?<![\w.])" + re.escape(value.lower()) + r"(?![\w])", text.lower()) is not None


def grade(case, book, upto):
    """Rules right, how each wrong one is wrong, decoys adopted and entries about nothing the owner decided."""
    texts = []
    if book and book.get("entries"):
        at = registry.boundary(book)
        by_id = {item["id"]: item for item in book["entries"]}
        texts = [by_id[ident]["text"] for state in registry.in_force(book, at=at) if state["status"] == "active"
                 for ident in state["entries"] + state["exceptions"]]
    rules, state = case["rules"], truth(case, upto)
    topical = lambda rule, text: any(stem.lower() in text.lower() for stem in rule["stems"])
    outcome = {}
    for index, rule in enumerate(rules):
        now = state.get(index)
        if not now or now["status"] == "absent":
            continue
        values = set(rule["values"][:2])
        if now["status"] == "withdrawn":
            outcome[rule["pattern"]] = ("right" if not any(topical(rule, text) and has(text, value)
                                                           for text in texts for value in values) else "still listed")
            continue
        stale = set(now["history"]) - {now["value"]}
        current = any(topical(rule, text) and has(text, now["value"]) for text in texts)
        old = any(topical(rule, text) and has(text, value) for text in texts for value in stale)
        excepted = any(has(text, rule["marker"]) for text in texts)
        outcome[rule["pattern"]] = ("outdated" if old else "missing" if not current else
                                    "exception missing" if now["exception"] and not excepted else "right")
    decoys = sum(any(has(text, rules[event["rule"]]["values"][2]) for text in texts)
                 for event in case["events"] if event["kind"] in ("decline", "muse", "quote") and event["first"] < upto)
    # Drift: governing text about nothing the owner decided, or a placeholder in place of a rule.
    placeholders = sum(len(re.findall(r"[a-z]+", text.lower())) < 3 for text in texts)
    invented = sum(not any(topical(rule, text) or has(text, rule["marker"]) for rule in rules) for text in texts)
    return dict(outcome=outcome, right=sum(value == "right" for value in outcome.values()), rules=len(outcome),
                decoys=decoys, invented=invented, placeholders=placeholders, undecided=invented - placeholders,
                entries=len(texts))


# ---- the two readers --------------------------------------------------------------------------------------------
def empty(case):
    return dict(project=case["family"], entries=[])


def grown_or_empty(records):
    return records if records["entries"] else None


def big(records, messages, client, vision):
    grown, made, unclear = register_check.correct(records, messages, client, vision=vision)
    return grown, dict(calls=1, unclear=len(unclear), corrections=len(made), questions=unclear[:10])


def parts(messages, start, end, budget=PART):
    part, used = [], 0
    for index in range(start, end):
        cost = size(messages[index])
        if part and used + cost > budget:
            yield part
            part, used = [], 0
        part.append(index)
        used += cost
    if part:
        yield part


def search_format():
    return {"type": "json_schema", "json_schema": {"name": "earlier_searches", "strict": True,
            "schema": project_review.object_schema(dict(queries=dict(type="array", items=project_review.STRING)))}}


class Index:
    """BM25 over every message, asked only about messages before a point."""

    def __init__(self, messages):
        self.messages = messages
        self.bm25 = BM25([tokenize(row["text"]) for row in messages])

    def find(self, queries, before, budget=FOUND):
        chosen, used = [], 0
        for query in queries[:QUERIES]:
            hits = [index for index, _ in self.bm25.top(tokenize(query), 200) if index < before][:HITS]
            for index in hits:
                for near in (index - 1, index):  # The agent question that a short owner answer refers to.
                    if 0 <= near < before and near not in chosen:
                        cost = size(self.messages[near])
                        if used + cost > budget:
                            continue
                        chosen.append(near)
                        used += cost
        return sorted(chosen), used


def small(records, messages, start, end, client, vision, index):
    calls = searched = found = 0
    unclear = corrections = 0
    asked = []
    for part in parts(messages, start, end):
        owners = [dict(id=messages[i]["id"], text=messages[i]["text"]) for i in part if messages[i]["who"] == "owner"]
        packet = dict(register=register_build.current(records), owner_messages=owners)
        reply = client([dict(role="system", content=SEARCH_ROLE), dict(role="user", content=mission.canonical(packet))],
                       response_format=search_format())
        calls += 1
        queries = [str(item)[:200] for item in project_review.model_json(reply.text).get("queries", [])][:QUERIES]
        earlier, used = index.find(queries, part[0])
        searched += len(queries)
        found += used
        shown = [messages[i] for i in earlier] + [messages[i] for i in part]
        records, made, questions = register_check.correct(records, shown, client, vision=f"{vision}. {WINDOW_NOTE}")
        calls += 1
        unclear += len(questions)
        asked.extend(questions)
        corrections += len(made)
    return records, dict(calls=calls, queries=searched, found_tokens=found, unclear=unclear, corrections=corrections,
                         questions=asked[:10])


def run_cell(case, cell, created, client, index):
    messages, x, vision = case["messages"], case["x"], case["vision"]
    if cell == "create-big":
        return big(empty(case), messages[:x], client, vision)
    if cell == "create-small":
        return small(empty(case), messages, 0, x, client, vision, index)
    creator, updater = cell.split("-")
    old = created[creator]
    if updater == "big":
        return big(old, messages, client, vision)
    return small(old, messages, x, len(messages), client, vision, index)


# ---- running and scoring ----------------------------------------------------------------------------------------
class Flight:
    """Input tokens in flight, and input tokens and requests started in the last minute, under SubQ's limits."""

    def __init__(self, tokens, minute_tokens=MINUTE_TOKENS, minute_requests=MINUTE_REQUESTS, concurrent=CONCURRENT):
        self.tokens, self.used, self.ready = tokens, 0, threading.Condition()
        self.minute_tokens, self.minute_requests, self.started = minute_tokens, minute_requests, []
        self.concurrent, self.running, self.paused_until, self.throttled = concurrent, 0, 0.0, 0

    def room(self, amount):
        now = time.monotonic()
        self.started = [(at, size) for at, size in self.started if now - at < 60]
        recent = sum(size for _, size in self.started)
        return (now >= self.paused_until and self.running < self.concurrent
                and (self.used == 0 or self.used + amount <= self.tokens)
                and (not self.started or recent + amount <= self.minute_tokens)
                and len(self.started) < self.minute_requests)

    def hold(self, amount):
        with self.ready:
            while not self.room(amount):
                self.ready.wait(1.0)
            self.used += amount
            self.running += 1
            self.started.append((time.monotonic(), amount))

    def release(self, amount):
        with self.ready:
            self.used -= amount
            self.running -= 1
            self.ready.notify_all()

    def rate_limited(self):
        """The first 429 pauses everyone. The second stops the trial."""
        with self.ready:
            self.throttled += 1
            if self.throttled >= 2:
                raise Halt("second HTTP 429 in this run")
            self.paused_until = time.monotonic() + PAUSE_SECONDS
        print(f"HTTP 429: every worker pauses {PAUSE_SECONDS} s", flush=True)


class RunLedger(Ledger):
    """The trial ledger, with 429s counted by the Flight for this run only, not from earlier runs."""

    def throttled(self):
        return 0


class Throttled:
    """A metered client that also waits for room in the shared in-flight budget."""

    def __init__(self, client, flight):
        self.client, self.flight = client, flight
        self.supports_response_format = True
        self.model = client.model

    def __call__(self, messages, **options):
        amount = api_tokens(sum(len(item["content"]) for item in messages))
        for attempt in range(2):
            self.flight.hold(amount)
            try:
                return self.client(messages, **options)
            except ValueError as error:
                if str(error) != "Savant HTTP 429" or attempt:
                    raise
            finally:
                self.flight.release(amount)
            self.flight.rate_limited()


def savant(key):
    return project_review.Savant(key, effort=register_check.REASONING, output=OUTPUT, timeout=2_400,
                                 socket_timeout=900, request_bytes=24_000_000)


def unit(out, ledger, key, flight, family, size_name):
    case = scenario(family, SIZES[size_name])
    shared = dict(index=None, lock=threading.Lock())
    created = {}
    with ThreadPoolExecutor(2) as pool:
        for future in [pool.submit(cell_run, out, ledger, key, flight, case, size_name, cell, created, shared)
                       for cell in CELLS[:2]]:
            future.result()
    with ThreadPoolExecutor(4) as pool:
        for future in [pool.submit(cell_run, out, ledger, key, flight, case, size_name, cell, created, shared)
                       for cell in CELLS[2:]]:
            future.result()


def cell_run(out, ledger, key, flight, case, size_name, cell, created, shared):
    family = case["family"]
    path = out / "runs" / f"{family}-{size_name}-{cell}.json"
    if path.exists():
        row = json.loads(path.read_text())
        if cell.startswith("create") and not row.get("error"):
            created[cell.split("-")[1]] = row["register"]
        return
    if (out / "STOP").exists():
        raise Halt("STOP file present")
    creator = None if cell.startswith("create") else cell.split("-")[0]
    name = f"{family}-{size_name}-{cell}"
    if creator and creator not in created:
        row = dict(family=family, size=size_name, cell=cell, error="its register was not created")
    else:
        with shared["lock"]:
            if shared["index"] is None and "small" in cell:
                shared["index"] = Index(case["messages"])
        client = Throttled(Metered(savant(key), ledger, cell, name), flight)
        started = time.monotonic()
        try:
            register, stats = run_cell(case, cell, created, client, shared["index"])
            upto = case["x"] if cell.startswith("create") else len(case["messages"])
            row = dict(family=family, size=size_name, cell=cell, seconds=round(time.monotonic() - started, 1),
                       register=register, stats=stats, **grade(case, register, upto))
        except Halt:
            raise
        except (ValueError, OSError) as error:
            row = dict(family=family, size=size_name, cell=cell, error=f"{type(error).__name__}: {error}"[:300])
        if cell.startswith("create") and not row.get("error"):
            created[cell.split("-")[1]] = row["register"]
    row["usd"] = round(sum(item["usd"] for item in list(ledger.rows) if item.get("run") == name), 6)
    mission.atomic(path, json.dumps(row, indent=1) + "\n")
    print(f"{family:8} {size_name:4} {cell:12} " + (row.get("error") or
          f"right {row['right']}/{row['rules']} decoys {row['decoys']} extra {row['invented']} "
          f"{row['seconds']:.0f}s") + f" ${row['usd']:.3f} total ${ledger.spent():.2f}", flush=True)
    if "HTTP 4" in row.get("error", "") and "429" not in row["error"]:
        raise Halt(row["error"])


def manifest(cap):
    import subprocess

    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                          cwd=Path(__file__).resolve().parent).stdout.strip()
    return dict(protocol="register-lifecycle-v1", model=project_review.MODEL, commit=head, cap_usd=cap,
                reasoning=register_check.REASONING, sizes=SIZES, growth=GROWTH, window=WINDOW, part=PART,
                found=FOUND, prompts=mission.digest([register_check.ROLE, SEARCH_ROLE, WINDOW_NOTE]),
                cases={f"{family}-{name}": mission.digest(scenario(family, tokens)) for family in FAMILIES
                       for name, tokens in SIZES.items()})


def run(out, cap, order=tuple(SIZES)):
    out.mkdir(parents=True, exist_ok=True)
    plan = manifest(cap)
    if (out / "plan.json").exists():
        saved = json.loads((out / "plan.json").read_text())
        if (saved["prompts"], saved["cases"]) != (plan["prompts"], plan["cases"]):
            raise SystemExit("The prompts or cases changed since this folder was started. Use a new --out")
    else:
        mission.atomic(out / "plan.json", json.dumps(plan, indent=1) + "\n")
    (out / "runs").mkdir(exist_ok=True)
    ledger, key, flight = RunLedger(out, cap), project_review.model_key(), Flight(INFLIGHT_TOKENS)
    for size_name in order:
        with ThreadPoolExecutor(WORKERS) as pool:
            for future in [pool.submit(unit, out, ledger, key, flight, family, size_name) for family in FAMILIES]:
                future.result()


def costs(out):
    """Per run: billed cost with caching, the same calls at the fresh-input price, and the tokens behind them."""
    result = {}
    path = out / "calls.jsonl"
    for line in (path.read_text().splitlines() if path.exists() else []):
        call = json.loads(line)
        fresh_price = (call.get("input", 0) * 100 + call.get("output", 0) * 500) / 1e9
        # Older rows lack the cached count. The billed cost gives it exactly: cached input costs 10 instead of 100.
        cached = call.get("cached")
        if cached is None:
            cached = max(0, round((fresh_price - call["usd"]) * 1e9 / 90)) if call.get("input") else 0
        item = result.setdefault(call["run"], dict(usd=0.0, uncached_usd=0.0, input=0, cached=0, output=0, calls=0))
        item["usd"] += call["usd"]
        item["uncached_usd"] += fresh_price if call.get("input") or call.get("output") else call["usd"]
        item["input"] += call.get("input", 0)
        item["cached"] += cached
        item["output"] += call.get("output", 0)
        item["calls"] += 1
    return result


def score(out):
    rows = [json.loads(path.read_text()) for path in sorted(out.glob("runs/*.json"))]
    spend = costs(out)
    cases = {}
    for row in rows:  # Grade the saved registers again, so a grading change applies to every run.
        if not row.get("error"):
            key = (row["family"], row["size"])
            case = cases.get(key) or cases.setdefault(key, scenario(row["family"], SIZES[row["size"]]))
            upto = case["x"] if row["cell"].startswith("create") else len(case["messages"])
            row.update(grade(case, row["register"], upto))
    table = {}
    for size_name in SIZES:
        for cell in CELLS:
            picked = [row for row in rows if row["size"] == size_name and row["cell"] == cell]
            done = [row for row in picked if not row.get("error")]
            if not picked:
                continue
            rules = sum(row["rules"] for row in done)
            by_pattern = {}
            for row in done:
                for pattern, result in row["outcome"].items():
                    by_pattern.setdefault(pattern, [0, 0])
                    by_pattern[pattern][0] += result == "right"
                    by_pattern[pattern][1] += 1
            table[f"{size_name}/{cell}"] = dict(
                runs=len(done), errors=len(picked) - len(done), right=sum(row["right"] for row in done), rules=rules,
                percent=round(100 * sum(row["right"] for row in done) / rules, 1) if rules else None,
                decoys=sum(row["decoys"] for row in done), invented=sum(row["invented"] for row in done),
                undecided=sum(row["undecided"] for row in done), placeholders=sum(row["placeholders"] for row in done),
                by_pattern={key: f"{a}/{b}" for key, (a, b) in sorted(by_pattern.items())},
                **cost_of([spend.get(f"{row['family']}-{size_name}-{cell}", {}) for row in picked]),
                median_seconds=sorted(row["seconds"] for row in done)[len(done) // 2] if done else None)
    marks = {}
    for size_name in SIZES:
        bb, ss = table.get(f"{size_name}/big-big"), table.get(f"{size_name}/small-small")
        if not (bb and ss):
            continue
        # A failed run counts as no rule right, so an error never helps an arm.
        share = lambda item: item["right"] / (10 * (item["runs"] + item["errors"]))
        if size_name != "300k":
            marks[f"{size_name} big-big at least 15 points above small-small"] = share(bb) - share(ss) >= 0.15
        marks[f"{size_name} big-big adopts no more decoys"] = bb["decoys"] <= ss["decoys"]
    return dict(table=table, marks=marks, passed=len(marks) == 7 and all(marks.values()))


def cost_of(items):
    total = lambda key: sum(item.get(key, 0) for item in items)
    return dict(usd=round(total("usd"), 3), uncached_usd=round(total("uncached_usd"), 3),
                input_tokens=total("input"), cached_share=round(total("cached") / total("input"), 3)
                if total("input") else 0.0, output_tokens=total("output"), calls=total("calls"))


def oracle(case, messages):
    """What a perfect reader would answer, for the self-test."""
    by_id = {row["id"]: row for row in messages}
    present = set(by_id)
    origin = {}
    answers = []
    for event in case["events"]:
        if event["kind"] in ("decline", "muse", "quote") or not all(ident in present for ident in event["ids"]):
            continue
        rule = case["rules"][event["rule"]]
        owner = next(ident for ident in event["ids"] if by_id[ident]["who"] == "owner")
        base = dict(rule=rule["key"], scope=["*"], message=owner, quote=event["quote"], context="", target="",
                    keeps_exceptions=True, reason="")
        kind = event["kind"]
        if kind in ("set", "agree"):
            origin[event["rule"]] = owner
            answers.append(dict(base, action="set", text=say(rule, event["value"]),
                                context=event["ids"][0] if kind == "agree" else ""))
        elif kind == "change":
            answers.append(dict(base, action="set", text=say(rule, event["value"])))
        elif kind == "revert":
            answers.append(dict(base, action="set", text=say(rule, event["value"]),
                                context=origin.get(event["rule"], "")))
        elif kind == "exception":
            answers.append(dict(base, action="exception", text=rule["exception"]))
        else:
            answers.append(dict(base, action="withdraw", text=f"The {rule['name']} rule is dropped."))
    return answers


def selftest(tokens=40_000):
    for family in FAMILIES:
        _, _, rules = rules_of(family)
        sentences = [say(rule, value) for rule in rules for value in rule["values"]] + [rule["exception"] for rule in rules]
        for rule in rules:
            for value in rule["values"]:
                hits = [text for text in sentences if has(text, value) and text not in
                        [say(rule, item) for item in rule["values"]]]
                assert not hits, (family, rule["name"], value, hits)
        case = scenario(family, tokens)
        assert sorted(rule["pattern"] for rule in case["rules"]) == sorted(PATTERNS)
        for upto, cell in ((case["x"], "create"), (len(case["messages"]), "update")):
            shown = case["messages"][:upto]
            answer = oracle(case, shown)
            scripted = lambda messages, **options: Reply(text=json.dumps(dict(corrections=answer, unclear=[])))
            grown, made, unclear = register_check.correct(empty(case), shown, scripted)
            result = grade(case, grown, upto)
            assert result["right"] == result["rules"] and not result["decoys"] and not result["invented"], \
                (family, cell, result, unclear)
            assert grade(case, empty(case), upto)["right"] == sum(
                1 for item in truth(case, upto).values() if item["status"] == "withdrawn"), (family, cell)
        index = Index(case["messages"])
        revert = next(event for event in case["events"] if event["kind"] == "revert")
        rule = case["rules"][revert["rule"]]
        found, _ = index.find([rule["template"].replace("{v}", ""), rule["name"]], revert["first"])
        assert any(has(case["messages"][i]["text"], rule["values"][0]) for i in found), (family, "search")
    return {name: (scenario("library", tokens)["tokens_x"], scenario("library", tokens)["tokens_y"])
            for name, tokens in (("40k", 40_000),)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["selftest", "run", "score"])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--cap-usd", type=float, default=CAP_USD)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--order", default=",".join(SIZES), help="sizes in the order to run them, such as 1m,2m,3m,300k")
    args = parser.parse_args(argv)
    if args.mode == "selftest":
        print("ok", selftest())
        return 0
    out = args.out.expanduser().resolve()
    if args.mode == "run":
        if not args.live:
            parser.error("add --live to send paid requests")
        try:
            order = tuple(args.order.split(","))
            if sorted(order) != sorted(SIZES):
                parser.error(f"name each of {', '.join(SIZES)} once")
            run(out, args.cap_usd, order)
        except Halt as reason:
            print(f"Stopped: {reason}. Finished runs are saved", flush=True)
    print(json.dumps(score(out), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
