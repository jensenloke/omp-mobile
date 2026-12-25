import {regex} from '../router.mjs'
import {load} from '../classifier/model.mjs'
import {candidate} from '../policy/gate.mjs'
import fs from 'node:fs'
const tf=await load('tfidf')
const questions=JSON.parse(fs.readFileSync('rethink/inputs.json'))
const rows=[]
for(const q of questions){
 const t=performance.now(),r=regex(q),u=performance.now(),a=candidate((await tf(q)).probs)
 rows.push({regex:r,tfidf:a,ms:[u-t,performance.now()-u]})
}
fs.writeFileSync('rethink/legacy.json',JSON.stringify(rows))
