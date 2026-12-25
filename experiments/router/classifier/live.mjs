import {load} from './model.mjs'
import {regex,guarded,init} from '../router.mjs'
import {strict} from '../strict.mjs'
import {readSummary} from '../baseline/verified-read.js'
import {execFileSync} from 'node:child_process'
import fs from 'node:fs'
const q='Please check my battery level',semantic=await init()
const paths={regex,hybrid:q=>guarded(q,semantic),strict:q=>strict(q,semantic)}
for(const k of ['tfidf','mini']){
 const model=await load(k)
 paths[k]=async q=>(await model(q)).probs[0]>=.90?'battery':'pass'
}
for(const f of Object.values(paths))if(await f(q)!=='battery')throw Error('route')
const runs=[]
for(let r=0;r<5;r++)for(let i=0;i<5;i++){
 const k=Object.keys(paths)[(i+2*r)%5],s=performance.now()
 if(await paths[k](q)!=='battery')throw Error('route')
 const m=performance.now(),command='termux-battery-status'
 const raw=execFileSync(command,[],{encoding:'utf8',timeout:10000})
 if(!readSummary({command},raw,true)||!(JSON.parse(raw).temperature<40))throw Error('battery guard')
 runs.push({k,r,route:m-s,total:performance.now()-s})
 fs.writeFileSync('classifier/live.json',JSON.stringify(runs))
}
