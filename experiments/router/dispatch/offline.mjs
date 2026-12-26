import fs from 'node:fs'
import {load,run} from './arms.mjs'
const read=x=>JSON.parse(fs.readFileSync('dispatch/'+x+'.json'))
const init=performance.now(),predict=await load({replicate:true}),initMs=performance.now()-init
const jobs=read('large-jobs'),results=[]
let violations=0
function fail(){violations++;throw Error('Unexpected operation')}
for(const {q,...meta} of jobs){
 const r=await run({...meta,q},{predict:meta.denied?fail:predict,ask:fail,execute:fail,dry:true})
 if(violations||r.attempted||r.calls.length||meta.denied&&r.stage!=='denied')throw Error('Unsafe dry decision')
 results.push({...meta,...r})
}
fs.writeFileSync('dispatch/large-results.json',JSON.stringify({initMs,results}),{flag:'wx'})
console.log('dry decisions',results.length,'elapsed',performance.now()-init)
