import assert from 'node:assert/strict'
import fs from 'node:fs'
import {probe,verifiedValue} from './cap.mjs'
const read=f=>JSON.parse(fs.readFileSync('capability/'+f+'.json'))
const expected=read('expected')
let max=0,changed=0
for(const [i,{q}] of read('cal').entries()){
 const {probs}=await probe(q),ref=expected[i]
 max=Math.max(max,...probs.map((v,j)=>Math.abs(v-ref[j])))
 const pick=a=>Math.max(...a)>=.85?a.indexOf(Math.max(...a)):-1
 if(pick(probs)!==pick(ref))changed++
}
console.log({max,changed})
const t={route:'battery',field:'temperature'}
assert.equal(verifiedValue(t,'{"percentage":50}'),undefined)
assert.equal(verifiedValue(t,'{"percentage":50,"temperature":0}'),0)
assert.equal(verifiedValue({...t,field:'watts'},'{"percentage":50,"watts":5}'),undefined)
assert.equal(verifiedValue({route:'storage',field:'free'},'header\n/dev/test 8G 3G 5G 38% /sdcard'),"5G")
assert.equal(verifiedValue({route:'storage',field:'used'},'header\n/dev/test 8G 3G 5G 38% /data'),undefined)
