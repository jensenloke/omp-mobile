import {loadMini,answer,makeReader,connect,originalConnect} from '../../../src/readings.js'
import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
const dir='/lab/choice/',block=process.argv[2]
process.env.OMP_CONNECT_KEY=fs.readFileSync('/probe-key','utf8').trim()
const begin=performance.now(),mini=await loadMini('/lab')
console.log('model load',performance.now()-begin)
const execute=makeReader()
const prompts=JSON.parse(fs.readFileSync(dir+'inputs.json'))
const file=dir+'results.jsonl'
const done=new Set(fs.existsSync(file)?fs.readFileSync(file,'utf8').trim().split('\n').filter(Boolean).map(line=>{const x=JSON.parse(line);return x.i+'-'+x.mode}):[])
const modes=['connect','regex','mini','hybrid','original']
for(let i=+block*4;i<Math.min(prompts.length,+block*4+4);i++){
 const {temperature,percentage}=JSON.parse(execFileSync('termux-battery-status',{timeout:15000}))
 if(!(temperature>0&&temperature<39&&percentage>20))throw Error('thermal or charge guard')
 for(let j=0;j<5;j++){
  const mode=modes[(j+i)%5]
  if(done.has(i+'-'+mode))continue
  const start=performance.now()
  let r,attempted=null,inference=false
  try{r=await answer(prompts[i],mode==='original'?'connect':mode,{mini,ask:q=>{inference=true;return mode==='original'?originalConnect(q):connect(q)},read:g=>{attempted=g;return execute(g)}})}catch(e){r={error:e.message,path:'error',fields:[]}}
  const ms=performance.now()-start
  const {text,...trace}=r
  fs.appendFileSync(file,JSON.stringify({i,mode,ms,temperature,attempted,inference,...trace})+'\n')
  console.log(i,mode,Math.round(ms),r.path,r.fields.join(','),r.error||'',temperature)
 }
}
