// Host-only checks. No real model, workbench, phone, network or persisted session.
import assert from 'node:assert/strict'
import test from 'node:test'
import {createDaily, parsePlan, receipt} from '../src/daily.js'
import {directLevel} from '../src/level.js'
import phoneOutput from '../src/phone-output.js'

const model = 'qwen4-35b-a3b-32k'
const properties = Object.fromEntries(['op','query','command','path','order','limit','review','i'].map(k => [k,{type:'string'}]))
const workspace = {type:'function',function:{name:'workbench',description:'op=extract',parameters:{
  type:'object',properties,additionalProperties:false
}}}
const payload = {
  model, messages:[{role:'user',content:'SYNTHETIC_REQUEST'}],
  tools:[workspace,{type:'function',function:{name:'bash',parameters:{properties:{command:{type:'string'}}}}}],
  tool_choice:'auto',parallel_tool_calls:true,max_completion_tokens:64
}
const storage = {command:'df -h /sdcard'}
const battery = {command:'termux-battery-status'}
const meta = {op:'phone_review',query:'screenshots'}
const ocr = {op:'phone_review',query:'screen_text'}
const disk = 'fixture 20G 12G 8G 60% /sdcard'
const photos = {ok:true,query:'screenshots',count:2,bytes:3072,items:[{bytes:1024,mtime:2},{bytes:2048,mtime:1}]}
const extracted = {ok:true,query:'screen_text',count:2,bytes:3072,items:[photos.items[0]],text:'PRIVATE_OCR_FIXTURE'}
const abstain = {ready:1,source:'abstain',choice:null,reviewed:false}
const guess = {ready:1,source:'active',choice:'free',direct:.98,risk:.01,reviewed:false}
const event = (input,id='fixture-id') => ({toolName:'workbench',toolCallId:id,input})
const reply = (call,text,extra={}) => ({...call,isError:false,content:[{type:'text',text}],...extra})
const message = text => ({role:'user',content:text})
const answer = h => h.daily.finish().content[0].text
const noTools = p => {
  for (const key of ['tools','tool_choice','parallel_tool_calls','max_completion_tokens']) assert.equal(p[key],undefined)
  assert.equal(p.messages.length,1)
  assert.ok(!JSON.stringify(p).includes('PRIVATE_OCR_FIXTURE'))
}
function only(p,expected) {
  assert.equal(p.tool_choice,'required')
  assert.equal(p.tools.length,1)
  const fn = p.tools[0].function
  assert.equal(fn.name,'workbench')
  assert.equal(fn.parameters.additionalProperties,false)
  assert.deepEqual(fn.parameters.required,Object.keys(expected))
  assert.deepEqual(fn.parameters.properties,Object.fromEntries(
    Object.entries(expected).map(([k,v]) => [k,{type:'string',enum:[v]}])))
  assert.ok(!JSON.stringify(p).includes('SYNTHETIC_REQUEST'))
}

function harness(plan,{classifier=()=>abstain,branch=[],confirm=async()=>true,initial}={}) {
  const controller = new AbortController()
  const h = {branch,controller,plans:[],consents:0,pass:0}
  h.api = {appendEntry(customType,data) {
    assert.equal(customType,'mobile-task-v1')
    assert.ok(!JSON.stringify(data).includes('PRIVATE_OCR_FIXTURE'))
    assert.ok(!JSON.stringify(data).includes('SYNTHETIC_REQUEST'))
    branch.push({customType,data:structuredClone(data)})
  }}
  h.ctx = {
    hasUI:true, model:{provider:'phone',id:model},signal:controller.signal,
    sessionManager:{getBranch:()=>branch},
    ui:{async confirm(...args){ h.consents++; return confirm(...args) }}
  }
  h.daily = createDaily(h.api,classifier,async (text,previous,signal)=>{
    h.plans.push({text,previous,signal})
    return typeof plan==='function' ? plan() : plan
  })
  h.begin = (text='SYNTHETIC_REQUEST') => {
    branch.push({message:message(text)})
    h.daily.begin(text,h.ctx)
  }
  h.request = (p=payload) => h.daily.request(p,'Fixture help',()=>{ h.pass++; return 'passthrough' })
  h.state = () => branch.findLast(e=>e.customType==='mobile-task-v1')?.data
  h.begin(initial)
  return h
}

const levelQuestion='How full is my battery?'
const levelGuess={ready:1,source:'active',choice:'percentage',direct:.9994,risk:.0003,reviewed:false}
function levelTurn(initial=levelQuestion,previous,proposal=levelGuess) {
  const branch=previous ? [{customType:'mobile-task-v1',data:previous}] : []
  return harness(['cancel'],{classifier:()=>proposal,branch,initial})
}

test('battery shortcut requires agreement on the whole question and the percentage field',async()=>{
  assert.equal(directLevel(levelQuestion,levelGuess),true)
  for (const patch of [{ready:0},{source:'scale'},{choice:'status'},{reviewed:true},
    {direct:.95},{direct:Infinity},{risk:.02},{risk:NaN}]) {
    const proposal={...levelGuess,...patch}
    assert.equal(directLevel(levelQuestion,proposal),false)
    const h=levelTurn(levelQuestion,undefined,proposal)
    noTools(await h.request())
    assert.equal(h.plans.length,1)
  }
  for (const text of ['How full is my battery in the screenshot?', '"How full is my battery?"',
    'How full is my storage?', 'How full is my battery qzx?', 'How full is my battery? Actually stop.',
    'How full is my battery?\nCheck storage too.']) {
    assert.equal(directLevel(text,levelGuess),false,text)
    const h=levelTurn(text)
    noTools(await h.request())
    assert.equal(h.plans[0].text,text)
    assert.ok((await h.daily.call(event(battery),h.ctx)).block)
  }
})

test('unfinished, unrelated or unverified tasks keep the battery question on the planner',async()=>{
  const completed={state:'complete',tasks:['battery'],done:['battery'],ids:['old'],inFlight:false}
  for (const patch of [{state:'pending',done:[],ids:[]},{state:'incomplete',done:[],ids:[]},
    {inFlight:true},{ids:[]},{tasks:['storage'],done:['storage']}]) {
    const prior={...completed,...patch}
    const h=levelTurn(levelQuestion,prior)
    noTools(await h.request())
    assert.deepEqual(h.plans[0].previous,{state:prior.state,tasks:prior.tasks})
  }
})

test('direct battery answers skip planning but each requires its own live receipt',async()=>{
  const h=levelTurn()
  for (const percentage of [52,51]) {
    if (percentage===51) h.begin(levelQuestion)
    only(await h.request(),battery)
    assert.equal(h.state().source,'minilm+level')
    const call=event(battery,'level-'+percentage)
    assert.ok((await h.daily.call(event(storage),h.ctx)).block)
    assert.deepEqual(await h.daily.call(call,h.ctx),{input:battery})
    assert.ok((await h.daily.call(call,h.ctx)).block)
    h.daily.result(reply(event(battery,'wrong-id'),'{"percentage":99}'))
    assert.deepEqual(h.state().done,[])
    h.daily.result(reply(call,JSON.stringify({percentage})))
    noTools(await h.request())
    assert.equal(h.state().state,'complete')
    assert.deepEqual(h.state().ids,[call.toolCallId])
    assert.ok(answer(h).startsWith(percentage+'%'))
  }
  assert.equal(h.plans.length,0)
})

test('direct battery path respects the tool schema and rejects invalid results without retry',async()=>{
  const h=levelTurn(), limited=structuredClone(payload)
  limited.tools[0].function.parameters.properties.command.enum=['free -h']
  noTools(await h.request(limited))
  assert.ok((await h.daily.call(event(battery),h.ctx)).block)
  assert.equal(h.state().state,'incomplete')
  const bad=levelTurn(), call=event(battery)
  only(await bad.request(),battery)
  await bad.daily.call(call,bad.ctx)
  bad.daily.result(reply(call,'{"percentage":120}'))
  noTools(await bad.request())
  assert.equal(bad.state().state,'incomplete')
  assert.deepEqual(bad.state().ids,[])
  assert.ok((await bad.daily.call(event(battery,'retry'),bad.ctx)).block)
  assert.equal(h.plans.length+bad.plans.length,0)
})

test('plan grammar rejects unknown actions, arguments, mixed control labels and malformed replies',()=>{
  assert.deepEqual(parsePlan('{"labels": ["screen_text"]}'),['screen_text'])
  assert.deepEqual(parsePlan('{"labels": ["battery", "storage"]}'),['battery','storage'])
  for (const bad of ['{"labels":["chat"],"labels":["battery"]}', '{"labels":["screen_text"],"path":"secret"}',
        '{"labels":["cancel","storage"]}','{"labels":{"labels":["battery"]}}','[`"screen_text`"]',
        '{"labels":["new_tool"]}', '{"labels":["battery","battery"]}']) assert.equal(parsePlan(bad),undefined)
  assert.deepEqual(parsePlan('["storage","screenshots"]'),['storage','screenshots'])
  assert.deepEqual(parsePlan('["chat","help"]'),['help'])
  // Two forms the phone model really sent: escaped quotes and one extra array.
  assert.deepEqual(parsePlan(String.raw`[\"visual\"]`),['visual'])
  assert.deepEqual(parsePlan('[["visual"]]'),['visual'])
  for(const bad of [String.raw`[\\"visual\\"]`,String.raw`[\"visual\"] trailing`,String.raw`[\"new_tool\"]`])
    assert.equal(parsePlan(bad),undefined)
  assert.deepEqual(parsePlan('[{"label":"cancel"}]'),['cancel'])
  // Seen on the phone once the planner prompt also offered "files".
  assert.deepEqual(parsePlan('[{"intent":"continue"}]'),['continue'])
  for(const bad of ['[{"intent":"delete"}]','[{"intent":"continue","label":"battery"}]','[{"not":"battery"}]',
    '[{"intent":["continue"]}]','[{"intent":"continue"},"battery"]','[null]','[{}]'])
    assert.equal(parsePlan(bad),undefined)
  assert.deepEqual(parsePlan('[{"label":"storage"}, {"label":"battery"}]'),['storage','battery'])
  for (const raw of ['[{"label":"cancel","label":"storage"}]', '','null','{}','[]','"battery"','["bash"]','["storage","storage"]',
    '["memory","continue"]','[{"label":"storage","args":{}}]','[{"label":"chat","command":"x"}]',
    '["battery","storage","stats","screen_text","model","memory"]','["storage"] trailing',
    '[[["storage"]]]','[["storage"],["battery"]]','["other","battery"]','["screen_text","cancel"]']) {
    assert.equal(parsePlan(raw),undefined)
  }
})

test('typed receipts require consistent evidence for the requested data',()=>{
  assert.ok(receipt('storage',disk).includes('8G free'))
  assert.ok(receipt('battery','{"percentage":42,"status":"CHARGING"}').includes('42%'))
  assert.ok(receipt('memory','Mem: 8Gi 3Gi 1Gi 0B 4Gi 5Gi').includes('5Gi available'))
  assert.ok(receipt('model','Sample A').includes('Sample A'))
  assert.ok(receipt('screenshots',JSON.stringify(photos)).includes('2 screenshots'))
  assert.ok(receipt('screen_text',JSON.stringify(extracted)).includes(extracted.text))
  for (const [key,value] of [
    ['storage','fixture 3G 9G 10G 173% /other'],['storage','unavailable'],['battery','{"percentage":112}'],['battery','{"present":false,"percentage":1}'],
    ['memory','Mem: 8Gi 3Gi 1Gi 0B 4Gi 5..Gi'],['model','No output'],['model','two\nlines'],
    ['stats','{}'],['arbitrary','some prose'],['screenshots','not JSON'],['screenshots',JSON.stringify(extracted)],
    ['screen_text',JSON.stringify(photos)],['screen_text',JSON.stringify({...extracted,text:'   '})],
    ['screenshots',JSON.stringify({...photos,count:9})],['screenshots',JSON.stringify({...photos,bytes:2048})],
    ['screenshots',JSON.stringify({...photos,items:[...photos.items].reverse()})],
    ['screenshots',JSON.stringify({...photos,ok:false})],['screenshots','x'.repeat(65537)]
  ]) assert.equal(receipt(key,value),undefined,key)
})

test('only the agreed lookup is offered, and each journal marker follows the matching receipt',async()=>{
  const h = harness(['storage','screenshots'],{classifier:()=>guess})
  only(await h.request(),storage)
  assert.equal(h.state().state,'pending')
  assert.deepEqual(h.state().done,[])
  assert.deepEqual(h.state().tasks,['storage','screenshots'])
  assert.equal(h.state().source,'minilm+qwen')
  const start = event(storage,'one')
  assert.deepEqual(await h.daily.call(start,h.ctx),{input:storage})
  assert.ok((await h.daily.call(start,h.ctx)).block)
  h.daily.result(reply({...start,toolCallId:'different'},disk))
  assert.deepEqual(h.state().done,[])
  h.daily.result(reply(start,disk))
  assert.deepEqual(h.state().done,['storage'])
  assert.equal(h.state().state,'pending')
  only(await h.request(),meta)
  assert.ok((await h.daily.call(event(meta,'one'),h.ctx)).block)
  const next = event(meta,'two')
  assert.deepEqual(await h.daily.call(next,h.ctx),{input:meta})
  assert.equal(h.consents,0)
  assert.equal(h.daily.consume('two',ocr),false)
  assert.equal(h.daily.consume('two',meta),true)
  assert.equal(h.daily.consume('two',meta),false)
  h.daily.result(reply(next,JSON.stringify(photos)))
  assert.equal(h.state().state,'metadata_only')
  assert.deepEqual(h.state().ids,['one','two'])
  assert.deepEqual(h.state().done,['storage','screenshots'])
  noTools(await h.request())
  assert.ok(answer(h).includes('8G free'))
  assert.ok(answer(h).includes('2 screenshots'))
  assert.ok(answer(h).includes('sizes and dates only'))
  assert.equal(h.plans.length,1)
  assert.equal(h.pass,0)
})

test('unexpected calls, missing IDs and extra arguments never authorize execution',async()=>{
  for (const bad of [
    event(meta),event({...ocr,path:'not-allowed'}),event({...ocr,command:'extra'}),
    {...event(ocr),toolName:'bash'},event(ocr,''),event({...ocr,i:{}}),event({})
  ]) {
    const h = harness(['screen_text'])
    await h.request()
    assert.ok((await h.daily.call(bad,h.ctx)).block)
    assert.equal(h.consents,0)
    assert.equal(h.daily.consume(bad.toolCallId,ocr),false)
    noTools(await h.request())
    assert.deepEqual(h.state().done,[])
    assert.equal(h.state().state,'incomplete')
  }
})

test('single explicit OCR approval binds a call ID, arguments, and one turn',async()=>{
  const h = harness(['screen_text'])
  only(await h.request(),ocr)
  const c = event(ocr)
  assert.equal(h.daily.consume(c.toolCallId,ocr),false)
  assert.deepEqual(await h.daily.call(c,h.ctx),{input:ocr})
  assert.equal(h.consents,1)
  assert.equal(h.daily.consume('other',ocr),false)
  assert.equal(h.daily.consume(c.toolCallId,{...ocr,extra:true}),false)
  assert.equal(h.daily.consume(c.toolCallId,ocr),true)
  assert.equal(h.daily.consume(c.toolCallId,ocr),false)
  h.daily.result(reply(c,JSON.stringify(extracted)))
  assert.equal(h.state().state,'complete')
  noTools(await h.request())
  assert.ok(answer(h).includes(extracted.text))
  assert.ok((await h.daily.call(c,h.ctx)).block)
  h.begin()
  assert.equal(h.daily.consume(c.toolCallId,ocr),false)
})

test('denial or unavailable consent leaves prior results intact and cannot be replayed',async()=>{
  for (const choice of [false,undefined,'yes','no-ui','throw']) {
    const h = harness(['storage','screen_text'],{confirm:async()=>{
      if (choice==='throw') throw Error('UI unavailable')
      return choice
    }})
    await h.request()
    const first = event(storage,'disk')
    await h.daily.call(first,h.ctx)
    h.daily.result(reply(first,disk))
    await h.request()
    if (choice==='no-ui') h.ctx.hasUI=false
    const c = event(ocr)
    assert.ok((await h.daily.call(c,h.ctx)).block)
    assert.equal(h.daily.consume(c.toolCallId,ocr),false)
    h.daily.result(reply(c,JSON.stringify(extracted)))
    assert.equal(h.state().state,'incomplete')
    assert.deepEqual(h.state().done,['storage'])
    assert.deepEqual(h.state().ids,['disk'])
    assert.ok(answer(h).includes('8G free'))
    assert.ok(!answer(h).includes(extracted.text))
    noTools(await h.request())
    const next = harness(['continue'],{branch:h.branch})
    noTools(await next.request())
    assert.ok(answer(next).includes('Unverified'))
    assert.ok(answer(next).includes('screen_text'))
    assert.equal(next.consents,0)
    assert.equal(next.daily.consume(c.toolCallId,ocr),false)
  }
})

test('a receipt without a consumed capability cannot complete OCR',async()=>{
  const h = harness(['screen_text'])
  await h.request()
  const c = event(ocr)
  await h.daily.call(c,h.ctx)
  h.daily.result(reply(c,JSON.stringify(extracted)))
  assert.ok(!answer(h).includes(extracted.text))
  assert.deepEqual(h.state().done,[])
  assert.equal(h.daily.consume(c.toolCallId,ocr),false)
})

test('a delayed approval is invalid after reset, abort, or a newer turn',async()=>{
  for (const action of ['reset','abort','replace']) {
    let resolve
    const h = harness(['screen_text'],{confirm:()=>new Promise(f=>{resolve=f})})
    await h.request()
    const c = event(ocr)
    const pending = h.daily.call(c,h.ctx)
    assert.equal(h.daily.consume(c.toolCallId,ocr),false)
    if (action==='reset') h.daily.reset()
    if (action==='abort') h.controller.abort()
    if (action==='replace') h.begin('Next fixture')
    resolve(true)
    assert.ok((await pending).block)
    assert.equal(h.daily.consume(c.toolCallId,ocr),false)
    assert.deepEqual(h.state().done,[])
  }
})

test('abort revokes issued permits and prevents ordinary phone calls',async()=>{
  const h = harness(['screen_text'])
  await h.request()
  await h.daily.call(event(ocr),h.ctx)
  h.controller.abort()
  assert.equal(h.daily.consume('fixture-id',ocr),false)
  const other = harness(['battery'])
  await other.request()
  other.controller.abort()
  assert.ok((await other.daily.call(event(battery),other.ctx)).block)
})

test('mismatched, missing, failed and malformed receipts halt all remaining work',async()=>{
  for (const patch of [{input:battery},{toolName:'bash'},{isError:true},{isError:undefined},
    {content:{type:'text',text:'Bogus'}},{content:[{type:'text',text:'invalid'}]},{input:{...storage,other:'bad'}},null]) {
    const h = harness(['storage','screenshots'])
    await h.request()
    const c = event(storage)
    await h.daily.call(c,h.ctx)
    if (patch) h.daily.result(reply(c,disk,patch))
    noTools(await h.request())
    assert.deepEqual(h.state().done,[])
    assert.equal(h.state().state,'incomplete')
    assert.ok(!answer(h).includes('8G free'))
    assert.ok((await h.daily.call(event(meta,'second'),h.ctx)).block)
  }
})

test('an interrupted turn is reported after restart without restoring a permit or retrying',async()=>{
  const h = harness(['storage','screen_text'])
  await h.request()
  const first = event(storage)
  await h.daily.call(first,h.ctx)
  h.daily.result(reply(first,disk))
  await h.request()
  await h.daily.call(event(ocr,'pending-review'),h.ctx)
  assert.equal(h.state().state,'pending')
  const saved = structuredClone(h.branch)
  const restarted = harness(['progress'],{branch:saved})
  noTools(await restarted.request())
  assert.equal(restarted.daily.consume('pending-review',ocr),false)
  assert.deepEqual(restarted.plans[0].previous,{state:'pending',tasks:['storage','screen_text']})
  assert.ok(answer(restarted).includes('checked storage'))
  assert.ok(answer(restarted).includes('Unverified: screen_text'))
  assert.equal(restarted.consents,0)
  const failed = harness(()=>{ throw Error('planner offline') },{branch:saved})
  noTools(await failed.request())
  assert.ok(answer(failed).includes('Unverified: screen_text'))
  const next = harness(['continue'],{branch:saved})
  noTools(await next.request())
  assert.deepEqual(next.state().done,['storage'])
  assert.ok(answer(next).includes('Unverified: screen_text'))
  const cancelled = harness(['cancel'],{branch:saved})
  noTools(await cancelled.request())
  assert.equal(cancelled.state().state,'cancelled')
  const later = harness(['continue'],{branch:saved})
  noTools(await later.request())
  assert.ok(answer(later).includes('cancelled'))
  assert.deepEqual(later.state().tasks,[])
})

test('a question about stopping reports only proven past checks, never a new reading',async()=>{
  const {inspect}=await import('../src/conversation.js')
  const marker={customType:'mobile-task-v1',data:{state:'metadata_only',inFlight:false,
    tasks:['storage','screenshots'],done:['storage','screenshots'],ids:['a','b']}}
  const row=(id,input,text)=>({message:{role:'toolResult',...reply(event(input,id),text)}})
  const branch=[row('a',storage,disk),row('b',meta,JSON.stringify(photos)),marker]
  async function verify(control,plan,expected,called=0,entries=branch,kind='cancel') {
    const h=harness(plan,{branch:structuredClone(entries)})
    const dialogue=inspect('SYNTHETIC_REQUEST',h.ctx,()=>({intent:[[kind,.94]],control:[control]}))
    h.daily.begin('SYNTHETIC_REQUEST',h.ctx,dialogue)
    noTools(await h.request())
    assert.equal(h.plans.length,called)
    assert.equal(h.state().decision,expected)
    assert.equal(h.consents,0)
    assert.equal(h.state().ready,true)
    assert.equal(h.state().inFlight,false)
    assert.equal((await h.daily.call(event(meta,'new'),h.ctx)).block,true)
    assert.equal(h.daily.consume('b',meta),false)
    if(expected==='progress'){
      assert.deepEqual(h.state().ids,['a','b'])
      assert.equal(h.state().state,'metadata_only')
      assert(answer(h).includes('storage and screenshot metadata'))
      assert(answer(h).includes('sizes and dates only'))
      assert(!answer(h).includes('8G free'))
    } else if(expected==='cancel') {
      assert.deepEqual(h.state().ids,[])
      assert.equal(h.state().state,'cancelled')
      assert(!answer(h).includes('checked'))
    } else {
      assert.deepEqual(h.state().ids,[])
      assert.equal(h.state().state,'idle')
      assert(!answer(h).includes('I checked storage'))
    }
  }
  await verify(['progress',.98],['storage'],'progress')
  for (const kind of ['help','question']) {
    await verify(['progress',.98],['storage'],'progress',0,branch,kind)
    await verify(['progress',.71],['progress'],kind,0,branch,kind)
    await verify(['withdraw',.98],['cancel'],kind,0,branch,kind)
    await verify(['progress',.98],['progress'],kind,0,[],kind)
  }
  await verify(['withdraw',.94],['progress'],'cancel')
  await verify(['other',.97],['progress'],'progress',1)
  await verify(['progress',.51],['progress'],'progress',1)
  for (const label of [['storage'],['continue'],['progress','storage'],['cancel'],['screen_text'],undefined])
    await verify(['progress',.7],label,'cancel',1)
  await verify(['other',.95],()=>{throw Error('offline')},'cancel',1)
  for (const entries of [
    [],branch.slice(1),[...branch,branch[0]],[...branch,{message:message('new subject')}],
    [row('a',storage,'bad receipt'),...branch.slice(1)],
    [{message:{...branch[0].message,isError:true}},...branch.slice(1)],
    ...[{inFlight:true},{state:'cancelled'},{state:'pending'},{ids:['a','a']},{ids:[]},
        {state:'complete'},{ids:['b','a']}].map(fields=>[...branch.slice(0,2),
          {...marker,data:{...marker.data,...fields}}])
  ])await verify(['progress',.98],['progress'],'cancel',0,entries)
})

test('prior state must come from this branch and the immediately preceding turn',async()=>{
  const marker = {customType:'mobile-task-v1',data:{tasks:['storage'],done:['storage'],state:'complete'}}
  for (const branch of [
    [],[marker,{message:message('A different task')}],[{...marker,customType:'different'}],
    [{...marker,data:{...marker.data,done:['battery']}}],[{...marker,data:{...marker.data,tasks:['other']}}]
  ]) {
    const h = harness(['progress'],{branch})
    noTools(await h.request())
    assert.equal(h.plans[0].previous,null)
    assert.ok(!answer(h).includes('checked storage'))
  }
})

test('classifier confidence alone cannot authorize a lookup or override planner controls',async()=>{
  for (const plan of [undefined,null,[],['bogus'],['battery','help'],['storage','storage'],
    ['battery'],()=>{ throw Error('model unavailable') }]) {
    const h = harness(plan,{classifier:()=>guess})
    noTools(await h.request())
    assert.ok((await h.daily.call(event(storage),h.ctx)).block)
    assert.deepEqual(h.state().done,[])
    assert.equal(h.pass,0)
  }
  const help = harness(['help'],{classifier:()=>guess})
  noTools(await help.request())
  assert.equal(answer(help),'Fixture help')
  const reviewed = harness(['memory'],{classifier:()=>({source:'scale',choice:'memory',ready:1,reviewed:true})})
  only(await reviewed.request(),{command:'free -h'})
  assert.equal(reviewed.state().source,'minilm-review+qwen')
  const fallback = harness(['storage'],{classifier:()=>{ throw Error('classifier unavailable') }})
  only(await fallback.request(),storage)
  assert.equal(fallback.state().source,'qwen')
  assert.equal(fallback.state().ready,false)
})

test('respect restricted schemas, passthrough and explicitly disabled tool selection',async()=>{
  for (const restriction of [{tools:[]},{tools:undefined},{tool_choice:'none'},{tool_choice:'required'}]) {
    const h = harness(['storage'])
    assert.equal(await h.request({...payload,...restriction}),'passthrough')
    assert.equal(h.plans.length,0)
    assert.equal(h.daily.present,false)
  }
  for (const label of ['chat','other']) {
    const h = harness([label])
    assert.equal(await h.request(),'passthrough')
    assert.equal(h.daily.active,false)
    assert.equal(h.daily.chat,label==='chat')
    assert.equal(h.pass,1)
    assert.equal(h.state(),undefined)
  }
  for (const restriction of [{properties:{}},{required:['path']},
    {properties:{command:{type:'string',enum:['free -h']}}}]) {
    const h = harness(['storage'])
    const limited = structuredClone(payload)
    Object.assign(limited.tools[0].function.parameters,restriction)
    noTools(await h.request(limited))
    assert.ok((await h.daily.call(event(storage),h.ctx)).block)
    assert.deepEqual(h.state().done,[])
  }
})

test('real extension hooks keep chat passive, gate daily reads, and redact OCR after provider changes',async()=>{
  const options = {OMP_MOBILE_DAILY:'1',OMP_MOBILE_FILES:'1',OMP_MOBILE_PROFILE:'phone'}
  const saved = Object.fromEntries(Object.keys(options).map(k=>[k,process.env[k]]))
  Object.assign(process.env,options)
  try {
    const hooks = {}
    let plan = ['chat']
    const h = harness(()=>plan)
    phoneOutput({...h.api,on:(name,fn)=>{ hooks[name]=fn }},h.daily)
    const context = (content,ctx=h.ctx) => hooks.context({messages:[message(content)]},ctx)
    const send = () => hooks.before_provider_request({payload})
    const assistant = () => hooks.assistant_message({message:{stopReason:'stop',content:[{type:'text',text:'Unverified model prose'}]}})
    hooks.session_start()
    context('Explain energy efficiency in plain English.')
    assert.equal((await send()).tools,undefined)
    assert.ok((await hooks.tool_call(event(battery),h.ctx)).block)
    assert.equal(h.daily.chat,true)
    plan=['help']
    context('What functions are available offline?')
    noTools(await send())
    assert.ok(assistant().content[0].text.includes('Workbench'))
    plan=['storage']
    context('How many gigabytes are unused here?')
    only(await send(),storage)
    const c = event({...storage,i:'intent trace'})
    assert.deepEqual(await hooks.tool_call(c,h.ctx),{input:storage})
    hooks.tool_result(reply(c,disk))
    noTools(await send())
    assert.ok(assistant().content[0].text.includes('8G free'))
    hooks.session_start()
    assert.ok((await hooks.tool_call(event(ocr),h.ctx)).block)
    const transcripts = [
      {role:'assistant',content:'Offline OCR · latest screenshot · text may contain errors\n'+extracted.text},
      {role:'toolResult',...reply(event(ocr),JSON.stringify(extracted))},
      {role:'assistant',content:[{type:'text',text:'Offline OCR · latest screenshot\n'+extracted.text}]}
    ]
    for (const provider of ['phone','other']) {
      const messages = [...transcripts,message('Next fixture')]
      const result = hooks.context({messages},{...h.ctx,model:{provider,id:model}})
      assert.ok(!JSON.stringify(result?.messages || messages).includes(extracted.text))
      assert.ok(JSON.stringify(messages).includes(extracted.text))
    }
    hooks.context({messages:[message('Check the battery'),message('I still do not see an approval'),message('Where is the approval?')]},h.ctx)
    const confirmation=await send()
    assert.deepEqual(confirmation.messages,[{role:'user',content:'Reply only OK.'}])
    assert.equal(confirmation.max_tokens,12)
    assert.equal(confirmation.tools,undefined)
    process.env.OMP_MOBILE_DAILY='0'
    context('How much storage is left?')
    assert.equal(h.daily.present,false)
  } finally {
    for (const [key,value] of Object.entries(saved)) {
      if (value===undefined) delete process.env[key]
      else process.env[key]=value
    }
  }
})

test('a receipt arriving during the confirmation dialog cannot issue a later permit',async()=>{
  let resolve
  const h = harness(['screen_text'],{confirm:()=>new Promise(f=>{resolve=f})})
  await h.request()
  const c = event(ocr)
  const pending = h.daily.call(c,h.ctx)
  h.daily.result(reply(c,JSON.stringify(extracted)))
  resolve(true)
  assert.ok((await pending).block)
  assert.equal(h.daily.consume(c.toolCallId,ocr),false)
  assert.deepEqual(h.state().done,[])
  assert.ok(!answer(h).includes(extracted.text))
})

test('after metadata-only completion a vague continuation never starts OCR',async()=>{
  const h = harness(['screenshots'])
  await h.request()
  const c = event(meta)
  await h.daily.call(c,h.ctx)
  assert.equal(h.daily.consume(c.toolCallId,meta),true)
  h.daily.result(reply(c,JSON.stringify(photos)))
  assert.equal(h.state().state,'metadata_only')
  const next = harness(['continue'],{branch:structuredClone(h.branch)})
  noTools(await next.request())
  assert.ok(answer(next).includes('sizes and dates only'))
  assert.ok((await next.daily.call(event(ocr),next.ctx)).block)
  assert.equal(next.consents,0)
  assert.equal(next.daily.consume(c.toolCallId,ocr),false)
  assert.equal(next.state().state,'metadata_only')
  assert.deepEqual(next.state().done,['screenshots'])
})

test('explicit continuation after restart runs only the remaining unissued read',async()=>{
  const h=harness(['storage','battery'])
  await h.request()
  const first=event(storage,'a')
  await h.daily.call(first,h.ctx)
  const inFlight=harness(['continue'],{branch:structuredClone(h.branch)})
  noTools(await inFlight.request())
  h.daily.result(reply(first,disk))
  const resume=harness(['continue'],{branch:structuredClone(h.branch)})
  only(await resume.request(),battery)
  const second=event(battery,'b')
  await resume.daily.call(second,resume.ctx)
  resume.daily.result(reply(second,'{"percentage":35}'))
  noTools(await resume.request())
  assert.deepEqual(resume.state().ids,['a','b'])
  assert.ok(answer(resume).includes('35%'))
  assert.equal(resume.state().state,'complete')
})

test('resolve data source separately from topic',async()=>{
  const {reconcileSource}=await import('../src/daily.js')
  assert.deepEqual(reconcileSource(['battery'],'PICTURE'),['visual'])
  assert.deepEqual(reconcileSource(['battery'],'WORDS'),['chat'])
  assert.deepEqual(reconcileSource(['battery'],'STOP'),['cancel'])
  assert.deepEqual(reconcileSource(['battery'],'LIVE'),['battery'])
  assert.deepEqual(reconcileSource(['memory','storage'],'SPACE'),['storage'])
  assert.deepEqual(reconcileSource(['memory','storage'],'BOTH'),['memory','storage'])
  assert.equal(reconcileSource(['battery'],'LIVE\nmore'),undefined)
  assert.equal(reconcileSource(['battery'],'OTHER'),undefined)
  const h=harness(['visual'],{classifier:()=>({...guess,choice:"percentage"})})
  noTools(await h.request())
  assert.ok(answer(h).includes('screenshot'))
  assert.ok((await h.daily.call(event(battery),h.ctx)).block)
})

test('live scope check has no access to previous private data or model decisions',async()=>{
  const {plan}=await import('../src/daily.js')
  const previous={state:'pending',tasks:['storage','screenshots']}
  for (const [outputs,want] of [
    [['["battery"]','PICTURE'],['visual']],
    [['["battery"]','WORDS'],['chat']],
    [['["battery"]','STOP'],['cancel']],
    [['["battery"]','LIVE'],['battery']],
    [['["battery"]','LIVE or WORDS'],undefined],
    [['[{"label":"memory"},{"label":"storage"}]','SPACE'],['storage']],
    [['[{"label":"storage"},{"label":"battery"}]'],['storage','battery']],
    [['["storage","screenshots"]'],['storage','screenshots']],
    [['["screen_text"]'],['screen_text']],
    [['["progress"]'],['progress']],
    [['["cancel","battery"]'],undefined]
  ]) {
    let n=0
    const value=await plan('A synthetic question',previous,undefined,async(system,input)=>{
      assert.ok(system.length)
      assert.ok(input.includes('A synthetic question'))
      if (n===0) assert.ok(input.includes('pending'))
      else {
        assert.ok(!input.includes('pending'))
        assert.ok(!input.includes('screenshots'))
        assert.ok(!input.includes(outputs[0]))
      }
      return outputs[n++]
    })
    assert.deepEqual(value,want)
    assert.equal(n,outputs.length)
  }
})

test('preparation hands off one slow decision without committing or executing it',async()=>{
  let finish
  const records=[]
  const ctx={sessionManager:{getBranch:()=>[]}}
  let requests=0
  const daily=createDaily({appendEntry:(_,s)=>records.push(s)},()=>abstain,
    ()=>{requests++;return new Promise(resolve=>{finish=resolve})},{prepareMs:2,requestMs:500})
  daily.begin('current reading',ctx)
  await daily.prepare(payload)
  assert.equal(requests,1)
  assert.equal(records.length,0)
  assert.ok((await daily.call(event(battery),ctx)).block)
  const send=daily.request(payload,'help',()=>assert.fail('fallback'))
  finish(['battery'])
  only(await send,battery)
  assert.equal(requests,1)
  assert.equal(records.length,1)
  assert.equal(records[0].state,'pending')
})

test('timed out planning and replacements cannot create late journal entries or reads',async()=>{
  for(const action of ['timeout','replace','finish','reset']){
    const records=[]
    let finish,signal
    const ctx={sessionManager:{getBranch:()=>[]}}
    const daily=createDaily({appendEntry:(_,s)=>records.push(s)},()=>abstain,
      (_,__,s)=>{signal=s;return new Promise(r=>{finish=r})},{prepareMs:2,requestMs:5})
    daily.begin('slow',ctx)
    await daily.prepare(payload)
    const response=daily.request(payload,'help',()=>assert.fail('fallback'))
    if(action==='replace')daily.begin('replacement',ctx)
    if(action==='finish')daily.finish()
    if(action==='reset')daily.reset()
    noTools(await response)
    assert.equal(signal.aborted,true)
    assert.equal(records.length,action==='timeout'||action==='finish' ? 1 : 0)
    assert.ok(records.every(s=>s.state==='incomplete' && s.tasks.length===0))
    const before=structuredClone(records)
    finish(['battery'])
    await new Promise(resolve=>setImmediate(resolve))
    assert.deepEqual(records,before)
    assert.ok((await daily.call(event(battery),ctx)).block)
  }
})

test('preparation respects missing permissions and rechecks the final tool choice',async()=>{
  const h=harness(['battery'])
  const disabled={...payload,tool_choice:'none'}
  await h.daily.prepare(disabled)
  assert.equal(h.plans.length,0)
  await h.daily.prepare(payload)
  assert.equal(h.plans.length,1)
  assert.equal(h.state(),undefined)
  assert.equal(await h.request(disabled),'passthrough')
  assert.equal(h.state(),undefined)
  assert.ok((await h.daily.call(event(battery),h.ctx)).block)
})

test('a question about particular files is never answered with a device total',async()=>{
  const files={intent:[['other',.99]],applicability:[['files',.99]],scopeWords:[['files',.98]]}
  const run=async(labels,{scores=files,classifier=()=>abstain,asked='SYNTHETIC_REQUEST'}={})=>{
    const branch=[],controller=new AbortController(),ctx={hasUI:true,model:{provider:'phone',id:model},signal:controller.signal,
      sessionManager:{getBranch:()=>branch},ui:{confirm:()=>assert.fail('no prompt')}}
    const daily=createDaily({appendEntry:(customType,data)=>branch.push({customType,data:structuredClone(data)})},classifier,async()=>labels,{predictor:()=>scores})
    branch.push({message:message('SYNTHETIC_REQUEST')})
    assert.equal(daily.inspect(asked,ctx),undefined)
    daily.begin('SYNTHETIC_REQUEST',ctx)
    const p=await daily.request(payload,'Fixture help',()=>'passthrough')
    return {p,daily,branch}
  }
  for (const labels of [['storage'],['stats'],['storage','battery']]) {
    const {p,daily,branch}=await run(labels)
    noTools(p)
    assert.match(daily.finish().content[0].text,/particular files.*No lookup ran/)
    assert.equal((await daily.call(event(storage),{})).block,true)
    assert.deepEqual(branch.at(-1).data.ids,[])
  }
  // An unrelated reading, one unsure reviewer, a stale review, or MiniLM
  // independently naming storage leaves the ordinary route alone.
  only((await run(['battery'])).p,battery)
  for (const change of [{scopeWords:[['files',.5]]},{applicability:[['device',.99]]},{scopeWords:undefined},{applicability:[['files',NaN]]},
    {applicability:[['files',.7]],scopeWords:[['files',.7]]}])
    only((await run(['storage'],{scores:{...files,...change}})).p,storage)
  only((await run(['storage'],{asked:'AN_EARLIER_REQUEST'})).p,storage)
  only((await run(['storage'],{classifier:()=>guess})).p,storage)
})

test('an open file chat ends after one failed call and never shows an unsent tool request',async()=>{
  const options={OMP_MOBILE_DAILY:'1',OMP_MOBILE_FILES:'1',OMP_MOBILE_PROFILE:'phone'}
  const saved=Object.fromEntries(Object.keys(options).map(k=>[k,process.env[k]]))
  Object.assign(process.env,options)
  try {
    const asked='How many voice memos did I make this week?'
    const open=async(verdict,plan='other')=>{
      const hooks={},branch=[],scores={intent:[['other',.99]],applicability:[[verdict,.52]],scopeWords:[['device',.4]]}
      const ctx={hasUI:true,model:{provider:'phone',id:model},signal:new AbortController().signal,
        sessionManager:{getBranch:()=>branch},ui:{confirm:()=>assert.fail('no prompt')}}
      const api={appendEntry:(customType,data)=>branch.push({customType,data:structuredClone(data)}),on:(n,f)=>{ hooks[n]=f }}
      const daily=createDaily(api,()=>abstain,async()=>[plan],{predictor:()=>scores})
      phoneOutput({...api},daily)
      hooks.session_start()
      hooks.context({messages:[message(asked)]},ctx)
      const first=await hooks.before_provider_request({payload})
      const say=text=>hooks.assistant_message({message:{stopReason:'stop',content:[{type:'text',text}]}})?.content[0].text
      const bash={toolName:'bash',toolCallId:'b1',input:{command:'ls /sdcard/Recordings'}}
      const after=isError=>hooks.context({messages:[message(asked),
        {role:'assistant',content:[{type:'toolCall',id:'b1',name:'bash',arguments:bash.input}]},
        {role:'toolResult',toolName:'bash',toolCallId:'b1',isError,content:[{type:'text',text:'x'}]}]},ctx)
      return {hooks,ctx,first,say,bash,after,daily}
    }
    for (const verdict of ['files','outside']) {
      const t=await open(verdict)
      assert.equal(t.daily.fileChat,true)
      // The first proposal still reaches the ordinary approval prompt.
      assert.equal(await t.hooks.tool_call(t.bash,t.ctx),undefined)
      t.after(true)
      noTools(await t.hooks.before_provider_request({payload}))
      assert.equal((await t.hooks.tool_call({...t.bash,toolCallId:'b2'},t.ctx)).block,true)
      assert.match(t.say('OK'),/^That check didn’t work, so I stopped/)
    }
    // A successful call, or a question about something else, keeps its route.
    for (const [verdict,failed] of [['files',false],['device',true]]) {
      const t=await open(verdict)
      t.after(failed)
      assert.notEqual((await t.hooks.before_provider_request({payload}))?.max_tokens,12)
      assert.equal(await t.hooks.tool_call({...t.bash,toolCallId:'b2'},t.ctx),undefined)
    }
    const raw=JSON.stringify({op:'photo_inventory',path:'DCIM/Camera',query:'list',order:'top-3',limit:'10',offset:'0',review:'start'})
    for (const verdict of ['files','explain']) {
      const shown=(await open(verdict)).say(raw)
      assert.match(shown,/Nothing ran/)
      assert.ok(!shown.includes('"op"'))
    }
    // JSON the user may have wanted, or an answer that merely contains some, stays.
    for (const text of ['{"name":"Ada","op":"add"}','[1,2]','Use {"op":"list"} to list files.','Plain answer.'])
      assert.equal((await open('explain')).say(text),undefined,text)
  } finally {
    for (const [key,value] of Object.entries(saved)) {
      if (value===undefined) delete process.env[key]
      else process.env[key]=value
    }
  }
})

test('a live reading named together with a picture is left out',()=>{
  assert.deepEqual(parsePlan('["battery","visual"]'),['visual'])
  assert.deepEqual(parsePlan('["visual","screen_text"]'),['visual'])
  for(const bad of ['["visual","cancel"]','["visual","delete"]','["battery","chat"]'])assert.equal(parsePlan(bad),undefined)
})
