// Execute from the lab root. The holdout is only a shuffled string array.
import fs from 'node:fs'
import assert from 'node:assert/strict'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
const {init}=await import(pathToFileURL(resolve('selective/encoder.mjs')))
const {heads}=await import(pathToFileURL(resolve('scale/model/infer.mjs')))
import {trial} from '../route.mjs'
const f32=p=>new Float32Array(Uint8Array.from(fs.readFileSync('scale/'+p)).buffer)
const w=f32('safety/gate.bin'),read=p=>JSON.parse(fs.readFileSync('scale/'+p))
assert.equal(w.length,64*386+1)
const cut=read('safety/veto.json').chosen.threshold
assert.equal(cut,.999)
function allow(x){
 if(!x)return 0
 let z=w.at(-1)
 for(let j=0;j<64;j++){
  let v=w[64*384+j]
  for(let k=0;k<384;k++)v+=w[384*j+k]*x[k]*8
  z+=Math.tanh(v)*w[64*385+j]
 }
 return 1/(1+Math.exp(-z))
}
if(process.argv[2]==='verify'){
 const dev=f32('model/dev.f32'),p=f32('safety/parity.f32')
 let err=0
 for(let i=0;i<p.length;i++){
  const s=allow(dev.subarray(i*384,(i+1)*384))
  err=Math.max(err,Math.abs(s-p[i]))
  assert.equal(s>=cut,p[i]>=cut)
 }
 assert.ok(err<1e-4&&p.length===662)
 console.log('Veto parity',err)
}else{
 const encode=await init('model_qint8_arm64.onnx'),head=heads(226),inputs=read('safety/inputs.json')
 const rows=[]
 for(const q of inputs){
  const x=await encode(q)
  const base=x?head(x):{choice:'skip',ranked:[]}
  const value=allow(x)
  const decisions=[]
  for(const choice of [base.choice,value>=cut?base.choice:'skip']){
   const r=await trial({q,size:20,mode:'mini'},{dry:true,infer:async()=>({...base,choice})})
   assert.ok(!r.calls.length&&!r.attempted)
   decisions.push({id:r.id,stage:r.stage,arg:r.arg})
  }
  rows.push({value,decisions})
 }
 fs.writeFileSync('scale/safety/confirm.json',JSON.stringify(rows),{flag:'wx'})
 console.log('Veto comparisons',rows.length)
}
