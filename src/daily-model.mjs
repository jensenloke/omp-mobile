// One standalone user turn per process. The caller owns context, permissions,
// fallback and execution. Nothing from the prompt becomes a command or path.
import {createHash} from 'node:crypto'
import {readFileSync, realpathSync} from 'node:fs'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'

const fields = new Map([
  ['battery', ['percentage', 'status', 'plugged', 'health', 'temperature']],
  ['storage', ['free', 'used', 'total']]
])
const scaleFields = new Set(['memory', 'model', 'android', 'chipset', 'sdk', 'appcount'])
const abstain = {choice: null, source: 'abstain', reviewed: false, ready: 1}
const unavailable = {...abstain, ready: 0}

function verify(manifest) {
  for (const line of readFileSync(new URL(manifest, import.meta.url), 'utf8').trim().split('\n')) {
    const [digest, file] = line.split('  ')
    // Imported modules resolve dependencies relative to their real paths.
    if (realpathSync(file) !== resolve(file) ||
        createHash('sha256').update(readFileSync(file)).digest('hex') !== digest) {
      throw Error('Model bundle mismatch')
    }
  }
}
const moduleAt = file => import(pathToFileURL(resolve(file)).href)

async function scale(text) {
  // The shared encoder and vocabulary were checked in readings.sha256.
  verify('./daily-model.sha256')
  const {heads} = await moduleAt('scale/model/infer.mjs')
  const {init} = await moduleAt('selective/encoder.mjs')
  const embed = await init('model_qint8_arm64.onnx')
  const x = await embed(text)
  if (!x) return abstain
  const {score, approval, reviewed, choice} = heads(226)(x)
  const evidence = reviewed ? {score, reviewed, approval} : {score, reviewed}
  if (!reviewed || !(score >= .99 && approval >= .99) || !scaleFields.has(choice)) {
    return {...abstain, ...evidence}
  }
  return {choice, source: 'scale', ready: 1, ...evidence}
}

async function decide(text, root) {
  // The frozen model loaders read relative to cwd. This is a CLI, never an
  // in-process plugin. Verify each bundle before loading its JS or weights.
  process.chdir(realpathSync(root))
  verify('./readings.sha256')
  const {load, route} = await moduleAt('active/engine.mjs')
  const {head} = await moduleAt('active/flag.mjs')
  const lead = await load('lead')
  let proposed
  try {
    proposed = await lead(text)
  } catch (error) {
    if (error.message === 'invalid encoded input') return abstain
    throw error
  }
  const policy = JSON.parse(readFileSync('rank/locked.json', 'utf8')).ranker
  const group = route(proposed, policy, {
    source: 'user', standalone: true, pending: false, allowed: new Set(fields.keys())
  })
  if (group === 'pass') return scale(text)
  if (!fields.get(group)?.includes(proposed.field)) return abstain

  // Same thresholds as the frozen active experiment. Only uncertain proposals
  // need the second model. No rejected candidate can fall through to scale.
  const {z} = head('lead')(proposed.x)
  const p = z.map(v => 1 / z.reduce((sum, x) => sum + Math.exp(x - v), 0))
  const direct = p[0], risk = p[2] + p[3]
  const evidence = {direct, risk, reviewed: false}
  if (!(risk < .8)) return {...abstain, ...evidence}
  if (direct < .9) {
    const {reviewer} = await moduleAt('active/single.mjs')
    const check = await reviewer('audit')
    const {probability} = await check(text, proposed)
    evidence.reviewed = true
    evidence.approval = probability
    if (!(probability >= .8)) return {...abstain, ...evidence}
  }
  return {choice: proposed.field, source: 'active', ready: 1, ...evidence}
}

async function main() {
  if (process.argv.length !== 3 || !process.argv[2]) return unavailable
  const chunks = []
  let size = 0
  for await (const chunk of process.stdin) {
    size += chunk.length
    if (size > 4096) return unavailable
    chunks.push(chunk)
  }
  const input = JSON.parse(Buffer.concat(chunks).toString('utf8'))
  if (typeof input?.text !== 'string' || !input.text.trim() ||
      input.text.length > 512 || Object.keys(input).length !== 1) return unavailable
  return decide(input.text, process.argv[2])
}

// Don't forward exception text or echo private prompts to the plugin's logs.
const result = await main().catch(() => unavailable)
process.stdout.write(JSON.stringify(result) + '\n')
