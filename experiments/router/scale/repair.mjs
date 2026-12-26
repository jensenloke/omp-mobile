// Precommitted prompt ablation, used only in the separate dev and confirmation runs.
// Construct demonstrations from training phrases, never from the user's text or logs.
import fs from 'node:fs'
const demos=Object.fromEntries(fs.readFileSync(new URL('./model/phrases.txt',import.meta.url),'utf8').trim().split('\n').map(line=>{
 const [tool,train]=line.split('|')
 return [tool,train.split(';')[0].replace('@','"Sample"').replace('#','2')]
}))
export function demonstrate(body,top){
 if(top.length!==3||new Set(top).size!==3||!top.every(k=>Object.hasOwn(demos,k)))throw Error('Incomplete shortlist')
 const examples=top.flatMap(k=>[{role:'user',content:'Show me '+demos[k]+'.'},{role:'assistant',content:k}])
 return {...body,messages:[body.messages[0],...examples,{role:'user',content:'Check the temperature. Never mind.'},{role:'assistant',content:'skip'},body.messages.at(-1)]}
}
