import fs from 'node:fs'
import {embed} from '../../candidate/words.mjs'
const read=n=>JSON.parse(fs.readFileSync(n+'.json'))
const ids=await Promise.all(read('active/b/train').map(d=>embed(d.q)))
if(ids.some(x=>!x))throw Error('invalid tokens')
fs.writeFileSync('active/b/ids.json',JSON.stringify(ids))
fs.writeFileSync('active/b/names.json',JSON.stringify(read('candidate/names')))
