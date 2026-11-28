"""Extract numeric features from URL strings without contacting their hosts."""

from ipaddress import ip_address
from urllib.parse import urlsplit


def parse_url(value):
    value = value.strip()
    if not value or any(character.isspace() for character in value):
        raise ValueError("Expected a URL without whitespace.")
    if value.startswith("//"):
        parsed = urlsplit(value)
    elif "://" in value:
        parsed = urlsplit(value)
    else:
        parsed = urlsplit(f"//{value}")
    if parsed.scheme not in ("", "http", "https") or not parsed.hostname:
        raise ValueError("Expected an HTTP(S) URL or a bare host.")
    _ = parsed.port
    return parsed


def canonical_url(parsed):
    """Keep significant URL parts while grouping bare and scheme-bearing duplicates."""
    userinfo, delimiter, host = parsed.netloc.rpartition("@")
    return parsed._replace(
        scheme="", netloc=userinfo + delimiter + host.lower(), fragment=""
    ).geturl()


def extract_features(parsed):
    host = parsed.hostname.rstrip(".")
    path = parsed.path
    query = parsed.query
    address = canonical_url(parsed)
    try:
        ip_address(host)
        is_ip = True
    except ValueError:
        is_ip = False
    return [
        len(address),
        len(host),
        len(path),
        len(query),
        host.count("."),
        host.count("-"),
        path.count("/"),
        query.count("&"),
        address.count("%"),
        sum(character.isdigit() for character in address),
        int(is_ip),
    ]
