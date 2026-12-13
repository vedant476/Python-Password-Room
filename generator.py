"""Cryptographically secure password generation for Python Password Room."""
import math
import secrets
import string

AMBIGUOUS = "O0oIl1|"
SYMBOLS = "!@#$%^&*()-_=+[]{};:,.<>?"


def _build_pools(lower, upper, digits, symbols, exclude_ambiguous):
    pools = []
    if lower:
        pools.append(string.ascii_lowercase)
    if upper:
        pools.append(string.ascii_uppercase)
    if digits:
        pools.append(string.digits)
    if symbols:
        pools.append(SYMBOLS)
    if not pools:
        raise ValueError("Select at least one character type.")
    if exclude_ambiguous:
        pools = ["".join(c for c in p if c not in AMBIGUOUS) for p in pools]
    return pools


def generate_password(
    length=20,
    lower=True,
    upper=True,
    digits=True,
    symbols=True,
    exclude_ambiguous=False,
):
    """Return a random password with at least one char from each selected type."""
    pools = _build_pools(lower, upper, digits, symbols, exclude_ambiguous)
    if length < len(pools):
        raise ValueError("Length is too short for the selected character types.")

    chars = [secrets.choice(pool) for pool in pools]
    combined = "".join(pools)
    chars += [secrets.choice(combined) for _ in range(length - len(chars))]
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def estimate_entropy(
    length,
    lower=True,
    upper=True,
    digits=True,
    symbols=True,
    exclude_ambiguous=False,
):
    """Rough entropy in bits: length * log2(pool size)."""
    pools = _build_pools(lower, upper, digits, symbols, exclude_ambiguous)
    pool_size = len("".join(pools))
    return length * math.log2(pool_size)


def strength_label(bits):
    if bits < 40:
        return "weak"
    if bits < 60:
        return "fair"
    if bits < 80:
        return "strong"
    return "very strong"
