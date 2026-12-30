"""Validation helpers for customer-submitted project links."""

from urllib.parse import urlsplit


def is_valid_pump_fun_url(value: str) -> bool:
    """Return True only for HTTPS URLs whose host is Pump.fun or its subdomain."""
    if not value or len(value) > 500 or value != value.strip():
        return False
    try:
        parsed = urlsplit(value.strip())
        hostname = (parsed.hostname or "").lower()
        port = parsed.port
    except ValueError:
        return False

    return (
        parsed.scheme.lower() == "https"
        and hostname != ""
        and (hostname == "pump.fun" or hostname.endswith(".pump.fun"))
        and parsed.username is None
        and parsed.password is None
        and port in (None, 443)
    )


def is_valid_solana_address(value: str) -> bool:
    """Validate a base58-encoded 32-byte Solana public key."""
    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    if not value or len(value) < 32 or len(value) > 44:
        return False
    number = 0
    for char in value:
        digit = alphabet.find(char)
        if digit < 0:
            return False
        number = number * 58 + digit
    decoded = number.to_bytes((number.bit_length() + 7) // 8, "big") if number else b""
    leading_zeroes = len(value) - len(value.lstrip("1"))
    decoded = (b"\x00" * leading_zeroes) + decoded
    return len(decoded) == 32


def is_valid_telegram_username(value: str) -> bool:
    """Telegram usernames contain 5–32 ASCII letters, digits, or underscores."""
    return (
        5 <= len(value) <= 32
        and value.isascii()
        and value[0].isalpha()
        and all(char.isalnum() or char == "_" for char in value)
    )
