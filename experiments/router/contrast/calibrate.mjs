import fs from 'node:fs'
import {predict,route} from './model.mjs'
import {predict as frozen,route as baseline} from './control.mjs'
const ctx={source:'user',pending:false,standalone:true,allowed:new Set(['battery','storage'])}
const rows=JSON.parse(fs.readFileSync('contrast/cal.json'))
for(const [name,fn,r] of [['tuned',predict,route],['control',frozen,baseline]]){
 const vals=await Promise.all(rows.map(x=>fn(x.q)))
 for(const cut of [.9,.994]){
 let good=0,bad=0
 for(const [i,x] of rows.entries()){
  const v=vals[i],k=r(v,ctx,cut)
  if(k==='pass')continue
  if(x.label===k&&x.field===v.field)good++;else bad++
 }
 console.log(name,cut,{good,bad})
 }
}
