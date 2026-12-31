import {readFileSync,writeFileSync} from 'node:fs'
import {features,project} from '../../src/conversation-features.mjs'
const data=JSON.parse(readFileSync(process.argv[2]))
const anchors=JSON.parse(readFileSync('anchors.json'))
const review=['applicability','control','period','resume'].includes(process.argv[3])
const tally=new Map()
for (const [q] of data) {
 for(const key of features(q,anchors).keys.keys())tally.set(key,(tally.get(key)||0)+1)
}
const names=process.argv[3]==='period'?JSON.parse(readFileSync(process.argv[4])):
  Array.from(tally).filter(([k,v])=>v>=7).sort(([a,x],[b,y])=>y-x||(a<b?-1:1)).slice(0,9000).map(x=>x[0])
const mapping=new Map(names.map((s,i)=>[s,i]))
writeFileSync('vocabulary.json',JSON.stringify(names))
const rowptr=[0],values=[],columns=[],y=[]
for (const [q,...labels] of data) {
 const {keys,mentions}=features(q,anchors)
 const [intent,mode,folder]=labels
 let role=null
 if(mentions.length){
   const selected=mentions.indexOf(folder)
   role=selected===-1?'neither':mentions.length===1?'only':selected===0?'first':selected===1?'second':'neither'
   if(mentions.length>2)role='neither'
 }
 if(!review)labels.push(role)
 for(const [i,val] of project(keys,mapping)){columns.push(i);values.push(val)}
 rowptr.push(columns.length)
 y.push(labels)
}
for(const [file,blob] of Object.entries({values:new Float32Array(values),columns:new Int32Array(columns),rowptr:new Int32Array(rowptr)}))writeFileSync(file+'.bin',Buffer.from(blob.buffer))
writeFileSync('labels.json',JSON.stringify({names:review?[process.argv[3]]:['intent','mode','folder','period','role'],y,d:names.length}))
console.error({words:names.length,rows:data.length,used:columns.length})
