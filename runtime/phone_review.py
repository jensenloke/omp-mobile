"""Private stdin JSON helper. The caller must obtain consent before screen_text."""
import json
import os
import resource
import signal
import stat
import subprocess
import sys
import time
from contextlib import ExitStack

ROOT = "/sdcard"
DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".avif")
MAX_ENTRIES = 10000
MAX_IMAGE_BYTES = 12 * 1024 * 1024
MAX_TEXT_BYTES = 16384
OCR = "/usr/bin/tesseract"


class ReviewError(Exception):
    pass


def clean(value, limit):
    # Remove controls, bidirectional overrides, line breaks and undecodable bytes.
    text = " ".join("".join(c if c.isprintable() else " " for c in value).split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


def request(data):
    def unique(pairs):
        if len(dict(pairs)) != len(pairs):
            raise ValueError
        return dict(pairs)

    try:
        if len(data) <= 512:
            obj = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
            for query in ("screenshots", "screen_text"):
                if obj == {"op": "phone_review", "query": query}:
                    return query
    except (ValueError, RecursionError):
        pass
    raise ReviewError("Invalid phone review request")


def inventory(root):
    deadline = time.monotonic() + 5
    seen = set()
    newest = []
    total = scanned = 0

    def walk(folder, parts):
        nonlocal total, scanned
        with os.scandir(folder) as entries:
            for entry in entries:
                scanned += 1
                if scanned > MAX_ENTRIES or time.monotonic() > deadline:
                    raise ReviewError("Screenshot scan limit reached")
                name = entry.name
                if len(parts) < 2:
                    allowed = ("pictures", "dcim") if not parts else ("screenshots",)
                    if name.isascii() and name.lower() in allowed and entry.is_dir(follow_symlinks=False):
                        child = os.open(name, DIRECTORY, dir_fd=folder)
                        try:
                            walk(child, parts + (name,))
                        finally:
                            os.close(child)
                    continue
                if name.startswith(".") or not name.lower().endswith(EXTENSIONS):
                    continue
                info = entry.stat(follow_symlinks=False)
                identity = (info.st_dev, info.st_ino)
                if not stat.S_ISREG(info.st_mode) or identity in seen:
                    continue
                seen.add(identity)
                total += info.st_size
                newest.append((info.st_mtime_ns, name, parts, info))
                newest.sort(reverse=True)
                del newest[5:]

    walk(root, ())
    return len(seen), total, newest


def dimensions(image):
    # Never let Tesseract interpret an arbitrary file as a list of image paths.
    if image.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR") and len(image) >= 33:
        return int.from_bytes(image[16:20], "big"), int.from_bytes(image[20:24], "big")
    if image.startswith(b"\xff\xd8"):
        i = 2
        # Baseline and progressive JPEG. Walk at most 128 header segments.
        for _ in range(128):
            if i + 9 > len(image) or image[i] != 255:
                break
            marker = image[i + 1]
            size = int.from_bytes(image[i + 2:i + 4], "big")
            if size < 2 or i + size + 2 > len(image) or marker in (0xda, 0xd9):
                break
            if marker in (0xc0, 0xc1, 0xc2) and size >= 8:
                return int.from_bytes(image[i + 7:i + 9], "big"), int.from_bytes(image[i + 5:i + 7], "big")
            i += 2 + size
    raise ReviewError("Offline OCR requires a PNG or JPEG screenshot")


def image_bytes(root, row):
    _, name, parts, expected = row
    with ExitStack() as stack:
        folder = root
        for component in parts:
            folder = os.open(component, DIRECTORY, dir_fd=folder)
            stack.callback(os.close, folder)
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
        stack.callback(os.close, fd)
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info != expected or info.st_mtime_ns != expected.st_mtime_ns:
            raise ReviewError("Newest screenshot changed during review")
        if not 0 < info.st_size <= MAX_IMAGE_BYTES:
            raise ReviewError("Screenshot is empty or exceeds 12 MiB")
        with os.fdopen(fd, "rb", closefd=False) as source:
            data = source.read(info.st_size + 1)
        if len(data) != info.st_size or os.fstat(fd).st_mtime_ns != info.st_mtime_ns:
            raise ReviewError("Newest screenshot changed during review")
    w, h = dimensions(data)
    if not (0 < w <= 8192 and 0 < h <= 8192 and w * h <= 16000000):
        raise ReviewError("Screenshot exceeds OCR dimension limits")
    return data


def limits():
    # The standalone helper is single-threaded. No child output files or dumps.
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (7, 7))
    if sys.platform == "linux":
        resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024,) * 2)


def extract(image):
    try:
        with subprocess.Popen(
            [OCR, "stdin", "stdout", "-l", "eng"], cwd="/", preexec_fn=limits,
            env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "OMP_THREAD_LIMIT": "1"},
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            bufsize=0,
        ) as proc:
            try:
                remaining = memoryview(image)
                while remaining:
                    remaining = remaining[proc.stdin.write(remaining):]
                proc.stdin.close()
                output = bytearray()
                while len(output) <= MAX_TEXT_BYTES:
                    chunk = proc.stdout.read(MAX_TEXT_BYTES + 1 - len(output))
                    if not chunk:
                        break
                    output.extend(chunk)
                if len(output) > MAX_TEXT_BYTES:
                    raise ReviewError("OCR output exceeds the text limit")
                if proc.wait():
                    raise ReviewError("Offline OCR could not read the newest screenshot")
            finally:
                if proc.poll() is None:
                    proc.kill()
    except FileNotFoundError:
        raise ReviewError("Offline OCR is unavailable on this phone") from None
    except (OSError, subprocess.SubprocessError):
        raise ReviewError("Offline OCR failed") from None
    return clean(output.decode("utf-8", "replace"), 1200)


def review(data):
    query = request(data)
    root = os.open(ROOT, DIRECTORY)
    try:
        count, total, rows = inventory(root)
        result = dict(ok=True, query=query, count=count, bytes=total)
        if query == "screen_text":
            if not rows:
                raise ReviewError("No screenshot found")
            rows = rows[:1]
            result["text"] = extract(image_bytes(root, rows[0]))
        result["items"] = [
            dict(name=clean(name, 180), bytes=info.st_size, mtime=ns // 1000000000)
            for ns, name, _, info in rows
        ]
        return result
    finally:
        os.close(root)


def expired(*_):
    raise ReviewError("Phone review timed out")


def main():
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(15)
    try:
        if len(sys.argv) != 1:
            raise ReviewError("Expected a request on stdin only")
        result = review(sys.stdin.buffer.read(513))
    except ReviewError as exc:
        result = dict(ok=False, error=str(exc))
    except OSError:
        result = dict(ok=False, error="Screenshot storage unavailable or changed")
    finally:
        signal.alarm(0)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
