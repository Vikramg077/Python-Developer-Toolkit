"""Cryptographically secure password generator."""

from __future__ import annotations

import secrets
import string

AMBIGUOUS_CHARS = "Il1O0"
SYMBOLS = "!@#$%^&*()-_=+[]{};:,.?"


def generate_password(
    length: int = 16,
    *,
    use_upper: bool = True,
    use_lower: bool = True,
    use_digits: bool = True,
    use_symbols: bool = True,
    exclude_ambiguous: bool = False,
) -> str:
    """Generate a strong random password using Python's ``secrets`` module."""
    if length < 4:
        raise ValueError("Password length must be at least 4 characters.")

    groups: list[str] = []
    if use_upper:
        groups.append(string.ascii_uppercase)
    if use_lower:
        groups.append(string.ascii_lowercase)
    if use_digits:
        groups.append(string.digits)
    if use_symbols:
        groups.append(SYMBOLS)

    if exclude_ambiguous:
        groups = ["".join(ch for ch in g if ch not in AMBIGUOUS_CHARS) for g in groups]
        groups = [g for g in groups if g]

    if not groups:
        raise ValueError("At least one character group must be enabled.")
    if length < len(groups):
        raise ValueError(
            f"Password length ({length}) must be at least the number of enabled "
            f"character groups ({len(groups)})."
        )

    chars = [secrets.choice(group) for group in groups]
    pool = "".join(groups)
    chars.extend(secrets.choice(pool) for _ in range(length - len(chars)))
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)
