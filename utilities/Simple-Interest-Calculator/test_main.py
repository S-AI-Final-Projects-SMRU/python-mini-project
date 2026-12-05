import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from fractions import Fraction
from unittest.mock import patch

import main as sic
from main import simple_interest

# Independently calculated by hand: (principal, rate %, years, interest)
HAND_TABLE = [
    ("1000", "5", "2", "100"),
    ("1000", "5", "0", "0"),
    ("0", "5", "2", "0"),
    ("200", "0", "5", "0"),
    ("100", "10", "1", "10"),
    ("1", "1", "1", "0.01"),
    ("1000", "5", "0.5", "25"),
    ("2500", "4.5", "3", "337.5"),
    ("12345.67", "3.25", "4", "1604.9371"),
    ("1000000", "7.5", "10", "750000"),
]


def reference_fraction(principal, rate, years):
    """Second method: exact rational arithmetic, no Decimal involved."""
    return Fraction(principal) * Fraction(rate) * Fraction(years) / 100


def reference_year_by_year(principal, rate, whole_years):
    """Third method: add one year's interest at a time."""
    yearly = Fraction(principal) * Fraction(rate) / 100
    total = Fraction(0)
    for _ in range(whole_years):
        total += yearly
    return total


class TestContract(unittest.TestCase):
    def test_1000_at_5_percent_for_2_years_is_100(self):
        self.assertEqual(simple_interest(1000, 5, 2), Decimal("100"))

    def test_zero_years_is_zero(self):
        self.assertEqual(simple_interest(1000, 5, 0), Decimal("0"))

    def test_negative_principal_rejected(self):
        with self.assertRaises(ValueError):
            simple_interest(-1000, 5, 2)

    def test_result_is_decimal(self):
        self.assertIsInstance(simple_interest(1000, 5, 2), Decimal)

    def test_incorrect_result_would_fail(self):
        self.assertNotEqual(simple_interest(1000, 5, 2), Decimal("101"))


class TestAgainstIndependentReferences(unittest.TestCase):
    def test_hand_calculated_table(self):
        for principal, rate, years, expected in HAND_TABLE:
            with self.subTest(principal=principal, rate=rate, years=years):
                self.assertEqual(simple_interest(principal, rate, years), Decimal(expected))

    def test_matches_fraction_method(self):
        for principal, rate, years, _ in HAND_TABLE:
            with self.subTest(principal=principal, rate=rate, years=years):
                got = simple_interest(principal, rate, years)
                self.assertEqual(Fraction(got), reference_fraction(principal, rate, years))

    def test_matches_year_by_year_method(self):
        for principal, rate, years in [("1000", "5", 2), ("250", "3.5", 7), ("0", "9", 4), ("80", "12.5", 0)]:
            with self.subTest(principal=principal, rate=rate, years=years):
                got = simple_interest(principal, rate, years)
                self.assertEqual(Fraction(got), reference_year_by_year(principal, rate, years))

    def test_float_input_has_no_binary_artifacts(self):
        self.assertEqual(simple_interest(0.1, 0.2, 3), Decimal("0.0006"))

    def test_input_types_agree(self):
        expected = Decimal("100")
        for args in [(1000, 5, 2), ("1000", "5", "2"), (1000.0, 5.0, 2.0), (Decimal(1000), Decimal(5), Decimal(2))]:
            with self.subTest(args=args):
                self.assertEqual(simple_interest(*args), expected)


class TestInvalidInput(unittest.TestCase):
    def test_small_negative_principal_rejected(self):
        with self.assertRaises(ValueError):
            simple_interest("-0.01", 5, 2)

    def test_zero_principal_allowed(self):
        self.assertEqual(simple_interest(0, 5, 2), Decimal("0"))

    def test_non_numeric_rejected(self):
        for bad in ["abc", "", "1,000", None, True, [1000]]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    simple_interest(bad, 5, 2)

    def test_non_finite_rejected(self):
        for bad in ["NaN", "Infinity", "-Infinity", float("inf"), float("nan")]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    simple_interest(1000, bad, 2)


class TestImportAndCli(unittest.TestCase):
    def test_import_has_no_side_effects(self):
        import importlib

        out, err = io.StringIO(), io.StringIO()
        with patch("builtins.input", side_effect=AssertionError("input() called")), patch(
            "builtins.open", side_effect=AssertionError("open() called")
        ), redirect_stdout(out), redirect_stderr(err):
            importlib.reload(sic)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(err.getvalue(), "")

    def test_cli_arguments(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = sic.main(["1000", "5", "2"])
        self.assertEqual(code, 0)
        self.assertIn("Interest = 100.00", out.getvalue())

    def test_cli_prompts(self):
        out = io.StringIO()
        with patch("builtins.input", side_effect=["1000", "5", "0"]), redirect_stdout(out):
            code = sic.main([])
        self.assertEqual(code, 0)
        self.assertIn("Interest = 0.00", out.getvalue())

    def test_cli_negative_principal_exits_1(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = sic.main(["-1000", "5", "2"])
        self.assertEqual(code, 1)
        self.assertIn("principal must not be negative", err.getvalue())

    def test_cli_wrong_argument_count(self):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(sic.main(["1000", "5"]), 2)


if __name__ == "__main__":
    unittest.main()
