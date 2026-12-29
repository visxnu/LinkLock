"""Numbers the model learns from. They come only from the text of the link.

http/https and a leading "www." are ignored on purpose: many scam sites use
https now, so that says little about whether a link is safe.
"""
import math
import re
from collections import Counter
from urllib.parse import urlparse

from link_checks import ACCOUNT_WORDS, BRANDS, LOOKALIKE, SHORTENERS, is_ip, site_name

COMMON_TLDS = {"com", "org", "net", "edu", "gov", "io", "co", "uk", "de", "fr", "jp", "ca", "au", "it", "nl", "es", "ae", "in", "ch", "eu"}
RISKY_TLDS = {"top", "xyz", "cn", "shop", "icu", "cfd", "sbs", "click", "online", "site", "live", "vip", "bond", "cyou", "club", "info", "ru", "tk", "ml", "ga", "cf", "gq", "pw", "buzz"}
FREE_HOSTS = {"workers.dev", "pages.dev", "vercel.app", "web.app", "firebaseapp.com", "netlify.app", "github.io", "weebly.com", "wixsite.com", "blogspot.com", "r2.dev", "duckdns.org", "000webhostapp.com", "herokuapp.com", "glitch.me", "framer.app", "webflow.io"}

NAMES = [
    "host_length", "host_dots", "host_hyphens", "host_digits", "host_digit_share",
    "site_length", "site_digits", "site_hyphens", "site_vowel_share", "site_randomness",
    "longest_host_part", "common_ending", "risky_ending", "is_ip", "has_port", "has_at",
    "punycode", "short_link", "free_host", "copied_brand", "account_words_host",
    "path_length", "path_depth", "path_digit_share", "path_randomness", "longest_path_part",
    "account_words_path", "brand_in_path", "query_length", "query_fields", "percent_codes",
    "php_or_html", "path_empty",
]


def entropy(text):
    if not text:
        return 0.0
    n = len(text)
    return -sum(c / n * math.log2(c / n) for c in Counter(text).values())


def share(count, text):
    return count / len(text) if text else 0.0


def url_features(link):
    """Return the feature values for one http(s) link, in the order of NAMES."""
    parts = urlparse(link)
    host = (parts.hostname or "").lower().rstrip(".")
    if host.startswith("www."):
        host = host[4:]
    site = site_name(host)
    owner = site.split(".")[0]
    ending = host.rsplit(".", 1)[-1]
    path = parts.path.strip("/")
    low_path = path.lower()
    pieces = [p for p in low_path.split("/") if p]
    host_words = [w for w in re.split(r"[.-]", host) if w]
    path_words = set(re.split(r"[^a-z0-9]+", low_path))
    digits = sum(c.isdigit() for c in host)
    try:
        port = parts.port
    except ValueError:
        port = 1
    return [
        len(host), host.count("."), host.count("-"), digits, share(digits, host),
        len(owner), sum(c.isdigit() for c in owner), owner.count("-"),
        share(sum(c in "aeiou" for c in owner), owner), entropy(owner),
        max(map(len, host_words), default=0), ending in COMMON_TLDS, ending in RISKY_TLDS,
        is_ip(host), port not in (None, 80, 443), parts.username is not None,
        "xn--" in host, site in SHORTENERS, site in FREE_HOSTS,
        any(w.translate(LOOKALIKE) in BRANDS and w != owner for w in host_words),
        len(ACCOUNT_WORDS & set(host_words)),
        len(path), len(pieces), share(sum(c.isdigit() for c in path), path), entropy(path),
        max(map(len, pieces), default=0), len(ACCOUNT_WORDS & path_words),
        any(b in path_words for b in BRANDS), len(parts.query),
        parts.query.count("=") , link.count("%"),
        low_path.endswith((".php", ".html", ".htm")), not path,
    ]
