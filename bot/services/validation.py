"""Validation helpers for customer-submitted project links."""

from urllib.parse import urlsplit


def is_valid_pump_fun_url(value: str) -> bool:
    """Return True only for HTTPS URLs whose host is Pump.fun or its subdomain."""
    if not value or len(value) > 500:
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
