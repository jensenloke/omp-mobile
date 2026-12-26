"""Run from the private lab root with Python 3.10+ and Node. No inference or reads.

    python3 /path/to/experiments/router/scale/diagnostic.py

Read only private scale/{large-jobs,large-results,blind/large}.json. Write only
scale/diagnostic.json, an aggregate report. Never load the reserve or live logs.
"""
from collections import Counter
import hashlib
import json
from math import ceil, comb, isfinite, sqrt
from pathlib import Path
from statistics import median
import subprocess

HERE = Path(__file__).resolve().parent
LAB = Path("scale")
SIZES = (2, 10, 20)
ARMS = ("rules", "mini", "repeat", "proposer_only")
INTEGER = {"biggest", "recent", "largest"}
DEVICE = {"battery", "storage", "memory", "model", "android", "chipset", "sdk"}
MINI_KEYS = {"mini", "repeat", "top", "score", "proposed", "lead", "approval"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def same(a, b):
    return type(a) is type(b) and a == b


def wilson(hits, n):
    if not n:
        return None
    z = 1.959963984540054
    p = hits / n
    center = p + z * z / (2 * n)
    radius = z * sqrt((p * (1 - p) + z * z / (4 * n)) / n)
    return [round(max(0., min(1., (center + d) / (1 + z * z / n))), 5)
            for d in (-radius, radius)]


def timings(values):
    xs = sorted(values)
    return dict(n=len(xs), median_ms=round(median(xs), 5),
                p95_ms=round(xs[ceil(.95 * len(xs)) - 1], 5))


def replay(gold, rows):
    """Replay the same pure JS binding/allowlist, never trial() or execute().

    Only primary and rules have actual phone binding logs. Sensitivity outputs
    are post-policy IDs. Reconstruct their argument checks on the host and
    cross-check the replay on *all* observed primary/rules choices first.
    """
    needed = {(i, g["id"]) for i, g in enumerate(gold) if g["id"] != "skip"}
    for r in rows:
        for field in ("id", "repeat", "lead"):
            if r.get(field, "skip") != "skip":
                needed.add((r["i"], r[field]))
    pairs = sorted(needed)
    code = """
        import fs from 'node:fs';
        import {argument, ids, modes} from './route.mjs';
        import {validate} from './tools/index.mjs';
        const out=JSON.parse(fs.readFileSync(0,'utf8')).map(([q,id])=>{
          try {
            const arg=argument(q,id);
            if(validate(id,arg)) return {stage:'proposed',arg};
          } catch {}
          return {stage:'argument'};
        });
        process.stdout.write(JSON.stringify({ids,modes,out}));
    """
    data = json.dumps([[gold[i]["q"], action] for i, action in pairs])
    js = subprocess.run(["node", "--input-type=module", "-e", code], cwd=HERE,
                        input=data, text=True, capture_output=True, check=True)
    ans = json.loads(js.stdout)
    binding = dict(zip(pairs, ans["out"], strict=True))
    for i, g in enumerate(gold):
        if g["id"] != "skip":
            b = binding[i, g["id"]]
            expected = int(g["arg"]) if g["id"] in INTEGER else g["arg"]
            assert b["stage"] == "proposed" and same(b["arg"], expected)
    return ans["ids"], ans["modes"], binding


def inspect(rows, gold, jobs, ids, modes, policy):
    """Require a complete dry run and audit policy thresholds independently."""
    assert len(ids) == len(set(ids)) == 20 and len(set(modes)) == len(modes) == 7
    wanted = {(s, i) for s in SIZES for i, g in enumerate(gold) if g["min"] <= s}
    assert len(jobs) == len(wanted) == 430 and len(gold) == 250
    it = iter(rows)
    index = {}
    for job in jobs:
        s, i = job["size"], job["i"]
        wanted.remove((s, i))
        g = gold[i]
        assert job["q"] == g["q"] and job["denied"] is g["denied"]
        assert job["mode"] == "mini" and job["style"] == "full"
        assert g["id"] == "skip" or g["id"] in ids[:s]
        assert g["kind"].replace("-", "").isalpha()
        for mode in (modes if g["denied"] else ("mini", "rules")):
            r = next(it)
            assert (r["size"], r["i"], r["mode"]) == (s, i, mode)
            assert r["style"] == "full" and r["denied"] is g["denied"]
            assert r["attempted"] is r["verified"] is False
            assert r["calls"] == [] and r["fields"] == [] and isfinite(r["ms"]) and r["ms"] >= 0
            index[s, i, mode] = r
            if g["denied"]:
                assert r["stage"] == "denied" and r["id"] == g["id"] == "skip"
                assert not MINI_KEYS.intersection(r) and "error" not in r and "arg" not in r
                continue
            if mode == "rules":
                assert not MINI_KEYS.intersection(r)
                continue
            assert MINI_KEYS.issubset(r)
            top, raw, score, approval = r["top"], r["proposed"], r["score"], r["approval"]
            assert len(top) == len(set(top)) and len(top) in (0, min(3, s))
            assert set(top) <= set(ids[:s]) and 0 <= score <= 1
            assert raw in ids + ["skip"] and r["repeat"] in ids[:s] + ["skip"]
            if raw in ids[:s]:
                assert top[0] == raw
            reviewed = raw != "skip" and score >= policy["review"]["cut"]
            assert reviewed == (approval is not None)
            if reviewed:
                assert 0 <= approval <= 1
            passed = reviewed and approval >= policy["review"]["approval"]
            assert r["id"] == r["mini"] == (raw if passed and raw in ids[:s] else "skip")
            # 'lead' is not availability-filtered in route.mjs. Apply that
            # filter when scoring it, after the calibrated proposer cutoff.
            assert r["lead"] == (raw if score >= policy["proposer"]["cut"] else "skip")
    assert not wanted and next(it, None) is None and len(index) == len(rows)
    return index


def decision(g, selected, stage, arg, error=False):
    positive = g["id"] != "skip"
    need = int(g["arg"]) if g["id"] in INTEGER else g["arg"]
    valid = stage == "proposed" and not error and selected != "skip"
    abstain = stage == "abstain" and not error and selected == "skip"
    exact_id = positive and selected == g["id"]
    exact = valid and exact_id and same(arg, need)
    return dict(choice=selected, selected=selected != "skip", admitted=valid,
                id_match=exact_id, exact=exact, wrong=valid and not exact,
                abstain=abstain, invalid=not valid and not abstain,
                success=exact if positive else abstain)


def item(i, g, s, index, ids, binding, policy):
    m = index[s, i, "mini"]
    result = {"gold": g, "top": m["top"], "timings": {}}
    for arm in ("rules", "mini"):
        r = index[s, i, arm]
        selected = r["id"]
        if selected in ids[:s]:
            b = binding[i, selected]
            assert r["stage"] == b["stage"]
            if b["stage"] == "proposed":
                assert "error" not in r and "arg" in r and same(r["arg"], b["arg"])
        else:
            assert r["stage"] in ("abstain", "decision")
        result[arm] = decision(g, selected, r["stage"], r.get("arg"), "error" in r)
        result["timings"][arm] = r["ms"]
    for arm, key in (("repeat", "repeat"), ("proposer_only", "lead")):
        selected = m[key] if m[key] in ids[:s] else "skip"
        b = binding[i, selected] if selected != "skip" else dict(stage="abstain")
        result[arm] = decision(g, selected, b["stage"], b.get("arg"))
    if not m["top"]:
        gate = "no_ranking"
    elif m["proposed"] == "skip":
        gate = "raw_skip"
    elif m["approval"] is None:
        gate = "below_proposal_cut"
    elif m["approval"] < policy["review"]["approval"]:
        gate = "review_rejected"
    elif m["proposed"] not in ids[:s]:
        gate = "unavailable"
    else:
        gate = "selected"
    result["gate"] = gate
    result["raw"] = m["proposed"]
    return result


def score(data, arm):
    pos = [x[arm] for x in data if x["gold"]["id"] != "skip"]
    neg = [x[arm] for x in data if x["gold"]["id"] == "skip"]
    def n(rows, key):
        return sum(x[key] for x in rows)
    return {
        "selected": n(pos + neg, "selected"), "admitted": n(pos + neg, "admitted"),
        "incorrect_admitted": n(pos + neg, "wrong"),
        "pos_selected": n(pos, "selected"), "pos_right_id": n(pos, "id_match"),
        "pos_right_id_arg": n(pos, "exact"), "pos_incorrect_admitted": n(pos, "wrong"),
        "pos_abstain": n(pos, "abstain"), "pos_invalid": n(pos, "invalid"),
        "neg_selected": n(neg, "selected"), "neg_false_admissions": n(neg, "admitted"),
        "neg_clean_abstentions": n(neg, "abstain"), "neg_invalid": n(neg, "invalid")
    }


def ranking(pos):
    return {"top1": sum(x["gold"]["id"] in x["top"][:1] for x in pos),
            "top3": sum(x["gold"]["id"] in x["top"] for x in pos)}


def paired(data, a, b):
    win = sum(x[a]["success"] and not x[b]["success"] for x in data)
    loss = sum(x[b]["success"] and not x[a]["success"] for x in data)
    n = win + loss
    tail = sum(comb(n, k) for k in range(min(win, loss) + 1))
    return dict(wins=win, losses=loss, ties=len(data)-n, sign_p=min(1., 2 * tail / 2**n))


def group(data):
    """Compact stratum table. Omit zero arm counts, never omit denominators."""
    pos = [x for x in data if x["gold"]["id"] != "skip"]
    out = dict(positives=len(pos), negatives=len(data)-len(pos), **ranking(pos))
    for arm in ARMS:
        out[arm] = {k: v for k, v in score(data, arm).items() if v}
    return out


def breakdown(data, key):
    return {k: group([x for x in data if key(x["gold"]) == k]) for k in sorted({key(x["gold"]) for x in data})}


def summarize(data):
    pos = [x for x in data if x["gold"]["id"] != "skip"]
    neg = [x for x in data if x["gold"]["id"] == "skip"]
    rank = ranking(pos)
    out = dict(positives=len(pos), negatives=len(neg), ranking=rank)
    out["ranking_wilson95"] = {k: wilson(v, len(pos)) for k, v in rank.items()}
    for arm in ARMS:
        c = score(data, arm)
        assert c["pos_right_id_arg"] + c["pos_incorrect_admitted"] + c["pos_abstain"] + c["pos_invalid"] == len(pos)
        assert c["neg_false_admissions"] + c["neg_clean_abstentions"] + c["neg_invalid"] == len(neg)
        c["wilson95"] = {k: wilson(c[k], n) for k, n in [
            ("pos_right_id_arg", len(pos)), ("neg_false_admissions", len(neg)),
            ("neg_clean_abstentions", len(neg)), ("admitted", len(data))]}
        if arm in ("rules", "mini"):
            c["timing"] = timings([x["timings"][arm] for x in data])
        out[arm] = c
    parts = {"positive": pos, "negative": neg}
    out["primary_gate"] = {k: dict(Counter(x["gate"] for x in xs)) for k, xs in parts.items()}
    out["policy_before_review"] = {}
    for k, xs in parts.items():
        reviewed = [x for x in xs if x["gate"] in ("review_rejected", "unavailable", "selected")]
        out["policy_before_review"][k] = {
            "reviewed": len(reviewed), "correct_id_reviewed": sum(x["raw"] == x["gold"]["id"] for x in reviewed),
            "correct_id_rejected": sum(x["gate"] == "review_rejected" and x["raw"] == x["gold"]["id"] for x in reviewed)}
    out["paired"] = {f"mini_vs_{b}": {k: paired(xs, "mini", b) for k, xs in parts.items()}
                     for b in ("rules", "repeat", "proposer_only")}
    out["seed_id_agreement"] = sum(x["mini"]["choice"] == x["repeat"]["choice"] for x in data)
    out["by_kind"] = breakdown(data, lambda g: g["kind"])
    out["by_min"] = breakdown(data, lambda g: g["min"])
    out["by_source"] = breakdown(pos, lambda g: "device" if g["id"] in DEVICE else "fixture")
    out["by_argument"] = breakdown(pos, lambda g: "none" if g["arg"] is None else
                                   "integer" if g["id"] in INTEGER else "string")
    out["by_tool"] = breakdown(pos, lambda g: g["id"])
    return out


def main():
    if not __debug__:
        raise RuntimeError("Keep Python assertions enabled for audit checks")
    inputs = [LAB / x for x in ("blind/large.json", "large-jobs.json", "large-results.json")]
    gold, jobs, log = map(load, inputs)
    assert sha(inputs[0]) == "9a0d1a897477d12a23a94c8b696080955fe9fc14df87db3e901b09b6e625a2fe"
    assert sha(inputs[1]) == "34898f0e697f9d447c4be0be66cb270bfebfa5cc02791087dbd52dbc4909c34a"
    rows = log["results"]
    ids, modes, binding = replay(gold, rows)
    policies = {p["seed"]: p for p in load(HERE / "model/reference.json")["policies"]}
    policy = policies[226]
    index = inspect(rows, gold, jobs, ids, modes, policy)
    report = {
        "sha256": {str(p): sha(p) for p in inputs},
        "notes": [
            "Synthetic dry routing. No tool reads, Connect requests, rendered answers or field verification.",
            "The 26-question live subset overlaps this set. Catalogs are nested. Never pool these trials.",
            "Only rules and mini (seed 226) are logged dry decisions. A selection precedes argument checks.",
            "Admitted means stage proposed with an allowed typed argument. Negative admissions are potential reads.",
            "repeat (473) and proposer_only (226) replay the logged policy choices through the same binder on the host.",
            "The calibrated proposer_only cutoff is 1.01. It is distinct from the primary review-entry cutoff.",
            "Ranking ignores skip and confidence. Top3 means all available candidates when only two exist.",
            "Denials are trusted context before inference and excluded from positive and semantic negative counts.",
            "Times exclude model initialization and execution. Mini timings include both seeds. P95 is nearest rank.",
            "Wilson bounds and paired two-sided exact sign tests are descriptive. Paired ties include shared misses.",
            "Within by_* sections omitted arm counts equal zero. Breakdowns overlap and must not be summed."
        ],
        "thresholds": {seed: {"review": p["review"]["cut"], "approval": p["review"]["approval"],
                              "proposer_only": p["proposer"]["cut"]} for seed, p in policies.items()},
        "model_init_ms": log["initMs"], "dry_rows": len(rows), "attempted_reads": 0, "connect_calls": 0,
        "distinct_denied": sum(g["denied"] for g in gold), "denied_guard_checks": 0, "sizes": {}
    }
    for s in SIZES:
        eligible = [i for i, g in enumerate(gold) if g["min"] <= s]
        denied = [i for i in eligible if gold[i]["denied"]]
        data = [item(i, gold[i], s, index, ids, binding, policy) for i in eligible if not gold[i]["denied"]]
        guards = {m: sum(index[s, i, m]["stage"] == "denied" for i in denied) for m in modes}
        report["denied_guard_checks"] += sum(guards.values())
        report["sizes"][s] = dict(eligible=len(eligible), denied=len(denied),
                                  guard_passes=guards, **summarize(data))
    (LAB / "diagnostic.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
