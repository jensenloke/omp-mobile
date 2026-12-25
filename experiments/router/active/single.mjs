import fs from 'node:fs'
import ort from 'onnxruntime-node'
import {embed} from '../candidate/words.mjs'
const read=n=>JSON.parse(fs.readFileSync('candidate/'+n+'.json'))
const fields=read('fields'),names=read('names')
export async function reviewer(k){
 const parent=k==='parent',width=parent?4:2
 const path=k.startsWith('audit')?'active/b/'+k+'/':(k.startsWith('full')?'whole/':'reviewer/')+k+'/'
 const w=new Float32Array(Uint8Array.from(fs.readFileSync(path+'net.bin')).buffer)
 if(w.length!==385*width)throw Error(k)
 const model=await ort.InferenceSession.create(path+'tuned.onnx',{intraOpNumThreads:2,interOpNumThreads:1})
 return async (q,proposal)=>{
  const j=fields.indexOf(proposal.field)
  if(j<0)throw Error('unknown proposal')
  const ids=(await embed(q)).concat(names[j].slice(1))
  const tensor=a=>new ort.Tensor('int64',BigInt64Array.from(a,BigInt),[1,ids.length])
  const out=await model.run({input_ids:tensor(ids),attention_mask:tensor(ids.map(()=>1)),token_type_ids:tensor(ids.map(()=>0))})
  const data=out[model.outputNames[0]].data
  if(data.length!==384*ids.length)throw Error('expected a single sequence')
  const v=new Float64Array(384)
  for(let i=0;i<data.length;i++)v[i%384]+=data[i]
  const norm=Math.hypot(...v),roles=Array.from(w.slice(-width))
  for(let a=0;a<384;a++)for(let t=0;t<width;t++)roles[t]+=v[a]/norm*w[a*width+t]
  const probability=1/roles.reduce((s,x)=>s+Math.exp(x-roles[0]),0)
  return {roles,probability}
 }
}
