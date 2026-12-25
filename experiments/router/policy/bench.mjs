import {paths,miniModel,ctx,gate} from './paths.mjs'
import fs from 'node:fs'
import assert from 'node:assert/strict'
const read=n=>JSON.parse(fs.readFileSync('policy/'+n+'.json'))
const rows=read('new'),old=read('previous'),keys=Object.keys(paths),times=Object.fromEntries(keys.map(k=>[k,[]]))
async function run(row,r,i){
 for(let j=0;j<keys.length;j++){
  const k=keys[(j+i+r)%keys.length],f=paths[k],s=performance.now(),v=await f(row.q),t=performance.now()-s
  if(r>0)times[k].push(t)
  if(row[k])assert.equal(v,row[k])
  row[k]=v
 }
 if(!r){
  const {probs}=await miniModel(row.q)
  const {route,reason}=gate(row.q,probs,ctx)
  assert.equal(route,row.policy)
  row.reason=reason;row.probs=probs
  if(route!=='pass')assert.equal(route,row.mini)
 }
}
for(let r=0;r<4;r++)for(let i=0;i<rows.length;i++)await run(rows[(i+37*r)%rows.length],r,i)
for(const [i,row] of old.entries())await run(row,0,i)
fs.writeFileSync('policy/results.json',JSON.stringify({rows,old,times}))
