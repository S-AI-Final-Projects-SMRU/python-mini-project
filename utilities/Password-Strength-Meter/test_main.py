import io
import itertools
import random
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import main as psm
from main import DISCLAIMER, MIN_LENGTH, check_password, count_satisfied

CHECK_NAMES = ["length", "mixed_case", "digit", "symbol"]

# Hand-calculated: (password, length, mixed_case, digit, symbol, satisfied)
HAND_TABLE = [
    ("", False, False, False, False, 0),
    ("abc", False, False, False, False, 0),
    ("Abc", False, True, False, False, 1),
    ("abc123", False, False, True, False, 1),
    ("Abc123!", False, True, True, True, 3),
    ("Abcdefghi1!", False, True, True, True, 3),  # 11 characters: just below the length boundary
    ("Abcdefghij1!", True, True, True, True, 4),  # 12 characters: exactly on the boundary
    ("abcdefghijkl", True, False, False, False, 1),
    ("ABCDEFGHIJKL", True, False, False, False, 1),
    ("correct horse battery", True, False, False, False, 1),  # spaces are not symbols
]


class TestContract(unittest.TestCase):
    def test_short_input_fails_length(self):
        self.assertFalse(check_password("Abc1!")["length"])

    def test_empty_string_has_zero_satisfied_checks(self):
        checks = check_password("")
        self.assertEqual(count_satisfied(checks), 0)
        self.assertEqual(list(checks.values()), [False, False, False, False])

    def test_each_condition_reported_separately_in_fixed_order(self):
        self.assertEqual(list(check_password("x")), CHECK_NAMES)

    def test_disclaimer_states_not_a_calibrated_estimate(self):
        self.assertIn("not a calibrated security-strength estimate", DISCLAIMER)

    def test_incorrect_result_would_fail(self):
        self.assertNotEqual(count_satisfied(check_password("abc")), 4)

    def test_non_string_rejected(self):
        for bad in (None, 123, b"abc", ["a"]):
            with self.subTest(bad=bad):
                with self.assertRaises(TypeError):
                    check_password(bad)


class TestSmallValidInputs(unittest.TestCase):
    def test_hand_calculated_table(self):
        for password, length, mixed, digit, symbol, satisfied in HAND_TABLE:
            with self.subTest(password=password):
                checks = check_password(password)
                self.assertEqual(
                    checks,
                    {"length": length, "mixed_case": mixed, "digit": digit, "symbol": symbol},
                )
                self.assertEqual(count_satisfied(checks), satisfied)

    def test_table_has_at_least_five_inputs(self):
        self.assertGreaterEqual(len(HAND_TABLE), 5)

    def test_case_needs_both_letters(self):
        self.assertFalse(check_password("abc")["mixed_case"])
        self.assertFalse(check_password("ABC")["mixed_case"])
        self.assertTrue(check_password("aB")["mixed_case"])

    def test_digit_and_symbol_examples(self):
        self.assertTrue(check_password("7")["digit"])
        self.assertTrue(check_password("#")["symbol"])
        self.assertFalse(check_password(" ")["symbol"])
        self.assertFalse(check_password("é")["symbol"])


class TestInvariants(unittest.TestCase):
    ALPHABET = "aA1!"

    def small_strings(self):
        for n in range(5):
            for chars in itertools.product(self.ALPHABET, repeat=n):
                yield "".join(chars)

    def test_i1_count_equals_true_checks_and_is_bounded(self):
        for s in self.small_strings():
            checks = check_password(s)
            self.assertEqual(count_satisfied(checks), list(checks.values()).count(True))
            self.assertTrue(0 <= count_satisfied(checks) <= 4)

    def test_i2_empty_string_scores_zero(self):
        self.assertEqual(count_satisfied(check_password("")), 0)

    def test_i3_appending_never_loses_a_check(self):
        for s in self.small_strings():
            before = check_password(s)
            for extra in self.ALPHABET + " é":
                after = check_password(s + extra)
                for name in CHECK_NAMES:
                    self.assertTrue(after[name] or not before[name], (s, extra, name))
                self.assertGreaterEqual(count_satisfied(after), count_satisfied(before))

    def test_i3_appending_to_longer_random_strings(self):
        rng = random.Random(0)
        pool = "abcXYZ019!@ "
        for _ in range(300):
            s = "".join(rng.choice(pool) for _ in range(rng.randint(0, 16)))
            extra = rng.choice(pool)
            self.assertGreaterEqual(
                count_satisfied(check_password(s + extra)), count_satisfied(check_password(s))
            )

    def test_i4_order_does_not_matter(self):
        rng = random.Random(1)
        pool = "abcXYZ019!@ "
        for _ in range(300):
            chars = [rng.choice(pool) for _ in range(rng.randint(0, 16))]
            shuffled = chars[:]
            rng.shuffle(shuffled)
            self.assertEqual(check_password("".join(chars)), check_password("".join(shuffled)))

    def test_i5_length_check_is_exactly_len_at_least_12(self):
        for n in range(0, 25):
            self.assertEqual(check_password("a" * n)["length"], n >= MIN_LENGTH, n)


class TestImportAndCli(unittest.TestCase):
    def run_main(self, typed):
        out = io.StringIO()
        with patch.object(psm.getpass, "getpass", return_value=typed) as fake, redirect_stdout(out):
            code = psm.main()
        fake.assert_called_once()
        return code, out.getvalue()

    def test_import_has_no_side_effects(self):
        import importlib

        out = io.StringIO()
        with patch("builtins.input", side_effect=AssertionError("input() called")), patch(
            "getpass.getpass", side_effect=AssertionError("getpass() called")
        ), patch("builtins.open", side_effect=AssertionError("open() called")), redirect_stdout(out):
            importlib.reload(psm)
        self.assertEqual(out.getvalue(), "")

    def test_cli_reports_each_check_and_disclaimer(self):
        code, text = self.run_main("Abc123!")
        self.assertEqual(code, 0)
        self.assertIn("✅ Both lowercase and uppercase letters", text)
        self.assertIn("❌ At least 12 characters", text)
        self.assertIn("Satisfied checks: 3 of 4", text)
        self.assertIn(DISCLAIMER, text)

    def test_cli_empty_input_zero_checks(self):
        _, text = self.run_main("")
        self.assertIn("Satisfied checks: 0 of 4", text)

    def test_cli_never_prints_the_password(self):
        secret = "Sup3r-Secret-Value!"
        _, text = self.run_main(secret)
        self.assertNotIn(secret, text)


if __name__ == "__main__":
    unittest.main()
