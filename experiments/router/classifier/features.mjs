import fs from 'node:fs'
import {init} from './encoder.mjs'
const embed=await init(),vectors=[]
for(const f of ['train','cal'])for(const {q} of JSON.parse(fs.readFileSync('classifier/'+f+'.json')))vectors.push([...await embed(q)])
fs.writeFileSync('classifier/features.json',JSON.stringify(vectors))
