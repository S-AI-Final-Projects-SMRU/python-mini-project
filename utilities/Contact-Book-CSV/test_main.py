import csv
import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

import main as cb
from main import (
    FIELDNAMES,
    NOT_FOUND,
    DuplicateIDError,
    add_contact,
    check_unique_ids,
    find_contact,
    next_id,
    read_contacts,
    update_contact,
    write_contacts,
)

ADA = {"id": "id1", "name": "Ada, Jr.", "phone": "111", "email": "ada@example.com"}
BOB = {"id": "id2", "name": "Bob", "phone": "222", "email": "bob@example.com"}
CY = {"id": "id3", "name": "Cy", "phone": "", "email": ""}

SIZES = [10, 100, 1000]


class CountingList(list):
    """A list that counts how many rows are visited while iterating over it."""

    def __init__(self, *args):
        super().__init__(*args)
        self.visits = 0

    def __iter__(self):
        for item in super().__iter__():
            self.visits += 1
            yield item


def make_contacts(n):
    """n distinct contacts, id1 .. idn."""
    return [{"id": f"id{i}", "name": f"Name {i}", "phone": str(i), "email": f"{i}@example.com"} for i in range(1, n + 1)]


def measure(operation, n):
    """Return how many rows `operation` visits on a list of n contacts."""
    contacts = CountingList(make_contacts(n))
    with tempfile.TemporaryDirectory() as folder:
        operation(contacts, os.path.join(folder, "contacts.csv"))
    return contacts.visits


# (label, operation, expected row visits as a function of n) - worked out by hand from main.py
OPERATIONS = [
    ("find_contact, first id (id1)", lambda c, p: find_contact(c, "id1"), lambda n: 1),
    ("find_contact, unknown id", lambda c, p: find_contact(c, "nope"), lambda n: n),
    ("update_contact, existing id", lambda c, p: update_contact(c, "id1", phone="0"), lambda n: n),
    ("update_contact, unknown id", lambda c, p: update_contact(c, "nope", phone="0"), lambda n: n),
    ("check_unique_ids", lambda c, p: check_unique_ids(c), lambda n: n),
    ("add_contact, generated id", lambda c, p: add_contact(c, "New"), lambda n: 2 * n),
    ("write_contacts", lambda c, p: write_contacts(p, c), lambda n: 2 * n),
]


class CsvFileCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "contacts.csv")


class TestContract(CsvFileCase):
    def test_name_with_comma_round_trips(self):
        write_contacts(self.path, [ADA, BOB])
        self.assertEqual(read_contacts(self.path), [ADA, BOB])
        with open(self.path, newline="", encoding="utf-8") as handle:
            self.assertIn('"Ada, Jr."', handle.read())

    def test_updating_id1_changes_only_that_row(self):
        contacts = [dict(ADA), dict(BOB), dict(CY)]
        updated = update_contact(contacts, "id1", phone="999")
        self.assertEqual(updated, [{**ADA, "phone": "999"}, BOB, CY])
        self.assertEqual(contacts, [ADA, BOB, CY])  # the input list is untouched

    def test_unknown_id_is_an_explicit_not_found_result(self):
        contacts = [dict(ADA), dict(BOB)]
        self.assertIs(NOT_FOUND, None)
        self.assertIs(find_contact(contacts, "id99"), NOT_FOUND)
        self.assertIs(update_contact(contacts, "id99", name="X"), NOT_FOUND)
        self.assertEqual(contacts, [ADA, BOB])

    def test_find_returns_a_copy(self):
        contacts = [dict(ADA)]
        found = find_contact(contacts, "id1")
        found["name"] = "Changed"
        self.assertEqual(contacts, [ADA])

    def test_incorrect_result_would_fail(self):
        updated = update_contact([dict(ADA), dict(BOB)], "id1", phone="999")
        self.assertNotEqual(updated[1], {**BOB, "phone": "999"})


class TestDuplicateIds(CsvFileCase):
    def test_reading_duplicate_ids_is_rejected(self):
        with open(self.path, "w", newline="", encoding="utf-8") as handle:
            handle.write("id,name,phone,email\r\nid1,Ada,1,\r\nid2,Bob,2,\r\nid1,Eve,3,\r\n")
        with self.assertRaises(DuplicateIDError) as caught:
            read_contacts(self.path)
        self.assertIn("'id1'", str(caught.exception))

    def test_writing_duplicate_ids_is_rejected_and_leaves_the_file_untouched(self):
        write_contacts(self.path, [ADA])
        with open(self.path, encoding="utf-8", newline="") as handle:
            before = handle.read()
        with self.assertRaises(DuplicateIDError):
            write_contacts(self.path, [ADA, {**BOB, "id": "id1"}])
        with open(self.path, encoding="utf-8", newline="") as handle:
            self.assertEqual(handle.read(), before)

    def test_writing_duplicates_does_not_create_a_file(self):
        with self.assertRaises(DuplicateIDError):
            write_contacts(self.path, [ADA, ADA])
        self.assertFalse(os.path.exists(self.path))

    def test_adding_an_existing_id_is_rejected(self):
        with self.assertRaises(DuplicateIDError):
            add_contact([dict(ADA)], "Other", contact_id="id1")

    def test_duplicate_id_error_is_a_value_error(self):
        self.assertTrue(issubclass(DuplicateIDError, ValueError))


class TestStableIds(unittest.TestCase):
    def test_generated_ids(self):
        self.assertEqual(next_id([]), "id1")
        self.assertEqual(next_id([ADA, BOB, CY]), "id4")
        self.assertEqual(next_id([{"id": "id1"}, {"id": "id7"}]), "id8")  # gaps are not reused
        self.assertEqual(next_id([{"id": "abc"}, {"id": "id2x"}]), "id1")  # only idN counts

    def test_add_contact_appends_with_a_new_id_and_keeps_the_input(self):
        contacts = [dict(ADA), dict(BOB)]
        added = add_contact(contacts, "Cy", phone="333")
        self.assertEqual(added, [ADA, BOB, {"id": "id3", "name": "Cy", "phone": "333", "email": ""}])
        self.assertEqual(contacts, [ADA, BOB])

    def test_add_contact_with_a_new_explicit_id(self):
        added = add_contact([dict(ADA)], "Zed", contact_id="z-1")
        self.assertEqual(added[-1]["id"], "z-1")

    def test_update_cannot_change_the_id_or_unknown_fields(self):
        for bad in ({"id": "id9"}, {"nickname": "x"}):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    update_contact([dict(ADA)], "id1", **bad)

    def test_ids_survive_a_write_and_read(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "c.csv")
            contacts = update_contact(add_contact([dict(ADA)], "Bob"), "id1", name="Ada L.")
            write_contacts(path, contacts)
            self.assertEqual([c["id"] for c in read_contacts(path)], ["id1", "id2"])


class TestCsvFormat(CsvFileCase):
    def test_header_is_written_first_in_a_fixed_order(self):
        write_contacts(self.path, [ADA])
        with open(self.path, newline="", encoding="utf-8") as handle:
            self.assertEqual(next(csv.reader(handle)), FIELDNAMES)

    def test_quotes_and_newlines_in_a_name_round_trip(self):
        tricky = {"id": "id1", "name": 'Grace "Amazing"\nHopper', "phone": "", "email": ""}
        write_contacts(self.path, [tricky])
        self.assertEqual(read_contacts(self.path), [tricky])

    def test_wrong_header_is_rejected(self):
        with open(self.path, "w", newline="", encoding="utf-8") as handle:
            handle.write("id,name\r\nid1,Ada\r\n")
        with self.assertRaises(ValueError):
            read_contacts(self.path)

    def test_empty_contact_list_round_trips(self):
        write_contacts(self.path, [])
        self.assertEqual(read_contacts(self.path), [])


class TestBoundedWork(unittest.TestCase):
    """Complexity experiment: rows visited at three sizes (10, 100, 1000), counted, not timed.

    The work grows linearly with the number of contacts. check_unique_ids uses a set, so
    1000 contacts cost 1000 visits; comparing every pair would cost 1000 * 999 / 2 = 499,500.
    """

    def test_row_visits_match_the_hand_calculated_counts(self):
        for label, operation, expected in OPERATIONS:
            for n in SIZES:
                with self.subTest(operation=label, n=n):
                    self.assertEqual(measure(operation, n), expected(n))

    def test_linear_operations_grow_exactly_with_the_size(self):
        for label, operation, _ in OPERATIONS[1:]:
            with self.subTest(operation=label):
                counts = [measure(operation, n) for n in SIZES]
                self.assertEqual(counts[1] / counts[0], 10)
                self.assertEqual(counts[2] / counts[1], 10)

    def test_finding_the_first_contact_does_not_depend_on_the_size(self):
        self.assertEqual([measure(OPERATIONS[0][1], n) for n in SIZES], [1, 1, 1])

    def test_duplicate_check_is_far_below_a_pairwise_comparison(self):
        self.assertLess(measure(lambda c, p: check_unique_ids(c), 1000), 1000 * 999 // 2)


class TestCli(CsvFileCase):
    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cb.main(["--file", self.path, *argv])
        return code, out.getvalue(), err.getvalue()

    def test_add_list_update_show_sequence(self):
        code, out, _ = self.run_cli("add", "Ada, Jr.", "--phone", "111")
        self.assertEqual(code, 0)
        self.assertIn("✅ Added id1: Ada, Jr.", out)
        self.run_cli("add", "Bob")
        code, out, _ = self.run_cli("update", "id1", "--phone", "999")
        self.assertEqual((code, "✅ Updated id1" in out), (0, True))
        code, out, _ = self.run_cli("list")
        self.assertIn("id1 | Ada, Jr. | 999 | ", out)
        self.assertIn("id2 | Bob |  | ", out)
        code, out, _ = self.run_cli("show", "id1")
        self.assertIn("name: Ada, Jr.", out)

    def test_unknown_id_exits_with_a_not_found_message(self):
        self.run_cli("add", "Ada")
        for argv in (("show", "id9"), ("update", "id9", "--name", "X")):
            with self.subTest(argv=argv):
                code, _, err = self.run_cli(*argv)
                self.assertEqual(code, 1)
                self.assertIn("No contact with id 'id9'", err)

    def test_duplicate_ids_in_the_file_exit_with_an_error(self):
        with open(self.path, "w", newline="", encoding="utf-8") as handle:
            handle.write("id,name,phone,email\r\nid1,A,,\r\nid1,B,,\r\n")
        code, _, err = self.run_cli("list")
        self.assertEqual(code, 1)
        self.assertIn("duplicate contact id", err)

    def test_list_of_a_missing_file_is_empty_and_writes_nothing(self):
        code, out, _ = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertIn("No contacts yet", out)
        self.assertFalse(os.path.exists(self.path))

    def test_update_without_changes_is_rejected(self):
        self.run_cli("add", "Ada")
        code, _, err = self.run_cli("update", "id1")
        self.assertEqual(code, 2)
        self.assertIn("Nothing to update", err)


class TestImport(unittest.TestCase):
    def test_import_does_not_prompt_write_files_or_run_the_cli(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("contact_book_import_check", cb.__file__)
        module = importlib.util.module_from_spec(spec)
        out = io.StringIO()
        with patch("builtins.input", side_effect=AssertionError("input() called")), patch(
            "builtins.open", side_effect=AssertionError("open() called")
        ), redirect_stdout(out):
            spec.loader.exec_module(module)
        self.assertEqual(out.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
