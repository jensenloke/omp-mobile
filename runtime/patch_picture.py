"""Add the picture route to the phone adapter. Usage: python3 -IB patch_picture.py INPUT OUTPUT

Apply after any photo or file patches. It adds two blocks and changes nothing else.
Copy picture_service.py, vision_look.py and phone_review.py beside the adapter.
Removing the feature means restoring INPUT.
"""
import hashlib
from pathlib import Path
import sys

ROUTE = b'        if self.path == "/v1/omp/battery":\n            return self.omp_battery()\n'
ROUTE_INSERT = b'''        if self.path == "/v1/omp/picture":
            import picture_service
            return picture_service.handle(self, phone, npu, QUEUE)
'''
CALL = b'    if args in ({"op": "phone_review", "query": "screenshots"},'
CALL_INSERT = b'''    if args.get("op") == "picture_look":
        # Echo the approved call without waking a model. The token is checked later.
        review = args.get("review", "")
        if (set(args) != {"op", "review"} or len(review) != 32
                or any(c not in "0123456789abcdef" for c in review)):
            return None
        return "", {"id": "call_read_" + uuid.uuid4().hex[:16], "type": "function",
                    "function": {"name": "workbench", "arguments": json.dumps(args)}}
'''


def patched(source):
    if b"picture_look" in source or source.count(ROUTE) != 1 or source.count(CALL) != 1:
        raise ValueError("Adapter changed or already patched. Review before updating.")
    result = source.replace(ROUTE, ROUTE + ROUTE_INSERT).replace(CALL, CALL_INSERT + CALL)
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
    print(hashlib.sha256(candidate).hexdigest())
