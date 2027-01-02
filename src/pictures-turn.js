// Takes over a turn only when Qwen has chosen to look at a picture. Everything
// else goes to the router underneath, unchanged. Removing this file and its one
// use in index.js removes the feature.
import {classify} from './daily.js'
import {oneWord} from './daily-plan.js'
import {approvePhotos,visualLimit,explain,hostMs,approvalMs} from './conversation.js'
import {messageText} from './recovery.js'
import {verifiedRead} from './verified-read.js'
import {prefix,redacted,picturePrompt,choices,nameIn,which,problem,found,title,answer,service} from './pictures.js'

const denied={block:true,reason:'Only the approved picture can be looked at once.'}
const slow='That took too long, so I stopped. No picture was opened.'
const able='I can look at one picture after you approve it: ask what the newest photo or screenshot shows, or name a picture file. Qwen 4B does the looking and can be wrong. No picture was opened.'
const match=(a,b)=>a && b && Object.keys(b).length===Object.keys(a).length && Object.keys(a).every(k=>a[k]===b[k])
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
const users=ctx=>(ctx?.sessionManager?.getBranch?.()||[]).filter(e=>e.message?.role==='user').length

// make builds the router underneath around a wrapper for its planner.
export function withPictures(make,run=classify,
    {call:send=service,prepareMs=18500,requestMs=24000,lifetime=18000}={}) {
  let turn,permit,picked=false,waiting,inspected
  // What the file planner answered. A look is taken here with no second choice.
  function planned(choice,base) {
    const t=turn
    if(!t)return false
    t.fileAsked=true
    if(t.why==='name')return false
    if(choice.kind==='look')Object.assign(t,{why:'look',choice:Promise.resolve(choice.source)})
    // "Not a file check" must not fall through to a photo count without asking
    // whether the person meant to look.
    // The same reply already answered that for a request nobody could settle.
    else if(choice.none && !base?.unsure && (base?.kind==='clarify'||base?.args))Object.assign(t,{why:'second',base})
    else return false
    t.delegated=false
    return true
  }
  const inner=make(planner=>async(...args)=>{
    const ids=await planner(...args)
    if(!Array.isArray(ids)||ids.length!==1||ids[0]!=='visual')return ids
    picked=true
    return ['other']
  },planned)
  const reset=()=>{turn?.controller.abort();turn=permit=undefined;picked=false;inner.reset()}
  const own=()=>turn && !turn.delegated
  const pending=ctx=>waiting && waiting.branch===ctx?.sessionManager?.getBranch?.() && users(ctx)<=waiting.users+1
  const start=(text,ctx,more)=>{
    const controller=new AbortController()
    const signal=ctx.signal ? AbortSignal.any([ctx.signal,controller.signal]) : controller.signal
    return {text,ctx,controller,signal,...more}
  }
  const stop=(t,message)=>{t.answer=message;t.halted=true;permit=undefined}
  function handOver(t) {
    t.delegated=true
    inner.begin(t.text,t.ctx,t.base)
  }
  async function choose(t) {
    const before=t.why==='pending' ? 'Previous: which picture\n' : ''
    let word
    try {
      word=oneWord(await run(picturePrompt,before+'Request: '+JSON.stringify(t.text)+' =>',t.signal))
    } catch {}
    // Never undefined: that means time ran out.
    return choices.includes(word) ? word : 'invalid'
  }
  function askWhich(t) {
    t.answer=which
    waiting={question:t.text,branch:t.ctx.sessionManager?.getBranch?.(),users:users(t.ctx)}
  }
  // Decide once. No tool, file read or permission happens here.
  async function route(t,ms) {
    const word=await bounded(t.choice??=choose(t),ms)
    if(t!==turn||t.signal.aborted||t.routed||word===undefined)return Boolean(t.routed)
    if(word==='invalid' && t.why==='visual') {
      t.routed=true;t.delegated=false
      t.answer=able
      return true
    }
    t.routed=true
    const named=nameIn(t.text)
    if(word==='invalid'||word==='none') {
      // The reviewers or planner read this as a picture question, so say what works.
      if(t.why==='visual'){t.delegated=false;t.answer=able}
      else if(t.why==='name') {
        // Give the file check underneath the turn it would have had.
        t.delegated=true
        inner.beginFileTurn?.(t.text,t.ctx)
      }
      else handOver(t)
      return true
    }
    t.delegated=false
    if(named && (word==='file'||word==='unclear'))t.want={source:'file',...named}
    else if(word==='camera'||word==='screenshot')t.want={source:word}
    else askWhich(t)
    if(t.want) {
      t.question=t.why==='pending' && t.asked ? t.asked+'\n'+t.text : t.text
    }
    return true
  }
  async function serve(t,payload,until) {
    if(t.current && !t.halted)stop(t,'No matching tool result arrived. I did not retry.')
    if(t.answer||t.halted||!t.want||t.reviewing)return ack(payload)
    t.reviewing=true
    const spec=payload.tools?.find(x=>x.type==='function' && x.function?.name==='workbench')?.function.parameters
    if(!['op','review'].every(k=>spec?.properties?.[k]?.type==='string') ||
        spec.required?.some(k=>!['op','review','i'].includes(k))) {
      stop(t,'This tool is unavailable with the current permissions. No picture was opened.')
      return ack(payload)
    }
    const file=await send({action:'find',question:t.question.slice(0,2000),...t.want},t.signal)
    if(t!==turn||t.signal.aborted||t.halted)return ack(payload)
    if(!found(file)) {
      stop(t,problem(file))
      return ack(payload)
    }
    const args=Object.freeze({op:'picture_look',review:file.token})
    if(until-Date.now()<approvalMs/2) {
      stop(t,slow)
      return ack(payload)
    }
    const approved=await approvePhotos(t.ctx,args,t.signal,Math.min(lifetime,until-Date.now()),title(file),'Look once')
    if(t!==turn||t.signal.aborted||t.halted)return ack(payload)
    if(!approved) {
      stop(t,'Not approved. The picture was not opened.')
      return ack(payload)
    }
    t.file=file
    t.current={args}
    return verifiedRead(args,true).request(payload)||ack(payload)
  }
  return {
    pictures:true,
    redaction:text=>text.includes(prefix) ? redacted : undefined,
    reset,
    inspect(text,ctx) {
      let base=inner.inspect(text,ctx)
      inspected=undefined
      const inside=base?.kind==='file-kinds' ? base.base : base
      if(pending(ctx))return {kind:'pictures',why:'pending',base}
      if(inside?.kind==='visual' && !inside.unsure)return {kind:'pictures',why:'visual'}
      // Capability questions get the true answer, not the text-only one.
      if(inside?.answer===explain||inside?.answer===visualLimit) {
        const told={...inside,answer:able}
        return inside===base ? told : {...base,base:told}
      }
      return base
    },
    begin(text,ctx,dialogue) {
      reset()
      const asked=waiting?.question
      waiting=undefined
      const mine=dialogue?.kind==='pictures'
      if(mine && text?.trim() && text.length<=2048)
        turn=start(text,ctx,{why:dialogue.why,base:dialogue.base,asked,delegated:false})
      else {
        turn=start(text||'',ctx,{delegated:true})
        inner.begin(text,ctx,mine?dialogue.base:dialogue)
      }
    },
    // A request headed for the older file gate that names a picture file.
    beginFileTurn(text,ctx) {
      reset()
      waiting=undefined
      if(text.length<=512 && nameIn(text))turn=start(text,ctx,{why:'name',delegated:false})
      else {
        turn=start(text,ctx,{delegated:true})
        inner.beginFileTurn?.(text,ctx)
      }
    },
    maybeFiles:text=>Boolean(inner.maybeFiles?.(text)),
    maybePhoto:text=>inner.maybePhoto?.(text),
    get fileChat(){return own() ? false : Boolean(inner.fileChat)},
    photoAnswer:text=>Boolean(inner.photoAnswer(text)||text?.includes(prefix)),
    get active(){return own() ? true : inner.active},
    get present(){return own() ? true : inner.present},
    get chat(){return own() ? false : inner.chat},
    async prepare(payload) {
      const t=turn,deadline=Date.now()+prepareMs
      if(t && !t.delegated) {
        if(eligible(payload) && !t.signal.aborted)await route(t,prepareMs)
        return
      }
      await inner.prepare(payload)
      if(t && t===turn && eligible(payload) && (!t.delegated || picked && !t.fileAsked)) {
        if(t.delegated)t.why='visual'
        t.choice??=choose(t)
        await bounded(t.choice,Math.max(0,deadline-Date.now()))
      }
    },
    async request(payload,help,fallback,until=Date.now()+hostMs) {
      // Leave time for the approval that may follow in this same callback.
      const t=turn,deadline=Math.min(Date.now()+requestMs,until-approvalMs)
      const left=()=>Math.max(0,deadline-Date.now())
      // A file request with no file check underneath goes to the older gate.
      const toInner=()=>{
        if(t?.why==='name' && t.delegated && !inner.beginFileTurn){turn=undefined;return fallback()}
        return inner.request(payload,help,done,until)
      }
      const done=()=>{
        if(!t||t!==turn||!eligible(payload))return fallback()
        if(!t.delegated)return mine()
        if(!picked)return fallback()
        t.why='visual';t.delegated=false
        // Two choices were already made. Ask, and do not pay for a third.
        if(t.fileAsked){t.routed=true;askWhich(t)}
        return mine()
      }
      async function mine() {
        if(!await route(t,left())) {
          if(t!==turn||t.signal.aborted)return ack(payload)
          t.controller.abort();t.delegated=false
          stop(t,slow)
        }
        if(t.delegated) {
          return toInner()
        }
        return serve(t,payload,until)
      }
      if(t && !t.delegated) {
        if(!t.routed && !eligible(payload)){reset();return fallback()}
        return mine()
      }
      return toInner()
    },
    async call(event,ctx) {
      const t=turn
      if(!t||t.delegated)return inner.call(event,ctx)
      const c=t.current
      const {i,...input}=event.input||{}
      if(!c||c.id||t.halted||t.signal.aborted||ctx?.signal?.aborted||
          (i!==undefined && typeof i!=='string')||typeof event.toolCallId!=='string'||!event.toolCallId||
          event.toolName!=='workbench'||!match(c.args,input))return denied
      c.id=event.toolCallId
      permit={id:c.id,args:c.args,signal:ctx?.signal}
      return {input:{...c.args}}
    },
    // For a picture, the permit is a signal that stops the model on cancel.
    consume(id,args) {
      if(!turn||turn.delegated)return inner.consume(id,args)
      if(!permit||turn.halted||turn.signal.aborted||permit.signal?.aborted||
          permit.id!==id||!match(permit.args,args))return false
      const signal=AbortSignal.any([turn.signal,permit.signal].filter(Boolean))
      turn.current.consumed=true
      permit=undefined
      return signal
    },
    result(event) {
      const t=turn
      if(event.input?.op!=='picture_look' && (!t||t.delegated))return inner.result(event)
      // Whatever happened, what the model saw never stays in the tool result.
      const hidden={content:[{type:'text',text:'Picture result handled on this phone. Content omitted.'}],details:{}}
      const c=t?.current
      if(!c?.id||t.halted||event.toolCallId!==c.id)return hidden
      permit=undefined
      t.current=undefined
      let reply
      try {reply=c.consumed ? JSON.parse(messageText(event)) : undefined} catch {}
      if(event.isError===false && reply?.ok===true && typeof reply.answer==='string')
        t.answer=answer(t.file,reply.answer)
      else stop(t,problem(reply))
      return hidden
    },
    finish() {
      const t=turn
      if(!t||t.delegated)return inner.finish()
      if(!t.answer) {
        t.controller.abort()
        stop(t,'The picture check ended without an answer. I did not retry.')
      }
      return {content:[{type:'text',text:t.answer}]}
    }
  }
}
