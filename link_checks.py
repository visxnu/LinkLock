"""Plain, explainable checks on the text of a link. No network access."""
import ipaddress
import re
from urllib.parse import urlparse

# Names that scammers often copy. Matched as whole words in the host name.
BRANDS = {
    "paypal": "PayPal", "google": "Google", "microsoft": "Microsoft",
    "amazon": "Amazon", "netflix": "Netflix", "facebook": "Facebook",
    "instagram": "Instagram", "whatsapp": "WhatsApp", "linkedin": "LinkedIn",
    "emiratesnbd": "Emirates NBD", "adcb": "ADCB", "mashreq": "Mashreq",
    "etisalat": "Etisalat", "aramex": "Aramex", "dhl": "DHL",
    "dubaipolice": "Dubai Police", "emiratespost": "Emirates Post",
}
SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "ow.ly", "cutt.ly",
    "rb.gy", "tiny.cc", "lnkd.in", "shorturl.at", "s.id",
}
ACCOUNT_WORDS = {"login", "signin", "verify", "secure", "account", "update", "confirm", "password"}
SECOND_LEVEL = {"co", "com", "net", "org", "gov", "ac", "edu"}
# Well-known sites that people check often. The model is not used for them,
# because it only knows the look of a link, not who runs a site.
WELL_KNOWN_SITES = {
    "paypal.com", "google.com", "google.ae", "youtube.com", "microsoft.com", "live.com", "office.com",
    "apple.com", "icloud.com", "amazon.com", "amazon.ae", "amazon.co.uk", "amazon.in", "netflix.com",
    "facebook.com", "instagram.com", "whatsapp.com", "linkedin.com", "github.com", "wikipedia.org",
    "indeed.com", "bayt.com", "naukrigulf.com", "gulftalent.com", "noon.com", "dubizzle.com",
    "emiratesnbd.com", "adcb.com", "bankfab.com", "mashreq.com", "mashreqbank.com", "dib.ae",
    "etisalat.ae", "du.ae", "aramex.com", "dhl.com", "emirates.com", "emiratespost.ae", "u.ae",
}
# On these, anyone can publish a page, so the model still checks them.
OPEN_HOSTS = {"docs.google.com", "sites.google.com", "drive.google.com", "forms.office.com", "script.google.com"}
LOOKALIKE = str.maketrans("01345", "oleas")


def parse_link(text):
    """Return a cleaned http(s) link, or raise ValueError with a clear message."""
    text = (text or "").strip()
    if not text:
        raise ValueError("Paste a link first.")
    if len(text) > 2048:
        raise ValueError("That link is too long to check. The limit is 2,048 characters.")
    if not re.match(r"^[a-z][a-z0-9+.-]*://", text, re.I):
        text = "https://" + text
    try:
        parts = urlparse(text)
        host = parts.hostname or ""
        parts.port
    except ValueError:
        host = ""
        parts = None
    if parts is None or re.search(r"\s", text) or ("." not in host and ":" not in host):
        raise ValueError("That doesn't look like a web link. Try something like example.com.")
    if parts.scheme.lower() not in ("http", "https"):
        raise ValueError("Only web links that start with http or https can be checked.")
    return text


def is_ip(host):
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def site_name(host):
    """The part of the host that says who owns it: 'a.b.co.uk' -> 'b.co.uk'."""
    if is_ip(host):
        return host
    labels = host.rstrip(".").split(".")
    keep = 3 if len(labels) > 2 and len(labels[-1]) == 2 and labels[-2] in SECOND_LEVEL else 2
    return ".".join(labels[-keep:])


def is_well_known(link):
    host = (urlparse(link).hostname or "").lower().rstrip(".")
    return host not in OPEN_HOSTS and (site_name(host) in WELL_KNOWN_SITES or host.endswith(".gov.ae"))


def split_link(link):
    """Split a link into the pieces shown on the page. They join back to the link."""
    host = urlparse(link).hostname
    site = site_name(host)
    after_scheme = link.index("://") + 3
    authority_end = min([i for i in (link.find(c, after_scheme) for c in "/?#") if i != -1] or [len(link)])
    end = link.lower().rfind(site, after_scheme, authority_end) + len(site)
    start = end - len(site)
    return {"before": link[:start], "site": link[start:end], "after": link[end:]}


def find_signs(link):
    """Return the warning signs in a link, strongest first."""
    parts = urlparse(link)
    host = parts.hostname.lower().rstrip(".")
    site = site_name(host)
    signs = []

    def add(level, title, detail):
        signs.append({"level": level, "title": title, "detail": detail})

    if parts.username is not None:
        add("high", "Hides its real address", f"Everything before the @ is ignored. This link really opens {site}.")
    if is_ip(host):
        add("high", "Uses numbers instead of a name", "Real companies use a name such as example.com, not an IP address.")

    words = set(re.split(r"[.-]", host))
    owner = site.split(".")[0]
    copied = next((b for b in BRANDS if b != owner and any(w.translate(LOOKALIKE) == b for w in words)), None)
    if copied:
        add("high", f"Uses the name {BRANDS[copied]}", f"The site that owns this link is {site}. Check that it really belongs to {BRANDS[copied]}.")
    if "xn--" in host:
        add("medium", "Has special letters in the name", "Some letters look the same as normal ones but lead to a different site.")
    if site in SHORTENERS:
        add("medium", "Is a short link", "It hides where you will end up. Ask the sender for the full link.")
    if parts.scheme.lower() == "http":
        add("medium", "Has no https", "Other people on the network could read what you type there.")
    if words & ACCOUNT_WORDS and "-" in host:
        add("medium", "Has account words in the site name", "Scam sites often put words like login or verify in the name itself.")
    return signs


def verdict(signs, model_says_phishing):
    if any(s["level"] == "high" for s in signs) or (model_says_phishing and len(signs) >= 2):
        return "danger"
    if signs or model_says_phishing:
        return "caution"
    return "clear"
