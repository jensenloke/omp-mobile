// Reuse the frozen chooser, permissions, literal binding, dispatch and result validation.
import {ids,modes as controls,trial} from '../scale/route.mjs'
import {demonstrate} from '../scale/repair.mjs'
import {choose,reviewer} from './review.mjs'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
import fs from 'node:fs'
export const modes=[...controls,'demonstrated','veto','tuned','adaptive']
const mod=path=>import(pathToFileURL(resolve(path)).href)
export async function load({replicate=false}={}){
 const {init}=await mod('selective/encoder.mjs'),{heads}=await mod('scale/model/infer.mjs')
 const embed=await init('model_qint8_arm64.onnx'),primary=heads(226),repeat=heads(473)
 const policy=JSON.parse(fs.readFileSync('dispatch/calibration.json'))
 const w=new Float32Array(Uint8Array.from(fs.readFileSync('scale/safety/gate.bin')).buffer)
 if(w.length!==64*386+1)throw Error('Invalid veto shape')
 const tuned=await reviewer(827),second=replicate?await reviewer(937):null
 function veto(x){
  let z=w.at(-1)
  for(let j=0;j<64;j++){
   let v=w[64*384+j]
   for(let k=0;k<384;k++)v+=w[384*j+k]*x[k]*8
   z+=Math.tanh(v)*w[64*385+j]
  }
  return 1/(1+Math.exp(-z))
 }
 return async(q,mode,size)=>{
  const x=await embed(q)
  const prior=x?{...primary(x),repeat:repeat(x).choice}:{ranked:[],choice:'skip',repeat:'skip',proposed:'skip',score:0}
  const rank=prior.ranked.filter(id=>ids.slice(0,size).includes(id))
  if(mode==='veto'){
   const gate=x?veto(x):0
   return {...prior,gate,choice:gate>=.999?prior.choice:'skip'}
  }
  if(!['tuned','adaptive','second'].includes(mode))return prior
  const seed=mode==='second'?937:827
  const pair=await (seed===827?tuned:second).pair(q,rank.slice(0,2))
  const decision=choose(pair,policy[seed].best.policy)
  return {...prior,old:prior.choice,pair,action:decision.action,choice:decision.id}
 }
}
export async function run(job,{predict,ask,execute,dry=false}){
 const {mode,size,q}=job
 if(!modes.includes(mode)&&!(mode==='second'&&dry))throw Error('Bad method')
 const start=performance.now()
 const notes={}
 let shortlist=[]
 const infer=async s=>{
  const t=performance.now(),pred=await predict(s,mode,size)
  notes.miniMs=performance.now()-t
  for(const k of ['gate','old','pair','action'])if(k in pred)notes[k]=pred[k]
  shortlist=pred.ranked.filter(id=>ids.slice(0,size).includes(id)).slice(0,3)
  return pred
 }
 const send=async body=>{
  if(mode==='demonstrated'&&shortlist.length===3){
   const modified=demonstrate(body,shortlist)
   notes.editedChars=JSON.stringify(modified).length
   return ask(modified)
  }
  return ask(body)
 }
 const base=controls.includes(mode)?mode:mode==='demonstrated'?'shortlist':'mini'
 const deps={infer,ask:send,execute,dry}
 let r=await trial({...job,mode:base},deps)
 if(mode==='adaptive' && r.stage==='abstain' && notes.action==='defer'){
  const {mini,repeat,lead,approval,score,top,proposed}=r
  r={...await trial({...job,mode:'flat'},deps),mini,repeat,lead,approval,score,top,proposed}
 }
 if(notes.editedChars&&r.calls.length===1)r.calls[0].chars=notes.editedChars
 return {...r,...notes,ms:performance.now()-start}
}
