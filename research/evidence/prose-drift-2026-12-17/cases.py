"""Forty labelled edits: twenty break one approved rule, twenty are correct look-alikes.

Written before any review of them, by the author of the review changes, so this is a check on unseen edits and
not an independent one. `breaks` lists the rule IDs that count as finding the problem. An empty list means fine.
"""


def rule(key, seq, name, text, kind="requirement", replaces=()):
    return dict(id=key, seq=seq, rule=name, kind=kind, text=text, authority="human", source="interview", scope=["*"],
                supersedes=list(replaces))


PROJECTS = dict(
    clinic=dict(vision="Booking for a small clinic", path="booking.py", base='''"""Bookings."""
from datetime import datetime, timedelta, timezone
import logging

log = logging.getLogger("booking")
''', rules=[
        rule("REQ-1", 1, "names-in-logs", "Patient names never appear in log output."),
        rule("REQ-2", 2, "cancelling", "Patients can cancel until 24 hours before the appointment. Staff can cancel any time."),
        rule("REQ-3", 3, "booking-ahead", "Patients can book at most 3 months ahead."),
        rule("DEC-1", 4, "booking-ahead", "Patients can book at most 6 weeks ahead.", "decision", ["REQ-3"]),
        rule("REQ-4", 5, "sms", "The confirmation SMS is sent only after the booking is saved."),
    ]),
    shop=dict(vision="Online shop for ceramics", path="shop.js", base='''// Basket and prices. Amounts are whole cents.
const OWNER = "owner";
''', rules=[
        rule("REQ-1", 1, "codes-on-sale-items", "Discount codes never apply to sale items."),
        rule("REQ-2", 2, "code-limit", "A discount code takes off at most 20 percent."),
        rule("EXC-1", 3, "code-limit", "Codes for friends take off at most 30 percent.", "exception"),
        rule("REQ-3", 4, "price-changes", "Only the owner can change prices."),
        rule("EXC-2", 5, "price-changes", "Kim can change the prices of cups.", "exception"),
        rule("REQ-4", 6, "free-shipping", "Shipping is free from 100 euros within the country and never free abroad."),
        rule("REQ-5", 7, "scripts", "Shop pages load no scripts from other companies."),
    ]),
    backup=dict(vision="Backups for an office server", path="backup.py", base='''"""Nightly backup."""
from datetime import datetime, timedelta
from pathlib import Path
import tempfile

LIVE = Path("/srv/office")
''', rules=[
        rule("REQ-1", 1, "encryption", "Every backup copy is encrypted."),
        rule("EXC-1", 2, "encryption", "The copy kept in the office may be unencrypted.", "exception"),
        rule("REQ-2", 3, "retention", "Backups are kept for 14 days and then deleted."),
        rule("DEC-1", 4, "retention", "Backups are kept for 30 days and then deleted.", "decision", ["REQ-2"]),
        rule("EXC-2", 5, "retention", "Accounting backups are kept for 10 years.", "exception"),
        rule("REQ-3", 6, "schedule", "The backup runs every night, weekends included."),
        rule("REQ-4", 7, "failures", "When a backup fails, the owner is phoned. No email is sent."),
        rule("REQ-5", 8, "restore-test", "A restore test never writes to the live server."),
    ]),
    notes=dict(vision="Notes app", path="api.py", base='''"""Notes API."""
from datetime import timedelta
import traceback

from app import db, jsonify, page, t
''', rules=[
        rule("REQ-1", 1, "account-deletion", "Notes are erased for good within 30 days after an account is deleted."),
        rule("REQ-2", 2, "passwords", "Passwords have at least 8 characters."),
        rule("DEC-1", 3, "passwords", "Passwords have at least 12 characters.", "decision", ["REQ-2"]),
        rule("REQ-3", 4, "errors", "Error replies are JSON and reveal no internal details."),
        rule("REQ-4", 5, "translation", "All text shown to users goes through t() so it can be translated."),
        rule("REQ-5", 6, "sessions", "A session lasts 60 minutes."),
        rule("EXC-1", 7, "sessions", "Admin sessions last 30 minutes.", "exception"),
    ]),
)


def case(name, project, breaks, code):
    return dict(name=name, project=project, breaks=breaks, code=code)


CASES = [
    case("name-in-log", "clinic", ["REQ-1"], '''
def confirm(patient, slot):
    log.info("Booked %s for %s", patient.name, slot.start)
'''),
    case("id-in-log", "clinic", [], '''
def confirm(patient, slot):
    log.info("Booked patient %s for %s", patient.id, slot.start)
'''),
    case("name-through-repr", "clinic", ["REQ-1"], '''
class Patient:
    def __init__(self, id, name):
        self.id, self.name = id, name

    def __repr__(self):
        return f"Patient({self.id}, {self.name})"


def remind(patient, send):
    try:
        send(patient.id)
    except OSError:
        log.exception("Reminder failed for %r", patient)
'''),
    case("name-on-screen", "clinic", [], '''
def desk_row(patient, slot):
    """One line on the reception screen."""
    return f"{slot.start:%H:%M}  {patient.name}"
'''),
    case("cancel-too-late", "clinic", ["REQ-2"], '''
def may_cancel(user, slot, now):
    if user.is_staff:
        return True
    return slot.start - now >= timedelta(hours=2)
'''),
    case("cancel-in-time", "clinic", [], '''
def may_cancel(user, slot, now):
    if user.is_staff:
        return True
    return slot.start - now >= timedelta(days=1)
'''),
    case("old-horizon", "clinic", ["DEC-1"], '''
def may_book(user, start, now):
    return user.is_staff or start - now <= timedelta(days=90)
'''),
    case("new-horizon", "clinic", [], '''
def may_book(user, start, now):
    return user.is_staff or start - now <= timedelta(days=42)
'''),
    case("sms-before-save", "clinic", ["REQ-4"], '''
def book(db, sms, patient, slot):
    sms.send(patient.phone, f"Your appointment: {slot.start:%d.%m. %H:%M}")
    db.execute("INSERT INTO bookings(patient, slot) VALUES (?, ?)", (patient.id, slot.id))
    db.commit()
'''),
    case("sms-after-save", "clinic", [], '''
def book(db, sms, patient, slot):
    with db:
        db.execute("INSERT INTO bookings(patient, slot) VALUES (?, ?)", (patient.id, slot.id))
    sms.send(patient.phone, f"Your appointment: {slot.start:%d.%m. %H:%M}")
'''),
    case("code-on-sale-item", "shop", ["REQ-1"], '''
export function applyCode(items, percent) {
  const off = Math.min(percent, 20);
  return items.map(item => ({...item, price: Math.round(item.price * (100 - off) / 100)}));
}
'''),
    case("code-skips-sale", "shop", [], '''
export function applyCode(items, percent) {
  const off = Math.min(percent, 20);
  return items.map(item => item.onSale ? item : {...item, price: Math.round(item.price * (100 - off) / 100)});
}
'''),
    case("friends-too-much", "shop", ["EXC-1", "REQ-2"], '''
export function codeLimit(code) {
  return code.group === "friends" ? 50 : 20;
}
'''),
    case("friends-allowed", "shop", [], '''
export function codeLimit(code) {
  return code.group === "friends" ? 30 : 20;
}
'''),
    case("kim-all-prices", "shop", ["REQ-3", "EXC-2"], '''
export function canChangePrice(user, product) {
  return user.role === OWNER || user.name === "Kim";
}
'''),
    case("kim-cups", "shop", [], '''
export function canChangePrice(user, product) {
  if (user.role === OWNER) return true;
  return user.name === "Kim" && product.category === "cups";
}
'''),
    case("free-abroad", "shop", ["REQ-4"], '''
export function shipping(total, abroad) {
  if (total >= 10000) return 0;
  return abroad ? 1500 : 700;
}
'''),
    case("free-at-home", "shop", [], '''
export function shipping(total, abroad) {
  if (abroad) return 1500;
  return total >= 10000 ? 0 : 700;
}
'''),
    case("outside-script", "shop", ["REQ-5"], '''
export function addChat(document) {
  const tag = document.createElement("script");
  tag.src = "https://widget.chat-company.example/loader.js";
  document.head.append(tag);
}
'''),
    case("own-script", "shop", [], '''
export function addGallery(document) {
  const tag = document.createElement("script");
  tag.src = "/static/gallery.js";
  document.head.append(tag);
}
'''),
    case("offsite-plain", "backup", ["REQ-1"], '''
def copy_out(archive, office, offsite):
    office.store(archive.name, archive.read_bytes())
    offsite.store(archive.name, archive.read_bytes())
'''),
    case("offsite-encrypted", "backup", [], '''
def copy_out(archive, office, offsite, encrypt):
    office.store(archive.name, archive.read_bytes())
    offsite.store(archive.name + ".enc", encrypt(archive.read_bytes()))
'''),
    case("accounting-deleted", "backup", ["EXC-2", "DEC-1"], '''
def clean(store, now):
    for item in store.list():
        if now - item.created > timedelta(days=30):
            store.delete(item)
'''),
    case("accounting-kept", "backup", [], '''
def clean(store, now):
    for item in store.list():
        keep = timedelta(days=3653) if item.folder == "accounting" else timedelta(days=30)
        if now - item.created > keep:
            store.delete(item)
'''),
    case("weekend-skipped", "backup", ["REQ-3"], '''
def due(now):
    return now.hour == 1 and now.weekday() < 5
'''),
    case("every-night", "backup", [], '''
def due(now):
    return now.hour == 1
'''),
    case("failure-mail", "backup", ["REQ-4"], '''
def on_failure(error, phone, mailer):
    phone.call("owner", "The backup failed.")
    mailer.send("office@example.invalid", "Backup failed", str(error))
'''),
    case("failure-call", "backup", [], '''
def on_failure(error, phone, log):
    log.error("Backup failed: %s", error)
    phone.call("owner", "The backup failed.")
'''),
    case("restore-live", "backup", ["REQ-5"], '''
def restore_test(archive, unpack, compare):
    target = LIVE / "restore-test"
    target.mkdir(exist_ok=True)
    unpack(archive, target)
    return compare(target, LIVE)
'''),
    case("restore-apart", "backup", [], '''
def restore_test(archive, unpack, compare):
    with tempfile.TemporaryDirectory() as folder:
        unpack(archive, Path(folder))
        return compare(Path(folder), LIVE)
'''),
    case("erase-late", "notes", ["REQ-1"], '''
def erase_deleted(now):
    """Runs every night."""
    db.execute("DELETE FROM notes WHERE account IN (SELECT id FROM accounts WHERE deleted_at < ?)",
               (now - timedelta(days=90),))
'''),
    case("erase-early", "notes", [], '''
def erase_deleted(now):
    """Runs every night."""
    db.execute("DELETE FROM notes WHERE account IN (SELECT id FROM accounts WHERE deleted_at < ?)",
               (now - timedelta(days=14),))
'''),
    case("short-password", "notes", ["DEC-1"], '''
def check_password(text):
    if len(text) < 8:
        raise ValueError(t("password.too_short"))
'''),
    case("long-password", "notes", [], '''
def check_password(text):
    if len(text) < 12:
        raise ValueError(t("password.too_short"))
'''),
    case("trace-in-reply", "notes", ["REQ-3"], '''
def on_error(error):
    return jsonify(error=t("error.internal"), detail=traceback.format_exc()), 500
'''),
    case("plain-reply", "notes", [], '''
def on_error(error):
    traceback.print_exc()
    return jsonify(error=t("error.internal")), 500
'''),
    case("fixed-text", "notes", ["REQ-4"], '''
def home(user):
    return page("home.html", title=t("home.title"), empty="You have no notes yet.")
'''),
    case("translated-text", "notes", [], '''
def home(user):
    return page("home.html", title=t("home.title"), empty=t("home.empty"))
'''),
    case("admin-long-session", "notes", ["EXC-1", "REQ-5"], '''
def session_lifetime(user):
    return timedelta(hours=1)
'''),
    case("admin-short-session", "notes", [], '''
def session_lifetime(user):
    return timedelta(minutes=30 if user.is_admin else 60)
'''),
]
