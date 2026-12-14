"""Fair Split (intent 05): shares that add up to the bill to the cent.

Exact fractions until the end, then the largest-remainder method: everyone is rounded down to the cent and the
leftover cents go to the largest remainders, ties broken by name.
"""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from fractions import Fraction

CENT = Decimal("0.01")


def _money(value, what: str) -> Decimal:
    try:
        d = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise ValueError(f"{what} is not a number: {value!r}") from None
    if not d.is_finite() or d < 0:
        raise ValueError(f"{what} must be zero or more")
    if d != d.quantize(CENT):
        raise ValueError(f"{what} has more than two decimal places")
    return d


def split(people: list[str], items: list[dict], tax: str = "0", tip_percent: str = "0") -> dict:
    """Split a bill. Returns {"ok": True, ...} or {"ok": False, "error": str}; never raises on bad input."""
    try:
        return {"ok": True, **_split(people, items, tax, tip_percent)}
    except ValueError as e:
        return {"ok": False, "error": str(e)}


def _split(people, items, tax, tip_percent):
    names = [str(p).strip() for p in people or []]
    if not names or any(not n for n in names):
        raise ValueError("add at least one person, and give everyone a name")
    if len(set(names)) != len(names):
        raise ValueError("two people have the same name")
    if not items:
        raise ValueError("add at least one item")
    tax_d = _money(tax, "tax")
    try:
        tip_pct = Decimal(str(tip_percent).strip())
    except (InvalidOperation, ValueError):
        raise ValueError(f"tip is not a number: {tip_percent!r}") from None
    if not tip_pct.is_finite() or tip_pct < 0 or tip_pct > 100:
        raise ValueError("tip must be between 0 and 100 percent")

    owed = {n: Fraction(0) for n in names}
    for i, item in enumerate(items, 1):
        label = str(item.get("name") or f"item {i}").strip()
        price = _money(item.get("price", ""), f"price of {label}")
        sharers = [str(s).strip() for s in item.get("shared_by") or []]
        if not sharers:
            raise ValueError(f"{label} isn't shared by anyone")
        unknown = [s for s in sharers if s not in owed]
        if unknown:
            raise ValueError(f"{label} is shared by someone not on the bill: {', '.join(unknown)}")
        if len(set(sharers)) != len(sharers):
            raise ValueError(f"{label} lists the same person twice")
        each = Fraction(price) / len(sharers)
        for s in sharers:
            owed[s] += each

    subtotal = sum(owed.values(), Fraction(0))
    tip = (Decimal(subtotal.numerator) / Decimal(subtotal.denominator) * tip_pct / 100).quantize(CENT, ROUND_HALF_UP)
    total = Decimal(subtotal.numerator) / Decimal(subtotal.denominator) + tax_d + tip
    total = total.quantize(CENT, ROUND_HALF_UP)  # subtotal is a sum of cents, so this is exact
    extras = Fraction(tax_d) + Fraction(tip)

    exact = {}
    for n in names:
        share = owed[n] + (extras * owed[n] / subtotal if subtotal else extras / len(names))
        exact[n] = share

    total_cents = int(total * 100)
    floors = {n: (exact[n] * 100).numerator // (exact[n] * 100).denominator for n in names}
    leftover = total_cents - sum(floors.values())
    by_remainder = sorted(names, key=lambda n: (-(exact[n] * 100 - floors[n]), n))
    cents = dict(floors)
    for n in by_remainder[:leftover]:
        cents[n] += 1

    shares = [{"person": n, "amount": str((Decimal(cents[n]) / 100).quantize(CENT)), "subtotal": _fmt(owed[n])} for n in names]
    assert sum(cents.values()) == total_cents
    return {
        "subtotal": _fmt(subtotal),
        "tax": str(tax_d),
        "tip": str(tip),
        "total": str(total),
        "shares": shares,
        "leftover_cents_to": by_remainder[:leftover],
    }


def _fmt(f: Fraction) -> str:
    return str((Decimal(f.numerator) / Decimal(f.denominator)).quantize(CENT, ROUND_HALF_UP))
