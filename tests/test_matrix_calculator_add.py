"""Boundary tests for add_matrices in math/Matrix-Calculator/Matrix-Calculator.py (R26-T002)."""

import copy
import importlib.util
import os
import unittest
from unittest.mock import patch

MODULE_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "math", "Matrix-Calculator", "Matrix-Calculator.py")
)


def load_module():
    """Load the hyphenated module by path; external input is mocked so nothing can prompt."""
    spec = importlib.util.spec_from_file_location("matrix_calculator_module", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    with patch("builtins.input", side_effect=AssertionError("input() must not be called")):
        spec.loader.exec_module(module)
    return module


add_matrices = load_module().add_matrices


class TestAddMatricesValidInterior(unittest.TestCase):
    """Supported inputs well inside the contract."""

    def test_small_rectangular_2x3(self):
        self.assertEqual(
            add_matrices([[1, 2, 3], [4, 5, 6]], [[10, 20, 30], [40, 50, 60]]),
            [[11, 22, 33], [44, 55, 66]],
        )

    def test_small_rectangular_3x2(self):
        self.assertEqual(
            add_matrices([[1, 2], [3, 4], [5, 6]], [[6, 5], [4, 3], [2, 1]]),
            [[7, 7], [7, 7], [7, 7]],
        )

    def test_floats_exact_in_binary(self):
        self.assertEqual(add_matrices([[0.5, 0.25]], [[0.5, 0.75]]), [[1.0, 1.0]])


class TestAddMatricesValidBoundary(unittest.TestCase):
    """Smallest supported sizes and zero values (the supported side of the boundary)."""

    def test_one_by_one(self):
        self.assertEqual(add_matrices([[5]], [[7]]), [[12]])

    def test_single_row(self):
        self.assertEqual(add_matrices([[1, 2, 3]], [[4, 5, 6]]), [[5, 7, 9]])

    def test_single_column(self):
        self.assertEqual(add_matrices([[1], [2]], [[3], [4]]), [[4], [6]])

    def test_zero_containing_matrix(self):
        self.assertEqual(add_matrices([[0, 1], [2, 0]], [[0, 0], [0, 0]]), [[0, 1], [2, 0]])

    def test_all_zero_matrices(self):
        self.assertEqual(add_matrices([[0, 0], [0, 0]], [[0, 0], [0, 0]]), [[0, 0], [0, 0]])

    def test_opposites_cancel_to_zero(self):
        self.assertEqual(add_matrices([[1, -1]], [[-1, 1]]), [[0, 0]])


class TestAddMatricesOutsideBoundary(unittest.TestCase):
    """Unsupported side of the lower size boundary (documented in the docstring)."""

    def test_empty_matrix_is_not_supported(self):
        # The docstring does not name an exception, so only "it fails" is asserted.
        with self.assertRaises(Exception):
            add_matrices([], [])


class TestAddMatricesPurity(unittest.TestCase):
    """Result and mutation behaviour recorded from the source."""

    def test_inputs_not_mutated_and_result_is_new(self):
        m1 = [[1, 2], [3, 4]]
        m2 = [[5, 6], [7, 8]]
        m1_before, m2_before = copy.deepcopy(m1), copy.deepcopy(m2)

        result = add_matrices(m1, m2)

        self.assertEqual(result, [[6, 8], [10, 12]])
        self.assertEqual(m1, m1_before)
        self.assertEqual(m2, m2_before)
        self.assertIsNot(result, m1)
        self.assertIsNot(result[0], m1[0])

    def test_no_prompt_when_adding_or_importing(self):
        with patch("builtins.input", side_effect=AssertionError("input() must not be called")) as fake_input:
            load_module()
            add_matrices([[1]], [[1]])
        fake_input.assert_not_called()


if __name__ == "__main__":
    unittest.main()
