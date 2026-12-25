import fs from 'node:fs'
import {predict,route} from './model.mjs'
import assert from 'node:assert/strict'
const read=n=>JSON.parse(fs.readFileSync('contrast/'+n+'.json'))
const expected=read('expected')
let max=0,changed=0
for(const [i,{q}] of read('cal').entries()){
 const {probs}=await predict(q)
 max=Math.max(max,...probs.map((v,j)=>Math.abs(v-expected[i][j])))
 let l=0
 for(const ls of read('net').labels){
  const pick=a=>a.indexOf(Math.max(...a)),r=l+ls.length
  if(pick(probs.slice(l,r))!==pick(expected[i].slice(l,r)))changed++
  l=r
 }
}
console.log({max,changed})
const q='Please check my battery level',v=await predict(q),ctx={source:'user',pending:false,standalone:true,allowed:new Set(['battery'])}
console.log(v.read,v.confidence,route(v,ctx))
assert.equal(route(v,ctx),'battery')
for(const patch of [{source:'tool'},{source:'assistant'},{pending:true},{standalone:false},{allowed:new Set()}])assert.equal(route(v,{...ctx,...patch}),'pass')
for(const patch of [{act:'state'},{target:'other'},{time:'past'},{time:'future'},{steps:'multi'},{field:'free'},{read:0}])assert.equal(route({...v,...patch},ctx),'pass')
