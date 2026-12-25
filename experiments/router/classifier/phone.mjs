import fs from 'node:fs'
import {load} from './model.mjs'
import {regex,guarded,init} from '../router.mjs'
import {strict} from '../strict.mjs'
const read=n=>JSON.parse(fs.readFileSync('classifier/'+n+'.json'))
const now=()=>performance.now(),setup={},err={},fns={regex},times={}
for(const n of ['tfidf','mini']){
 const start=now(),model=await load(n)
 setup[n]=now()-start
 const expected=read(n).check
 let delta=0,diff=0
 for(const [i,{q}] of read('cal').entries()){
  const {probs,route}=await model(q)
  delta=Math.max(delta,...probs.map((p,j)=>Math.abs(p-expected[i][j])))
  let p=Math.max(...expected[i])
  if((p>=read(n).threshold?read(n).classes[expected[i].indexOf(p)]:'pass')!==route)diff++
 }
 err[n]={delta,diff}
 fns[n]=model
}
let t=now()
const semantic=await init()
setup.hybrid=now()-t
fns.hybrid=q=>guarded(q,semantic)
fns.strict=q=>strict(q,semantic)
const rows=read('test'),old=JSON.parse(fs.readFileSync('comparison.json')).rows.map(({q,label})=>({q,label}))
const keys=Object.keys(fns)
for(const k of keys)times[k]=[]
async function run(row,r){
 for(let i=0;i<keys.length;i++){
 const k=keys[(i+r)%keys.length],s=now(),v=await fns[k](row.q),ms=now()-s
 if(r>0)times[k].push(ms)
 if(typeof v==='string')row[k]=v
 else {
 row[k]=v.route;row[k+'Probs']=v.probs
 const best=Math.max(...v.probs)
 for(let p of [50,90])row[k+p]=best>=p/100?['battery','pass','storage'][v.probs.indexOf(best)]:'pass'
 }
 }
}
for(let r=0;r<4;r++)for(let i=0;i<rows.length;i++)await run(rows[(i*47+r*11)%rows.length],r)
for(const row of old)await run(row,0)
console.log(setup,err)
fs.writeFileSync('classifier/phone.json',JSON.stringify({rows,old,setup,err,times}))
