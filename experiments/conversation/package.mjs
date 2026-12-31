import {readFileSync,writeFileSync} from 'node:fs'
import {resolve} from 'node:path'
const path=resolve(process.argv[2])
const read=f=>JSON.parse(readFileSync(resolve(path,f)))
const model={...read('mixed.json'),vocab:read('vocabulary.json'),anchors:read('anchors.json')}
for(const [key,dir] of [['reviewer',process.argv[4]],['purpose',process.argv[5]],
                       ['continuation',process.argv[7]],['navigation',process.argv[8]]]){
  if(!dir)continue
  const other=file=>JSON.parse(readFileSync(resolve(dir,file)))
  if(JSON.stringify(other('anchors.json'))!==JSON.stringify(model.anchors))
    throw Error('Mismatched location features')
  model[key]={...other('mixed.json'),vocab:other('vocabulary.json')}
  if(key==='navigation'){
    const {resume,...extra}=model[key].heads
    if(!resume || Object.keys(extra).length || !resume.labels.includes('cancel'))
      throw Error('Unexpected navigation model')
    model[key].heads={navigation:resume}
  }
}
if(process.argv[6]){
  const dir=resolve(process.argv[6])
  const calendar=file=>JSON.parse(readFileSync(resolve(dir,file)))
  const ref=calendar('mixed.json')
  const words=JSON.parse(readFileSync(resolve(process.argv[4],'sparse.json')))
  const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
  if(!ref.dense || !ref.sparse || words.dense || !words.sparse ||
     !same(calendar('vocabulary.json'),model.vocab) || !same(calendar('anchors.json'),model.anchors) ||
     !same(ref.heads.period.labels,model.heads.period.labels) ||
     !same(words.heads.applicability.labels,model.reviewer.heads.applicability.labels))
    throw Error('Incompatible feature or label order')
  model.heads.referencePeriod=ref.heads.period
  model.reviewer.wordCheck=words.heads.applicability
}
writeFileSync(process.argv[3], JSON.stringify(model)+'\n')
