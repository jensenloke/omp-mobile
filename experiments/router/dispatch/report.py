"""Compile an offline HTML report. Only precomputed aggregates are inputs."""
import argparse
import json
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
LAB = Path("dispatch")
ARMS = ("original", "flat", "rules", "mini", "hybrid", "hierarchy", "shortlist",
        "demonstrated", "veto", "tuned", "adaptive")
COUNT = {"2": 10, "10": 20, "20": 32}
TOTAL = sum(COUNT.values()) * len(ARMS)


def read(root, key):
    return json.loads((root / (key + ".json")).read_text(encoding="utf-8"))


def keep(obj, keys):
    return {key: obj[key] for key in keys.split() if key in obj}


def compile_report(partial=False):
    live = read(LAB, "summary")
    dry = read(LAB, "diagnostic")
    logs = read(LAB, "telemetry")
    calibration = read(SOURCE, "calibration")
    train = read(SOURCE, "training")
    n = live["observations"]
    if not (0 <= n <= TOTAL and n == logs["snapshot"]["results"]):
        raise ValueError("Mismatch between the observed and profiled trial counts. Refresh aggregates.")
    for size, limit in COUNT.items():
        scores = live["sizes"][size]["all"]
        if set(scores) != set(ARMS) or any(not 0 <= x["n"] <= limit for x in scores.values()):
            raise ValueError("Unexpected trial design")
    if n != sum(arm["n"] for size in COUNT for arm in live["sizes"][size]["all"].values()):
        raise ValueError("Unexpected total")
    if not partial and (n != TOTAL or live["issues"] or logs["snapshot"]["issues"]):
        raise ValueError("Final report requires the complete reconciled run. Use --partial for a snapshot.")
    if dry["attempted_reads"] or dry["connect_calls"]:
        raise ValueError("Dry panel unexpectedly contains real calls")

    # Leave request histories, file paths, row identifiers and private manifests out of the page.
    summary = keep(live, "observations calls freeze resources issues")
    summary["sizes"] = {}
    for size in COUNT:
        group = live["sizes"][size]
        summary["sizes"][size] = keep(group, "all core added device fixture arguments pairs mistakes negative_kinds")
    diag = keep(dry, "distinct_questions distinct_denied denied_guard_checks")
    diag["sizes"] = {}
    for size in COUNT:
        panel = dry["sizes"][size]
        diag["sizes"][size] = keep(panel,
            "eligible positives negatives denied ranking rules mini veto tuned second reviewer_errors by_kind by_tool")
    tel = keep(logs, "whole_phone_pretrial per_process")
    tel["calls"] = {}
    for size in COUNT:
        items = logs["by_style"].get("full", {}).get(size, {})
        tel["calls"][size] = {arm: keep(v.get("call_metrics", {}), "prefill_tokens prefill_ms load_ms")
                              for arm, v in items.items()}
    bundle = {"live": summary, "dry": diag, "tele": tel, "cal": calibration["827"],
              "training": keep(train["827"], "n epochs device"), "expected": COUNT, "total": TOTAL}
    template = (SOURCE / "template.html").read_text(encoding="utf-8")
    if template.count("__DATA__") != 1:
        raise ValueError("Report data slot must be unique")
    packed = json.dumps(bundle, separators=(",", ":"), ensure_ascii=True, allow_nan=False).replace("<", "\\u003c")
    (LAB / "report.html").write_text(template.replace("__DATA__", packed), encoding="utf-8")
    print(f"Report ready with {n}/{TOTAL} live trials and {dry['distinct_questions']} dry questions.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--partial", action="store_true", help="Show an explicitly labelled snapshot of an ongoing run.")
    compile_report(parser.parse_args().partial)
