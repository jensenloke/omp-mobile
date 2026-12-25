import {load,route} from './engine.mjs'
import {readSummary} from '../baseline/verified-read.js'
import {verifiedValue} from '../capability/cap.mjs'
import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
const q='Can you show my battery percentage now?'
const cfg=JSON.parse(fs.readFileSync('selective/locked.json')),models={}
const ctx={source:'user',pending:false,standalone:true,allowed:new Set(['battery','storage'])}
const keys=Object.keys(cfg)
for(const k of keys){
 const f=models[k]=await load(k),v=await f(q)
 if(route(v,cfg[k],ctx)!=='battery'||v.field!=='percentage')throw Error(k)
}
const runs=[]
for(let i=0;i<5;i++)for(let j=0;j<keys.length;j++){
 const k=keys[(i*3+j)%keys.length],s=performance.now(),v=await models[k](q)
 if(route(v,cfg[k],ctx)!=='battery'||v.field!=='percentage')throw Error(k)
 const m=performance.now(),command='termux-battery-status',raw=execFileSync(command,[],{encoding:'utf8',timeout:10000}),temp=JSON.parse(raw).temperature
 if(!(temp<40)||!readSummary({command},raw,true)||verifiedValue({route:'battery',field:v.field},raw)===undefined)throw Error('guard')
 runs.push({k,i,temp,total:performance.now()-s,route:m-s})
 fs.writeFileSync('selective/live.json',JSON.stringify(runs))
}
