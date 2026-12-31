import {readFileSync,writeFileSync} from 'node:fs'
import {resolve} from 'node:path'
const path=resolve(process.argv[2])
const read=f=>JSON.parse(readFileSync(resolve(path,f)))
const model={...read('mixed.json'),vocab:read('vocabulary.json'),anchors:read('anchors.json')}
if(process.argv[4]){
  const other=file=>JSON.parse(readFileSync(resolve(process.argv[4],file)))
  model.reviewer={...other('mixed.json'),vocab:other('vocabulary.json')}
}
writeFileSync(process.argv[3], JSON.stringify(model)+'\n')
