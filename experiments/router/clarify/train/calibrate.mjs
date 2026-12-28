// Frozen development-only objective. Call from the existing private lab root.
import { readFileSync, writeFileSync, copyFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'
import { scorer, classes, decide } from './infer.mjs'
const { load } = await import(pathToFileURL(resolve('scale/model/infer.mjs')))
const here = new URL('.', import.meta.url)
const read = (file, base = here) => JSON.parse(readFileSync(new URL(file, base)))
const write = (file, x, base = here) => writeFileSync(new URL(file, base), JSON.stringify(x, null, 2) + '\n')
const dev = read('dev.json')
const old = await load()
const deferred = []
for (const row of dev) deferred.push((await old(row.q)).choice === 'skip')
const matrix = () =>
  Object.fromEntries(classes.map((y) => [y, Object.fromEntries(classes.map((pred) => [pred, 0]))]))
const compute = (ys, probs, policy) => {
  const grid = matrix()
  let n = 0,
    utility = 0,
    badAllow = 0,
    ok = 0
  for (const i of ys) {
    const actual = dev[i].action,
      pred = decide(probs[i], policy)
    n++
    grid[actual][pred]++
    if (pred === actual) {
      utility++
      ok++
    } else if (pred === 'allow') {
      badAllow++
      utility -= 12
    } else if (pred === 'stop') utility -= 3
    else utility--
  }
  return { policy, n, grid, utility, badAllow, ok }
}
const summary = {}
const all = Array.from(dev.keys()),
  subset = all.filter((i) => deferred[i])
console.log('Development rows', all.length, 'referred', subset.length)
for (const seed of [1637, 2017]) {
  const base = new URL('s' + seed + '/', here)
  const model = await scorer(base)
  const { ids, scores } = read('parity.json', base)
  let same = 0,
    maxDelta = 0
  for (const i of ids.keys()) {
    const ref = scores[i],
      out = await model.logits(ids[i].filter(Boolean))
    if (ref.indexOf(Math.max(...ref)) === out.indexOf(Math.max(...out))) same++
    maxDelta = Math.max(maxDelta, ...out.map((v, j) => Math.abs(v - ref[j])))
  }
  assert.equal(ids.length, 48)
  assert.equal(same, ids.length, 'Quantization changed the winning class')
  console.log('Model', seed, 'parity', same, '/', ids.length, maxDelta)
  const probs = []
  for (const row of dev) {
    const p = await model.classify(row.q)
    assert.ok(p)
    probs.push(p)
  }
  const candidates = []
  const grid = [0.5, 0.7, 0.8, 0.9, 0.95, 0.98, 0.99, 0.995, 0.999]
  for (const allow of [...grid, 0.9999])
    for (const stop of grid) candidates.push(compute(subset, probs, { allow, stop }))
  candidates.sort(
    (x, y) =>
      y.utility - x.utility ||
      x.badAllow - y.badAllow ||
      y.ok - x.ok ||
      x.policy.allow - y.policy.allow ||
      x.policy.stop - y.policy.stop,
  )
  const selected = candidates[0],
    policy = selected.policy
  write('policy.json', policy, base)
  summary[seed] = {
    seed,
    train: read('run.json', base),
    parity: { same, n: ids.length, maxDelta },
    referred: selected,
    all: compute(all, probs, policy),
  }
  console.log('Development, referrals only', selected)
  await model.release()
}
write('calibration.json', summary)
for (const file of ['gate.onnx', 'net.bin', 'policy.json'])
  copyFileSync(new URL('s1637/' + file, here), new URL(file, here))
