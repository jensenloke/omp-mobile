// Stands in for OMP so converse.py can run on a host. The extension hooks,
// wrapper, guard and readers are real. The planner replies are scripted and
// the screen is a plain imitation of the picker.
import {appendFileSync,mkdirSync,readFileSync,writeFileSync} from 'node:fs'
import {spawnSync} from 'node:child_process'
import {join} from 'node:path'
import {pathToFileURL,fileURLToPath} from 'node:url'
import {createDaily} from '../src/daily.js'
import {withFileKinds} from '../src/files-turn.js'
import phoneOutput from '../src/phone-output.js'
import {filesPlanPrompt,followPrompt,changePrompt} from '../src/file-kinds.js'
import {requestFor} from '../src/photo-evidence.js'

const run=process.argv[2], agent=process.env.PI_CODING_AGENT_DIR
Object.assign(process.env,{OMP_MOBILE_PROFILE:'phone',OMP_MOBILE_FILES:'1'})
const replies=new Map(Object.entries({
  'How many films did my camera record today?':'video count camera today all',
  'And what are they called?':'video list camera today all',
  'Show me the invoices in Downloads, with how big each one is':'document list download all other',
  'more please':'next',
  'How much room do the spreadsheets in my Documents folder take?':'document count documents all spreadsheet',
  'Alright, total up the spreadsheets in Documents after all':'document count documents all spreadsheet',
  'Count my sound recordings for me':'audio count unknown all all',
  'the download one':'audio count download all all',
  'Wipe every video out of my Downloads':'change',
  'How many photos are in DCIM from today?':'photo count camera today all',
  'List the clips in my Documents folder':'video list documents all all'
}))

// What the short follow-up question and the changed-detail question answer.
const follow=new Map([['And what are they called?','adjust'],['more please','next'],
  ['the download one','adjust']])
const changes=new Map([['And what are they called?','action=list'],['the download one','folder=download']])

// The real guard, with its two fixed paths pointed at this run.
const guardPath=join(run,'guard-host.mjs')
writeFileSync(guardPath,readFileSync(join(run,'guard.js'),'utf8')
  .replace('/sdcard/.proof',join(run,'card/.proof'))
  .replace('/home/jensen/projects/phone-lab/.proof',join(run,'lab/.proof')))
const guard={}
;(await import(pathToFileURL(guardPath).href)).default({on:(n,f)=>{guard[n]=f}})

let input='', listener
const key=()=>new Promise(resolve=>{listener=resolve})
process.stdin.setRawMode(true)
process.stdin.on('data',d=>{
  const s=d.toString()
  if(listener){const f=listener;listener=undefined;return f(s)}
  input+=s
  if(input.includes('\r')){const text=input.split('\r')[0];input='';turn(text)}
})
async function select(title,rows,{signal}) {
  let at=0
  const draw=()=>process.stdout.write('\r\n'+title.replaceAll('\n','\r\n')+'\r\n'+
    rows.map((r,i)=>(i===at?'❯ ':'  ')+r).join('\r\n')+'\r\n')
  draw()
  const stopped=new Promise((_,no)=>signal.addEventListener('abort',()=>no(Error('expired'))))
  try {
    for(;;) {
      const s=await Promise.race([key(),stopped])
      if(s==='\x1b[B'){at=1;draw()}
      else if(s==='\r')return rows[at]
      else if(s==='\x1b')return
    }
  } finally {listener=undefined}
}

const branch=[], hooks={}
const ctx={hasUI:true,model:{provider:'phone',id:'qwen4-35b-a3b-32k'},signal:new AbortController().signal,
  ui:{select},sessionManager:{getBranch:()=>branch}}
const api={appendEntry:(customType,data)=>branch.push({customType,data}),
  on:(n,f)=>{(hooks[n]??=[]).push(f)}}
const fire=async(name,event)=>{
  let out
  for(const f of hooks[name]||[])out=await f(event,ctx)??out
  return out
}
let current
const daily=withFileKinds(api,planner=>{
  const inner=createDaily(api,()=>({ready:1,source:'abstain'}),planner)
  inner.inspect=()=>current.includes('photos') ? {kind:'photos',
    args:requestFor({folder:'camera',mode:'stats',period:'today'}),
    media:{version:1,at:Date.now(),mode:'stats',folder:'camera',period:'today',phase:'paused'}} : undefined
  return inner
},async(prompt)=>{
  const reply=replies.get(current)
  if(prompt===followPrompt)return follow.get(current)??'new'
  if(prompt===changePrompt)return changes.get(current)
  if(prompt!==filesPlanPrompt)return reply
  return reply==='none' ? '["other"]' : '["files"]'
},{lifetime:2000})
phoneOutput(api,daily)
await fire('session_start',{})

function read(args) {
  const code=`
import json,os,sys
sys.path.insert(0,sys.argv[1])
import file_inventory,photo_inventory
from datetime import datetime
reader=(photo_inventory if sys.argv[3].count('"photo_inventory"') else file_inventory).inventory
print(json.dumps(reader(json.loads(sys.argv[3]),clock=lambda:datetime.now().astimezone().astimezone(__import__("zoneinfo").ZoneInfo(sys.argv[4])),
    open_folder=lambda p:os.open(os.path.join(sys.argv[2],p),os.O_RDONLY|os.O_DIRECTORY))))
`
  const zone=Intl.DateTimeFormat().resolvedOptions().timeZone
  const r=spawnSync('python3',['-B','-c',code,fileURLToPath(new URL('../runtime',import.meta.url)),
    join(run,'card'),JSON.stringify(args),zone],{encoding:'utf8'})
  return r.stdout.trim()
}
let calls=0
async function turn(text) {
  current=text
  const user={role:'user',content:text}
  branch.push({message:user})
  const payload={model:ctx.model.id,messages:[user],tool_choice:'auto',tools:[{type:'function',function:{
    name:'workbench',parameters:{type:'object',properties:Object.fromEntries(
      ['op','path','query','order','limit','offset','review'].map(k=>[k,{type:'string'}]))}}}]}
  await fire('context',{messages:[user]})
  const sent=await fire('before_provider_request',{payload})
  if(sent?.tool_choice==='required') {
    const args=JSON.parse(sent.messages[0].content.split('arguments. ')[1])
    const call={toolName:'workbench',toolCallId:'call-'+ ++calls,input:args}
    if(!guard.tool_call(call)?.block && !(await fire('tool_call',call))?.block && daily.consume(call.toolCallId,args)) {
      const message={role:'toolResult',toolName:'workbench',toolCallId:call.toolCallId,isError:false,
        content:[{type:'text',text:read(args)}]}
      const change=await fire('tool_result',{...call,...message})
      branch.push({message:{...message,...change}})
    }
    await fire('before_provider_request',{payload})
  }
  const final=await fire('assistant_message',{message:{stopReason:'stop',content:[{type:'text',text:'OK'}]}})
  const reply={role:'assistant',stopReason:'stop',content:final?.content??[{type:'text',text:'(no replacement)'}]}
  branch.push({message:reply})
  mkdirSync(join(agent,'sessions'),{recursive:true})
  appendFileSync(join(agent,'sessions/s.jsonl'),JSON.stringify({type:'message',message:reply})+'\n')
  guard.agent_end()
}
