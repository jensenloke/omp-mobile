// Run with an optional private lab directory for the real quantized ONNX checks.
// All prompts here are synthetic. This suite never invokes phone tools.
import assert from 'node:assert/strict'
import {spawnSync} from 'node:child_process'
import {mkdirSync, mkdtempSync, rmSync, writeFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join, resolve} from 'node:path'
import {fileURLToPath} from 'node:url'

const cli = fileURLToPath(new URL('../src/daily-model.mjs', import.meta.url))
const root = process.argv[2] && resolve(process.argv[2])
const unavailable = {choice: null, source: 'abstain', reviewed: false, ready: 0}
let runs = 0

function run(input, dir = root) {
  const args = dir ? [cli, dir] : [cli]
  const result = spawnSync(process.execPath, args, {
    input, encoding: 'utf8', timeout: 20000, cwd: tmpdir()
  })
  assert.ifError(result.error)
  assert.equal(result.status, 0)
  assert.equal(result.stderr, '')
  const value = JSON.parse(result.stdout)
  assert.equal(result.stdout, JSON.stringify(value) + '\n')
  const {choice, source, reviewed, ready, ...scores} = value
  assert.equal(typeof reviewed, 'boolean')
  assert.ok([0, 1].includes(ready))
  assert.equal(choice === null, source === 'abstain')
  for (const [key, score] of Object.entries(scores)) {
    assert.ok(['direct', 'risk', 'score', 'approval'].includes(key))
    assert.ok(Number.isFinite(score) && score >= 0 && score <= 1)
  }
  assert.equal(reviewed, Object.hasOwn(scores, 'approval'))
  runs++
  return value
}

const valid = JSON.stringify({text: 'Show battery percentage'})
assert.deepEqual(run(valid, null), unavailable)
const fixture = mkdtempSync(join(tmpdir(), 'daily-model-test-'))
try {
  for (const raw of ['{', 'null', '{}', '{"text":7}', '{"text":"  "}',
    '{"text":"synthetic","choice":"percentage"}', JSON.stringify({text: 'b'.repeat(513)}),
    ' '.repeat(4097) + valid, valid]) {
    assert.deepEqual(run(raw, root && raw !== valid ? root : fixture), unavailable)
  }
  // A modified loader must be rejected before it is imported.
  mkdirSync(join(fixture, 'active'))
  writeFileSync(join(fixture, 'active', 'engine.mjs'), 'process.exit(67)')
  assert.deepEqual(run(valid, fixture), unavailable)
} finally {
  rmSync(fixture, {recursive: true, force: true})
}

if (root) {
  function expect(text, choice, source) {
    const got = run(JSON.stringify({text}))
    assert.equal(got.ready, 1)
    assert.equal(got.source, source)
    assert.equal(got.choice, choice)
    return got
  }
  for (const [text, choice] of [
    ['Show battery percentage', 'percentage'],
    ['Show charging status', 'status'],
    ['Is my phone plugged in?', 'plugged'],
    ['Show battery health', 'health'],
    ['Show battery temperature', 'temperature'],
    ['Show free disk space', 'free'],
    ['Show used storage', 'used'],
    ['Show total storage', 'total']
  ]) {
    const got = expect(text, choice, 'active')
    assert.ok(got.direct >= .9 && got.risk < .8 && !got.reviewed)
  }
  const reviewed = expect('Check how much charge I have. Actually, no, check the battery temperature.',
    'temperature', 'active')
  assert.ok(reviewed.direct < .9 && reviewed.risk < .8 && reviewed.reviewed && reviewed.approval >= .8)
  const veto = expect('Check battery percentage. Actually, check free storage instead.', null, 'abstain')
  assert.ok(veto.reviewed && veto.approval < .8 && !Object.hasOwn(veto, 'score'))

  for (const [text, choice] of [
    ['Show free RAM', 'memory'],
    ['Show my phone model', 'model'],
    ['Which version of Android is my phone running?', 'android'],
    ['What chipset is in this phone?', 'chipset'],
    ['Show my SDK level', 'sdk'],
    ['Show the number of installed apps', 'appcount']
  ]) {
    const got = expect(text, choice, 'scale')
    assert.ok(got.reviewed && got.score >= .99 && got.approval >= .99)
  }
  // Both heads can agree on an ID that the daily policy does not support.
  const blocked = expect('List recent camera photos', null, 'abstain')
  assert.ok(blocked.reviewed && blocked.approval >= .99)
  const weak = expect('Show total RAM', null, 'abstain')
  assert.ok(weak.reviewed && weak.approval < .99)
  for (const text of ['Check free storage. No, cancel that.', 'Show battery level. Never mind.',
    'Show storage totals and available RAM', 'Explain RAM to me', 'a '.repeat(64)]) {
    expect(text, null, 'abstain')
  }
}
console.log('Daily model checks passed:', runs, root ? '(including private ONNX)' : '(private ONNX skipped)')
