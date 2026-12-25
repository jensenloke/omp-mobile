import {fields,verifiedValue} from './cap.mjs'
import {execFileSync} from 'node:child_process'
const args={battery:['termux-battery-status'],storage:['df','-h','/sdcard']}
for(const route of Object.keys(fields)){
 const [cmd,...opts]=args[route],raw=execFileSync(cmd,opts,{encoding:'utf8',timeout:10000})
 for(const field of fields[route]){
  const value=verifiedValue({field,route},raw)
  console.log(field,value===undefined?'unavailable':'verified')
 }
}
