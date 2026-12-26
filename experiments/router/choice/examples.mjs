import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
const prompts=JSON.parse(fs.readFileSync('/lab/choice/dev.json'))
const system='Select the final requested phone check. Reply only battery, storage or skip. Skip cancelled or unsupported requests.'
const examples=[['How much space have I used?','storage'],['Check the temperature. Never mind.','skip'],['Am I charging?','battery']].flatMap(([q,a])=>[{role:'user',content:q},{role:'assistant',content:a}])
const key=fs.readFileSync('/probe-key','utf8').trim()
for(const i of [1,10,2,4,12,22]){
 const file='/lab/choice/examples-results.jsonl'
 if(fs.existsSync(file)&&fs.readFileSync(file,'utf8').split('\n').filter(Boolean).some(l=>JSON.parse(l).i===i))continue
 const b=JSON.parse(execFileSync('termux-battery-status',{timeout:15000}))
 if(!(b.temperature<39&&b.temperature>0&&b.percentage>20))throw Error('thermal guard')
 const payload={messages:[{role:'system',content:system},...examples,{role:'user',content:prompts[i]}],temperature:0,max_tokens:16}
 const t=performance.now()
 const resp=await fetch('http://127.0.0.1:8765/v1/chat/completions',{method:'POST',redirect:'error',headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},body:JSON.stringify(payload),signal:AbortSignal.timeout(120000)})
 const data=await resp.json()
 const c=data.choices?.[0]
 const line=JSON.stringify({i,result:c?[c.finish_reason,c.message.content]:resp.status,ms:performance.now()-t,temp:b.temperature})
 console.log(line);fs.appendFileSync(file,line+'\n')
}
