from decimal import Decimal


def period_totals(store) -> dict:
    out = {}
    for invoice in store.invoices.values():
        if invoice["status"] in ("draft", "void"):
            continue
        by_currency = out.setdefault(invoice["created"][:7], {})
        by_currency[invoice["currency"]] = by_currency.get(invoice["currency"], Decimal("0.00")) + invoice["total"]
    return out
