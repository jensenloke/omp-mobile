import {init} from '../selective/encoder.mjs'
import fs from 'node:fs'
const {labels,h}=JSON.parse(fs.readFileSync('selective/initial.json'))
const fields={battery:['percentage','plugged','health','temperature','status'],storage:['total','free','used']}
export async function load(k){
 const folder=['swaploss','swapce','loss2','ce2'].includes(k)?'reversal/':['focus','fields','pairs','seed2'].includes(k)?'balanced/':['expanded','repeat','simple','replicate'].includes(k)?'transfer/':'selective/'
 const [file,path]=({prior:['model_qint8_arm64.onnx','abstain/net.bin'],contrast:['contrast/tuned.onnx','contrast/net.bin'],fixed:['model_qint8_arm64.onnx','contrast/control.bin']})[k]??[folder+k+'/tuned.onnx',folder+k+'/net.bin']
 const b=fs.readFileSync(path),w=new Float32Array(b.buffer,b.byteOffset,b.length/4)
 const embed=await init(file),d=26
 return async q=>{
  const x=await embed(q)
  if(!x)throw Error('invalid encoded input')
  const y=Float64Array.from(w.subarray(384*h,385*h)),z=Float64Array.from(w.subarray(385*h+h*d))
  for(let i=0;i<384;i++)for(let j=0;j<h;j++)y[j]+=x[i]*w[i*h+j]
  for(let j=0;j<h;j++){
   const v=Math.tanh(y[j])
   for(let u=0;u<d;u++)z[u]+=v*w[385*h+j*d+u]
  }
  let off=0
  const a=labels.map(ls=>ls.map(()=>z[off++]))
  const id=a[1][0]>=a[1][2]?0:2,tool=labels[1][id]
  const ids=labels[2].map((s,j)=>fields[tool].includes(s)?j:-1).filter(j=>j>=0)
  const fi=ids.reduce((best,j)=>a[2][j]>a[2][best]?j:best)
  const target=[0,id,fi,1,1,1,1]
  let gate=true
  const features=a.map((vals,i)=>{
   const v=vals[target[i]],other=vals.filter((_,j)=>j!==target[i])
   if(i<6&&other.reduce((s,u)=>s+Math.exp(u-v),0)>2/3)gate=false
   return v-Math.max(...other)
  })
  return {x,z,features,gate,tool,field:labels[2][fi]}
 }
}
export function route(r,policy,ctx){
 if(!r.gate||ctx?.source!=='user'||ctx.pending!==false||ctx.standalone!==true||!ctx.allowed?.has(r.tool))return 'pass'
 const feature=r.features
 const score=policy.coef?feature.reduce((s,v,j)=>s+policy.coef[j]*v,policy.bias):feature[6]/(policy.T??1)
 return score>=policy.cut?r.tool:'pass'
}
