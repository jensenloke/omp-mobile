import {verifiedEncoder} from '../../src/check-encoder.mjs'
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {once} from 'node:events'
const rows=JSON.parse(readFileSync(process.argv[2]))
const enc=await verifiedEncoder(resolve(process.argv[3]))
let ignored=0
for(const [text] of rows){
 const v=await enc(text)
 if(!v)ignored++
 if(!process.stdout.write(v?Buffer.from(v.buffer,v.byteOffset,v.byteLength):Buffer.alloc(384*4))) await once(process.stdout,'drain')
}
console.error({count:rows.length,zero:ignored})
