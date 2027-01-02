import test from 'node:test'
import assert from 'node:assert/strict'
import {spawnSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
import {createDaily} from '../src/daily.js'
import {inspect,interpret,maybePhoto,photoHint,mediaState,approvePhotos,completedMedia,visualLimit} from '../src/conversation.js'
import {periodName,answerFor,requestFor,verifyPhotos} from '../src/photo-evidence.js'
import workbench from '../src/workbench.js'
import phoneOutput from '../src/phone-output.js'
test('every reader period, folder, summary and list passes the real client receipt checks',()=>{
  const script=fileURLToPath(new URL('./photo_receipts.py',import.meta.url))
  const result=spawnSync('python3',['-IB',script],{encoding:'utf8',timeout:60000,maxBuffer:4*1024*1024})
  assert.equal(result.status,0,String(result.error||result.stderr))
  const folders=new Map([['DCIM/Camera','camera'],['Download','download'],['Documents','documents']])
  const rows=result.stdout.trim().split('\n')
  // Three folders, all 136 periods, both queries and 19 additional pages per folder.
  assert.equal(rows.length,3*(136*2+19))
  for(const row of rows) {
    const [req,d,now]=JSON.parse(row)
    const actual=requestFor({mode:req.query,period:req.order,folder:folders.get(req.path),
      offset:Number(req.offset),snapshot:req.review})
    assert.deepEqual(actual,req)
    assert.deepEqual(verifyPhotos(actual,JSON.stringify(d),now),d)
    assert.equal(verifyPhotos(actual,JSON.stringify(d),now+86400000),undefined)
    const answer=answerFor(d)
    assert(answer.includes(d.path) && answer.includes(periodName(d.order)))
    assert(d.items.every(i=>answer.includes(i.name)))
    assert.equal(answer.includes('Say “next”'),req.query==='list'&&d.offset+d.items.length<d.count)
  }
})
const s=(intent,mode='none',folder='none',period='none',amounts=[])=>({
  intent:[[intent,.98]],mode:[[mode,.99]],folder:[[folder,.97]],period:[[period,.98]],amounts,
  ...(['retry','next'].includes(intent)?{resume:[[intent,.98]],navigation:[[intent,.98]]}:{})
})
const initial=interpret(s('photo','list','none','recent'))
const scope=interpret(s('scope','none','camera'),initial.media)
const args=scope.args
const day=new Date().toISOString().slice(0,10)
const proof={op:'photo_inventory',path:'DCIM/Camera',query:'list',order:'recent',offset:0,
  zone:'UTC',day,count:2,bytes:120,snapshot:'a'.repeat(64),
  items:[{name:'private-test.jpg',bytes:70,date:day,modified:Date.parse(day)+200},
         {name:'other.jpg',bytes:50,date:day,modified:Date.parse(day)}]}
const user={role:'user',content:'Synthetic request'}
const schema=Object.fromEntries(['op','path','order','limit','offset','query','review','command','i'].map(k=>[k,{type:'string'}]))
const wb={type:'function',function:{name:'workbench',parameters:{type:'object',properties:schema}}}
const payload={model:'qwen4-35b-a3b-32k',tools:[wb],messages:[user]}
const call={toolName:'workbench',toolCallId:'receipt1',input:{...args}}
const result={role:'toolResult',...call,isError:false,content:[{type:'text',text:JSON.stringify(proof)}]}
const entry=message=>({message})
function harness(pick=1) {
  const branch=[entry(user)],dialogs=[]
  const api={appendEntry:(customType,data)=>branch.push({customType,data:structuredClone(data)})}
  const ctx={sessionManager:{getBranch:()=>branch},signal:new AbortController().signal,hasUI:true,
    ui:{select:async (title,labels,opts)=>{
      dialogs.push(title)
      assert.equal(opts.initialIndex,0)
      assert.equal(labels[0],'Cancel')
      assert.equal(opts.timeout,undefined)
      return labels[pick]
    }}}
  const daily=createDaily(api,()=>assert.fail(),()=>assert.fail())
  return {branch,dialogs,ctx,api,daily,
    start:async(plan=scope,body=payload)=>{daily.begin('fixture',ctx,plan);await daily.prepare(body);return daily.request(body,'help',()=>({fallback:true}))},
    answer:()=>daily.finish().content[0].text}
}

test('follow-up retains the task, withholds authority and scopes one page',()=>{
  assert.equal(initial.kind,'where')
  assert(initial.answer.includes('3 calendar days'))
  assert(!initial.args)
  assert.deepEqual(args,{op:'photo_inventory',path:'DCIM/Camera',query:'list',order:'recent',limit:'10',offset:'0',review:'start'})
  assert.equal(interpret(s('scope','none','camera')).kind,'orphan')
  const r=interpret(s('photo','stats','none','days',[4]))
  const x=interpret(s('scope','none','documents'),r.media)
  assert.deepEqual([x.args.order,x.args.path,x.args.query],['days-4','Documents','stats'])
  assert.equal(interpret(s('photo','list','none','today'),r.media).kind,'where')
  assert.equal(interpret(s('cancel'),r.media).media,undefined)
  assert.equal(interpret(s('other'),r.media),undefined)
  for (const k of ['help','attribution','question','visual','cancel'])assert(!interpret(s(k),r.media).args)
})
test('unsupported times, quantities and locations clarify before presenting a tool',()=>{
  for(const v of [s('photo','list','camera','unclear'),s('photo','list','camera','days',[]),s('photo','stats','camera','days',[0]),
    s('photo','stats','camera','days',[32]),s('photo','stats','camera','top',[101]),s('photo','stats','camera','today',[5]),
    s('photo','stats','camera','top',[3,5]),s('photo','stats','unknown','today')]){
    assert(!interpret(v).args)
  }
  const when=interpret(s('photo','list','camera','unclear')).media
  assert.equal(interpret(s('scope','none','none','yesterday'),when).args.order,'yesterday')
  assert.equal(interpret(s('photo','stats','camera','top',[5])).args.order,'top-5')
  assert.notEqual(periodName('calendar'),periodName('days-7'))
  assert(!requestFor({folder:'/sdcard',mode:'list',period:'all'}))
  assert(!requestFor({folder:'camera',mode:'list',period:'all',offset:10}))
})
test('avoid new model process for supported battery levels',()=>{
  let count=0
  inspect('How full is my battery?',{},()=>{count++})
  assert.equal(count,0)
})
test('the UI has a visible exact scope. Only matching single use can finish',async()=>{
  const h=harness()
  const req=await h.start()
  assert.equal(h.dialogs.length,1)
  assert(h.dialogs[0].includes('DCIM/Camera')&&h.dialogs[0].includes('3 calendar days'))
  assert.equal(req.tool_choice,'required')
  assert.equal(req.tools.length,1)
  assert.equal(req.tools[0].function.parameters.additionalProperties,false)
  assert(!h.daily.consume(call.toolCallId,args))
  assert.deepEqual((await h.daily.call(call,h.ctx)).input,args)
  assert((await h.daily.call(call,h.ctx)).block)
  assert(!h.daily.consume('wrong',args))
  assert(!h.daily.consume(call.toolCallId,{...args,query:'stats'}))
  assert(h.daily.consume(call.toolCallId,args))
  assert(!h.daily.consume(call.toolCallId,args))
  const view=h.daily.result(result)
  assert.deepEqual(view.details.photoInventory,proof)
  assert.equal(view.content[0].text,'2 photos · 120 bytes · metadata only')
  const ack=await h.daily.request(payload)
  assert(!ack.tools && !JSON.stringify(ack).includes('private-test'))
  assert(h.answer().includes('private-test.jpg') && h.answer().includes('120 bytes'))
  assert.deepEqual(h.branch.at(-1).data.done,['photos'])
})
test('no action on decline, missing UI, late, expired or abandoned choice',async()=>{
  for(const pick of [0,2]) {
    const h=harness(pick)
    const req=await h.start()
    assert(!req.tools)
    assert((await h.daily.call(call,h.ctx)).block)
    assert(!h.daily.consume(call.toolCallId,args))
    assert(h.answer().includes('declined'))
    const p=mediaState(h.ctx)
    for (const k of ['retry','next','recap','scope']) assert(!interpret(s(k,'none','camera'),p).args)
  }
  const h=harness()
  h.ctx.hasUI=false
  assert(!(await h.start()).tools)
  h.ctx.hasUI=true
  h.ctx.ui.select=async(_,labels)=>{await new Promise(r=>setTimeout(r,12));return labels[1]}
  assert(!await approvePhotos(h.ctx,args,h.ctx.signal,2))
  const pending=h.start()
  await new Promise(r=>setTimeout(r,4))
  h.daily.reset()
  assert(!(await pending).tools)
  assert(!h.daily.consume(call.toolCallId,args))
})
test('incorrect proposal, missing authority or missing receipt never becomes an answer',async()=>{
  for (const bad of [{toolName:'bash'},{input:{...args,offset:'10'}},{input:{...args,path:'Documents'}},{input:{...args,extra:'x'}},{toolCallId:''}]) {
    const h=harness()
    await h.start()
    assert((await h.daily.call({...call,...bad},h.ctx)).block)
    assert(!h.daily.consume(call.toolCallId,args))
    const ack=await h.daily.request(payload)
    assert(!ack.tools)
    assert(!h.answer().includes('120 bytes'))
  }
  for(const bad of [{toolCallId:'wrong'},{input:{...args,query:'stats'}},{isError:true},{toolName:'bash'},{}]) {
    const h=harness()
    await h.start()
    await h.daily.call(call,h.ctx)
    if(Object.keys(bad).length)h.daily.consume(call.toolCallId,args)
    h.daily.result({...result,...bad})
    assert(!(await h.daily.request(payload)).tools)
    assert(!h.answer().includes('120 bytes'))
  }
})
test('a failed operation stops with no workspace guess. A retry requires new approval',async()=>{
  const h=harness()
  await h.start()
  await h.daily.call(call,h.ctx)
  h.daily.consume(call.toolCallId,args)
  h.daily.result({...result,isError:true,content:'missing'})
  assert(h.answer().includes('missing')&&h.answer().includes('retry'))
  assert(!(await h.daily.request(payload)).tools)
  const retry=interpret(s('retry'),mediaState(h.ctx))
  assert.equal(retry.args.path,'DCIM/Camera')
  assert.equal((await h.start(retry)).tool_choice,'required')
  assert.equal(h.dialogs.length,2)
})
test('recap after resume verifies original receipt and drops stale scope',()=>{
  const h=harness()
  const checked=completedMedia(scope.media,proof,'receipt1')
  h.branch.push(entry(result))
  h.api.appendEntry('mobile-task-v1',{state:'complete',done:['photos'],ids:['receipt1'],media:checked,inFlight:false})
  h.branch.push(entry({role:'assistant',content:'invented 999 bytes'}),entry(user))
  const p=mediaState(h.ctx)
  const recap=interpret(s('recap'),p)
  assert(!recap.args&&recap.answer.includes('120 bytes')&&!recap.answer.includes('999'))
  assert.equal(interpret(s('next'),p).args,undefined)
  h.branch.push(entry(user))
  assert(!mediaState(h.ctx))
  h.branch.shift();h.branch.shift();h.branch.pop()
  assert.equal(mediaState(h.ctx).phase,'paused')
  assert(!interpret(s('recap'),mediaState(h.ctx)).answer.includes('120 bytes'))
})
test('continuation requires a matching snapshot and page',()=>{
  const d={...proof,count:18,bytes:5000,items:Array.from({length:10},(_,i)=>({name:i+'.jpg',modified:Date.parse(day)-i+50,date:day,bytes:1}))}
  const p={mode:'list',period:'recent',folder:'camera',phase:'complete',proof:d,id:'receipt1',at:Date.now()}
  const next=interpret(s('next'),p)
  assert.equal(next.args.review,d.snapshot)
  assert.equal(next.args.offset,'10')
  assert(!verifyPhotos(next.args,JSON.stringify(d)))
  assert(!verifyPhotos(next.args,JSON.stringify({...d,offset:10,snapshot:'c'.repeat(64),items:d.items.slice(0,8)})))
  assert(verifyPhotos(next.args,JSON.stringify({...d,offset:10,items:d.items.slice(0,8)})))
})
test('cross-scope, incomplete, out-of-order or unsafe evidence is rejected',()=>{
  assert(verifyPhotos(args,JSON.stringify(proof)))
  const [a,b]=proof.items
  const wrong=[{op:'find'},{query:'stats'},{order:'all'},{path:'Download'},{offset:1},{items:[b,a]},
    {items:[a]},{items:[a,a]},{items:[a,{...b,name:'bad\nfile.jpg'}]},{items:[a,{...b,date:'2020-01-01'}]},
    {items:[a,{...b,modified:b.modified-86400000*4,date:new Date(b.modified-86400000*4).toISOString().slice(0,10)}]},
    {items:[a,{...b,raw:'injected'}]},{count:-1},{count:1},{count:0},{bytes:121},{bytes:null},{bytes:119},
    {zone:'undefined'},{day:'1990-01-01'},{snapshot:'wrong'},{extra:'j'}]
  for (const patch of wrong) assert(!verifyPhotos(args,JSON.stringify({...proof,...patch})),JSON.stringify(patch))
  assert(!verifyPhotos(args,'broken'))
  assert.equal(answerFor(proof).includes('modification'),true)
  console.log('malformed or mismatched receipt cases',wrong.length+1)
})
test('Workbench cannot use the internal operation without one-shot authority',async()=>{
  let tool
  workbench({on:()=>{},registerTool:value=>{tool=value}},undefined,()=>false)
  assert.equal((await tool.execute('unknown',args)).isError,true)
})
test('redact filenames and untrusted metadata after a provider change',()=>{
  const ctx={model:{provider:'other',id:'remote'}}
  const handlers={}
  const api={on:(k,v)=>{handlers[k]=v}}
  phoneOutput(api)
  const compact={...result,details:{photoInventory:proof},content:'2 photos · 120 bytes · metadata only'}
  const messages=[entry(user).message,result,compact,{role:'assistant',content:answerFor(proof)},user]
  const filtered=handlers.context({messages},ctx)
  assert(filtered.messages)
  assert(!JSON.stringify(filtered.messages).includes('private-test.jpg'))
})

test('a role disagreement asks for the location again and retains the rest',()=>{
  const row={...s('scope','none','documents'),mentions:['documents','camera'],role:[['second',.98]]}
  const pending=interpret(row,initial.media)
  assert.equal(pending.kind,'where')
  assert(!pending.args)
  assert.equal(pending.media.period,'recent')
  row.role=[['first',.98]]
  assert.equal(interpret(row,pending.media).args.path,'Documents')
  row.role=[['neither',.99]]
  assert(!interpret(row,pending.media).args)
  row.role=[['first',.98]]
  row.mentions.push('download')
  assert(!interpret(row,pending.media).args)
})
test('uncertain output gets its own question without dropping the date or folder',()=>{
  const row=s('photo','list','camera','top',[6])
  row.mode=[['list',.55],['stats',.45]]
  const dialog=interpret(row)
  assert.equal(dialog.kind,'what')
  assert(!dialog.args)
  const h=harness()
  h.api.appendEntry('mobile-task-v1',{inFlight:false,media:dialog.media})
  const after=interpret(s('scope','stats'),mediaState(h.ctx))
  assert.equal(after.args.path,'DCIM/Camera')
  assert.equal(after.args.order,'top-6')
  assert.equal(after.args.query,'stats')
})
test('a fresh request can replace an old task without inheriting location',()=>{
  const old={phase:'complete',folder:'download',mode:'list',period:'yesterday'}
  const fresh=interpret(s('photo','stats','none','today'),old)
  assert.equal(fresh.kind,'where')
  assert.equal(fresh.media.folder,null)
  assert.equal(fresh.media.period,'today')
  assert.equal(interpret(s('scope','none','documents'),fresh.media).args.path,'Documents')
  assert.equal(interpret(s('photo','list','camera','one')).args.order,'top-1')
  assert.equal(interpret(s('photo','list','camera','seven')).args.order,'days-7')
})
test('a stale or unfinished record never restores consent',()=>{
  for(const patch of [{at:0},{at:Date.now()+100000},{version:9},{phase:'vague'},{period:'unknown'},{folder:'../'}]){
    const h=harness()
    h.api.appendEntry('mobile-task-v1',{inFlight:false,media:{...initial.media,...patch}})
    assert(!mediaState(h.ctx))
  }
  const h=harness()
  h.api.appendEntry('mobile-task-v1',{inFlight:true,media:scope.media})
  const state=mediaState(h.ctx)
  assert.equal(state.phase,'paused')
  for (const k of ['retry','recap','next','scope'])assert(!interpret(s(k,'none','camera'),state).args)
})
test('new model rejects a cancelled context before presenting confirmation',async()=>{
  const h=harness()
  const controller=new AbortController()
  h.ctx.signal=controller.signal
  controller.abort()
  assert(!(await h.start()).tools)
  assert.equal(h.dialogs.length,0)
  assert(!h.daily.consume('receipt1',args))
})
test('large totals preserve the exact byte count and show usable units',()=>{
  const a=answerFor({...proof,items:[],bytes:33554432,query:'stats'})
  assert(a.includes('33554432 bytes (32.0 MiB)'))
  assert(!a.includes('.jpg'))
})

test('whole-request reviewer can veto a confident folder, never grant a read',()=>{
  const follow={...s('scope','none','camera'),mentions:['camera'],role:[['only',.96]]}
  const check=(kind,score=.96)=>({...follow,applicability:[[kind,score]]})
  for(const kind of ['withdraw','past','order','outside','multiple','uncertain']) {
    const out=interpret(check(kind),initial.media)
    assert(out.answer && !out.args && !out.media,kind)
  }
  assert.equal(interpret(check('withdraw',.56),initial.media).kind,'cancel')
  assert(!interpret(check('supported',.4),initial.media).args)
  assert(!interpret(check('supported')).args)
  assert.deepEqual(interpret(check('supported'),initial.media).args,args)
  assert(!interpret({...s('cancel'),applicability:[['supported',1]]},initial.media).args)
  const unsupported=interpret({...s('photo','stats','camera','days',[3]),applicability:[['time',.96]]})
  assert.equal(unsupported.kind,'when')
  assert.equal(unsupported.media.period,null)
  assert.equal(unsupported.media.folder,'camera')
  assert.equal(interpret({...s('scope','none','none','today'),applicability:[['supported',1]]},unsupported.media).args.order,'today')
})

test('a second view of the scope can veto a read and cannot override a withdrawal',()=>{
  const input={...s('photo','stats','camera','today'),applicability:[['supported',.80]],scopeWords:[['supported',.70]]}
  assert.equal(interpret(input).args.order,'today')
  for(const scopeWords of [[],[['supported',.69]],[['supported',NaN]],[['supported',2]],[['device',.97]]]) {
    assert(!interpret({...input,scopeWords}).args)
  }
  for(const applicability of [undefined,[],[['supported',NaN]],[['files',.9]],[['device',.98]]]) {
    assert(!interpret({...input,applicability}).args)
  }
  assert.equal(interpret({...input,control:[['withdraw',.85]]}).kind,'cancel')
  assert.equal(interpret({...input,applicability:[['withdraw',.8]]}).kind,'cancel')
  assert(!interpret({...input,applicability:[['supported',.58]],scopeWords:[['supported',.99]]}).args)
  assert.equal(interpret({...input,applicability:[['visual',.99]]}).kind,'visual')
  assert.equal(interpret({...input,applicability:[['explain',.99]]}).kind,'question')
})

test('mentioned and withdrawn checks cannot produce photo offers',()=>{
  for(const v of [s('photo','stats','camera','recent'),s('scope','none','camera')]) {
    assert(interpret(v,initial.media).args)
    for(const [act,kind] of [['mention','clarify'],['cancel','cancel']]) {
      const d=interpret({...v,resume:[[act,.9]]},initial.media)
      assert.equal(d.kind,kind)
      assert(!d.args && !d.media)
    }
  }
})

test('withdrawal also blocks a changed period or folder from borrowing an old search',()=>{
  const contexts=[initial.media,{...scope.media,phase:'failed'},{...scope.media,phase:'complete',proof}]
  for(const p of contexts) {
    for(const change of [s('scope','none','download'),s('scope','none','none','top',[10]),
                         s('scope','none','none','today'),s('ambiguous')]) {
      for(const veto of [{navigation:[['cancel',.95]]},{resume:[['cancel',.91]]}]) {
        const d=interpret({...change,...veto},p)
        assert.equal(d.kind,'cancel')
        assert(!d.args && !d.media)
      }
    }
  }
})

test('a continuation needs agreement on the read and cannot undo a refusal',()=>{
  const d={...proof,items:Array(10),count:15}
  const p={...scope.media,phase:'complete',id:'id1',proof:d,at:Date.now()-60000}
  for(const kind of ['retry','next']) {
    const v=s(kind)
    const yes=interpret(v,p)
    assert.equal(yes.args.offset,kind==='next'?'10':'0')
    for(const resume of [undefined,[],[['other',.99]],[[kind,.79]],[[kind,NaN]],[[kind,2]],
      [[kind==='next'?'retry':'next',1]]]) {
      const held=interpret({...v,resume},p)
      assert.equal(held.kind,'clarify')
      assert(!held.args)
      assert.equal(held.media.at,p.at)
      assert.equal(held.media.id,p.id)
    }
    const stop=interpret({...v,resume:[['cancel',.99]]},p)
    assert(!stop.args && !stop.media)
    assert.equal(stop.kind,'cancel')
    assert(interpret({...v,navigation:[[kind,.8]]},p).args)
    assert(interpret({...v,resume:[[kind,.8]]},p).args)
    assert(!interpret({...v,resume:[[kind,.88]],navigation:[[kind,.88]]},p).args)
    for(const navigation of [undefined,[],[['other',.98]],[['cancel',.4]],[[kind,.79]],[[kind,NaN]],[[kind,2]],
                            [[kind==='next'?'retry':'next',1]]]) {
      const blocked=interpret({...v,navigation},p)
      assert(!blocked.args)
      assert.equal(blocked.kind,'clarify')
    }
    const withdrawal=interpret({...v,navigation:[['cancel',.6]]},p)
    assert.equal(withdrawal.kind,'cancel')
    assert(!withdrawal.media && !withdrawal.args)
  }
  for(const kind of ['next','retry','ambiguous']) {
    const out=interpret(s(kind),{...p,phase:'declined'})
    assert.equal(out.kind,'declined')
    assert(!out.args && !out.media)
  }
})

test('an uncertain answer mentioning a folder cannot trigger a workspace guess',()=>{
  const v={...s('other'),mentions:['camera'],applicability:[['supported',.91]]}
  const reply=interpret(v,initial.media)
  assert.equal(reply.kind,'where')
  assert.equal(reply.media.period,'recent')
  assert.equal(reply.media.mode,'list')
  assert(!reply.args)
  assert.equal(interpret({...v,applicability:[['withdraw',.9]]},initial.media).kind,'cancel')
  const uncertain=interpret({...v,applicability:[['withdraw',.41]]},initial.media)
  assert(!uncertain.args)
  assert.equal(uncertain.kind,'where')
  assert.equal(uncertain.media.folder,null)
  assert.deepEqual(interpret(s('scope','none','camera'),uncertain.media).args,args)
  assert.equal(interpret({...v,mentions:[]},initial.media),undefined)
  assert.equal(interpret(v),undefined)
})

test('a reference can retain the pending range without changing a fresh all-dates request',()=>{
  const input={...s('scope','none','camera','all'),referencePeriod:[['none',.99]]}
  assert.equal(interpret(input,initial.media).args.order,'recent')
  assert.equal(interpret(input).kind,'orphan')
  assert.equal(interpret({...input,...s('photo','stats','camera','all')},initial.media).args.order,'all')
  assert.equal(interpret({...input,referencePeriod:[['yesterday',.89]]},initial.media).args.order,'yesterday')
})

test('reviewer uses the proposer embedding and has no path to overwrite another head',async()=>{
  const {decoder}=await import('../src/conversation-infer.mjs')
  const {readFileSync}=await import('node:fs')
  const pack=JSON.parse(readFileSync(new URL('../src/conversation-weights.json',import.meta.url)))
  const {reviewer,purpose,continuation,navigation,...original}=pack
  assert.deepEqual(Object.keys(reviewer.heads),['applicability'])
  assert.deepEqual(Object.keys(purpose.heads),['control'])
  assert.deepEqual(Object.keys(continuation.heads),['resume'])
  assert.deepEqual(Object.keys(navigation.heads),['navigation'])
  const run=decoder(pack)
  assert.doesNotThrow(()=>decoder(pack,{requireReviews:true}))
  for(const name of ['reviewer','continuation','purpose','navigation']) {
    assert.throws(()=>decoder({...pack,[name]:undefined},{requireReviews:true}))
  }
  assert.throws(()=>decoder({...pack,reviewer:{...reviewer,wordCheck:null}},{requireReviews:true}))
  assert.throws(()=>decoder({...pack,heads:{...pack.heads,referencePeriod:null}},{requireReviews:true}))
  assert.equal(run('photo',[]),null)
  const x=new Float32Array(384).fill(1/Math.sqrt(384))
  const {applicability,scopeWords,control,resume,navigation:nav,...proposal}=run('photo',x)
  assert.deepEqual(proposal,decoder(original)('photo',x))
  assert.equal(applicability.length,2)
  assert.equal(scopeWords.length,2)
  assert.equal(proposal.referencePeriod.length,2)
  assert.equal(control.length,2)
  assert.deepEqual(resume,decoder({...original,continuation})('photo',x).resume)
  assert.deepEqual(nav,decoder({...original,navigation})('photo',x).navigation)
  assert.deepEqual(control,decoder({...original,purpose})('photo',x).control)
  assert.deepEqual(applicability,decoder({...original,reviewer})('photo',x).applicability)
  const wrong={...reviewer,heads:{...reviewer.heads,folder:reviewer.heads.applicability}}
  assert.throws(()=>decoder({...pack,reviewer:wrong}))
  assert.throws(()=>decoder({...pack,purpose:reviewer}))
  assert.throws(()=>decoder({...pack,continuation:purpose}))
  assert.throws(()=>decoder({...pack,navigation:continuation}))
  assert.throws(()=>decoder({...pack,heads:{...original.heads,control:purpose.heads.control}}))
  const {wordCheck}=reviewer
  assert.throws(()=>decoder({...pack,wordCheck}))
  assert.throws(()=>decoder({...pack,purpose:{...purpose,wordCheck}}))
  assert.throws(()=>decoder({...pack,heads:{...original.heads,scopeWords:wordCheck}}))
  for(const change of [{weights:'AA=='},{labels:[...wordCheck.labels].reverse()}]) {
    assert.throws(()=>decoder({...pack,reviewer:{...reviewer,wordCheck:{...wordCheck,...change}}}))
  }
})

test('the old largest-file request does not become a newest-first list',async()=>{
  const opts={OMP_MOBILE_DAILY:'1',OMP_MOBILE_FILES:'1',OMP_MOBILE_PROFILE:'phone'}
  const before=Object.fromEntries(Object.keys(opts).map(key=>[key,process.env[key]]))
  Object.assign(process.env,opts)
  try {
    const h=harness(),hooks={}
    let count=0
    h.daily.inspect=()=>{count++;return scope}
    phoneOutput({...h.api,on:(name,fn)=>{hooks[name]=fn}},h.daily)
    const ctx={...h.ctx,model:{id:payload.model,provider:'phone'}}
    hooks.session_start()
    hooks.context({messages:[{role:'user',content:'Show me the largest camera photos'}]},ctx)
    assert.equal(count,0)
    hooks.context({messages:[{role:'user',content:'Where is the Bash approval?'}]},ctx)
    assert.equal(count,0)
    hooks.context({messages:[{role:'user',content:'Which photos are in DCIM today?'}]},ctx)
    assert.equal(count,1)
  } finally {
    for(const [key,value] of Object.entries(before)) {
      if(value===undefined)delete process.env[key]
      else process.env[key]=value
    }
  }
})

test('the image limit blames the connection, not the model', () => {
  assert.match(visualLimit,/model supports images/)
  assert.match(visualLimit,/connection doesn’t accept them yet/)
  // The phone release checks look for these two phrases.
  assert.match(visualLimit,/text-only/)
  assert.match(visualLimit,/No live reading was taken/)
})
test('only an unsettled photo request asks for a second reading',()=>{
  const weak={...s('photo','list','camera','top',[4]),applicability:[['supported',.74]],scopeWords:[['supported',.52]]}
  assert.equal(interpret(weak).unsure,true)
  assert.equal(interpret({...weak,applicability:[['supported',.40]]}).unsure,true)
  assert.equal(interpret({...weak,applicability:[['files',.90]]}).unsure,true)
  // Two numbers in one request: the date was not read, so it may be read again.
  const two={...s('photo','list','none','top',[3,1]),applicability:[['supported',.98]],scopeWords:[['supported',.93]]}
  assert.equal(interpret(two).kind,'when')
  assert.equal(interpret(two).unsure,true)
  // A clear verdict keeps its own answer. None of these is asked again.
  for(const check of ['withdraw','visual','explain','device','past','outside','multiple','order','time'])
    assert.equal(interpret({...two,applicability:[[check,.98]]}).unsure,undefined,check)
  assert.equal(interpret({...weak,resume:[['mention',.95]]}).unsure,undefined)
  assert.equal(interpret({...weak,intent:[['scope',.98]]}).unsure,undefined)
  // The same verdicts, when weak, are not the last word on a photo request.
  for(const check of ['visual','explain','device','past','outside','multiple'])
    assert.equal(interpret({...two,applicability:[[check,.6]]}).unsure,true,check)
  for(const check of ['withdraw','order','time'])
    assert.equal(interpret({...two,applicability:[[check,.6]]}).unsure,undefined,check)
  // Names or a count: asked of Qwen only for a fresh photo request.
  assert.equal(interpret({...two,amounts:[3],mode:[['list',.55],['stats',.45]]}).kind,'what')
  assert.equal(interpret({...two,amounts:[3],mode:[['list',.55],['stats',.45]]}).unsure,true)
  // Nor is a confident request.
  assert.equal(interpret({...weak,applicability:[['supported',.97]],scopeWords:[['supported',.97]]}).unsure,undefined)
})
test('a question about progress after a declined photo check says it was declined',async()=>{
  for(const label of ['progress','continue']) {
    const branch=[],ctx={sessionManager:{getBranch:()=>branch},signal:new AbortController().signal,hasUI:true,
      ui:{select:async(_,rows)=>rows[0]}}
    const daily=createDaily({appendEntry:(customType,data)=>branch.push({customType,data:structuredClone(data)})},
      ()=>({ready:1,source:'abstain'}),async()=>[label])
    branch.push(entry(user))
    daily.begin('fixture',ctx,scope)
    await daily.request(payload,'help',()=>'passthrough')
    assert(daily.finish().content[0].text.includes('declined'))
    for(const again of [1,2]) {
      branch.push(entry(user))
      daily.begin('do you have it yet',ctx,undefined)
      const sent=await daily.request(payload,'help',()=>'passthrough')
      assert.equal(sent.tools,undefined)
      assert(daily.finish().content[0].text.includes('declined'),label+again)
      assert.equal(mediaState(ctx).phase,'declined')
    }
  }
})

test('a weak photo reading with no reply is passed on, and a picture question reaches the picture choice',()=>{
  const row=(intent,p)=>({...s('photo','stats','documents'),intent})
  assert.equal(interpret(row([['photo',.44],['other',.25]])),undefined)
  assert.equal(maybePhoto(row([['photo',.44],['other',.25]])),true)
  assert.equal(maybePhoto(row([['recap',.53],['other',.35]])),true)
  assert.equal(maybePhoto(row([['recap',.91]])),false)
  assert.equal(maybePhoto(row([['other',.96]])),false)
  // With an earlier photo check there is something to repeat.
  assert.equal(maybePhoto(row([['recap',.53]]),{phase:'complete'}),false)
  assert.equal(maybePhoto(undefined),false)
  assert.equal(interpret(row([['photo',.65],['visual',.34]])).kind,'visual')
  assert.equal(interpret(row([['photo',.65],['question',.34]])).unsure,true)
  const seen=[]
  inspect('x',{},()=>row([['photo',.44],['other',.25]]),(...a)=>seen.push(a))
  inspect('x',{},()=>row([['photo',.99]]),(...a)=>seen.push(a))
  assert.deepEqual(seen.map(a=>a[2]),[{photo:false,folder:'documents'},undefined])
  // Only what it was sure of. Other files heard by either review leave the type open.
  assert.deepEqual(photoHint(s('photo','list','camera')),{photo:true,folder:'camera'})
  assert.deepEqual(photoHint(s('photo','list','none')),{photo:true,folder:undefined})
  assert.deepEqual(photoHint({...s('photo','list','camera'),folder:[['camera',.6]],scopeWords:[['files',.5]]}),{photo:false,folder:undefined})
})
