"""Regenerates work/R26-T001/results.txt for R26-T001 (Matrix-Determinant).

Run from the repo root:  python3 work/R26-T001/check.py
Records tool versions, an input / expected / actual table and the full
unittest output. Exits non-zero if any row differs or any test fails.
"""
import platform
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PROJECT = ROOT / "utilities" / "Matrix-Determinant"
# (label, matrix, expected) - expected is a number, or ValueError for rejected input
CASES = [
    ("contract: 2x2", [[1, 2], [3, 4]], -2),
    ("contract: 1x1", [[5]], 5),
    ("contract: nonsquare 2x3", [[1, 2, 3], [4, 5, 6]], ValueError),
    ("extra: 3x3, non-zero determinant", [[2, 0, 1], [1, 3, 2], [1, 1, 2]], 6),
    ("extra: singular 2x2", [[1, 2], [2, 4]], 0),
    ("extra: needs a row swap", [[0, 1], [1, 0]], -1),
    ("extra: ragged rows", [[1, 2], [3]], ValueError),
    ("extra: empty matrix", [], ValueError),
]


def actual_result(matrix):
    sys.path.insert(0, str(PROJECT))
    from main import determinant

    try:
        return determinant(matrix)
    except Exception as exc:
        return type(exc)


def name(value):
    return value.__name__ if isinstance(value, type) else repr(value)


def main():
    failed = False
    out = [
        f"python3 --version: {sys.version.split()[0]} ({platform.python_implementation()})",
        f"platform: {platform.platform()}",
        "",
        "--- input / expected / actual ---",
        f"{'result':6} | {'case':34} | {'input':26} | {'expected':10} | actual",
    ]
    for label, matrix, expected in CASES:
        actual = actual_result(matrix)
        ok = actual == expected
        failed |= not ok
        out.append(f"{'PASS' if ok else 'FAIL':6} | {label:34} | {str(matrix):26} | {name(expected):10} | {name(actual)}")

    cmd = [sys.executable, "-m", "unittest", "discover", "-s", "utilities/Matrix-Determinant", "-p", "test_*.py", "-v"]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    failed |= proc.returncode != 0
    out += ["", "--- command ---", "python3 " + " ".join(cmd[1:]), "--- unittest output ---", (proc.stdout + proc.stderr).strip()]
    out += ["", f"RESULT: {'FAIL' if failed else 'PASS'}"]

    text = "\n".join(out)
    (HERE / "results.txt").write_text(text + "\n", encoding="utf-8")
    print(text)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
