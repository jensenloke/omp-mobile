"""Optional phone adapter change for the audited gallery metadata operation."""
import hashlib
from pathlib import Path
import sys

SOURCE_SHA = '74cb1ccf8acd6566d6ceb52527f60df2099bf46377affc18164ecc378a4a23a8'
ANCHOR = b'    if args in ({"op": "phone_review", "query": "screenshots"},'
INSERT = b'''    if args.get("op") == "photo_inventory":
        # Only echo an exact, closed client proposal. No file access or
        # approval happens here. The client owns both, once per call ID.
        expected = {"op","path","query","order","limit","offset","review"}
        if (set(args) != expected or set(schema) != {"type","properties","required","additionalProperties"}
                or any(set(p) != {"type","enum"} for p in props.values())
                or args["path"] not in ("DCIM/Camera","Download","Documents")
                or args["query"] not in ("stats","list") or args["limit"] != "10"
                or args["order"] not in ({"today","yesterday","recent","calendar","all"}
                    | {"days-"+str(i) for i in range(1,32)} | {"top-"+str(i) for i in range(1,101)})):
            return None
        offset,review = args["offset"],args["review"]
        if (not 1 <= len(offset) <= 5 or not offset.isascii() or not offset.isdecimal()
                or str(int(offset)) != offset or int(offset) >= 20000 or int(offset) % 10
                or (offset == "0" and review != "start")
                or (offset != "0" and (args["query"] != "list" or len(review) != 64
                    or any(c not in "0123456789abcdef" for c in review)))):
            return None
        if messages[0].get("content") != ("Call workbench with exactly these arguments. " +
                json.dumps(args, separators=(",", ":"))):
            return None
        return "", {"id":"call_read_"+uuid.uuid4().hex[:16], "type":"function",
                    "function":{"name":"workbench", "arguments":json.dumps(args)}}
'''


def patched(source):
    if hashlib.sha256(source).hexdigest()!=SOURCE_SHA or source.count(ANCHOR)!=1:
        raise ValueError("Adapter changed. Review again before patching.")
    result=source.replace(ANCHOR,INSERT+ANCHOR)
    compile(result,'omp_api.py','exec')
    return result


if __name__=='__main__':
    new=patched(Path(sys.argv[1]).read_bytes())
    with open(sys.argv[2],'xb') as f:
        f.write(new)
    print(hashlib.sha256(new).hexdigest())
