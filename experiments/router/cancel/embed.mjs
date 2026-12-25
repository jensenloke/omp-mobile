import {load} from '../rank/engine.mjs'
import fs from 'node:fs'
const model=await load('ranker')
const base=JSON.parse(fs.readFileSync('candidate/train.json')).length
const out=[]
for(const d of JSON.parse(fs.readFileSync('cancel/train.json')).slice(base))out.push(...(await model(d.q)).x)
fs.writeFileSync('cancel/added.bin',Buffer.from(Float32Array.from(out).buffer))
