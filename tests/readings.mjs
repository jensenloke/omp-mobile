import assert from 'node:assert/strict'
import {answer,decode} from '../src/readings.js'
const call={id:'a',type:'function',function:{name:'read_storage',arguments:'{}'}}
const body=(calls=[call],finish_reason='tool_calls')=>({choices:[{finish_reason,message:{role:'assistant',tool_calls:calls}}]})
assert.equal(decode(body()),'storage')
for(const b of [body([call,call]),body([]),body([call],'length'),body([{...call,function:{...call.function,name:'bash'}}]),...['{"field":"used","command":"df"}','{"field":"command"}','null','{'].map(args=>body([{...call,function:{...call.function,arguments:args}}]))])assert.throws(()=>decode(b))
assert.equal(decode({choices:[{finish_reason:'stop',message:{role:'assistant',content:'SKIP'}}]}),null)
let reads=0,asks=0
const options={mini:async()=>null,ask:async()=>{asks++;return 'used'},read:async g=>{assert.equal(g,'storage');reads++;return {used:'8G',total:'10G'}}}
assert.deepEqual((await answer('q','hybrid',options)).fields,['used'])
assert.deepEqual((await answer('q','hybrid',{...options,mini:async()=>'total'})).fields,['total'])
assert.equal(asks,1)
for(const mode of ['mini','regex'])assert.deepEqual((await answer('q',mode,options)).fields,[])
await assert.rejects(answer('q','connect',{...options,ask:async()=>'bash'}))
assert.equal(reads,2)
console.log('readings tests passed')
for(const content of ['100% charged','SKIP then read','',null]){
  assert.throws(()=>decode({choices:[{finish_reason:'stop',message:{role:'assistant',content}}]}))
}
const no={...options,ask:async()=>null}
assert.equal((await answer('cancel','hybrid',no)).text,'No reading taken.')
await assert.rejects(answer('q','hybrid',{...options,mini:async()=>'used',read:async()=>({free:'5G'})}))
assert.equal(reads,2)
const both=await answer('storage','connect',{...options,ask:async()=>'storage'})
assert.deepEqual(both.fields,['used','total'])

import {decodeChoice} from '../src/readings.js'
function decision(content,fields={}){
 return {choices:[{finish_reason:'stop',message:{role:'assistant',content,...fields}}]}
}
assert.equal(decodeChoice(decision('battery')),'battery')
assert.equal(decodeChoice(decision('storage\n')),'storage')
assert.equal(decodeChoice(decision('skip')),null)
for(const word of [null,{},'battery storage','skip battery','BATTERY','battery.','Battery is 99%','read_storage','{"name":"battery"}','<tool_call>','__proto__']){
 assert.throws(()=>decodeChoice(decision(word)))
}
for(const f of [{role:'user'},{tool_calls:[call]},{function_call:{}},{refusal:'denied'}]){
 assert.throws(()=>decodeChoice(decision('battery',f)))
}
const cut=decision('battery')
cut.choices[0].finish_reason='length'
assert.throws(()=>decodeChoice(cut))
assert.throws(()=>decodeChoice({choices:[...decision('battery').choices,...decision('storage').choices]}))
import {choiceRequest,connect,originalConnect} from '../src/readings.js'
const userText='Is the charger in?'
const payload=choiceRequest(userText)
assert.equal(payload.messages.at(-1).content,userText)
assert.equal(payload.messages.at(-1).role,'user')
assert.equal(payload.messages.length,8)
assert.equal(payload.tools,undefined)
const savedFetch=globalThis.fetch
const oldKey=process.env.OMP_CONNECT_KEY
try{
 process.env.OMP_CONNECT_KEY='local-test'
 let calls=0
 globalThis.fetch=async(url,{body:raw,redirect})=>{
  assert.equal(url,'http://127.0.0.1:8765/v1/chat/completions')
  assert.equal(redirect,'error')
  const sent=JSON.parse(raw)
  calls++
  if(sent.tools){
   assert.deepEqual(sent.tools.map(t=>t.function.name),['read_battery','read_storage'])
   return {ok:true,json:async()=>body()}
  }
  assert.deepEqual(sent,payload)
  return {ok:true,json:async()=>decision('battery')}
 }
 assert.equal(await originalConnect(userText),'storage')
 assert.equal(await connect(userText),'battery')
 assert.equal(calls,2)
 let executed=0
 const noExec={mini:async()=>null,read:async()=>{executed++}}
 globalThis.fetch=async()=>({ok:true,json:async()=>decision('skip')})
 assert.equal((await answer(userText,'hybrid',noExec)).fields.length,0)
 globalThis.fetch=async()=>({ok:true,json:async()=>cut})
 await assert.rejects(answer(userText,'hybrid',noExec))
 assert.equal(executed,0)
}finally{
 globalThis.fetch=savedFetch
 if(oldKey===undefined)delete process.env.OMP_CONNECT_KEY
 else process.env.OMP_CONNECT_KEY=oldKey
}
