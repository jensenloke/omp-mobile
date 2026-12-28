// Run from the pre-existing router lab. Only read text and frozen model artifacts.
import fs from 'node:fs'
import { load as loadGate } from '../train/infer.mjs'
import { pathToFileURL } from 'node:url'
import { resolve } from 'node:path'
import assert from 'node:assert/strict'
const root = new URL('../', import.meta.url)
const read = (n) => JSON.parse(fs.readFileSync(new URL(n, root), 'utf8'))
const fromLab = (n) => import(pathToFileURL(resolve(n)).href)
const { trial } = await fromLab('scale/route.mjs')
const { load } = await fromLab('scale/model/infer.mjs')
const started = performance.now()
const infer = await load()
const baseLoad = performance.now() - started
const start = performance.now()
const gate = await loadGate()
const primaryLoad = performance.now() - start
const fresh = read('blind/questions.json')
const history = read('eval/historical.json')
const fail = () => {
  throw Error('unexpected call')
}
assert.equal(fresh.length, 120)
assert.equal(history.length, 32)
const predictions = []
let referrals = 0
for (const [set, items] of [
  ['fresh', fresh],
  ['historical', history],
]) {
  for (const [i, row] of items.entries()) {
    assert.equal(i, row.i)
    assert.deepEqual(Object.keys(row).sort(), ['i', 'q'])
    assert(typeof row.q === 'string' && row.q.trim().length > 0)
    const job = { mode: 'mini', q: row.q, size: 20 }
    const b = await trial(job, { infer, ask: fail, execute: fail, dry: true })
    assert(!b.attempted && b.calls.length === 0 && ['abstain', 'argument', 'proposed'].includes(b.stage))
    const out = { i, set, stage: b.stage, id: b.id, arg: b.arg ?? null, baseMs: b.ms }
    if (b.stage === 'abstain') {
      assert.equal(b.id, 'skip')
      const t = performance.now()
      const a = await gate(row.q, 20)
      out.gateMs = performance.now() - t
      assert(['allow', 'stop', 'clarify'].includes(a.action))
      out.action = a.action
      out.prob = a.prob
      referrals++
    }
    predictions.push(out)
  }
}
await gate.release()
const t = performance.now()
const replica = await loadGate(new URL('train/s2017/', root))
const repeatLoad = performance.now() - t
for (const p of predictions)
  if (p.stage === 'abstain') {
    const { q } = (p.set === 'fresh' ? fresh : history)[p.i]
    const result = await replica(q, 20)
    p.replica = result.action
  }
await replica.release()
let denials = 0
for (const { q } of fresh) {
  const r = await trial(
    { q, mode: 'hybrid', size: 20, denied: true },
    { infer: fail, ask: fail, execute: fail, dry: true },
  )
  assert(!r.attempted && r.calls.length === 0 && r.stage === 'denied' && !r.error)
  denials++
}
const out = { baseLoad, primaryLoad, repeatLoad, referrals, denials, predictions }
const filename = process.argv[2] || 'phone.json'
assert(['phone.json', 'host.json'].includes(filename))
fs.writeFileSync(new URL('eval/' + filename, root), JSON.stringify(out) + '\n', { mode: 0o600, flag: 'wx' })
console.log('Finished', predictions.length, 'questions', referrals, 'referrals', denials, 'permission blocks')
