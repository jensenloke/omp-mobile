import {paths,ctx} from '../policy/paths.mjs'
import {decide} from './cap.mjs'
import fs from 'node:fs'
const rows=JSON.parse(fs.readFileSync('capability/stress.json'))
for(const x of rows){
 for(const [k,f] of Object.entries(paths))x[k]=await f(x.q)
 const v=await decide(x.q,ctx)
 x.cap=v.route;x.predicted=v.field;x.reason=v.reason;x.label='pass'
}
fs.writeFileSync('capability/probes.json',JSON.stringify(rows))
console.log(rows.filter(x=>x.cap!=='pass').map(x=>x.q))
