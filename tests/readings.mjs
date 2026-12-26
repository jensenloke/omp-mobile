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
