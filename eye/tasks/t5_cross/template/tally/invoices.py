from datetime import timedelta
from decimal import Decimal
from . import audit
from .money import round_amount, stamp

def create_invoice(store, customer_email, lines, currency, now) -> dict:
    raise NotImplementedError

def issue(store, number, now) -> None:
    raise NotImplementedError

def void(store, number, now) -> None:
    raise NotImplementedError

def delete(store, number, now) -> None:
    raise NotImplementedError
