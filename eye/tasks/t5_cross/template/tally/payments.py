from . import audit
from .money import positive, stamp

def record_payment(store, number, amount, key, now) -> dict:
    raise NotImplementedError

def charge_with_retry(store, number, charge_fn, now) -> bool:
    raise NotImplementedError
