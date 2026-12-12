import hashlib
import hmac
import os
from datetime import datetime, timezone

HASH_ITERATIONS = 100_000
CUSTOM_DATE_FORMAT = "%d/%m/%Y"  # custom games save last played like this


def hash_api_key(api_key, salt_hex=None):
    # makes a new salt if we dont pass one in
    salt = os.urandom(16) if salt_hex is None else bytes.fromhex(salt_hex)
    hashed = hashlib.pbkdf2_hmac("sha256", api_key.encode(), salt, HASH_ITERATIONS)
    return salt.hex(), hashed.hex()


def verify_api_key(api_key, salt_hex, stored_hash_hex):
    _, new_hash_hex = hash_api_key(api_key, salt_hex)
    # compare_digest instead of == so its safe against timing attacks
    return hmac.compare_digest(new_hash_hex, stored_hash_hex)


def format_playtime(minutes):
    hours, minutes = divmod(int(minutes or 0), 60)
    return f"{hours}h {minutes}m"


def last_played_timestamp(value):
    # steam gives a unix timestamp but custom games are a dd/mm/yyyy string,
    # turn both into a timestamp so we can sort them together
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
    timestamp = last_played_timestamp(value)
    if timestamp == 0:
        return "Never Played"
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime("%Y/%m/%d")
