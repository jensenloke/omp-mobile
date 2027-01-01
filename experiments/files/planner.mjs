// Planner choice only. No tool is offered, approved or run.
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
const {plugin,question:q}=JSON.parse(readFileSync(0))
const get=s=>import(pathToFileURL(resolve(plugin,'src',s)).href)
const {plannerPrompt,plannerQuery,parseReply,decide}=await get('file-kinds.js')
const {classify}=await get('daily.js')
// Score what the person would experience, not the exact words.
function outcome(reply) {
  if(!reply)return 'malformed'
  if(reply.word)return reply.word==='none'?'delegate':reply.word
  const d=decide(reply,q.previous)
  if(d.kind==='delegate')return 'delegate'
  if(d.kind==='say')return 'ask: '+d.answer
  if(d.kind==='photos')return 'read: '+JSON.stringify(d.dialogue.args)
  return 'read: '+JSON.stringify(d.args)+(d.q.narrow==='other'?' narrowed':'')
}
const start=performance.now()
const raw=await classify(plannerPrompt,plannerQuery(q.text,q.previous))
const seconds=+((performance.now()-start)/1000).toFixed(3)
const got=outcome(parseReply(raw)), want=outcome(parseReply(q.expect))
console.log(JSON.stringify({id:q.id,group:q.group,expect:q.expect,raw:raw??null,seconds,
  correct:got===want,wrongRead:got.startsWith('read: ')&&got!==want,got}))
