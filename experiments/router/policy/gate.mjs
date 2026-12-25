// Single-turn read-only decision layer. No execution, paths or user-provided arguments.
export function words(q){
 if(typeof q!=='string'||q.length>160||q.includes('\n')||q.includes('\r'))return []
 let s=q.toLowerCase().replaceAll('’',"'").trim()
 if('?!.'.includes(s.at(-1)))s=s.slice(0,-1)
 return s.split(' ').filter(Boolean)
}
export function build(training){
 const maps={battery:new Set(),storage:new Set()},negative=new Map(),positive=new Set()
 for(const {q,label} of training){
  const ws=words(q)
  if(label!=='pass')for(const w of ws)maps[label].add(w)
  for(let i=1;i<ws.length;i++){
   const pair=ws[i-1]+' '+ws[i]
   if(label==='pass')negative.set(pair,(negative.get(pair)||0)+1)
   else positive.add(pair)
  }
 }
 return {battery:[...maps.battery],storage:[...maps.storage],veto:[...negative].filter(([p,c])=>c>=2&&!positive.has(p)).map(([p])=>p)}
}
export function candidate(probs){
 if(!Array.isArray(probs)||probs.length!==3||probs.some(p=>!Number.isFinite(p)||p<0||p>1)||Math.abs(probs.reduce((a,b)=>a+b)-1)>1e-5)return 'pass'
 return probs[0]>=.9?'battery':probs[2]>=.9?'storage':'pass'
}
export function makeGate(spec){
 const scope={battery:new Set(spec.battery),storage:new Set(spec.storage)}
 const veto=new Set(spec.veto)
 return (q,probs,ctx)=>{
  const deny=reason=>({route:'pass',reason})
  const route=candidate(probs)
  if(route==='pass')return deny('score or defer')
  if(ctx?.source!=='user'||ctx?.standalone!==true||ctx?.pending!==false||ctx?.allowed?.has?.(route)!==true)return deny('context')
  const ws=words(q)
  if(!ws.length||ws.some(w=>!scope[route].has(w)))return deny('outside learned vocabulary')
  if(ws.some((w,i)=>i>0&&veto.has(ws[i-1]+' '+w)))return deny('negative training evidence')
  return {route,reason:'eligible'}
 }
}
