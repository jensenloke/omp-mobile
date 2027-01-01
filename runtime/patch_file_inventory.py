"""Adapter change for file_inventory, on top of the audited photo patch."""
import hashlib
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import patch_photo_inventory as photo

INSERT = photo.INSERT.replace(b'== "photo_inventory":', b'== "file_inventory":').replace(
    b'args["query"] not in ("stats","list")',
    b'args["query"] not in {a+"."+b for a in ("stats","list")\n'
    b'                    for b in ("video","audio","document","spreadsheet","pdf")}',
).replace(b'args["query"] != "list"', b'not args["query"].startswith("list.")')


def patched(source):
    """Accepts the audited adapter, with or without the photo patch already applied."""
    if source.count(photo.INSERT) == 1:
        source = source.replace(photo.INSERT, b'')
    result = photo.patched(source).replace(photo.ANCHOR, INSERT + photo.ANCHOR)
    compile(result, 'omp_api.py', 'exec')
    return result


if __name__ == '__main__':
    new = patched(Path(sys.argv[1]).read_bytes())
    with open(sys.argv[2], 'xb') as f:
        f.write(new)
    print(hashlib.sha256(new).hexdigest())
