"""Check this source snapshot offline without importing the experiment scripts."""
import ast
import json
from collections import Counter
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent
counts = Counter()
for file in sorted(root.rglob("*")):
    if any(part in {"node_modules", ".venv", "__pycache__"} for part in file.parts):
        continue
    if not file.is_file():
        continue
    ext = file.suffix
    if ext == ".py":
        ast.parse(file.read_text(), filename=str(file))
    elif ext == ".sh":
        subprocess.run(["bash", "-n", str(file)], check=True)
    elif ext in {".js", ".mjs"}:
        subprocess.run(["node", "--check", str(file)], check=True)
    elif ext == ".json":
        json.loads(file.read_text())
    else:
        continue
    counts[ext] += 1

summary = json.loads((root / "balanced/summary.json").read_text())
assert len(summary) == 29
for name, data in summary.items():
    by = data["by"]
    assert data["main"] == [
        sum(by[key][i] for key in ("read", "typo", "pass", "stoptypo"))
        for i in range(3)
    ], name
    for key in ("read", "typo", "pass", "stoptypo"):
        assert 0 <= sum(by[key]) <= 256, (name, key)
    assert 0 <= data["complete"] <= 256 and 0 <= data["both"] <= 64
    assert data["lat"] == sorted(data["lat"])
policies = json.loads((root / "balanced/locked.json").read_text())
for name in ("focus", "pairs", "fields", "seed2"):
    assert policies[name] == policies["expanded"]
print("Verified", dict(counts), "and all 29 balanced study results")

for study, expected in [('reversal', 33), ('span', 37), ('rank', 41), ('candidate', 45)]:
    results = json.loads((root / study / 'summary.json').read_text())
    assert len(results) == expected
    for name, result in results.items():
        assert result['lat'] == sorted(result['lat'])
        for kind, values in result['by'].items():
            n = {'flip': 768, 'free': 32, 'neither': 384}.get(kind, 128)
            assert 0 <= values[3] <= n
            if values[0] is not None:
                assert sum(values[:3]) == values[3], (study, name, kind)
    print(study, len(results), 'methods checked')

cascade = json.loads((root / 'cascade/summary.json').read_text())
assert len(cascade) == 5
for name, data in cascade.items():
    for metric in ('n', 'correct', 'wrong', 'unwanted', 'calls'):
        assert data['all'][metric] == sum(
            data[s][metric] for s in ('simple', 'competing', 'neither', 'guard', 'free')
        ), (name, metric)
    assert data['all']['n'] == 1696
    assert data['all']['median'] <= data['all']['p95']
for metric in ('correct', 'wrong', 'unwanted'):
    assert cascade['always']['all'][metric] == cascade['approved']['all'][metric]
assert len(json.loads((root / 'cascade/gate.json').read_text())['coef']) == 384
print('Verified five selective verification variants and gate dimensions')

cancellations = json.loads((root / 'cancel/summary.json').read_text())
assert len(cancellations) == 17
for key, row in cancellations.items():
    for section, parts in {
        'cancelled': ('cancel', 'withdraw'), 'changed': ('switch', 'restore'),
        'ordinary': ('clean', 'typo'),
        'all': ('cancelled', 'changed', 'ordinary', 'keep', 'guard')
    }.items():
        for metric in ('n', 'correct', 'wrong', 'unwanted'):
            assert row[section][metric] == sum(row[x][metric] for x in parts), (key, section, metric)
    assert row['all']['n'] == 1280
    assert row['cancelled']['n'] == row['changed']['n'] == 352
    assert row['triples'] <= min(row['keep']['correct'], row['switch']['correct'])
    assert row.get('ms', []) == sorted(row.get('ms', []))
stages = json.loads((root / 'cancel/diagnostics.json').read_text())
for key, values in stages.items():
    for case in ('cancel', 'withdraw'):
        assert sum(values[case].get(x, 0) for x in ('unwantedAfterCheck', 'unwantedUnchecked')) == cancellations[key][case]['unwanted']
print('Verified cancellation outcomes and stage attribution')

revision = json.loads((root / 'revision/summary.json').read_text())
audit = json.loads((root / 'revision/sensitivity.json').read_text())
flags = json.loads((root / 'revision/diagnostics.json').read_text())
legacy = json.loads((root / 'revision/tools.json').read_text())
assert len(revision) == 11
for key, row in revision.items():
    for section, parts in {
        'cancelled': ('cancel', 'withdraw'), 'changed': ('switch', 'restore'),
        'ordinary': ('clean', 'typo'),
        'all': ('cancelled', 'changed', 'ordinary', 'keep', 'steady', 'guard')
    }.items():
        for metric in ('n', 'correct', 'wrong', 'unwanted', 'checks'):
            assert row[section][metric] == sum(row[x][metric] for x in parts)
    assert row['all']['n'] == 1408
    assert row['cancelled']['n'] == row['changed']['n'] == 352
    assert row['triples'] <= min(row['keep']['correct'], row['switch']['correct'])
    assert row.get('ms', []) == sorted(row.get('ms', []))
    if key in flags:
        d = flags[key]['cancelled']
        assert d['verified'] + d['unchecked'] == row['cancelled']['unwanted']
        assert flags[key]['revisions']['n'] == 960
    if key in legacy:
        assert legacy[key]['cancelled']['proposed'] == row['cancelled']['unwanted']
for name, stage in [('updated','stage'), ('updated2','stage2')]:
    counts = audit['all'][name]
    assert counts['right'] == revision[name]['switch']['correct']
    assert sum(v for k,v in counts.items() if k.startswith('correct_to_')) == revision[stage]['switch']['correct']
    assert audit['omitFrame8'][name]['switches'] == 240
    assert audit['omitFrame8'][name]['n'] == 1360
print('Verified first-stage revisions, tool and field counts and sensitivity analysis')

verifiers = json.loads((root / 'rethink/summary.json').read_text())
transitions = json.loads((root / 'rethink/diagnostics.json').read_text())
switches = json.loads((root / 'rethink/breakdown.json').read_text())
assert set(verifiers) == set(json.loads((root / 'rethink/methods.json').read_text()))
assert len(verifiers) == 11
for key, row in verifiers.items():
    for section, parts in {
        'cancelled': ('cancel', 'withdraw'), 'changed': ('switch', 'restore'),
        'ordinary': ('clean', 'typo'),
        'all': ('cancelled', 'changed', 'ordinary', 'keep', 'steady', 'guard')
    }.items():
        for metric in ('n', 'correct', 'wrong', 'unwanted', 'checks'):
            assert row[section][metric] == sum(row[x][metric] for x in parts)
    assert row['all']['n'] == 1408 and row['switch']['n'] == 256
    assert row['triples'] <= min(row['keep']['correct'], row['switch']['correct'])
    assert row.get('ms', []) == sorted(row.get('ms', []))
    if key in transitions:
        for section, counts in transitions[key].items():
            assert sum(n for k, n in counts.items() if '_to_' in k) == row[section]['n']
            assert sum(n for k, n in counts.items() if k.endswith('_to_correct')) == row[section]['correct']
            assert sum(n for k, n in counts.items() if k.endswith('_to_wrong')) == row[section]['wrong'] + row[section]['unwanted']
            assert sum(n for k, n in counts.items() if k.startswith('correct_to_')) == verifiers['stage'][section]['correct']
    if key in switches:
        total = switches[key]['all']
        assert total['kept'] + total['rescued'] == row['switch']['correct']
        for metric in ('n','kept','rescued','correct','wrong','correctBefore'):
            assert total[metric] == sum(switches[key]['frame'+str(i)][metric] for i in range(16))
print('Verified second-stage decision transitions and all 16 switch frames')

review = json.loads((root / 'reviewer/summary.json').read_text())
passes = json.loads((root / 'reviewer/diagnostics.json').read_text())
times = json.loads((root / 'reviewer/timing.json').read_text())
assert set(review) == set(json.loads((root / 'reviewer/methods.json').read_text()))
assert len(review) == 12
for name, row in review.items():
    for section, parts in {
        'cancelled': ('cancel', 'withdraw'), 'changed': ('switch', 'restore'),
        'ordinary': ('clean', 'typo'),
        'all': ('cancelled', 'changed', 'ordinary', 'keep', 'steady', 'guard')
    }.items():
        for metric in ('n', 'correct', 'wrong', 'unwanted', 'checks'):
            assert row[section][metric] == sum(row[x][metric] for x in parts)
    assert row['all']['n'] == 1408 and row['switch']['n'] == 256
    if name in passes:
        for section, counts in passes[name].items():
            transitions = {k:v for k,v in counts.items() if '_to_' in k and not k.startswith('checked_')}
            assert sum(transitions.values()) == row[section]['n']
            assert sum(v for k,v in counts.items() if k.startswith('checked_')) == row[section]['checks']
            assert sum(v for k,v in transitions.items() if k.endswith('_to_correct')) == row[section]['correct']
            assert sum(v for k,v in transitions.items() if k.endswith('_to_wrong')) == row[section]['wrong'] + row[section]['unwanted']
            if name != 'previous':
                assert set(transitions) <= {'pass_to_pass','correct_to_correct','correct_to_pass','wrong_to_wrong','wrong_to_pass'}
    if name in times:
        assert times[name]['all']['n'] == times[name]['reviewed']['n'] + times[name]['bypass']['n'] == 320
        assert abs(times[name]['all']['median'] - row['ms'][0]) < 1e-6
print('Verified single-answer reviewer counts, timing and no substitutions')

whole = json.loads((root / 'whole/summary.json').read_text())
routes = json.loads((root / 'whole/methods.json').read_text())
latency = json.loads((root / 'whole/timing.json').read_text())
assert len(routes) == 14 and len(whole) == 17
for name, row in whole.items():
    assert name in routes or name in ('probe_previous', 'probe_updated', 'probe_updated2')
    assert row['all']['n'] == (992 if name.startswith('probe_') else 1696)
    for section, parts in {
        'both': ('same','cross'), 'partial': ('both','extra'), 'single': ('reject','mention'),
        'ordinary': ('clean','typo'), 'cancelled': ('cancel','withdraw'),
        'all': ('partial','single','only','keep','switch','restore','ordinary','cancelled','guard')
    }.items():
        for metric in ('n','correct','wrong','unwanted','checks','uncheckedBad'):
            assert row[section][metric] == sum(row[x][metric] for x in parts), (name,section,metric)
    assert row['triples'] <= min(row['reject']['correct'],row['mention']['correct'],288-row['both']['unwanted'])
    if name in ('checkAll','priorAll','checkAll2'):
        assert row['all']['uncheckedBad'] == 0
    if name in ('previous','updated','updated2','strict','agree'):
        for section in ('all','partial','single','both'):
            assert row[section]['checks'] == whole['previous'][section]['checks']
            assert row[section]['uncheckedBad'] == whole['previous'][section]['uncheckedBad']
for name, timeset in latency.items():
    assert timeset['all']['n'] == timeset['reviewed']['n'] + timeset['bypass']['n'] == 320
print('Verified completeness routing, fixed proposals and bypass counts')

suffice = json.loads((root / 'suffice/summary.json').read_text())
assert set(suffice) == set(json.loads((root / 'suffice/methods.json').read_text()))
for name, row in suffice.items():
    for section, parts in {
        'both': ('same','cross'), 'partial': ('both','extra'), 'single': ('reject','mention'),
        'ordinary': ('clean','typo'), 'cancelled': ('cancel','withdraw'),
        'all': ('partial','single','only','keep','switch','restore','ordinary','cancelled','guard')
    }.items():
        for metric in row[section]:
            assert row[section][metric] == sum(row[x][metric] for x in parts), (name,section,metric)
    assert row['all']['n'] == 1696
    for section, s in row.items():
        if section == 'triples':
            continue
        assert s['n'] == sum(s[z] for z in ('blocked','direct','defer','checks'))
        assert s['direct'] == s['correct'] - s['checkedRight'] + s['directWrong'] + s['uncheckedBad']
    if name in ('checkAll','priorAll','checkAll2'):
        assert row['all']['direct'] == 0
    assert row['triples'] <= min(row['reject']['correct'],row['mention']['correct'],288-row['both']['unwanted'])
print('Verified first-stage sufficiency decisions and route counts')
