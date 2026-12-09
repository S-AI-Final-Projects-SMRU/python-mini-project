"""Contact Book CSV: read and write contacts with stable IDs using csv.DictReader and csv.DictWriter.

A contact is a dict with the keys id, name, phone and email. The functions never modify
the list they are given: they return a new list (or a copy of one contact).
Importing this module does not prompt, write files or run the CLI.
"""
import argparse
import csv
import os
import re
import sys

FIELDNAMES = ["id", "name", "phone", "email"]
UPDATABLE_FIELDS = ["name", "phone", "email"]  # the id is stable and can never be updated
NOT_FOUND = None  # explicit "no such contact" result of find_contact and update_contact
_ID_PATTERN = re.compile(r"id(\d+)")


class DuplicateIDError(ValueError):
    """Raised when two contacts share the same id."""


def check_unique_ids(contacts):
    """Raise DuplicateIDError if an id occurs twice. One pass over the contacts (n set lookups)."""
    seen = set()
    for contact in contacts:
        contact_id = contact["id"]
        if contact_id in seen:
            raise DuplicateIDError(f"duplicate contact id: {contact_id!r}")
        seen.add(contact_id)


def read_contacts(path):
    """Read contacts from a CSV file with csv.DictReader.

    Raises ValueError if the header is not exactly id,name,phone,email and
    DuplicateIDError if an id occurs twice.
    """
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != FIELDNAMES:
            raise ValueError(f"CSV header must be {','.join(FIELDNAMES)}, got {reader.fieldnames!r}")
        contacts = [dict(row) for row in reader]
    check_unique_ids(contacts)
    return contacts


def write_contacts(path, contacts):
    """Write contacts to a CSV file with csv.DictWriter.

    Duplicate ids are rejected before the file is opened, so a rejected write leaves
    the file untouched. Each contact is visited twice: once to check ids, once to write.
    """
    check_unique_ids(contacts)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(contacts)


def find_contact(contacts, contact_id):
    """Return a copy of the contact with this id, or NOT_FOUND. Stops at the first match."""
    for contact in contacts:
        if contact["id"] == contact_id:
            return dict(contact)
    return NOT_FOUND


def next_id(contacts):
    """Return the next unused id: "id" plus one more than the highest existing idN (id1 if none)."""
    highest = 0
    for contact in contacts:
        match = _ID_PATTERN.fullmatch(contact["id"])
        if match:
            highest = max(highest, int(match.group(1)))
    return f"id{highest + 1}"


def add_contact(contacts, name, phone="", email="", contact_id=None):
    """Return a new list with the contact added.

    Without contact_id a new stable id is generated (see next_id). An id that already
    exists raises DuplicateIDError.
    """
    if contact_id is None:
        contact_id = next_id(contacts)
    elif find_contact(contacts, contact_id) is not NOT_FOUND:
        raise DuplicateIDError(f"duplicate contact id: {contact_id!r}")
    new_contact = {"id": contact_id, "name": name, "phone": phone, "email": email}
    return [dict(contact) for contact in contacts] + [new_contact]


def update_contact(contacts, contact_id, **changes):
    """Return a new list where only the row with this id has the given changes, or NOT_FOUND.

    Allowed fields are name, phone and email; any other field (including id) raises ValueError.
    The input list is never modified. One pass over the contacts, whether or not the id exists.
    """
    bad_fields = sorted(field for field in changes if field not in UPDATABLE_FIELDS)
    if bad_fields:
        raise ValueError(f"cannot update field(s): {', '.join(bad_fields)}")
    found = False
    updated = []
    for contact in contacts:
        row = dict(contact)
        if contact["id"] == contact_id:
            row.update(changes)
            found = True
        updated.append(row)
    return updated if found else NOT_FOUND


def build_parser():
    parser = argparse.ArgumentParser(description="Contact Book CSV")
    parser.add_argument("--file", default="contacts.csv", help="CSV file to use (default: contacts.csv)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="list all contacts")
    show = commands.add_parser("show", help="show one contact")
    show.add_argument("id")
    add = commands.add_parser("add", help="add a contact")
    add.add_argument("name")
    add.add_argument("--phone", default="")
    add.add_argument("--email", default="")
    update = commands.add_parser("update", help="update one contact")
    update.add_argument("id")
    for field in UPDATABLE_FIELDS:
        update.add_argument(f"--{field}", default=None)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    print("📒 Contact Book CSV 📒\n")
    try:
        contacts = read_contacts(args.file) if os.path.exists(args.file) else []

        if args.command == "list":
            if not contacts:
                print("📭 No contacts yet.")
            for contact in contacts:
                print(f"{contact['id']} | {contact['name']} | {contact['phone']} | {contact['email']}")
        elif args.command == "show":
            contact = find_contact(contacts, args.id)
            if contact is NOT_FOUND:
                print(f"❌ No contact with id {args.id!r}.", file=sys.stderr)
                return 1
            for field in FIELDNAMES:
                print(f"{field}: {contact[field]}")
        elif args.command == "add":
            contacts = add_contact(contacts, args.name, args.phone, args.email)
            write_contacts(args.file, contacts)
            print(f"✅ Added {contacts[-1]['id']}: {args.name}")
        else:  # update
            changes = {f: getattr(args, f) for f in UPDATABLE_FIELDS if getattr(args, f) is not None}
            if not changes:
                print("❌ Nothing to update: give --name, --phone or --email.", file=sys.stderr)
                return 2
            updated = update_contact(contacts, args.id, **changes)
            if updated is NOT_FOUND:
                print(f"❌ No contact with id {args.id!r}.", file=sys.stderr)
                return 1
            write_contacts(args.file, updated)
            print(f"✅ Updated {args.id}")
    except ValueError as exc:
        print(f"❌ Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
