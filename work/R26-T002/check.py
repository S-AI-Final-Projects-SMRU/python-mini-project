"""Focused check for R26-T002: boundary behaviour of add_matrices.

Run from anywhere:  python3 work/R26-T002/check.py
Exits non-zero if any expected value differs or any test fails (or none ran).
Writes inputs, expected vs actual, command, test count and tool versions to
work/R26-T002/results.txt.
"""

import importlib.util
import platform
import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MODULE = ROOT / "math" / "Matrix-Calculator" / "Matrix-Calculator.py"
TEST_FILE = "tests/test_matrix_calculator_add.py"

# (label, m1, m2, expected)
CASES = [
    ("rectangular 2x3", [[1, 2, 3], [4, 5, 6]], [[10, 20, 30], [40, 50, 60]], [[11, 22, 33], [44, 55, 66]]),
    ("1x1 boundary", [[5]], [[7]], [[12]]),
    ("zero-containing", [[0, 1], [2, 0]], [[0, 0], [0, 0]], [[0, 1], [2, 0]]),
]


def load_add_matrices():
    spec = importlib.util.spec_from_file_location("matrix_calculator_module", MODULE)
    module = importlib.util.module_from_spec(spec)
    with patch("builtins.input", side_effect=AssertionError("input() must not be called")):
        spec.loader.exec_module(module)
    return module.add_matrices


def pytest_version():
    try:
        import pytest
        return pytest.__version__
    except ImportError:
        return None


def main():
    lines = [f"python: {platform.python_version()}", f"platform: {platform.platform()}"]
    failed = False

    # 1. Explicit expected-vs-actual table
    add_matrices = load_add_matrices()
    lines.append("\n--- inputs / expected / actual ---")
    for label, m1, m2, expected in CASES:
        actual = add_matrices(m1, m2)
        ok = actual == expected
        failed |= not ok
        lines.append(f"[{'PASS' if ok else 'FAIL'}] {label}: add_matrices({m1}, {m2}) expected={expected} actual={actual}")
    try:
        add_matrices([], [])
        lines.append("[FAIL] empty matrix: expected an exception, got a result")
        failed = True
    except Exception as exc:
        lines.append(f"[PASS] empty matrix (unsupported): expected an exception, actual={type(exc).__name__}")

    # 2. Focused test file, using pytest when installed (project test runner), else unittest
    version = pytest_version()
    if version:
        cmd = [sys.executable, "-m", "pytest", TEST_FILE, "-v", "--tb=short", "-p", "no:cacheprovider"]
        lines.append(f"\npytest: {version}")
    else:
        cmd = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_matrix_calculator_add.py", "-v"]
        lines.append("\npytest: not installed, falling back to unittest")
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    output = proc.stdout + proc.stderr
    match = re.search(r"Ran (\d+) tests?", output) or re.search(r"(\d+) passed", output)
    count = int(match.group(1)) if match else 0
    lines.append(f"command: {' '.join(cmd[1:])}")
    lines.append(f"tests run: {count}   exit code: {proc.returncode}")
    lines.append("--- test output ---")
    lines.append(output.strip())
    if proc.returncode != 0 or count == 0:
        failed = True

    lines.append(f"\nRESULT: {'FAIL' if failed else 'PASS'}")
    report = "\n".join(lines)
    (HERE / "results.txt").write_text(report + "\n", encoding="utf-8")
    print(report)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
