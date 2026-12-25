import {init} from '../contrast/encoder.mjs'
import fs from 'node:fs'
const f=await init(),rows=JSON.parse(fs.readFileSync('selective/train.json'))
const x=new Float32Array(rows.length*384)
for(const [i,row] of rows.entries())x.set(await f(row.q),384*i)
fs.writeFileSync('selective/mine.bin',Buffer.from(x.buffer))
