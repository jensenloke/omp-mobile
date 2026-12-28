import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { classes, decide, load } from './infer.mjs'
const read = (n) => JSON.parse(readFileSync(new URL(n, import.meta.url)))
const dev = read('dev.json')
const ref = read('calibration.json')['1637']
const previous = await (await import(pathToFileURL(resolve('scale/model/infer.mjs')))).load()
const gate = await load()
const empty = () =>
  Object.fromEntries(classes.map((y) => [y, Object.fromEntries(classes.map((pred) => [pred, 0]))]))
const all = empty(),
  referred = empty()
for (const row of dev) {
  const { action, prob } = await gate(row.q, 20)
  assert.ok(prob && Object.values(prob).every((t) => Number.isFinite(t) && 0 <= t && t <= 1))
  assert.equal(action, decide(prob, ref.referred.policy))
  all[row.action][action]++
  if ((await previous(row.q)).choice === 'skip') referred[row.action][action]++
}
assert.deepEqual(referred, ref.referred.grid)
assert.deepEqual(all, ref.all.grid)
for (const bad of [null, '', '   ', 'x'.repeat(513), 'word '.repeat(70)])
  assert.deepEqual(await gate(bad), { action: 'clarify', prob: null, reason: 'unencodable' })
await assert.rejects(gate('sample', 10))
assert.equal(decide({ allow: 0.99, stop: 0.005, clarify: 0.005 }, { allow: 0.9999, stop: 0.8 }), 'clarify')
assert.equal(decide({ allow: 0.9999, stop: 0.0001, clarify: 0 }, { allow: 0.9999, stop: 0.8 }), 'allow')
assert.equal(decide({ allow: 0.15, stop: 0.8, clarify: 0.05 }, { allow: 0.9999, stop: 0.8 }), 'stop')
assert.throws(() => decide({ allow: NaN, clarify: NaN, stop: NaN }, ref.referred.policy))
await gate.release()
console.log(
  'Reference ONNX decisions verified on',
  dev.length,
  'development examples and',
  ref.referred.n,
  'referrals. Edge and threshold checks passed.',
)
