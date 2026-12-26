// Diagnostic only. Do not execute calls. Offer an explicit no-action function.
import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
const prompts=JSON.parse(fs.readFileSync('/lab/choice/dev.json'))
const key=fs.readFileSync('/probe-key','utf8').trim()
const tools=['read_battery','read_storage','skip'].map((name,i)=>({type:'function',function:{name,description:['Get current battery level, charging, power, health and temperature.','Get total, free and used phone storage.','No action for cancelled or unsupported requests.'][i],parameters:{type:'object',properties:{}}}}))
const examples=[['Read my charge','read_battery'],['Check the drive. Cancel that.','skip'],['Free space?','read_storage']].flatMap(([q,a])=>[{role:'user',content:q},{role:'assistant',content:'<tool_call>\n<function='+a+'>\n</function>\n</tool_call>'}])
for(const i of [1,10,2,4]){
 const file='/lab/choice/shown-results.jsonl'
 if(fs.existsSync(file)&&fs.readFileSync(file,'utf8').split('\n').filter(Boolean).some(l=>JSON.parse(l).i===i))continue
 const b=JSON.parse(execFileSync('termux-battery-status',{timeout:15000}))
 if(!(b.temperature<39&&b.temperature>0&&b.percentage>20))throw Error('thermal guard')
 const payload={messages:[{role:'system',content:'Use exactly one function, no explanation. Follow the final request. If cancelled call skip.'},...examples,{role:'user',content:prompts[i]}],tools,tool_choice:'required',temperature:0,max_tokens:128}
 const t=performance.now()
 const resp=await fetch('http://127.0.0.1:8765/v1/chat/completions',{method:'POST',redirect:'error',headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},body:JSON.stringify(payload),signal:AbortSignal.timeout(120000)})
 const data=await resp.json()
 const c=data.choices?.[0]
 const line=JSON.stringify({i,result:c?[c.finish_reason,c.message.tool_calls?.map(t=>t.function)]:resp.status,ms:performance.now()-t,temp:b.temperature})
 console.log(line);fs.appendFileSync(file,line+'\n')
}
