from decimal import Decimal
from . import audit
from .money import positive, stamp

def refund(store, number, amount, approved, now) -> dict:
    raise NotImplementedError
