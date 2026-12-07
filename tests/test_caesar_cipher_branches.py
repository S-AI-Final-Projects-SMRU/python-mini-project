"""Branch tests for caesar_cipher in utilities/Caesar-Cipher/Caesar-Cipher.py (R26-T008).

caesar_cipher(message, shift, mode) returns a new str. It has no external dependencies
(no input(), print(), files, clock, network, GUI or randomness) and keeps no state, and
strings are immutable, so a call cannot change anything the caller owns.

The contract is total: the source has no `raise` and no rejection branch for a str
message, an int shift and a str mode, so no exception is invented here. The absent-result
branch is the valid EMPTY result:
  * line 8   result = ""          starts the result
  * line 10  for char in message: is skipped when message is ""
  * line 19  return result        returns "" (no letter branch, lines 11-15, is reached)
Each test below names the branch it targets, and the trace tests prove, with sys.settrace,
that the input really executes those lines (and not the others).
"""

import importlib.util
import io
import os
import sys
import unittest
from unittest.mock import patch

SOURCE_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "utilities", "Caesar-Cipher", "Caesar-Cipher.py")
)

# Source line -> text that must appear on that line (the branch or precondition it establishes).
SOURCE_LINES = {
    3: "def caesar_cipher(message: str, shift: int, mode: str) -> str:",
    4: 'if mode.upper() in ["D", "DECRYPT"]:',
    5: "shift = -shift",
    7: "shift %= 26",
    8: 'result = ""',
    10: "for char in message:",
    11: "if char.isascii() and char.isalpha():",
    12: "start = ord('A') if char.isupper() else ord('a')",
    13: "shifted_pos = (ord(char) - start + shift) % 26",
    15: "result += new_char",
    17: "result += char",
    19: "return result",
}

# (message, shift, mode, expected) - worked out by hand
FIXTURES = [
    ("abc", 3, "E", "def"),
    ("abc", 0, "E", "abc"),  # zero shift
    ("abc", 26, "E", "abc"),  # full alphabet
    ("abc", 52, "E", "abc"),  # two full alphabets
    ("abc", -26, "E", "abc"),
    ("abc", 27, "E", "bcd"),
    ("abc", -1, "E", "zab"),
    ("abc", 3, "D", "xyz"),  # decrypt wraps below "a"
    ("def", 3, "D", "abc"),
    ("abc", 0, "D", "abc"),
    ("abc", 26, "D", "abc"),
    ("xyz", 3, "E", "abc"),  # encrypt wraps past "z"
    ("AbC", 3, "E", "DeF"),  # case is kept
    ("XYZ", 3, "E", "ABC"),
    ("Hello, World!", 5, "E", "Mjqqt, Btwqi!"),  # punctuation and spaces are kept
    ("Mjqqt, Btwqi!", 5, "D", "Hello, World!"),
    ("a1b2", 1, "E", "b1c2"),  # digits are kept
    ("é", 3, "E", "é"),  # non-ASCII letters are kept (line 11)
    ("abc", 3, "d", "xyz"),  # mode is case-insensitive (line 4)
    ("def", 3, "Decrypt", "abc"),
    ("abc", 3, "ENCRYPT", "def"),
    ("", 3, "E", ""),  # absent-result branch: empty message
    ("", 3, "D", ""),
    ("", 0, "E", ""),
    ("   ", 3, "E", "   "),  # whitespace only is not empty: kept unchanged (line 17)
    ("!?", 3, "E", "!?"),
]

LETTER_LINES = {12, 13, 15}  # reached only for a Latin letter


def load_module():
    """Load the hyphenated module by path; input() is mocked so importing can never prompt."""
    spec = importlib.util.spec_from_file_location("caesar_cipher_branches", SOURCE_PATH)
    module = importlib.util.module_from_spec(spec)
    with patch("builtins.input", side_effect=AssertionError("input() called at import")):
        spec.loader.exec_module(module)
    return module


def executed_lines(module, *args):
    """Call module.caesar_cipher(*args) under sys.settrace; return (result, lines executed inside it)."""
    target = module.caesar_cipher.__code__
    lines = set()

    def tracer(frame, event, _arg):
        if frame.f_code is not target:
            return None
        if event == "line":
            lines.add(frame.f_lineno)
        return tracer

    previous = sys.gettrace()
    sys.settrace(tracer)
    try:
        result = module.caesar_cipher(*args)
    finally:
        sys.settrace(previous)
    return result, lines


class TestSourcePreconditions(unittest.TestCase):
    def test_each_branch_is_on_the_named_source_line(self):
        with open(SOURCE_PATH, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
        for number, expected in SOURCE_LINES.items():
            with self.subTest(line=number):
                self.assertIn(expected, lines[number - 1])


class TestFixtures(unittest.TestCase):
    def test_expected_outputs(self):
        caesar_cipher = load_module().caesar_cipher
        for message, shift, mode, expected in FIXTURES:
            with self.subTest(message=message, shift=shift, mode=mode):
                self.assertEqual(caesar_cipher(message, shift, mode), expected)

    def test_abc_shifted_by_3(self):
        self.assertEqual(load_module().caesar_cipher("abc", 3, "E"), "def")

    def test_encrypt_then_decrypt_returns_the_original_for_any_shift(self):
        caesar_cipher = load_module().caesar_cipher
        for shift in range(-30, 31):
            with self.subTest(shift=shift):
                self.assertEqual(caesar_cipher(caesar_cipher("Hello, World!", shift, "E"), shift, "D"), "Hello, World!")

    def test_wrong_expected_value_would_fail(self):
        self.assertNotEqual(load_module().caesar_cipher("abc", 3, "E"), "efg")


class TestAbsentResultBranch(unittest.TestCase):
    """Empty message: the valid empty result, lines 8, 10 and 19 (no exception exists to test)."""

    def test_empty_message_returns_empty_string(self):
        module = load_module()
        for shift, mode in [(3, "E"), (3, "D"), (0, "E"), (-7, "D"), (26, "E")]:
            with self.subTest(shift=shift, mode=mode):
                self.assertEqual(module.caesar_cipher("", shift, mode), "")

    def test_empty_message_reaches_the_return_without_the_letter_branch(self):
        module = load_module()
        result, lines = executed_lines(module, "", 3, "E")
        self.assertEqual(result, "")
        self.assertTrue({4, 7, 8, 10, 19} <= lines)  # shift setup, result = "", for header, return
        self.assertTrue(lines.isdisjoint(LETTER_LINES | {5, 11, 17}))  # loop body never entered

    def test_empty_decrypt_also_reaches_line_5_but_not_the_loop_body(self):
        module = load_module()
        result, lines = executed_lines(module, "", 3, "D")
        self.assertEqual(result, "")
        self.assertTrue({4, 5, 7, 8, 10, 19} <= lines)
        self.assertTrue(lines.isdisjoint(LETTER_LINES | {11, 17}))

    def test_a_letter_reaches_the_letter_branch_and_not_the_else(self):
        module = load_module()
        result, lines = executed_lines(module, "a", 3, "E")
        self.assertEqual(result, "d")
        self.assertTrue({11, 12, 13, 15, 19} <= lines)
        self.assertNotIn(17, lines)

    def test_punctuation_reaches_the_else_branch_and_not_the_letter_branch(self):
        module = load_module()
        result, lines = executed_lines(module, "!", 3, "E")
        self.assertEqual(result, "!")
        self.assertTrue({11, 17, 19} <= lines)
        self.assertTrue(lines.isdisjoint(LETTER_LINES))

    def test_valid_call_still_succeeds_after_the_empty_case_and_state_is_unchanged(self):
        module = load_module()
        before = dict(vars(module))
        message = "abc"
        self.assertEqual(module.caesar_cipher("", 3, "E"), "")
        self.assertEqual(module.caesar_cipher(message, 3, "E"), "def")
        self.assertEqual(message, "abc")  # the caller's string is untouched
        self.assertEqual(dict(vars(module)), before)  # no module state was created or changed


class TestImport(unittest.TestCase):
    def test_import_does_not_prompt_print_or_run_main(self):
        out = io.StringIO()
        with patch("builtins.input", side_effect=AssertionError("input() called")), patch("sys.stdout", out):
            load_module()
        self.assertEqual(out.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
