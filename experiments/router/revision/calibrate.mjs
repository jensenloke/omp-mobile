import {load} from './engine.mjs'
import {head} from './flag.mjs'
import fs from 'node:fs'
const read=k=>JSON.parse(fs.readFileSync(k+'.json'))
const old=read('candidate/ranker').rows
const qs=read('candidate/test').filter((x,i)=>['clean','typo'].includes(x.kind)&&old[i][0]!=='pass')
if(qs.length!==113)throw Error('calibration count')
const cuts={}
for(const k of ['intent','intent2','frozen']){
 const rank=await load(k==='frozen'?'ranker':k),score=head(k),a=[]
 for(const {q} of qs)a.push(score((await rank(q)).x).score)
 cuts[k]=a.sort((a,b)=>a-b)[Math.ceil(.9*(a.length-1))]
 console.log(k,cuts[k],a.filter(x=>x>cuts[k]).length)
}
fs.writeFileSync('revision/cuts.json',JSON.stringify(cuts))
