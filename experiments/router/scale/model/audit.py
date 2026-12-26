"""Report fixed-policy dev diagnostics only. Never read test prompts."""
from collections import Counter
import json
from pathlib import Path
import struct

base = Path('scale/model')
def read(name):
    return json.loads((base / (name + '.json')).read_text())

labels = read('labels')
train, dev = read('train'), read('dev')
def norm(s):
    return ''.join(c for c in s.lower() if c.isalnum())

norms = [norm(row['q']) for row in train + dev]
assert len(set(norms)) == len(norms)
report = {
    'training': dict(sorted(Counter(row['kind'] for row in train).items())),
    'calibration': dict(sorted(Counter(row['kind'] for row in dev).items())),
    'overlap_after_normalization': 0,
    'seeds': {}
}
decisions = []
for seed in [226, 473]:
    path = 'seed' + str(seed)
    policy = read(path + '/policy')['review']
    probs = list(struct.iter_unpack('<41f', (base / path / 'parity.f32').read_bytes()))
    assert len(probs) == len(dev)
    out = {}
    picks = []
    for group in ['all'] + list(report['calibration']):
        counts = {k: 0 for k in ('rows', 'actionable', 'rank1', 'rank3', 'reviewed', 'right', 'wrong', 'denied', 'skip')}
        for row, scores in zip(dev, probs):
            if group != 'all' and row['kind'] != group:
                continue
            counts['rows'] += 1
            k = max(range(21), key=scores.__getitem__)
            ranks = sorted(range(20), key=scores.__getitem__, reverse=True)
            target = labels.index(row['target'])
            if target != 20:
                counts['actionable'] += 1
                counts['rank1'] += ranks[0] == target
                counts['rank3'] += target in ranks[:3]
            reviewed = k != 20 and scores[k] >= policy['cut']
            counts['reviewed'] += reviewed
            pick = k if reviewed and scores[21 + k] >= policy['approval'] else 20
            counts['skip'] += pick == 20
            counts['right'] += pick != 20 and pick == target
            counts['wrong'] += pick != 20 and pick != target
            counts['denied'] += pick != 20 and target == 20
            if group == 'all':
                picks.append(pick)
        out[group] = counts
    for key in ['right', 'wrong', 'denied', 'skip']:
        assert out['all'][key] == policy[key]
    report['seeds'][str(seed)] = out
    decisions.append(picks)
report['agreement_including_skips'] = sum(a == b for a, b in zip(*decisions))
print(json.dumps(report, indent=2))
