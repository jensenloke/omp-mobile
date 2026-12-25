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
const ids=[]
for(const name of ['train','cal','val'])for(const {q} of JSON.parse(fs.readFileSync('selective/'+name+'.json')))ids.push(await embed(q))
console.log(ids.length,Math.max(...ids.map(a=>a.length)))
fs.writeFileSync('selective/ids.json',JSON.stringify(ids))
