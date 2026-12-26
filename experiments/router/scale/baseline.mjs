import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
import {loadMini,answer,originalConnect,connect} from '../../../src/readings.js'
process.env.OMP_CONNECT_KEY=fs.readFileSync('/probe-key','utf8').trim()
const prompts=JSON.parse(fs.readFileSync('choice/inputs.json'))
const mini=await loadMini('/lab')
for(const i of [3,4]){
 const b=JSON.parse(execFileSync('termux-battery-status',{timeout:15000}))
 if(!(b.temperature>0&&b.temperature<39&&b.percentage>20))throw Error('thermal guard')
 for(const m of ['regex','mini','hybrid','connect','original']){
  const start=performance.now()
  let r
  try{r=await answer(prompts[i],m==='original'?'connect':m,{mini,ask:m==='original'?originalConnect:connect})}
  catch(e){r={error:e.message}}
  const {text,...safe}=r
  console.log(JSON.stringify({i,m,...safe,ms:performance.now()-start}))
 }
}
