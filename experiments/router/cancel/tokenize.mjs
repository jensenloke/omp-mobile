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


const read=n=>JSON.parse(fs.readFileSync('cancel/'+n+'.json'))
const names=await Promise.all(JSON.parse(fs.readFileSync('candidate/descriptions.json')).map(embed)),rows=read('train')
const ids=await Promise.all(rows.map(d=>embed(d.q)))
console.log(ids.length,Math.max(...ids.map(x=>x.length)))
fs.writeFileSync('cancel/ids.json',JSON.stringify(ids))
fs.writeFileSync('cancel/names.json',JSON.stringify(names))
