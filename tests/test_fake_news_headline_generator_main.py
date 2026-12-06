"""Deterministic tests for main() in utilities/Fake-News-Headline-Generator/Fake-News-Headline-Generator.py (R26-T005).

Dependency inventory for main(), with the source line that establishes each one:
  * stdin   - input() at lines 206 (mode), 211 (custom subject), 212 (custom target), 250 (yes/no)
  * stdout  - print() at lines 204, 248, 258, 260
  * random  - random.choice() at lines 220 (subject), 222 (action), 231 (target), 233 and 240 (template)
  * module data - `modes` and `templates`, only read; main() works on copies made at lines 215 and 226
  * not used: network, files, clock, GUI. main() takes no arguments and returns None.

Both fixtures below are literal: the inputs, the scripted random picks and the expected
output text were worked out by hand from the `templates` list and the `modes` data.
input() and random.choice() are mocked, so no test waits for a keyboard or depends on chance.
"""

import copy
import importlib.util
import io
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

SOURCE_PATH = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "..",
        "utilities",
        "Fake-News-Headline-Generator",
        "Fake-News-Headline-Generator.py",
    )
)

# Source line -> text that must appear on that line (the precondition it establishes).
SOURCE_LINES = {
    201: "def main():",
    206: 'mode = input("SELECT MODE: ").strip().lower()',
    208: "if mode not in modes:",
    209: 'mode = "general"',
    211: 'custom_subject = input("ENTER CUSTOM SUBJECT (OPTIONAL): ").strip()',
    212: 'custom_target = input("ENTER CUSTOM TARGET (OPTIONAL): ").strip()',
    215: 'subjects = current_mode["subjects"][:]',
    217: "subjects.append(custom_subject)",
    220: "subject = random.choice(subjects)",
    222: 'action = random.choice(list(current_mode["actions"].keys()))',
    226: 'targets = action_data["items"][:]',
    229: "targets.append(custom_target)",
    231: "target = random.choice(targets)",
    233: "headline = random.choice(templates).format(",
    239: "while headline == last_headline:",
    250: "user_input = input(",
    254: 'if user_input == "no":',
    257: 'if user_input not in ["yes", "no"]:',
    258: 'print("INVALID INPUT. GENERATING ANOTHER HEADLINE...")',
    260: 'print("\\nTHANKS FOR USING THE FAKE NEWS GENERATOR. HAVE A FUN DAY!")',
}

TEMPLATES = [
    "BREAKING NEWS: {subject} {action} {target}!",
    "SHOCKING: {subject} suddenly {action} {target}!",
    "EXCLUSIVE: {subject} reportedly {action} {target}!",
    "VIRAL: {subject} spotted {action} {target}!",
    "JUST IN: {subject} officially {action} {target}!",
]

GENERAL_SUBJECTS = [
    "Shahrukh Khan",
    "Virat Kohli",
    "Nirmala Sitharaman",
    "A Mumbai Cat",
    "A Group Of Monkeys",
    "Prime Minister Modi",
    "An Auto Rickshaw Driver from Delhi",
]
GENERAL_ACTIONS = ["launches", "cancels", "dances with", "eats", "declares war on", "orders", "celebrates"]
GENERAL_LAUNCHES = ["a giant samosa", "a chai startup", "a dance reality show"]

SPORTS_SUBJECTS = ["Virat Kohli", "Rohit Sharma", "A Furious Cricket Fan"]
SPORTS_ACTIONS = ["celebrates", "orders", "declares war on"]
SPORTS_ORDERS = ["200 cricket bats", "50 protein shakes"]
SPORTS_CELEBRATES = ["inside Wankhede Stadium", "during IPL Match"]

SETUP_PROMPTS = ["SELECT MODE: ", "ENTER CUSTOM SUBJECT (OPTIONAL): ", "ENTER CUSTOM TARGET (OPTIONAL): "]
AGAIN_PROMPT = "\nDO YOU WANT ANOTHER HEADLINE? (YES/NO): "
HEADER = "AVAILABLE MODES: GENERAL | SPORTS | POLITICAL | CHAOTIC\n"
FOOTER = "\nTHANKS FOR USING THE FAKE NEWS GENERATOR. HAVE A FUN DAY!\n"

# Smallest valid input: default mode, no custom words, stop after the first headline.
SMALLEST = {
    "inputs": ["general", "", "", "no"],
    "picks": ["Shahrukh Khan", "launches", "a giant samosa", TEMPLATES[0]],
    "expected_stdout": HEADER + "\nBREAKING NEWS: Shahrukh Khan launches a giant samosa!\n" + FOOTER,
    "expected_prompts": SETUP_PROMPTS + [AGAIN_PROMPT],
    "expected_pools": [GENERAL_SUBJECTS, GENERAL_ACTIONS, GENERAL_LAUNCHES, TEMPLATES],
}

# Ordinary input: padded mode name, custom subject and target, one repeat-headline retry,
# one invalid answer ("maybe"), then "no".
ORDINARY = {
    "inputs": ["  Sports ", "Test Hero", "a tiny trophy", "yes", "maybe", "no"],
    "picks": [
        "Test Hero", "orders", "a tiny trophy", TEMPLATES[1],
        "Test Hero", "orders", "a tiny trophy", TEMPLATES[1], TEMPLATES[2],  # 2nd template repeats: line 239 loop
        "Rohit Sharma", "celebrates", "during IPL Match", TEMPLATES[3],
    ],
    "expected_stdout": (
        HEADER
        + "\nSHOCKING: Test Hero suddenly orders a tiny trophy!\n"
        + "\nEXCLUSIVE: Test Hero reportedly orders a tiny trophy!\n"
        + "INVALID INPUT. GENERATING ANOTHER HEADLINE...\n"
        + "\nVIRAL: Rohit Sharma spotted celebrates during IPL Match!\n"
        + FOOTER
    ),
    "expected_prompts": SETUP_PROMPTS + [AGAIN_PROMPT] * 3,
    "expected_pools": [
        SPORTS_SUBJECTS + ["Test Hero"], SPORTS_ACTIONS, SPORTS_ORDERS + ["a tiny trophy"], TEMPLATES,
        SPORTS_SUBJECTS + ["Test Hero"], SPORTS_ACTIONS, SPORTS_ORDERS + ["a tiny trophy"], TEMPLATES, TEMPLATES,
        SPORTS_SUBJECTS + ["Test Hero"], SPORTS_ACTIONS, SPORTS_CELEBRATES + ["a tiny trophy"], TEMPLATES,
    ],
}


def load_module():
    """Load the hyphenated module by path; input() is mocked so importing can never prompt."""
    spec = importlib.util.spec_from_file_location("fake_news_headline_generator", SOURCE_PATH)
    module = importlib.util.module_from_spec(spec)
    with patch("builtins.input", side_effect=AssertionError("input() called at import")):
        spec.loader.exec_module(module)
    return module


def run_main(module, inputs, picks):
    """Run module.main() with scripted input() answers and scripted random.choice() picks.

    Returns (stdout, prompts, pools, pool_objects, result). Every pick is checked to be
    a member of the pool it was chosen from, so a wrong script fails loudly.
    """
    remaining_picks = iter(picks)
    pools, pool_objects = [], []

    def fake_choice(seq):
        pools.append(list(seq))
        pool_objects.append(seq)
        try:
            pick = next(remaining_picks)
        except StopIteration:
            raise AssertionError("unexpected extra random.choice() call") from None
        if pick not in seq:
            raise AssertionError(f"scripted pick {pick!r} is not in the pool {list(seq)!r}")
        return pick

    out = io.StringIO()
    with patch("builtins.input", side_effect=list(inputs)) as fake_input, patch.object(
        module.random, "choice", fake_choice
    ), redirect_stdout(out):
        result = module.main()
    prompts = [call.args[0] for call in fake_input.call_args_list]
    leftover = list(remaining_picks)
    if leftover:
        raise AssertionError(f"scripted picks not used: {leftover!r}")
    return out.getvalue(), prompts, pools, pool_objects, result


class TestSourcePreconditions(unittest.TestCase):
    def test_each_precondition_is_on_the_named_source_line(self):
        with open(SOURCE_PATH, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
        for number, expected in SOURCE_LINES.items():
            with self.subTest(line=number):
                self.assertIn(expected, lines[number - 1])


class TestSmallestValidInput(unittest.TestCase):
    def test_exact_output_prompts_and_pools(self):
        module = load_module()
        stdout, prompts, pools, _, result = run_main(module, SMALLEST["inputs"], SMALLEST["picks"])
        self.assertEqual(stdout, SMALLEST["expected_stdout"])
        self.assertEqual(prompts, SMALLEST["expected_prompts"])
        self.assertEqual(pools, SMALLEST["expected_pools"])
        self.assertIsNone(result)

    def test_unknown_mode_falls_back_to_general(self):
        module = load_module()
        stdout, _, pools, _, _ = run_main(module, ["no-such-mode", "", "", "no"], SMALLEST["picks"])
        self.assertEqual(stdout, SMALLEST["expected_stdout"])
        self.assertEqual(pools, SMALLEST["expected_pools"])

    def test_wrong_expected_value_would_fail(self):
        module = load_module()
        stdout, *_ = run_main(module, SMALLEST["inputs"], SMALLEST["picks"])
        self.assertNotEqual(stdout, HEADER + "\nBREAKING NEWS: Shahrukh Khan launches a chai startup!\n" + FOOTER)


class TestOrdinaryInput(unittest.TestCase):
    def test_exact_output_prompts_and_pools(self):
        module = load_module()
        stdout, prompts, pools, _, result = run_main(module, ORDINARY["inputs"], ORDINARY["picks"])
        self.assertEqual(stdout, ORDINARY["expected_stdout"])
        self.assertEqual(prompts, ORDINARY["expected_prompts"])
        self.assertEqual(pools, ORDINARY["expected_pools"])
        self.assertIsNone(result)

    def test_repeated_headline_is_regenerated(self):
        module = load_module()
        stdout, *_ = run_main(module, ORDINARY["inputs"], ORDINARY["picks"])
        self.assertEqual(stdout.count("SHOCKING: Test Hero suddenly orders a tiny trophy!"), 1)
        self.assertIn("EXCLUSIVE: Test Hero reportedly orders a tiny trophy!", stdout)


class TestRepeatabilityAndInputIsolation(unittest.TestCase):
    def test_same_fixture_twice_in_fresh_state_is_identical(self):
        first = run_main(load_module(), SMALLEST["inputs"], SMALLEST["picks"])
        second = run_main(load_module(), SMALLEST["inputs"], SMALLEST["picks"])
        self.assertEqual(first[:3], second[:3])

    def test_earlier_runs_cannot_change_a_later_result(self):
        module = load_module()  # one module object shared by all three runs
        data_before = copy.deepcopy((module.modes, module.templates))

        first = run_main(module, SMALLEST["inputs"], SMALLEST["picks"])
        run_main(module, ORDINARY["inputs"], ORDINARY["picks"])
        third = run_main(module, SMALLEST["inputs"], SMALLEST["picks"])

        self.assertEqual(first[0], SMALLEST["expected_stdout"])
        self.assertEqual(third[0], SMALLEST["expected_stdout"])
        self.assertEqual(first[:3], third[:3])
        self.assertEqual((module.modes, module.templates), data_before)

    def test_custom_words_are_not_added_to_module_data(self):
        module = load_module()
        run_main(module, ORDINARY["inputs"], ORDINARY["picks"])
        self.assertNotIn("Test Hero", module.modes["sports"]["subjects"])
        self.assertNotIn("a tiny trophy", module.modes["sports"]["actions"]["orders"]["items"])
        self.assertEqual(module.modes["sports"]["subjects"], SPORTS_SUBJECTS)

    def test_subject_and_target_pools_are_copies(self):
        module = load_module()
        _, _, _, pool_objects, _ = run_main(module, ORDINARY["inputs"], ORDINARY["picks"])
        module_lists = [mode["subjects"] for mode in module.modes.values()]
        for mode in module.modes.values():
            module_lists += [action["items"] for action in mode["actions"].values()]
        subject_pool, target_pool = pool_objects[0], pool_objects[2]
        for pool in (subject_pool, target_pool):
            self.assertFalse(any(pool is original for original in module_lists))

    def test_import_has_no_side_effects(self):
        out = io.StringIO()
        spec = importlib.util.spec_from_file_location("fake_news_import_check", SOURCE_PATH)
        module = importlib.util.module_from_spec(spec)
        with patch("builtins.input", side_effect=AssertionError("input() called")), patch(
            "builtins.open", side_effect=AssertionError("open() called")
        ), redirect_stdout(out):
            spec.loader.exec_module(module)
        self.assertEqual(out.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
