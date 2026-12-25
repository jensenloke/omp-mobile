import fs from 'node:fs'
import {init} from '../selective/encoder.mjs'
const qs=JSON.parse(fs.readFileSync('rank/inputs.json'))
for(const k of ['ranker','ranker2','nonece','nonece2']){
 const encode=await init('rank/'+k+'/tuned.onnx')
 const parts=[]
 for(let j=0;j<qs.length;j+=11){
  const x=await encode(qs[j])
  parts.push(Buffer.from(x.buffer,x.byteOffset,x.byteLength))
 }
 fs.writeFileSync('rank/'+k+'/phone.bin',Buffer.concat(parts))
}
