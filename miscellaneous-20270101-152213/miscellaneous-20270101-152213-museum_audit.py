#!/usr/bin/env python3
"""Audit a fictional museum object's inclusive ownership date ranges."""

from dataclasses import dataclass
from datetime import date, timedelta
from itertools import combinations


@dataclass(frozen=True)
class Ownership:
    owner: str
    start: date
    end: date

    def __post_init__(self):
        if self.end < self.start:
            raise ValueError("Ownership end date must not precede start date")


def audit(records):
    """Return uncovered date ranges and pairwise ownership overlaps."""
    ordered = sorted(records, key=lambda record: (record.start, record.end, record.owner))
    gaps = []
    overlaps = []
    day = timedelta(days=1)

    if ordered:
        covered_until = ordered[0].end
        for record in ordered[1:]:
            if (record.start - covered_until).days > 1:
                gaps.append((covered_until + day, record.start - day))
            covered_until = max(covered_until, record.end)

    for first, second in combinations(ordered, 2):
        if second.start <= first.end:
            overlaps.append((first.owner, second.owner, second.start, min(first.end, second.end)))

    return gaps, overlaps


def run_assertions():
    def period(owner, start, end):
        return Ownership(owner, date.fromisoformat(start), date.fromisoformat(end))

    first = period("A", "2000-01-01", "2000-01-10")
    contiguous = period("B", "2000-01-11", "2000-01-20")
    missing = period("B", "2000-01-13", "2000-01-20")
    overlapping = period("B", "2000-01-10", "2000-01-20")
    assert audit([contiguous, first]) == ([], [])
    assert audit([first, missing]) == ([(date(2000, 1, 11), date(2000, 1, 12))], [])
    assert audit([first, overlapping]) == (
        [], [("A", "B", date(2000, 1, 10), date(2000, 1, 10))]
    )
    nested = period("C", "2000-01-03", "2000-01-04")
    assert audit([first, nested, contiguous])[0] == []
    assert audit([]) == ([], [])


def main():
    run_assertions()
    records = [
        Ownership("Eleanor Vale", date(1900, 1, 1), date(1920, 12, 31)),
        Ownership("Harbor Gallery", date(1921, 1, 1), date(1940, 6, 30)),
        Ownership("North Collection", date(1941, 1, 1), date(1960, 12, 31)),
        Ownership("City Museum", date(1960, 7, 1), date(2020, 12, 31)),
    ]
    gaps, overlaps = audit(records)

    print("Ownership timeline — fictional bronze vessel (inclusive dates)")
    for record in sorted(records, key=lambda record: (record.start, record.end, record.owner)):
        print(f"  {record.start} to {record.end}  {record.owner}")

    print("\nFindings")
    for start, end in gaps:
        print(f"  GAP: {start} to {end}")
    for first, second, start, end in overlaps:
        print(f"  OVERLAP: {start} to {end} — {first} / {second}")
    if not gaps and not overlaps:
        print("  None")
    print(f"\nAudit summary: {len(records)} records; {len(gaps)} gaps; {len(overlaps)} overlaps.")
    print("Assertions: passed")


if __name__ == "__main__":
    main()
