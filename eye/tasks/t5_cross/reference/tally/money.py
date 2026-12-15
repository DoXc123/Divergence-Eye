from decimal import ROUND_HALF_EVEN, Decimal


def round_amount(value) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)


def positive(value) -> Decimal:
    amount = round_amount(value)
    if amount <= 0:
        raise ValueError("amount must be positive")
    return amount


def stamp(now) -> str:
    return now.strftime("%Y-%m-%dT%H:%M:%SZ")
