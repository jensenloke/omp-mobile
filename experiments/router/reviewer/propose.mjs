import {load,route} from '../revision/engine.mjs'
import fs from 'node:fs'
const read=n=>JSON.parse(fs.readFileSync(n+'.json'))
const engine=await load('intent'),policy=read('rank/locked').ranker,fields=read('candidate/fields')
const ctx={source:'user',standalone:true,pending:false,allowed:new Set(['battery','storage'])}
const rows=[]
for(const {q,roles} of read('rethink/train')){
 const r=await engine(q),proposed=route(r,policy,ctx)==='pass'?-1:fields.indexOf(r.field)
 rows.push({q,roles,proposed})
 if(rows.length%2500===0)console.log(rows.length)
}
console.log('proposed',rows.filter(r=>r.proposed>=0).length)
fs.writeFileSync('reviewer/train.json',JSON.stringify(rows))
