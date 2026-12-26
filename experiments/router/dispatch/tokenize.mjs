// Run from the private lab root. Load only the fixed proposer and synthetic training split.
import fs from 'node:fs'
import assert from 'node:assert/strict'
import {embed} from '../candidate/words.mjs'
import {load} from '../scale/model/infer.mjs'
const read=n=>JSON.parse(fs.readFileSync(n+'.json'))
const descriptors=read('dispatch/descriptors'),labels=Object.keys(descriptors)
assert.deepEqual([...labels,'skip'],read('scale/model/labels'))
const infer=await load(),names=await Promise.all(Object.values(descriptors).map(embed))
assert.ok(names.every(Boolean))
const train=read('dispatch/train'),rows=[]
for(const {q,target} of train){
 const ids=await embed(q)
 if(!ids)throw Error('Invalid training encoding at index '+rows.length)
 const {ranked}=await infer(q)
 assert.equal(ranked.length,20)
 const top=ranked.filter(k=>k!==target).slice(0,4).map(k=>labels.indexOf(k))
 assert.ok(labels.includes(target)||target==='skip')
 rows.push([ids,labels.indexOf(target),top])
}
fs.writeFileSync('dispatch/tokens.json',JSON.stringify({rows,names}))
console.log('Training questions',rows.length,'maximum pair length',Math.max(...rows.map(x=>x[0].length))+Math.max(...names.map(x=>x.length))-1)
