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
import struct
import time
import zlib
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


def large_png(width, height):
    """A red square in the middle of a white picture, built a row at a time."""
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    white, side = b"\xff\xff\xff", height // 2
    left = (width - side) // 2
    plain = b"\0" + white * width
    square = b"\0" + white * left + b"\xd2\x1e\x1e" * side + white * (width - left - side)
    z = zlib.compressobj()
    body = b"".join(z.compress(square if abs(y - height // 2) < side // 2 else plain)
                    for y in range(height)) + z.flush()
    head = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", body) + chunk(b"IEND", b"")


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

        # Camera-sized pictures, 12 and 50 megapixels. Read the time and the lowest memory.
        for width, height in ((4000, 3000), (8192, 6144)):
            probe.guard(probe.ABORT_C)
            target = DOWNLOAD / f"{mark}-{width}.png"
            with target.open("xb") as out:
                made.append(target)
                out.write(large_png(width, height))
            before, started = probe.available_mib(), time.monotonic()
            with probe.Lowest() as low:
                found = find(target.name, "What colour is the shape? Answer with one word.")
                reply = post("/v1/omp/picture", dict(action="look", token=found["token"])) if found["ok"] else found
            probe.emit(step="large", width=width, height=height, code=reply.get("code"),
                       correct=probe.correct(reply.get("answer", ""), ("red",), ("blue",)),
                       seconds=round(time.monotonic() - started, 1), free_before_mib=before,
                       lowest_free_mib=low.mib, temp_c=probe.temperature())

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
