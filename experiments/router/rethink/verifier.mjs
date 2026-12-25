import fs from 'node:fs'
import ort from 'onnxruntime-node'
import {load as prior,route as decide} from '../rank/engine.mjs'
import {embed} from '../candidate/words.mjs'
const read=n=>JSON.parse(fs.readFileSync('candidate/'+n+'.json'))
const fields=read('fields'),names=read('names')
export async function load(k){
 if(!['cross','cross2','revised','revised2','resolve','resolve2'].includes(k))return prior(k)
 const pair=true,width=4
 const path=(k.startsWith('resolve')?'rethink/':k.startsWith('revised')?'cancel/':'candidate/')+k+'/',w=new Float32Array(Uint8Array.from(fs.readFileSync(path+'net.bin')).buffer)
 if(w.length!==385*width)throw Error(k)
 const model=await ort.InferenceSession.create(path+'tuned.onnx',{intraOpNumThreads:2,interOpNumThreads:1})
 return async (q,b)=>{
  const start=performance.now(),ids=await embed(q)
  const seq=pair?names.map(n=>ids.concat(n.slice(1))):[ids]
  const L=Math.max(...seq.map(x=>x.length)),shape=[seq.length,L]
  const flat=seq.flatMap(x=>x.concat(Array(L-x.length).fill(0)))
  const tensor=a=>new ort.Tensor('int64',BigInt64Array.from(a,BigInt),shape)
  const out=await model.run({input_ids:tensor(flat),attention_mask:tensor(flat.map(v=>+!!v)),token_type_ids:tensor(flat.map(()=>0))})
  const data=out[model.outputNames[0]].data,roles=[]
  for(let b=0;b<seq.length;b++){
   const v=new Float64Array(384)
   for(let j=0;j<seq[b].length;j++)for(let a=0;a<384;a++)v[a]+=data[(b*L+j)*384+a]
   const norm=Math.hypot(...v)
   for(let t=0;t<width;t++){
    let z=w[384*width+t]
    for(let a=0;a<384;a++)z+=v[a]/norm*w[a*width+t]
    roles.push(z)
   }
  }
  const probs=fields.map((f,i)=>1/roles.slice(4*i,4*i+4).reduce((s,x)=>s+Math.exp(x-roles[i*4]),0))
  const pick=probs.indexOf(Math.max(...probs))
  const single=probs[pick]>=.8&&probs.every((v,i)=>i===pick||v<.2)
  const roleMs=performance.now()-start
  return {...b,base:b,roles,roleMs,single,field:fields[pick],tool:pick<5?'battery':'storage'}
 }
}
export function route(r,policy,ctx){
 if(!r.base)return decide(r,policy,ctx)
 return r.single&&decide(r.base,policy,ctx)===r.tool?r.tool:'pass'
}
