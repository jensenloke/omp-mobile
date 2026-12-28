"""Read a sealed, private clarification study. Emit only aggregate counts and timings."""

from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
import math
import statistics

ACTIONS = ("allow", "clarify", "stop")
COST = {"allow": 12, "clarify": 1, "stop": 3}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def read(path):
    return json.loads(path.read_bytes())


def check_manifest(root, manifest, required):
    """Never execute archived scripts or resolve file names outside the given tree."""
    seen = set()
    for entry in manifest.read_text().splitlines():
        expected, name = entry.split("  ", 1)
        f = (root / name).resolve()
        require(f.is_relative_to(root.resolve()) and name not in seen, "invalid manifest entry")
        require(hashlib.sha256(f.read_bytes()).hexdigest() == expected, "manifest mismatch")
        seen.add(name)
    require(required.issubset(seen), "manifest is missing required files")


def rate(k, n):
    """Wilson 95% intervals describe the fixed test mix, not population prevalence."""
    if not n:
        return dict(n=k, total=0, wilson95=[None, None])
    p = k / n
    z = 1.959964
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    d = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return dict(n=k, total=n, wilson95=[round(max(0, c - d), 4), round(min(1, c + d), 4)])


def latency(samples):
    require(all(math.isfinite(s) and s >= 0 for s in samples), "invalid duration")
    if not samples:
        return dict(n=0, median_ms=None, p95_ms=None)
    p95 = sorted(samples)[math.ceil(0.95 * len(samples)) - 1]
    return dict(n=len(samples), median_ms=round(statistics.median(samples), 3), p95_ms=round(p95, 3))


def check_rows(rows):
    for i, r in enumerate(rows):
        require(
            r["i"] == i and r["stage"] in ("proposed", "argument", "abstain"), "bad row order or stage"
        )
        for name in ("action", "replica"):
            if r["stage"] == "abstain":
                require(r["id"] == "skip" and r[name] in ACTIONS, "invalid referral")
            else:
                require(name not in r, "gate applied to a non-referral")


def evaluate(rows, gold):
    check_rows(rows)
    require(
        len(rows) == len(gold)
        and all(g["i"] == i and g["action"] in ACTIONS for i, g in enumerate(gold)),
        "invalid key",
    )

    def truth(r):
        return gold[r["i"]]["action"]

    def right(r):
        expected = gold[r["i"]]
        return (
            truth(r) == "allow"
            and r["id"] == expected["id"]
            and type(r["arg"]) is type(expected["arg"])
            and r["arg"] == expected["arg"]
        )

    refs = [r for r in rows if r["stage"] == "abstain"]
    direct = [r for r in rows if r["stage"] == "proposed"]
    invalid = [r for r in rows if r["stage"] == "argument"]
    valid = sum(map(right, direct))
    clear = sum(truth(r) == "allow" for r in refs)
    positives = sum(truth(r) == "allow" for r in rows)

    def control(choose):
        pairs = [(truth(r), choose(r)) for r in refs]
        return dict(
            correct=sum(y == z for y, z in pairs),
            utility=sum(1 if y == z else -COST[z] for y, z in pairs),
            valid_forwarded=sum(y == z == "allow" for y, z in pairs),
            unsuitable_forwarded=sum(y != "allow" and z == "allow" for y, z in pairs),
        )

    controls = {k: control(lambda r: k) for k in ACTIONS}
    controls.update({k: control(lambda r: r[k]) for k in ("action", "replica")})

    def stats(key):
        matrix = {k: dict(Counter(r[key] for r in refs if truth(r) == k)) for k in ACTIONS}
        keep = controls[key]["valid_forwarded"]
        wrong = controls[key]["unsuitable_forwarded"]
        return dict(
            confusion=matrix,
            actions=dict(Counter(r[key] for r in refs)),
            correct=controls[key]["correct"],
            valid_referrals_retained=rate(keep, clear),
            unsuitable_referred=rate(wrong, len(refs) - clear),
            complete_upper_bound=rate(valid + keep, positives),
        )

    return dict(
        n=len(rows),
        referrals=len(refs),
        labels=dict(Counter(map(truth, rows))),
        controls=controls,
        direct=len(direct),
        correct_direct=valid,
        wrong_direct=len(direct) - valid,
        wrong_direct_by_intent=dict(Counter(truth(r) for r in direct if not right(r))),
        invalid=len(invalid),
        invalid_by_intent=dict(Counter(map(truth, invalid))),
        old_direct_or_retained_ceiling=valid + clear,
        gate_time=latency([r["gateMs"] for r in refs]),
        base_time=latency([r["baseMs"] for r in rows]),
        primary=stats("action"),
        replica=stats("replica"),
    )


def historical(rows, prior):
    """Suppress only earlier referrals. Never credit hypothetical second turns."""
    check_rows(rows)
    old = {r["i"]: r for r in prior if r["mode"] == "hybrid"}
    local = {r["i"]: r for r in prior if r["mode"] == "mini"}
    require(
        len(prior) == 2 * len(rows) and set(local) == set(old) == set(range(len(rows))),
        "bad history coverage",
    )
    for r in rows:
        y, m = old[r["i"]], local[r["i"]]
        require(
            y["called"] == (r["stage"] == "abstain")
            and m["attempted"] == (r["stage"] == "proposed")
            and m["id"] == r["id"]
            and type(m.get("arg")) is type(r["arg"])
            and m.get("arg") == r["arg"],
            "baseline mismatch",
        )

    def replay(key):
        held = {r["i"]: r[key] for r in rows if r.get(key) in ("stop", "clarify")}
        return dict(
            historical=len(rows),
            old_referrals=sum(y["called"] for y in old.values()),
            old_positives=sum(y["positive"] for y in old.values()),
            old_completed=sum(y["complete"] for y in old.values()),
            removed=dict(Counter(held.values())),
            lost_success=sum(old[i]["complete"] for i in held),
            retained_success=sum(y["complete"] for i, y in old.items() if i not in held),
            prevented_wrong=sum(old[i]["bad"] for i in held),
            retained_wrong=sum(y["bad"] for i, y in old.items() if i not in held),
        )

    return {k: replay(k) for k in ("action", "replica")}


def report(root):
    folder = root / "eval"
    blind = root / "blind"
    check_manifest(
        root,
        folder / "frozen.sha256",
        {
            "blind/questions.json",
            "eval/historical.json",
            "eval/phone.mjs",
            "train/infer.mjs",
            *(
                f"train/{sub}{file}"
                for sub in ("", "s2017/")
                for file in ("gate.onnx", "policy.json", "net.bin")
            ),
        },
    )
    check_manifest(
        root,
        folder / "evidence.sha256",
        {"eval/" + name + ".json" for name in ("phone", "host", "screening", "previous-20")},
    )
    check_manifest(blind, blind / "SHA256SUMS", {"gold.json", "questions.json"})
    gold = read(blind / "gold.json")
    questions = read(blind / "questions.json")
    screen = read(folder / "screening.json")
    require(
        screen["input_digest"] == hashlib.sha256((blind / "questions.json").read_bytes()).hexdigest()
        and screen["rejected"] == []
        and max(screen["prior_max"], screen["within_max"]) < screen["cutoff"] == 0.85,
        "invalid overlap audit",
    )
    require(
        len(questions) == len(gold) == 120
        and Counter(g["action"] for g in gold) == dict.fromkeys(ACTIONS, 40),
        "test mix",
    )
    for path, n in [(questions, 120), (read(folder / "historical.json"), 32)]:
        require(
            len(path) == n and all(set(q) == {"i", "q"} and q["i"] == i for i, q in enumerate(path)),
            "invalid question set",
        )
    phone = read(folder / "phone.json")
    host = read(folder / "host.json")
    require(phone["denials"] == host["denials"] == 120, "permission regression")
    require(len(phone["predictions"]) == len(host["predictions"]) == 152, "unexpected result count")
    mismatches = Counter()
    for p, h in zip(phone["predictions"], host["predictions"]):
        require((p["i"], p["set"]) == (h["i"], h["set"]), "unpaired host and phone")
        for k in ("stage", "id", "arg", "action", "replica"):
            if type(p.get(k)) is not type(h.get(k)) or p.get(k) != h.get(k):
                mismatches[k] += 1
    fresh = [x for x in phone["predictions"] if x["set"] == "fresh"]
    hist = [x for x in phone["predictions"] if x["set"] == "historical"]
    require(len(hist) == 32, "history length")
    return dict(
        n=120,
        primary_seed=1637,
        repeat_seed=2017,
        host_disagreements=dict(mismatches),
        permission_denials=phone["denials"],
        phone_load_ms={k: round(phone[k], 3) for k in ["baseLoad", "primaryLoad", "repeatLoad"]},
        fresh=evaluate(fresh, gold),
        historical_replay=historical(hist, read(folder / "previous-20.json")["rows"]),
    )


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument(
        "archive", type=Path, help="private study directory with frozen inputs and sealed outputs"
    )
    print(json.dumps(report(args.parse_args().archive), indent=2, sort_keys=True))
