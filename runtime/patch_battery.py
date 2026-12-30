"""Generate a separate phone adapter. Usage: python3 -IB patch_battery.py INPUT OUTPUT"""
import hashlib
import os
from pathlib import Path
import sys

BASE = "b636bfea011308150d0763b8f8781e4e6bb3b91b586b78b876ff4a48b50c1d36"
ROUTE = b'        if self.path != "/v1/chat/completions":\n'
DISPATCH = b'''        if self.path == "/v1/omp/battery":
            return self.omp_battery()
'''
HEADER = b'        self.send_header("Content-Type","application/json")\n'
NO_STORE = b'''        if self.path == "/v1/omp/battery":
            self.send_header("Cache-Control","no-store")
'''
POST = b'    def do_POST(self):\n'
FEATURE = b'''    def omp_battery(self):
        # do_POST already authenticated the request. No prompt or command input.
        self.close_connection = True
        if phone.LOCAL is not True or self.client_address[0] != "127.0.0.1":
            return self.error(404, "Unknown route")
        h = self.headers
        if (len(h.get_all("Authorization", [])) != 1 or
                h.get_all("X-OMP-Battery") != ["1"] or
                h.get_all("Content-Type") != ["application/json"] or
                h.get_all("Content-Length") != ["2"] or
                "Transfer-Encoding" in h or "Content-Encoding" in h or
                self.rfile.read(2) != b"{}"):
            return self.error(400, "Expected an opted-in empty battery request.")

        def unique(pairs):
            obj = dict(pairs)
            if len(obj) != len(pairs):
                raise ValueError()
            return obj

        def invalid(_):
            raise ValueError()

        try:
            raw = workbench.read_command("termux-battery-status", timeout=6)
            if type(raw) is not str or len(raw) > 8192:
                raise ValueError()
            data = json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)
            if type(data) is not dict or data.get("present", True) is not True or "error" in data:
                raise ValueError()
            level, temp = data["percentage"], data["temperature"]
            if (type(level) is not int or not 0 <= level <= 100 or
                    type(temp) not in (int, float) or not -80 <= temp <= 150 or
                    data["status"] not in {"CHARGING", "DISCHARGING", "NOT_CHARGING", "FULL", "UNKNOWN"} or
                    data["plugged"] not in {"PLUGGED_AC", "PLUGGED_USB", "PLUGGED_WIRELESS",
                                            "PLUGGED_DOCK", "UNPLUGGED", "UNKNOWN"} or
                    data["health"] not in {"GOOD", "COLD", "OVERHEAT", "OVER_VOLTAGE", "DEAD",
                                           "UNSPECIFIED_FAILURE", "UNKNOWN"}):
                raise ValueError()
            result = {k: data[k] for k in ("percentage", "status", "plugged", "temperature", "health")}
        except (OSError, UnicodeError, subprocess.SubprocessError, ValueError, TypeError, KeyError, RecursionError):
            return self.error(503, "Battery reading unavailable.")
        return self.reply(200, result)

'''


def patched(source):
    if hashlib.sha256(source).hexdigest() != BASE:
        raise ValueError("Expected the verified phone review adapter. Refusing drift or a repeated patch.")
    for anchor, block in ((HEADER, NO_STORE), (POST, FEATURE), (ROUTE, DISPATCH)):
        if source.count(anchor) != 1:
            raise ValueError("Unexpected adapter layout")
        source = source.replace(anchor, block + anchor)
    compile(source, "omp_api.py", "exec")
    return source


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    os.umask(0o077)
    try:
        candidate = patched(Path(sys.argv[1]).read_bytes())
        with open(sys.argv[2], "xb") as output:
            output.write(candidate)
    except (OSError, ValueError, SyntaxError) as exc:
        sys.exit(str(exc))
