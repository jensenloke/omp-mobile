// One text turn via stdin. No tool, receipt, phone path, history or approval
// goes into MiniLM. Keep the pinned encoder isolated from the OMP process.
import {readFileSync} from 'node:fs'
import {verifiedEncoder} from './check-encoder.mjs'
import {decoder} from './conversation-infer.mjs'

async function run() {
  if(process.argv.length!==3 || !process.argv[2])return null
  const text=readFileSync(0,'utf8')
  if(!text.trim() || text.length>512)return null
  const model=JSON.parse(readFileSync(new URL('./conversation-weights.json',import.meta.url)))
  const score=decoder(model,{requireReviews:true})
  const embed=await verifiedEncoder(process.argv[2])
  const x=await embed(text)
  if(!x)return null
  return score(text,x)
}
process.stdout.write(JSON.stringify(await run().catch(()=>null))+'\n')
