import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
import {load,route} from './engine.mjs'
const read=k=>JSON.parse(fs.readFileSync('candidate/'+k+'.json'))
const keys=['cross','jointrole','ranker','tagged'],M={},out={},expect={},Q=read('inputs'),L=read('locked')
const ctx={source:'user',standalone:true,pending:false,allowed:new Set(['battery','storage'])}
for(const k of keys){
 M[k]=await load(k)
 expect[k]=read(k).rows
 out[k]=[]
 for(const q of Q.slice(-5))await M[k](q)
}
const temp=[]
for(let i=0;i<320;i++){
 if(i%64===0){
  const t=JSON.parse(execFileSync('termux-battery-status',{timeout:12000})).temperature
  if(!(t>0&&t<40))throw Error('temperature')
  temp.push(t)
 }
 for(let j=0;j<4;j++){
  const k=keys[(i+j)%4],s=performance.now(),r=await M[k](Q[i]),a=route(r,L[k],ctx)
  out[k].push(performance.now()-s)
  if(a!==expect[k][i][0]||r.field!==expect[k][i][1])throw Error('replay mismatch '+i+' '+k)
 }
}
fs.writeFileSync('candidate/speed.json',JSON.stringify({temp,out}))
