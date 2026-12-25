import {all} from '../contrast/paths.mjs'
import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
const qs=JSON.parse(fs.readFileSync('selective/testInputs.json'))
const keys=['regex','hybrid','strict','tfidf','mini','policy','cap','joint','filtered','six','at90','control','tuned']
const part=+process.argv[2]
const selected=keys.slice(part*3,part*3+3),rows=[]
for(let i=0;i<qs.length;i++){
 if(i%200===0){const b=JSON.parse(execFileSync('termux-battery-status',{timeout:10000}));if(!(b.temperature<40))throw Error('guard')}
 const row={}
 for(const k of selected){
  const s=performance.now(),v=await all[k](qs[i])
  row[k]=[v.route??v,v.field,performance.now()-s]
 }
 rows.push(row)
}
fs.writeFileSync('selective/older'+part+'.json',JSON.stringify(rows))
