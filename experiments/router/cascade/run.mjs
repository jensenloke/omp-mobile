import {load as first,route} from '../rank/engine.mjs'
import {load as second,route as verify} from './verifier.mjs'
import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
const read=f=>JSON.parse(fs.readFileSync(f+'.json'))
const qs=read('cascade/inputs'),g=read('cascade/gate'),policy=read('rank/locked').ranker
const ctx={source:'user',standalone:true,pending:false,allowed:new Set(['battery','storage'])}
const start=performance.now(),rank=await first('ranker'),cross=await second('cross')
const init=performance.now()-start
const methods=['rank','always','approved','selective','veto']
async function run(k,q){
 const s=performance.now(),r=await rank(q),a=route(r,policy,ctx)
 let score=null,check=false,answer=a,f=r.field
 if(k==='selective'||k==='veto'){
  if(a!=='pass'){
   score=g.coef.reduce((v,w,i)=>v+w*r.x[i],g.bias)
   if(score>g.cut){
    if(k==='veto')answer='pass'
    else check=true
   }
  }
 }else check=k==='always'||(k==='approved'&&a!=='pass')
 if(check){
  const b=await cross(q,r)
  answer=verify(b,policy,ctx);f=b.field
 }
 return [answer==='pass'?answer:answer+'.'+f,performance.now()-s,check,score]
}
for(const k of methods)await run(k,'Check my battery percentage')
const temperatures=[],rows=[]
function checkTemp(){
 const t=JSON.parse(execFileSync('termux-battery-status',{timeout:12000})).temperature
 temperatures.push(t)
 if(!(t>0&&t<40))throw Error('thermal guard '+t)
}
for(let i=0;i<qs.length;i++){
 if(i%150===0){checkTemp();console.log(i,temperatures.at(-1))}
 const row={}
 for(let j=0;j<methods.length;j++){
  const k=methods[(i+j)%methods.length]
  row[k]=await run(k,qs[i])
 }
 if(row.always[0]!==row.approved[0]||row.selective[0]!== (row.selective[2]?row.always[0]:row.rank[0])||row.veto[0]!== (row.selective[2]?'pass':row.rank[0]))throw Error('route disagreement '+i)
 rows.push(row)
}
checkTemp()
fs.writeFileSync('cascade/result.json',JSON.stringify({rows,temperatures,init,peakKiB:process.resourceUsage().maxRSS}))
console.log('Verified',rows.length,'rotations')
