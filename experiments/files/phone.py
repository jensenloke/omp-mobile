"""Shared guards for the two phone experiments. Native Termux Python."""
import contextlib, fcntl, json, subprocess, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path.home() / "omp-next-files-run"
ADAPTER = Path.home() / ".local/share/local-ai-mobile"
DEBIAN = ["proot-distro", "login", "debian", "--user", "jensen"]


def cool():
    """Wait until the phone is at 38.5 C or below."""
    for _ in range(45):
        s = json.loads(subprocess.check_output(["termux-battery-status"], timeout=12))
        if s["percentage"] <= 24:
            raise SystemExit("Charge the phone first")
        if 0 < s["temperature"] <= 38.5:
            return s["temperature"]
        print("Cooling", s["temperature"], flush=True)
        time.sleep(15)
    raise SystemExit("Cooling timeout")


@contextlib.contextmanager
def exclusive():
    OUT.mkdir(mode=0o700, exist_ok=True)
    with (Path.home() / ".omp-prefix-benchmark.lock").open("a") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        subprocess.run(["python3", str(ADAPTER / "omp_api.py"), "ensure"], check=True, timeout=180)
        yield
