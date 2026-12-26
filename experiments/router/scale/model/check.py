"""Check the frozen sources, synthetic corpus and published diagnostics offline."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

base = Path(__file__).resolve().parent
root = base.parents[1]
ref = json.loads((base / 'reference.json').read_text())
report = json.loads((base / 'dev-summary.json').read_text())
sha = ref['sha256']


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


manifest = {}
for line in (base / 'runtime.sha256').read_text().splitlines():
    hash_value, name = line.split(maxsplit=1)
    manifest[name] = hash_value
assert manifest == sha['runtime']
for entry in ('scale/model/infer.mjs', 'scale/model/labels.json', 'selective/encoder.mjs'):
    assert digest(root / entry) == manifest[entry], entry
assert digest(base / 'train.py') == sha['inputs']['train.py']
with TemporaryDirectory() as work:
    model = Path(work) / 'scale/model'
    model.mkdir(parents=True)
    shutil.copyfile(base / 'phrases.txt', model / 'phrases.txt')
    subprocess.run([sys.executable, str(base / 'prepare.py')], cwd=work, check=True)
    assert digest(model / 'labels.json') == sha['inputs']['labels.json']
    normalized = set()
    for split, key in (('train', 'training'), ('dev', 'calibration')):
        path = model / (split + '.json')
        assert digest(path) == sha['inputs'][path.name], path.name
        rows = json.loads(path.read_text())
        assert Counter(d['kind'] for d in rows) == report[key]
        for row in rows:
            text = ''.join(c for c in row['q'].lower() if c.isalnum())
            assert text not in normalized
            normalized.add(text)
assert report['overlap_after_normalization'] == 0
assert [policy['seed'] for policy in ref['policies']] == [226, 473]
for policy, check in zip(ref['policies'], ref['host_checks']):
    seed = str(policy['seed'])
    counts = report['seeds'][seed]
    assert check['seed'] == policy['seed'] and check['worst'] < 2e-6
    assert sum(report['training'].values()) == policy['train']
    assert sum(report['calibration'].values()) == counts['all']['rows'] == policy['dev']
    for key, value in counts['all'].items():
        assert sum(counts[group][key] for group in report['calibration']) == value
    for name, row in counts.items():
        assert 0 <= row['right'] + row['wrong'] <= row['reviewed'] <= row['rows']
        assert row['right'] + row['wrong'] + row['skip'] == row['rows']
        assert 0 <= row['rank1'] <= row['rank3'] <= row['actionable']
    for key in ('right', 'wrong', 'denied', 'skip'):
        assert counts['all'][key] == policy['review'][key] == check['totals'][key]
    assert counts['all']['rank1'] == check['exact']
    assert counts['all']['rank3'] == check['top3']
    policy_bytes = (json.dumps(policy, indent=2) + '\n').encode()
    assert hashlib.sha256(policy_bytes).hexdigest() == sha['outputs']['seed' + seed + '/policy.json']
    for name in ('policy.json', 'proposer.bin', 'reviewer.bin'):
        relative = 'seed' + seed + '/' + name
        assert sha['outputs'][relative] == manifest['scale/model/' + relative]
print('Verified synthetic corpus hashes, frozen sources and both calibration summaries.')
