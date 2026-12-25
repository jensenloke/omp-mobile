import fs from 'node:fs'
import {init} from '../classifier/encoder.mjs'
const json=f=>JSON.parse(fs.readFileSync(f))
const {tasks,labels,h,threshold}=json('contrast/net.json')
const data=fs.readFileSync('contrast/control.bin'),w=new Float32Array(data.buffer,data.byteOffset,data.length/4)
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
 return {...Object.fromEntries(tasks.map((k,i)=>[k,names[i]])),confidence:Math.min(...scores.slice(0,6)),read:probs.at(-1),probs}
}
export function route(v,ctx,cut=threshold){
 if(!v||v.act!=='ask'||v.target!=='phone'||v.time!=='now'||v.steps!=='single'||!(v.confidence>=.6)||!(v.read>=cut))return 'pass'
 if(!supported[v.tool]?.includes(v.field)||ctx?.source!=='user'||ctx.standalone!==true||ctx.pending!==false||ctx.allowed?.has?.(v.tool)!==true)return 'pass'
 return v.tool
}
export async function decide(q,ctx,cut){
 const v=await predict(q)
 return {route:route(v,ctx,cut),field:v?.field}
}
