"""Small helper functions: hashing and formatting."""

import hashlib
import hmac
import os
from datetime import datetime, timezone

HASH_ITERATIONS = 100_000
CUSTOM_DATE_FORMAT = "%d/%m/%Y"  # how custom games store their last-played date


def hash_api_key(api_key, salt_hex=None):
    """Hash an API key with PBKDF2-HMAC-SHA256.

    A new random salt is made unless one is given.
    Returns (salt_hex, hash_hex) so both can be stored in the database.
    """
    salt = os.urandom(16) if salt_hex is None else bytes.fromhex(salt_hex)
    hashed = hashlib.pbkdf2_hmac("sha256", api_key.encode(), salt, HASH_ITERATIONS)
    return salt.hex(), hashed.hex()


def verify_api_key(api_key, salt_hex, stored_hash_hex):
    """Check an API key against a stored hash."""
    _, new_hash_hex = hash_api_key(api_key, salt_hex)
    # compare_digest takes the same time whether or not the hashes match
    return hmac.compare_digest(new_hash_hex, stored_hash_hex)


def format_playtime(minutes):
    """Turn minutes into text like '12h 5m'."""
    hours, minutes = divmod(int(minutes or 0), 60)
    return f"{hours}h {minutes}m"


def last_played_timestamp(value):
    """Turn a last-played value into a Unix timestamp, so games can be sorted by it.

    Steam games give a Unix timestamp; custom games store a 'dd/mm/yyyy' string.
    """
    if not value:
        return 0
    if isinstance(value, str):
        try:
            parsed = datetime.strptime(value, CUSTOM_DATE_FORMAT)
            return int(parsed.replace(tzinfo=timezone.utc).timestamp())
        except ValueError:
            return 0
    return int(value)


def format_last_played(value):
    """Turn a last-played value into text like '2025/03/14'."""
    timestamp = last_played_timestamp(value)
    if timestamp == 0:
        return "Never Played"
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime("%Y/%m/%d")
