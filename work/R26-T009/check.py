"""Focused check for R26-T009 (Contact-Book-CSV).

Run from the repo root:  python3 work/R26-T009/check.py
Records tool versions, an input / expected / actual table for the contract, the work
measurement (rows visited at sizes 10, 100 and 1000), and the output of
`python3 -m unittest discover -s utilities/Contact-Book-CSV -p "test_*.py"`.
Exits non-zero if any row differs, any test fails, or no test runs.
"""
import os
import platform
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PROJECT = ROOT / "utilities" / "Contact-Book-CSV"


def main():
    sys.path.insert(0, str(PROJECT))
    import test_main as t
    from main import NOT_FOUND, DuplicateIDError, find_contact, read_contacts, update_contact, write_contacts

    failed = False
    out = [f"python3 --version: {sys.version.split()[0]} ({platform.python_implementation()})", f"platform: {platform.platform()}", ""]

    def row(label, expected, actual):
        nonlocal failed
        ok = expected == actual
        failed |= not ok
        out.append(f"[{'PASS' if ok else 'FAIL'}] {label}\n        expected={expected!r}\n        actual  ={actual!r}")

    out.append("--- input / expected / actual ---")
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "contacts.csv")
        write_contacts(path, [t.ADA, t.BOB])
        row("round trip of the name 'Ada, Jr.'", [t.ADA, t.BOB], read_contacts(path))
        with open(path, newline="", encoding="utf-8") as handle:
            row("raw CSV line for id1", 'id1,"Ada, Jr.",111,ada@example.com', handle.read().splitlines()[1])
        dup_path = os.path.join(folder, "dup.csv")
        with open(dup_path, "w", newline="", encoding="utf-8") as handle:
            handle.write("id,name,phone,email\r\nid1,Ada,1,\r\nid1,Eve,2,\r\n")
        try:
            read_contacts(dup_path)
            raised = None
        except DuplicateIDError as exc:
            raised = str(exc)
        row("reading a file with a duplicate id", "duplicate contact id: 'id1'", raised)

    contacts = [dict(t.ADA), dict(t.BOB), dict(t.CY)]
    row("update id1 phone=999 changes only that row", [{**t.ADA, "phone": "999"}, t.BOB, t.CY], update_contact(contacts, "id1", phone="999"))
    row("the input list is unchanged after the update", [t.ADA, t.BOB, t.CY], contacts)
    row("update of unknown id99", NOT_FOUND, update_contact(contacts, "id99", name="X"))
    row("find of unknown id99", NOT_FOUND, find_contact(contacts, "id99"))

    out += ["", "--- bounded work: rows visited (counted, not timed) ---", f"{'operation':34} | " + " | ".join(f"n={n:<5}" for n in t.SIZES) + " | expected"]
    for label, operation, expected in t.OPERATIONS:
        counts = [t.measure(operation, n) for n in t.SIZES]
        wanted = [expected(n) for n in t.SIZES]
        failed |= counts != wanted
        out.append(f"[{'PASS' if counts == wanted else 'FAIL'}] {label:30} | " + " | ".join(f"{c:<7}" for c in counts) + f" | {wanted}")
    out.append("A pairwise duplicate check at n=1000 would need 1000*999/2 = 499500 comparisons; check_unique_ids needs 1000.")

    cmd = [sys.executable, "-m", "unittest", "discover", "-s", "utilities/Contact-Book-CSV", "-p", "test_*.py", "-v"]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    text = proc.stdout + proc.stderr
    match = re.search(r"Ran (\d+) tests?", text)
    count = int(match.group(1)) if match else 0
    failed |= proc.returncode != 0 or count == 0
    out += ["", "--- command ---", 'python3 -m unittest discover -s utilities/Contact-Book-CSV -p "test_*.py" -v', f"tests run: {count}   exit code: {proc.returncode}", "--- unittest output ---", text.strip()]
    out += ["", f"RESULT: {'FAIL' if failed else 'PASS'}"]

    report = "\n".join(out)
    (HERE / "results.txt").write_text(report + "\n", encoding="utf-8")
    print(report)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
