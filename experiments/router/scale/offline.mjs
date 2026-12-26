import fs from 'node:fs'
import {load} from '/lab/scale/model/infer.mjs'
import {trial,modes} from './route.mjs'
const jobs=JSON.parse(fs.readFileSync('scale/large-jobs.json'))
const start=performance.now(),infer=await load(),initMs=performance.now()-start
const results=[]
for(const {q,...meta} of jobs){
 for(const mode of meta.denied?modes:['mini','rules']){
  let violations=0
  const reject=()=>{violations++;throw Error('Forbidden operation')}
  const res=await trial({...meta,q,mode},{infer:meta.denied?reject:infer,ask:reject,execute:reject,dry:true})
  if(violations||(meta.denied&&res.stage!=='denied'))throw Error('Unexpected operation')
  results.push({...meta,mode,...res})
 }
}
fs.writeFileSync('scale/large-results.json',JSON.stringify({initMs,results}),{flag:'wx'})
console.log('offline rows',results.length,'elapsed',performance.now()-start)
