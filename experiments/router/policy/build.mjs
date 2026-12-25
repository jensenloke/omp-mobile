import {build,makeGate} from './gate.mjs'
import fs from 'node:fs'
import assert from 'node:assert/strict'
const spec=build(JSON.parse(fs.readFileSync('classifier/train.json')))
fs.writeFileSync('policy/spec.json',JSON.stringify(spec))
const gate=makeGate(spec),q='Please check my battery level',p=[.95,.04,.01],ctx={source:'user',standalone:true,pending:false,allowed:new Set(['battery'])}
assert.equal(gate(q,p,ctx).route,'battery')
for(const delta of [{source:'tool'},{source:'assistant'},{pending:true},{standalone:false},{allowed:new Set()}])assert.equal(gate(q,p,{...ctx,...delta}).route,'pass')
for(const bad of [null,[1,0,1],[NaN,0,1],[.899,.101,0]])assert.equal(gate(q,bad,ctx).route,'pass')
for(const bad of ['Do not '+q,q+' and reboot','"'+q+'"',q+'\n'+q])assert.equal(gate(bad,p,ctx).route,'pass')
console.log(spec.battery.length,spec.storage.length,spec.veto.length)
