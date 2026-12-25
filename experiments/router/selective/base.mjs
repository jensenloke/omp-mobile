import fs from 'node:fs'
import {init as base} from '../classifier/encoder.mjs'
import {init as tuned} from '../contrast/encoder.mjs'
const rows=['audit','cal','val'].flatMap(n=>JSON.parse(fs.readFileSync('selective/'+n+'.json')))
for(let [k,init] of [['base',base],['tuned',tuned]]){
 const f=await init(),x=new Float32Array(rows.length*384)
 for(const [i,r] of rows.entries())x.set(await f(r.q),i*384)
 fs.writeFileSync('selective/'+k+'.bin',Buffer.from(x.buffer))
}
