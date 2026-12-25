import {load,route} from '../rank/engine.mjs'
import {load as verifier,route as permit} from './verifier.mjs'
import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
const read=k=>JSON.parse(fs.readFileSync(k+'.json'))
const policy=read('rank/locked').ranker,gates=[read('cascade/gate'),read('cancel/gate')]
const ctx={source:'user',standalone:true,pending:false,allowed:new Set(['battery','storage'])}
const first=await load('ranker'),qs=read('cancel/inputs'),models={}
const names=['cross','revised','cross2','revised2']
for(const k of names)models[k]=await verifier(k)
const temperatures=[]
function check(){
 const t=JSON.parse(execFileSync('termux-battery-status',{timeout:15000})).temperature
 if(!(t>0&&t<40))throw Error('thermal guard '+t)
 temperatures.push(t)
}
const choice=(tool,f)=>tool==='pass'?'pass':tool+'.'+f
const trigger=(r,g)=>g.coef.reduce((s,w,i)=>s+w*r.x[i],g.bias)>g.cut
const variants={
 rank:[null,-1],always:['cross',-2],approved:['cross',-1],previous:['cross',0],previous2:['cross2',0],
 veto:[null,0],gateOnly:['cross',1],tunedOnly:['revised',0],tunedOnly2:['revised2',0],
 updated:['revised',1],updated2:['revised2',1],checkAll:['revised',-1],checkAll2:['revised2',-1]
}
function pick(k,base,flags,verified){
 const [model,g]=variants[k]
 if(k==='rank'||base==='pass')return base
 if(g>=0&&!flags[g])return base
 return model?verified[model]:'pass'
}
const rows=[]
for(let i=0;i<qs.length;i++){
 if(i%100===0){check();console.log('score',i,temperatures.at(-1))}
 const q=qs[i],r=await first(q),a=route(r,policy,ctx),base=choice(a,r.field)
 const flags=gates.map(g=>trigger(r,g)),verified={},raw={},roles={}
 for(let j=0;j<4;j++){
  const k=names[(j+i)%4],b=await models[k](q,r)
  raw[k]=b.single?choice(b.tool,b.field):'pass'
  verified[k]=choice(permit(b,policy,ctx),b.field)
  roles[k]=b.roles
 }
 const decisions=Object.fromEntries(Object.keys(variants).map(k=>[k,pick(k,base,flags,verified)]))
 rows.push({flags,decisions,raw,roles})
 if((i+1)%100===0)fs.appendFileSync('cancel/progress.jsonl',JSON.stringify(rows.slice(-100))+'\n')
}
fs.writeFileSync('cancel/scores.json',JSON.stringify(rows))
const keys=['rank','previous','updated','checkAll','approved','always'],times=Object.fromEntries(keys.map(k=>[k,[]]))
for(let i=0;i<320;i++){
 if(i%64===0){check();console.log('timing',i,temperatures.at(-1))}
 for(let j=0;j<keys.length;j++){
  const k=keys[(i+j)%keys.length], [model,g]=variants[k]
  const t=performance.now(),q=qs[i],r=await first(q),a=route(r,policy,ctx)
  let answer=choice(a,r.field)
  if(model&&(g===-2||(a!=='pass'&&(g<0||trigger(r,gates[g]))))){
   const b=await models[model](q,r)
   answer=choice(permit(b,policy,ctx),b.field)
  }
  times[k].push(performance.now()-t)
  if(answer!==rows[i].decisions[k])throw Error('replay '+i+' '+k)
 }
}
check()
fs.writeFileSync('cancel/speed.json',JSON.stringify({times,temperatures,peakKiB:process.resourceUsage().maxRSS}))
console.log('complete',rows.length)
