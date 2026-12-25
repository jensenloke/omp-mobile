import {load,route} from './engine.mjs'
import fs from 'node:fs'
const cfg=JSON.parse(fs.readFileSync('selective/locked.json'))
const ctx={source:'user',pending:false,standalone:true,allowed:new Set(['battery','storage'])}
const candidates=JSON.parse(fs.readFileSync('selective/train.json')).filter(r=>r.field==='percentage'&&r.decision==='read').slice(0,45)
for(const k of Object.keys(cfg)){
 const f=await load(k)
 for(const c of candidates)if(route(await f(c.q),cfg[k],ctx)==='pass')c.no=[...(c.no??[]),k]
}
console.log(candidates.filter(c=>!c.no).map(c=>c.q).slice(0,6))
