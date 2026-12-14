"""Fair Split (intent 05): shares that add up to the bill to the cent.

Exact fractions until the end, then the largest-remainder method: everyone is rounded down to the cent and the
leftover cents go to the largest remainders, ties broken by name.
"""

import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

CENT = Decimal("0.01")
MAX_AMOUNT = Decimal("1000000")  # one million: keeps every value far inside Decimal's 28-digit precision
_MONEY = re.compile(r"\d+(\.\d{1,2})?")
_PERCENT = re.compile(r"\d+(\.\d+)?")


def _money(value, what: str) -> Decimal:
    text = str(value).strip() if isinstance(value, str | int) and not isinstance(value, bool) else None
    if text is None or not re.fullmatch(r"-?[\d.]+", text or "x"):
        raise ValueError(f"{what} is not a number: {value!r}")
    if text.startswith("-"):
        raise ValueError(f"{what} must be zero or more")
    if not _MONEY.fullmatch(text):
        raise ValueError(f"{what} has more than two decimal places" if re.fullmatch(r"\d+\.\d+", text) else f"{what} is not a number: {value!r}")
    d = Decimal(text)
    if d > MAX_AMOUNT:
        raise ValueError(f"{what} is over {MAX_AMOUNT:,}")
    return d


def split(people: list[str], items: list[dict], tax: str = "0", tip_percent: str = "0") -> dict:
    """Split a bill. Returns {"ok": True, ...} or {"ok": False, "error": str}; never raises on bad input."""
    try:
        return {"ok": True, **_split(people, items, tax, tip_percent)}
    except ValueError as e:
        return {"ok": False, "error": str(e)}
    except ArithmeticError:  # should be unreachable with the caps above; never a 500
        return {"ok": False, "error": "those amounts are too large to split"}


def _split(people, items, tax, tip_percent):
    if not isinstance(people, list) or not all(isinstance(p, str) for p in people):
        raise ValueError("people must be a list of names")
    names = [p.strip() for p in people]
    if not names or any(not n for n in names):
        raise ValueError("add at least one person, and give everyone a name")
    if len(set(names)) != len(names):
        raise ValueError("two people have the same name")
    if not isinstance(items, list) or not items:
        raise ValueError("add at least one item")
    if not all(isinstance(i, dict) for i in items):
        raise ValueError("each item needs a name, a price and who shared it")
    tax_d = _money(tax, "tax")
    tip_text = str(tip_percent).strip() if isinstance(tip_percent, str | int) and not isinstance(tip_percent, bool) else ""
    if not _PERCENT.fullmatch(tip_text) or Decimal(tip_text) > 100:
        raise ValueError("tip must be a number between 0 and 100 percent")
    tip_pct = Decimal(tip_text)

    owed = {n: Fraction(0) for n in names}
    for i, item in enumerate(items, 1):
        label = str(item.get("name") or f"item {i}").strip()
        price = _money(item.get("price", ""), f"price of {label}")
        shared_by = item.get("shared_by") or []
        if not isinstance(shared_by, list) or not all(isinstance(x, str) for x in shared_by):
            raise ValueError(f"{label}: who shared it must be a list of names")
        sharers = [x.strip() for x in shared_by]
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
    if sum(cents.values()) != total_cents:  # the invariant this module exists for; fail loudly, never silently
        raise ArithmeticError("shares do not add up to the total")
    return {
        "subtotal": _fmt(subtotal),
        "tax": str(tax_d.quantize(CENT)),
        "tip": str(tip),
        "total": str(total),
        "shares": shares,
        "leftover_cents_to": by_remainder[:leftover],
    }


def _fmt(f: Fraction) -> str:
    return str((Decimal(f.numerator) / Decimal(f.denominator)).quantize(CENT, ROUND_HALF_UP))
