import {load} from '../rank/engine.mjs'
import fs from 'node:fs'
const infer=await load('ranker')
for(const k of ['rank','candidate']){
 const output=[]
 for(const q of JSON.parse(fs.readFileSync(k+'/inputs.json')))output.push(...(await infer(q)).x)
 fs.writeFileSync('cascade/'+k+'.bin',Buffer.from(Float32Array.from(output).buffer))
}
