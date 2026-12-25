import {load,route} from './engine.mjs'
import {head} from './flag.mjs'
import {load as verifier,route as verify} from '../cancel/verifier.mjs'
import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
const read=k=>JSON.parse(fs.readFileSync(k+'.json'))
const qs=read('revision/inputs'),cuts=read('revision/cuts'),policy=read('rank/locked').ranker,old=read('cancel/gate'),earlier=read('cascade/gate')
const ctx={source:'user',standalone:true,pending:false,allowed:new Set(['battery','storage'])}
const models={},flags={}
for(const k of ['ranker','intent','intent2'])models[k]=await load(k)
for(const k in cuts)flags[k]=head(k)
const second=await verifier('revised')
const methods={rank:['ranker','off'],earlierGate:['ranker','earlier'],previous:['ranker','old'],frozen:['ranker','frozen'],approved:['ranker','on'],stage:['intent','off'],stage2:['intent2','off'],updated:['intent','intent'],updated2:['intent2','intent2'],checkAll:['intent','on'],checkAll2:['intent2','on']}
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
function answer(r,b){
 const a=route(r,policy,ctx)
 if(!b)return choice(a,r.field)
 return choice(verify({...b,base:r},policy,ctx),b.field)
}
const rows=[]
for(let i=0;i<qs.length;i++){
 if(i%100===0){check();console.log('score',i,temperatures.at(-1))}
 const q=qs[i],r={},scores={},heads={},d={},checked={}
 for(const k in models){r[k]=await models[k](q);scores[k]=Array.from(r[k].z)}
 for(const k in flags)heads[k]=flags[k](r[k==='frozen'?'ranker':k].x)
 const b=await second(q,r.ranker)
 for(const [k,[m,g]] of Object.entries(methods)){
  const use=route(r[m],policy,ctx)!=='pass'&&flag(g,r[m])
  d[k]=answer(r[m],use?b:null);checked[k]=use
 }
 rows.push({d,checked,scores,heads,roles:b.roles,old:flag('old',r.ranker),early:flag('earlier',r.ranker)})
 if((i+1)%100===0)fs.appendFileSync('revision/progress.jsonl',JSON.stringify(rows.slice(-100).map(({d,checked,heads})=>({d,checked,heads})))+'\n')
}
fs.writeFileSync('revision/scores.json',JSON.stringify(rows))
const keys=['rank','previous','frozen','stage','updated','checkAll'],times=Object.fromEntries(keys.map(k=>[k,[]]))
for(let i=0;i<320;i++){
 if(i%64===0){check();console.log('timing',i,temperatures.at(-1))}
 for(let j=0;j<keys.length;j++){
  const k=keys[(i+j)%keys.length],[m,g]=methods[k],q=qs[i],t=performance.now()
  const r=await models[m](q),a=route(r,policy,ctx)
  let result=choice(a,r.field)
  if(a!=='pass'&&flag(g,r)){
   const b=await second(q,r)
   result=choice(verify(b,policy,ctx),b.field)
  }
  times[k].push(performance.now()-t)
  if(result!==rows[i].d[k])throw Error('replay '+i+' '+k)
 }
}
check()
fs.writeFileSync('revision/speed.json',JSON.stringify({times,temperatures,peakKiB:process.resourceUsage().maxRSS}))
console.log('complete',rows.length)
