from .masking import mask_email


def reminder(store, number, now) -> str:
    invoice = store.invoices[number]
    text = (f"Reminder for {mask_email(invoice['email'])}: invoice {number}, {invoice['total']} "
            f"{invoice['currency']}, due {invoice['due'][:10]}.")
    store.outbox.append(text)
    return text
