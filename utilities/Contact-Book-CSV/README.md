# Contact Book CSV

Reads and writes contacts with **stable IDs** using `csv.DictReader` and `csv.DictWriter`. Duplicate IDs are rejected.

## Contact format
CSV file with the header `id,name,phone,email`:
```
id,name,phone,email
id1,"Ada, Jr.",999,
id2,Bob,,
```
A name containing a comma (such as `Ada, Jr.`), quotes or a line break is quoted on write and read back unchanged.

## Contract
| Action | Result |
|---|---|
| write then read `Ada, Jr.` | the same contact comes back |
| `update_contact(contacts, "id1", phone="999")` | a new list where only the `id1` row changed; the input list is not modified |
| unknown id in `find_contact` or `update_contact` | the explicit `NOT_FOUND` result (`None`), nothing is modified |
| duplicate id when reading, writing or adding | `DuplicateIDError` (a `ValueError`); a rejected write leaves the file untouched |

IDs are stable: `add` generates `id1`, `id2`, ... (one more than the highest existing `idN`, gaps are not reused), and an update can change `name`, `phone` and `email` but never `id`.

## Work per operation (counted, not timed)
Rows visited at three sizes, where `n` is the number of contacts:

| Operation | n = 10 | n = 100 | n = 1000 | Why |
|---|---|---|---|---|
| `find_contact`, first id | 1 | 1 | 1 | stops at the first match |
| `find_contact`, unknown id | 10 | 100 | 1000 | scans every row |
| `update_contact` (found or not) | 10 | 100 | 1000 | one pass, copying each row |
| `check_unique_ids` | 10 | 100 | 1000 | one pass with a set, not n(n-1)/2 = 499,500 pairs at n = 1000 |
| `add_contact` (generated id) | 20 | 200 | 2000 | one pass for the id, one for the copy |
| `write_contacts` | 20 | 200 | 2000 | one pass to check ids, one to write |

So the work is linear in the number of contacts, and ten times more contacts means ten times more row visits. The tests assert these exact counts.

## Supported limits
- Header must be exactly `id,name,phone,email`, otherwise `ValueError`.
- Everything is read into memory, so it is meant for small contact books.
- Updatable fields: `name`, `phone`, `email`. Updating `id` or any other field raises `ValueError`.
- There is no delete command.
- Importing the module never prompts, writes files or runs the CLI.

## Run
```
python3 utilities/Contact-Book-CSV/main.py --file contacts.csv add "Ada, Jr." --phone 111
python3 utilities/Contact-Book-CSV/main.py --file contacts.csv list
python3 utilities/Contact-Book-CSV/main.py --file contacts.csv update id1 --phone 999
python3 utilities/Contact-Book-CSV/main.py --file contacts.csv show id1
python3 -m unittest discover -s utilities/Contact-Book-CSV -p "test_*.py"
python3 work/R26-T009/check.py
```
Example session:
```
$ python3 main.py --file contacts.csv add "Ada, Jr." --phone 111
✅ Added id1: Ada, Jr.
$ python3 main.py --file contacts.csv show id9
❌ No contact with id 'id9'.        (exit code 1)
```
