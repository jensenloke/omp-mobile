import fs from 'node:fs'
import ort from 'onnxruntime-node'
export async function init(file){
 const vocab=new Map(fs.readFileSync('vocab.txt','utf8').split('\n').map((w,i)=>[w,i]))
 const session=await ort.InferenceSession.create(file,{intraOpNumThreads:2,interOpNumThreads:1})
 async function embed(q){
  const ids=[101]
  for(const word of q.toLowerCase().replaceAll('’',"'").match(/[a-z0-9]+|[^a-z0-9\s]/g)||[]){
   for(let i=0;i<word.length;){
    let j=word.length
    while(j>i&&!vocab.has((i?'##':'')+word.slice(i,j)))j--
    if(j===i)return null
    ids.push(vocab.get((i?'##':'')+word.slice(i,j))); i=j
   }
  }
  ids.push(102)
  if(ids.length>64)return null
  const tensor=a=>new ort.Tensor('int64',BigInt64Array.from(a,BigInt),[1,ids.length])
  const res=await session.run({input_ids:tensor(ids),attention_mask:tensor(ids.map(()=>1)),token_type_ids:tensor(ids.map(()=>0))})
  const data=res[session.outputNames[0]].data, v=new Float32Array(384)
  for(let i=0;i<data.length;i++)v[i%384]+=data[i]
  const norm=Math.hypot(...v)
  const a=v.map(x=>x/norm);a.tokens=data;return a
 }
 return embed;}
