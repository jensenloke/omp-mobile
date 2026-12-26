import {test} from 'node:test'
import assert from 'node:assert/strict'
import {run,modes} from './arms.mjs'
import {choose} from './review.mjs'
const policy={cut:.95,margin:.8,stop:.97}
const item=(id,yes,none=0)=>({id,yes,other:1-yes-none,none})
const high=item('biggest',.99),low=item('largest',.01)
const q='Give the 2 largest photographs'
const reply=content=>({choices:[{message:{role:'assistant',content},finish_reason:'stop'}]})
test('review can select the rival, refer uncertainty or decline both',()=>{
 assert.deepEqual(choose([low,high],policy),{action:'direct',id:'biggest'})
 assert.equal(choose([item('largest',.37),high],policy).action,'defer')
 assert.equal(choose([item('a',.01,.98),item('b',.02,.98)],policy).action,'stop')
 assert.equal(choose([],policy).action,'defer')
})
test('every route honors denied context before model or dispatch',async()=>{
 let calls=0
 const fail=()=>{calls++}
 for(const mode of modes)for(const size of [2,10,20]){
  const x=await run({q,mode,size,denied:true},{predict:fail,execute:fail,ask:fail})
  assert.equal(x.stage,'denied')
 }
 assert.equal(calls,0)
})
test('only an explicit deferral calls Qwen, once, with normal binding',async()=>{
 for(const action of ['direct','defer','stop']){
  const reads=[];let calls=0
  const x=await run({q,mode:'adaptive',size:20},{
   predict:async()=>({action,choice:action==='direct'?'biggest':'skip',ranked:['largest','biggest']}),
   ask:async()=>{calls++;return reply('biggest')},
   execute:async(id,arg)=>{reads.push([id,arg]);return {verified:true,text:'ok',fields:[id]}}
  })
  assert.equal(calls,Number(action==='defer'))
  assert.deepEqual(reads,action==='stop'?[]:[['biggest',2]])
  assert.equal(x.verified,action!=='stop')
 }
})
test('a rejected quantity, an unavailable tool or prose cannot cause a read',async()=>{
 let reads=0
 for(const [s,out] of [[20,'biggest'],[10,'biggest'],[20,'the tool is biggest']]){
  const r=await run({q:'Get 4 pictures',mode:'adaptive',size:s},{predict:async()=>({action:'defer',choice:'skip',ranked:['largest','biggest']}),ask:async()=>reply(out),execute:async()=>{reads++}})
  assert.ok(r.error)
 }
 assert.equal(reads,0)
})
