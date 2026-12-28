// Tested as a separate gate after a fixed reviewer referral, before asking Qwen.
import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { resolve } from 'node:path'
import { pathToFileURL, fileURLToPath } from 'node:url'

export const classes = ['allow', 'clarify', 'stop']
const packed = (base, file) => new URL(file, base)
export function decide(prob, policy) {
  const { allow, clarify, stop } = prob
  if (![policy.allow, policy.stop].every((x) => Number.isFinite(x) && x >= 0.5 && x <= 1))
    throw Error('Invalid score floors')
  if (
    !classes.every((name) => Number.isFinite(prob[name]) && prob[name] >= 0 && prob[name] <= 1) ||
    Math.abs(allow + clarify + stop - 1) > 1e-6
  )
    throw Error('Invalid model probabilities')
  if (allow > clarify && allow > stop && allow >= policy.allow) return 'allow'
  if (stop > allow && stop > clarify && stop >= policy.stop) return 'stop'
  return 'clarify'
}
export async function scorer(base = new URL('.', import.meta.url)) {
  const ort = createRequire(resolve('package.json'))('onnxruntime-node')
  const { embed } = await import(pathToFileURL(resolve('candidate/words.mjs')))
  const session = await ort.InferenceSession.create(fileURLToPath(packed(base, 'gate.onnx')), {
    intraOpNumThreads: 2,
    interOpNumThreads: 1,
  })
  const data = readFileSync(packed(base, 'net.bin'))
  if (data.length !== 385 * 3 * 4) throw Error('Invalid head dimensions')
  const w = new Float32Array(Uint8Array.from(data).buffer)
  if (!w.every(Number.isFinite)) throw Error('Invalid head weights')
  const tensor = (a) => new ort.Tensor('int64', BigInt64Array.from(a, BigInt), [1, a.length])
  async function logits(ids) {
    const result = await session.run({
      input_ids: tensor(ids),
      attention_mask: tensor(ids.map(() => 1)),
      token_type_ids: tensor(ids.map(() => 0)),
    })
    const v = result[session.outputNames[0]].data
    if (v.length !== ids.length * 384) throw Error('Unexpected encoder shape')
    const pool = new Float64Array(384)
    for (let i = 0; i < v.length; i++) pool[i % 384] += v[i]
    const norm = Math.hypot(...pool),
      z = Array.from(w.slice(-3))
    for (let j = 0; j < 384; j++) for (let i = 0; i < 3; i++) z[i] += (pool[j] / norm) * w[j * 3 + i]
    if (!z.every(Number.isFinite)) throw Error('Nonfinite encoder output')
    return z
  }
  async function classify(q) {
    if (typeof q !== 'string' || !q.trim() || q.length > 512) return null
    const ids = await embed(q)
    if (!ids) return null
    const z = await logits(ids),
      v = z.map((t) => Math.exp(t - Math.max(...z))),
      sum = v.reduce((a, b) => a + b)
    return Object.fromEntries(classes.map((name, i) => [name, v[i] / sum]))
  }
  return { logits, classify, release: () => session.release() }
}
export async function load(base = new URL('.', import.meta.url)) {
  const policy = JSON.parse(readFileSync(packed(base, 'policy.json'), 'utf8'))
  if (![policy.allow, policy.stop].every((x) => Number.isFinite(x) && x >= 0.5 && x <= 1))
    throw Error('Invalid score floors')
  const model = await scorer(base)
  async function gate(q, size = 20) {
    if (size !== 20) throw Error('Only the frozen 20-tool catalogue is supported')
    const prob = await model.classify(q)
    return prob
      ? { action: decide(prob, policy), prob }
      : { action: 'clarify', prob: null, reason: 'unencodable' }
  }
  gate.release = model.release
  return gate
}
