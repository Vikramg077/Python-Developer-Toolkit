"""Cryptographically secure password generator."""

from __future__ import annotations

import math
import secrets
import string

AMBIGUOUS_CHARS = "Il1O0"
SYMBOLS = "!@#$%^&*()-_=+[]{};:,.?"

# Compact 128-word curated wordlist (7 bits of entropy per word).
WORD_LIST: tuple[str, ...] = (
    "anchor", "apple", "atlas", "autumn", "badge", "bamboo", "beacon", "berry",
    "breeze", "bridge", "brook", "cactus", "candle", "canyon", "castle", "cedar",
    "chalk", "cherry", "cipher", "cloud", "clover", "cobalt", "comet", "compass",
    "coral", "cosmic", "crane", "creek", "crown", "crystal", "daisy", "delta",
    "desert", "ember", "falcon", "fennel", "fjord", "flame", "forest", "fossil",
    "garden", "glacier", "granite", "grove", "harbor", "hazel", "horizon", "island",
    "ivory", "jasper", "jungle", "kernel", "lagoon", "lantern", "laurel", "ledger",
    "lemon", "lichen", "linden", "lotus", "lunar", "magnet", "mango", "maple",
    "marble", "meadow", "melon", "meteor", "mint", "mirror", "moss", "nebula",
    "nectar", "nimbus", "nutmeg", "oasis", "olive", "onyx", "orchid", "origin",
    "osprey", "otter", "oxygen", "paddle", "pebble", "pepper", "petal", "pine",
    "planet", "plume", "pollen", "portal", "prism", "quartz", "quiver", "radar",
    "rain", "raven", "reef", "ridge", "ripple", "river", "rocket", "saffron",
    "sage", "salmon", "satin", "scarf", "seed", "shadow", "shell", "signal",
    "silver", "slate", "solar", "spark", "spruce", "star", "stone", "stream",
    "summit", "sunset", "swift", "tempo", "thistle", "timber", "topaz", "vector",
)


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


def generate_passphrase(
    words: int = 4,
    *,
    separator: str = "-",
    capitalize: bool = False,
    include_number: bool = True,
) -> str:
    """Generate a memorable random passphrase using ``secrets``."""
    if words < 3:
        raise ValueError("Passphrase must contain at least 3 words.")
    chosen = [secrets.choice(WORD_LIST) for _ in range(words)]
    if capitalize:
        chosen = [w.capitalize() for w in chosen]
    if include_number:
        chosen.append(str(secrets.randbelow(90) + 10))
    return separator.join(chosen)


def estimate_entropy_bits(password: str) -> float:
    """Estimate character-pool entropy in bits for a password."""
    if not password:
        return 0.0
    pool = 0
    if any(c.islower() for c in password):
        pool += 26
    if any(c.isupper() for c in password):
        pool += 26
    if any(c.isdigit() for c in password):
        pool += 10
    if any(not c.isalnum() for c in password):
        pool += len(SYMBOLS)
    return len(password) * math.log2(pool) if pool else 0.0


def passphrase_entropy_bits(words: int, *, include_number: bool = True) -> float:
    """Compute true generation entropy in bits for a random passphrase from WORD_LIST."""
    if words < 1:
        return 0.0
    bits = words * math.log2(len(WORD_LIST))
    if include_number:
        bits += math.log2(90)
    return bits


def strength_label(bits: float) -> str:
    """Map an entropy estimate in bits to a human-readable strength label."""
    if bits < 40:
        return "weak"
    if bits < 60:
        return "fair"
    if bits < 80:
        return "strong"
    return "very strong"


def password_strength(password: str) -> tuple[str, float]:
    """Return ``(label, entropy_bits)`` rating for a password."""
    bits = estimate_entropy_bits(password)
    return (strength_label(bits), bits)
