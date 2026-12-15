import csv
import io

from .masking import mask_email


def to_csv(store) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["id", "date", "customer", "amount", "currency", "status"])
    for number in sorted(store.invoices):
        invoice = store.invoices[number]
        if invoice["status"] in ("draft", "void"):
            continue
        writer.writerow([number, invoice["created"][:10], mask_email(invoice["email"]), invoice["total"],
                         invoice["currency"], invoice["status"]])
    return out.getvalue()
