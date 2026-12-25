import {paths,ctx,miniModel,gate} from '../policy/paths.mjs'
import {decide} from './cap.mjs'
import fs from 'node:fs'
import assert from 'node:assert/strict'
const read=n=>JSON.parse(fs.readFileSync('capability/'+n+'.json'))
const rows=read('test'),old=read('previous')
const all={...paths,cap:async q=>(await decide(q,ctx)).route},keys=Object.keys(all),times=Object.fromEntries(keys.map(k=>[k,[]]))
async function run(row,r,i){
 for(let j=0;j<keys.length;j++){
  const k=keys[(j+i+r)%keys.length],f=all[k],s=performance.now(),v=await f(row.q),t=performance.now()-s
  if(r>0)times[k].push(t)
  if(row[k])assert.equal(v,row[k])
  row[k]=v
 }
 if(!r){
  const res=await decide(row.q,ctx)
  assert.equal(res.route,row.cap)
  assert.equal(res.reason==='eligible'||res.reason==='capability',row.policy!=='pass')
  if(row.cap!=='pass')assert.equal(row.cap,row.policy)
  row.reason=res.reason; row.predicted=res.field; row.score=res.score
 }
}
for(let r=0;r<4;r++)for(let i=0;i<rows.length;i++)await run(rows[(i+37*r)%rows.length],r,i)
for(const [i,row] of old.entries())await run(row,0,i)
fs.writeFileSync('capability/results.json',JSON.stringify({rows,old,times}))
