"""Focused check for R26-T006: the prediction_accuracy refactor in
games/Flipping-Toss/Flipping-Toss.py.

Run from anywhere:  python3 work/R26-T006/check.py
input(), random.randint() and time.sleep() are mocked by the tests. Compares the
refactored file with the pre-refactor file taken from git (`main`) on the same two
literal fixtures. Exits non-zero if any expected value differs, the before and
after results disagree, a source-line precondition is wrong, a test fails, or no
test runs. Writes everything to work/R26-T006/results.txt.
"""

import platform
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TEST_FILE = "tests/test_flipping_toss_main.py"
SOURCE_REL = "games/Flipping-Toss/Flipping-Toss.py"
BASELINE_REF = "main"


def pytest_version():
    try:
        import pytest
    except ImportError:
        return None
    return pytest.__version__


def baseline_source():
    """Return the pre-refactor source text from git, or None if it cannot be read."""
    proc = subprocess.run(["git", "show", f"{BASELINE_REF}:{SOURCE_REL}"], cwd=ROOT, capture_output=True, text=True)
    return proc.stdout if proc.returncode == 0 else None


def check_lines(lines, source_lines, mapping, label, out):
    failed = False
    out += ["", f"--- source lines checked: {label} ---"]
    for number, expected in mapping.items():
        ok = number <= len(source_lines) and expected in source_lines[number - 1]
        failed |= not ok
        shown = source_lines[number - 1].strip() if number <= len(source_lines) else "(past end of file)"
        out.append(f"[{'PASS' if ok else 'FAIL'}] line {number}: {shown}")
    return failed


def main():
    sys.path.insert(0, str(ROOT / "tests"))
    import test_flipping_toss_main as t

    failed = False
    out = [f"python3 --version: {sys.version.split()[0]} ({platform.python_implementation()})", f"platform: {platform.platform()}"]

    after_lines = Path(t.SOURCE_PATH).read_text(encoding="utf-8").splitlines()
    failed |= check_lines(out, after_lines, t.SOURCE_LINES, f"{SOURCE_REL} (after refactor)", out)

    base_text = baseline_source()
    if base_text is None:
        out += ["", f"--- before/after comparison SKIPPED: could not read {BASELINE_REF}:{SOURCE_REL} from git ---"]
    else:
        failed |= check_lines(out, base_text.splitlines(), t.ORIGINAL_SOURCE_LINES, f"{BASELINE_REF}:{SOURCE_REL} (before refactor)", out)

    out += ["", "--- fixtures: input / expected / actual ---"]
    after = t.load_module()
    before = None
    if base_text is not None:
        with tempfile.TemporaryDirectory() as tmp:
            base_path = Path(tmp) / "Flipping-Toss-before.py"
            base_path.write_text(base_text, encoding="utf-8")
            before = t.load_module(str(base_path), "flipping_toss_before")
    for name, fixture in (("smallest valid input", t.SMALLEST), ("ordinary input", t.ORDINARY)):
        actual = t.run_main(after, fixture["inputs"], fixture["randint_returns"])
        ok = (
            actual[0] == fixture["expected_stdout"]
            and actual[1] == fixture["expected_prompts"]
            and actual[2] == fixture["expected_sleeps"]
            and actual[3] is None
            and all(getattr(after, k) == v for k, v in fixture["expected_globals"].items())
            and not any(hasattr(after, k) for k in fixture["unset_globals"])
        )
        failed |= not ok
        out += [
            f"[{'PASS' if ok else 'FAIL'}] {name} (after refactor)",
            f"  typed answers : {fixture['inputs']!r}",
            f"  randint values: {fixture['randint_returns']!r}",
            f"  expected stdout: {fixture['expected_stdout']!r}",
            f"  actual stdout  : {actual[0]!r}",
        ]
        if before is not None:
            old = t.run_main(before, fixture["inputs"], fixture["randint_returns"])
            same = old == actual and all(
                getattr(before, k, None) == getattr(after, k, None) for k in fixture["expected_globals"]
            )
            failed |= not same
            out.append(f"[{'PASS' if same else 'FAIL'}] {name}: before-refactor result equals after-refactor result (output, prompts, sleeps, globals)")

    version = pytest_version()
    if version:
        cmd = [sys.executable, "-m", "pytest", TEST_FILE, "-v", "--tb=short", "-p", "no:cacheprovider"]
        out += ["", f"pytest: {version}"]
    else:
        cmd = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_flipping_toss_main.py", "-v"]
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
