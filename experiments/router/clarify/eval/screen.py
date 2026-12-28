"""Reject exact and close matches using a private text-only comparison corpus."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer


def norm(text):
    return "".join(c for c in text.casefold() if c.isalnum())


def screen(raw, prior):
    rows = json.loads(raw)
    if len(rows) != 120 or any(set(q) != {"i", "q"} or q["i"] != i for i, q in enumerate(rows)):
        raise ValueError("Expected 120 ordered text-only cases")
    items = [r["q"] for r in rows]
    if not prior or any(not isinstance(q, str) or not q.strip() for q in prior + items):
        raise ValueError("Invalid text in comparison")
    vec = TfidfVectorizer(analyzer="char", ngram_range=(3, 3), dtype=np.float32)
    corpus = vec.fit_transform(prior)
    queries = vec.transform(items)
    scores = []
    for start in range(0, len(items), 24):
        scores.extend((queries[start : start + 24] @ corpus.T).max(axis=1).toarray().ravel().tolist())
    within = (queries @ queries.T).toarray()
    np.fill_diagonal(within, 0)
    known = set(map(norm, prior))
    keys = Counter(map(norm, items))
    cutoff = 0.85
    failed = [
        i
        for i, q in enumerate(items)
        if not norm(q)
        or norm(q) in known
        or keys[norm(q)] > 1
        or scores[i] >= cutoff
        or within[i].max() >= cutoff
    ]
    return dict(
        input_digest=hashlib.sha256(raw).hexdigest(),
        prior_count=len(prior),
        prior_max=max(scores),
        within_max=float(within.max()),
        cutoff=cutoff,
        rejected=failed,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "prior", type=Path, help="JSON array of prior texts, excluding the current train and dev splits"
    )
    path = parser.parse_args().prior
    root = Path(__file__).resolve().parents[1]
    prior = json.loads(path.read_bytes())
    for split in ("train", "dev"):
        prior.extend(x["q"] for x in json.loads((root / "train" / f"{split}.json").read_bytes()))
    result = screen((root / "blind/questions.json").read_bytes(), prior)
    print(json.dumps(result, indent=2))
    if result["rejected"]:
        raise SystemExit("Holdout failed overlap checks")
