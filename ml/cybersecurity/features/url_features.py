"""Deterministic, explainable URL features for phishing research."""
from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlparse

SUSPICIOUS_TOKENS = ("login", "verify", "secure", "account", "update", "password", "signin")


def extract_url_features(url: str) -> dict[str, float]:
    candidate = url if "://" in url else f"https://{url}"
    parsed = urlparse(candidate)
    host = parsed.hostname or ""
    try:
        is_ip = float(bool(ipaddress.ip_address(host)))
    except ValueError:
        is_ip = 0.0
    return {
        "url_length": float(len(url)),
        "host_length": float(len(host)),
        "path_length": float(len(parsed.path)),
        "dot_count": float(url.count(".")),
        "hyphen_count": float(url.count("-")),
        "digit_count": float(sum(ch.isdigit() for ch in url)),
        "at_symbol": float("@" in url),
        "has_ip_host": is_ip,
        "https": float(parsed.scheme == "https"),
        "punycode": float(host.startswith("xn--")),
        "suspicious_token_count": float(sum(token in url.lower() for token in SUSPICIOUS_TOKENS)),
        "query_count": float(len(parsed.query)),
        "entropy_hint": float(len(set(url)) / max(len(url), 1)),
        "double_slash_path": float("//" in parsed.path),
        "hex_escape_count": float(len(re.findall(r"%[0-9a-fA-F]{2}", url))),
    }
