"""Accuracy and time of both planner steps. Runs no tools.

Usage (native Termux): python3 planner.py /debian/path/to/this/repository [run-name [id ...]]
"""
import json, statistics, subprocess, sys
from phone import DEBIAN, HERE, OUT, cool, exclusive


FOLLOW = ("follow", "changed", "cancel", "refuse")
PLAIN = ("plain", "reworded", "typo")


def controls():
    """Existing battery and storage development questions."""
    rows = json.loads((HERE.parent / "phone-checks/development.json").read_text())
    picked = [(label, t) for label, n in (("battery", 6), ("storage", 4)) for t in rows[label][:n]]
    return [dict(id=101 + i, group="control", text=t, expect=label) for i, (label, t) in enumerate(picked)]


def report(title, calls, correct=None):
    if not calls:
        return
    seconds = sorted(c["seconds"] for c in calls)
    scored = [c for c in (correct if correct is not None else calls) if c["correct"] is not None]
    print("%s: %d run, correct %d of %d, seconds median %.1f max %.1f" % (
        title, len(calls), sum(c["correct"] for c in scored), len(scored), statistics.median(seconds), seconds[-1]))


def main():
    plugin, name = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "planner")
    code = (HERE / "planner.mjs").read_text()
    questions = json.loads((HERE / "questions.json").read_text()) + controls()
    wanted = {int(x) for x in sys.argv[3:]}
    # Held-out questions run only when asked for by id.
    held = json.loads((HERE / "holdout.json").read_text())
    questions += [q for q in held if q["id"] in wanted]
    if wanted:
        questions = [q for q in questions if q["id"] in wanted]
    with exclusive():
        out = OUT / (name + ".jsonl")
        rows = [json.loads(x) for x in out.read_text().splitlines()] if out.exists() else []
        done = {r["id"] for r in rows}
        for q in questions:
            if q["id"] in done:
                continue
            temp = cool()
            res = subprocess.run(
                [*DEBIAN, "--", "/home/jensen/.local/bin/node", "--input-type=module", "-e", code],
                input=json.dumps(dict(plugin=plugin, question=q, control=q["group"] == "control")).encode(),
                capture_output=True, timeout=300)
            if res.returncode:
                raise SystemExit("Planner run failed on question %d" % q["id"])
            r = dict(json.loads(res.stdout), temperature=temp)
            rows.append(r)
            with out.open("a") as f:
                f.write(json.dumps(r) + "\n")
            print(r["id"], r["group"], "first" if r["first"] else "",
                  json.dumps({k: r[k] for k in ("step1", "step2", "off", "on") if k in r}), flush=True)
            # Do not use up unseen questions once the pass mark is out of reach.
            for groups, spare in ((FOLLOW, 2), (PLAIN, 1)):
                if sum(x["id"] > 206 and x["group"] in groups and not x["end"]["correct"] for x in rows) > spare:
                    print("Stopped early: the pass mark can no longer be reached", flush=True)
                    questions = []
            if not questions:
                break
    files = [r for r in rows if r["group"] != "control"]
    control = [r for r in rows if r["group"] == "control"]
    report("Step 1, daily prompt with the files label", [r["step1"] for r in files if "step1" in r])
    report("Step 2, file prompt where it would run", [r["step2"] for r in files if "step2" in r])
    print("End to end: correct %d of %d, wrong scope offered %d" % (
        sum(r["end"]["correct"] for r in files), len(files), sum(r["end"]["wrongRead"] for r in files)))
    print("Wrong ids", [r["id"] for r in files if not r["end"]["correct"]])
    held = [r for r in files if r["id"] > 206]
    for title, groups in (("Held-out follow-up, changed, cancel, refusal", FOLLOW), ("Held-out plain, reworded, typo", PLAIN)):
        part = [r for r in held if r["group"] in groups]
        if part:
            print("%s: %d of %d, wrong ids %s" % (title, sum(r["end"]["correct"] for r in part), len(part),
                  [r["id"] for r in part if not r["end"]["correct"]]))
    print("Cancel or refusal that opened a confirmation",
          [r["id"] for r in files if r["group"].rstrip("2") in ("cancel", "refuse") and r["end"]["prompted"]])
    print("Refusal not refused here, so normal chat could still ask to approve a command",
          [r["id"] for r in files if r["group"].rstrip("2") == "refuse" and r["end"]["got"] != "change"])
    report("Controls, prompt unchanged", [r["off"] for r in control])
    report("Controls, with the files label", [r["on"] for r in control])
    print("Controls sent to the file planner first", [r["id"] for r in control if r["first"]])
    print("Saved", out)


if __name__ == "__main__":
    main()
