"""Regenerates work/R26-T004/results.txt for R26-T004 (Password-Strength-Meter).

Run from the repo root:  python3 work/R26-T004/check.py
Records tool versions, an input / expected / actual table, the invariant checks
and the full unittest output. Exits non-zero if any row differs or any test fails.
"""
import platform
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PROJECT = ROOT / "utilities" / "Password-Strength-Meter"

# (password, length, mixed_case, digit, symbol, satisfied) - worked out by hand
CASES = [
    ("", False, False, False, False, 0),
    ("abc", False, False, False, False, 0),
    ("Abc", False, True, False, False, 1),
    ("abc123", False, False, True, False, 1),
    ("Abc123!", False, True, True, True, 3),
    ("Abcdefghi1!", False, True, True, True, 3),
    ("Abcdefghij1!", True, True, True, True, 4),
    ("abcdefghijkl", True, False, False, False, 1),
    ("correct horse battery", True, False, False, False, 1),
]


def main():
    sys.path.insert(0, str(PROJECT))
    from main import check_password, count_satisfied

    failed = False
    out = [
        f"python3 --version: {sys.version.split()[0]} ({platform.python_implementation()})",
        f"platform: {platform.platform()}",
        "",
        "--- input / expected / actual ---",
        "result | input                   | expected (len,case,digit,sym,count) | actual",
    ]
    for password, *flags, satisfied in CASES:
        expected = (*flags, satisfied)
        checks = check_password(password)
        actual = (*checks.values(), count_satisfied(checks))
        ok = actual == expected
        failed |= not ok
        out.append(f"{'PASS' if ok else 'FAIL':6} | {password!r:23} | {str(expected):35} | {actual}")

    out += ["", "--- invariants (see README) ---"]
    pool = "aA1! "
    invariants = {
        "I1 count == number of True checks, within 0..4": all(
            count_satisfied(check_password(s)) == list(check_password(s).values()).count(True)
            and 0 <= count_satisfied(check_password(s)) <= 4
            for s in (p for p in ("", "a", "A1", "aA1!", "a" * 12))
        ),
        "I2 empty string satisfies 0 checks": count_satisfied(check_password("")) == 0,
        "I3 appending never decreases the count": all(
            count_satisfied(check_password(s + c)) >= count_satisfied(check_password(s))
            for s in ("", "a", "aA", "aA1", "Abcdefghi1")
            for c in pool
        ),
        "I4 order does not matter": check_password("aA1!") == check_password("!1Aa"),
        "I5 length check is exactly len >= 12": all(
            check_password("a" * n)["length"] == (n >= 12) for n in range(25)
        ),
    }
    for name, ok in invariants.items():
        failed |= not ok
        out.append(f"{'PASS' if ok else 'FAIL':6} | {name}")

    cmd = [sys.executable, "-m", "unittest", "discover", "-s", "utilities/Password-Strength-Meter", "-p", "test_*.py", "-v"]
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
