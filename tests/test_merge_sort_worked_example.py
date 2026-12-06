"""Executable-documentation tests for merge_sort in math/Merge-Sort/Merge-Sort.py (R26-T007).

merge_sort(arr, reverse=False) returns a NEW sorted list and never modifies `arr`
(slices and arr.copy() at the lines named below). The descending interface is the
`reverse` argument. merge_sort and merge have no external dependencies at call time:
no input(), print(), files, clock, network or GUI. (Importing the module reads
utils/validation.py once, at lines 13-16, and main() is not called.)

The worked example in the merge_sort docstring is executed here with doctest and its
displayed output is asserted. The intermediate states (every recursive call and every
merge) were worked out by hand and are compared with one traced execution.
"""

import doctest
import importlib.util
import io
import os
import unittest
from unittest.mock import patch

SOURCE_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "math", "Merge-Sort", "Merge-Sort.py")
)

# Source line -> text that must appear on that line (the precondition it establishes).
SOURCE_LINES = {
    21: "def merge_sort(arr: list[int], reverse: bool = False) -> list[int]:",
    68: "if len(arr) <= 1:",
    69: "return arr.copy()",
    72: "mid = len(arr) // 2",
    73: "left = merge_sort(arr[:mid], reverse)",
    74: "right = merge_sort(arr[mid:], reverse)",
    77: "return merge(left, right, reverse)",
    80: "def merge(left: list[int], right: list[int], reverse: bool = False) -> list[int]:",
    96: "if not reverse and left[i] <= right[j]:",
    99: "elif reverse and left[i] >= right[j]:",
    107: "result.extend(left[i:])",
    108: "result.extend(right[j:])",
}

# (input, reverse, expected) - worked out by hand
FIXTURES = [
    ([3, 1, 2], False, [1, 2, 3]),
    ([2, 2, 1], False, [1, 2, 2]),
    ([1, 2, 3], False, [1, 2, 3]),  # already ordered
    ([3, 2, 1], False, [1, 2, 3]),  # reversed
    ([], False, []),  # smallest supported collection
    ([42], False, [42]),  # one item
    ([3, 1, 2], True, [3, 2, 1]),  # descending interface
    ([2, 2, 1], True, [2, 2, 1]),
    ([1, 2, 3], True, [3, 2, 1]),
]

# Intermediate states by hand: (input, reverse, recursive-call inputs, merges as (left, right, result))
TRACES = [
    ([3, 1, 2], False,
     [[3, 1, 2], [3], [1, 2], [1], [2]],
     [([1], [2], [1, 2]), ([3], [1, 2], [1, 2, 3])]),
    ([2, 2, 1], False,
     [[2, 2, 1], [2], [2, 1], [2], [1]],
     [([2], [1], [1, 2]), ([2], [1, 2], [1, 2, 2])]),
    ([1, 2, 3], False,
     [[1, 2, 3], [1], [2, 3], [2], [3]],
     [([2], [3], [2, 3]), ([1], [2, 3], [1, 2, 3])]),
    ([3, 2, 1], False,
     [[3, 2, 1], [3], [2, 1], [2], [1]],
     [([2], [1], [1, 2]), ([3], [1, 2], [1, 2, 3])]),
    ([3, 1, 2], True,
     [[3, 1, 2], [3], [1, 2], [1], [2]],
     [([1], [2], [2, 1]), ([3], [2, 1], [3, 2, 1])]),
    ([], False, [[]], []),
    ([42], False, [[42]], []),
]

DOCTEST_EXAMPLES = 8  # examples in the merge_sort docstring


def load_module():
    """Load the hyphenated module by path; input() is mocked so importing can never prompt."""
    spec = importlib.util.spec_from_file_location("merge_sort_worked_example", SOURCE_PATH)
    module = importlib.util.module_from_spec(spec)
    with patch("builtins.input", side_effect=AssertionError("input() called at import")):
        spec.loader.exec_module(module)
    return module


def traced_run(module, arr, reverse):
    """Run merge_sort once and record every recursive call and every merge."""
    calls, merges = [], []
    real_merge_sort, real_merge = module.merge_sort, module.merge

    def spy_merge_sort(items, rev=False):
        calls.append(list(items))
        return real_merge_sort(items, rev)

    def spy_merge(left, right, rev=False):
        result = real_merge(left, right, rev)
        merges.append((list(left), list(right), list(result)))
        return result

    with patch.object(module, "merge_sort", spy_merge_sort), patch.object(module, "merge", spy_merge):
        result = spy_merge_sort(arr, reverse)
    return result, calls, merges


def run_docstring(module, docstring=None):
    """Execute the docstring examples; returns (attempted, failed, printed_report)."""
    globs = {"merge_sort": module.merge_sort, "merge": module.merge}
    test = doctest.DocTestParser().get_doctest(
        docstring if docstring is not None else module.merge_sort.__doc__, globs, "merge_sort", SOURCE_PATH, 0
    )
    report = io.StringIO()
    runner = doctest.DocTestRunner(verbose=False)
    runner.run(test, out=report.write)
    return runner.tries, runner.failures, report.getvalue()


class TestSourcePreconditions(unittest.TestCase):
    def test_each_precondition_is_on_the_named_source_line(self):
        with open(SOURCE_PATH, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
        for number, expected in SOURCE_LINES.items():
            with self.subTest(line=number):
                self.assertIn(expected, lines[number - 1])


class TestFixtures(unittest.TestCase):
    def test_expected_outputs(self):
        merge_sort = load_module().merge_sort
        for arr, reverse, expected in FIXTURES:
            with self.subTest(arr=arr, reverse=reverse):
                self.assertEqual(merge_sort(arr, reverse), expected)

    def test_input_is_not_modified_and_result_is_a_new_list(self):
        merge_sort = load_module().merge_sort
        for arr, reverse, _ in FIXTURES:
            with self.subTest(arr=arr, reverse=reverse):
                original = list(arr)
                result = merge_sort(arr, reverse)
                self.assertEqual(arr, original)
                self.assertIsNot(result, arr)

    def test_no_external_dependencies_at_call_time(self):
        merge_sort = load_module().merge_sort
        with patch("builtins.input", side_effect=AssertionError("input() called")), patch(
            "builtins.print", side_effect=AssertionError("print() called")
        ), patch("builtins.open", side_effect=AssertionError("open() called")):
            self.assertEqual(merge_sort([3, 1, 2]), [1, 2, 3])

    def test_wrong_expected_value_would_fail(self):
        self.assertNotEqual(load_module().merge_sort([3, 1, 2]), [1, 3, 2])


class TestIntermediateStates(unittest.TestCase):
    def test_traced_execution_matches_hand_calculation(self):
        module = load_module()
        for arr, reverse, expected_calls, expected_merges in TRACES:
            with self.subTest(arr=arr, reverse=reverse):
                result, calls, merges = traced_run(module, arr, reverse)
                self.assertEqual(calls, expected_calls)
                self.assertEqual(merges, expected_merges)
                self.assertEqual(result, expected_merges[-1][2] if expected_merges else arr)

    def test_decisive_merge_of_the_worked_example(self):
        module = load_module()
        self.assertEqual(module.merge([1], [2]), [1, 2])
        self.assertEqual(module.merge([3], [1, 2]), [1, 2, 3])


class TestExecutableDocumentation(unittest.TestCase):
    def test_docstring_examples_run_and_their_output_matches(self):
        tried, failed, report = run_docstring(load_module())
        self.assertEqual(report, "")
        self.assertEqual(failed, 0)
        self.assertEqual(tried, DOCTEST_EXAMPLES)

    def test_docstring_names_real_public_functions_and_the_decisive_step(self):
        doc = load_module().merge_sort.__doc__
        self.assertIn("merge_sort([3, 1, 2])", doc)
        self.assertIn("merge([3], [1, 2])", doc)
        self.assertIn("decisive", doc)

    def test_a_wrong_displayed_output_would_be_caught(self):
        module = load_module()
        tried, failed, report = run_docstring(module, ">>> merge_sort([3, 1, 2])\n[1, 3, 2]\n")
        self.assertEqual((tried, failed), (1, 1))
        self.assertIn("Expected", report)


class TestImport(unittest.TestCase):
    def test_import_does_not_prompt_print_or_run_main(self):
        out = io.StringIO()
        with patch("builtins.input", side_effect=AssertionError("input() called")), patch(
            "sys.stdout", out
        ):
            load_module()
        self.assertEqual(out.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
