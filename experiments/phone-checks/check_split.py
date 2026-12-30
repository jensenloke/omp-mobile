"""Guard the frozen evaluation against duplicate questions and label drift."""
from collections import Counter
import json
from train import cases, train_data, TARGET

def key(q):
    return "".join(c for c in q.casefold() if c.isalnum())

if __name__ == "__main__":
    fit = train_data()
    tune = cases("development.json") + cases("challenge.json")
    previous = {key(t) for t, _ in fit + tune}
    seen = set()
    test = cases("holdout.json") + cases("followup.json")
    labels = set(json.loads(TARGET.read_text())["labels"])
    assert labels == {k for _, k in test} == {k for _, k in fit}
    for text, label in test:
        q = key(text)
        assert q and q not in previous and q not in seen, (text,label)
        assert len(text) <= 256 and text.isprintable()
        seen.add(q)
    print("Training",len(fit),"development",len(tune),"held out",len(test),dict(Counter(k for _,k in test)))
