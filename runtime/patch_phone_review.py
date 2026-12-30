"""Build a new optional OMP adapter. Usage: python3 -IB patch_phone_review.py INPUT OUTPUT"""
import hashlib
from pathlib import Path
import sys

# Match just the audited functions so unrelated device changes survive byte for byte.
EXPECTED = (
    (b"def required_read(data):", b"def file_analysis(",
     "14654632c4aecda3cbb2bf8ac97df4face0cc741eb41edabdfb0abcb85e97da2"),
    (b"def lab_call(text):", b"def tool_call(",
     "db9dac938554e8e71b235b3416b584ee63aabaa21b8ab130171adcbddbdc86c6"),
)
ANCHOR = b'    if (args not in ({"op": "list", "path": "."}, {"op": "device_stats"},'
BRANCH = b'''    # Only the client can supply this closed schema. It authorizes execution separately.
    if args in ({"op": "phone_review", "query": "screenshots"},
                {"op": "phone_review", "query": "screen_text"}):
        if (set(schema) != {"type", "properties", "required", "additionalProperties"}
                or any(set(prop) != {"type", "enum"} for prop in props.values())):
            return None
        return "", {"id": "call_read_" + uuid.uuid4().hex[:16], "type": "function",
                    "function": {"name": "workbench", "arguments": json.dumps(args)}}
'''


def patched(source):
    for start, end, digest in EXPECTED:
        if source.count(start) != 1 or source.count(end) != 1:
            raise ValueError("Unrecognized adapter layout")
        block = source[source.index(start):source.index(end)]
        if hashlib.sha256(block).hexdigest() != digest:
            raise ValueError("Adapter functions changed or already patched. Review before updating.")
    if source.count(ANCHOR) != 1:
        raise ValueError("Expected one required_read insertion point")
    result = source.replace(ANCHOR, BRANCH + ANCHOR)
    compile(result, "omp_api.py", "exec")
    return result


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    try:
        candidate = patched(Path(sys.argv[1]).read_bytes())
        with open(sys.argv[2], "xb") as output:
            output.write(candidate)
    except (OSError, ValueError, SyntaxError) as exc:
        sys.exit(str(exc))
