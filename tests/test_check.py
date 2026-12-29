import pytest

import app as linklock
from link_checks import find_signs, is_well_known, parse_link, site_name, split_link, verdict


@pytest.fixture
def client():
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
    assert r["is_phishing"] is False
    assert client.post("/predict", json={}).status_code == 400


@pytest.mark.parametrize("a,b", [
    ("http://some-shop.example/a", "https://some-shop.example/a"),
    ("https://www.some-shop.example", "https://some-shop.example/"),
])
def test_model_ignores_https_and_www(a, b):
    first, second = linklock.model.scores([a, b])
    assert first == pytest.approx(second)


def test_model_on_examples():
    scams = ["https://paypal-account-verify.example/signin", "https://emiratespost-delivery.top/track"]
    normal = ["https://www.paypal.com/signin", "https://en.wikipedia.org/wiki/Phishing", "http://example.com",
              "https://www.mohre.gov.ae/en/home.aspx", "https://www.amazon.ae/dp/B0CHX1W1XY?ref=pd_1"]
    assert (linklock.model.scores(scams) >= 0.5).all()
    assert (linklock.model.scores(normal) < 0.5).all()


@pytest.mark.parametrize("link,known", [
    ("https://www.paypal.com/x", True), ("https://docs.google.com/x", False),
    ("https://paypal.com.evil.net", False), ("https://fake-gov.ae", False), ("https://mohre.gov.ae", True),
])
def test_well_known_sites(link, known):
    assert is_well_known(link) is known
