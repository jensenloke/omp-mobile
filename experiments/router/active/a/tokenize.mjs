import fs from 'node:fs'
import {embed} from '../../candidate/words.mjs'
const ids=await Promise.all(JSON.parse(fs.readFileSync('active/a/train.json')).map(d=>embed(d.q)))
console.log(ids.length,Math.max(...ids.map(i=>i.length)))
fs.writeFileSync('active/a/ids.json',JSON.stringify(ids))
