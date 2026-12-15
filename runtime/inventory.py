"""Read an optional local app inventory. Never fetch or update it here."""
from datetime import datetime, timezone
import json
from pathlib import Path

SNAPSHOT = Path("/data/data/com.termux/files/home/.local/share/local-ai-mobile/installed-apps.json")


def apps(name="", count=False):
    if not SNAPSHOT.is_file():
        return "No local app inventory available."
    data = json.loads(SNAPSHOT.read_text())
    stamp = datetime.fromtimestamp(data["time"], timezone.utc).isoformat()
    rows = data["apps"]
    if count:
        return f"App snapshot {stamp} (not live). {len(rows)} entries."
    matches = [r for r in rows if name.casefold() in (r["name"] + " " + r["id"]).casefold()]
    return json.dumps({"snapshot_utc": stamp, "live": False, "matches": len(matches),
                       "apps": [{"name": r["name"][:96], "id": r["id"][:160]} for r in matches[:15]]})
