"""Matrix-Determinant: square-matrix determinant with an explicit dimension check."""
import json
import sys
from fractions import Fraction


def validate_square(matrix):
    """Raise ValueError unless `matrix` is a non-empty square list of lists of numbers."""
    if not isinstance(matrix, (list, tuple)) or len(matrix) == 0:
        raise ValueError("matrix must be a non-empty list of rows")
    n = len(matrix)
    for i, row in enumerate(matrix):
        if not isinstance(row, (list, tuple)):
            raise ValueError(f"row {i} is not a list")
        if len(row) != n:
            raise ValueError(
                f"matrix must be square: expected {n} columns in row {i}, got {len(row)}"
            )
        for v in row:
            if isinstance(v, bool) or not isinstance(v, (int, float, Fraction)):
                raise ValueError(f"non-numeric entry: {v!r}")
    return n


def determinant(matrix):
    """Return the determinant of a square matrix (exact via Fractions).

    Returns an int when the result is integral and all inputs are ints,
    otherwise a float. Raises ValueError for nonsquare or invalid input.
    """
    n = validate_square(matrix)
    all_int = all(isinstance(v, int) for row in matrix for v in row)
    a = [[Fraction(v) for v in row] for row in matrix]
    det = Fraction(1)
    for col in range(n):
        pivot = next((r for r in range(col, n) if a[r][col] != 0), None)
        if pivot is None:
            return 0 if all_int else 0.0
        if pivot != col:
            a[col], a[pivot] = a[pivot], a[col]
            det = -det
        det *= a[col][col]
        for r in range(col + 1, n):
            f = a[r][col] / a[col][col]
            for c in range(col, n):
                a[r][c] -= f * a[col][c]
    if all_int and det.denominator == 1:
        return int(det)
    return float(det)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv

    print("🔢 Matrix Determinant 🔢")
    print("Find the determinant of a square matrix!\n")

    if len(argv) > 1:
        print('❌ Usage: python3 main.py "[[1,2],[3,4]]"', file=sys.stderr)
        return 2

    # Matrix comes from the command line, or from a prompt if none was given
    if argv:
        raw = argv[0]
    else:
        raw = input("➡️  Enter a matrix as JSON, e.g. [[1,2],[3,4]]: ")

    try:
        result = determinant(json.loads(raw))
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"❌ Error: {exc}", file=sys.stderr)
        return 1

    print(f"📊 Determinant = {result}")
    print("\n👋 Thanks for using Matrix Determinant! Goodbye!\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
