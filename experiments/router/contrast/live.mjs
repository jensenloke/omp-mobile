import {all} from './paths.mjs'
import {verifiedValue} from '../capability/cap.mjs'
import {readSummary} from '../baseline/verified-read.js'
import {execFileSync} from 'node:child_process'
import fs from 'node:fs'
const q='Please check my battery level'
const runs=[]
for(const [k,f] of Object.entries(all)){
 const v=await f(q)
 if((v.route??v)!=='battery')throw Error(k)
}
for(let r=0;r<5;r++)for(let i=0;i<16;i++){
 const k=Object.keys(all)[(i+2*r)%16],s=performance.now(),v=await all[k](q)
 if((v.route??v)!=='battery')throw Error('route')
 const m=performance.now(),command='termux-battery-status'
 const raw=execFileSync(command,[],{encoding:'utf8',timeout:10000})
 if(!readSummary({command},raw,true)||!(JSON.parse(raw).temperature<40))throw Error('battery guard')
 if(v.field!==undefined&&(v.field!=='percentage'||verifiedValue(v,raw)===undefined))throw Error('missing field')
 runs.push({k,r,route:m-s,total:performance.now()-s})
 fs.writeFileSync('contrast/live.json',JSON.stringify(runs))
}
