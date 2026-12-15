"""Read an optional local app inventory. Never fetch or update it here."""
from datetime import datetime, timezone
import json
from pathlib import Path

SNAPSHOT = Path.home() / ".local/state/omp-mobile/installed-apps.json"
TERMUX_SNAPSHOT = Path("/data/data/com.termux/files/home/.local/share/local-ai-mobile/installed-apps.json")


def apps(name="", count=False):
    path = SNAPSHOT if SNAPSHOT.is_file() else TERMUX_SNAPSHOT
    if not path.is_file():
        return "No local app inventory available."
    try:
        data = json.loads(path.read_text())
        stamp = datetime.fromtimestamp(data["time"], timezone.utc).isoformat()
        rows = data["apps"]
        if not isinstance(rows, list) or not all(
            isinstance(row, dict) and isinstance(row.get("name"), str) and isinstance(row.get("id"), str)
            for row in rows
        ):
            return "App inventory unavailable."
    except (OSError, TypeError, ValueError, KeyError, OverflowError):
        return "App inventory unavailable."
    if count:
        unit = "entry" if len(rows) == 1 else "entries"
        return f"App snapshot {stamp} (not live). {len(rows)} {unit}."
    matches = [r for r in rows if name.casefold() in (r["name"] + " " + r["id"]).casefold()]
    return json.dumps({"snapshot_utc": stamp, "live": False, "matches": len(matches),
                       "apps": [{"name": r["name"][:96], "id": r["id"][:160]} for r in matches[:15]]})
