"""Test a real OMP terminal and /exit using only a synthetic loopback exchange."""
import argparse
import errno
import fcntl
import json
import os
from pathlib import Path
import pty
import select
import struct
import subprocess
import termios
import time
from uuid import uuid4

from run import MODEL, check, fixture, text


def turn(binary, session, user, previous=None):
    """Start a new CLI, drive one prompt, then wait for /exit to finish normally."""
    provider = session.provider
    prompt, answer = "Remember " + uuid4().hex, "Recorded " + uuid4().hex
    provider.calls, provider.reply, provider.marker = [], answer, None
    argv = [binary, *session.flags(), "--session-dir", session.journals]
    if previous:
        argv.extend(["--resume", previous[0]])
    env = dict(session.env, TERM="xterm-256color", LANG="C.UTF-8", OMP_SKIP_SETUP="1")
    if user:
        # Allocate the PTY in native Termux. On some PRoot builds a nested
        # terminal writes to the parent descriptors instead of the test PTY.
        env["PATH"] = "/usr/local/bin:/usr/bin:/bin"
        argv = ["proot-distro", "login", "debian", "--user", user, "--work-dir", session.work,
                "--", "env", "-i", *(f"{key}={value}" for key, value in env.items()), *argv]
        env = None  # proot-distro needs the native Termux environment.
    master, slave = pty.openpty()
    screen = bytearray()
    try:
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 136, 0, 0))
        proc = subprocess.Popen(argv, cwd=session.work, env=env, stdin=slave,
                                stdout=slave, stderr=slave, start_new_session=True)
    except BaseException:
        os.close(master)
        raise
    finally:
        os.close(slave)

    def pump():
        if select.select([master], [], [], .15)[0]:
            try:
                block = os.read(master, 65536)
            except OSError as exc:
                if exc.errno != errno.EIO:
                    raise
                return False
            screen.extend(block)
            return bool(block)
        return True

    def wait_for(mark):
        deadline = time.monotonic() + 35
        while mark not in screen:
            check(time.monotonic() < deadline and pump(), "No terminal output for " + mark.decode()[:10])

    def enter(value):
        os.write(master, value.encode())
        time.sleep(.25)
        os.write(master, b"\r")

    try:
        wait_for(b"Scripted journal test")
        enter(prompt)
        wait_for(answer.encode())
        enter("/exit")
        deadline = time.monotonic() + 35
        while time.monotonic() < deadline and pump():
            if proc.poll() is not None:
                break
        check(proc.wait(timeout=3) == 0, "Unclean /exit")
        for warning in (b"could not close session", b"exit without saving", b"lease claim timed out",
                        b"session persistence failed"):
            check(warning not in screen.lower(), "Persistence warning in terminal")
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        os.close(master)

    check(len(provider.calls) == 1 and provider.calls[0]["model"] == MODEL, "Unexpected model requests")
    history = previous[2] if previous else []
    sent = [(m["role"], text(m)) for m in provider.calls[0]["messages"] if m["role"] in ("user", "assistant")]
    expected = [*history, ("user", prompt)]
    # OMP may prepend its date reminder to the oldest user turn.
    check(len(sent) == len(expected) and sent[0][0] == "user" and sent[0][1].endswith(expected[0][1])
          and sent[1:] == expected[1:], "Provider did not receive the exact earlier conversation")
    files = list(session.journals.rglob("*.jsonl"))
    check(len(files) == 1, "Expected one journal after /exit")
    rows = [json.loads(line) for line in files[0].read_text().splitlines() if line.strip()]
    ids = [row["id"] for row in rows if row["type"] == "session"]
    check(len(ids) == 1 and ids[0], "Missing session ID")
    if previous:
        check(previous[:2] == (files[0], ids[0]), "Resumed session identity changed")
    saved = [(r["message"]["role"], text(r["message"])) for r in rows if r["type"] == "message"]
    check(saved == [*expected, ("assistant", answer)], "Journal did not match the exchange")
    return files[0], ids[0], saved


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("binary", type=Path, help="Path to the OMP executable")
    cli.add_argument("--debian-user", help="Run from native Termux with a Debian PRoot user")
    options = cli.parse_args()
    if options.debian_user and not options.binary.is_absolute():
        cli.error("Use the absolute path to the OMP executable inside Debian")
    binary = options.binary if options.debian_user else options.binary.resolve(strict=True)
    with fixture() as session:
        first = turn(binary, session, options.debian_user)
        print("PASS first clean /exit and two saved messages", flush=True)
        turn(binary, session, options.debian_user, first)
        print("PASS fresh interactive resume, second /exit and all four messages in one journal")
