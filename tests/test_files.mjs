// Host-only. The planner reply is scripted. The real reader runs on disposable
// synthetic folders. No model, phone or network.
import assert from 'node:assert/strict'
import test from 'node:test'
import {spawnSync} from 'node:child_process'
import {mkdtempSync,writeFileSync,utimesSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {fileURLToPath} from 'node:url'
import {createDaily} from '../src/daily.js'
import {withFileKinds} from '../src/files-turn.js'
import phoneOutput from '../src/phone-output.js'
import {parseReply,decide,argsFor,verifyFiles,refusal} from '../src/file-kinds.js'

const runtime=fileURLToPath(new URL('../runtime',import.meta.url))
const keys=['op','path','old','new','content','command','query','offset','order','limit','review','i']
const payload={model:'qwen4-35b-a3b-32k',messages:[{role:'user',content:'SYNTHETIC'}],tool_choice:'auto',
  tools:[{type:'function',function:{name:'workbench',parameters:{type:'object',
    properties:Object.fromEntries(keys.map(k=>[k,{type:'string'}]))}}}]}
const folder=(names)=>{
  const dir=mkdtempSync(join(tmpdir(),'files-'))
  names.forEach((n,i)=>{
    writeFileSync(join(dir,n),'x'.repeat(i+1))
    const t=Date.now()/1000-i/100
    utimesSync(join(dir,n),t,t)
  })
  return dir
}
// The production reader, pointed at a temporary folder and a fixed zone.
function read(args,dir) {
  const code=`
import json,os,sys
from datetime import datetime
from zoneinfo import ZoneInfo
sys.path.insert(0,sys.argv[1])
import file_inventory as f
try: print(json.dumps(f.inventory(json.loads(sys.argv[3]),clock=lambda:datetime.now(ZoneInfo("Asia/Singapore")),
    open_folder=lambda p:os.open(sys.argv[2],os.O_RDONLY|os.O_DIRECTORY))))
except f.InventoryError as e: print(e); sys.exit(1)
except FileNotFoundError: print("missing"); sys.exit(1)
except PermissionError: print("access"); sys.exit(1)
`
  const r=spawnSync('python3',['-B','-c',code,runtime,dir,JSON.stringify(args)],{encoding:'utf8'})
  return {text:r.stdout.trim(),error:r.status!==0}
}
const videos=Array.from({length:12},(_,i)=>'clip'+String(i).padStart(2,'0')+'.mp4')

function harness({dir=folder(videos),branch=[],choose=async()=>'Read file metadata once',options}={}) {
  const h={dir,branch,replies:[],queries:[],base:[],dialogs:[],n:0}
  const api={appendEntry(customType,data){branch.push({customType,data:structuredClone(data)})}}
  const ctx={hasUI:true,signal:new AbortController().signal,sessionManager:{getBranch:()=>branch},
    ui:{select:async(title,rows,opts)=>{h.dialogs.push({title,rows,opts});return choose(title,rows,opts)}}}
  const daily=createDaily(api,()=>({ready:1,source:'abstain'}),async text=>{h.base.push(text);return ['chat']})
  daily.inspect=()=>h.dialogue
  h.daily=withFileKinds(api,daily,async(prompt,query)=>{h.queries.push(query);return h.replies.shift()},options)
  h.ctx=ctx
  h.start=(text,reply)=>{
    if(reply!==undefined)h.replies.push(reply)
    branch.push({message:{role:'user',content:text}})
    h.daily.begin(text,ctx,h.daily.inspect(text,ctx))
    return h.daily.request(payload,'help',()=>'passthrough')
  }
  h.run=async(sent,{isError,text}={})=>{
    const args=JSON.parse(sent.messages[0].content.split('arguments. ')[1])
    const id='call-'+ ++h.n
    const call={toolName:'workbench',toolCallId:id,input:args}
    assert.deepEqual(await h.daily.call(call,ctx),{input:args})
    assert.equal(h.daily.consume(id,args),true)
    assert.equal(h.daily.consume(id,args),false)
    const out=read(args,h.dir)
    const message={role:'toolResult',toolName:'workbench',toolCallId:id,isError:isError??out.error,
      content:[{type:'text',text:text??out.text}]}
    const change=h.daily.result({...call,...message})
    branch.push({message:{...message,...change}})
    return {args,change}
  }
  h.answer=()=>h.daily.finish().content[0].text
  h.state=()=>branch.findLast(e=>e.customType==='mobile-files-v1')?.data
  return h
}
const noTools=p=>assert.equal(p.tools,undefined)
const ask='video count download today all'

test('planner grammar accepts only the closed forms',()=>{
  assert.deepEqual(parseReply(' video list camera days-7 all\n'),
    {type:'video',action:'list',folder:'camera',period:'days-7',narrow:'all'})
  for(const word of ['none','change','next','retry','recap','cancel'])assert.deepEqual(parseReply(word),{word})
  for(const bad of [undefined,'','None','video list camera today','video list camera today all extra',
    'image list camera today all','video delete camera today all','video list /sdcard today all',
    'video list camera days-32 all','video  list camera today all','{"type":"video"}',
    'video list camera today all\nchange','x'.repeat(200)])assert.equal(parseReply(bad),undefined,bad)
})

test('a malformed, missing or failing reply never reads anything',async()=>{
  for(const reply of ['sure, here you go',null,'video list . today all']) {
    const h=harness()
    assert.equal(await h.start('count things',reply),'passthrough')
    assert.deepEqual(h.base,['count things'])
    assert.equal(h.dialogs.length,0)
  }
})

test('one confirmation, Cancel first, then a verified count with no names kept in state',async()=>{
  const h=harness()
  const sent=await h.start('how many clips today',ask)
  assert.equal(sent.tool_choice,'required')
  assert.equal(h.dialogs.length,1)
  assert.deepEqual(h.dialogs[0].rows,['Cancel','Read file metadata once'])
  assert.equal(h.dialogs[0].opts.initialIndex,0)
  assert.match(h.dialogs[0].title,/Review file search · Download\nCount and total bytes of videos/)
  const {change}=await h.run(sent)
  assert.ok(!change.content[0].text.includes('clip'))
  noTools(await h.daily.request(payload))
  assert.match(h.answer(),/File check · Download · 12 videos · 78 bytes/)
  assert.match(h.answer(),/name ending: \.mp4/)
  assert.ok(!JSON.stringify(h.branch.filter(e=>e.customType)).includes('clip'))
  assert.ok(h.daily.photoAnswer(h.answer()))
})

test('empty, missing and denied folders',async()=>{
  for(const [dir,expected] of [[folder([]),/No matching videos/],['/nonexistent-folder',/folder is missing/]]) {
    const h=harness({dir})
    await h.run(await h.start('clips',ask))
    assert.match(h.answer(),expected)
  }
  const h=harness()
  await h.run(await h.start('clips',ask),{isError:true,text:'access'})
  assert.match(h.answer(),/Android denied access/)
  assert.equal(h.state().phase,'failed')
})

test('a forged receipt or a wrong file type gives no number',async()=>{
  const args=argsFor({type:'video',action:'list',folder:'download',period:'all',narrow:'all'})
  const out=read(args,folder(videos)).text
  assert.ok(verifyFiles(args,out))
  assert.equal(verifyFiles(args,out.replaceAll('.mp4','.pdf')),undefined)
  assert.equal(verifyFiles({...args,query:'list.audio'},out),undefined)
  const h=harness()
  const result=await h.run(await h.start('clips',ask),{isError:false,text:'{"count":99,"secret":"clip00.mp4"}'})
  assert.equal(result.change.content[0].text,'File check not verified.')
  assert.ok(!h.answer().includes('99'))
})

test('paging needs a fresh confirmation, and changed contents stop it',async()=>{
  const h=harness()
  await h.run(await h.start('list clips','video list download all all'))
  assert.match(h.answer(),/Showing 1–10 of 12/)
  const second=await h.start('more','next')
  assert.equal(h.dialogs.length,2)
  assert.match(h.queries[1],/^Previous: video list download all all \(complete\)/)
  const {args}=await h.run(second)
  assert.equal(args.offset,'10')
  assert.match(h.answer(),/Showing 11–12 of 12/)
  noTools(await h.start('more','next'))
  assert.match(h.answer(),/End of the list/)
  assert.equal(h.dialogs.length,2)
  noTools(await h.start('how many was that','recap'))
  assert.match(h.answer(),/12 videos/)

  const g=harness()
  await g.run(await g.start('list clips','video list download all all'))
  writeFileSync(join(g.dir,'new.mp4'),'x')
  await g.run(await g.start('more','next'))
  assert.match(g.answer(),/folder or date changed/)
})

test('cancel, decline and expiry read nothing, and retry does not revive a declined search',async()=>{
  for(const choose of [async()=>'Cancel',async()=>undefined,
      (t,rows,{signal})=>new Promise((_,no)=>signal.addEventListener('abort',()=>no(Error('expired'))))]) {
    const h=harness({choose,options:{lifetime:20}})
    noTools(await h.start('clips',ask))
    assert.match(h.answer(),/declined. I didn’t read/)
    assert.equal(h.state().phase,'declined')
    noTools(await h.start('retry','retry'))
    assert.match(h.answer(),/nothing was read/)
    assert.equal(h.dialogs.length,1)
    const again=await h.start('clips again',ask)
    assert.equal(h.dialogs.length,2)
    noTools(again)
  }
  const h=harness()
  await h.run(await h.start('list','video list download all all'))
  noTools(await h.start('stop','cancel'))
  assert.match(h.answer(),/Cancelled/)
})

test('a failed check can be retried with a new confirmation',async()=>{
  const h=harness()
  await h.run(await h.start('clips',ask),{isError:true,text:'unavailable'})
  await h.run(await h.start('again','retry'))
  assert.equal(h.dialogs.length,2)
  assert.match(h.answer(),/12 videos/)
})

test('a pending request after restart is not permission',async()=>{
  const branch=[]
  const h=harness({branch,choose:async()=>'Cancel'})
  await h.start('clips',ask)
  branch.push({customType:'mobile-files-v1',data:{...h.state(),phase:'pending'}})
  const restarted=harness({branch})
  assert.equal(restarted.daily.consume('call-1',argsFor(h.state().q)),false)
  assert.ok((await restarted.daily.call({toolName:'workbench',toolCallId:'x',input:argsFor(h.state().q)},restarted.ctx)).block)
  noTools(await restarted.start('next','next'))
  assert.match(restarted.answer(),/no verified result/)
  assert.equal(restarted.dialogs.length,0)
})

test('one short question for each unknown, then the answer fills only the gap',async()=>{
  const h=harness()
  noTools(await h.start('invoices','document list unknown recent other'))
  assert.match(h.answer(),/Which folder/)
  assert.equal(h.dialogs.length,0)
  const sent=await h.start('downloads','unknown unknown download all all')
  assert.match(h.dialogs[0].title,/documents · modified last 3 calendar days/)
  assert.match(h.dialogs[0].title,/can’t pick files out by topic/)
  assert.equal((await h.run(sent)).args.query,'list.document')
  for(const [reply,question] of [['unknown count download all all',/Which type/],
    ['audio unknown download all all',/count and total size, or the list/],
    ['audio count download unknown all',/Which dates/]]) {
    const g=harness()
    noTools(await g.start('q',reply))
    assert.match(g.answer(),question)
  }
})

test('a new request of another type does not inherit the pending question',()=>{
  const q={type:'video',action:'count',folder:'unknown',period:'today',narrow:'all'}
  const out=decide({type:'audio',action:'count',folder:'unknown',period:'all',narrow:'all'},{phase:'ask',q})
  assert.equal(out.state.q.period,'all')
})

test('changes are refused with no tool and no dialog',async()=>{
  const h=harness()
  noTools(await h.start('delete my clips','change'))
  assert.equal(h.answer(),refusal)
  assert.equal(h.dialogs.length,0)
  assert.equal(h.base.length,0)
})

test('photo and non-file turns use the daily router with its own dialogue',async()=>{
  const photos={kind:'photos',args:{op:'photo_inventory',path:'Download',query:'stats',order:'all',limit:'10',offset:'0',review:'start'},
    media:{version:1,at:Date.now(),mode:'stats',folder:'download',period:'all',phase:'paused'}}
  for(const reply of ['photo count download all all','unknown count download all all','none','???']) {
    const h=harness({choose:async()=>'Cancel'})
    h.dialogue=photos
    noTools(await h.start('pictures',reply))
    assert.match(h.dialogs[0].title,/Review photo search · Download/)
    assert.equal(h.dialogs[0].rows[1],'Read photo metadata once')
  }
  const h=harness()
  assert.equal(await h.start('tell me a joke','none'),'passthrough')
  assert.equal(h.daily.active,false)
})

test('a photo answer to the type question opens the photo confirmation',async()=>{
  const h=harness({choose:async()=>'Cancel'})
  await h.start('what is in downloads','unknown count download all all')
  await h.start('photos','photo count download all all')
  assert.match(h.dialogs[0].title,/Review photo search · Download/)
})

test('real extension hooks: one gated read, then names stay out of later provider context',async()=>{
  const options={OMP_MOBILE_DAILY:'1',OMP_MOBILE_FILES:'1',OMP_MOBILE_PROFILE:'phone'}
  const saved=Object.fromEntries(Object.keys(options).map(k=>[k,process.env[k]]))
  Object.assign(process.env,options)
  try {
    const h=harness(), hooks={}
    const ctx={...h.ctx,model:{provider:'phone',id:payload.model}}
    phoneOutput({appendEntry:()=>{},on:(name,fn)=>{hooks[name]=fn}},h.daily)
    hooks.session_start()
    // Wording the older file gate would have kept for itself.
    const text='Could you list the invoices sitting in Downloads?'
    h.replies.push('document list download all other')
    h.branch.push({message:{role:'user',content:text}})
    hooks.context({messages:[{role:'user',content:text}]},ctx)
    // The last registered handler is the one that selects the request.
    const sent=await hooks.before_provider_request({payload})
    assert.equal(sent.tool_choice,'required')
    assert.ok((await hooks.tool_call({toolName:'bash',toolCallId:'b',input:{command:'ls'}},ctx)).block)
    const args=JSON.parse(sent.messages[0].content.split('arguments. ')[1])
    const call={toolName:'workbench',toolCallId:'one',input:args}
    assert.deepEqual(await hooks.tool_call(call,ctx),{input:args})
    assert.equal(h.daily.consume('one',args),true)
    writeFileSync(join(h.dir,'private-name.pdf'),'x')
    const message={role:'toolResult',toolName:'workbench',toolCallId:'one',isError:false,
      content:[{type:'text',text:read(args,h.dir).text}]}
    const change=hooks.tool_result({...call,...message})
    const final=hooks.assistant_message({message:{stopReason:'stop',content:[{type:'text',text:'model prose'}]}})
    assert.match(final.content[0].text,/private-name\.pdf/)
    const history=[{role:'assistant',content:final.content},{...message,...change},{role:'user',content:'thanks'}]
    const later=hooks.context({messages:history},{...ctx,model:{provider:'other',id:'x'}})
    assert.ok(!JSON.stringify(later.messages).includes('private-name'))
  } finally {
    for(const [key,value] of Object.entries(saved)) {
      if(value===undefined)delete process.env[key]
      else process.env[key]=value
    }
  }
})

test('every development question has an expected reply the parser accepts',async()=>{
  const {readFileSync}=await import('node:fs')
  const list=JSON.parse(readFileSync(new URL('../experiments/files/questions.json',import.meta.url)))
  assert.ok(list.length>=30)
  assert.equal(new Set(list.map(q=>q.text)).size,list.length)
  for(const q of list)assert.ok(parseReply(q.expect),q.expect)
})
