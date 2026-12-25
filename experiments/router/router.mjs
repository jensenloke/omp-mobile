import fs from 'node:fs'
import ort from 'onnxruntime-node'
import {readIntent} from './baseline/verified-read.js'
import {powerQuery} from './power.mjs'
export function regex(q){
 const a=readIntent(q)
 return a ? a.command==='termux-battery-status'?'battery':a.command==='df -h /sdcard'?'storage':'other' :powerQuery(q)?'battery':'pass'
}
const examples={
 battery:['What is my battery level?', 'How much charge is left on my phone?', 'Show battery health','How full is my battery?', 'Battery percentage now', 'What is my remaining charge?', 'How hot is my battery?', 'Is the phone taking a charge?', 'Battery temp', 'Is the charger connected to USB power?', 'Is my phone charging?', 'Battery temperature now','Am I plugged in?', 'How much juice is left in my battery?'],
 storage:['How much free storage do I have?', 'Show disk usage','How many gigabytes are free?', 'Used space on my internal drive', 'What is my remaining storage capacity?', 'Free disk space', 'Show storage usage', 'Total space on my phone', 'How much storage have I used?','How much space is left on my device?', 'Available storage in GB','What is my phone storage capacity?'],
 pass:['How do I check the battery?', 'How can I show disk usage?', 'How do I see the remaining storage?', 'How do I check if my phone is charging?', 'What is a phone battery?', 'Why is my phone losing charge?', 'How long will the battery last?', 'Help me save power','Should I replace my battery?', 'Explain how charging works','How can I free up space?', 'Find my biggest files', 'Show memory usage','How much space did I have yesterday?', 'What is battery health?', 'How full is my cloud storage?', 'What is the battery level of my watch?']
}
export async function init(){
 const vocab=new Map(fs.readFileSync('vocab.txt','utf8').split('\n').map((w,i)=>[w,i]))
 const session=await ort.InferenceSession.create('model_qint8_arm64.onnx',{intraOpNumThreads:2,interOpNumThreads:1})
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
  return v.map(x=>x/norm)
 }
 // Reject unknown subjects and modifiers even when the nearest vector looks good.
 const words=q=>q.toLowerCase().replaceAll('’',"'").match(/[a-z0-9']+/g)||[]
 const shared="please can you tell me check show see what what's the my on this phone device is am i do how much left have now currently right at in of remaining still available got".split(' ')
 const scope=Object.fromEntries(['battery','storage'].map(k=>[k,new Set([...shared,...examples[k].flatMap(words)])]))
 const refs=[]
 for(const [name,qs] of Object.entries(examples)) for(const q of qs)refs.push([name,await embed(q)])
 return async q=>{
  if(q.length>160||/[^ -~’]/.test(q))return {route:'pass'}
  const v=await embed(q)
  if(!v)return {route:'pass'}
  const scores={battery:-1,storage:-1,pass:-1}
  for(const [name,w] of refs){
   let s=0;for(let i=0;i<v.length;i++)s+=v[i]*w[i]
   scores[name]=Math.max(scores[name],s)
  }
  const [first,second]=Object.keys(scores).sort((a,b)=>scores[b]-scores[a])
  const margin=scores[first]-scores[second]
  // Global exclusions only. The model never constructs an executable command.
  const blocked=!scope[first] || !words(q).every(w=>scope[first].has(w)) ||
    /[^a-zA-Z0-9 '’?.]|[?.].+\S/.test(q.trim())
  return {route:!blocked&&scores[first]>=.60&&margin>=.075?first:'pass',first,margin,scores,blocked}
 }
}

// This common policy also screens the legacy powerQuery matcher.
export async function guarded(q,semantic){
 if(/^(?:please )?(?:how (?:do|can|would|should) (?:i|we)|what(?: is|'s|’s) (?:a|an)|(?:show|tell) me how|teach me)\b/i.test(q.trim()))return 'pass'
 const raw=regex(q)
 if(raw==='other')return 'pass' // outside this experiment
 return raw==='pass'?(await semantic(q)).route:raw
}
