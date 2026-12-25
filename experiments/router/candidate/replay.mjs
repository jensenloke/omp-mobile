import fs from 'node:fs'
import {load} from './instrumented.mjs'
const qs=JSON.parse(fs.readFileSync('candidate/inputs.json'))
for(const k of ['cross','jointrole','cross2','jointrole2']){
 const infer=await load(k),buffers=[]
 for(let i=0;i<qs.length;i+=17){
  const r=await infer(qs[i])
  for(const v of r.vectors)buffers.push(Buffer.from(v.buffer))
 }
 fs.writeFileSync('candidate/'+k+'/phone.bin',Buffer.concat(buffers))
}
