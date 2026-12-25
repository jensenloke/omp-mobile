import fs from 'node:fs'
import {init} from '../classifier/encoder.mjs'
import {gate} from '../policy/paths.mjs'
const embed=await init()
function head(base,labels){
 const b=fs.readFileSync(base+'.bin'),weights=new Float32Array(b.buffer,b.byteOffset,b.byteLength/4)
 if(weights.length!==labels.length*385)throw Error('wrong weights')
 return x=>{
  const z=labels.map((_,i)=>{
   let s=weights[i]
   for(let j=0;j<384;j++)s+=x[j]*weights[labels.length+384*i+j]
   return Math.exp(s)
  })
  const total=z.reduce((a,b)=>a+b,0)
  return z.map(v=>v/total)
 }
}
const {labels,threshold}=JSON.parse(fs.readFileSync('capability/head.json'))
const intent=head('classifier/mini',['battery','pass','storage']),fieldHead=head('capability/head',labels)
export const fields={battery:['percentage','status','temperature','health','plugged'],storage:['free','used','total']}
export function classify(x){
 const probs=fieldHead(x),score=Math.max(...probs)
 return {field:labels[probs.indexOf(score)],score,probs}
}
export async function probe(q){return classify(await embed(q))}
export async function decide(q,ctx){
 const x=await embed(q)
 if(!x)return {route:'pass',reason:'input'}
 const result=gate(q,intent(x),ctx)
 if(result.route==='pass')return result
 const {field,score}=classify(x)
 if(!(score>=threshold)||!fields[result.route].includes(field))return {route:'pass',reason:'capability',field,score}
 return {...result,field,score}
}
export function verifiedValue(decision,raw){
 const {route,field}=decision
 if(!Object.hasOwn(fields,route)||!fields[route].includes(field))return
 if(route==='battery'){
  let b
  try{b=JSON.parse(raw)}catch{return}
  if(!b||b.present===false||b.error||!Number.isFinite(b.percentage)||b.percentage<0||b.percentage>100)return
  const v=b[field]
  if(field==='temperature'||field==='percentage')return Number.isFinite(v)?v:undefined
  if(typeof v==='string'&&v.length&&v.length<=32&&!v.includes('UNKNOWN')&&[...v].every(c=>'ABCDEFGHIJKLMNOPQRSTUVWXYZ_'.includes(c)))return v
 }else{
  const rows=raw.trim().split('\n')
  if(rows.length!==2)return
  const cols=rows[1].split(' ').filter(Boolean)
  if(cols.length!==6||cols[5]!=='/sdcard')return
  const v=cols[{total:1,used:2,free:3}[field]]
  if(!v||!Number.isFinite(Number.parseFloat(v))||![...v].every(c=>'0123456789.KMGTPE'.includes(c)))return
  return v
 }
}
