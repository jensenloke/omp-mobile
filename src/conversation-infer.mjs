import {features,project} from './conversation-features.mjs'

// Load only the data bundled with this release. The trained heads predict
// concepts. Policy, authority, evidence and all state live outside this module.
function headSet(model) {
  if (model.version!==1 || !Array.isArray(model.vocab)) throw Error('Conversation model mismatch')
  const vocab=new Map(model.vocab.map((s,i)=>[s,i]))
  const start=model.dense?384:0
  const heads=Object.entries(model.heads).map(([key,{weights,bias,scale,labels}])=>{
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
// Their output keys are fixed. Neither can replace a proposal or grant access.
export function decoder(model) {
  const propose=headSet(model)
  const reviews=[]
  let needsVector=model.dense
  for(const [group,key] of [[model.reviewer,'applicability'],[model.purpose,'control']]) {
    if(!group)continue
    if(Object.keys(group.heads).length!==1 || !Object.hasOwn(group.heads,key) || Object.hasOwn(model.heads,key))
      throw Error('Unexpected reviewer heads')
    needsVector ||= group.dense
    reviews.push([key,headSet(group)])
  }
  return (text,x)=>{
    if(needsVector && x?.length!==384)return null
    const {keys,amounts,mentions}=features(text,model.anchors)
    const scores=propose(keys,x)
    for(const [key,review] of reviews)scores[key]=review(keys,x)[key]
    return {...scores,amounts,mentions}
  }
}
