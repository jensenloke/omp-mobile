import fs from 'node:fs'
import {init} from '../classifier/encoder.mjs'
import {makeGate} from '../policy/gate.mjs'
const json=f=>JSON.parse(fs.readFileSync(f))
const gate=makeGate(json('policy/spec.json'))
const {labels,h,threshold}=json('multitask/net.json')
const data=fs.readFileSync('multitask/net.bin'),w=new Float32Array(data.buffer,data.byteOffset,data.length/4)
const d=labels.flat().length
if(w.length!==385*h+(h+1)*d)throw Error('weights')
const embed=await init()
const supported={battery:['percentage','temperature','health','status','plugged'],storage:['free','used','total']}
export async function predict(q){
 if(typeof q!=='string'||!q.length||q.length>160||q.includes('\n')||q.includes('\r'))return
 const x=await embed(q)
 if(!x)return
 const y=Float64Array.from(w.subarray(384*h,385*h)),z=Float64Array.from(w.subarray(385*h+h*d))
 for(let i=0;i<384;i++)for(let j=0;j<h;j++)y[j]+=x[i]*w[i*h+j]
 for(let j=0;j<h;j++){
  const v=Math.tanh(y[j])
  for(let k=0;k<d;k++)z[k]+=v*w[385*h+j*d+k]
 }
 const probs=[],names=[],scores=[]
 let offset=0
 for(const ls of labels){
  const a=ls.map(()=>Math.exp(z[offset++])),total=a.reduce((s,v)=>s+v,0)
  const p=a.map(v=>v/total),s=Math.max(...p)
  names.push(ls[p.indexOf(s)]);scores.push(s);probs.push(...p)
 }
 const [act,tool,field]=names
 return {act,tool,field,score:Math.min(...scores),probs}
}
export function route(q,v,ctx,filter=false){
 if(!v||v.act!=='ask'||!(v.score>=threshold)||!supported[v.tool]?.includes(v.field))return 'pass'
 if(ctx?.source!=='user'||ctx.standalone!==true||ctx.pending!==false||ctx.allowed?.has?.(v.tool)!==true)return 'pass'
 if(filter)return gate(q,v.probs.slice(5,8),ctx).route
 return v.tool
}
export async function decide(q,ctx,filter=false){
 const v=await predict(q)
 return {route:route(q,v,ctx,filter),field:v?.field}
}
