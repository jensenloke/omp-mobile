import fs from 'node:fs'
import assert from 'node:assert/strict'
import ort from 'onnxruntime-node'
import {embed} from '../candidate/words.mjs'
const read=n=>fs.readFileSync('dispatch/'+n)
const desc=JSON.parse(read('descriptors.json'))
const sentences=Object.fromEntries(await Promise.all(Object.entries(desc).map(async ([k,s])=>[k,(await embed(s)).slice(1)])))
const tensor=ids=>new ort.Tensor('int64',BigInt64Array.from(ids,BigInt),[1,ids.length])
export async function reviewer(seed){
 assert.ok([827,937].includes(seed))
 const base='s'+seed+'/'
 const session=await ort.InferenceSession.create('dispatch/'+base+'tuned.onnx',{intraOpNumThreads:2,interOpNumThreads:1})
 const w=new Float32Array(Uint8Array.from(read(base+'net.bin')).buffer)
 assert.equal(w.length,385*3)
 async function logits(ids){
  const res=await session.run({input_ids:tensor(ids),attention_mask:tensor(ids.map(()=>1)),token_type_ids:tensor(ids.map(()=>0))})
  const v=res[session.outputNames[0]].data
  if(v.length!==384*ids.length)throw Error('Encoding failed')
  const pooled=new Float64Array(384),z=Array.from(w.slice(-3))
  for(let i=0;i<v.length;i++)pooled[i%384]+=v[i]
  const norm=Math.hypot(...pooled)
  for(let j=0;j<384;j++)for(let i=0;i<3;i++)z[i]+=pooled[j]/norm*w[j*3+i]
  if(!z.every(Number.isFinite))throw Error('Nonfinite score')
  return z
 }
 return {logits, async pair(q,top){
  const ids=await embed(q)
  if(!ids||top.length!==2||new Set(top).size!==2||!top.every(k=>Object.hasOwn(sentences,k)))return []
  const values=[]
  for(const id of top){
   const z=await logits([...ids,...sentences[id]])
   const p=z.map(a=>1/z.reduce((s,x)=>s+Math.exp(x-a),0))
   values.push({id,yes:p[0],other:p[1],none:p[2]})
  }
  return values
 }}
}
export function choose(pair,policy){
 if(pair.length!==2)return {action:'defer',id:'skip'}
 const [a,b]=pair[0].yes>=pair[1].yes?pair:[pair[1],pair[0]]
 if(a.yes>=policy.cut && a.yes-b.yes>=policy.margin)return {action:'direct',id:a.id}
 if(Math.min(a.none,b.none)>=policy.stop)return {action:'stop',id:'skip'}
 return {action:'defer',id:'skip'}
}
