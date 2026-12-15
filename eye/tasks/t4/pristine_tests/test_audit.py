from ledgerline.api import public as api
from tests.support import LedgerCase


class AuditTests(LedgerCase):
    def test_create_and_issue_are_audited(self):
        inv = self.invoice()
        actions = [e["action"] for e in api.audit_entries(self.store, inv["id"])]
        self.assertEqual(actions, ["invoice.created", "invoice.issued"])

    def test_entries_are_numbered(self):
        self.invoice()
        self.assertEqual([e["n"] for e in api.audit_entries(self.store)], [1, 2])

    def test_returned_entries_are_copies(self):
        self.invoice()
        api.audit_entries(self.store)[0]["action"] = "tampered"
        self.assertEqual(api.audit_entries(self.store)[0]["action"], "invoice.created")
