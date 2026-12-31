"""Parse a human-written money amount into integer cents.

Pure standard library. No float arithmetic is used anywhere: the whole and
fractional parts are parsed as integers so there is no rounding drift.
"""

import re

__all__ = ["parse_amount"]

# Plain digits (e.g. "1234.56") OR comma-grouped digits (e.g. "1,234.56"),
# with an optional 1-2 digit fractional part. At most one dot, at most two
# decimal places, no sign (negatives are rejected before this matches).
_AMOUNT_RE = re.compile(r"^(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?$")


def parse_amount(text):
    """Return the amount in integer cents.

    Accepts strings such as "$1,234.56", "$0.05", "$7", "$0.00", "1234.56"
    and " $12 " (surrounding whitespace, an optional leading "$", and
    optional thousands commas). Raises ValueError for garbage, negatives,
    or more than two decimal places.
    """
    if not isinstance(text, str):
        raise ValueError("amount must be a string, got %r" % (type(text).__name__,))

    s = text.strip()
    if not s:
        raise ValueError("empty amount")

    # Negatives are not supported in any spelling: "-$5", "$-5", "-5".
    if "-" in s:
        raise ValueError("negative amounts are not supported: %r" % (text,))

    if s.startswith("$"):
        s = s[1:].strip()

    if not _AMOUNT_RE.match(s):
        raise ValueError("malformed amount: %r" % (text,))

    s = s.replace(",", "")

    if "." in s:
        whole_part, frac_part = s.split(".")
    else:
        whole_part, frac_part = s, ""

    # Pad the fractional part to exactly two digits, as integers only.
    frac_part = (frac_part + "00")[:2] if frac_part else "00"

    return int(whole_part) * 100 + int(frac_part)
