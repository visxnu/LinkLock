"""The phishing model: two small models that both read only the text of a link."""
import re

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer

from link_checks import is_well_known
from url_features import url_features

VECTORIZER = HashingVectorizer(
    analyzer="char", ngram_range=(2, 4), n_features=2**19, alternate_sign=False, dtype=np.float32
)


def link_text(link):
    """The link without http(s):// and www., so neither can influence the model."""
    return re.sub(r"^https?://(www\.)?", "", link.strip(), flags=re.I).rstrip("/").lower()[:300]


class LinkModel:
    def __init__(self, trees, text_weights, text_bias, threshold=0.0):
        self.trees = trees
        self.text_weights = text_weights
        self.text_bias = text_bias
        self.threshold = threshold

    def raw_scores(self, links):
        p = self.trees.predict_proba(np.array([url_features(u) for u in links], dtype=float))[:, 1]
        p = np.clip(p, 1e-6, 1 - 1e-6)
        text = VECTORIZER.transform([link_text(u) for u in links]) @ self.text_weights + self.text_bias
        return np.log(p / (1 - p)) + text

    def scores(self, links):
        """0 to 1. At 0.5 or more the link is flagged. This is not a probability."""
        scores = 1 / (1 + np.exp(-np.clip(self.raw_scores(links) - self.threshold, -30, 30)))
        scores[[is_well_known(u) for u in links]] = 0.0
        return scores
