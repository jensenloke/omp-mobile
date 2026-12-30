import {spawnSync} from 'node:child_process'
import {readFileSync} from 'node:fs'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
const [,,root,lab,...files]=process.argv
const {supportedLevel,directLevel}=await import(pathToFileURL(resolve(root,'src/level.js')))
for(const file of files) {
 const lines=readFileSync(file,'utf8').trimEnd().split('\n')
 if(lines[0].startsWith('id\t')) lines.shift()
 let n=0
 for(const line of lines) {
  n++
  const data=line.split('\t')
  const [id,group,label,text]=data.length===3 ? [String(n),...data] : data
  if(!text||data.length>4) throw Error('bad input '+n)
  const expected=['level','percentage'].includes(label)
  const supported=supportedLevel(text)
  let decision=false,model=null
  if(supported) {
   const r=spawnSync(process.execPath,[resolve(root,'src/daily-model.mjs'),resolve(lab)],{input:JSON.stringify({text}),timeout:14000,encoding:'utf8'})
   if(r.status!==0) throw Error('model unavailable')
   model=JSON.parse(r.stdout)
   if(!model.ready) throw Error('bad model')
   decision=directLevel(text,model)
  }
  console.log(JSON.stringify({file:file.split('/').at(-1),id,group,expected,supported,decision,model}))
 }
}
