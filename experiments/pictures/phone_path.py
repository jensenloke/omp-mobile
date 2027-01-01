"""The installed picture route, end to end, with synthetic pictures. Native Termux.

Writes omp-picture-test-*.png to Download, asks the adapter to find and look,
cancels one look, checks the 35B answers afterwards, then removes its pictures.
It asks only for files it made. No camera photo or screenshot is read.

Copy this file and experiments/vision/phone_probe.py, runtime/vision_look.py and
runtime/phone_review.py into one folder.
"""
import http.client
import json
import secrets
import sys
import time
from pathlib import Path

import phone_probe as probe

BASE = Path.home() / ".local/share/local-ai-mobile"
DOWNLOAD = Path("/sdcard/Download")


def post(path, body, wait=240, close_after=None):
    conn = http.client.HTTPConnection("127.0.0.1", 18765, timeout=close_after or wait)
    try:
        key = (BASE / "omp.key").read_text().strip()
        conn.request("POST", path, json.dumps(body), {
            "Authorization": "Bearer " + key, "Content-Type": "application/json", "X-OMP-Picture": "1"})
        res = conn.getresponse()
        return json.loads(res.read())
    finally:
        conn.close()


def find(name, question):
    return post("/v1/omp/picture", dict(action="find", source="file", name=name,
                                        folder="Download", question=question))


def main():
    temp, free = probe.guard(probe.MAX_START_C)
    probe.emit(part="path", start_temp_c=temp, start_free_mib=free)
    mark, made = "omp-picture-test-" + secrets.token_hex(4), []
    results = []
    try:
        cases = [c for c in probe.cases() if c["data"]]
        for i, case in enumerate(cases):
            probe.guard(probe.ABORT_C)
            target = DOWNLOAD / f"{mark}-{i}.png"
            with target.open("xb") as out:
                made.append(target)
                out.write(case["data"])
            started = time.monotonic()
            with probe.Lowest() as low:
                found = find(target.name, case["question"])
                reply = post("/v1/omp/picture", dict(action="look", token=found["token"])) if found["ok"] else found
            row = dict(case=i, code=reply.get("code"), reply=reply.get("answer", "")[:200],
                       correct=probe.correct(reply.get("answer", ""), case["right"], case["wrong"]),
                       seconds=round(time.monotonic() - started, 1), lowest_free_mib=low.mib)
            probe.emit(**row)
            results.append(dict(row, picture=True))

        # Cancel: drop the connection while the model is loading, then look again.
        found = find(made[0].name, cases[0]["question"])
        try:
            post("/v1/omp/picture", dict(action="look", token=found["token"]), close_after=3)
            cancelled = False
        except TimeoutError:
            cancelled = True
        time.sleep(5)
        found = find(made[0].name, cases[0]["question"])
        again = post("/v1/omp/picture", dict(action="look", token=found["token"]))
        probe.emit(step="cancel", connection_dropped=cancelled, next_look_ok=again.get("ok"), code=again.get("code"))

        started = time.monotonic()
        answer = post("/v1/chat/completions", dict(
            model="qwen4-35b-a3b-32k", stream=False, max_tokens=16,
            messages=[dict(role="user", content="Reply with the single word ready.")]))
        text = (answer.get("choices") or [{}])[0].get("message", {}).get("content") or ""
        probe.emit(step="35b_after", ok="ready" in text.lower(), seconds=round(time.monotonic() - started, 1),
                   free_mib=probe.available_mib())
    finally:
        # Only the files this run created.
        for path in made:
            path.unlink(missing_ok=True)
    probe.emit(part="path", end_temp_c=probe.temperature(), **probe.verdict(results))


if __name__ == "__main__":
    sys.exit(main())
