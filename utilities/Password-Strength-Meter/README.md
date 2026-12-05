# Password Strength Meter

A transparent, **educational** checklist for a password. It reports four conditions separately and counts how many are satisfied.

> **This checklist is not a calibrated security-strength estimate.** Passing every check does not make a password safe to use.

## The four checks
| Check | Satisfied when |
|---|---|
| `length` | the password has at least 12 characters |
| `mixed_case` | it has at least one lowercase **and** one uppercase letter |
| `digit` | it has at least one digit |
| `symbol` | it has at least one character that is not a letter, digit or whitespace |

## Examples
| Password | length | mixed_case | digit | symbol | satisfied |
|---|---|---|---|---|---|
| `` (empty) | no | no | no | no | 0 of 4 |
| `abc` | no | no | no | no | 0 of 4 |
| `Abc` | no | yes | no | no | 1 of 4 |
| `abc123` | no | no | yes | no | 1 of 4 |
| `Abc123!` | no | yes | yes | yes | 3 of 4 |
| `Abcdefghi1!` (11 characters) | no | yes | yes | yes | 3 of 4 |
| `Abcdefghij1!` (12 characters) | yes | yes | yes | yes | 4 of 4 |
| `correct horse battery` | yes | no | no | no | 1 of 4 (spaces are not symbols) |

## Invariants (tested)
1. The satisfied count equals the number of `True` checks, and is always between 0 and 4.
2. The empty string satisfies 0 checks.
3. Appending any character never turns a satisfied check into a failed one, so the count never decreases.
4. The result depends only on which characters occur, not on their order.
5. The length check is `True` exactly when `len(password) >= 12`.

## Supported limits
- Input must be a `str`; anything else raises `TypeError`.
- Length counts characters (Unicode code points). Letters without case, such as most non-Latin scripts, do not count for `mixed_case`.
- The CLI reads the password with a hidden prompt, and never prints or saves it.
- Importing the module never prompts, writes files or runs the CLI.

## Run
```
python3 utilities/Password-Strength-Meter/main.py
python3 -m unittest discover -s utilities/Password-Strength-Meter -p "test_*.py"
python3 work/R26-T004/check.py
```
