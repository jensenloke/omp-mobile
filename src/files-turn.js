// On in the daily phone profile unless OMP_MOBILE_FILE_KINDS=0. Only likely file questions pay for the
// file planner: an earlier file check on this branch, reviewers who read the
// request as about files, or the daily planner picking its "files" label.
// Everything else goes to the daily router with the dialogue it would have had.
import {classify,plan} from './daily.js'
import {planPrompt} from './daily-plan.js'
import {approvePhotos,declined,hostMs,approvalMs} from './conversation.js'
import {messageText} from './recovery.js'
import {readIntent,verifiedRead} from './verified-read.js'
import {supportedLevel} from './level.js'
import {taskType,prefix,filesPlanPrompt,lookPlannerPrompt,plannerPrompt,picksFiles,askPlanner,fileState,
  stateFor,decide,title,verifyFiles,totals,answerFor,problemFor} from './file-kinds.js'

export const fileKindsOn=env=>env.OMP_MOBILE_PROFILE==='phone' && env.OMP_MOBILE_DAILY==='1' &&
  env.OMP_MOBILE_FILE_KINDS!=='0'
// The client approved the read but the model side never proposed that exact
// call. An adapter without the file-check branch is the likely reason.
export const notStarted='The file check didn’t start, so nothing was read. The phone adapter may not have the file-check update yet (runtime/patch_file_inventory.py). I stopped here.'

// Decided before any model call, from what the session and reviewers already know.
export function filesFirst(text,ctx,base,maybeFiles,maybePhoto) {
  if(text.length>512||supportedLevel(text))return false
  // Keep the exact, faster paths that already exist.
  if(!base && (readIntent(text,true)||text.includes('phone-lab')))return false
  // "orphan" is the photo dialogue hearing a folder with no request to attach it to.
  // "unsure" is a photo request the small model could not settle.
  return Boolean(fileState(ctx)||maybeFiles||base?.kind==='orphan'||base?.unsure||maybePhoto)
}

const denied={block:true,reason:'Only the current confirmed phone lookup is permitted once.'}
const match=(expected,input)=>expected && input &&
  Object.keys(input).length===Object.keys(expected).length && Object.keys(expected).every(k=>expected[k]===input[k])
function ack(payload) {
  const {tools,tool_choice,parallel_tool_calls,max_completion_tokens,...base}=payload
  return {...base,max_tokens:12,messages:[{role:'user',content:'Reply only OK.'}]}
}
async function bounded(promise,ms) {
  let timer
  try {
    return await Promise.race([promise,new Promise(resolve=>{timer=setTimeout(resolve,ms)})])
  } finally {clearTimeout(timer)}
}
const eligible=payload=>payload?.tools?.some(t=>t.function?.name==='workbench') &&
  [undefined,'auto'].includes(payload.tool_choice)

// make builds the daily router around the planner given to it.
export function withFileKinds(api,make,run=classify,{prepareMs=18500,requestMs=24000,lifetime=18000,onPlanned}={}) {
  let turn,permit,picked=false
  const daily=make((text,previous,signal)=>plan(text,previous,signal,async(instruction,query,abort)=>{
    if(instruction!==planPrompt)return run(instruction,query,abort)
    const raw=await run(filesPlanPrompt,query,abort)
    if(!picksFiles(raw))return raw
    // The daily router leaves the turn open. This wrapper takes it from there.
    picked=true
    return '["other"]'
  }))
  const reset=()=>{turn?.controller.abort();turn=permit=undefined;picked=false;daily.reset()}
  const save=state=>state && api.appendEntry(taskType,state)
  const own=()=>turn && !turn.delegated
  function stop(t,message,phase='failed') {
    t.answer=message
    t.halted=true
    permit=undefined
    if(t.q)save(stateFor(t.q,phase))
  }
  function handOver(t,dialogue) {
    t.delegated=true
    daily.begin(t.text,t.ctx,dialogue)
  }
  async function choose(t) {
    // A turn headed for the older file gate never sees the daily planner, so
    // ask for the label alone first.
    if(t.labelOnly && !picksFiles(await run(filesPlanPrompt,
      JSON.stringify({previous:null,request:t.text})+'\nJSON array:',t.signal)))return {kind:'delegate'}
    const previous=fileState(t.ctx)
    let reply
    try { reply=await askPlanner(t.text,previous,run,t.signal,onPlanned ? lookPlannerPrompt : plannerPrompt) } catch {}
    // Only the picture router asks for these two answers.
    if(onPlanned && reply?.word==='look')return {kind:'look',source:reply.source}
    if(onPlanned && reply?.word==='none')return {kind:'delegate',none:true}
    return decide(reply,previous,Boolean(t.base?.args),t.unsure)
  }
  // Wait for the choice, then record it once. No tool or permission here.
  async function route(t,ms) {
    const choice=await bounded(t.choice??=choose(t).catch(()=>({kind:'delegate'})),ms)
    if(t!==turn||t.signal.aborted||t.routed||!choice)return Boolean(t.routed)
    t.routed=true
    // The picture router may take the turn. Nothing here or below then runs.
    if(onPlanned?.(choice,t.base)) {
      t.delegated=t.labelOnly=true
      return true
    }
    // A turn the daily planner already opened stays open unless it is ours.
    if((t.passed||t.labelOnly) && ['delegate','photos'].includes(choice.kind))t.delegated=true
    else if(choice.kind==='delegate')handOver(t,t.base)
    else if(choice.kind==='photos')handOver(t,choice.dialogue)
    else {
      t.delegated=false
      save(choice.state)
      if(choice.kind==='say')t.answer=choice.answer
      else {t.args=choice.args;t.q=choice.q}
    }
    return true
  }
  const wantsTurn=t=>picked && !t.routed && !t.signal.aborted
  // The daily router, with the takeover for its "files" label.
  function daySide(t,payload,help,fallback,deadline,until) {
    return daily.request(payload,help,async()=>{
      if(!t||t!==turn||!eligible(payload)||!wantsTurn(t))return fallback()
      t.passed=t.started=true
      const routed=await route(t,Math.max(0,deadline-Date.now()))
      if(t!==turn||t.signal.aborted)return ack(payload)
      if(!routed) {
        t.delegated=false
        t.controller.abort()
        stop(t,'Planning took too long. Nothing was opened and no lookup ran.')
      }
      return t.delegated ? fallback() : serve(t,payload,until)
    },until)
  }
  async function serve(t,payload,until) {
    if(t.current && !t.halted)stop(t,t.current.id ? 'No matching tool result arrived. No further read ran.' : notStarted)
    if(t.answer||t.halted||!t.args)return ack(payload)
    const args=t.args
    const spec=payload.tools?.find(x=>x.type==='function' && x.function?.name==='workbench')?.function.parameters
    if(!spec || !Object.keys(args).every(k=>{
      const f=spec.properties?.[k]
      return f?.type==='string' && Object.keys(f).every(n=>['type','description'].includes(n))
    }) || spec.required?.some(k=>k!=='i' && !Object.hasOwn(args,k))) {
      stop(t,'This tool is unavailable with the current permissions. No new action ran.')
      return ack(payload)
    }
    if(t.reviewing)return ack(payload)
    t.reviewing=true
    const approved=await approvePhotos(t.ctx,args,t.signal,Math.max(0,Math.min(lifetime,until-Date.now())),title(args,t.q),'Read file metadata once')
    if(t!==turn||t.signal.aborted||t.halted)return ack(payload)
    if(!approved) {
      stop(t,declined.replace('Photo','File'),'declined')
      return ack(payload)
    }
    t.approved=Object.freeze({...args})
    t.current={args}
    return verifiedRead(args,true).request(payload)||ack(payload)
  }
  return {
    reset,
    inspect(text,ctx) {
      const base=daily.inspect(text,ctx)
      const photo=daily.maybePhoto(text)
      return filesFirst(text,ctx,base,daily.maybeFiles(text),photo) ?
        {kind:'file-kinds',base,unsure:photo||base?.unsure} : base
    },
    begin(text,ctx,dialogue) {
      reset()
      const first=dialogue?.kind==='file-kinds'
      if(!text?.trim()||text.length>2048)return daily.begin(text,ctx,first?dialogue.base:dialogue)
      const controller=new AbortController()
      const signal=ctx.signal ? AbortSignal.any([ctx.signal,controller.signal]) : controller.signal
      turn={text,ctx,base:first?dialogue.base:dialogue,unsure:first ? dialogue.unsure : undefined,delegated:!first,controller,signal}
      if(!first)daily.begin(text,ctx,dialogue)
    },
    // Anything that is not ours leaves the older file gate exactly as it was.
    beginFileTurn(text,ctx) {
      reset()
      if(text.length>512||text.includes('phone-lab'))return
      const controller=new AbortController()
      const signal=ctx.signal ? AbortSignal.any([ctx.signal,controller.signal]) : controller.signal
      turn={text,ctx,controller,signal,labelOnly:true}
    },
    maybeFiles:text=>daily.maybeFiles(text),
    maybePhoto:text=>daily.maybePhoto(text),
    get fileChat(){return own() ? false : daily.fileChat},
    photoAnswer:text=>Boolean(daily.photoAnswer(text)||text?.includes(prefix)),
    get active(){return own() ? true : daily.active},
    get present(){return own() ? true : daily.present},
    get chat(){return own() ? false : daily.chat},
    async prepare(payload) {
      const t=turn
      if(!t)return daily.prepare(payload)
      if(t.signal.aborted||!eligible(payload)||(!t.delegated && t.started))return
      const deadline=Date.now()+prepareMs
      const left=()=>Math.max(0,deadline-Date.now())
      if(!t.delegated && !await route(t,left()))return
      if(!t.delegated||t.labelOnly)return
      await bounded(daily.prepare(payload),left())
      // Start the second choice now, so one callback does not wait for both.
      if(wantsTurn(t)) {
        t.choice??=choose(t).catch(()=>({kind:'delegate'}))
        await bounded(t.choice,left())
      }
    },
    async request(payload,help,fallback,until=Date.now()+hostMs) {
      const t=turn
      // Leave time for the approval that may follow in this same callback.
      const deadline=Math.min(Date.now()+requestMs,until-approvalMs)
      if(t?.labelOnly && t.delegated){turn=undefined;return fallback()}
      if(!t||t.delegated)return daySide(t,payload,help,fallback,deadline,until)
      if(!t.started) {
        if(!eligible(payload)){reset();return fallback()}
        t.started=true
        const routed=await route(t,Math.max(0,deadline-Date.now()))
        if(t!==turn||t.signal.aborted)return ack(payload)
        if(!routed){t.controller.abort();stop(t,'Planning took too long. Nothing was opened and no lookup ran.')}
        else if(t.delegated) {
          if(!t.labelOnly)return daySide(t,payload,help,fallback,deadline,until)
          turn=undefined
          return fallback()
        }
      }
      return serve(t,payload,until)
    },
    async call(event,ctx) {
      const t=turn
      if(!t||t.delegated)return daily.call(event,ctx)
      const c=t.current
      const {i,...input}=event.input||{}
      if(!c||c.id||t.halted||t.signal.aborted||ctx?.signal?.aborted||!match(t.approved,c.args)||
          (i!==undefined && typeof i!=='string')||typeof event.toolCallId!=='string'||!event.toolCallId||
          event.toolName!=='workbench'||!match(c.args,input))return denied
      c.id=event.toolCallId
      permit={id:c.id,args:c.args,signal:ctx?.signal}
      t.approved=undefined
      return {input:{...c.args}}
    },
    consume(id,args) {
      if(!turn||turn.delegated)return daily.consume(id,args)
      const c=turn.current
      if(!permit||!c||turn.signal.aborted||permit.signal?.aborted||turn.halted||
          permit.id!==id||!match(permit.args,args))return false
      c.consumed=true
      permit=undefined
      return true
    },
    result(event) {
      const t=turn
      if(!t||t.delegated)return daily.result(event)
      const c=t.current
      if(!c?.id||t.halted||event.toolCallId!==c.id)return
      permit=undefined
      const {i,...input}=event.input||{}
      const block=event.content
      const single=typeof block==='string'||(Array.isArray(block) && block.length===1 &&
        block[0]?.type==='text' && typeof block[0].text==='string')
      const valid=single && c.consumed && !t.signal.aborted && (i===undefined||typeof i==='string') &&
        event.toolName==='workbench' && match(c.args,input)
      const text=valid ? messageText(event) : ''
      const at=Date.now()
      const data=valid && event.isError===false && verifyFiles(c.args,text,at)
      t.current=undefined
      if(!data) {
        const reason=valid && event.isError===true ? text : ''
        stop(t,problemFor(reason,c.args.path),['changed','oversize'].includes(reason)?'pending':'failed')
        // Never leave unverified names in the result.
        return {content:[{type:'text',text:'File check not verified.'}],details:{}}
      }
      save(stateFor(t.q,'complete',{at,id:c.id,offset:data.offset,token:data.offset?data.snapshot:'start'}))
      t.answer=answerFor(data,t.q)
      t.args=undefined
      return {content:[{type:'text',text:totals(data)+' · metadata only'}],details:{fileInventory:data}}
    },
    finish() {
      const t=turn
      if(!t||t.delegated)return daily.finish()
      if(!t.answer) {
        t.controller.abort()
        stop(t,t.current && !t.current.id ? notStarted : 'The request ended without a verified result.')
      }
      return {content:[{type:'text',text:t.answer}]}
    }
  }
}
