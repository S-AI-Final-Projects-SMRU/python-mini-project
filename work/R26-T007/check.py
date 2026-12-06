"""Focused check for R26-T007: the worked example added to the merge_sort docstring in
math/Merge-Sort/Merge-Sort.py.

Run from anywhere:  python3 work/R26-T007/check.py
Checks: the source-line preconditions; the expected output of every fixture; the hand
calculated intermediate states against one traced execution; that the docstring example
runs and its displayed output matches; that, apart from the docstring, the code is
identical to the pre-change file in git (`main`); and the focused tests. Exits non-zero on
any failure or if no test runs. Writes everything to work/R26-T007/results.txt.
"""

import ast
import platform
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TEST_FILE = "tests/test_merge_sort_worked_example.py"
SOURCE_REL = "math/Merge-Sort/Merge-Sort.py"
BASELINE_REF = "main"

# The same preconditions in the file before the docstring was extended (the pinned source).
ORIGINAL_SOURCE_LINES = {
    21: "def merge_sort(arr: list[int], reverse: bool = False) -> list[int]:",
    32: "if len(arr) <= 1:",
    33: "return arr.copy()",
    36: "mid = len(arr) // 2",
    37: "left = merge_sort(arr[:mid], reverse)",
    38: "right = merge_sort(arr[mid:], reverse)",
    41: "return merge(left, right, reverse)",
    44: "def merge(left: list[int], right: list[int], reverse: bool = False) -> list[int]:",
    60: "if not reverse and left[i] <= right[j]:",
    63: "elif reverse and left[i] >= right[j]:",
    71: "result.extend(left[i:])",
    72: "result.extend(right[j:])",
}


def pytest_version():
    try:
        import pytest
    except ImportError:
        return None
    return pytest.__version__


def baseline_source():
    proc = subprocess.run(["git", "show", f"{BASELINE_REF}:{SOURCE_REL}"], cwd=ROOT, capture_output=True, text=True)
    return proc.stdout if proc.returncode == 0 else None


def check_lines(source_lines, mapping, out):
    failed = False
    for number, expected in mapping.items():
        ok = number <= len(source_lines) and expected in source_lines[number - 1]
        failed |= not ok
        shown = source_lines[number - 1].strip() if number <= len(source_lines) else "(past end of file)"
        out.append(f"[{'PASS' if ok else 'FAIL'}] line {number}: {shown}")
    return failed


def code_without_merge_sort_docstring(text):
    tree = ast.parse(text)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "merge_sort":
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant) and isinstance(first.value.value, str):
                node.body = node.body[1:]
    return ast.dump(tree)


def main():
    sys.path.insert(0, str(ROOT / "tests"))
    import test_merge_sort_worked_example as t

    failed = False
    out = [f"python3 --version: {sys.version.split()[0]} ({platform.python_implementation()})", f"platform: {platform.platform()}"]

    after_text = Path(t.SOURCE_PATH).read_text(encoding="utf-8")
    out += ["", f"--- source lines checked: {SOURCE_REL} (after, with the new docstring) ---"]
    failed |= check_lines(after_text.splitlines(), t.SOURCE_LINES, out)

    base_text = baseline_source()
    if base_text is None:
        out += ["", f"--- comparison with {BASELINE_REF} SKIPPED: could not read it from git ---"]
    else:
        out += ["", f"--- source lines checked: {BASELINE_REF}:{SOURCE_REL} (before) ---"]
        failed |= check_lines(base_text.splitlines(), ORIGINAL_SOURCE_LINES, out)
        same = code_without_merge_sort_docstring(base_text) == code_without_merge_sort_docstring(after_text)
        failed |= not same
        out += ["", f"[{'PASS' if same else 'FAIL'}] apart from the merge_sort docstring, the code is identical to {BASELINE_REF} (compared as syntax trees)"]

    module = t.load_module()
    out += ["", "--- fixtures: input / reverse / expected / actual ---"]
    for arr, reverse, expected in t.FIXTURES:
        actual = module.merge_sort(arr, reverse)
        ok = actual == expected
        failed |= not ok
        out.append(f"[{'PASS' if ok else 'FAIL'}] merge_sort({arr}, reverse={reverse}) expected={expected} actual={actual}")

    out += ["", "--- intermediate states: hand calculation vs traced execution ---"]
    for arr, reverse, expected_calls, expected_merges in t.TRACES:
        _, calls, merges = t.traced_run(module, arr, reverse)
        ok = calls == expected_calls and merges == expected_merges
        failed |= not ok
        out += [
            f"[{'PASS' if ok else 'FAIL'}] merge_sort({arr}, reverse={reverse})",
            f"  recursive calls: expected={expected_calls} actual={calls}",
            f"  merges (left, right, result): expected={expected_merges} actual={merges}",
        ]

    tried, doc_failed, report = t.run_docstring(module)
    ok = doc_failed == 0 and tried == t.DOCTEST_EXAMPLES and report == ""
    failed |= not ok
    out += ["", "--- docstring example executed ---", f"[{'PASS' if ok else 'FAIL'}] {tried} examples run, {doc_failed} failed (expected {t.DOCTEST_EXAMPLES} run, 0 failed)"]
    if report:
        out.append(report.strip())

    version = pytest_version()
    if version:
        cmd = [sys.executable, "-m", "pytest", TEST_FILE, "-v", "--tb=short", "-p", "no:cacheprovider"]
        out += ["", f"pytest: {version}"]
    else:
        cmd = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_merge_sort_worked_example.py", "-v"]
        out += ["", "pytest: not installed, falling back to unittest"]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    text = proc.stdout + proc.stderr
    match = re.search(r"Ran (\d+) tests?", text) or re.search(r"(\d+) passed", text)
    count = int(match.group(1)) if match else 0
    failed |= proc.returncode != 0 or count == 0
    out += [f"command: {' '.join(cmd[1:])}", f"tests run: {count}   exit code: {proc.returncode}", "--- test output ---", text.strip()]

    out += ["", f"RESULT: {'FAIL' if failed else 'PASS'}"]
    report_text = "\n".join(out)
    (HERE / "results.txt").write_text(report_text + "\n", encoding="utf-8")
    print(report_text)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
