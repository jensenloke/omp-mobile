import {all} from './paths.mjs'
import {predict} from './model.mjs'
import assert from 'node:assert/strict'
import fs from 'node:fs'
const read=f=>JSON.parse(fs.readFileSync('contrast/'+f+'.json'))
const rows=read('test'),old=read('previous'),keys=Object.keys(all),times=Object.fromEntries(keys.map(k=>[k,[]]))
async function run(row,r,i){
 for(let j=0;j<keys.length;j++){
  const k=keys[(j+i+r)%keys.length],f=all[k],s=performance.now(),v=await f(row.q),t=performance.now()-s
  if(r>0)times[k].push(t)
  const route=v.route??v
  if(row[k])assert.equal(route,row[k])
  row[k]=route
  if(v.field)row[k+'Field']=v.field
 }
 if(!r){
  const {act,tool,field,target,time,steps,decision,confidence,read}=await predict(row.q)
  row.pred={act,tool,field,target,time,steps,decision,confidence,read}
  if(row.filtered!=='pass')assert.equal(row.filtered,row.joint)
 }
}
for(let r=0;r<4;r++)for(let i=0;i<rows.length;i++)await run(rows[(i+r*23)%rows.length],r,i)
for(const [i,row] of old.entries())await run(row,0,i)
fs.writeFileSync('contrast/results.json',JSON.stringify({rows,old,times}))
