import {load,route} from '../revision/engine.mjs'
import {head} from '../revision/flag.mjs'
import {load as verifier,route as verify} from '../rethink/verifier.mjs'
import {reviewer} from './single.mjs'
import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
const read=k=>JSON.parse(fs.readFileSync(k+'.json'))
const qs=read('whole/inputs'),cuts=read('revision/cuts'),policy=read('rank/locked').ranker,old=read('cancel/gate'),earlier=read('cascade/gate')
const ctx={source:'user',standalone:true,pending:false,allowed:new Set(['battery','storage'])}
const models={},flags={}
for(const k of ['ranker','intent'])models[k]=await load(k)
for(const k of ['intent'])flags[k]=head(k)
const second={},methods=read('whole/methods')
for(const k of ['resolve'])second[k]=await verifier(k)
for(const k of ['judge','judge2','full','full2'])second[k]=await reviewer(k)
const temperatures=[]
function check(){
 const t=JSON.parse(execFileSync('termux-battery-status',{timeout:15000})).temperature
 if(!(t>0&&t<40))throw Error('thermal guard '+t)
 temperatures.push(t)
}
const choice=(a,f)=>a==='pass'?a:a+'.'+f
function flag(g,r){
 if(g==='off'||g==='on')return g==='on'
 if(flags[g])return flags[g](r.x).score>cuts[g]
 const cfg=g==='old'?old:earlier
 return cfg.coef.reduce((s,v,i)=>s+v*r.x[i],cfg.bias)>cfg.cut
}
function answer(r,b,agree,cut){
 const a=route(r,policy,ctx)
 if(!b)return choice(a,r.field)
 if(cut)return b.probability>=cut?choice(a,r.field):'pass'
 if(agree&&b.field!==r.field)return 'pass'
 return choice(verify({...b,base:r},policy,ctx),b.field)
}
const rows=[],probes=read('whole/probes')
for(let i=0;i<qs.length;i++){
 if(i%100===0){check();console.log('score',i,temperatures.at(-1))}
 const q=qs[i],r={},scores={},heads={},d={},checked={}
 for(const k in models){r[k]=await models[k](q);scores[k]=Array.from(r[k].z)}
 for(const k in flags)heads[k]=flags[k](r[k==='frozen'?'ranker':k].x)
 const b={},roles={}
 if(route(r.intent,policy,ctx)!=='pass')for(const k in second){
  b[k]=await second[k](q,r.intent);roles[k]=b[k].roles
 }
 for(const [k,[m,g,v,agree,cut]] of Object.entries(methods)){
  const use=route(r[m],policy,ctx)!=='pass'&&flag(g,r[m])
  d[k]=answer(r[m],use?b[v]:null,agree,cut);checked[k]=use
 }
 const probe={}
 if(probes[i])for(const k of ['judge','full','full2']){
  probe[k]=(await second[k](q,{field:probes[i]})).roles
 }
 rows.push({probe,d,checked,scores,heads,roles,old:flag('old',r.ranker),early:flag('earlier',r.ranker)})
 if((i+1)%100===0)fs.appendFileSync('whole/progress.jsonl',JSON.stringify(rows.slice(-100).map(({d,checked,heads})=>({d,checked,heads})))+'\n')
}
fs.writeFileSync('whole/scores.json',JSON.stringify(rows))
const keys=['stage','previous','agree','priorAll','updated','checkAll'],times=Object.fromEntries(keys.map(k=>[k,[]]))
for(let i=0;i<320;i++){
 if(i%64===0){check();console.log('timing',i,temperatures.at(-1))}
 for(let j=0;j<keys.length;j++){
  const k=keys[(i+j)%keys.length],[m,g,v,agree,cut]=methods[k],q=qs[i],t=performance.now()
  const r=await models[m](q),a=route(r,policy,ctx)
  let result=choice(a,r.field)
  if(a!=='pass'&&flag(g,r)){
   const b=await second[v](q,r)
   result=answer(r,b,agree,cut)
  }
  times[k].push(performance.now()-t)
  if(result!==rows[i].d[k])throw Error('replay '+i+' '+k)
 }
}
check()
fs.writeFileSync('whole/speed.json',JSON.stringify({times,temperatures,peakKiB:process.resourceUsage().maxRSS}))
console.log('complete',rows.length)
