import fs from 'node:fs'
import {strict} from './strict.mjs'
import {init,regex,guarded} from './router.mjs'
const semantic=await init()
const rows=[...JSON.parse(fs.readFileSync('results.json')).rows,...JSON.parse(fs.readFileSync('stress.json')).map(x=>({...x,label:'pass'}))]
const fresh={
battery:['How much charge is left in my phone?', 'Is my charger plugged in?', 'Check my battery temperature now', 'How much battery have I got remaining?', 'My battery level?', 'Can you show me my battery status?', 'How much juice is left on my phone?', 'What is the battery level of my device?', 'How close am I to a full charge?', 'Show the remaining charge please'],
storage:['How many gigabytes have I got free?', 'How much space do I have on my device?', 'Check my phone free space', 'What is my remaining storage?', 'Tell me my disk usage', 'How full is my internal storage?', 'Can you show me my available space?', 'How much storage is free on my phone?', 'Please check storage', 'How much space have I got remaining?'],
pass:['How do you check my battery level?', 'What is my battery made of?', 'Is my battery hot when charging?', 'What is a full charge?', 'Tell me how I check my charge level', 'How can I tell if my phone is charging?', 'What is my charger power?', 'What is the temperature of my charger?', 'Is my charger hot?', 'Why is my charge level low?', 'Show me how to see my free space', 'How much storage should I have?', 'What is my storage used for?', 'What is my USB storage capacity?', 'What is my storage device?', 'What is my drive type?', 'Can I charge my phone?', 'Check my battery next week', 'When was my phone plugged in?', 'How much charge was left at 8am?']}
for(const [label,qs] of Object.entries(fresh))for(const q of qs)rows.push({label,q,regex:regex(q),hybrid:await guarded(q,semantic)})
const times=[]
for(let i=0;i<4;i++)for(const row of rows){
 const t=performance.now()
 row.strict=await strict(row.q,semantic)
 if(i)times.push(performance.now()-t)
}
for(const part of [rows.slice(0,240),rows.slice(240,260),rows.slice(260)])for(const k of ['regex','hybrid','strict']){
 console.log(part.length,k,part.filter(x=>x[k]===x.label&&x.label!=='pass').length,part.filter(x=>x[k]!=='pass'&&x[k]!==x.label).map(x=>x.q))
}
fs.writeFileSync('comparison.json',JSON.stringify({rows,times},null,2))
