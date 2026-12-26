// Run from lab root. Same quantized MiniLM and tokenizer as the device.
import {init} from '../../selective/encoder.mjs'
import fs from 'node:fs'
import assert from 'node:assert/strict'
const embed=await init('model_qint8_arm64.onnx')
for (const split of ['train','dev']){
  const base='scale/model/'+split
  const rows=JSON.parse(fs.readFileSync(base+'.json','utf8'))
  const vecs=new Float32Array(rows.length*384)
  const t=performance.now()
  for(let i=0;i<rows.length;i++){
    const v=await embed(rows[i].q)
    assert.ok(v&&v.length===384&&Math.abs(Math.hypot(...v)-1)<1e-5,split+' row '+i)
    vecs.set(v,i*384)
  }
  fs.writeFileSync(base+'.f32',Buffer.from(vecs.buffer))
  console.log(split,rows.length,'seconds',(performance.now()-t)/1000)
}
