"""In-memory store shared by every module."""


class Store:
    def __init__(self):
        self.invoices = {}      # number -> dict
        self.payments = []
        self.refunds = []
        self.fees = []
        self.audit = []
        self.outbox = []
        self._seq = {}

    def next_number(self, year: int) -> str:
        self._seq[year] = self._seq.get(year, 0) + 1
        return f"INV-{year}-{self._seq[year]:06d}"
