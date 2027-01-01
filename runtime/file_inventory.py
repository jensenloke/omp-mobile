"""Metadata-only videos, documents and audio in one confirmed folder."""

import json
from pathlib import Path
import signal
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from file_search import root
from photo_inventory import InventoryError, collect, local_clock, validate

# The file type is only what the name ends with. src/file-kinds.js has the same list.
SPREADSHEETS = (".xls", ".xlsx", ".xlsm", ".ods", ".csv", ".tsv", ".numbers")
KINDS = {
    "video": (".mp4", ".m4v", ".mov", ".mkv", ".webm", ".3gp", ".3g2", ".avi", ".mpg", ".mpeg"),
    "audio": (".mp3", ".m4a", ".aac", ".wav", ".ogg", ".oga", ".opus", ".flac", ".amr", ".wma"),
    "document": (".pdf", ".doc", ".docx", ".odt", ".rtf", ".txt", ".md", ".ppt", ".pptx", ".odp", ".pages")
    + SPREADSHEETS,
    "spreadsheet": SPREADSHEETS,
    "pdf": (".pdf",),
}


def inventory(req, *, open_folder=root, clock=local_clock):
    if type(req) is not dict or req.get("op") != "file_inventory" or type(req.get("query")) is not str:
        raise InventoryError("arguments")
    query, _, kind = req["query"].partition(".")
    if kind not in KINDS:
        raise InventoryError("arguments")
    # Every other field has exactly the photo reader's closed form.
    offset = validate({**req, "op": "photo_inventory", "query": query})
    accept = lambda name: name.casefold().endswith(KINDS[kind])
    return collect(req, offset, accept, open_folder, clock, query)


def main():
    signal.alarm(14)
    try:
        request = json.loads(sys.stdin.buffer.read(1025))
        data = inventory(request)
    except InventoryError as exc:
        problem = str(exc)
    except FileNotFoundError:
        problem = "missing"
    except PermissionError:
        problem = "access"
    except (OSError, ValueError, TypeError, OverflowError):
        problem = "unavailable"
    else:
        print(json.dumps(data, separators=(",", ":")))
        return 0
    print(problem)
    return 1


if __name__ == "__main__":
    sys.exit(main())
