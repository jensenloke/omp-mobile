import fs from 'node:fs'
import {init} from '../classifier/encoder.mjs'
const embed=await init(),v=[]
for(const f of ['train','cal'])for(const {q} of JSON.parse(fs.readFileSync('capability/'+f+'.json')))v.push(...await embed(q))
fs.writeFileSync('capability/features.bin',Buffer.from(Float32Array.from(v).buffer))
