// Opt-in, one standalone question. Never dispatch arbitrary model-supplied commands.
import fs from 'node:fs'
import {createHash} from 'node:crypto'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
import workbench from './workbench.js'
import {readIntent,readSummary,storageFields} from './verified-read.js'
import {powerQuery} from './verified-read.js'

const groups={battery:['percentage','status','plugged','health','temperature'],storage:['free','used','total']}
const commands={battery:'termux-battery-status',storage:'df -h /sdcard'}
const group=k=>Object.keys(groups).find(g=>g===k||groups[g].includes(k))
const tools=Object.keys(groups).map(g=>({type:'function',function:{
  name:'read_'+g,description:g==='battery'?'Get current battery level, charging, power, health and temperature.':'Get total, free and used phone storage.',
  parameters:{type:'object',properties:{}}
}}))
export function decode(body){
  const c=body?.choices?.[0], calls=c?.message?.tool_calls
  if(body?.choices?.length!==1||c.message?.role!=='assistant')throw Error('Malformed reply')
  if(c.finish_reason==='stop'&&!calls?.length&&c.message.content?.trim()==='SKIP')return null
  if(c.finish_reason!=='tool_calls'||!Array.isArray(calls)||calls.length!==1)throw Error('No verified decision')
  const call=calls[0],fn=call?.function
  if(call?.type!=='function'||typeof call.id!=='string'||!call.id||!tools.some(t=>t.function.name===fn?.name)||typeof fn.arguments!=='string')throw Error('Invalid call')
  const args=JSON.parse(fn.arguments)
  if(!args||typeof args!=='object'||Array.isArray(args)||Object.keys(args).length)throw Error('Invalid arguments')
  return fn.name.slice(5)
}
async function completion(payload){
  const token=process.env.OMP_CONNECT_KEY
  if(!token)throw Error('Missing OMP_CONNECT_KEY')
  const response=await fetch('http://127.0.0.1:8765/v1/chat/completions',{
    method:'POST',redirect:'error',signal:AbortSignal.timeout(120000),
    headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},
    body:JSON.stringify(payload)
  })
  if(!response.ok)throw Error('Connect HTTP '+response.status)
  return response.json()
}
// Keep PR #8's structured-tool path as a same-device research control.
export async function originalConnect(q){
  return decode(await completion({messages:[{role:'system',content:'Call one tool for the final reading. If cancelled or neither tool fits, say SKIP.'},{role:'user',content:q}],tools,tool_choice:'auto',max_tokens:128,temperature:0}))
}

// A decision enum is meaningful only in this opt-in two-read client.
// Never extract a command from prose, a truncated reply, a tool call or JSON.
export function decodeChoice(body){
  const c=body?.choices?.[0],m=c?.message
  if(!Array.isArray(body?.choices)||body.choices.length!==1||c?.finish_reason!=='stop'||
    m?.role!=='assistant'||m.tool_calls!=null||m.function_call!=null||m.refusal!=null||
    typeof m.content!=='string')throw Error('Incomplete decision')
  switch(m.content.trim()){
    case 'battery':return 'battery'
    case 'storage':return 'storage'
    case 'skip':return null
    default:throw Error('Unknown decision')
  }
}
const system='Select the final requested phone check. Reply only battery, storage or skip. Skip cancelled or unsupported requests.'
const examples=[['How much space have I used?','storage'],['Check the temperature. Never mind.','skip'],['Am I charging?','battery']].flatMap(([q,a])=>[{role:'user',content:q},{role:'assistant',content:a}])
export function choiceRequest(q){
  return {messages:[{role:'system',content:system},...examples.map(x=>({...x})),{role:'user',content:q}],temperature:0,max_tokens:16}
}
export async function connect(q){
  return decodeChoice(await completion(choiceRequest(q)))
}
export async function loadMini(root){
  if(!root)throw Error('Set OMP_ROUTER_DIR to the trusted router bundle')
  // Frozen research loaders resolve assets relative to the process directory.
  process.chdir(root)
  for(const line of fs.readFileSync(new URL('./readings.sha256',import.meta.url),'utf8').trim().split('\n')){
    const [hash,path]=line.split('  ')
    if(createHash('sha256').update(fs.readFileSync(path)).digest('hex')!==hash)throw Error('Bundle mismatch: '+path)
  }
  const mod=name=>import(pathToFileURL(resolve('active',name+'.mjs')).href)
  const {load,route}=await mod('engine'),{head}=await mod('flag'),{reviewer}=await mod('single')
  const lead=await load('lead'),flag=head('lead'),check=await reviewer('audit')
  const policy=JSON.parse(fs.readFileSync('rank/locked.json')).ranker
  const ctx={source:'user',standalone:true,pending:false,allowed:new Set(Object.keys(groups))}
  return async q=>{
    let r
    try{r=await lead(q)}catch(e){if(e.message==='invalid encoded input')return null;throw e}
    const g=route(r,policy,ctx)
    if(g==='pass'||group(r.field)!==g)return null
    const z=flag(r.x).z,p=z.map(x=>1/z.reduce((s,y)=>s+Math.exp(y-x),0))
    if(p[0]>=.9)return r.field
    if(p[2]+p[3]>=.8)return null
    return (await check(q,r)).probability>=.8?r.field:null
  }
}
export function makeReader(){
  let run
  workbench({on(){},registerTool(t){run=t.execute}})
  return async g=>{
    if(!Object.hasOwn(commands,g))throw Error('Forbidden read')
    const input={command:commands[g]},res=await run('read-only',input)
    const raw=res.content[0].text
    if(res.isError||!readSummary(input,raw,true))throw Error('Unverified tool result')
    if(g==='storage'){
      const {total,occupied,free}=storageFields(raw)
      return {free,used:occupied,total}
    }
    const b=JSON.parse(raw)
    const fields={percentage:b.percentage+'%'}
    if(Number.isFinite(b.temperature))fields.temperature=b.temperature+'°C'
    for(const k of ['status','health','plugged']){
      if(typeof b[k]==='string'&&b[k].length>0&&b[k].length<=32&&[...b[k]].every(c=>'ABCDEFGHIJKLMNOPQRSTUVWXYZ_'.includes(c)))fields[k]=b[k]
    }
    return fields
  }
}
export async function answer(q,mode,{mini,ask=connect,read=makeReader()}={}){
  if(typeof q!=='string'||!q.trim()||q.length>512||!['connect','regex','mini','hybrid'].includes(mode))throw Error('Invalid request')
  const start=performance.now()
  let choice,path=mode
  if(mode==='regex'){
    const a=readIntent(q)
    choice=Object.keys(commands).find(g=>commands[g]===a?.command)
    if(!a&&powerQuery(q))choice='battery'
  }else if(mode!=='connect'){choice=await mini(q);path='mini'}
  const decision=performance.now()-start
  if(mode==='connect'||(!choice&&mode==='hybrid')){path='connect';choice=await ask(q)}
  const before=performance.now()
  if(!choice)return {path,decision,fields:[],text:'No reading taken.'}
  const g=group(choice)
  if(!g)throw Error('Unknown reading')
  const result=await read(g)
  const fields=groups[g].filter(k=>(choice===g||choice===k)&&Object.hasOwn(result,k))
  if(!fields.length)throw Error('Missing reading')
  const text=fields.map(k=>g+' '+k+': '+result[k]).join('\n')
  return {path,decision,fields,text,readMs:performance.now()-before}
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
  try{
    const mini=await loadMini(process.env.OMP_ROUTER_DIR)
    const result=await answer(process.argv[2],'hybrid',{mini})
    console.log(result.text)
  }catch(e){console.error('Reading unavailable:',e.message);process.exitCode=1}
}
