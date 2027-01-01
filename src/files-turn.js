// Wraps the daily router when OMP_MOBILE_FILE_KINDS=1. Qwen chooses first.
// Anything that is not a video, document or audio check goes to the daily
// router unchanged, with the dialogue it would have had.
import {classify} from './daily.js'
import {approvePhotos,declined} from './conversation.js'
import {messageText} from './recovery.js'
import {readIntent,verifiedRead} from './verified-read.js'
import {supportedLevel} from './level.js'
import {taskType,prefix,plannerPrompt,plannerQuery,parseReply,fileState,stateFor,decide,
  title,verifyFiles,totals,answerFor,problemFor} from './file-kinds.js'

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

export function withFileKinds(api,daily,run=classify,{prepareMs=18500,requestMs=24000,lifetime=18000}={}) {
  let turn,permit
  const reset=()=>{turn?.controller.abort();turn=permit=undefined;daily.reset()}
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
    const previous=fileState(t.ctx)
    let reply
    try { reply=parseReply(await run(plannerPrompt,plannerQuery(t.text,previous),t.signal)) } catch {}
    return decide(reply,previous,Boolean(t.base?.args))
  }
  // Wait for the choice, then record it once. No tool or permission here.
  async function route(t,ms) {
    const choice=await bounded(t.choice??=choose(t).catch(()=>({kind:'delegate'})),ms)
    if(t!==turn||t.signal.aborted||t.routed||!choice)return Boolean(t.routed)
    t.routed=true
    if(choice.kind==='delegate')handOver(t,t.base)
    else if(choice.kind==='photos')handOver(t,choice.dialogue)
    else {
      save(choice.state)
      if(choice.kind==='say')t.answer=choice.answer
      else {t.args=choice.args;t.q=choice.q}
    }
    return true
  }
  return {
    reset,
    inspect(text,ctx) {
      const base=daily.inspect(text,ctx)
      // Keep the exact, faster paths that already exist.
      if(!base && (text.length>512||supportedLevel(text)||readIntent(text,true)||text.includes('phone-lab')))return base
      return {kind:'file-kinds',base}
    },
    begin(text,ctx,dialogue) {
      reset()
      if(dialogue?.kind!=='file-kinds')return daily.begin(text,ctx,dialogue)
      if(!text?.trim()||text.length>2048)return
      const controller=new AbortController()
      const signal=ctx.signal ? AbortSignal.any([ctx.signal,controller.signal]) : controller.signal
      turn={text,ctx,base:dialogue.base,controller,signal}
    },
    photoAnswer:text=>Boolean(daily.photoAnswer(text)||text?.includes(prefix)),
    get active(){return own() ? true : daily.active},
    get present(){return own() ? true : daily.present},
    get chat(){return own() ? false : daily.chat},
    async prepare(payload) {
      const t=turn
      if(!t||t.delegated)return daily.prepare(payload)
      if(t.started||t.signal.aborted||!eligible(payload))return
      const start=Date.now()
      if(await route(t,prepareMs) && t.delegated)
        await bounded(daily.prepare(payload),Math.max(0,prepareMs-(Date.now()-start)))
    },
    async request(payload,help,fallback) {
      const t=turn
      if(!t||t.delegated)return daily.request(payload,help,fallback)
      if(!t.started) {
        if(!eligible(payload)){reset();return fallback()}
        t.started=true
        const routed=await route(t,requestMs)
        if(t!==turn||t.signal.aborted)return ack(payload)
        if(!routed){t.controller.abort();stop(t,'Planning took too long. No lookup ran.')}
        else if(t.delegated)return daily.request(payload,help,fallback)
      }
      if(t.current && !t.halted)stop(t,'No matching tool result arrived. No further read ran.')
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
      const approved=await approvePhotos(t.ctx,args,t.signal,lifetime,title(args,t.q),'Read file metadata once')
      if(t!==turn||t.signal.aborted||t.halted)return ack(payload)
      if(!approved) {
        stop(t,declined.replace('Photo','File'),'declined')
        return ack(payload)
      }
      t.approved=Object.freeze({...args})
      t.current={args}
      return verifiedRead(args,true).request(payload)||ack(payload)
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
        stop(t,'The request ended without a verified result.')
      }
      return {content:[{type:'text',text:t.answer}]}
    }
  }
}
