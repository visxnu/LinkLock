"""Build training/data.pkl from public lists of real links.

Usage: python training/prepare_data.py DOWNLOAD_FOLDER

DOWNLOAD_FOLDER must hold:
  phishurl-list/                 git clone https://github.com/JPCERTCC/phishurl-list
  phi/                           git clone https://github.com/elaaatif/DATA-MINING-PhiUSIIL-Phishing-URL phi
  data_legitimate_36400.json     from https://github.com/ebubekirbbr/pdd (input/)
  data_phishing_37175.json       from https://github.com/ebubekirbbr/pdd (input/)
  openphish.txt                  https://raw.githubusercontent.com/openphish/public_feed/main/feed.txt
  awesome_links.json             {repo: [links]} from the READMEs listed in github.com/sindresorhus/awesome

The scam links are handled as text only. Never open them.
"""
import csv
import glob
import json
import pickle
import random
import sys
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from link_checks import parse_link, site_name  # noqa: E402

PER_SITE = 3  # so that no single site dominates


def clean(links):
    """Valid links with the site that owns each one, without duplicates."""
    out = {}
    for link in links:
        try:
            link = parse_link(link)
            out[link.rstrip("/")] = site_name(urlparse(link).hostname.lower().removeprefix("www."))
        except ValueError:
            pass
    items = list(out.items())
    random.Random(0).shuffle(items)
    counts, kept = {}, []
    for link, site in items:
        if counts.get(site, 0) < PER_SITE:
            counts[site] = counts.get(site, 0) + 1
            kept.append((link, site))
    return kept


def main(folder):
    def jpcert(years):
        for year in years:
            for name in sorted(glob.glob(f"{folder}/phishurl-list/{year}/*.csv")):
                with open(name, encoding="utf-8-sig", errors="ignore") as f:
                    yield from (r["URL"] for r in csv.DictReader(f) if r.get("URL"))

    with open(f"{folder}/phi/PhiUSIIL_Phishing_URL_Dataset.csv", encoding="utf-8-sig") as f:
        phi = [(r["URL"], r["label"]) for r in csv.DictReader(f)]
    load = lambda name: json.loads(Path(folder, name).read_text())  # noqa: E731

    recent = clean(u for links in load("awesome_links.json").values() for u in links)
    homepages = clean(u for u, label in phi if label == "1")
    sites = sorted({s for _, s in recent} | {s for _, s in homepages})
    random.Random(1).shuffle(sites)
    held_out = set(sites[: len(sites) // 5])

    sources = {
        "jpcert_2019_2025": (clean(jpcert(range(2019, 2026))), 1),
        "phiusiil_scam": (clean(u for u, label in phi if label == "0"), 1),
        "pdd_scam": (clean(load("data_phishing_37175.json")), 1),
        "pdd_normal": (clean(load("data_legitimate_36400.json")), 0),
        "recent_normal": (recent, 0),
        "normal_homepages": (homepages, 0),
    }
    train = [(u, s, y, k) for k, (v, y) in sources.items() for u, s in v if s not in held_out]
    seen = {s for _, s, _, _ in train}
    tests = {
        "jpcert_2026": (clean(jpcert([2026])), 1),
        "openphish_dec_2026": (clean(Path(folder, "openphish.txt").read_text().split()), 1),
        "recent_normal": ([x for x in recent if x[1] in held_out], 0),
        "normal_homepages": ([x for x in homepages if x[1] in held_out], 0),
    }
    # No site in the test links appears in training.
    test = {k: (y, [u for u, s in v if s not in seen]) for k, (v, y) in tests.items()}
    with open(Path(__file__).with_name("data.pkl"), "wb") as f:
        pickle.dump((train, test), f)
    print("train", len(train), "test", {k: len(v[1]) for k, v in test.items()})


if __name__ == "__main__":
    main(sys.argv[1])
