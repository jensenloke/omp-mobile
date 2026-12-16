"""Ask the foreground Hex keyboard for a result over one local, short-lived socket."""
import secrets
import socket
import subprocess
import sys

AM = "/data/data/com.termux/files/usr/bin/am"
ACTIVITY = "org.ompmobile.hex/.Dictate"


def request(*, check=False):
    token = secrets.token_hex(24)
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
        listener.bind("\0omp.hex." + token)
        listener.listen(1)
        listener.settimeout(8)
        action = "org.ompmobile.hex." + ("CHECK" if check else "DICTATE")
        cmd = [AM, "start", "-n", ACTIVITY, "-a", action, "--es", "session", token,
               "--activity-exclude-from-recents"]
        opened = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=10)
        if opened.returncode or b"Error" in opened.stderr + opened.stdout:
            return "UNAVAILABLE"
        with listener.accept()[0] as conn:
            conn.settimeout(10 if check else 100)
            msg = bytearray()
            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                msg.extend(chunk)
                if len(msg) > 32768:
                    return "LONG"
    return msg.decode("utf-8") or "CANCEL"


if __name__ == "__main__":
    if sys.argv[1:] not in (["--check"], ["--dictate"]):
        sys.exit("Use --check to verify the Hex bridge or --dictate to speak.")
    try:
        print(request(check=sys.argv[1] == "--check"))
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        sys.exit("No response from Hex. Keep Termux in the foreground and check the bridge.")
