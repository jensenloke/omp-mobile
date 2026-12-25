import {load} from '../classifier/model.mjs'
import {regex,guarded,init} from '../router.mjs'
import {strict} from '../strict.mjs'
import {makeGate,candidate} from './gate.mjs'
import fs from 'node:fs'
const spec=JSON.parse(fs.readFileSync('policy/spec.json'))
export const gate=makeGate(spec),ctx={source:'user',pending:false,standalone:true,allowed:new Set(['battery','storage'])}
export const miniModel=await load('mini'),tf=await load('tfidf'),semantic=await init()
export const paths={regex,hybrid:q=>guarded(q,semantic),strict:q=>strict(q,semantic),tfidf:async q=>candidate((await tf(q)).probs),mini:async q=>candidate((await miniModel(q)).probs),policy:async q=>gate(q,(await miniModel(q)).probs,ctx).route}
