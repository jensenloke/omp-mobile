// Dry prediction only. This script has no execution adapter.
import {predict,route} from './model.mjs'
const ctx={source:'user',pending:false,standalone:true,allowed:new Set(['battery','storage'])}
if(process.argv.length<3)throw Error('Supply a quoted question')
for(const question of process.argv.slice(2)){
 const v=await predict(question)
 const {probs,...out}=v||{}
 console.log(JSON.stringify({question,proposal:route(v,ctx,.994),...out}))
}
