// On the phone, in Debian. The real reviewers, planner and picture choice, with
// the adapter replaced so no picture or folder is ever touched.
import {readFileSync} from 'node:fs'
import {createDaily,classify} from '../../src/daily.js'
import {withPictures} from '../../src/pictures-turn.js'
import {withFileKinds} from '../../src/files-turn.js'
import phoneOutput from '../../src/phone-output.js'
import {which} from '../../src/pictures.js'

Object.assign(process.env,{OMP_MOBILE_PROFILE:'phone',OMP_MOBILE_DAILY:'1',OMP_MOBILE_FILES:'1'})
// "held-out" as the first argument runs the ten questions no prompt was tuned on.
const held=process.argv[2]==='held-out'
if(held)process.argv.splice(2,1)
const questions=JSON.parse(readFileSync(new URL(held?'./held-out.json':'./questions.json',import.meta.url),'utf8'))
const keys=['op','path','query','command','order','limit','offset','review']
const tools=[{type:'function',function:{name:'workbench',parameters:{type:'object',
  properties:Object.fromEntries(keys.map(k=>[k,{type:'string'}]))}}}]
const model='qwen4-35b-a3b-32k'
// Optional: first question and how many, so the phone can rest between parts.
// A list such as 0,5,6 picks exact questions instead.
const ids=process.argv[2]?.includes(',') && process.argv[2].split(',').map(Number)
const [from=0,count=questions.length]=ids ? [] : process.argv.slice(2).map(Number)
const part=ids ? ids.map(i=>[i,questions[i]]) : [...questions.entries()].slice(from,from+count)
// Every model call of a question, in order, with its seconds and reply.
let calls=[]
const traced=async(instruction,query,signal)=>{
  const at=Date.now(),call={prompt:instruction.slice(0,30)}
  calls.push(call)
  try { return call.reply=await classify(instruction,query,signal) }
  catch(e) { call.failed=e?.name; throw e }
  finally { call.seconds=(Date.now()-at)/1000 }
}
let right=0,wrongLooks=0,most=0
for(const [index,{text,expect}] of part) {
  const hooks={},branch=[],sent=[]
  const api={on:(n,f)=>{(hooks[n]??=[]).push(f)},appendEntry:(customType,data)=>branch.push({customType,data})}
  const ctx={hasUI:true,model:{provider:'phone',id:model},signal:new AbortController().signal,
    sessionManager:{getBranch:()=>branch},ui:{select:async()=>'Cancel',confirm:async()=>false}}
  const daily=withPictures((wrap,onPlanned)=>withFileKinds(api,planner=>createDaily(api,undefined,wrap(planner)),traced,{onPlanned}),traced,
    {call:async body=>{sent.push(body);return {ok:false,code:'none'}}})
  phoneOutput(api,daily)
  const fire=async(name,event)=>{
    let out
    for(const f of hooks[name]||[])out=await f(event,ctx)??out
    return out
  }
  const started=Date.now(),user={role:'user',content:text}
  branch.push({message:user})
  let got='error',said
  calls=[]
  try {
    await fire('context',{messages:[user]})
    await fire('before_provider_request',{payload:{model,messages:[user],tools,tool_choice:'auto'}})
    const done=await fire('assistant_message',{message:{stopReason:'stop',content:[{type:'text',text:'OK'}]}})
    said=done?.content?.[0]?.text?.slice(0,110)
    got=sent[0]?.source ?? (done?.content?.[0]?.text===which ? 'unclear' : 'no-look')
  } catch {}
  right+=got===expect
  if(expect!=='no-look')most=Math.max(most,calls.length)
  wrongLooks+=expect==='no-look' && got!=='no-look'
  console.log(JSON.stringify({case:index,expect,got,...(got!==expect && {said}),seconds:(Date.now()-started)/1000,asked:calls.length,calls}))
}
console.log(JSON.stringify({part:'choices',right,of:part.length,wrong_looks:wrongLooks,most_calls_for_a_picture_question:most}))
