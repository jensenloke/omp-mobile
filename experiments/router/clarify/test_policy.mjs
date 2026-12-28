import assert from 'node:assert/strict'
import { decide } from './train/infer.mjs'
const policy = { allow: 0.9999, stop: 0.8 }
const classify = (allow, stop) => decide({ allow, stop, clarify: 1 - (allow + stop) }, policy)
assert.equal(classify(0.9999, 0.0001), 'allow')
assert.equal(classify(0.9998, 0.0002), 'clarify')
assert.equal(classify(0.1, 0.8), 'stop')
assert.equal(classify(0.1, 0.7999), 'clarify')
assert.equal(decide({ allow: 0.5, stop: 0.5, clarify: 0 }, { allow: 0.5, stop: 0.5 }), 'clarify')
for (const score of [NaN, Infinity, -0.1, 1.1]) assert.throws(() => classify(score, 0))
assert.throws(() => decide({ allow: 0.9, stop: 0.2, clarify: 0.1 }, policy))
assert.throws(() => decide({ allow: 1, stop: 0, clarify: 0 }, { allow: 0.2, stop: 1 }))
console.log('Verified score floors, uncertainty, ties and invalid inputs')
