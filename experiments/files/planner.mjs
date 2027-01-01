// Planner choices only, through the same gate as the wrapper. No tool is
// offered, approved or run.
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
const input=JSON.parse(readFileSync(0))
const {plugin,question:q}=input
const get=s=>import(pathToFileURL(resolve(plugin,'src',s)).href)
const {filesPlanPrompt,lookPlannerPrompt,picksFiles,askPlanner,parseReply,decide,taskType}=await get('file-kinds.js')
const {createDaily,plan,classify}=await get('daily.js')
const {planPrompt}=await get('daily-plan.js')
const {filesFirst}=await get('files-turn.js')
const timed=async work=>{
  const start=performance.now()
  const value=await work()
  return [value,+((performance.now()-start)/1000).toFixed(3)]
}
// The daily planner, with or without the extra label.
async function daily(prompt) {
  let picked=false, calls=0
  const [labels,seconds]=await timed(()=>plan(q.text,null,undefined,async(instruction,query,signal)=>{
    calls++
    const raw=await classify(instruction===planPrompt ? prompt : instruction,query,signal)
    if(instruction!==planPrompt || !picksFiles(raw))return raw
    picked=true
    return '["other"]'
  }))
  return {labels:picked?['files']:labels??null,seconds,calls}
}
const branch=q.previous ? [{customType:taskType,data:{version:1,at:Date.now(),...q.previous}}] : []
const ctx={hasUI:false,sessionManager:{getBranch:()=>branch}}
const router=createDaily({appendEntry(){}})
const base=router.inspect(q.text,ctx)
const first=filesFirst(q.text,ctx,base,router.maybeFiles(q.text))
const result={id:q.id,group:q.group,first,dialogue:base?.kind??null}

if(input.control) {
  // Same question under both prompts, order alternating between questions.
  const order=q.id%2 ? ['off','on'] : ['on','off']
  for(const arm of order) {
    const r=await daily(arm==='on'?filesPlanPrompt:planPrompt)
    result[arm]={...r,correct:JSON.stringify(r.labels)===JSON.stringify([q.expect])}
  }
} else {
  // Only ask the daily planner where the real turn would ask it.
  const one=first||base ? undefined : await daily(filesPlanPrompt)
  const wantFiles=q.expect==='change' || !['none','photo'].includes(q.expect.split(' ')[0])
  if(one)result.step1={...one,correct:q.previous ? null : (one.labels?.[0]==='files')===wantFiles}

  // Score what the person would experience, not the exact words.
  const outcome=reply=>{
    if(!reply)return 'malformed'
    if(reply.word==='look')return 'look '+reply.source
    if(reply.word)return reply.word==='none'?'delegate':reply.word
    const d=decide(reply,q.previous)
    if(d.kind==='delegate')return 'delegate'
    if(d.kind==='say')return 'ask: '+d.answer
    if(d.kind==='photos')return 'read: '+JSON.stringify(d.dialogue.args)
    return 'read: '+JSON.stringify(d.args)+(d.q.narrow==='other'?' narrowed':'')
  }
  const want=outcome(parseReply(q.expect))
  let got='delegate'
  // A dialogue from the photo path answers without asking the daily planner.
  if(first || one?.labels?.[0]==='files') {
    const raw=[]
    const [reply,seconds]=await timed(()=>askPlanner(q.text,q.previous,async(prompt,query)=>{
      const answer=await classify(prompt,query)
      raw.push(answer??null)
      return answer
    },undefined,lookPlannerPrompt)) // the wording that ships, with pictures on
    got=outcome(reply)
    result.step2={raw,seconds,calls:raw.length,correct:got===want}
  }
  // Would the person be shown a confirmation to approve?
  const prompted=got.startsWith('read: ') || got==='delegate' && Boolean(base?.args)
  result.end={got,correct:got===want,prompted,
    wrongRead:got.startsWith('read: ')&&got!==want || Boolean(!first&&base?.args&&want!=='delegate')}
}
console.log(JSON.stringify(result))
