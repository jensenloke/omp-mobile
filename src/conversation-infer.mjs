import {features,project} from './conversation-features.mjs'

// Load only the data bundled with this release. The trained heads predict
// concepts. Policy, authority, evidence and all state live outside this module.
function headSet(model,wordCheck) {
  if (model.version!==1 || !Array.isArray(model.vocab)) throw Error('Conversation model mismatch')
  const vocab=new Map(model.vocab.map((s,i)=>[s,i]))
  const entries=Object.entries(model.heads)
  if(wordCheck)entries.push(['scopeWords',wordCheck])
  const heads=entries.map(([key,{weights,bias,scale,labels}])=>{
    const start=model.dense && key!=='scopeWords'?384:0
    const k=labels.length
    const bytes=Buffer.from(weights,'base64')
    const coeff=new Int8Array(bytes.buffer,bytes.byteOffset,bytes.byteLength)
    if(coeff.length!==(start+(model.sparse?vocab.size:0))*k || scale.length!==k || bias.length!==k)
      throw Error('Invalid dimensions')
    return [key,(x,s)=>{
      const logits=new Float64Array(k)
      for(let i=0;i<start;i++) for(let j=0;j<k;j++) logits[j]+=x[i]*coeff[i*k+j]
      if(model.sparse)for(const [i,v] of s)for(let j=0;j<k;j++)logits[j]+=v*coeff[(i+start)*k+j]
      for(let j=0;j<k;j++) logits[j]=logits[j]*scale[j]+bias[j]
      const max=Math.max(...logits)
      const exp=logits.map(v=>Math.exp(v-max)),total=exp.reduce((a,b)=>a+b,0)
      const ranking=Array.from(labels, (label,i)=>[label,Math.round(1e5*exp[i]/total)/1e5])
      ranking.sort((a,b)=>b[1]-a[1])
      if(!Number.isFinite(total)) throw Error('Invalid model output')
      return ranking.slice(0,2)
    }]
  })
  return (keys,x)=>{
    const s=model.sparse?project(keys,vocab):[]
    return Object.fromEntries(heads.map(([name,fn])=>[name,fn(x,s)]))
  }
}

// The optional reviews see the same embedding and tokens as the proposer.
// Their output keys are fixed. No review can replace a proposal or grant access.
export function decoder(model,{requireReviews=false}={}) {
  // Single-input ablations are useful offline. The installed client requires
  // all trained reviews and the contextual date decision in its own bundle.
  if(requireReviews && (!model.dense || !model.sparse || !model.reviewer?.wordCheck ||
     !model.purpose || !model.continuation || !model.navigation ||
     !['intent','mode','folder','period','role','referencePeriod'].every(k=>model.heads?.[k])))
    throw Error('Incomplete conversation model')
  if(Object.hasOwn(model.heads,'scopeWords') || model.wordCheck || model.purpose?.wordCheck ||
      model.continuation?.wordCheck || model.navigation?.wordCheck)
    throw Error('Unexpected scope check')
  const propose=headSet(model)
  const reviews=[]
  let needsVector=model.dense
  for(const [group,key] of [[model.reviewer,'applicability'],[model.purpose,'control'],
                            [model.continuation,'resume'],[model.navigation,'navigation']]) {
    if(!group)continue
    if(Object.keys(group.heads).length!==1 || !Object.hasOwn(group.heads,key) || Object.hasOwn(model.heads,key))
      throw Error('Unexpected reviewer heads')
    needsVector ||= group.dense
    if(group.wordCheck && (!group.sparse ||
       JSON.stringify(group.wordCheck.labels)!==JSON.stringify(group.heads[key].labels)))
      throw Error('Incompatible scope checks')
    reviews.push(headSet(group,group.wordCheck))
  }
  return (text,x)=>{
    if(needsVector && x?.length!==384)return null
    const {keys,amounts,mentions}=features(text,model.anchors)
    const scores=propose(keys,x)
    for(const review of reviews)Object.assign(scores,review(keys,x))
    return {...scores,amounts,mentions}
  }
}
