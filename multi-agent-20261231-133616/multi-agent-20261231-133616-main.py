"""Round-trip check for parse_cents.parse_amount and format_cents.format_cents."""

from parse_cents import parse_amount
from format_cents import format_cents

# (input, expected canonical output). Inputs without decimals ("$7") are
# normalized to two decimal places on the way out, so compare against the
# canonical form rather than the raw input text.
SAMPLES = [
    ("$0.05", "$0.05"),
    ("$1,234.56", "$1,234.56"),
    ("$7", "$7.00"),
    ("$0.00", "$0.00"),
]


def main():
    rows = []
    for text, expected in SAMPLES:
        cents = parse_amount(text)
        formatted = format_cents(cents)
        ok = formatted == expected and parse_amount(formatted) == cents
        rows.append((text, cents, formatted, "PASS" if ok else "FAIL"))

    width = max(len(r[0]) for r in rows) + 2
    print("%-*s %8s %-*s %s" % (width, "INPUT", "CENTS", width, "ROUND-TRIP", "RESULT"))
    print("%s %s %s %s" % ("-" * width, "-" * 8, "-" * width, "-" * 6))
    for text, cents, formatted, result in rows:
        print("%-*s %8d %-*s %s" % (width, text, cents, width, formatted, result))

    passed = sum(1 for r in rows if r[3] == "PASS")
    total = len(rows)
    print("\nSummary: %d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
