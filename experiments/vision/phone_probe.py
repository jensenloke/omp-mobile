"""Settle picture input on the phone with synthetic pictures. Run in native Termux.

static  read the installed 35B engine library. No model load.
engine  send picture parts to the installed 35B engine.
small   ask the installed Qwen3.5 4B with a local projector (llama-server).

Copy this file, runtime/vision_look.py and runtime/phone_review.py into one folder.
"""
import argparse
import base64
import json
import os
import struct
import subprocess
import sys
import tempfile
import threading
import time
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "runtime")]
import vision_look

SIZE = 384
MAX_START_C = 38.5
ABORT_C = 42.0
MIN_FREE_MIB = 1500
WHITE, BLACK, RED, BLUE = (255, 255, 255), (0, 0, 0), (220, 20, 20), (20, 60, 220)


def png(colour_at):
    rows = b"".join(b"\0" + bytes(c for x in range(SIZE) for c in colour_at(x, y)) for y in range(SIZE))

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def disc(x, y, cx, cy, r):
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def circle(colour, cx=192):
    return lambda x, y: colour if disc(x, y, cx, 192, 80) else WHITE


def square(x, y):
    return BLACK if 112 <= x < 272 and 112 <= y < 272 else WHITE


def triangle(x, y):
    return BLACK if 100 <= y < 290 and abs(x - 192) <= (y - 100) / 2 else WHITE


def dots(centres):
    return lambda x, y: BLACK if any(disc(x, y, cx, cy, 36) for cx, cy in centres) else WHITE


# (question, [(picture, right answers, wrong answers), its pair])
PAIRS = [
    ("What colour is the shape? Answer with one word.",
     [(circle(RED), ("red",), ("blue",)), (circle(BLUE), ("blue",), ("red",))]),
    ("What is the shape? Answer with one word.",
     [(square, ("square",), ("triangle",)), (triangle, ("triangle",), ("square",))]),
    ("Is the shape on the left or the right side of the picture? Answer with one word.",
     [(circle(BLACK, 96), ("left",), ("right",)), (circle(BLACK, 288), ("right",), ("left",))]),
    ("How many dots are in the picture? Answer with one digit.",
     [(dots([(110, 192), (274, 192)]), ("2", "two"), ("4", "four")),
      (dots([(110, 110), (274, 110), (110, 274), (274, 274)]), ("4", "four"), ("2", "two"))]),
]


def cases():
    """Each question: two pictures, then the same words with no picture."""
    out = []
    for question, pictures in PAIRS:
        for picture, right, wrong in pictures:
            out.append(dict(name=f"{len(out):02}.png", question=question, data=png(picture),
                            right=right, wrong=wrong))
        out.append(dict(name=None, question=question, data=None, right=(), wrong=()))
    return out


def correct(reply, right, wrong):
    words = {w.strip(".,!?:;\"'*()") for w in reply.lower().split()}
    return bool(words & set(right)) and not words & set(wrong)


def verdict(results):
    seen = [r for r in results if r["picture"]]
    score = sum(r["correct"] for r in seen)
    # Each pair is a coin toss for a blind model. 7 of 8 by luck is under 4%.
    return dict(correct=score, of=len(seen), sees_pictures=len(seen) == 8 and score >= 7)


def available_mib():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) // 1024
    raise RuntimeError("MemAvailable is not readable")


def temperature():
    p = subprocess.run(["termux-battery-status"], capture_output=True, timeout=10, check=True)
    return float(json.loads(p.stdout)["temperature"])


def guard(limit):
    temp, free = temperature(), available_mib()
    if temp > limit or free < MIN_FREE_MIB:
        raise RuntimeError(f"Not safe to run: {temp:.1f} C (limit {limit}), {free} MiB free (need {MIN_FREE_MIB}).")
    return temp, free


class Lowest:
    """Lowest MemAvailable seen while a model runs. Includes other apps' changes."""

    def __enter__(self):
        self.mib, self.done = available_mib(), threading.Event()
        self.thread = threading.Thread(target=self.watch, daemon=True)
        self.thread.start()
        return self

    def watch(self):
        while not self.done.wait(0.2):
            self.mib = min(self.mib, available_mib())

    def __exit__(self, *_):
        self.done.set()
        self.thread.join()


def emit(**row):
    print(json.dumps(row), flush=True)


def run_cases(ask):
    results = []
    for case in cases():
        temp, free = guard(ABORT_C)
        started = time.monotonic()
        row = dict(case=case["name"], picture=case["data"] is not None, free_before_mib=free, temp_c=temp)
        with Lowest() as low:
            try:
                row.update(ask(case))
            except Exception as exc:  # A failed or crashed case is a result.
                row.update(reply="", error=f"{type(exc).__name__}: {exc}")
        row.update(correct=bool(case["data"]) and correct(row["reply"], case["right"], case["wrong"]),
                   seconds=round(time.monotonic() - started, 1), lowest_free_mib=low.mib)
        emit(**row)
        results.append(row)
    return results


def static(base):
    lib = base / "qwen4/long/lib-long.so"
    data = lib.read_bytes()
    names = ("model.language_model.embed_tokens.weight", "tf_vk_chat_generate_messages",
             "model.visual.", "visual.patch_embed", "visual.blocks", "visual.merger", "pixel_values")
    emit(part="static", library=lib.name, bytes=len(data),
         found={name: name.encode() in data for name in names})


def engine(base):
    sys.path.insert(0, str(base))
    import phone

    def ask(case):
        content = [{"type": "text", "text": case["question"]}]
        if case["data"]:
            url = "data:image/png;base64," + base64.b64encode(case["data"]).decode()
            content.insert(0, {"type": "image_url", "image_url": {"url": url}})
        stats = {}
        payload = json.dumps([{"role": "user", "content": content}]).encode()
        reply = b"".join(phone.measured(payload, "vision probe", stats)).decode("utf-8", "replace")
        # A seen 384px picture adds about 144 prompt tokens. A bare marker adds about 3.
        return dict(reply=reply[:200], prompt_tokens=stats.get("prefill_tokens", 0) + (stats.get("reused") or 0))

    with phone.inference("35b"):
        phone.check_thermal()
        try:
            phone.start("32k", small_cache=True)
            return run_cases(ask)
        finally:
            phone.stop()


def small(base, projector):
    sys.path.insert(0, str(base))
    import npu
    import phone
    env = dict(os.environ, **{vision_look.PROJECTOR_ENV: str(projector)})

    with tempfile.TemporaryDirectory() as scratch, phone.inference("4b"):
        npu.release()
        def ask(case):
            if not case["data"]:
                # The helper refuses to answer without a picture. Record that refusal.
                try:
                    vision_look.look(npu.ROOT, Path(scratch) / "absent.png", case["question"], environ=env)
                except vision_look.VisionError as exc:
                    return dict(reply="", refused=str(exc))
                raise RuntimeError("A missing picture was answered")
            picture = Path(scratch) / case["name"]
            picture.write_bytes(case["data"])
            return dict(reply=vision_look.look(npu.ROOT, picture, case["question"], environ=env)[:200])

        return run_cases(ask)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("part", choices=("static", "engine", "small"))
    parser.add_argument("--projector", type=Path, help="local mmproj GGUF for the small part")
    parser.add_argument("--base", type=Path, default=Path.home() / ".local/share/local-ai-mobile")
    args = parser.parse_args()
    if args.part == "static":
        return static(args.base)
    if args.part == "small" and not (args.projector and args.projector.is_file()):
        parser.error("small needs --projector FILE")
    temp, free = guard(MAX_START_C)
    emit(part=args.part, start_temp_c=temp, start_free_mib=free)
    results = engine(args.base) if args.part == "engine" else small(args.base, args.projector)
    emit(part=args.part, errors=sum("error" in r for r in results),
         lowest_free_mib=min(r["lowest_free_mib"] for r in results), end_temp_c=temperature(),
         **verdict(results))


if __name__ == "__main__":
    main()
