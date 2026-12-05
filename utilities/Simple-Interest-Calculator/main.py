"""Simple Interest Calculator: interest = principal * rate * years / 100, using Decimal."""
import sys
from decimal import Decimal, InvalidOperation


def to_decimal(value, name="value"):
    """Convert an int, float, str or Decimal to a finite Decimal.

    Floats go through str() so 0.1 stays 0.1 instead of its binary expansion.
    Raises ValueError for anything that is not a finite number (including bool).
    """
    if isinstance(value, bool) or value is None:
        raise ValueError(f"{name} must be a number, got {value!r}")
    try:
        number = Decimal(str(value).strip()) if isinstance(value, (str, float)) else Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"{name} must be a number, got {value!r}") from None
    if not number.is_finite():
        raise ValueError(f"{name} must be a finite number, got {value!r}")
    return number


def simple_interest(principal, rate, years):
    """Return principal * rate * years / 100 as an exact Decimal.

    principal: amount of money, must not be negative.
    rate: yearly rate in percent (5 means 5%).
    years: number of years (0 gives 0 interest).
    Raises ValueError for a negative principal or a non-numeric/non-finite input.
    """
    p = to_decimal(principal, "principal")
    r = to_decimal(rate, "rate")
    t = to_decimal(years, "years")
    if p < 0:
        raise ValueError("principal must not be negative")
    # scaleb(-2) divides by 100 exactly, so no rounding happens at this step
    return (p * r * t).scaleb(-2)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv

    print("💰 Simple Interest Calculator 💰")
    print("Interest = principal x rate x years / 100\n")

    if argv and len(argv) != 3:
        print('❌ Usage: python3 main.py <principal> <rate_percent> <years>', file=sys.stderr)
        return 2

    if argv:
        principal, rate, years = argv
    else:
        principal = input("➡️  Enter principal: ")
        rate = input("➡️  Enter yearly rate (%): ")
        years = input("➡️  Enter number of years: ")

    try:
        interest = simple_interest(principal, rate, years)
    except ValueError as exc:
        print(f"❌ Error: {exc}", file=sys.stderr)
        return 1

    print(f"📊 Interest = {interest:f}")
    print("\n👋 Thanks for using Simple Interest Calculator! Goodbye!\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
