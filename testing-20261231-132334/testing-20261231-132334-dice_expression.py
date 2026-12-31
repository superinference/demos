"""Parse and evaluate simple tabletop-dice expressions."""

import re


_EXPRESSION = re.compile(r"(?P<count>\d*)\s*d\s*(?P<sides>\d+)(?:\s*(?P<modifier>[+-])\s*(?P<amount>\d+))?", re.IGNORECASE)


def parse_expression(expression: str) -> tuple[int, int, int]:
    """Parse an expression like ``2d8+3`` into count, sides, and modifier."""
    if not isinstance(expression, str):
        raise ValueError("expression must be a string")

    match = _EXPRESSION.fullmatch(expression.strip())
    if match is None:
        raise ValueError(f"malformed dice expression: {expression!r}")

    count = int(match.group("count") or 1)
    sides = int(match.group("sides"))
    modifier = int(match.group("amount") or 0)
    if match.group("modifier") == "-":
        modifier = -modifier

    if count < 1 or sides < 1:
        raise ValueError("count and sides must be positive")
    return count, sides, modifier


def minimum(expression: str) -> int:
    """Return the smallest possible result for a dice expression."""
    count, _, modifier = parse_expression(expression)
    return count + modifier


def maximum(expression: str) -> int:
    """Return the largest possible result for a dice expression."""
    count, sides, modifier = parse_expression(expression)
    return count * sides + modifier


def expected_average(expression: str) -> float:
    """Return the expected result without rolling any dice."""
    count, sides, modifier = parse_expression(expression)
    return count * (sides + 1) / 2 + modifier
