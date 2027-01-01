"""Give the continuation specialist in-domain alternatives to withdrawing.

Reusing a pending search can look like a continuation even when the speaker
is just supplying a folder. Those are not navigation requests. A retracted
folder is not always a retracted task.
"""
from collections import Counter
from pathlib import Path
from unicodedata import normalize
import hashlib
import json
import random
import sys


def key(s):
    return hashlib.sha256(''.join(c for c in normalize('NFKC', s).casefold() if c.isalnum()).encode()).hexdigest()


def supplement(navigation, proposal, scope):
    rng = random.Random(30522)
    data = {key(q): (q, t) for q, t in navigation}
    for q, target, *_ in proposal:
        if target in ('scope', 'ambiguous'):
            data.setdefault(key(q), (q, 'other'))
    for cls, n in [('supported', 3600), ('withdraw', 3600), ('outside', 900), ('device', 900)]:
        for q, t in rng.sample([r for r in scope if r[1] == cls], n):
            data.setdefault(key(q), (q, 'cancel' if t == 'withdraw' else 'other'))
    return data


if __name__ == '__main__':
    data = supplement(*(json.loads(Path(name).read_bytes()) for name in sys.argv[1:4]))
    reserved = set(Path(sys.argv[4]).read_text().splitlines())
    rows = [v for k, v in data.items() if k not in reserved]
    if len(sys.argv) > 5:
        Path(sys.argv[5]).write_text(''.join(v+'\n' for v in sorted(data.keys() & reserved)))
    print(len(rows), Counter(t for _, t in rows), file=sys.stderr)
    json.dump(rows, sys.stdout, ensure_ascii=False)
