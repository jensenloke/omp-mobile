import {load,route} from './engine.mjs'
import {head} from './flag.mjs'
import {load as eight,route as verify} from '../rethink/verifier.mjs'
import {reviewer} from './single.mjs'
import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
const read=k=>JSON.parse(fs.readFileSync(k+'.json'))
const qs=read('active/inputs'),methods=read('active/methods'),cut=read('revision/cuts').intent,policy=read('rank/locked').ranker
const ctx={source:'user',standalone:true,pending:false,allowed:new Set(['battery','storage'])}
const models={},flags={},second={resolve:await eight('resolve'),audit:await reviewer('audit'),audit2:await reviewer('audit2'),full:await reviewer('full')}
for(const k of ['intent','scope','lead','lead2'])models[k]=await load(k)
for(const k of Object.keys(models))flags[k]=head(k)
const local=process.argv.includes('--local')
const output=local?'active/local/':'active/'
const temperatures=[]
function check(){
 if(local)return
 const t=JSON.parse(execFileSync('termux-battery-status',{timeout:15000})).temperature
 if(!(t>0&&t<40))throw Error('thermal guard '+t)
 temperatures.push(t)
}
function action(g,h){
 if(g==='off')return 'direct'
 if(g==='all')return 'review'
 if(g==='legacy')return h.score>cut?'review':'direct'
 const p=h.z.map((z,i)=>1/h.z.reduce((s,x)=>s+Math.exp(x-z),0))
 return p[0]>=.9?'direct':p[2]+(p[3]??0)>=.8?'defer':'review'
}
async function decide(q,key,r,heads,cache){
 const [m,g,v='full']=methods[key],tool=route(r,policy,ctx)
 if(tool==='pass')return ['pass','blocked']
 const h=g==='legacy'?'intent':g==='reviewOnly'?'scope':g
 const act=action(g,flags[h]?(heads[h]??=flags[h](r.x)):null)
 const choice=tool+'.'+r.field
 if(act!=='review')return [act==='direct'?choice:'pass',act]
 const id=v+'_'+r.field
 const b=cache[id]??=await second[v](q,r)
 const ok=v==='resolve'?verify(b,policy,ctx)===tool&&b.field===r.field:b.probability>=.8
 return [ok?choice:'pass',act]
}
const rows=[]
for(let i=0;i<qs.length;i++){
 if(i%100===0){check();console.log('score',i,temperatures.at(-1))}
 const q=qs[i],r={},scores={},heads={},d={},actions={},checked={},cache={},roles={}
 for(const k in models){r[k]=await models[k](q);scores[k]=Array.from(r[k].z)}
 for(const k in flags)heads[k]=flags[k](r[k==='frozen'?'intent':k].x)
 for(const [k,[m]] of Object.entries(methods)){
  const [out,a]=await decide(q,k,r[m],heads,cache)
  d[k]=out;actions[k]=a;checked[k]=a==='review'
 }
 for(const k in cache)roles[k]=cache[k].roles
 rows.push({d,checked,actions,heads,scores,roles})
 if((i+1)%100===0)fs.appendFileSync(output+'progress.jsonl',JSON.stringify(rows.slice(-100).map(({d,actions})=>({d,actions})))+'\n')
}
fs.writeFileSync(output+'scores.json',JSON.stringify(rows))
const keys=['previous','firstOnly','secondOnly','proposer','updated','checkAll'],times=Object.fromEntries(keys.map(k=>[k,[]]))
for(let i=0;i<320;i++){
 if(i%64===0){check();console.log('timing',i,temperatures.at(-1))}
 for(let j=0;j<keys.length;j++){
  const k=keys[(i+j)%keys.length],[m]=methods[k],q=qs[i],t=performance.now()
  const r=await models[m](q),[out,a]=await decide(q,k,r,{},{})
  times[k].push(performance.now()-t)
  if(out!==rows[i].d[k]||a!==rows[i].actions[k])throw Error('replay '+i+' '+k)
 }
}
check()
fs.writeFileSync(output+'speed.json',JSON.stringify({platform:process.platform,arch:process.arch,local,times,temperatures,peakKiB:process.resourceUsage().maxRSS}))
console.log('complete',rows.length)
