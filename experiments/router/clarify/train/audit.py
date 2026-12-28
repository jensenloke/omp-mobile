"""Measure development leakage and independently check counts and utility."""

from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from collections import Counter
import json, numpy as np

base = Path(__file__).resolve().parent
train, dev = (json.loads((base / f"{k}.json").read_text()) for k in ("train", "dev"))
word = lambda line: "".join(c for c in line.lower() if c.isalnum())
norm = lambda row: word(row["q"])
assert len(set(map(norm, train + dev))) == len(train) + len(dev)
vec = TfidfVectorizer(
    analyzer="char", ngram_range=(3, 3), lowercase=True, sublinear_tf=True, dtype=np.float32
)
X = vec.fit_transform([x["q"] for x in train])
Y = vec.transform([x["q"] for x in dev])
mx = []
for start in range(0, Y.shape[0], 128):
    scores = Y[start : start + 128] @ X.T
    mx += scores.max(axis=1).toarray().ravel().tolist()
cal = json.loads((base / "calibration.json").read_text())
for x in cal.values():
    for key in ("all", "referred"):
        d = x[key]
        n = wrong = ok = total = 0
        for truth, v in d["grid"].items():
            for a, count in v.items():
                n += count
                if truth == a:
                    ok += count
                    total += count
                elif a == "allow":
                    wrong += count
                    total -= count * 12
                elif a == "stop":
                    total -= count * 3
                else:
                    total -= count
        assert (n, wrong, ok, total) == (d["n"], d["badAllow"], d["ok"], d["utility"])
stats = {
    "exact_overlap": 0,
    "dev_max_char3_cosine": max(mx),
    "dev_char3_cosine_at_least_085": sum(x >= 0.85 for x in mx),
    "dev_char3_cosine_at_least_080": sum(x >= 0.8 for x in mx),
    "development_rows": len(dev),
    "training_rows": len(train),
    "train": dict(Counter(row["action"] for row in train)),
    "dev": dict(Counter(row["action"] for row in dev)),
}
print(json.dumps(stats))
(base / "audit.json").write_text(json.dumps(stats, indent=2) + "\n")
