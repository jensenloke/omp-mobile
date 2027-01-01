// The four picture and file switch settings, through the real wiring: makeDaily,
// the real planner, file wrapper and extension hooks. Only the key file and the
// local model endpoint are scripted. No model, phone or network.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {syncBuiltinESMExports} from 'node:module'
import test from 'node:test'

const read=fs.readFileSync
fs.readFileSync=(path,...rest)=>String(path).endsWith('/omp.key') ? 'SYNTHETIC' : read(path,...rest)
syncBuiltinESMExports()
const seen=[]
let reply
globalThis.fetch=async(url,options)=>{
  assert.equal(url,'http://127.0.0.1:18765/v1/chat/completions')
  const [system,user]=JSON.parse(options.body).messages
  seen.push({system:system.content,user:user.content})
  return {ok:true,json:async()=>({choices:[{finish_reason:'stop',
    message:{role:'assistant',content:reply(system.content)}}]})}
}
const {makeDaily}=await import('../src/index.js')
const {default:phoneOutput}=await import('../src/phone-output.js')
const {planPrompt}=await import('../src/daily-plan.js')
const {filesPlanPrompt}=await import('../src/file-kinds.js')
const {picturePrompt,problem,prefix}=await import('../src/pictures.js')
const {visualLimit}=await import('../src/conversation.js')
const {withPictures}=await import('../src/pictures-turn.js')

const model='qwen4-35b-a3b-32k'
const tools=[{type:'function',function:{name:'workbench',parameters:{type:'object',
  properties:Object.fromEntries(['op','path','query','command','review'].map(k=>[k,{type:'string'}]))}}}]

async function turn(env,text) {
  Object.assign(process.env,{OMP_MOBILE_FILES:'1',...env})
  const hooks={},branch=[]
  const api={on:(n,f)=>{(hooks[n]??=[]).push(f)},appendEntry:(customType,data)=>branch.push({customType,data})}
  const ctx={hasUI:true,model:{provider:'phone',id:model},signal:new AbortController().signal,
    sessionManager:{getBranch:()=>branch},ui:{select:async()=>'Cancel',confirm:async()=>false}}
  const daily=makeDaily(api,'phone',env)
  phoneOutput(api,daily)
  const fire=async(name,event)=>{
    let out
    for(const f of hooks[name]||[])out=await f(event,ctx)??out
    return out
  }
  const user={role:'user',content:text}
  branch.push({message:user})
  seen.length=0
  await fire('context',{messages:[user]})
  await fire('before_provider_request',{payload:{model,messages:[user],tools,tool_choice:'auto'}})
  const done=await fire('assistant_message',{message:{stopReason:'stop',content:[{type:'text',text:'OK'}]}})
  return {daily,answer:done?.content?.[0]?.text,prompts:seen.map(x=>x.system)}
}

for(const pictures of ['1','0']) for(const files of ['1','0']) {
  const env={OMP_MOBILE_PROFILE:'phone',OMP_MOBILE_DAILY:'1',OMP_MOBILE_PICTURES:pictures,OMP_MOBILE_FILE_KINDS:files}
  const planner=files==='1' ? filesPlanPrompt : planPrompt
  test(`pictures ${pictures}, files ${files}: a picture question`,async()=>{
    reply=system=>system===picturePrompt ? 'camera' : system===planner ? '["visual"]' : 'PICTURE'
    const out=await turn(env,'What is in the last photo I took?')
    assert.equal(out.daily.pictures,pictures==='1' ? true : undefined)
    assert.equal(out.prompts[0],planner)
    if(pictures==='1') {
      assert.ok(out.prompts.includes(picturePrompt))
      // There is no adapter here, so the lookup fails plainly and opens nothing.
      assert.equal(out.answer,problem({code:'unreadable'}))
    } else {
      assert.ok(!out.prompts.includes(picturePrompt))
      assert.equal(out.answer,visualLimit)
      assert.ok(!out.answer.startsWith(prefix))
    }
  })
  test(`pictures ${pictures}, files ${files}: a file-gate request naming a picture`,async()=>{
    reply=system=>system===picturePrompt ? 'none' : '["chat"]'
    const out=await turn(env,'Find menu.jpg in Download')
    const others=out.prompts.filter(p=>p!==picturePrompt)
    assert.equal(out.prompts.length-others.length,pictures==='1' ? 1 : 0)
    // The file side is consulted exactly as it is without pictures.
    const without=await turn({...env,OMP_MOBILE_PICTURES:'0'},'Find menu.jpg in Download')
    assert.deepEqual(others,without.prompts)
    assert.equal(without.prompts.length>0,files==='1')
  })
}

test('the daily prompt is the pinned one when both switches are off',async()=>{
  reply=()=>'["chat"]'
  const out=await turn({OMP_MOBILE_PROFILE:'phone',OMP_MOBILE_DAILY:'1',OMP_MOBILE_PICTURES:'0',
    OMP_MOBILE_FILE_KINDS:'0'},'Tell me a joke')
  assert.deepEqual(out.prompts,[planPrompt])
})

test('fileChat, maybeFiles and beginFileTurn pass through the picture wrapper',()=>{
  const begun=[]
  const inner={reset(){},begin(){},maybeFiles:text=>text==='clips',fileChat:true,
    beginFileTurn:(text)=>begun.push(text),active:false}
  const daily=withPictures(()=>inner)
  assert.equal(daily.maybeFiles('clips'),true)
  assert.equal(daily.maybeFiles('jokes'),false)
  assert.equal(daily.fileChat,true)
  daily.beginFileTurn('how big are my videos',{sessionManager:{getBranch:()=>[]}})
  assert.deepEqual(begun,['how big are my videos'])
})
