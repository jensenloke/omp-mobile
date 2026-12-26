// One server block. Ambient sampling and setup are outside the trial timer.
import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
import {load,run} from './arms.mjs'
import {execute} from '../scale/tools/index.mjs'
import {exact} from '../scale/tools/oracle.mjs'
const started=Date.now(),block=process.argv[2],base='dispatch/live'
const key=fs.readFileSync('/probe-key','utf8').trim()
const jobs=JSON.parse(fs.readFileSync(base+'-jobs.json'))
const out=base+'-results.jsonl'
const data=fs.existsSync(out)?fs.readFileSync(out,'utf8').split('\n').filter(Boolean).map(JSON.parse):[]
if(data.some((r,i)=>r.j!==i||r.size!==jobs[i].size||r.mode!==jobs[i].mode||r.i!==jobs[i].i)||data.length>jobs.length)throw Error('Broken checkpoint')
if(fs.existsSync(base+'-requests.jsonl')&&fs.readFileSync(base+'-requests.jsonl','utf8').trim().split('\n').length!==data.length)throw Error('Trace checkpoint needs inspection')
const init=performance.now(),predict=await load(),initMs=performance.now()-init
const sample=()=>JSON.parse(execFileSync('termux-battery-status',{timeout:20000}))
let used=0,miniCalls=0
for(let j=data.length;j<jobs.length;j++){
 const job=jobs[j],{q,...meta}=job
 const guard=job.mode==='original'?255:job.mode==='hierarchy'?210:170
 if(Date.now()-started>(575-guard)*1000)break
 const {percentage,temperature,plugged}=sample()
 if(!(temperature>0&&temperature<39&&percentage>20)){
  console.log('pause',percentage,temperature)
  fs.writeFileSync(base+'.cool','1')
  break
 }
 const start=Date.now(),ordinal=used,miniStart=miniCalls
 const traces=[],checks={}
 const r=await run(job,{
  dry:job.style!=='full',
  predict:async (...args)=>{miniCalls++;return predict(...args)},
  ask:async body=>{
   used++
   const trace={body};traces.push(trace)
   const res=await fetch('http://127.0.0.1:8765/v1/chat/completions',{method:'POST',headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},body:JSON.stringify(body),redirect:'error',signal:AbortSignal.timeout(225000)})
   trace.status=res.status
   if(!res.ok)throw Error('Connect HTTP '+res.status)
   trace.reply=await res.json()
   return trace.reply
  },
  execute:async(id,arg)=>{
   const result=await execute(id,arg)
   checks.fixtureExact=exact(id,arg,result.text)
   if(checks.fixtureExact===false)throw Error('Fixture value mismatch')
   return result
  }
 })
 fs.appendFileSync(base+'-requests.jsonl',JSON.stringify({block,j,traces})+'\n')
 const row={j,block,ordinal,miniStart,start,initMs,percentage,temperature,plugged,rssKB:process.resourceUsage().maxRSS,...meta,...r,...checks}
 fs.appendFileSync(out,JSON.stringify(row)+'\n')
 console.log(j,job.size,job.mode,r.stage,r.error||'-',Math.round(r.ms),percentage,temperature)
 // A failed transport requires a fresh probe. Never replace a scored trial.
 if(['fetch failed','The operation was aborted due to timeout'].includes(r.error))break
}
const completed=fs.existsSync(out)?fs.readFileSync(out,'utf8').trim().split('\n').length:0
if(completed===jobs.length)fs.writeFileSync(base+'.done',String(completed))
