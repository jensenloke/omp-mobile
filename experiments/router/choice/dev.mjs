import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
import {decode} from '../../../src/readings.js'
const tools=['battery','storage'].map(g=>({type:'function',function:{
 name:'read_'+g,description:g==='battery'?'Get current battery level, charging, power, health and temperature.':'Get total, free and used phone storage.',
 parameters:{type:'object',properties:{}}
}}))
const system='Call one tool for the final reading. If cancelled or neither tool fits, say SKIP.'
const label='Classify the final request. Output only B for a live battery reading, S for a live storage reading, or N for cancelled, unclear, unrelated or mixed requests. Never answer the question.'
const qs=JSON.parse(fs.readFileSync('/lab/choice/dev.json'))
const key=fs.readFileSync('/probe-key','utf8').trim()
const tests=[[1,'two'],[1,'one'],[1,'label'],[10,'one'],[10,'two'],[10,'label'],[2,'two'],[2,'one'],[2,'label'],[4,'label'],[12,'label'],[22,'label']]
for(const [i,type] of tests){
 const file='/lab/choice/dev-results.jsonl'
 if(fs.existsSync(file)&&fs.readFileSync(file,'utf8').split('\n').filter(Boolean).some(l=>{const d=JSON.parse(l);return d.i===i&&d.type===type}))continue
 const b=JSON.parse(execFileSync('termux-battery-status',{timeout:15000}))
 if(!(b.temperature<39&&b.temperature>0&&b.percentage>20))throw Error('thermal guard')
 const payload={messages:[{role:'system',content:type==='label'?label:system},{role:'user',content:qs[i]}],temperature:0,max_tokens:type==='label'?16:128}
 if(type!=='label')Object.assign(payload,{tools:type==='one'?[tools[i===10?1:0]]:tools,tool_choice:'auto'})
 const t=performance.now()
 const resp=await fetch('http://127.0.0.1:8765/v1/chat/completions',{method:'POST',headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},body:JSON.stringify(payload),redirect:'error',signal:AbortSignal.timeout(120000)})
 const data=await resp.json()
 let result
 try{result=resp.ok?(type==='label'?[data.choices[0].finish_reason,data.choices[0].message.content]:decode(data)):'HTTP '+resp.status}catch(e){result=e.message}
 const line=JSON.stringify({i,type,result,ms:performance.now()-t,temp:b.temperature})
 console.log(line);fs.appendFileSync(file,line+'\n')
}
