import {readFileSync,writeFileSync} from 'node:fs'
import {resolve} from 'node:path'
const path=resolve(process.argv[2])
const read=f=>JSON.parse(readFileSync(resolve(path,f)))
const model={...read('mixed.json'),vocab:read('vocabulary.json'),anchors:read('anchors.json')}
for(const [key,dir] of [['reviewer',process.argv[4]],['purpose',process.argv[5]]]){
  if(!dir)continue
  const other=file=>JSON.parse(readFileSync(resolve(dir,file)))
  model[key]={...other('mixed.json'),vocab:other('vocabulary.json')}
}
writeFileSync(process.argv[3], JSON.stringify(model)+'\n')
