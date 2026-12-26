import {test} from 'node:test'
import assert from 'node:assert/strict'
import {ids,modes,argument,trial,proposal} from './route.mjs'
import {demonstrate} from './repair.mjs'
import {choiceRequest} from '../../../src/readings.js'
const reply=(content,finish_reason='stop')=>({choices:[{message:{role:'assistant',content},finish_reason}]})
const call=(name,args)=>({choices:[{message:{role:'assistant',tool_calls:[{id:'one',type:'function',function:{name:'read_'+name,arguments:JSON.stringify(args)}}]},finish_reason:'tool_calls'}]})
test('trusted denials stop before inference in all catalogs',async()=>{
 for(const mode of modes)for(const size of [2,10,20]){
  let invoked=0;const reject=()=>{invoked++}
  const r=await trial({q:'Check battery',denied:true,size,mode},{ask:reject,infer:reject,execute:reject})
  assert.equal(r.stage,'denied');assert.equal(invoked,0)
 }
})
test('native parser checks arity, scope and types, then requires literal agreement',async()=>{
 assert.deepEqual(proposal(call('recent',{arg:2}),ids),{id:'recent',arg:2})
 assert.throws(()=>proposal(call('recent',{arg:'2'}),ids))
 assert.throws(()=>proposal(call('battery',{more:1}),ids))
 assert.throws(()=>proposal(call('model',{}),ids.slice(0,2)))
 const x=await trial({q:'Get 2 photos',size:10,mode:'original'},{ask:()=>call('recent',{arg:1})})
 assert.equal(x.error,'Argument mismatch');assert.equal(x.attempted,false)
 for(const q of ['Get 2 or 3','0','3.5','12','two','-2','01'])assert.throws(()=>argument(q,'recent'))
 for(const q of ['"../foo"','"one" and "two"','"a/b"','unquoted'])assert.throws(()=>argument(q,'read'))
})
test('never accept prose, a partial word, truncation or a tool outside the menu',async()=>{
 for(const data of [reply('battery level'),reply('sdk'),reply('battery','length'),reply('free'),reply('skip (unsupported)')]){
  const r=await trial({q:'Status?',size:10,mode:'flat'},{ask:()=>data})
  assert.ok(r.error);assert.equal(r.attempted,false)
 }
})
test('two-option control preserves the previous template',async()=>{
 let body
 const r=await trial({q:'How much?',size:2,mode:'flat'},{ask:p=>{body=p;return reply('skip')}})
 assert.deepEqual(body,choiceRequest('How much?'));assert.equal(r.stage,'abstain')
})
test('confirmed prompt changes only the demonstrations and retains the shortlist',async()=>{
 const top=['version','memory','read'],q='a private question'
 let body
 const result=await trial({q,size:20,mode:'shortlist'},{infer:async()=>({choice:'skip',ranked:top}),ask:async b=>{body=b;return reply('skip')}})
 const variant=demonstrate(body,top)
 assert.equal(variant.messages.at(-1).content,q)
 assert.deepEqual(variant.messages[0],body.messages[0])
 assert.deepEqual(variant.messages.filter(x=>x.role==='assistant').map(x=>x.content),[...top,'skip'])
 assert.equal(variant.max_tokens,16)
 assert.equal(result.stage,'abstain')
})
