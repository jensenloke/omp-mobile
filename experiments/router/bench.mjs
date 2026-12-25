import fs from 'node:fs'
import {performance} from 'node:perf_hooks'
import {execFileSync} from 'node:child_process'
import {regex,init,guarded} from './router.mjs'
import {readSummary} from './baseline/verified-read.js'
const now=()=>performance.now(), t=now(), semantic=await init(), setup=now()-t
const quant=(a,p)=>a.slice().sort((a,b)=>a-b)[Math.ceil(a.length*p)-1]
const stats=a=>[a.length,quant(a,.5),quant(a,.95)]
const rows=[], times={regex:[],semantic:[],hybrid:[]}
let label
for(const q of fs.readFileSync('cases.txt','utf8').trim().split('\n')){
 if(['battery','storage','pass'].includes(q)){label=q;continue}
 rows.push({q,label})
}
for(let r=0;r<4;r++)for(let i=0;i<rows.length;i++){
 const row=rows[(i*37+r*13)%rows.length], q=row.q
 let s=now(),a=regex(q),u=now(),b=await semantic(q),v=now()
 const c=await guarded(q,semantic),w=now()
 if(r){times.regex.push(u-s);times.semantic.push(v-u);times.hybrid.push(w-v)}
 Object.assign(row,{regex:a,semantic:b.route,hybrid:c,detail:b})
}
const summary={setup}
for(const k of Object.keys(times)){
 const direct=rows.filter(x=>x[k]!=='pass')
 summary[k]={correct:direct.filter(x=>x[k]===x.label).length,wrong:direct.filter(x=>x[k]!==x.label).map(x=>x.q),ms:stats(times[k])}
}
console.log(summary)
fs.writeFileSync('results.json',JSON.stringify({summary,rows,times},null,2))
if(process.env.LIVE==='yes'){
 const runs=[]
 for(let i=0;i<10;i++)for(const mode of (i%2?['hybrid','regex']:['regex','hybrid'])){
  const q=mode==='regex'?"What's my battery percentage?":'How much charge have I got left?'
  const a=regex(q),start=now(),route=mode==="hybrid"?await guarded(q,semantic):regex(q),mid=now()
  if(route!=='battery'||(mode==='hybrid'&&a!=='pass'))throw Error('unexpected route')
  const cmd='termux-battery-status'
  const raw=execFileSync(cmd,[],{encoding:'utf8',timeout:10000})
  const result=readSummary({command:cmd},raw,true)
  if(!result||!(JSON.parse(raw).temperature<40))throw Error('battery guard')
  runs.push({mode,q,routeMs:mid-start,totalMs:now()-start})
 }
 for(const mode of ['regex','hybrid'])console.log(mode,stats(runs.filter(x=>x.mode===mode).map(x=>x.totalMs)))
 fs.writeFileSync('live.json',JSON.stringify(runs,null,2))
}
