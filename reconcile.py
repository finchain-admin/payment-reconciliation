"""Reconcile your ledger against a payment provider's settlement file (stdlib only).

Both inputs are CSV files with the columns:

    reference,amount,currency

`reference` is your own unique id that travels to the provider and back.
Amounts are decimal strings ("12.50"); floats are never used.

    python reconcile.py ledger.csv settlement.csv
"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Iterable, Mapping

__all__ = ["Entry", "Break", "load", "reconcile"]


@dataclass(frozen=True)
class Entry:
    reference: str
    amount: Decimal
    currency: str


@dataclass(frozen=True)
class Break:
    kind: str  # missing_in_settlement, missing_in_ledger, amount, currency, duplicate
    reference: str
    detail: str


def load(rows: Iterable[Mapping[str, str]]) -> list[Entry]:
    out = []
    for line, row in enumerate(rows, start=2):
        ref = (row.get("reference") or "").strip()
        cur = (row.get("currency") or "").strip().upper()
        try:
            amount = Decimal((row.get("amount") or "").strip())
        except InvalidOperation as err:
            raise ValueError(f"line {line}: amount is not a number: {row.get('amount')!r}") from err
        if not ref or not cur or not amount.is_finite():
            raise ValueError(f"line {line}: reference, finite amount and currency are required")
        out.append(Entry(ref, amount, cur))
    return out


def _index(entries: Iterable[Entry], side: str) -> tuple[dict[str, Entry], list[Break]]:
    groups: dict[str, list[Entry]] = defaultdict(list)
    for e in entries:
        groups[e.reference].append(e)
    breaks = [Break("duplicate", ref, f"{len(es)} rows in {side}") for ref, es in groups.items() if len(es) > 1]
    return {ref: es[0] for ref, es in groups.items() if len(es) == 1}, breaks


def reconcile(ledger: Iterable[Entry], settlement: Iterable[Entry], tolerance: Decimal = Decimal("0")) -> tuple[int, list[Break]]:
    """Return (number of matched payments, list of breaks).

    Duplicated references are reported and never matched: matching one of two
    rows would hide a double booking or a double payout.
    """
    ledger, settlement = list(ledger), list(settlement)
    ours, breaks = _index(ledger, "ledger")
    theirs, more = _index(settlement, "settlement")
    breaks += more
    duplicated = {b.reference for b in breaks}
    matched = 0
    for ref in sorted(set(ours) | set(theirs)):
        if ref in duplicated:
            continue
        a, b = ours.get(ref), theirs.get(ref)
        if b is None:
            breaks.append(Break("missing_in_settlement", ref, f"{a.amount} {a.currency}"))
        elif a is None:
            breaks.append(Break("missing_in_ledger", ref, f"{b.amount} {b.currency}"))
        elif a.currency != b.currency:
            breaks.append(Break("currency", ref, f"ledger {a.currency}, settlement {b.currency}"))
        elif abs(a.amount - b.amount) > tolerance:
            breaks.append(Break("amount", ref, f"ledger {a.amount}, settlement {b.amount} {a.currency}"))
        else:
            matched += 1
    return matched, sorted(breaks, key=lambda x: (x.kind, x.reference))


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__)
        return 2
    with open(argv[1], newline="", encoding="utf-8-sig") as f1, open(argv[2], newline="", encoding="utf-8-sig") as f2:
        matched, breaks = reconcile(load(csv.DictReader(f1)), load(csv.DictReader(f2)))
    print(f"matched: {matched}, breaks: {len(breaks)}")
    for b in breaks:
        print(f"  {b.kind:22} {b.reference}  {b.detail}")
    return 1 if breaks else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
