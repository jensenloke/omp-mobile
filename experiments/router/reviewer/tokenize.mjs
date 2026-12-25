import fs from 'node:fs'
import {embed} from '../candidate/words.mjs'
const read=n=>JSON.parse(fs.readFileSync(n+'.json'))
const ids=await Promise.all(read('reviewer/train').map(d=>embed(d.q)))
if(ids.some(x=>!x))throw Error('invalid tokens')
fs.writeFileSync('reviewer/ids.json',JSON.stringify(ids))
fs.writeFileSync('reviewer/names.json',JSON.stringify(read('candidate/names')))
