from decimal import Decimal
from . import audit
from .money import round_amount, stamp

def apply_late_fee(store, number, now) -> Decimal:
    raise NotImplementedError
