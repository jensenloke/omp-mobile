"""Accuracy and time of the planner choice on questions.json. Runs no tools.

Usage (native Termux): python3 planner.py /debian/path/to/this/repository [run-name]
"""
import json, statistics, subprocess, sys
from phone import DEBIAN, HERE, OUT, cool, exclusive


def main():
    plugin, name = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "planner")
    code = (HERE / "planner.mjs").read_text()
    with exclusive():
        out = OUT / (name + ".jsonl")
        rows = [json.loads(x) for x in out.read_text().splitlines()] if out.exists() else []
        done = {r["id"] for r in rows}
        for q in json.loads((HERE / "questions.json").read_text()):
            if q["id"] in done:
                continue
            temp = cool()
            res = subprocess.run(
                [*DEBIAN, "--", "/home/jensen/.local/bin/node", "--input-type=module", "-e", code],
                input=json.dumps(dict(plugin=plugin, question=q)).encode(), capture_output=True, timeout=120)
            if res.returncode:
                raise SystemExit("Planner call failed on question %d" % q["id"])
            r = dict(json.loads(res.stdout), temperature=temp)
            rows.append(r)
            with out.open("a") as f:
                f.write(json.dumps(r) + "\n")
            print(r["id"], "ok " if r["correct"] else "NO ", r["seconds"], r["raw"], flush=True)
    seconds = sorted(r["seconds"] for r in rows)
    print("Correct", sum(r["correct"] for r in rows), "of", len(rows))
    print("Wrong scope offered", sum(r["wrongRead"] for r in rows))
    print("Seconds median", statistics.median(seconds), "max", seconds[-1])
    for group in sorted({r["group"] for r in rows}):
        g = [r for r in rows if r["group"] == group]
        print(" ", group, sum(r["correct"] for r in g), "/", len(g))
    print("Saved", out)


if __name__ == "__main__":
    main()
