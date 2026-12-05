"""Password Strength Meter: a transparent, educational password checklist.

Four separate checks are reported:
  length      - at least 12 characters
  mixed_case  - at least one lowercase AND one uppercase letter
  digit       - at least one digit
  symbol      - at least one character that is not a letter, digit or whitespace

Invariants (tested in test_main.py):
  I1  satisfied count == number of True checks, always between 0 and 4.
  I2  the empty string satisfies 0 checks.
  I3  appending any character never turns a satisfied check into a failed one
      (so the satisfied count never decreases).
  I4  the result depends only on which characters occur, not on their order.
  I5  the length check is True exactly when len(password) >= 12.

This checklist is educational only. It is not a calibrated security-strength
estimate: passing every check does not make a password safe to use.
"""
import getpass
import sys

MIN_LENGTH = 12

CHECK_LABELS = {
    "length": f"At least {MIN_LENGTH} characters",
    "mixed_case": "Both lowercase and uppercase letters",
    "digit": "At least one digit",
    "symbol": "At least one symbol (not a letter, digit or space)",
}

DISCLAIMER = (
    "Note: this checklist is educational only. It is not a calibrated "
    "security-strength estimate."
)


def check_password(password):
    """Return the four checks as a dict of booleans, in a fixed order.

    Raises TypeError if `password` is not a str.
    """
    if not isinstance(password, str):
        raise TypeError(f"password must be a str, got {type(password).__name__}")
    return {
        "length": len(password) >= MIN_LENGTH,
        "mixed_case": any(c.islower() for c in password) and any(c.isupper() for c in password),
        "digit": any(c.isdigit() for c in password),
        "symbol": any(not c.isalnum() and not c.isspace() for c in password),
    }


def count_satisfied(checks):
    """Return how many checks are True."""
    return sum(1 for passed in checks.values() if passed)


def format_report(password):
    """Return the report as a list of lines. The password itself is never included."""
    checks = check_password(password)
    lines = [f"{'✅' if passed else '❌'} {CHECK_LABELS[name]}" for name, passed in checks.items()]
    lines.append(f"Satisfied checks: {count_satisfied(checks)} of {len(checks)}")
    lines.append(DISCLAIMER)
    return lines


def main():
    print("🔐 Password Strength Meter 🔐")
    print("Your input is hidden and is never printed or saved.\n")

    password = getpass.getpass("➡️  Enter a password to check: ")

    print()
    for line in format_report(password):
        print(line)
    print("\n👋 Thanks for using Password Strength Meter! Goodbye!\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
