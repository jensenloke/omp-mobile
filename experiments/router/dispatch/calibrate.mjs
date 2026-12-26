// Calibration is on the deployable INT8 graph, separately per seed. No test data.
import fs from 'node:fs'
import assert from 'node:assert/strict'
import {load} from '../scale/model/infer.mjs'
import {reviewer,choose} from './review.mjs'
const read=name=>JSON.parse(fs.readFileSync('dispatch/'+name+'.json'))
const infer=await load(),dev=read('dev'),rows=[]
const index=z=>z.indexOf(Math.max(...z))
for(const {q,target,kind} of dev){
 const {ranked,choice}=await infer(q)
 rows.push({q,target,kind,choice,top:ranked.slice(0,2)})
}
const reports={}
for(const seed of [827,937]){
 const {logits,pair}=await reviewer(seed)
 const ref=read('s'+seed+'/parity')
 let maxDelta=0,same=0
 for(let i=0;i<ref.ids.length;i++){
  const z=await logits(ref.ids[i].filter(v=>v!==0)),old=ref.scores[i]
  if(index(z)===index(old))same++
  maxDelta=Math.max(maxDelta,...z.map((x,k)=>Math.abs(x-old[k])))
 }
 assert.ok(same/ref.ids.length>=.9)
 const cases=[]
 for(const row of rows)cases.push({...row,pair:await pair(row.q,row.top)})
 function score(policy){
  let right=0,wrong=0,falseRead=0,stopRight=0,stopWrong=0,defer=0
  for(const x of cases){
   const d=choose(x.pair,policy)
   if(d.action==='direct'){
    if(d.id===x.target)right++
    else{wrong++;if(x.target==='skip')falseRead++}
   }else if(d.action==='stop'){
    if(x.target==='skip')stopRight++
    else stopWrong++
   }else defer++
  }
  return {right,wrong,falseRead,stopRight,stopWrong,defer}
 }
 // Development utility: one saved Qwen call, a high penalty for a wrong dispatch,
 // and a smaller penalty for incorrectly passing over a valid request.
 const search=[]
 for(const cut of [.75,.85,.9,.95,.975,.99,.995,.999,.9995,1.01])
 for(const margin of [.2,.5,.8,.95,.99])
 for(const stop of [.8,.9,.95,.975,.99,.995,.999,1.01]){
  const policy={cut,margin,stop},s=score(policy)
  search.push({policy,...s,utility:s.right+s.stopRight-12*s.wrong-5*s.stopWrong})
 }
 search.sort((a,b)=>b.utility-a.utility||a.wrong-b.wrong||a.falseRead-b.falseRead||a.stopWrong-b.stopWrong||b.policy.cut-a.policy.cut||b.policy.margin-a.policy.margin||b.policy.stop-a.policy.stop)
 const best=search[0]
 const approval=cases.filter(x=>x.choice!=='skip')
 reports[seed]={seed,parity:{n:ref.ids.length,same,maxDelta},n:dev.length,positives:cases.filter(x=>x.target!=='skip').length,top2:cases.filter(x=>x.top.includes(x.target)).length,prior:{direct:approval.length,correct:approval.filter(x=>x.choice===x.target).length},best}
 fs.writeFileSync('dispatch/s'+seed+'/dev-pairs.json',JSON.stringify(cases.map(({q,...x})=>x)))
 console.log(JSON.stringify(reports[seed]))
}
fs.writeFileSync('dispatch/calibration.json',JSON.stringify(reports,null,2)+'\n')
