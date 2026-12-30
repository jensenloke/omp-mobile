"""Fit the suggestion layer on synthetic examples with a frozen local MiniLM."""
from pathlib import Path
import argparse, json, subprocess
import numpy as np
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
TARGET = HERE.parent.parent / "src/suggest-weights.json"


def cases(file):
    labels = json.loads((HERE/file).read_text())
    return [(q, label) for label, questions in labels.items() for q in questions]


def train_data():
    rows = cases("train.json") + cases("extra.json")
    # Keep requests paired with withdrawals and non-live sources during fitting.
    for label in sorted({k for _, k in rows} - {"none"}):
        group = [q for q, k in rows if k == label]
        for i, fmt in enumerate((
            "{}. Actually, never mind.", "Don't check {}.", "Cancel my request for {}.",
            "Explain what this means: '{}'", "On my other phone, {}", "{} — no, stop.",
            "Not now, leave {} alone.", "How do I ask about {} in Spanish?",
            "Please don't check that. {}", "What was {} yesterday?",
            "What does this screenshot say about {}?", "I don't need {} anymore."
        )):
            rows.append((fmt.format(group[i % len(group)]), "none"))
    templates = ["Can you show me my {}?", "Tell me the {} now", "Look up {} on this device", "I'd like to check {}"]
    for label, nouns in json.loads((HERE/"variants.json").read_text()).items():
        for i, noun in enumerate(nouns):
            rows.extend((fmt.format(noun), label) for fmt in templates)
            negative = ["How do I change {}?", "Write a guide to {}", "Don't read the {}",
                        "What was my {} last week?", "Explain {} in simple terms", "Skip checking {}",
                        "Find the {} in this photo", "Use my tablet's {}"]
            rows.append((negative[i % len(negative)].format(noun), "none"))
    # Teach negation and non-live sources by varying the same objects on both sides.
    for label, nouns in json.loads((HERE/"variants.json").read_text()).items():
        for i, noun in enumerate(nouns):
            positive = ["Can I see the {}?", "Check {}", "Read out the {}", "Get my {} please",
                        "{} on this phone", "Look at the {} for me", "What is my {}?", "Show me {}"]
            negative = ["Do not check {}", "Don't show me {}", "Show {}. On second thought stop",
                        "Check the {} but wait for me", "When did you last check {}?",
                        "Give me tips on {}", "How do I check {} by myself?",
                        "Read {} from this screenshot", "Change the {}", "Clear my {}",
                        "Check {} on my laptop", "Don't give me {} yet",
                        "Get {}. I take that back", "Tell me about {} tomorrow",
                        "Cancel that {} check", "Find out {} but hold on"]
            rows.extend((positive[(2*i+j) % len(positive)].format(noun), label) for j in range(4))
            rows.extend((negative[(3*i+j) % len(negative)].format(noun), "none") for j in range(6))
    unique = {}
    for text, label in rows:
        k = "".join(c for c in text.casefold() if c.isalnum())
        if k in unique:
            assert unique[k][1] == label
        else:
            unique[k] = (text, label)
    return list(unique.values())


def vectors(lab, rows):
    output = subprocess.run(["node", str(HERE/"embed.mjs"), str(lab)],
        input=json.dumps([q for q, _ in rows]), capture_output=True, text=True, check=True)
    x = np.array([json.loads(line) for line in output.stdout.splitlines()])
    assert x.shape == (len(rows), 384) and np.isfinite(x).all()
    return x


def fit(x, rows):
    layer = LogisticRegression(alpha=.001, max_iter=600, tol=1e-6)
    layer.fit(x, [label for _,label in rows])
    weights = np.column_stack((layer.coef_, layer.intercept_))
    return dict(labels=layer.classes_.tolist(), coefficients=weights.round(6).tolist(), cut=.95)


def scores(model, x):
    z = np.column_stack([x, np.ones(len(x))]) @ np.array(model["coefficients"]).T
    p = np.exp(z - z.max(axis=1, keepdims=True))
    return p / p.sum(axis=1, keepdims=True)


def evaluate(model, values, rows, cut):
    result = dict(eligible=0, correct=0, wrong=0, none=0, unwanted=0)
    for z, (_, label) in zip(values, rows):
        best = np.argmax(z)
        pick = model["labels"][best] if z[best] >= cut else "none"
        if label == "none":
            result["none"] += 1
            result["unwanted"] += pick != "none"
        else:
            result["eligible"] += 1
            result["correct"] += pick == label
            result["wrong"] += pick != label and pick != "none"
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("lab", type=Path)
    p.add_argument("--write",action="store_true")
    opts = p.parse_args()
    train, dev = train_data(), cases("development.json") + cases("challenge.json")
    questions = [" ".join(q.casefold().split()).strip(".?!") for q,_ in train + dev]
    assert len(questions)==len(set(questions)), [q for q in set(questions) if questions.count(q)>1]
    print("Rows", len(train), len(dev))
    vectors_all = vectors(opts.lab.resolve(), train + dev)
    model = fit(vectors_all[:len(train)], train)
    z = scores(model, vectors_all[len(train):])
    for cut in (.50, .65, .75, .85, .90, .95, .99):
        print(cut, evaluate(model, z, dev, cut))
    print("Selected", model["cut"])
    if opts.write:
        TARGET.write_text(json.dumps(model, separators=(",",":"))+"\n")


if __name__ == "__main__":
    main()
