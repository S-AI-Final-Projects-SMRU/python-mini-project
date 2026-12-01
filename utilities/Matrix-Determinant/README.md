# Matrix-Determinant

Computes the determinant of a square matrix with an explicit dimension check.

## Contract
| Input | Output |
|---|---|
| `[[1,2],[3,4]]` | `-2` |
| `[[5]]` | `5` |
| `[[1,2,3],[4,5,6]]` (nonsquare) | `ValueError` (CLI: `error: ...`, exit code 1) |

## Supported limits
- Square matrices of ints/floats, at least 1x1. Empty, ragged or non-numeric input is rejected.
- Computed exactly with `fractions.Fraction`; int input gives an int result.
- Importing the module never prompts, writes files or runs the CLI.

## Run
```
python3 utilities/Matrix-Determinant/main.py "[[1,2],[3,4]]"
python3 -m unittest discover -s utilities/Matrix-Determinant -p "test_*.py"
```
