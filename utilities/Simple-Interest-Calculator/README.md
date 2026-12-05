# Simple Interest Calculator

Calculates simple interest with `Decimal`, so there are no binary floating-point errors:

```
interest = principal x rate x years / 100
```

## Examples
| principal | rate % | years | interest |
|---|---|---|---|
| 1000 | 5 | 2 | `100.00` |
| 1000 | 5 | 0 | `0.00` |
| 2500 | 4.5 | 3 | `337.500` |
| -1000 | 5 | 2 | error: `principal must not be negative` (exit code 1) |

## Supported limits
- `principal`, `rate` (percent, so 5 means 5%) and `years` may be ints, floats, strings or `Decimal`. Floats are read through their printed value, so `0.1` is exactly 0.1.
- A negative principal is rejected with `ValueError`. Zero principal, rate or years gives 0 interest.
- Non-numeric input, `NaN`, infinity and booleans are rejected with `ValueError`.
- Rate and years are not range-checked beyond being finite numbers.
- The result is an exact `Decimal` (division by 100 is a decimal shift); very long inputs are limited only by Decimal's default 28-digit precision for the multiplication.
- Importing the module never prompts, writes files or runs the CLI.

## Run
```
python3 utilities/Simple-Interest-Calculator/main.py 1000 5 2
python3 utilities/Simple-Interest-Calculator/main.py          # asks for the three values
python3 -m unittest discover -s utilities/Simple-Interest-Calculator -p "test_*.py"
```
Tests compare the result with a hand-calculated table, an exact `Fraction` calculation and a year-by-year addition.
