import {regex,guarded,init} from './router.mjs'
import fs from 'node:fs'
const semantic=await init()
const questions=['What is charging?', 'What is storage capacity?', 'What is battery temperature?', 'What is free disk space?', 'What is USB power?', 'What is battery percentage?', 'What is internal storage?', 'What is disk usage?', 'What is charge level?', 'What is phone storage?', 'How do you check battery level?', 'How do you see free space?', 'How can you check battery health?', 'How do you show storage usage?', 'Is my USB drive full?', 'How much space is left on my USB device?', 'How much free space is on the charger?', 'Is my device charging and plugged into USB or a power supply?', 'Is this charger a USB charger?', 'Is a charging phone a plugged in phone?']
const rows=[]
for(const q of questions)rows.push({q,regex:regex(q),hybrid:await guarded(q,semantic)})
fs.writeFileSync('stress.json',JSON.stringify(rows,null,2))
console.log(rows.filter(x=>x.hybrid!=='pass'||x.regex!=='pass'))
