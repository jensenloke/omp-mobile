"""Picture answers, served by the phone adapter in native Termux.

find  locates one picture from a closed choice and reports what it is. No content is read.
look  after approval, unloads the 35B, runs Qwen 4B with the projector once, then stops it.

The picture and the question stay in this process and the local model it starts.
"""
import json
import os
import secrets
import stat
import threading
import time
import unicodedata
from pathlib import Path

import phone_review
import vision_look

CARD = "/sdcard"
PROJECTOR = "mmproj-F16.gguf"
MIN_FREE_MIB = 1500
TOKEN_SECONDS = 60
MAX_REPLY = 1200
IMAGES = (".png", ".jpg", ".jpeg")
NAMED = ("Download", "Documents", "DCIM/Camera", "Pictures/Screenshots", "DCIM/Screenshots", "Pictures")
_pending = {}
_lock = threading.Lock()


class Problem(Exception):
    def __init__(self, code, **more):
        self.reply = dict(ok=False, code=code, **more)


def newest_photo(card):
    best = None
    with os.scandir(Path(card) / "DCIM/Camera") as entries:
        for count, entry in enumerate(entries):
            if count >= 20000:
                raise Problem("unreadable")
            if entry.name.startswith(".") or not entry.name.lower().endswith(phone_review.EXTENSIONS):
                continue
            info = entry.stat(follow_symlinks=False)
            if stat.S_ISREG(info.st_mode) and (best is None or info.st_mtime_ns > best[0]):
                best = info.st_mtime_ns, "DCIM/Camera", entry.name
    if not best:
        raise Problem("none")
    return best[1], best[2]


def newest_screenshot(card):
    fd = os.open(card, phone_review.DIRECTORY)
    try:
        _, _, rows = phone_review.inventory(fd)
    finally:
        os.close(fd)
    if not rows:
        raise Problem("none")
    _, name, parts, _ = rows[0]
    return "/".join(parts), name


def named(card, name, folder):
    if (not isinstance(name, str) or not 0 < len(name) <= 200 or name.startswith(".")
            or "/" in name or "\0" in name):
        raise Problem("missing")
    folders = [f for f in NAMED if not folder or folder.lower() in (f.lower(), f.split("/")[-1].lower())]
    found = [f for f in folders if (Path(card) / f / name).is_file() and not (Path(card) / f / name).is_symlink()]
    if not found:
        raise Problem("missing")
    if len(found) > 1:
        raise Problem("ambiguous", folders=found)
    return found[0], name


def find(data, projector, card=CARD):
    if not projector.is_file():
        raise Problem("not_installed")
    source, question = data.get("source"), data.get("question")
    if not isinstance(question, str) or not question.strip() or len(question) > vision_look.MAX_QUESTION:
        raise Problem("unreadable")
    try:
        if source == "camera":
            folder, name = newest_photo(card)
        elif source == "screenshot":
            folder, name = newest_screenshot(card)
        elif source == "file":
            folder, name = named(card, data.get("name"), data.get("folder"))
        else:
            raise Problem("unreadable")
        path = Path(card) / folder / name
        info = path.lstat()
    except (OSError, phone_review.ReviewError):
        raise Problem("unreadable") from None
    # Say so, instead of quietly answering about an older picture.
    if not name.lower().endswith(IMAGES):
        raise Problem("unsupported", folder=folder, name=name)
    if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= vision_look.MAX_BYTES:
        raise Problem("too_big", folder=folder, name=name)
    token = secrets.token_hex(16)
    with _lock:
        _pending.clear()
        _pending[token] = (path, vision_look.stamp(info), question, time.monotonic() + TOKEN_SECONDS)
    return dict(ok=True, token=token, folder=folder, name=name, bytes=info.st_size,
                mtime=int(info.st_mtime))


def tidy(text):
    """Model output about an untrusted picture. Plain characters only, bounded."""
    keep = "".join(c for c in text if c == "\n" or not unicodedata.category(c).startswith("C"))
    return keep.strip()[:MAX_REPLY]


def look(token, projector, phone, npu, queue_slot, connected):
    with _lock:
        item = _pending.pop(token, None) if isinstance(token, str) else None
    if not item or time.monotonic() > item[3]:
        raise Problem("expired")
    path, expect, question, _ = item
    if not projector.is_file():
        raise Problem("not_installed")
    try:
        with queue_slot(), phone.inference("4b"):
            # inference("4b") has unloaded the 35B. This frees a loaded 4B chat server too.
            npu.release()
            try:
                phone.check_thermal()
            except RuntimeError:
                raise Problem("hot") from None
            for delay in (0, 0.5, 1.5):
                time.sleep(delay)
                if phone.available_mib() >= MIN_FREE_MIB:
                    break
            else:
                raise Problem("low_memory")
            if not connected():
                raise Problem("cancelled")
            env = dict(os.environ, **{vision_look.PROJECTOR_ENV: str(projector)})
            answer = vision_look.look(npu.ROOT, path, question, timeout=150, environ=env,
                                      cancelled=lambda: not connected(), expect=expect)
    except vision_look.VisionError as exc:
        raise Problem(exc.code) from None
    except RuntimeError:
        raise Problem("busy") from None
    except ConnectionAbortedError:
        raise Problem("cancelled") from None
    except ValueError:  # The adapter's queue is full or the wait expired.
        raise Problem("busy") from None
    except OSError:
        raise Problem("unreadable") from None
    return dict(ok=True, answer=tidy(answer) or "No readable answer.")


def handle(handler, phone, npu, queue, card=CARD):
    """One authenticated POST from this phone. The adapter checked the credential."""
    handler.close_connection = True
    handler.streaming = handler.wants_stream = False
    headers = handler.headers
    if phone.LOCAL is not True or handler.client_address[0] != "127.0.0.1":
        return handler.error(404, "Unknown route")
    try:
        size = int(headers.get("Content-Length", 0))
        if headers.get("X-OMP-Picture") != "1" or not 0 < size <= 8192:
            raise ValueError
        data = json.loads(handler.rfile.read(size))
        action = data["action"]
    except (ValueError, TypeError, KeyError):
        return handler.error(400, "Expected a picture request.")
    projector = npu.ROOT / PROJECTOR
    try:
        if action == "find":
            reply = find(data, projector, card)
        elif action == "look":
            reply = look(data.get("token"), projector, phone, npu,
                         lambda: queue.slot("4B", handler.queue_notice, handler.connected), handler.connected)
        else:
            return handler.error(400, "Expected a picture request.")
    except Problem as exc:
        reply = exc.reply
    try:
        return handler.reply(200, reply)
    except (BrokenPipeError, ConnectionResetError):
        return None
