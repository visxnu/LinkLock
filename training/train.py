"""Train the model on training/data.pkl, then write model.pkl and training/results.json."""
import json
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import SGDClassifier
from sklearn.model_selection import GroupShuffleSplit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from link_model import VECTORIZER, LinkModel, link_text  # noqa: E402
from url_features import url_features  # noqa: E402

FALSE_ALARMS = 0.02  # allowed on the validation links when choosing the threshold


def main():
    with open(ROOT / "training/data.pkl", "rb") as f:
        train, test = pickle.load(f)
    links = [t[0] for t in train]
    sites, y, source = (np.array([t[i] for t in train]) for i in (1, 2, 3))

    # Every source counts equally within its class, and both classes count equally.
    counts = Counter(source)
    weight = np.array([1 / counts[s] for s in source])
    for label in (0, 1):
        weight[y == label] *= len(y) / 2 / weight[y == label].sum()

    split = GroupShuffleSplit(1, test_size=0.15, random_state=0)
    fit, val = next(split.split(links, y, sites))  # no site is in both parts
    fit_links = [links[i] for i in fit]

    trees = HistGradientBoostingClassifier(
        max_iter=300, learning_rate=0.08, max_leaf_nodes=31, l2_regularization=1, random_state=0
    ).fit(np.array([url_features(u) for u in fit_links], dtype=float), y[fit], sample_weight=weight[fit])
    text = SGDClassifier(loss="log_loss", alpha=2e-7, max_iter=8, tol=None, average=True, random_state=0)
    text.fit(VECTORIZER.transform([link_text(u) for u in fit_links]), y[fit], sample_weight=weight[fit])
    model = LinkModel(trees, text.coef_[0].astype(np.float32), float(text.intercept_[0]))

    normal = val[y[val] == 0]
    raw = model.raw_scores([links[i] for i in normal])
    order = np.argsort(raw)
    total = np.cumsum(weight[normal][order])
    model.threshold = float(raw[order][np.searchsorted(total, (1 - FALSE_ALARMS) * total[-1])])

    results = {}
    for name, (label, urls) in test.items():
        flagged = int((model.scores(urls) >= 0.5).sum())
        results[name] = {"kind": "scam" if label else "normal", "links": len(urls), "flagged": flagged,
                         "flagged_percent": round(100 * flagged / len(urls), 1)}
        print(name, results[name])
    (ROOT / "training/results.json").write_text(json.dumps(results, indent=2) + "\n")
    with open(ROOT / "model.pkl", "wb") as f:
        pickle.dump(model, f)


if __name__ == "__main__":
    main()
