import {paths} from './paths.mjs'
import {readSummary} from '../baseline/verified-read.js'
import {execFileSync} from 'node:child_process'
import fs from 'node:fs'
const q='Please check my battery level'
for(const f of Object.values(paths))if(await f(q)!=='battery')throw Error('route')
const runs=[]
for(let r=0;r<6;r++)for(let i=0;i<6;i++){
 const k=Object.keys(paths)[(i+r)%6],s=performance.now()
 if(await paths[k](q)!=='battery')throw Error('route')
 const m=performance.now(),command='termux-battery-status'
 const raw=execFileSync(command,[],{encoding:'utf8',timeout:10000})
 if(!readSummary({command},raw,true)||!(JSON.parse(raw).temperature<40))throw Error('battery guard')
 runs.push({k,r,route:m-s,total:performance.now()-s})
 fs.writeFileSync('policy/live.json',JSON.stringify(runs))
}
