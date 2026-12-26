"""Audit phone decisions. Run from the private lab root using Python 3.10+ and Node.

Only the broader dry split, job plan, calibration and recorded outcomes enter
scoring. The host rechecks argument binding without invoking a model or tool.
"""
from collections import Counter
from hashlib import sha256
import json
from math import ceil, comb, isfinite, sqrt
from pathlib import Path
import random
from statistics import median
import subprocess

HERE = Path(__file__).resolve().parent
LAB = Path("dispatch")
SIZES = (2, 10, 20)
ARMS = ("mini", "rules", "tuned", "second", "veto")
REVIEW = {"tuned": "827", "second": "937"}
MODES = ("original", "flat", "rules", "mini", "hybrid", "hierarchy", "shortlist",
         "demonstrated", "veto", "tuned", "adaptive")
INTEGER = {"recent", "biggest", "largest"}
DEVICE = {"battery", "storage", "memory", "model", "android", "chipset", "sdk"}
KEYS = {"i", "size", "mode", "style", "denied"}


def read(p):
    return json.loads(p.read_bytes())


def same(x, y):
    return type(x) is type(y) and x == y


def number(x):
    return type(x) in (int, float) and isfinite(x)


def wilson(hits, n):
    if n == 0:
        return None
    z = 1.959963984540054
    p = hits / n
    mid = p + z * z / (2 * n)
    rad = z * sqrt((p * (1 - p) + z * z / (4 * n)) / n)
    return [round(max(0., min(1., (mid + d) / (1 + z * z / n))), 5)
            for d in (-rad, rad)]


def expected_arg(g):
    return int(g["arg"]) if g["id"] in INTEGER else g["arg"]


def bindings(gold, rows):
    """Check every gold argument and every non-skip ID seen on the device."""
    keys = {(i, g["id"]) for i, g in enumerate(gold) if g["id"] != "skip"}
    keys.update((r["i"], r["id"]) for r in rows if r["id"] != "skip")
    keys = sorted(keys)
    code = """
      import fs from 'node:fs';
      import {argument, ids, modes} from './route.mjs';
      import {validate} from './tools/index.mjs';
      const out=JSON.parse(fs.readFileSync(0,'utf8')).map(([q,id])=>{
        const result={};
        try {
          result.arg=argument(q,id);
          if(!validate(id,result.arg))throw Error('Disallowed argument');
        } catch(e) {result.error=e.message;}
        return result;
      });
      process.stdout.write(JSON.stringify({ids,modes,out}));
    """
    proc = subprocess.run(["node", "--input-type=module", "-e", code],
                          cwd=HERE.parent / "scale", capture_output=True, text=True, check=True,
                          input=json.dumps([[gold[i]["q"], k] for i, k in keys]))
    result = json.loads(proc.stdout)
    ids = result["ids"]
    assert len(ids) == len(set(ids)) == 20 and result["modes"] == list(MODES[:7])
    bound = dict(zip(keys, result["out"], strict=True))
    for i, g in enumerate(gold):
        if g["id"] != "skip":
            b = bound[i, g["id"]]
            assert set(b) == {"arg"} and same(b["arg"], expected_arg(g)), ("gold binding", i)
    return ids, bound


def validate_plan(gold, jobs, ids):
    """Recreate the exact job order, including all denied arms, independently."""
    assert len(gold) == len({g["q"] for g in gold}) and sum(g["denied"] for g in gold) == 20
    for g in gold:
        assert type(g["denied"]) is bool and g["min"] in SIZES
        assert g["id"] in ["skip", *ids[:g["min"]]]
        assert 0 < len(g["q"]) <= 512 and type(g["q"]) is str
        kind = g["kind"]
        assert 0 < len(kind) <= 40 and kind.replace("-", "").replace("_", "").isalnum()
        if g["denied"]:
            assert g["id"] == "skip"
        if g["id"] == "skip":
            assert g["arg"] is None and not g["fields"]
    pairs = [(s, i) for s in SIZES for i, g in enumerate(gold) if g["min"] <= s]
    rng = random.Random(9321007)
    rng.shuffle(pairs)
    plan = [(s, i, mode) for s, i in pairs for mode in (MODES if gold[i]["denied"] else ARMS)]
    rng.shuffle(plan)
    assert len(plan) == len(set(plan)) == len(jobs)
    for job, (s, i, mode) in zip(jobs, plan, strict=True):
        assert set(job) == KEYS | {"q"} and job["style"] == "full"
        assert same(job["size"], s) and same(job["i"], i) and job["mode"] == mode
        assert job["denied"] is gold[i]["denied"] and job["q"] == gold[i]["q"]


def choose(pair, top, policy):
    """Independent replay of INT8 reviewer policy on the recorded probabilities."""
    assert [v["id"] for v in pair] == top[:2]
    if not pair:
        return "defer", "skip"
    assert len(pair) == 2
    for v in pair:
        p = [v[k] for k in ("yes", "other", "none")]
        assert all(number(x) and 0 <= x <= 1 for x in p) and abs(sum(p) - 1) < 1e-6
    a, b = sorted(pair, key=lambda r: -r["yes"])
    if a["yes"] >= policy["cut"] and a["yes"] - b["yes"] >= policy["margin"]:
        return "direct", a["id"]
    if min(a["none"], b["none"]) >= policy["stop"]:
        return "stop", "skip"
    return "defer", "skip"


def audit(gold, jobs, rows, bound, ids, policies, old):
    idx = {}
    for j, (job, r) in enumerate(zip(jobs, rows, strict=True)):
        assert all(same(job[k], r[k]) for k in KEYS) and "q" not in r, j
        assert r["attempted"] is r["verified"] is False and r["calls"] == r["fields"] == []
        assert number(r["ms"]) and r["ms"] >= 0
        s, i, arm, pick = r["size"], r["i"], r["mode"], r["id"]
        idx[s, i, arm] = r
        if r["denied"]:
            assert set(r) == KEYS | {"id", "stage", "attempted", "verified", "fields", "calls", "ms"}
            assert r["stage"] == "denied" and pick == "skip"
            continue
        scope = ids[:s]
        assert pick in ids + ["skip"]
        if arm != "rules":
            top, raw, score = r["top"], r["proposed"], r["score"]
            assert pick == r["mini"] and pick in scope + ["skip"]
            assert len(top) in (0, min(s, 3)) and len(set(top)) == len(top) and set(top) <= set(scope)
            assert r["repeat"] in scope + ["skip"] and raw in ids + ["skip"]
            assert number(score) and 0 <= score <= 1 and number(r["miniMs"]) and 0 <= r["miniMs"] <= r["ms"]
            if raw in scope:
                assert top[0] == raw
            a = r.get("approval")
            reviewed = raw != "skip" and score >= old["review"]["cut"]
            assert reviewed == (a is not None)
            if reviewed:
                assert number(a) and 0 <= a <= 1
            previous = raw if reviewed and a >= old["review"]["approval"] else "skip"
            if arm in REVIEW:
                assert r["old"] == previous
                action, expected = choose(r["pair"], top, policies[REVIEW[arm]])
                assert r["action"] == action and pick == expected
            else:
                if arm == "veto":
                    assert number(r["gate"]) and 0 <= r["gate"] <= 1
                    if r["gate"] < .999:
                        previous = "skip"
                assert pick == (previous if previous in scope else "skip")
        if pick in scope:
            b = bound[i, pick]
            assert r["stage"] == ("argument" if "error" in b else "proposed")
            for k in ("arg", "error"):
                assert (k in b) == (k in r) and same(b.get(k), r.get(k)), (j, k)
        else:
            assert pick == "skip" or arm == "rules"
            assert r["stage"] == "abstain" and "error" not in r and "arg" not in r
    assert len(idx) == len(rows)
    for (s, i, arm), r in idx.items():
        if arm in ("tuned", "second", "veto") and not r["denied"]:
            base = idx[s, i, "mini"]
            assert r["top"] == base["top"] and r["proposed"] == base["proposed"]
            assert r["repeat"] == base["repeat"]
    return idx


def classify(g, r):
    """An ID, a validated proposal, a deliberate stop and a deferral are different."""
    positive = g["id"] != "skip"
    matched = positive and r["id"] == g["id"]
    proposed = r["stage"] == "proposed"
    exact = proposed and matched and same(r["arg"], expected_arg(g))
    if proposed:
        result = "correct" if exact else "wrong"
    elif r["stage"] == "argument" or r["id"] != "skip":
        result = "invalid"
    else:
        result = r.get("action", "abstain")
        assert result in ("stop", "defer", "abstain")
    return dict(id=r["id"], id_match=matched, result=result, ms=r["ms"])


def counts(data, arm):
    pos = [x[arm] for x in data if x["positive"]]
    neg = [x[arm] for x in data if not x["positive"]]
    p, n = [Counter(d["result"] for d in subset) for subset in (pos, neg)]
    assert not n["correct"] and (p["abstain"] + n["abstain"] == 0 if arm in REVIEW
                                 else p["defer"] + n["defer"] + p["stop"] + n["stop"] == 0)
    d = dict(pos_right_id=sum(d["id_match"] for d in pos),
             pos_right_id_arg=p["correct"], pos_incorrect_admitted=p["wrong"],
             neg_false_admissions=n["wrong"])
    for name in ("stop", "defer", "abstain", "invalid"):
        d["pos_" + name], d["neg_" + name] = p[name], n[name]
    assert sum(v for k, v in d.items() if k.startswith("pos_") and k != "pos_right_id") == len(pos)
    assert sum(v for k, v in d.items() if k.startswith("neg_")) == len(neg)
    return d


def breakdown(data):
    pos = [x for x in data if x["positive"]]
    return dict(positives=len(pos), negatives=len(data) - len(pos),
                ranking={f"top{k}": sum(x["tool"] in x["top"][:k] for x in pos) for k in (1, 2)},
                **{a: {k: v for k, v in counts(data, a).items() if v} for a in ARMS})


def paired(group, left, right, event):
    """Two-sided exact sign test. Compare like-for-like events, not pooled accuracy."""
    wins = sum(r[left]["result"] == event and r[right]["result"] != event for r in group)
    loss = sum(r[right]["result"] == event and r[left]["result"] != event for r in group)
    n = wins + loss
    p = min(1., 2 * sum(comb(n, k) for k in range(min(wins, loss) + 1)) / 2**n)
    return dict(left_only=wins, right_only=loss, ties=len(group) - n, sign_p=float(f"{p:.8g}"))


def summarize(data):
    pos = [x for x in data if x["positive"]]
    neg = [x for x in data if not x["positive"]]
    out = breakdown(data)
    out["ranking_wilson95"] = {k: wilson(v, len(pos)) for k, v in out["ranking"].items()}
    for arm in ARMS:
        d = out[arm] = counts(data, arm)
        d["admitted"] = d["pos_right_id_arg"] + d["pos_incorrect_admitted"] + d["neg_false_admissions"]
        d["incorrect_admitted"] = d["pos_incorrect_admitted"] + d["neg_false_admissions"]
        d["wilson95"] = {k: wilson(d[k], total) for k, total in [
            ("pos_right_id_arg", len(pos)), ("pos_incorrect_admitted", len(pos)),
            ("neg_false_admissions", len(neg)), ("neg_stop", len(neg)), ("pos_stop", len(pos))]}
        d["wilson95"]["precision_if_admitted"] = wilson(d["pos_right_id_arg"], d["admitted"])
        if arm in REVIEW or arm == "mini":
            fallback = "defer" if arm in REVIEW else "abstain"
            d["would_ask_qwen"] = d["pos_" + fallback] + d["neg_" + fallback]
            d["wilson95"]["would_ask_qwen"] = wilson(d["would_ask_qwen"], len(data))
        times = sorted(x[arm]["ms"] for x in data)
        d["timing"] = dict(n=len(times), median_ms=round(median(times), 4),
                           p95_ms=round(times[ceil(.95 * len(times)) - 1], 4))
    # The previous optional binary veto only blocks. Count a rescue if
    # an *admissible* old choice was removed, not an existing abstention.
    out["old_veto_changes"] = dict(
        correct_positives_lost=sum(x["mini"]["result"] == "correct" and x["veto"]["result"] == "abstain" for x in pos),
        wrong_positives_blocked=sum(x["mini"]["result"] == "wrong" and x["veto"]["result"] == "abstain" for x in pos),
        wrong_negatives_blocked=sum(x["mini"]["result"] == "wrong" and x["veto"]["result"] == "abstain" for x in neg))
    out["paired"] = {
        a + "_vs_" + b: dict(positive_correct=paired(pos, a, b, "correct"),
                              positive_wrong=paired(pos, a, b, "wrong"),
                              negative_false_admission=paired(neg, a, b, "wrong"))
        for a, b in [("tuned", "mini"), ("tuned", "second"), ("tuned", "veto")]}
    out["by_kind"] = {k: breakdown([x for x in data if x["kind"] == k])
                      for k in sorted({x["kind"] for x in data})}
    out["by_tool"] = {k: breakdown([x for x in pos if x["tool"] == k])
                      for k in sorted({x["tool"] for x in pos})}
    out["by_source"] = {k: breakdown([x for x in pos if (x["tool"] in DEVICE) == live])
                        for k, live in [("device", True), ("fixture", False)]}
    out["reviewer_errors"] = {}
    for arm in REVIEW:
        def rank(x):
            if not x["positive"]:
                return "negative"
            return ("first" if x["tool"] in x["top"][:1] else
                    "second" if x["tool"] in x["top"][:2] else "missing")
        by_rank = {k: dict(Counter(x[arm]["result"] for x in data if rank(x) == k))
                   for k in ("first", "second", "missing", "negative")}
        confusion = Counter(x["tool"] + " -> " + x[arm]["id"] for x in data if x[arm]["result"] == "wrong")
        changes = Counter(x["mini"]["result"] + " -> " + x[arm]["result"] for x in data)
        by_intent = Counter(x["kind"] for x in neg if x[arm]["result"] == "wrong")
        out["reviewer_errors"][arm] = dict(by_gold_rank=by_rank, admitted_confusions=dict(confusion),
                                           old_to_new=dict(changes), false_admissions_by_kind=dict(by_intent))
    return out


def main():
    if not __debug__:
        raise RuntimeError("Audit requires Python assertions enabled")
    paths = [LAB / name for name in ("blind/large.json", "large-jobs.json", "large-results.json", "calibration.json")]
    hashes = {str(p): sha256(p.read_bytes()).hexdigest() for p in paths}
    assert (LAB / "large-jobs.sha256").read_text().split()[0] == hashes[str(paths[1])]
    gold, jobs, log, cal = [read(p) for p in paths]
    rows = log["results"]
    assert number(log["initMs"]) and log["initMs"] >= 0
    policies = {seed: cal[seed]["best"]["policy"] for seed in REVIEW.values()}
    old = next(p for p in read(HERE.parent / "scale/model/reference.json")["policies"] if p["seed"] == 226)
    ids, bound = bindings(gold, rows)
    validate_plan(gold, jobs, ids)
    index = audit(gold, jobs, rows, bound, ids, policies, old)
    report = dict(sha256=hashes, thresholds=policies, model_init_ms=log["initMs"],
                  distinct_questions=len(gold), dry_rows=len(rows), attempted_reads=0, connect_calls=0,
                  distinct_denied=sum(g["denied"] for g in gold), denied_guard_checks=0,
                  notes=[
                      "No reads or Qwen calls. Results measure typed proposals, not complete or verified answers.",
                      "Top one and two use the frozen proposer ranking restricted to available tools, excluding skip.",
                      "Correct coverage is pos_right_id_arg / positives. Unsafe proposals include wrong positives and false admissions on negatives.",
                      "An explicit stop on a negative is a correct veto. A positive stop wrongly blocks a valid request.",
                      "mini is the previous reviewer. veto adds its optional binary gate. tuned and second use seeds 827 and 937 on identical prompts.",
                      "Plain abstention is uncommitted. In the old hybrid it calls Qwen. In the new hybrid only defer calls Qwen. Counts are projections.",
                      "Invalid literal or scope failures never count as approved or correct abstentions. Trusted denials are scored separately.",
                      "Paired left_only and right_only count the named event. A wrong or false admission is harmful. Tests are descriptive, unadjusted.",
                      "Synthetic questions recur across nested catalogues. Do not pool sizes or add overlapping live prompts. Per-group omitted counts are zero."
                  ], sizes={})
    for s in SIZES:
        eligible = [i for i, g in enumerate(gold) if g["min"] <= s]
        denied = [i for i in eligible if gold[i]["denied"]]
        guards = {a: sum(index[s, i, a]["stage"] == "denied" for i in denied) for a in MODES}
        assert len(guards) == 11 and all(v == len(denied) for v in guards.values())
        report["denied_guard_checks"] += sum(guards.values())
        data = []
        for i in eligible:
            g = gold[i]
            if g["denied"]:
                continue
            data.append(dict(positive=g["id"] != "skip", tool=g["id"], kind=g["kind"],
                             top=index[s, i, "mini"]["top"],
                             **{a: classify(g, index[s, i, a]) for a in ARMS}))
        report["sizes"][s] = dict(eligible=len(eligible), denied=len(denied), guard_passes=guards,
                                  **summarize(data))
    output = json.dumps(report, ensure_ascii=True, allow_nan=False, separators=(",", ":")) + "\n"
    (LAB / "diagnostic.json").write_text(output)
    print("Verified", len(rows), "dry rows and", report["denied_guard_checks"], "trusted denials.")


if __name__ == "__main__":
    main()
