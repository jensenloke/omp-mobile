import fs from 'node:fs'
import {heads,load} from './infer.mjs'
import assert from 'node:assert/strict'
const read=n=>JSON.parse(fs.readFileSync('scale/model/'+n+'.json','utf8'))
const vecs=n=>new Float32Array(Uint8Array.from(fs.readFileSync('scale/model/'+n+'.f32')).buffer)
const rows=read('dev'), x=vecs('dev'), labels=read('labels')
const smoke=await load()
for(const seed of [226,473]){
 const path='seed'+seed+'/'
 const py=vecs(path+'parity'),run=heads(seed),ref=read(path+'policy')
 const totals={right:0,wrong:0,denied:0,skip:0}
 let worst=0,exact=0,top3=0,live=0
 for(let j=0;j<rows.length;j++){
  const r=run(x.subarray(384*j,384*j+384),true),d=rows[j]
  assert.equal(r.parity.length,41)
  for(let i=0;i<41;i++)worst=Math.max(worst,Math.abs(r.parity[i]-py[j*41+i]))
  if(r.choice==='skip')totals.skip++
  else if(r.choice===d.target)totals.right++
  else {totals.wrong++;if(d.target==='skip')totals.denied++}
  assert.deepEqual([...r.ranked,'skip'].sort(),labels.slice().sort())
  if(d.target!=='skip'){live++;exact+=r.ranked[0]===d.target;top3+=r.ranked.slice(0,3).includes(d.target)}
  if(j%32===0){
   const out=await smoke(d.q)
   assert.equal(seed===226?out.choice:out.repeat,r.choice)
  }
 }
 assert.ok(worst<1e-4)
 for(const k in totals)assert.equal(totals[k],ref.review[k])
 console.log(JSON.stringify({seed,worst,totals,live,exact,top3}))
}
