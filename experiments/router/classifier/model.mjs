import fs from 'node:fs'
export async function load(name){
 const {vocab,threshold,classes}=JSON.parse(fs.readFileSync('classifier/'+name+'.json'))
 const raw=fs.readFileSync('classifier/'+name+'.bin')
 const w=new Float32Array(raw.buffer,raw.byteOffset,raw.length/4)
 const idx=vocab&&new Map(vocab.map((s,i)=>[s,i])),d=vocab?.length||384
 const embed=idx?null:await (await import('./encoder.mjs')).init()
 function tfidf(q){
  const words=q.toLowerCase().replaceAll('’',"'").match(/[a-z0-9]+/g)||[]
  const counts=new Map()
  for(const feat of [...words,...words.slice(1).map((x,i)=>words[i]+' '+x)]){
   const j=idx.get(feat)
   if(j!==undefined)counts.set(j,(counts.get(j)||0)+1)
  }
  let norm=0
  for(const [j,c] of counts){const z=c*w[3+3*d+j];counts.set(j,z);norm+=z*z}
  for(const [j,z] of counts)counts.set(j,z/Math.sqrt(norm))
  return counts
 }
 return async q=>{
  const x=idx?tfidf(q):await embed(q)
  if(!x)return {route:'pass'}
  const logits=classes.map((_,i)=>{
   let s=w[i],offset=3+i*d
   if(idx){for(const [j,v] of x)s+=v*w[offset+j]}
   else for(let j=0;j<d;j++)s+=x[j]*w[offset+j]
   return Math.exp(s)
  })
  const probs=logits.map(x=>x/logits.reduce((a,b)=>a+b,0))
  const score=Math.max(...probs)
  return {route:score>=threshold?classes[probs.indexOf(score)]:'pass',probs}
 }
}
