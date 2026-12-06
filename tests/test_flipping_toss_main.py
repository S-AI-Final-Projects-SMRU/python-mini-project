"""Behavior-locking tests for main() in games/Flipping-Toss/Flipping-Toss.py (R26-T006).

main() takes no arguments and returns None. Its observable dependencies, with the
source line that establishes each one (line numbers are for the file as it is after the refactor):
  * input()           - the "toss a coin?" prompt and the "predict H/T" prompt
  * random.randint()  - called as randint(1, 2) for each toss
  * time.sleep()      - called as sleep(2) for each toss
  * print()           - all output
  * module globals    - main() declares accuracy, choice, correct_predictions, heads_count, num,
                        prediction, result, tails_count and total_tosses global, so they are
                        left on the module after it runs (this is existing behavior and is locked here)
  * not used: network, files, GUI

input(), random.randint() and time.sleep() are mocked, so no test waits, prompts or depends on chance.
The inputs and expected output below are literal and were worked out by hand before the refactor.
"""

import importlib.util
import io
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

SOURCE_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "games", "Flipping-Toss", "Flipping-Toss.py")
)

# Source line -> text that must appear on that line (the precondition it establishes),
# for the file as it is after the refactor.
SOURCE_LINES = {
    4: "def prediction_accuracy(correct, total):",
    9: "return (correct / total) * 100",
    12: "def main():",
    13: "global accuracy, choice, correct_predictions, heads_count, num, prediction, result, tails_count, total_tosses",
    23: 'choice = input("Toss a coin? (y/n): ").lower().strip()',
    26: "num = random.randint(1, 2)",
    30: 'prediction = input("Predict the result (H/T): ").lower().strip()',
    32: 'if prediction in ["h", "t"]:',
    37: "time.sleep(2)",
    41: "if num == 1:",
    51: "if prediction == result:",
    57: 'elif choice == "n":',
    68: "if total_tosses > 0:",
    69: "accuracy = prediction_accuracy(correct_predictions, total_tosses)",
}

# The same preconditions in the file before the refactor (the pinned source).
ORIGINAL_SOURCE_LINES = {
    4: "def main():",
    5: "global accuracy, choice, correct_predictions, heads_count, num, prediction, result, tails_count, total_tosses",
    15: 'choice = input("Toss a coin? (y/n): ").lower().strip()',
    18: "num = random.randint(1, 2)",
    22: 'prediction = input("Predict the result (H/T): ").lower().strip()',
    24: 'if prediction in ["h", "t"]:',
    29: "time.sleep(2)",
    33: "if num == 1:",
    43: "if prediction == result:",
    49: 'elif choice == "n":',
    60: "if total_tosses > 0:",
    61: "accuracy = (correct_predictions / total_tosses) * 100",
}

HEADER = "🪙 Coin Flip Game! 🪙\n\n"
GOODBYE = "👋 Thanks for playing! See you next time!\n\n"
TOSS_PROMPT = "Toss a coin? (y/n): "
PREDICT_PROMPT = "Predict the result (H/T): "

# Smallest valid input: answer "n" straight away.
SMALLEST = {
    "inputs": ["n"],
    "randint_returns": [],
    "expected_stdout": (
        HEADER
        + GOODBYE
        + "📊 GAME SUMMARY 📊\n"
        + "🪙 Total Tosses: 0\n"
        + "👑 Heads Count: 0\n"
        + "🦅 Tails Count: 0\n"
        + "🎯 Correct Predictions: 0\n"
        + "\n✨ Thanks for playing!\n"
    ),
    "expected_prompts": [TOSS_PROMPT],
    "expected_sleeps": [],
    "expected_globals": {
        "total_tosses": 0,
        "heads_count": 0,
        "tails_count": 0,
        "correct_predictions": 0,
        "choice": "n",
    },
    "unset_globals": ["accuracy", "num", "prediction", "result"],
}

# Ordinary input: an invalid answer, padded and upper-case answers, an invalid prediction and
# three tosses (heads / predicted H, tails / predicted H, tails / predicted T).
ORDINARY = {
    "inputs": ["maybe", " Y ", "x", " H ", "y", "h", "Y", " T", "N "],
    "randint_returns": [1, 2, 2],
    "expected_stdout": (
        HEADER
        + "❌ Invalid input!! Please enter 'y' or 'n'.\n\n"
        + "❌ Invalid prediction!! Please enter 'H' or 'T'.\n\n"
        + "🪙 Flipping...\n👑 Heads!!\n🎉 Correct Prediction!\n\n"
        + "🪙 Flipping...\n🦅 Tails!!\n❌ Wrong Prediction!\n\n"
        + "🪙 Flipping...\n🦅 Tails!!\n🎉 Correct Prediction!\n\n"
        + GOODBYE
        + "📊 GAME SUMMARY 📊\n"
        + "🪙 Total Tosses: 3\n"
        + "👑 Heads Count: 1\n"
        + "🦅 Tails Count: 2\n"
        + "🎯 Correct Predictions: 2\n"
        + "📈 Prediction Accuracy: 66.67%\n"
        + "\n✨ Thanks for playing!\n"
    ),
    "expected_prompts": [
        TOSS_PROMPT, TOSS_PROMPT, PREDICT_PROMPT, PREDICT_PROMPT,
        TOSS_PROMPT, PREDICT_PROMPT, TOSS_PROMPT, PREDICT_PROMPT, TOSS_PROMPT,
    ],
    "expected_sleeps": [2, 2, 2],
    "expected_globals": {
        "total_tosses": 3,
        "heads_count": 1,
        "tails_count": 2,
        "correct_predictions": 2,
        "choice": "n",
        "num": 2,
        "prediction": "t",
        "result": "t",
        "accuracy": 66.66666666666666,
    },
    "unset_globals": [],
}


def load_module(path=SOURCE_PATH, name="flipping_toss_module"):
    """Load a hyphenated module by path; input() is mocked so importing can never prompt."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    with patch("builtins.input", side_effect=AssertionError("input() called at import")):
        spec.loader.exec_module(module)
    return module


def run_main(module, inputs, randint_returns):
    """Run module.main() with scripted input(), random.randint() and time.sleep().

    Returns (stdout, prompts, sleeps, result). Unused scripted values fail the run.
    """
    remaining = iter(randint_returns)
    sleeps = []

    def fake_randint(low, high):
        if (low, high) != (1, 2):
            raise AssertionError(f"randint called with {(low, high)}, expected (1, 2)")
        try:
            return next(remaining)
        except StopIteration:
            raise AssertionError("unexpected extra random.randint() call") from None

    out = io.StringIO()
    with patch("builtins.input", side_effect=list(inputs)) as fake_input, patch.object(
        module.random, "randint", fake_randint
    ), patch.object(module.time, "sleep", side_effect=sleeps.append), redirect_stdout(out):
        result = module.main()
    leftover = list(remaining)
    if leftover:
        raise AssertionError(f"scripted randint values not used: {leftover!r}")
    prompts = [call.args[0] for call in fake_input.call_args_list]
    return out.getvalue(), prompts, sleeps, result


class TestSourcePreconditions(unittest.TestCase):
    def test_each_precondition_is_on_the_named_source_line(self):
        with open(SOURCE_PATH, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
        for number, expected in SOURCE_LINES.items():
            with self.subTest(line=number):
                self.assertIn(expected, lines[number - 1])


class TestMainFixtures(unittest.TestCase):
    def check_fixture(self, fixture):
        module = load_module()
        stdout, prompts, sleeps, result = run_main(module, fixture["inputs"], fixture["randint_returns"])
        self.assertEqual(stdout, fixture["expected_stdout"])
        self.assertEqual(prompts, fixture["expected_prompts"])
        self.assertEqual(sleeps, fixture["expected_sleeps"])
        self.assertIsNone(result)
        for name, value in fixture["expected_globals"].items():
            with self.subTest(global_name=name):
                self.assertEqual(getattr(module, name), value)
        for name in fixture["unset_globals"]:
            with self.subTest(unset_global=name):
                self.assertFalse(hasattr(module, name))

    def test_smallest_valid_input(self):
        self.check_fixture(SMALLEST)

    def test_ordinary_input(self):
        self.check_fixture(ORDINARY)

    def test_accuracy_line_only_after_a_toss(self):
        module = load_module()
        stdout, *_ = run_main(module, SMALLEST["inputs"], [])
        self.assertNotIn("Prediction Accuracy", stdout)

    def test_wrong_expected_value_would_fail(self):
        module = load_module()
        stdout, *_ = run_main(module, ORDINARY["inputs"], ORDINARY["randint_returns"])
        self.assertNotEqual(stdout, ORDINARY["expected_stdout"].replace("66.67%", "66.66%"))

    def test_import_has_no_side_effects(self):
        out = io.StringIO()
        with patch("builtins.input", side_effect=AssertionError("input() called")), patch(
            "time.sleep", side_effect=AssertionError("sleep() called")
        ), redirect_stdout(out):
            load_module(name="flipping_toss_import_check")
        self.assertEqual(out.getvalue(), "")


class TestRepeatability(unittest.TestCase):
    def test_same_fixture_twice_in_fresh_state_is_identical(self):
        first = run_main(load_module(), ORDINARY["inputs"], ORDINARY["randint_returns"])
        second = run_main(load_module(), ORDINARY["inputs"], ORDINARY["randint_returns"])
        self.assertEqual(first, second)

    def test_earlier_run_cannot_change_a_later_result(self):
        module = load_module()
        first = run_main(module, SMALLEST["inputs"], [])
        run_main(module, ORDINARY["inputs"], ORDINARY["randint_returns"])
        third = run_main(module, SMALLEST["inputs"], [])
        self.assertEqual(first, third)
        self.assertEqual(third[0], SMALLEST["expected_stdout"])


class TestPredictionAccuracy(unittest.TestCase):
    """The one refactor: the accuracy percentage calculation now has a name."""

    def test_hand_calculated_values(self):
        module = load_module()
        # (correct, total, expected) - worked out by hand, same formula order as before: (correct / total) * 100
        for correct, total, expected in [(0, 1, 0.0), (1, 1, 100.0), (1, 2, 50.0), (3, 4, 75.0), (2, 3, 66.66666666666666)]:
            with self.subTest(correct=correct, total=total):
                self.assertEqual(module.prediction_accuracy(correct, total), expected)

    def test_zero_total_raises_like_the_original_expression(self):
        with self.assertRaises(ZeroDivisionError):
            load_module().prediction_accuracy(0, 0)

    def test_main_uses_the_helper_for_the_accuracy_line(self):
        module = load_module()
        with patch.object(module, "prediction_accuracy", return_value=12.5) as fake_helper:
            stdout, *_ = run_main(module, ORDINARY["inputs"], ORDINARY["randint_returns"])
        fake_helper.assert_called_once_with(2, 3)
        self.assertIn("📈 Prediction Accuracy: 12.50%\n", stdout)

    def test_main_does_not_call_the_helper_without_tosses(self):
        module = load_module()
        with patch.object(module, "prediction_accuracy") as fake_helper:
            run_main(module, SMALLEST["inputs"], [])
        fake_helper.assert_not_called()


if __name__ == "__main__":
    unittest.main()
