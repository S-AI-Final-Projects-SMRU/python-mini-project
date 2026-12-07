"""Focused check for R26-T008: the empty-result branch of caesar_cipher in
utilities/Caesar-Cipher/Caesar-Cipher.py.

Run from anywhere:  python3 work/R26-T008/check.py
The source has no raise or rejection branch for a str message, an int shift and a str mode,
so the tested branch is the valid empty result (lines 8, 10 and 19). Exits non-zero if a
source-line precondition is wrong, an expected value differs, an input does not reach the
branch it should, the source differs from `main`, a test fails, or no test runs. Writes
everything to work/R26-T008/results.txt.
"""

import platform
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TEST_FILE = "tests/test_caesar_cipher_branches.py"
SOURCE_REL = "utilities/Caesar-Cipher/Caesar-Cipher.py"
BASELINE_REF = "main"

# (message, shift, mode, lines that must run, lines that must not run) - the branch each input reaches
BRANCH_INPUTS = [
    ("", 3, "E", {4, 7, 8, 10, 19}, {5, 11, 12, 13, 15, 17}),
    ("", 3, "D", {4, 5, 7, 8, 10, 19}, {11, 12, 13, 15, 17}),
    ("a", 3, "E", {11, 12, 13, 15, 19}, {17}),
    ("!", 3, "E", {11, 17, 19}, {12, 13, 15}),
]


def pytest_version():
    try:
        import pytest
    except ImportError:
        return None
    return pytest.__version__


def baseline_source():
    proc = subprocess.run(["git", "show", f"{BASELINE_REF}:{SOURCE_REL}"], cwd=ROOT, capture_output=True, text=True)
    return proc.stdout if proc.returncode == 0 else None


def main():
    sys.path.insert(0, str(ROOT / "tests"))
    import test_caesar_cipher_branches as t

    failed = False
    out = [f"python3 --version: {sys.version.split()[0]} ({platform.python_implementation()})", f"platform: {platform.platform()}"]

    source_text = Path(t.SOURCE_PATH).read_text(encoding="utf-8")
    source_lines = source_text.splitlines()
    out += ["", f"--- source lines checked: {SOURCE_REL} ---"]
    for number, expected in t.SOURCE_LINES.items():
        ok = expected in source_lines[number - 1]
        failed |= not ok
        out.append(f"[{'PASS' if ok else 'FAIL'}] line {number}: {source_lines[number - 1].strip()}")

    base_text = baseline_source()
    if base_text is None:
        out += ["", f"--- comparison with {BASELINE_REF} SKIPPED: could not read it from git ---"]
    else:
        same = base_text == source_text
        failed |= not same
        out += ["", f"[{'PASS' if same else 'FAIL'}] {SOURCE_REL} is identical to {BASELINE_REF} (no source change)"]

    module = t.load_module()
    out += ["", "--- fixtures: message / shift / mode / expected / actual ---"]
    for message, shift, mode, expected in t.FIXTURES:
        actual = module.caesar_cipher(message, shift, mode)
        ok = actual == expected
        failed |= not ok
        out.append(f"[{'PASS' if ok else 'FAIL'}] caesar_cipher({message!r}, {shift}, {mode!r}) expected={expected!r} actual={actual!r}")

    out += ["", "--- does the input reach the branch? (lines executed, from sys.settrace) ---"]
    for message, shift, mode, must_run, must_not_run in BRANCH_INPUTS:
        result, lines = t.executed_lines(module, message, shift, mode)
        ok = must_run <= lines and lines.isdisjoint(must_not_run)
        failed |= not ok
        out.append(
            f"[{'PASS' if ok else 'FAIL'}] caesar_cipher({message!r}, {shift}, {mode!r}) -> {result!r}; "
            f"executed lines {sorted(lines)}; must run {sorted(must_run)}; must not run {sorted(must_not_run)}"
        )

    before = dict(vars(module))
    first = module.caesar_cipher("", 3, "E")
    second = module.caesar_cipher("abc", 3, "E")
    ok = first == "" and second == "def" and dict(vars(module)) == before
    failed |= not ok
    out += ["", f"[{'PASS' if ok else 'FAIL'}] after the empty case, caesar_cipher('abc', 3, 'E') still returns {second!r} and no module state changed"]

    version = pytest_version()
    if version:
        cmd = [sys.executable, "-m", "pytest", TEST_FILE, "-v", "--tb=short", "-p", "no:cacheprovider"]
        out += ["", f"pytest: {version}"]
    else:
        cmd = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_caesar_cipher_branches.py", "-v"]
        out += ["", "pytest: not installed, falling back to unittest"]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    text = proc.stdout + proc.stderr
    match = re.search(r"Ran (\d+) tests?", text) or re.search(r"(\d+) passed", text)
    count = int(match.group(1)) if match else 0
    failed |= proc.returncode != 0 or count == 0
    out += [f"command: {' '.join(cmd[1:])}", f"tests run: {count}   exit code: {proc.returncode}", "--- test output ---", text.strip()]

    out += ["", f"RESULT: {'FAIL' if failed else 'PASS'}"]
    report = "\n".join(out)
    (HERE / "results.txt").write_text(report + "\n", encoding="utf-8")
    print(report)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
