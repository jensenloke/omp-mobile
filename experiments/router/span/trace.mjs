import fs from 'node:fs'
import {init} from './encoder.mjs'
const qs=JSON.parse(fs.readFileSync('span/inputs.json'))
for(const k of ['tagged','tagged2','controlspan','controlspan2']){
 const encode=await init('span/'+k+'/tuned.onnx'),data=[]
 for(let j=0;j<qs.length;j+=11){
  const x=await encode(qs[j])
  data.push(Buffer.from(x.tokens.buffer,x.tokens.byteOffset,x.tokens.byteLength))
 }
 fs.writeFileSync('span/'+k+'/'+process.argv[2]+'.bin',Buffer.concat(data))
}
