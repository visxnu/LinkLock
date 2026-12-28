import pytest

import app as linklock
import safe_fetch
from link_checks import find_signs, parse_link, site_name, split_link, verdict


@pytest.fixture
def client(monkeypatch):
    class Fake:
        def __init__(self, url):
            self.https = url.startswith("https")

        def getFeaturesList(self):
            return [1] * 7 + [1 if self.https else -1] + [1] * 22

    monkeypatch.setattr(linklock, "feature_extraction", Fake)
    return linklock.app.test_client()


@pytest.mark.parametrize("link,expected", [
    ("https://paypal-account-verify.xyz/signin", "danger"),
    ("https://secure-paypa1.com/login", "danger"),
    ("https://paypal.com.evil.net", "danger"),
    ("https://google.com@evil.net/", "danger"),
    ("https://192.168.1.10/login.php", "danger"),
    ("https://bit.ly/3abcde", "caution"),
    ("http://example.com", "caution"),
    ("https://www.paypal.com/signin", "clear"),
    ("https://www.google.ae/search?q=paypal", "clear"),
    ("https://www.amazon.co.uk", "clear"),
    ("https://s3.amazonaws.com/x", "clear"),
    ("https://www.emiratesnbd.com", "clear"),
    ("https://en.wikipedia.org/wiki/Phishing", "clear"),
])
def test_verdict_from_link_text(link, expected):
    assert verdict(find_signs(link), False) == expected


def test_model_alone_is_only_a_caution():
    assert verdict([], True) == "caution"


@pytest.mark.parametrize("link", [
    "https://a.b.co.uk/x?y#z", "https://evil.net", "https://google.com@evil.net:8080/evil.net",
    "HTTPS://WWW.Example.COM/A", "http://[::1]/x", "https://a.com?next=a.com",
])
def test_split_joins_back(link):
    p = split_link(link)
    assert p["before"] + p["site"] + p["after"] == link
    assert p["site"].lower() == site_name(linklock.parse_link(link).split("://")[1]
                                          .split("@")[-1].split("/")[0].split("?")[0]
                                          .lower().removesuffix(":8080").strip("[]"))


@pytest.mark.parametrize("bad", ["", "   ", "hello", "javascript://a.b/", "ftp://a.com", "a b.com", "http://[x", "https://a.com:99999"])
def test_bad_links_are_refused(bad):
    with pytest.raises(ValueError):
        parse_link(bad)


def test_check_endpoint(client):
    r = client.post("/check", json={"url": "paypal-account-verify.xyz"})
    assert r.status_code == 200
    assert r.json["verdict"] == "danger"
    assert r.json["parts"]["site"] == "paypal-account-verify.xyz"
    for body in ({}, [], {"url": 5}, {"url": ""}):
        assert client.post("/check", json=body).status_code == 400
    assert client.post("/check", data="x").status_code == 400


def test_page_health_and_old_api(client):
    assert b"Check a link before you open it" in client.get("/").data
    assert client.get("/health").status_code == 200
    r = client.post("/predict", json={"url": "https://example.com"}).json
    assert set(r) == {"url", "is_phishing", "phishing_probability", "safe_probability"}


@pytest.mark.parametrize("host", ["127.0.0.1", "10.0.0.5", "169.254.169.254", "localhost", "::1"])
def test_private_addresses_are_never_opened(host, monkeypatch):
    monkeypatch.setattr(safe_fetch.requests, "get", lambda *a, **k: pytest.fail("opened a private address"))
    with pytest.raises(ValueError):
        safe_fetch.safe_get(f"http://[{host}]/" if ":" in host else f"http://{host}/")


def test_redirect_to_private_address_is_blocked(monkeypatch):
    class Redirect:
        is_redirect = True
        headers = {"location": "http://127.0.0.1/admin"}
        def close(self): pass
    monkeypatch.setattr(safe_fetch, "is_public_host", lambda h: h == "ok.test")
    monkeypatch.setattr(safe_fetch.requests, "get", lambda *a, **k: Redirect())
    with pytest.raises(ValueError):
        safe_fetch.safe_get("http://ok.test/")
