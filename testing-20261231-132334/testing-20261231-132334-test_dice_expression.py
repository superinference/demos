import pytest

from dice_expression import expected_average, maximum, minimum, parse_expression


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        (" 2d8 + 3 ", (2, 8, 3)),
        ("d6", (1, 6, 0)),
        ("2d10", (2, 10, 0)),
        ("1D4 - 2", (1, 4, -2)),
    ],
)
def test_parse_expression_variants(expression, expected):
    assert parse_expression(expression) == expected


def test_statistics_are_deterministic():
    expression = "2d8+3"
    assert minimum(expression) == 5
    assert maximum(expression) == 19
    assert expected_average(expression) == 12.0


def test_zero_and_negative_modifiers():
    assert parse_expression("3d6+0") == (3, 6, 0)
    assert (minimum("3d6-4"), maximum("3d6-4"), expected_average("3d6-4")) == (
        -1,
        14,
        6.5,
    )


@pytest.mark.parametrize(
    "expression",
    ["", "2x8", "2d", "d", "2d8+", "2d8--1", "2d8+1foo", "2 d 8 foo"],
)
def test_malformed_expressions_raise(expression):
    with pytest.raises(ValueError):
        parse_expression(expression)


@pytest.mark.parametrize("expression", ["0d6", "2d0", "-1d6", "2d-6"])
def test_impossible_expressions_raise(expression):
    with pytest.raises(ValueError):
        parse_expression(expression)
