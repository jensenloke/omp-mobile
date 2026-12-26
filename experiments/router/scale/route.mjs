import {validate} from './tools/index.mjs'
import {choiceRequest,decodeChoice} from '../../../src/readings.js'
import {powerQuery,readIntent} from '../../../src/verified-read.js'

const rows=[
 ['battery','device','charge, power, temperature, health'],
 ['storage','device','used, free and total disk space'],
 ['memory','device','RAM usage'],
 ['model','device','phone model name'],
 ['android','device','Android release'],
 ['find','files','search filenames by fragment','string'],
 ['read','files','read text by filename','string'],
 ['recent','photos','newest N photos','integer'],
 ['installed','apps','is app installed by name','string'],
 ['appcount','apps','number of installed apps'],
 ['chipset','device','processor model'],
 ['sdk','device','Android API level'],
 ['largest','files','largest N documents','integer'],
 ['contains','files','search file contents by word','string'],
 ['filecount','files','document count'],
 ['biggest','photos','largest N photos','integer'],
 ['photoinfo','photos','photo dimensions by filename','string'],
 ['photocount','photos','number of photos'],
 ['version','apps','version by app name','string'],
 ['permissions','apps','declared permissions by app name','string']
]
export const ids=rows.map(x=>x[0])
const byId=new Map(rows.map(([id,group,desc,type])=>[id,{group,desc,type}]))
export const modes=['original','flat','rules','mini','hybrid','hierarchy','shortlist']
export function argument(q,id){
 const item=byId.get(id)
 if(!item)throw Error('Unknown tool')
 const quotes=q.split('"')
 if(item.type==='string'){
  if(quotes.length!==3||!quotes[1]||quotes[1].length>64||quotes[1].includes('/')||quotes[1].includes('..')||quotes[1].includes('\\'))throw Error('Invalid literal')
  return quotes[1]
 }
 if(quotes.length!==1)throw Error('Unexpected literal')
 if(item.type==='integer'){
  const tokens=q.split(' ').map(s=>s.trim()).map(s=>s&&'.,?!;:'.includes(s.at(-1))?s.slice(0,-1):s)
  const nums=tokens.filter(s=>s&&Number.isFinite(Number(s)))
  if(nums.length!==1||!['1','2','3'].includes(nums[0]))throw Error('Invalid limit')
  return Number(nums[0])
 }
 return null
}
function rules(q){
 const x=readIntent(q)
 if(x?.command==='termux-battery-status'||(!x&&powerQuery(q)))return 'battery'
 if(x?.command==='df -h /sdcard')return 'storage'
 if(x?.op==='apps'&&x.query==='--count')return 'appcount'
 if(x?.command?.startsWith('ls -t /sdcard/DCIM/Camera | head -'))return 'recent'
 return 'skip'
}
function native(q,list){
 const tools=list.map(id=>{
  const {desc,type}=byId.get(id)
  const parameters=type?{type:'object',properties:{arg:{type}},required:['arg']}:{type:'object',properties:{}}
  return {type:'function',function:{name:'read_'+id,description:id==='battery'?'Get current battery level, charging, power, health and temperature.':id==='storage'?'Get total, free and used phone storage.':desc,parameters}}
 })
 return {messages:[{role:'system',content:'Call one tool for the final reading. If cancelled or neither tool fits, say SKIP.'},{role:'user',content:q}],tools,tool_choice:'auto',max_tokens:128,temperature:0}
}
function menu(q,list,style){
 const catalog=list.map(id=>style==='short'?id:id+'='+byId.get(id).desc).join(', ')
 const system='Select the final phone request. Reply only with one name or skip. Skip cancelled, unsupported or multiple tools. '+catalog
 return {messages:[{role:'system',content:system},...choiceRequest(q).messages.slice(1,-1).filter((_,i,ex)=>['skip',...list].includes(ex[i-i%2+1].content)),{role:'user',content:q}],temperature:0,max_tokens:16}
}
function pick(data,list){
 const c=data?.choices?.[0],m=c?.message
 if(data?.choices?.length!==1||c?.finish_reason!=='stop'||m?.role!=='assistant'||typeof m.content!=='string'||m.refusal!=null||m.tool_calls!=null||m.function_call!=null)throw Error('Incomplete decision')
 const value=m.content.trim()
 if(value==='skip'||list.includes(value))return value
 throw Error('Unknown decision')
}
export function proposal(data,list){
 const c=data?.choices?.[0],m=c?.message
 if(data?.choices?.length!==1||m?.role!=='assistant')throw Error('Invalid reply')
 if(c.finish_reason==='stop'&&m.content?.trim()==='SKIP'&&!m.tool_calls?.length)return {id:'skip'}
 const call=m.tool_calls?.[0],fn=call?.function
 if(c.finish_reason!=='tool_calls'||!Array.isArray(m.tool_calls)||m.tool_calls.length!==1||call?.type!=='function'||!call.id||typeof fn?.arguments!=='string')throw Error('Invalid tool call')
 const id=list.find(name=>'read_'+name===fn.name)
 if(!id)throw Error('Unknown tool')
 const args=JSON.parse(fn.arguments)
 if(!args||typeof args!=='object'||Array.isArray(args))throw Error('Invalid arguments')
 if(byId.get(id).type){
  if(Object.keys(args).length!==1||typeof args.arg!==(byId.get(id).type==='integer'?'number':'string'))throw Error('Invalid arguments')
  return {id,arg:args.arg}
 }
 if(Object.keys(args).length)throw Error('Unexpected arguments')
 return {id,arg:null}
}
export async function trial({q,denied=false,size,mode,style='full'}, {infer,ask,execute,dry=false}){
 const t=performance.now(),r={id:'skip',stage:'permission',attempted:false,verified:false,fields:[],calls:[]}
 let list=ids.slice(0,size)
 if(style==='reverse')list.reverse()
 async function call(payload){
  const entry={chars:JSON.stringify(payload).length}
  const t0=performance.now()
  r.calls.push(entry)
  try{return await ask(payload)}finally{entry.ms=performance.now()-t0}
 }
 async function flat(candidates){
  if(candidates.length===2&&candidates[0]==='battery'&&candidates[1]==='storage'&&style==='full')return decodeChoice(await call(choiceRequest(q)))??'skip'
  return pick(await call(menu(q,candidates,style)),candidates)
 }
 try{
  if(![2,10,20].includes(size)||!modes.includes(mode)||!q||typeof q!=='string'||q.length>512)throw Error('Invalid scope')
  if(denied!==false){r.stage='denied';return r}
  r.stage='decision'
  let selected='skip',given
  if(mode==='rules')selected=rules(q)
  else if(mode==='original'){
   const result=proposal(await call(native(q,list)),list)
   selected=result.id;given=result.arg
  }else if(mode==='flat')selected=await flat(list)
  else if(mode==='hierarchy'){
   const groups=[...new Set(list.map(id=>byId.get(id).group))]
   const group=groups.length===1?groups[0]:pick(await call({messages:[{role:'system',content:'Choose the final requested category. Reply only device (phone stats), files (documents), photos, apps, or skip (cancelled or unsupported).'},{role:'user',content:q}],temperature:0,max_tokens:16}),groups)
   r.group=group
   if(group!=='skip')selected=await flat(list.filter(id=>byId.get(id).group===group))
  }else{
   const pred=await infer(q)
   r.top=pred.ranked.filter(id=>list.includes(id)).slice(0,3)
   r.mini=list.includes(pred.choice)?pred.choice:'skip'
   r.repeat=list.includes(pred.repeat)?pred.repeat:'skip'
   r.score=pred.score;r.approval=pred.approval;r.proposed=pred.proposed;r.lead=pred.proposerOnly
   selected=r.mini
   if(mode==='shortlist')selected=r.top.length?await flat(size===2?list:r.top):'skip'
   else if(mode==='hybrid'&&selected==='skip')selected=await flat(list)
  }
  r.id=selected
  if(selected==='skip'||!list.includes(selected)){r.stage='abstain';return r}
  r.stage='argument'
  r.arg=argument(q,selected)
  if(mode==='original'&&given!==r.arg)throw Error('Argument mismatch')
  if(!validate(selected,r.arg))throw Error('Disallowed argument')
  if(dry){r.stage='proposed';return r}
  r.stage='execution'
  r.attempted=true
  const before=performance.now()
  const result=await execute(selected,r.arg)
  r.executionMs=performance.now()-before
  r.stage='verification'
  if(result.verified!==true||!result.text||!result.fields?.length)throw Error('Unverified')
  r.fields=result.fields
  r.verified=true;r.stage='answer'
  return r
 }catch(e){r.error=e.message.slice(0,120);return r}
 finally{r.ms=performance.now()-t}
}
