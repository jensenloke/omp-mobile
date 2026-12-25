import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
const [k,phase]=process.argv.slice(2)
const now=()=>performance.now(),start=now(),dir='candidate/',read=n=>JSON.parse(fs.readFileSync(dir+n+'.json'))
const ctx={source:'user',standalone:true,pending:false,allowed:new Set(['battery','storage'])}
const qs=JSON.parse(fs.readFileSync('candidate/inputs.json'))
const policy=phase==='test'?read('locked')[k]:{cut:Math.log(.994/.006)}
const before=process.memoryUsage().rss
const {load,route}=await import('./engine.mjs')
const infer=await load(k),init=now()-start
const probe='Please check my battery level'
const warm=await infer(probe),cold=now()-start
if(route(warm,policy,{...ctx,source:'tool'})!=='pass')throw Error('context')
const thermal=[]
function check(){
 const t=JSON.parse(execFileSync('termux-battery-status',[],{timeout:9000})).temperature
 thermal.push(t)
 if(!(t>0&&t<40))throw Error('temperature '+t)
}
check()
const roles=[],roleMs=[],spans=[],rows=[],lat=[],vec=[]
for(const [i,q] of qs.entries()){
 if(i>0&&i%300===0)check()
 const s=now(),r=await infer(q),choice=route(r,policy,ctx),ms=now()-s
 if(r.roles){roles.push(r.roles);roleMs.push(r.roleMs)}
 spans.push(r.span);rows.push([choice,r.field,...r.z]);lat.push(ms)
 if(phase==='dev')vec.push(...r.x)
}
check()
const meta={k,init,cold,before,rss:process.memoryUsage().rss,peakKiB:process.resourceUsage().maxRSS,thermal,lat}
const stem='candidate/fieldsResult'
if(vec.length)fs.writeFileSync(stem+'.bin',Buffer.from(Float32Array.from(vec).buffer))
fs.writeFileSync(stem+'.json',JSON.stringify({meta,rows,spans,roles,roleMs}))
console.log(k,phase,qs.length,cold,meta.peakKiB,thermal)
