import fs from 'node:fs'
 const vocab=new Map(fs.readFileSync('vocab.txt','utf8').split('\n').map((w,i)=>[w,i]))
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
  return ids
}

const ids=[],tags=[],gold=process.argv.includes('--gold')
for(const name of gold?['test']:['train','cal','val'])for(const {q,mark,rival} of JSON.parse(fs.readFileSync('rank/'+name+'.json'))){
 const id=await embed(q);ids.push(id)
 async function bounds(pair){
 if(!pair)return [0,0]
 const [a,b]=pair,i=(await embed(q.slice(0,a))).length-1,part=(await embed(q.slice(a,b))).slice(1,-1)
 if(!part.length||part.some((v,j)=>id[i+j]!==v))throw Error(q)
 return [i,i+part.length]
 }
 tags.push(gold?[await bounds(mark),await bounds(rival)]:await bounds(mark))
}
console.log(ids.length,Math.max(...ids.map(a=>a.length)))
if(!gold)fs.writeFileSync('rank/ids.json',JSON.stringify(ids))
fs.writeFileSync(gold?'rank/gold.json':'rank/tags.json',JSON.stringify(tags))
