import fs from 'node:fs'
import {load,route} from './engine.mjs'
import {head} from './flag.mjs'
import {reviewer} from './single.mjs'
const read=k=>JSON.parse(fs.readFileSync(k+'.json'))
const D=read('suffice/test'),old=read('suffice/scores'),policy=read('rank/locked').ranker
const ctx={source:'user',standalone:true,pending:false,allowed:new Set(['battery','storage'])}
const result={}
for(const [name,m,v] of [['previous','scope','full'],['updated','lead','audit'],['updated2','lead2','audit2']]){
 const infer=await load(m),flag=head(m),check=await reviewer(v),stats={}
 for(const [i,d] of D.entries()){
  if(!['cancel','withdraw','restore','switch','keep'].includes(d.kind))continue
  const a=stats[d.kind]??={n:0,correct:0,wrong:0,unwanted:0,priorFailures:0,stillFailed:0}
  const r=await infer(d.q),t=route(r,policy,ctx)
  let out='pass'
  if(t!=='pass'){
   const z=flag(r.x).z,p=z.map(x=>1/z.reduce((s,a)=>s+Math.exp(a-x),0))
   if(p[0]>=.9||(p[2]+(p[3]??0)<.8&&(await check(d.q,r)).probability>=.8))out=t+'.'+r.field
  }
  a.n++
  if(d.label==='pass'){
   const fail=old[i].d.updated!=='pass'
   a.priorFailures+=Number(fail);a.unwanted+=Number(out!=='pass');a.stillFailed+=Number(fail&&out!=='pass')
  }else if(out===d.label+'.'+d.field)a.correct++
  else if(out!=='pass')a.wrong++
 }
 result[name]=stats
 console.log(name,stats.cancel,stats.withdraw,stats.switch,stats.restore)
}
fs.writeFileSync('active/local/regression.json',JSON.stringify(result,null,2))
