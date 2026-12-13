"""Focused check for R26-T010: mutation-resistant tests for main() in
math/Fourier-Series-Visualizer/Fourier-Series-Visualizer.py.

Run from anywhere:  python3 work/R26-T010/check.py
1. Runs the regression tests against the real source: they must all pass.
2. For each one-line mutant, writes a TEMPORARY copy of the source with only that line
   changed, runs the same tests against it (FOURIER_SOURCE_OVERRIDE), and requires that the
   named target test fails. The repository file is never modified.
3. Confirms the real source is identical to `main` in git and contains no mutant line.
Exits non-zero on any failure, or if no test runs. Writes work/R26-T010/results.txt.
"""

import difflib
import os
import platform
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TEST_FILE = "tests/test_fourier_series_visualizer_main.py"
SOURCE_REL = "math/Fourier-Series-Visualizer/Fourier-Series-Visualizer.py"
SOURCE = ROOT / SOURCE_REL
BASELINE_REF = "main"

MUTANTS = [
    {
        "name": "accumulation: += becomes =",
        "line": 111,
        "old": "y += radius * math.sin(n * time_val)",
        "new": "y = radius * math.sin(n * time_val)",
        "target": "test_square_n2_second_frame_y_is_the_sum_of_both_harmonics",
        "reduced_input": "square wave, N=2 (N=1 cannot tell them apart), second frame",
    },
    {
        "name": "buffer boundary: > 300 becomes >= 300",
        "line": 122,
        "old": "if len(wave_data) > 300:",
        "new": "if len(wave_data) >= 300:",
        "target": "test_wave_keeps_exactly_300_points",
        "reduced_input": "square wave, N=1, 300 calls of update()",
    },
    {
        "name": "input boundary: < 1 becomes <= 1",
        "line": 46,
        "old": "if n_harmonics < 1:",
        "new": "if n_harmonics <= 1:",
        "target": "test_n_equals_1_is_accepted",
        "reduced_input": "square wave, N=1 (the smallest valid input)",
    },
]


def pytest_version():
    try:
        import pytest
    except ImportError:
        return None
    return pytest.__version__


def test_command():
    if pytest_version():
        return [sys.executable, "-m", "pytest", TEST_FILE, "-v", "--tb=short", "-p", "no:cacheprovider"]
    return [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_fourier_series_visualizer_main.py", "-v"]


def run_tests(override=None):
    env = dict(os.environ)
    env.pop("FOURIER_SOURCE_OVERRIDE", None)
    if override:
        env["FOURIER_SOURCE_OVERRIDE"] = str(override)
    proc = subprocess.run(test_command(), cwd=ROOT, capture_output=True, text=True, env=env)
    text = proc.stdout + proc.stderr
    match = re.search(r"Ran (\d+) tests?", text) or re.search(r"(\d+) passed", text)
    count = int(match.group(1)) if match else 0
    failing = set(re.findall(r"^(?:FAIL|ERROR): (test_\w+)", text, re.M))
    failing |= set(re.findall(r"^FAILED .*?::(test_\w+)", text, re.M))
    failing |= set(re.findall(r"^ERROR .*?::(test_\w+)", text, re.M))
    return proc.returncode, count, sorted(failing), text


def baseline_source():
    proc = subprocess.run(["git", "show", f"{BASELINE_REF}:{SOURCE_REL}"], cwd=ROOT, capture_output=True, text=True)
    return proc.stdout if proc.returncode == 0 else None


def main():
    sys.path.insert(0, str(ROOT / "tests"))
    import test_fourier_series_visualizer_main as t

    failed = False
    out = [f"python3 --version: {sys.version.split()[0]} ({platform.python_implementation()})", f"platform: {platform.platform()}"]
    original = SOURCE.read_text(encoding="utf-8")
    lines = original.splitlines()

    out += ["", f"--- source lines checked: {SOURCE_REL} ---"]
    for number, expected in t.SOURCE_LINES.items():
        ok = expected in lines[number - 1]
        failed |= not ok
        out.append(f"[{'PASS' if ok else 'FAIL'}] line {number}: {lines[number - 1].strip()}")

    code, count, failing, text = run_tests()
    ok = code == 0 and count > 0 and not failing
    failed |= not ok
    version = pytest_version()
    out += [
        "",
        f"pytest: {version}" if version else "pytest: not installed, falling back to unittest",
        f"command: {' '.join(test_command()[1:])}",
        f"[{'PASS' if ok else 'FAIL'}] original source: tests run={count} exit code={code} failing={failing}",
    ]

    out += ["", "--- mutants (applied to a temporary copy only) ---"]
    with tempfile.TemporaryDirectory() as folder:
        for mutant in MUTANTS:
            index = mutant["line"] - 1
            if mutant["old"] not in lines[index]:
                failed = True
                out.append(f"[FAIL] {mutant['name']}: line {mutant['line']} no longer contains {mutant['old']!r}")
                continue
            mutated = list(lines)
            mutated[index] = lines[index].replace(mutant["old"], mutant["new"])
            changed = [d for d in difflib.unified_diff(lines, mutated, lineterm="", n=0) if d[:1] in "+-" and d[:3] not in ("+++", "---")]
            path = Path(folder) / f"mutant_{mutant['line']}.py"
            path.write_text("\n".join(mutated) + "\n", encoding="utf-8")
            code, count, failing, _ = run_tests(path)
            caught = code != 0 and mutant["target"] in failing
            failed |= not caught or len(changed) != 2
            out += [
                f"[{'PASS' if caught else 'FAIL'}] {mutant['name']}",
                f"  line {mutant['line']} original: {mutant['old']}",
                f"  line {mutant['line']} mutant  : {mutant['new']}",
                f"  lines changed in the copy: {len(changed) // 2} (diff: {changed})",
                f"  smallest input that tells them apart: {mutant['reduced_input']}",
                f"  target test: {mutant['target']} -> {'FAILS on the mutant, passes on the original' if caught else 'did NOT fail'}",
                f"  tests failing on the mutant ({len(failing)} of {count}): {failing}",
            ]

    base = baseline_source()
    out += [""]
    if base is None:
        out.append(f"--- comparison with {BASELINE_REF} SKIPPED: could not read it from git ---")
    else:
        same = base == original
        failed |= not same
        out.append(f"[{'PASS' if same else 'FAIL'}] {SOURCE_REL} is identical to {BASELINE_REF} (no source change, no mutation left in)")
    leftover = [m["new"] for m in MUTANTS if m["new"] in original]
    failed |= bool(leftover)
    out.append(f"[{'PASS' if not leftover else 'FAIL'}] no mutant line appears in the real source: {leftover}")

    out += ["", "--- output of the test run on the original source ---", text.strip()]
    out += ["", f"RESULT: {'FAIL' if failed else 'PASS'}"]
    report = "\n".join(out)
    (HERE / "results.txt").write_text(report + "\n", encoding="utf-8")
    print(report)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
