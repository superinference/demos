"""Money formatting helpers: integer cents -> "$1,234.56" style strings."""

__all__ = ["format_cents"]


def format_cents(cents):
    """Format an integer number of cents as a "$1,234.56" style string.

    Thousands separators, always exactly 2 decimal places. Negative values
    render with the sign before the dollar sign, e.g. -500 -> "-$5.00".

    Only integer arithmetic is used (divmod on the absolute value) so no
    binary-float rounding can drift on the cents digits.
    """
    if isinstance(cents, bool) or not isinstance(cents, int):
        raise TypeError("cents must be an int, got %r" % (type(cents).__name__,))

    sign = "-" if cents < 0 else ""
    dollars, remainder = divmod(abs(cents), 100)
    return "%s$%s.%02d" % (sign, "{:,}".format(dollars), remainder)
