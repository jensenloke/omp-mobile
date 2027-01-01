"""Describe one user-chosen picture with a local llama.cpp model. Off by default.

Nothing here opens the network, searches for pictures or reads live phone state.
The phone adapter calls it through picture_service.py.
"""
import base64
import http.client
import json
import os
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from phone_review import ReviewError, dimensions

PROJECTOR_ENV = "OMP_MOBILE_VISION_PROJECTOR"
MAX_BYTES = 16 * 1024 * 1024
MAX_SIDE = 8192  # A 50 MP camera photo is 8192 x 6144.
MAX_PIXELS = 51_000_000
# llama.cpp shrinks a picture to fit this many 32x32 pixel tokens before encoding.
# Its Qwen default is 2116 (2.2 MP). 1024 (about 1 MP) is the least it recommends.
MAX_IMAGE_TOKENS = 1024
MAX_QUESTION = 2000


class VisionError(RuntimeError):
    def __init__(self, message, code="unreadable"):
        super().__init__(message)
        self.code = code


def stamp(info):
    return info.st_ino, info.st_size, info.st_mtime_ns


def read_picture(path, expect=None):
    """Return the validated bytes of exactly the named file. No links, no fallback."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise VisionError("Cannot open that picture. Nothing was sent to a model.") from None
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise VisionError("The picture must be a regular file.")
        if expect is not None and stamp(info) != expect:
            raise VisionError("The picture changed after you approved it.", "changed")
        with os.fdopen(fd, "rb", closefd=False) as source:
            data = source.read(MAX_BYTES + 1)
    finally:
        os.close(fd)
    if not 0 < len(data) <= MAX_BYTES:
        raise VisionError("The picture is empty or larger than 16 MiB.", "too_big")
    try:
        width, height = dimensions(data)
    except ReviewError:
        raise VisionError("Use a PNG or JPEG picture.", "unsupported") from None
    if not (0 < width <= MAX_SIDE and 0 < height <= MAX_SIDE and width * height <= MAX_PIXELS):
        raise VisionError("The picture is larger than 8192 pixels a side or 51 megapixels.", "too_big")
    return data


class Local(http.client.HTTPConnection):
    """HTTP over a Unix socket in a private folder. No TCP address is involved."""
    def __init__(self, path, timeout):
        super().__init__("localhost", timeout=timeout)
        self.path = path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)


def command(root, projector, host):
    # The installed Qwen3.5 launcher's settings, plus the projector and a small context.
    return [str(root / "bin/llama-server"), "-m", str(root / "qwen3.5-4b-q4_0.gguf"),
            # The picture encoder runs on the same NPU as the model. On the CPU it took about 90 s a photo.
            "--mmproj", str(projector), "--mmproj-device", "HTP0", "--image-max-tokens", str(MAX_IMAGE_TOKENS),
            "-dev", "HTP0", "-ngl", "99",
            "-t", "4", "-c", "4096", "-np", "1", "-b", "128", "-ub", "64", "--fit", "off",
            "--host", host, "--no-webui", "--no-agent", "--jinja", "--no-warmup",
            "--cache-ram", "0", "--no-slots", "--chat-template-kwargs", '{"enable_thinking":false}']


def request(proc, sock, data, question, deadline):
    def call(method, route, body=None):
        left = deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError
        conn = Local(sock, left)
        try:
            conn.request(method, route, body, {"Content-Type": "application/json"})
            res = conn.getresponse()
            return res.status, res.read(1 << 20)
        finally:
            conn.close()

    while True:
        if proc.poll() is not None:
            raise VisionError(f"The picture model failed to start ({proc.returncode}).", "crashed")
        try:
            if call("GET", "/health")[0] == 200:
                break
        except (FileNotFoundError, ConnectionError):
            pass
        if time.monotonic() >= deadline:
            raise TimeoutError
        time.sleep(0.1)
    kind = "png" if data[:1] == b"\x89" else "jpeg"
    url = f"data:image/{kind};base64," + base64.b64encode(data).decode()
    content = [{"type": "image_url", "image_url": {"url": url}}, {"type": "text", "text": question}]
    body = dict(messages=[{"role": "user", "content": content}], max_tokens=64, temperature=0)
    status, raw = call("POST", "/v1/chat/completions", json.dumps(body))
    if status != 200:
        raise VisionError(f"The picture model refused the request ({status}).", "crashed")
    reply = (json.loads(raw)["choices"][0]["message"].get("content") or "").strip()
    if not reply:
        raise VisionError("The picture model returned nothing.", "crashed")
    return reply


def look(root, path, question, timeout=180, environ=os.environ, cancelled=None, expect=None):
    """Run one picture and one question. Any exit, cancel included, kills the model process."""
    root = Path(root)
    projector = environ.get(PROJECTOR_ENV)
    if not projector:
        raise VisionError(f"Picture input is off. Set {PROJECTOR_ENV} to a local projector file.", "not_installed")
    if not Path(projector).is_file():
        raise VisionError("The local projector file is missing.", "not_installed")
    if not question.strip() or len(question) > MAX_QUESTION:
        raise VisionError("Ask one question of at most 2000 characters.")
    data = read_picture(path, expect)
    with tempfile.TemporaryDirectory() as scratch:
        sock = str(Path(scratch) / "v.sock")
        lib = str(root / "lib")
        env = dict(environ, LD_LIBRARY_PATH=lib + ":/system/lib64:/vendor/lib64", ADSP_LIBRARY_PATH=lib)
        proc = subprocess.Popen(command(root, Path(projector).resolve(), sock), cwd=root, env=env,
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, start_new_session=True, umask=0o077)
        done, stopped = threading.Event(), threading.Event()

        def watch():
            while not done.wait(0.25):
                if cancelled():
                    stopped.set()
                    os.killpg(proc.pid, signal.SIGKILL)
                    return

        watcher = threading.Thread(target=watch, daemon=True)
        if cancelled:
            watcher.start()
        try:
            return request(proc, sock, data, question, time.monotonic() + timeout)
        except Exception as exc:
            if stopped.is_set():
                raise VisionError("Cancelled.", "cancelled") from None
            if isinstance(exc, VisionError):
                raise
            if isinstance(exc, TimeoutError):
                raise VisionError("The picture model timed out and was stopped.", "timeout") from None
            raise VisionError("The picture model failed.", "crashed") from None
        finally:
            done.set()
            if cancelled:
                watcher.join()
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()


def main(argv):
    if len(argv) != 2:
        print("Usage: python3 vision_look.py PICTURE 'question'", file=sys.stderr)
        return 2
    # Termux only: these live beside the installed adapter.
    sys.path.insert(0, str(Path.home() / ".local/share/local-ai-mobile"))
    import npu
    import phone

    def stop(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    try:
        with phone.inference("4b"):
            npu.release()
            phone.check_thermal()
            if phone.available_mib() < 1500:
                raise VisionError("Less than 1500 MiB is free. Close unused apps and retry.")
            print(look(npu.ROOT, argv[0], argv[1]))
    except KeyboardInterrupt:
        print("Cancelled.", file=sys.stderr)
        return 130
    except (VisionError, RuntimeError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
