import fs from 'node:fs'
import {predict,route} from './model.mjs'
import assert from 'node:assert/strict'
const read=n=>JSON.parse(fs.readFileSync('multitask/'+n+'.json'))
const expected=read('expected')
let max=0,changed=0
for(const [i,{q}] of read('cal').entries()){
 const {probs}=await predict(q)
 max=Math.max(max,...probs.map((v,j)=>Math.abs(v-expected[i][j])))
 for(const [l,r] of [[0,5],[5,8],[8,17]]){
  const pick=a=>a.indexOf(Math.max(...a))
  if(pick(probs.slice(l,r))!==pick(expected[i].slice(l,r)))changed++
 }
}
console.log({max,changed})
const q='Please check my battery level',v=await predict(q),ctx={source:'user',pending:false,standalone:true,allowed:new Set(['battery'])}
for(const f of [false,true]){
 assert.equal(route(q,v,ctx,f),'battery')
 for(const patch of [{source:'tool'},{source:'assistant'},{pending:true},{standalone:false},{allowed:new Set()}])assert.equal(route(q,v,{...ctx,...patch},f),'pass')
 for(const patch of [{act:'deny'},{act:'state'},{field:'free'},{score:0.4}])assert.equal(route(q,{...v,...patch},ctx,f),'pass')
}
