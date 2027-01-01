"""Shared guards for the two phone experiments. Native Termux Python."""
import contextlib, fcntl, json, subprocess, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path.home() / "omp-next-files-run"
ADAPTER = Path.home() / ".local/share/local-ai-mobile"
DEBIAN = ["proot-distro", "login", "debian", "--user", "jensen"]


START_C, PAUSE_C = 40.0, 42.0
_resting = True


def cool():
    """Start at 40 C or below, then keep going until 42 C. Choices, not timings,
    are measured here, and Android reports no throttling there. Pausing before
    every question let the model unload, and each reload made more heat."""
    global _resting
    for _ in range(90):
        s = json.loads(subprocess.check_output(["termux-battery-status"], timeout=12))
        if s["percentage"] <= 24:
            raise SystemExit("Charge the phone first")
        _resting = s["temperature"] > START_C if _resting else s["temperature"] >= PAUSE_C
        if s["temperature"] > 0 and not _resting:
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
