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
import {withFileKinds,filesFirst,fileKindsOn,notStarted} from '../src/files-turn.js'
import phoneOutput from '../src/phone-output.js'
import {parseReply,parseChanges,decide,argsFor,verifyFiles,refusal,unread,filesPlanPrompt,picksFiles,askPlanner,followPrompt} from '../src/file-kinds.js'
import {planPrompt,scopePrompt} from '../src/daily-plan.js'
import {plan} from '../src/daily.js'
import {createHash} from 'node:crypto'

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
  const h={dir,branch,replies:[],queries:[],prompts:[],base:[],dialogs:[],n:0}
  const api={appendEntry(customType,data){branch.push({customType,data:structuredClone(data)})}}
  const ctx={hasUI:true,signal:new AbortController().signal,sessionManager:{getBranch:()=>branch},
    ui:{select:async(title,rows,opts)=>{h.dialogs.push({title,rows,opts});return choose(title,rows,opts)}}}
  h.maybe=true
  h.label='["chat"]'
  h.labelled=[]
  const make=planner=>{
    const daily=createDaily(api,()=>({ready:1,source:'abstain'}),planner)
    daily.inspect=()=>h.dialogue
    daily.maybeFiles=()=>h.maybe
    daily.maybePhoto=()=>h.photo
    return daily
  }
  h.daily=withFileKinds(api,make,async(prompt,query)=>{
    if(prompt===filesPlanPrompt) {
      h.labelled.push(query)
      h.base.push(JSON.parse(query.slice(0,query.lastIndexOf('\n'))).request)
      return h.label
    }
    h.queries.push(query)
    h.prompts.push(prompt)
    return h.replies.shift()
  },options)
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
  // A repeated last word is the same answer. Any other sixth word is not.
  assert.deepEqual(parseReply('video count camera calendar all all'),parseReply('video count camera calendar all'))
  for(const bad of ['video count camera calendar all pdf','video count camera calendar all all all','video count count camera calendar all'])
    assert.equal(parseReply(bad),undefined,bad)
  for(const word of ['none','change','next','retry','recap','cancel'])assert.deepEqual(parseReply(word),{word})
  for(const bad of [undefined,'','None','video list camera today','video list camera today all extra',
    'video  list camera today all','{"type":"video"}','I can help you with that','one two three four five',
    'x'.repeat(200)])assert.equal(parseReply(bad),undefined,bad)
})

test('a malformed, missing or failing reply never reads anything',async()=>{
  for(const reply of ['sure, here you go',null,'one two three four five']) {
    const h=harness()
    noTools(await h.start('count things',reply))
    assert.equal(h.answer(),unread)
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
  assert.match(h.queries[1],/^Last check: video list download all all \(shown\)\. Request: /)
  assert.equal(h.prompts[1],followPrompt)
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
    h.replies.push('new')
    const again=await h.start('clips again',ask)
    assert.equal(h.dialogs.length,2)
    noTools(again)
  }
  const h=harness()
  await h.run(await h.start('list','video list download all all'))
  noTools(await h.start('stop','cancel'))
  assert.match(h.answer(),/Cancelled/)
})

test('naming a turned down check again opens a fresh confirmation, and only then',async()=>{
  const answers=['Cancel','Cancel']
  const h=harness({choose:async(t,rows)=>answers.length ? answers.shift() : rows.at(-1).label??rows.at(-1)})
  noTools(await h.start('clips',ask))
  assert.equal(h.state().phase,'declined')
  // Qwen repeats a part that is already the same. Cancelling again still reads nothing.
  noTools(await h.start('ok, count the clips after all','action=count'))
  assert.equal(h.dialogs.length,2)
  assert.match(h.answer(),/declined. I didn’t read/)
  const third=await h.start('fine, the clips in downloads','type=video folder=download')
  assert.equal(h.dialogs.length,3)
  await h.run(third)
  assert.match(h.answer(),/12 videos/)
  assert.equal(h.state().phase,'complete')
  // After a finished check the same words are still not a new request.
  noTools(await h.start('the clips','action=count'))
  assert.equal(h.answer(),unread)
  assert.equal(h.dialogs.length,3)
  // A plain yes is not a request. It gets the "ask again" answer, as before.
  const g=harness({choose:async()=>'Cancel'})
  noTools(await g.start('clips',ask))
  noTools(await g.start('ok do it','retry'))
  assert.equal(g.dialogs.length,1)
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
  const sent=await h.start('downloads','folder=download')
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
  await h.start('photos','type=photo')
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

test('with the switch off the daily prompt is byte-identical',async()=>{
  const sha=x=>createHash('sha256').update(x).digest('hex')
  // Pinned from the commit this branch started on.
  assert.equal(sha(planPrompt),'ec409fb76efc44444fbd54a81eb0e7750d5b820e30e4db71c9d024386fdc4e9b')
  assert.equal(sha(scopePrompt),'378e8f21b5d6efbf2983f1ab3120030722cb993a035ebe4ab5bae3d2ccbc9232')
  const sent=[]
  await plan('SYNTHETIC',null,undefined,async prompt=>{sent.push(prompt);return '["chat"]'})
  assert.deepEqual(sent,[planPrompt])
  assert.ok(!planPrompt.includes('files ='))
  const added=filesPlanPrompt.split('\n').filter(x=>!planPrompt.split('\n').includes(x))
  assert.equal(added.length,1)
  assert.equal(filesPlanPrompt.replace(added[0]+'\n',''),planPrompt)
})

test('plain turns pay one daily planner call and never the file planner',async()=>{
  const h=harness()
  h.maybe=false
  assert.equal(await h.start('tell me a joke'),'passthrough')
  assert.equal(h.labelled.length,1)
  assert.equal(h.queries.length,0)
  assert.equal(h.daily.active,false)
})

test('the files label hands the turn to the file planner, through one confirmation',async()=>{
  for(const label of ['["files"]','{"labels":["storage","files"]}','[{"label":"files"}]','[{"intent":"files"}]',
    '[{"label":"files","intent":"count, list or size"},{"label":"storage","intent":"disk space"}]']) {
    assert.ok(picksFiles(label))
    const h=harness()
    h.maybe=false
    h.label=label
    const sent=await h.start('clips',ask)
    assert.equal(sent.tool_choice,'required')
    assert.equal(h.labelled.length,1)
    assert.equal(h.queries.length,1)
    assert.equal(h.daily.active,true)
    await h.run(sent)
    noTools(await h.daily.request(payload))
    assert.match(h.answer(),/12 videos/)
  }
  // The second choice may still say it is not ours.
  const h=harness()
  h.maybe=false
  h.label='["files"]'
  assert.equal(await h.start('hmm','none'),'passthrough')
  assert.equal(h.daily.active,false)
  assert.equal(h.dialogs.length,0)
})

test('a file planner that already declined is not asked again',async()=>{
  const h=harness()
  h.label='["files"]'
  assert.equal(await h.start('hmm','none'),'passthrough')
  assert.equal(h.queries.length,1)
})

test('only an earlier check, the reviewers or an orphan folder put the file planner first',async()=>{
  const ctx={sessionManager:{getBranch:()=>[]}}
  assert.equal(filesFirst('anything',ctx,undefined,false),false)
  assert.equal(filesFirst('anything',ctx,undefined,true),true)
  assert.equal(filesFirst('anything',ctx,{kind:'orphan'},false),true)
  assert.equal(filesFirst('anything',ctx,{kind:'photos',args:{}},false),false)
  const h=harness({choose:async()=>'Cancel'})
  await h.start('clips',ask)
  assert.equal(filesFirst('again',h.ctx,undefined,false),true)
})

test('the wrapper drops no member of the daily router',()=>{
  const api={appendEntry(){}}
  const inner=Object.keys(createDaily(api))
  const outer=Object.keys(withFileKinds(api,planner=>createDaily(api,undefined,planner)))
  assert.deepEqual(inner.filter(k=>!outer.includes(k)),[])
  assert.equal(createDaily(api).beginFileTurn,undefined)
})

test('switch on, real hooks and reviewers: an open file chat still ends after one failed call',async()=>{
  const options={OMP_MOBILE_DAILY:'1',OMP_MOBILE_FILES:'1',OMP_MOBILE_PROFILE:'phone'}
  const saved=Object.fromEntries(Object.keys(options).map(k=>[k,process.env[k]]))
  Object.assign(process.env,options)
  try {
    const asked='How many voice memos did I make this week?'
    const scores={intent:[['other',.99]],applicability:[['files',.52]],scopeWords:[['device',.4]]}
    for(const first of [true,false]) {
      const hooks={},branch=[],calls=[]
      const ctx={hasUI:true,model:{provider:'phone',id:payload.model},signal:new AbortController().signal,
        sessionManager:{getBranch:()=>branch},ui:{select:()=>assert.fail('no prompt')}}
      const api={appendEntry:(customType,data)=>branch.push({customType,data}),on:(n,f)=>{hooks[n]=f}}
      // first: the reviewers flag it. Otherwise the daily label does.
      const daily=withFileKinds(api,planner=>createDaily(api,()=>({ready:1,source:'abstain'}),planner,
        {predictor:()=>first ? scores : {...scores,applicability:[['device',.52]]}}),
        async prompt=>{calls.push(prompt===filesPlanPrompt?'label':'files');return prompt===filesPlanPrompt?(first?'["other"]':'["files"]'):'none'})
      phoneOutput({...api},daily)
      hooks.session_start()
      hooks.context({messages:[{role:'user',content:asked}]},ctx)
      await hooks.before_provider_request({payload})
      assert.deepEqual(calls,first?['files','label']:['label','files'])
      const bash={toolName:'bash',toolCallId:'b1',input:{command:'ls /sdcard/Recordings'}}
      assert.equal(await hooks.tool_call(bash,ctx),undefined)
      // The daily label path has no reviewer flag, so nothing is cut short there.
      assert.equal(daily.fileChat,first)
      hooks.context({messages:[{role:'user',content:asked},
        {role:'assistant',content:[{type:'toolCall',id:'b1',name:'bash',arguments:bash.input}]},
        {role:'toolResult',toolName:'bash',toolCallId:'b1',isError:true,content:[{type:'text',text:'x'}]}]},ctx)
      if(!first)continue
      noTools(await hooks.before_provider_request({payload}))
      assert.equal((await hooks.tool_call({...bash,toolCallId:'b2'},ctx)).block,true)
    }
  } finally {
    for(const [key,value] of Object.entries(saved)) {
      if(value===undefined)delete process.env[key]
      else process.env[key]=value
    }
  }
})

test('a turn headed for the older file gate asks for the label alone and otherwise changes nothing',async()=>{
  for(const [label,reply,read] of [['["files"]',ask,true],['["chat"]',undefined,false],['["files"]','none',false],['garbage',undefined,false]]) {
    const h=harness()
    h.label=label
    if(reply)h.replies.push(reply)
    h.branch.push({message:{role:'user',content:'list clips in Downloads'}})
    h.daily.beginFileTurn('list clips in Downloads',h.ctx)
    assert.equal(h.daily.active,true)
    await h.daily.prepare(payload)
    const sent=await h.daily.request(payload,'help',()=>'passthrough')
    assert.equal(h.labelled.length,1)
    if(read) { assert.equal(sent.tool_choice,'required'); assert.equal(h.dialogs.length,1) }
    else {
      assert.equal(sent,'passthrough')
      assert.equal(h.daily.active,false)
      assert.equal(h.daily.present,false)
      assert.equal(h.state(),undefined)
    }
  }
})

test('on by default in the daily phone profile, and 0 turns it off',()=>{
  const daily={OMP_MOBILE_PROFILE:'phone',OMP_MOBILE_DAILY:'1'}
  assert.equal(fileKindsOn(daily),true)
  assert.equal(fileKindsOn({...daily,OMP_MOBILE_FILE_KINDS:'1'}),true)
  assert.equal(fileKindsOn({...daily,OMP_MOBILE_FILE_KINDS:'0'}),false)
  assert.equal(fileKindsOn({...daily,OMP_MOBILE_DAILY:undefined}),false)
  assert.equal(fileKindsOn({...daily,OMP_MOBILE_PROFILE:'dgx'}),false)
})

test('an adapter without the new branch gives one plain message and no loop',async()=>{
  // It may answer in prose, call something else, or fail and be asked again.
  for(const behaviour of ['prose','wrong call','asked again']) {
    const h=harness()
    const sent=await h.start('clips',ask)
    assert.equal(sent.tool_choice,'required')
    if(behaviour==='wrong call')
      assert.ok((await h.daily.call({toolName:'bash',toolCallId:'b',input:{command:'ls'}},h.ctx)).block)
    if(behaviour!=='prose') {
      for(let i=0;i<3;i++)noTools(await h.daily.request(payload))
    }
    assert.equal(h.answer(),notStarted,behaviour)
    assert.equal(h.answer(),notStarted)
    assert.equal(h.dialogs.length,1)
    const args=argsFor(h.state().q)
    assert.equal(h.daily.consume('late',args),false)
    assert.ok((await h.daily.call({toolName:'workbench',toolCallId:'late',input:args},h.ctx)).block)
    assert.equal(h.state().phase,'failed')
  }
})

test('an invalid value becomes a question and dcim means camera',()=>{
  const q=raw=>parseReply(raw)
  assert.equal(q('video count dcim today all').folder,'camera')
  assert.equal(q('video count camera days-180 all').period,'unknown')
  assert.equal(q('video count /sdcard today all').folder,'unknown')
  assert.equal(q('video delete camera today all').action,'unknown')
  assert.equal(q('thing list camera today all').type,'unknown')
  assert.equal(q('unknown count download all unknown').narrow,'other')
  assert.deepEqual(q('change cancel unknown unknown unknown'),{word:'change'})
  // Two layouts the phone model really sent.
  assert.deepEqual(q('TYPE: audio ACTION: count FOLDER: download PERIOD: all NARROW: all'),q('audio count download all all'))
  assert.deepEqual(q('change\nnone\ndocuments\nall\nall\nother'),{word:'change'})
  for(const bad of ['ACTION: count TYPE: audio FOLDER: download PERIOD: all NARROW: all','cancel\nvideo count download all all',
    'I would say\nvideo delete camera today all','So maybe\nvideo count camera today','x'.repeat(2100)+'\nvideo count camera today all'])
    assert.equal(q(bad),undefined,bad)
  // Three more that the phone sent. Each held the right answer.
  assert.deepEqual(q('TYPE: document\nACTION: count\nFOLDER: documents\nPERIOD: recent\nNARROW: spreadsheet'),q('document count documents recent spreadsheet'))
  assert.deepEqual(q('none\nThe system cannot total the storage used by camera apps.'),{word:'none'})
  assert.deepEqual(q('The request is asking to count spreadsheet files.\n\nSo the reply should be:\n\n`spreadsheet count download all all`'),
    q('document count download all spreadsheet'))
  // Five more from the phone: a full answer first, then extra words, or labels without colons.
  assert.deepEqual(q('photo count camera today all all\nnone'),q('photo count camera today all'))
  const labelled=(...v)=>['TYPE','ACTION','FOLDER','PERIOD','NARROW'].map((k,i)=>k+': '+v[i]).join('\n')
  assert.deepEqual(q(labelled('audio','count','documents','all','all')+'\n\nThe voice memos in your Documents folder add up to a total size in megabytes.'),q('audio count documents all all'))
  assert.deepEqual(q(labelled('unknown','list','download','all','all')+'\n\nThe request asks to list all files, with no type.'),q('unknown list download all all'))
  assert.deepEqual(q(labelled('photo','list','camera','all','all')+'\n\nThis is about the photo edited last.'),q('photo list camera all all'))
  assert.deepEqual(q('TYPE unknown ACTION count FOLDER download PERIOD all NARROW all'),q('unknown count download all all'))
  assert.deepEqual(q('`photo list camera top-4 all`\nThat shows the newest four.'),q('photo list camera top-4 all'))
  assert.deepEqual(q('look camera\nThe newest photo shows it.'),{word:'look',source:'camera'})
  assert.equal(q('look camera\nphoto list camera top-1 all'),undefined)
  // A second, different answer or a control word after it is not one answer. Nor is a near miss.
  for(const bad of ['photo count camera today all\nphoto count download today all','photo count camera today all\ncancel',
    'photo count camera today all\nchange','photo count camera today all\nNext.',
    labelled('photo','list','camera','all','all')+'\n\nvideo list camera all all',
    labelled('photo','list','camera','all','all')+'\n\n'+labelled('video','list','camera','all','all'),
    'photo delete camera today all\nThat removes them.','photo count camera today\nall\nSo that is the answer.',
    'photo count camera today all extra\nThat is the answer.','video count camera today all '+'x'.repeat(2100)])
    assert.equal(q(bad),undefined,bad)
  assert.equal(q('pdf list download all other').narrow,'other')
  assert.deepEqual(parseChanges('folder=dcim period=days-90'),{changes:{folder:'camera',period:'unknown'}})
  assert.deepEqual(parseChanges('folder=documents, action=list, period=days-7'),{changes:{folder:'documents',action:'list',period:'days-7'}})
  // A garbled value becomes a question, never a guess.
  assert.deepEqual(parseChanges('folder=download,, type=audio'),{changes:{folder:'unknown',type:'audio'}})
  for(const bad of ['','folder','path=/sdcard','folder=download folder=documents','folder=download please',undefined])
    assert.equal(parseChanges(bad),undefined,String(bad))
})

test('one call names a follow-up or the changed parts',async()=>{
  const previous={phase:'ask',q:{type:'audio',action:'unknown',folder:'download',period:'all',narrow:'all'}}
  const ask=async(...replies)=>{
    const prompts=[]
    const reply=await askPlanner('just how many',previous,async prompt=>{prompts.push(prompt);return replies.shift()})
    return {reply,prompts}
  }
  assert.deepEqual(await ask('action=count'),{reply:{changes:{action:'count'}},prompts:[followPrompt]})
  // Nothing was shown yet, so there is nothing to repeat or continue.
  for(const word of ['recap','next'])assert.deepEqual(await ask(word),{reply:undefined,prompts:[followPrompt]})
  for(const word of ['cancel','retry'])assert.deepEqual(await ask(word),{reply:{word},prompts:[followPrompt]})
  assert.deepEqual(await ask('forbidden'),{reply:{word:'change'},prompts:[followPrompt]})
  assert.deepEqual(await ask('cancel\nThe person wants to stop.'),{reply:{word:'cancel'},prompts:[followPrompt]})
  assert.deepEqual(await ask('cancel\nfolder=download'),{reply:undefined,prompts:[followPrompt]})
})

test('a changed detail keeps the rest, through a fresh confirmation',async()=>{
  const h=harness()
  await h.run(await h.start('list clips','video list download all all'))
  const sent=await h.start('and the sound ones','type=audio')
  assert.equal(h.dialogs.length,2)
  assert.deepEqual(h.prompts.slice(1),[followPrompt])
  assert.equal((await h.run(sent)).args.query,'list.audio')
})

test('new, forbidden and unreadable follow-ups',async()=>{
  const fresh=async(replies)=>{
    const h=harness()
    await h.run(await h.start('list clips','video list download all all'))
    h.replies.push(...replies.slice(0,-1))
    const sent=await h.start('again',replies.at(-1))
    return {h,sent}
  }
  let {h,sent}=await fresh(['new','audio count documents all all'])
  assert.equal(sent.tool_choice,'required')
  assert.ok(!h.queries.at(-1).includes('Previous'))
  ;({h,sent}=await fresh(['forbidden']))
  noTools(sent)
  assert.equal(h.answer(),refusal)
  for(const replies of [['maybe'],['next please'],['cancel folder=download'],['folder=download cancel'],['The folder=download one.']]) {
    ;({h,sent}=await fresh(replies))
    noTools(sent)
    assert.equal(h.answer(),unread)
    // The last check is still there to retry.
    assert.equal(h.state().phase,'complete')
    assert.equal(h.dialogs.length,1)
  }
})

test('a change that changes nothing opens no confirmation',async()=>{
  const h=harness()
  await h.run(await h.start('list clips','video list download all all'))
  noTools(await h.start('hmm','type=video folder=download'))
  assert.equal(h.answer(),unread)
  assert.equal(h.dialogs.length,1)
})

test('the held-out questions are well formed and not in the tuning set',async()=>{
  const {readFileSync}=await import('node:fs')
  const load=name=>JSON.parse(readFileSync(new URL('../experiments/files/'+name,import.meta.url)))
  const held=load('holdout.json'), tuned=load('questions.json')
  for(const q of held) {
    assert.ok(parseReply(q.expect),q.expect)
    assert.ok(!tuned.some(t=>t.id===q.id||t.text.toLowerCase()===q.text.toLowerCase()),q.text)
    assert.ok(!(filesPlanPrompt+followPrompt).toLowerCase().includes(q.text.toLowerCase()),q.text)
  }
})

test('planning and the approval end before OMP drops the step at 30 seconds',async()=>{
  // The person never answers. The approval closes at the shared end time.
  const waits=(_,__,{signal})=>new Promise(resolve=>signal.addEventListener('abort',()=>resolve(undefined)))
  const h=harness({choose:waits})
  h.replies.push(ask);h.daily.begin('clips',h.ctx,h.daily.inspect('clips',h.ctx))
  const start=Date.now()
  noTools(await h.daily.request(payload,'help',()=>'passthrough',start+120))
  assert.equal(h.dialogs.length,1)
  assert.ok(Date.now()-start<2000)
  assert.match(h.answer(),/declined/)
  // A choice that leaves no time to approve says so. It never falls through to a command.
  const slow=harness()
  slow.replies.push(new Promise(()=>{}));slow.daily.begin('clips',slow.ctx,slow.daily.inspect('clips',slow.ctx))
  noTools(await slow.daily.request(payload,'help',()=>'passthrough',Date.now()+10030))
  assert.equal(slow.dialogs.length,0)
  assert.match(slow.answer(),/Planning took too long/)
})

// A photo request whose reviewers could not settle. Qwen reads it once more.
const doubt={kind:'clarify',answer:'I couldn’t verify that you wanted a photo check.',unsure:true}
const unsureTurn=(reply,more={})=>{
  const h=harness({choose:async(_,rows)=>rows[1],...more})
  h.maybe=false
  h.dialogue=more.base||doubt
  return {h,out:h.start('latest four pics off my camera roll',reply)}
}
test('an unsure photo request is read once more and still needs its own approval',async()=>{
  const {h,out}=unsureTurn('photo list camera top-4 all')
  const sent=await out
  assert.equal(h.prompts.length,1)
  assert.equal(h.base.length,0)
  assert.equal(h.dialogs.length,1)
  assert.deepEqual(h.dialogs[0].rows,['Cancel','Read photo metadata once'])
  assert.match(h.dialogs[0].title,/DCIM\/Camera\nList names, dates and sizes · modified newest 4/)
  const args=JSON.parse(sent.messages[0].content.split('arguments. ')[1])
  assert.deepEqual([args.op,args.path,args.query,args.order],['photo_inventory','DCIM/Camera','list','top-4'])
  const no=unsureTurn('photo list camera top-4 all',{choose:async()=>'Cancel'})
  noTools(await no.out)
  assert.match(no.h.answer(),/declined/)
})
test('a second reading that settles nothing leaves the first answer and reads nothing',async()=>{
  for(const reply of ['none','nonsense',undefined,'photo count camera all other','photo list camera top-3 pdf']) {
    const {h,out}=unsureTurn(reply)
    noTools(await out)
    assert.equal(h.dialogs.length,0,String(reply))
    assert.equal(h.answer(),doubt.answer,String(reply))
  }
  const {h,out}=unsureTurn('change')
  noTools(await out)
  assert.equal(h.answer(),refusal)
})
test('a missing detail is asked, and the next turn fills only that',async()=>{
  const when={kind:'when',answer:'Which period?',unsure:true}
  const {h,out}=unsureTurn('photo list unknown top-3 all',{base:when})
  noTools(await out)
  assert.match(h.answer(),/^Which folder/)
  h.dialogue=undefined
  const sent=await h.start('Downloads please','folder=download')
  const args=JSON.parse(sent.messages[0].content.split('arguments. ')[1])
  assert.deepEqual([args.op,args.path,args.query,args.order],['photo_inventory','Download','list','top-3'])
  assert.equal(h.dialogs.length,1)
})
test('a photo answer changes nothing unless the photo check was unsure',()=>{
  const q={type:'photo',action:'list',folder:'camera',period:'all',narrow:'all'}
  assert.equal(decide(q).kind,'delegate')
  assert.equal(decide(q,undefined,true).kind,'delegate')
  assert.equal(decide(q,undefined,false,true).kind,'photos')
  assert.equal(decide({...q,narrow:'other'},undefined,false,true).kind,'delegate')
  assert.equal(filesFirst('x',{},{kind:'clarify'},false),false)
  assert.equal(filesFirst('x',{},doubt,false),true)
})
test('with no reply from the small model, Qwen decides, and otherwise the daily router runs',async()=>{
  const h=harness({choose:async(_,rows)=>rows[1]})
  h.maybe=false
  h.photo={photo:false,folder:'documents'}
  const sent=await h.start('Count up the pictures I saved to Documents','photo count documents all all')
  assert.equal(JSON.parse(sent.messages[0].content.split('arguments. ')[1]).query,'stats')
  const g=harness()
  g.maybe=false
  g.photo={photo:false,folder:undefined}
  assert.equal(await g.start('again please','none'),'passthrough')
  assert.deepEqual(g.base,['again please'])
  // The exact, faster paths come first.
  assert.equal(filesFirst('How much battery do I have?',{},undefined,false,true),false)
})
test('Qwen cannot add a folder or a type that the small model did not hear',()=>{
  const q={type:'photo',action:'count',folder:'camera',period:'today',narrow:'all'}
  const of=(reply,hint)=>decide(reply,undefined,false,hint)
  // No folder was named, so a guessed one becomes the question.
  assert.match(of(q,{photo:true,folder:undefined}).answer,/^Which folder/)
  assert.match(of(q,{photo:true,folder:'download'}).answer,/^Which folder/)
  assert.equal(of(q,{photo:true,folder:'camera'}).dialogue.args.path,'DCIM/Camera')
  assert.equal(of({...q,folder:'unknown'},{photo:true,folder:'download'}).dialogue.args.path,'Download')
  // "camera roll stats" came back as video.
  assert.equal(of({...q,type:'video'},{photo:true,folder:'camera'}).dialogue.args.op,'photo_inventory')
  assert.equal(of({...q,type:'video'},{photo:false,folder:'camera'}).args.op,'file_inventory')
  assert.equal(of({...q,type:'document',narrow:'pdf'},{photo:true,folder:'camera'}).kind,'delegate')
  // A follow-up on an earlier file check is not touched.
  assert.equal(decide({...q,type:'video'},{phase:'complete',q},false,{photo:true}).args.op,'file_inventory')
  // Qwen's own word for a photo.
  assert.equal(parseReply('image list download top-10 all').type,'photo')
})
