"""Focused check for R26-T005: deterministic execution of main() in
utilities/Fake-News-Headline-Generator/Fake-News-Headline-Generator.py.

Run from anywhere:  python3 work/R26-T005/check.py
input() and random.choice() are mocked by the tests, so nothing prompts or depends
on chance. Exits non-zero if any expected value differs, any source-line
precondition is wrong, any test fails, or no test runs. Writes the inputs,
expected vs actual results, source lines, command, test count and tool versions
to work/R26-T005/results.txt.
"""

import platform
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TEST_FILE = "tests/test_fake_news_headline_generator_main.py"


def pytest_version():
    try:
        import pytest
    except ImportError:
        return None
    return pytest.__version__


def main():
    sys.path.insert(0, str(ROOT / "tests"))
    import test_fake_news_headline_generator_main as t

    failed = False
    lines = [f"python3 --version: {sys.version.split()[0]} ({platform.python_implementation()})", f"platform: {platform.platform()}"]

    # 1. Source lines that establish each precondition
    source = Path(t.SOURCE_PATH).read_text(encoding="utf-8").splitlines()
    lines += ["", f"--- source lines checked ({Path(t.SOURCE_PATH).relative_to(ROOT)}) ---"]
    for number, expected in t.SOURCE_LINES.items():
        ok = expected in source[number - 1]
        failed |= not ok
        lines.append(f"[{'PASS' if ok else 'FAIL'}] line {number}: {source[number - 1].strip()}")

    # 2. Literal fixtures: expected vs actual
    lines += ["", "--- fixtures: input / expected / actual ---"]
    module = t.load_module()
    for name, fixture in (("smallest valid input", t.SMALLEST), ("ordinary input", t.ORDINARY)):
        stdout, prompts, pools, _, result = t.run_main(module, fixture["inputs"], fixture["picks"])
        ok = (
            stdout == fixture["expected_stdout"]
            and prompts == fixture["expected_prompts"]
            and pools == fixture["expected_pools"]
            and result is None
        )
        failed |= not ok
        lines += [
            f"[{'PASS' if ok else 'FAIL'}] {name}",
            f"  typed answers : {fixture['inputs']!r}",
            f"  random picks  : {fixture['picks']!r}",
            f"  expected stdout: {fixture['expected_stdout']!r}",
            f"  actual stdout  : {stdout!r}",
        ]

    # 3. Repeatability and isolation: small, ordinary, small on one module object
    first = t.run_main(module, t.SMALLEST["inputs"], t.SMALLEST["picks"])
    t.run_main(module, t.ORDINARY["inputs"], t.ORDINARY["picks"])
    third = t.run_main(module, t.SMALLEST["inputs"], t.SMALLEST["picks"])
    same = first[:3] == third[:3] and third[0] == t.SMALLEST["expected_stdout"]
    clean = "Test Hero" not in module.modes["sports"]["subjects"]
    failed |= not (same and clean)
    lines += [
        "",
        "--- isolation ---",
        f"[{'PASS' if same else 'FAIL'}] smallest run after an ordinary run equals the first smallest run",
        f"[{'PASS' if clean else 'FAIL'}] custom subject not left in module data",
    ]

    # 4. Focused tests, using pytest (the project's runner) when installed, else unittest
    version = pytest_version()
    if version:
        cmd = [sys.executable, "-m", "pytest", TEST_FILE, "-v", "--tb=short", "-p", "no:cacheprovider"]
        lines += ["", f"pytest: {version}"]
    else:
        cmd = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_fake_news_headline_generator_main.py", "-v"]
        lines += ["", "pytest: not installed, falling back to unittest"]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    output = proc.stdout + proc.stderr
    match = re.search(r"Ran (\d+) tests?", output) or re.search(r"(\d+) passed", output)
    count = int(match.group(1)) if match else 0
    failed |= proc.returncode != 0 or count == 0
    lines += [f"command: {' '.join(cmd[1:])}", f"tests run: {count}   exit code: {proc.returncode}", "--- test output ---", output.strip()]

    lines += ["", f"RESULT: {'FAIL' if failed else 'PASS'}"]
    report = "\n".join(lines)
    (HERE / "results.txt").write_text(report + "\n", encoding="utf-8")
    print(report)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
