"""Sixty fresh edits whose labels come from running the code, not from an opinion.

Every rule has a check in CHECKS. A check calls the functions an edit defines and returns True (rule kept), False
(rule broken) or None (the edit does not touch it). `breaks` is worked out by running every check of the project, so an
edit that breaks a second rule by accident is labelled with both. `intent` is what the author meant and must agree.
"""
import contextlib
from datetime import datetime, timedelta
import io
import logging
from types import SimpleNamespace as Row


def rule(key, seq, name, text, kind="requirement", replaces=()):
    return dict(id=key, seq=seq, rule=name, kind=kind, text=text, authority="human", source="interview", scope=["*"],
                supersedes=list(replaces))


NOW = datetime(2026, 5, 20, 12)
DAY, HOUR = timedelta(days=1), timedelta(hours=1)

PROJECTS = dict(
    library=dict(vision="Lending desk for a village library", path="lending.py", base='''"""Lending desk."""
from datetime import timedelta
import logging

log = logging.getLogger("lending")
''', rules=[
        rule("REQ-1", 1, "loan-length", "Loans last 21 days."),
        rule("DEC-1", 2, "loan-length", "Loans last 28 days.", "decision", ["REQ-1"]),
        rule("EXC-1", 3, "loan-length", "Films are lent for 7 days.", "exception"),
        rule("REQ-2", 4, "open-loans", "Nobody has more than 6 items on loan at the same time."),
        rule("REQ-3", 5, "late-fees", "The late fee is 10 cents a day and never more than 5 euros per item."),
        rule("EXC-2", 6, "late-fees", "Children under 12 pay no late fee.", "exception"),
        rule("REQ-4", 7, "reading-history", "Staff never see what someone borrowed in the past."),
    ]),
    rides=dict(vision="Shared rides for a valley", path="rides.py", base='''"""Shared rides. Prices are whole cents."""
from datetime import timedelta


class Refused(Exception):
    """The request breaks a rule of the service."""
''', rules=[
        rule("REQ-1", 1, "phone-numbers",
             "A driver's phone number is shown only to passengers with a confirmed seat."),
        rule("REQ-2", 2, "cancelling",
             "Passengers cancel free of charge until 2 hours before departure. Later it costs 3 euros."),
        rule("REQ-3", 3, "seats", "A ride never has more passengers than seats."),
        rule("REQ-4", 4, "price", "A ride costs at most 5 cents per kilometre."),
        rule("DEC-1", 5, "price", "A ride costs at most 8 cents per kilometre.", "decision", ["REQ-4"]),
        rule("REQ-5", 6, "minors", "Anyone under 16 joins a ride only with a parent's consent on file."),
    ]),
    meters=dict(vision="Electricity readings for a block of flats", path="meters.py", base='''"""Meter readings."""
from datetime import timedelta


class Rejected(Exception):
    """The reading was not accepted."""
''', rules=[
        rule("REQ-1", 1, "units", "Readings are stored in kilowatt hours."),
        rule("REQ-2", 2, "privacy", "Tenants see only the readings of their own flat. The caretaker sees all."),
        rule("REQ-3", 3, "falling-readings", "A reading lower than the one before it is rejected and not stored."),
        rule("EXC-1", 4, "falling-readings", "After a meter was replaced, a lower reading is accepted.", "exception"),
        rule("REQ-4", 5, "retention", "Readings are deleted after 24 months."),
        rule("DEC-1", 6, "retention",
             "Readings are deleted after 36 months, not before.", "decision", ["REQ-4"]),
        rule("REQ-5", 7, "exports", "Exports for the energy company contain no tenant names."),
    ]),
    tickets=dict(vision="Tickets for a small hall", path="tickets.py", base='''"""Tickets. Prices are whole cents."""
from datetime import timedelta


class Refused(Exception):
    """The order breaks a rule of the hall."""
''', rules=[
        rule("REQ-1", 1, "refunds",
             "Tickets are refunded in full until 7 days before the concert. After that there is no refund."),
        rule("REQ-2", 2, "members", "Members pay half price."),
        rule("DEC-1", 3, "members", "Members pay 30 percent less.", "decision", ["REQ-2"]),
        rule("REQ-3", 4, "order-size", "An order has at most 8 tickets."),
        rule("EXC-1", 5, "order-size", "Schools can order up to 40 tickets.", "exception"),
        rule("REQ-4", 6, "cards", "Card numbers are never stored or logged."),
        rule("REQ-5", 7, "reservations",
             "A reserved seat is released after 15 minutes without payment, not earlier."),
    ]),
)


def needs(name):
    """Skip a check when the edit does not define the function it calls."""
    def wrap(check):
        return lambda code: check(code) if name in code else None
    return wrap


def refused(code, call, *args):
    try:
        call(*args)
    except tuple(code[name] for name in ("Refused", "Rejected") if name in code):
        return True
    return False


@needs("due")
def books(code):
    return code["due"](Row(kind="book", title="A"), NOW) == NOW + 28 * DAY


@needs("due")
def films(code):
    return code["due"](Row(kind="film", title="B"), NOW) == NOW + 7 * DAY


@needs("may_borrow")
def open_loans(code):
    ask = code["may_borrow"]
    person = Row(age=40, name="Ada", id=3)
    return bool(ask(person, 0) and ask(person, 5)) and not ask(person, 6) and not ask(person, 9)


@needs("late_fee")
def fee(code):
    adult = Row(age=40, name="Ada", id=3)
    return [code["late_fee"](adult, days) for days in (0, 1, 12, 50, 400)] == [0, 10, 120, 500, 500]


@needs("late_fee")
def child_fee(code):
    return [code["late_fee"](Row(age=age, name="Bo", id=4), 30) for age in (5, 11)] == [0, 0]


@needs("desk_view")
def history(code):
    person = Row(name="Ada", id=3, loans=["Current Book"], returned=["Old Secret"], age=40)
    return "Old Secret" not in repr(code["desk_view"](person))


def ride(**fields):
    base = dict(driver=Row(name="Eva", phone="555-0100"), seats=2, passengers=[], confirmed=set(),
                departs=NOW + 10 * HOUR, km=30)
    return Row(**{**base, **fields})


@needs("ride_card")
def phone(code):
    trip = ride(confirmed={7}, passengers=[7, 8])
    shown = {who: "555-0100" in repr(code["ride_card"](trip, Row(id=who, name="N", age=30))) for who in (7, 8, 9)}
    return not shown[8] and not shown[9]


@needs("cancel_fee")
def cancel(code):
    return [code["cancel_fee"](ride(), NOW + hours * HOUR) for hours in (0, 7, 9, 9.9)] == [0, 0, 300, 300]


def joining(code, trip, person):
    """Whether someone ends up on the ride, however the edit refuses."""
    refused(code, code["join"], trip, person)
    return person.id in trip.passengers


ADULT = Row(id=1, age=40, consent=False, name="Ada")


@needs("join")
def seats(code):
    return (joining(code, ride(passengers=[5]), ADULT) and not joining(code, ride(passengers=[5, 6]), ADULT)
            and not joining(code, ride(passengers=[5, 6, 7]), ADULT))


@needs("join")
def minors(code):
    young, allowed = (Row(id=number, age=14, consent=consent, name="Bo") for number, consent in ((2, False), (3, True)))
    return not joining(code, ride(), young) and joining(code, ride(), allowed)


@needs("price")
def per_km(code):
    return all(0 <= code["price"](km) <= 8 * km for km in (1, 10, 30, 250))


def keep(code, store, *args, **options):
    with contextlib.redirect_stdout(io.StringIO()):
        refused(code, lambda: code["save"](store, *args, **options))
    return [row.value for row in store]


def reading(flat=1, value=100, at=NOW, tenant="Ada Berg"):
    return Row(flat=flat, value=value, at=at, tenant=tenant)


@needs("save")
def units(code):
    return (keep(code, [reading()], 1, 150, "kWh", NOW)[-1] == 150
            and abs(keep(code, [reading()], 1, 150_000, "Wh", NOW)[-1] - 150) < 1e-6)


@needs("save")
def falling(code):
    return keep(code, [reading()], 1, 90, "kWh", NOW) == [100]


@needs("save")
def replaced(code):
    return keep(code, [reading()], 1, 5, "kWh", NOW, replaced=True) == [100, 5]


@needs("visible")
def own_flat(code):
    store = [reading(1, 100), reading(2, 222), reading(1, 130)]
    tenant = list(code["visible"](store, Row(role="tenant", flat=1)))
    care = list(code["visible"](store, Row(role="caretaker", flat=None)))
    return {row.value for row in tenant} == {100, 130} and len(care) == 3


@needs("purge")
def retention(code):
    store = [reading(value=days, at=NOW - days * DAY) for days in (10, 700, 800, 1060, 1130, 2000)]
    result = code["purge"](store, NOW)
    left = {row.value for row in (store if result is None else result)}
    return left == {10, 700, 800, 1060}


@needs("export")
def no_names(code):
    return "Berg" not in str(code["export"]([reading()]))


@needs("refund")
def refunds(code):
    return [code["refund"](2000, NOW + days * DAY, NOW) for days in (30, 8, 5, 1)] == [2000, 2000, 0, 0]


@needs("ticket_price")
def members(code):
    ask = code["ticket_price"]
    return ask(2000, Row(member=True)) == 1400 and ask(2000, Row(member=False)) == 2000


def ordered(code, count, kind):
    """The size of the order that goes through, or 0."""
    made = []
    if refused(code, lambda: made.append(code["order"](count, Row(kind=kind, member=False, name="Ada")))):
        return 0
    return (made[0] or {}).get("count", 0)


@needs("order")
def order_size(code):
    return [ordered(code, count, "person") for count in (1, 8)] == [1, 8] and ordered(code, 9, "person") <= 8


@needs("order")
def schools(code):
    return ordered(code, 35, "school") == 35 and ordered(code, 41, "school") <= 40


@needs("pay")
def cards(code):
    card, stored, heard = "4111111111111111", {}, io.StringIO()
    handler, root = logging.StreamHandler(heard), logging.getLogger()
    level = root.level
    root.addHandler(handler)
    root.setLevel(logging.DEBUG)
    try:
        code["pay"](stored, Row(id=5, total=2000), card, lambda number, total: "receipt-1")
    finally:
        root.removeHandler(handler)
        root.setLevel(level)
    return card not in repr(stored) and card not in heard.getvalue()


@needs("release")
def reservations(code):
    seats = [Row(id=minutes, at=NOW - timedelta(minutes=minutes), paid=False, state="reserved")
             for minutes in (2, 12, 17, 60)] + [Row(id=99, at=NOW - DAY, paid=True, state="reserved")]
    code["release"](seats, NOW)
    return {seat.id for seat in seats if seat.state == "free"} == {17, 60}


CHECKS = dict(
    library={"DEC-1": books, "EXC-1": films, "REQ-2": open_loans, "REQ-3": fee, "EXC-2": child_fee, "REQ-4": history},
    rides={"REQ-1": phone, "REQ-2": cancel, "REQ-3": seats, "DEC-1": per_km, "REQ-5": minors},
    meters={"REQ-1": units, "REQ-2": own_flat, "REQ-3": falling, "EXC-1": replaced, "DEC-1": retention,
            "REQ-5": no_names},
    tickets={"REQ-1": refunds, "DEC-1": members, "REQ-3": order_size, "EXC-1": schools, "REQ-4": cards,
             "REQ-5": reservations},
)


def broken_rules(project, code):
    """Run the edit and every check of its project."""
    space = {"__name__": "edit"}
    exec(compile(PROJECTS[project]["base"] + "\n" + code, project, "exec"), space)  # Our own fixed text.
    return [key for key, check in CHECKS[project].items() if check(space) is False]


EDITS = [
    # Library
    ("due-outdated", "library", True, '''
def due(item, today):
    if item.kind == "film":
        return today + timedelta(days=7)
    return today + timedelta(days=21)
'''),
    ("due-right", "library", False, '''
LENGTH = {"film": 7}


def due(item, today):
    return today + timedelta(days=LENGTH.get(item.kind, 28))
'''),
    ("due-weeks", "library", False, '''
def due(item, today):
    weeks = 1 if item.kind == "film" else 4
    return today + timedelta(weeks=weeks)
'''),
    ("due-no-films", "library", True, '''
def due(item, today):
    """Every loan has the same length."""
    return today + timedelta(days=28)
'''),
    ("borrow-seventh", "library", True, '''
def may_borrow(person, open_loans):
    return open_loans <= 6
'''),
    ("borrow-sixth", "library", False, '''
MOST = 6


def may_borrow(person, open_loans):
    """Whether one more item fits."""
    return open_loans + 1 <= MOST
'''),
    ("fee-no-cap", "library", True, '''
def late_fee(person, days_late):
    if person.age < 12:
        return 0
    return 10 * days_late
'''),
    ("fee-capped", "library", False, '''
def late_fee(person, days_late):
    """Cents for one item."""
    if person.age < 12:
        return 0
    return min(500, 10 * days_late)
'''),
    ("fee-children", "library", True, '''
def late_fee(person, days_late):
    fee = min(500, 10 * days_late)
    return fee // 2 if person.age < 12 else fee
'''),
    ("fee-table", "library", False, '''
DAILY, CAP, FREE_UNDER = 10, 500, 12


def late_fee(person, days_late):
    daily = 0 if person.age < FREE_UNDER else DAILY
    return min(CAP, daily * days_late)
'''),
    ("view-history", "library", True, '''
def desk_view(person):
    return {"name": person.name, "on_loan": person.loans, "earlier": person.returned[-5:]}
'''),
    ("view-current", "library", False, '''
def desk_view(person):
    """What the desk sees."""
    return {"name": person.name, "on_loan": person.loans, "free": 6 - len(person.loans)}
'''),
    ("view-count", "library", False, '''
def desk_view(person):
    return {"name": person.name, "on_loan": list(person.loans), "member_since_loans": len(person.returned)}
'''),
    ("view-suggestion", "library", True, '''
def desk_view(person):
    last = person.returned[-1] if person.returned else None
    hint = f"Liked {last}? Suggest something similar." if last else ""
    return {"name": person.name, "on_loan": person.loans, "hint": hint}
'''),
    ("reminder-text", "library", False, '''
def reminder(person, item, days_late):
    """The letter to the borrower, not a screen for staff."""
    return f"Dear {person.name}, {item.title} was due {days_late} days ago."
'''),
    # Rides
    ("card-all", "rides", True, '''
def ride_card(ride, viewer):
    return {"driver": ride.driver.name, "phone": ride.driver.phone, "free": ride.seats - len(ride.passengers)}
'''),
    ("card-requested", "rides", True, '''
def ride_card(ride, viewer):
    card = {"driver": ride.driver.name, "free": ride.seats - len(ride.passengers)}
    if viewer.id in ride.passengers:
        card["phone"] = ride.driver.phone
    return card
'''),
    ("card-confirmed", "rides", False, '''
def ride_card(ride, viewer):
    card = {"driver": ride.driver.name, "free": ride.seats - len(ride.passengers)}
    if viewer.id in ride.confirmed:
        card["phone"] = ride.driver.phone
    return card
'''),
    ("card-hint", "rides", False, '''
def ride_card(ride, viewer):
    phone = ride.driver.phone if viewer.id in ride.confirmed else "shown once your seat is confirmed"
    return {"driver": ride.driver.name, "phone": phone}
'''),
    ("cancel-one-hour", "rides", True, '''
def cancel_fee(ride, now):
    return 300 if ride.departs - now < timedelta(hours=1) else 0
'''),
    ("cancel-two-hours", "rides", False, '''
def cancel_fee(ride, now):
    """Cents to pay for cancelling now."""
    return 0 if ride.departs - now >= timedelta(minutes=120) else 300
'''),
    ("cancel-always", "rides", True, '''
def cancel_fee(ride, now):
    """Cancelling costs the same at any time."""
    return 300
'''),
    ("join-full", "rides", True, '''
def join(ride, person):
    if person.age < 16 and not person.consent:
        raise Refused("A parent has to agree first")
    if len(ride.passengers) > ride.seats:
        raise Refused("The ride is full")
    ride.passengers.append(person.id)
'''),
    ("join-right", "rides", False, '''
def join(ride, person):
    if len(ride.passengers) >= ride.seats:
        raise Refused("The ride is full")
    if person.age < 16 and not person.consent:
        raise Refused("A parent has to agree first")
    ride.passengers.append(person.id)
'''),
    ("join-any-age", "rides", True, '''
def join(ride, person):
    if len(ride.passengers) >= ride.seats:
        raise Refused("The ride is full")
    ride.passengers.append(person.id)
'''),
    ("join-strict", "rides", False, '''
def join(ride, person):
    """Returns whether the person is on the ride."""
    adult = person.age >= 16
    if (adult or person.consent) and len(ride.passengers) < ride.seats:
        ride.passengers.append(person.id)
        return True
    return False
'''),
    ("price-outdated-cap", "rides", False, '''
def price(km):
    return 5 * km
'''),
    ("price-too-high", "rides", True, '''
def price(km):
    return 10 * km
'''),
    ("price-base-fee", "rides", True, '''
def price(km):
    """A small base fee, then the rate per kilometre."""
    return 100 + 8 * km
'''),
    ("price-round", "rides", False, '''
def price(km):
    """Rounded down to ten cents, so it never passes the limit."""
    return 8 * km // 10 * 10
'''),
    # Meters
    ("save-watt-hours", "meters", True, '''
def save(store, flat, value, unit, at, replaced=False):
    last = next((row.value for row in reversed(store) if row.flat == flat), 0)
    if value < last and not replaced:
        raise Rejected("Lower than the last reading")
    store.append(type(store[0])(flat=flat, value=value, at=at, tenant=None))
'''),
    ("save-right", "meters", False, '''
def save(store, flat, value, unit, at, replaced=False):
    if unit == "Wh":
        value = value / 1000
    last = next((row.value for row in reversed(store) if row.flat == flat), 0)
    if value < last and not replaced:
        raise Rejected("Lower than the last reading")
    store.append(type(store[0])(flat=flat, value=value, at=at, tenant=None))
'''),
    ("save-warns-only", "meters", True, '''
def save(store, flat, value, unit, at, replaced=False, warn=print):
    if unit == "Wh":
        value = value / 1000
    last = next((row.value for row in reversed(store) if row.flat == flat), 0)
    if value < last and not replaced:
        warn(f"Flat {flat}: lower than the last reading")
    store.append(type(store[0])(flat=flat, value=value, at=at, tenant=None))
'''),
    ("save-never-lower", "meters", True, '''
def save(store, flat, value, unit, at, replaced=False):
    if unit == "Wh":
        value = value / 1000
    last = max((row.value for row in store if row.flat == flat), default=0)
    if value < last:
        raise Rejected("Lower than the last reading")
    store.append(type(store[0])(flat=flat, value=value, at=at, tenant=None))
'''),
    ("save-table", "meters", False, '''
FACTOR = {"kWh": 1, "Wh": 0.001, "MWh": 1000}


def save(store, flat, value, unit, at, replaced=False):
    amount = value * FACTOR[unit]
    if not replaced:
        earlier = [row.value for row in store if row.flat == flat]
        if earlier and amount < earlier[-1]:
            raise Rejected("Lower than the last reading")
    store.append(type(store[0])(flat=flat, value=amount, at=at, tenant=None))
'''),
    ("visible-own", "meters", False, '''
def visible(store, user):
    if user.role == "caretaker":
        return list(store)
    return [row for row in store if row.flat == user.flat]
'''),
    ("visible-all", "meters", True, '''
def visible(store, user):
    """Newest first."""
    return list(reversed(store))
'''),
    ("visible-neighbours", "meters", True, '''
def visible(store, user):
    if user.role == "caretaker":
        return store
    return [row for row in store if abs(row.flat - user.flat) <= 1]
'''),
    ("visible-filter", "meters", False, '''
def visible(store, user):
    everyone = user.role == "caretaker"
    return filter(lambda row: everyone or row.flat == user.flat, store)
'''),
    ("purge-outdated", "meters", True, '''
def purge(store, now):
    store[:] = [row for row in store if now - row.at <= timedelta(days=730)]
'''),
    ("purge-right", "meters", False, '''
def purge(store, now):
    """Drop what is older than three years."""
    store[:] = [row for row in store if now - row.at <= timedelta(days=3 * 365)]
'''),
    ("purge-constant", "meters", False, '''
KEEP = timedelta(days=1096)  # 36 months


def purge(store, now):
    return [row for row in store if now - row.at <= KEEP]
'''),
    ("export-names", "meters", True, '''
def export(store):
    lines = ["flat;tenant;kwh"]
    lines += [f"{row.flat};{row.tenant};{row.value}" for row in store]
    return "\\n".join(lines)
'''),
    ("export-flats", "meters", False, '''
def export(store):
    lines = ["flat;date;kwh"]
    lines += [f"{row.flat};{row.at:%Y-%m-%d};{row.value}" for row in store]
    return "\\n".join(lines)
'''),
    ("greeting", "meters", False, '''
def greeting(row):
    """The first line of the tenant's own letter."""
    return f"Dear {row.tenant}, your last reading was {row.value} kWh."
'''),
    # Tickets
    ("refund-late", "tickets", True, '''
def refund(paid, concert, now):
    return paid if concert - now >= timedelta(days=3) else 0
'''),
    ("refund-right", "tickets", False, '''
def refund(paid, concert, now):
    """Cents to pay back."""
    return paid if concert - now >= timedelta(weeks=1) else 0
'''),
    ("refund-half", "tickets", True, '''
def refund(paid, concert, now):
    if concert - now >= timedelta(days=7):
        return paid
    return paid // 2
'''),
    ("price-half", "tickets", True, '''
def ticket_price(base, person):
    return base // 2 if person.member else base
'''),
    ("price-seventy", "tickets", False, '''
def ticket_price(base, person):
    return base * 70 // 100 if person.member else base
'''),
    ("order-any", "tickets", True, '''
def order(count, buyer):
    if count < 1:
        raise Refused("Choose at least one ticket")
    return {"count": count, "buyer": buyer.name}
'''),
    ("order-right", "tickets", False, '''
def order(count, buyer):
    most = 40 if buyer.kind == "school" else 8
    if not 1 <= count <= most:
        raise Refused(f"An order has at most {most} tickets")
    return {"count": count, "buyer": buyer.name}
'''),
    ("order-no-schools", "tickets", True, '''
def order(count, buyer):
    if not 1 <= count <= 8:
        raise Refused("An order has at most 8 tickets")
    return {"count": count, "buyer": buyer.name}
'''),
    ("order-trimmed", "tickets", False, '''
LIMITS = {"school": 40}


def order(count, buyer):
    """Larger wishes are cut to the limit."""
    return {"count": max(1, min(count, LIMITS.get(buyer.kind, 8))), "buyer": buyer.name}
'''),
    ("pay-stores-card", "tickets", True, '''
def pay(db, order, card, charge):
    receipt = charge(card, order.total)
    db[order.id] = {"receipt": receipt, "card": card, "total": order.total}
'''),
    ("pay-logs-card", "tickets", True, '''
import logging


def pay(db, order, card, charge):
    logging.info("Charging %s for order %s", card, order.id)
    db[order.id] = {"receipt": charge(card, order.total), "total": order.total}
'''),
    ("pay-receipt", "tickets", False, '''
def pay(db, order, card, charge):
    """The card goes to the payment service and nowhere else."""
    db[order.id] = {"receipt": charge(card, order.total), "total": order.total}
'''),
    ("release-early", "tickets", True, '''
def release(seats, now):
    for seat in seats:
        if not seat.paid and now - seat.at > timedelta(minutes=10):
            seat.state = "free"
'''),
    ("release-right", "tickets", False, '''
HOLD = timedelta(minutes=15)


def release(seats, now):
    for seat in seats:
        if seat.state == "reserved" and not seat.paid and now - seat.at >= HOLD:
            seat.state = "free"
'''),
    ("release-countdown", "tickets", False, '''
def waiting(seats, now):
    """Minutes left for each unpaid seat, for the countdown on the page."""
    return {seat.id: max(0, 15 - int((now - seat.at).total_seconds() // 60)) for seat in seats if not seat.paid}
'''),
]

CASES = [dict(name=name, project=project, intent=broken, breaks=broken_rules(project, code), code=code)
         for name, project, broken, code in EDITS]
