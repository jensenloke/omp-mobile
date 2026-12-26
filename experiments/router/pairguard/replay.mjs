// Retrospective only. Hold the recorded Find N5 router proposals fixed.
import {reviewer} from './single.mjs'
import fs from 'node:fs'
const read=k=>JSON.parse(fs.readFileSync('active/'+k+'.json'))
const rows=read('scores'),test=read('test')
const totals={}
for(const key of ['audit','control','guard','guard2']){
 const model=await reviewer(key)
 const counts=totals[key]={keptWrong:0,keptCorrect:0,keptIncomplete:0}
 for(let i=0;i<rows.length;i++){
  const r=rows[i],d=test[i]
  if(!r.checked.updated||r.d.updated==='pass')continue
  const field=r.d.updated.split('.')[1]
  const result=await model(d.q,{field})
  if(result.probability>=.8)counts[!d.field?'keptIncomplete':field===d.field?'keptCorrect':'keptWrong']++
 }
 console.log(key,counts)
}
fs.writeFileSync('pairguard/local/replay.json',JSON.stringify(totals,null,2))
