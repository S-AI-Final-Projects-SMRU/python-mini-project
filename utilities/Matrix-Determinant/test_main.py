import unittest

from main import determinant


class TestDeterminantContract(unittest.TestCase):
    def test_2x2(self):
        self.assertEqual(determinant([[1, 2], [3, 4]]), -2)

    def test_1x1(self):
        self.assertEqual(determinant([[5]]), 5)

    def test_3x3(self):
        # Non-zero determinant, checked by cofactor expansion: 2*(6-2) - 0*(2-2) + 1*(1-3) = 6
        self.assertEqual(determinant([[2, 0, 1], [1, 3, 2], [1, 1, 2]]), 6)

    def test_singular(self):
        self.assertEqual(determinant([[1, 2], [2, 4]]), 0)

    def test_row_swap_pivot(self):
        self.assertEqual(determinant([[0, 1], [1, 0]]), -1)

    def test_nonsquare_rejected(self):
        with self.assertRaises(ValueError):
            determinant([[1, 2, 3], [4, 5, 6]])

    def test_ragged_rejected(self):
        with self.assertRaises(ValueError):
            determinant([[1, 2], [3]])

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            determinant([])

    def test_incorrect_result_would_fail(self):
        self.assertNotEqual(determinant([[1, 2], [3, 4]]), 2)


if __name__ == "__main__":
    unittest.main()
