"""Extract discriminative slot anchors from annotated synthetic folder spans."""

from collections import Counter
import json, sys
from generate import place

counts = {
    k: Counter(t for q in phrases.split("|") for t in set(q.lower().replace("/", " ").split()))
    for k, phrases in place.items()
}
# Learn frequent, unambiguous tokens of each capability name. They mark
# anonymous mention order only. No token is sufficient to select a tool.
anchors = {
    w: k
    for k, c in counts.items()
    for w, n in c.items()
    if n >= len(place[k].split("|")) / 3 and sum(other[w] for other in counts.values()) == n
}
print(json.dumps(anchors, sort_keys=True))
