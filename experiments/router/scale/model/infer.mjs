// One frozen MiniLM pass and two learned heads per seed. Run from lab root.
import fs from 'node:fs'
import {init} from '../../selective/encoder.mjs'
const read=n=>JSON.parse(fs.readFileSync(new URL(n+'.json',import.meta.url),'utf8'))
const labels=read('labels')
function mlp(file,n){
  const raw=fs.readFileSync(new URL(file+'.bin',import.meta.url))
  const data=new Float32Array(Uint8Array.from(raw).buffer)
  if(data.length!==96*385+n*97)throw Error('Unexpected head dimensions')
  return (x,selected=-1)=>{
    const h=new Float64Array(96)
    for(let j=0;j<h.length;j++){
      let v=data[96*384+j]
      for(let i=0;i<384;i++)v+=x[i]*8*data[j*384+i]
      h[j]=Math.tanh(v)
    }
    const rows=selected<0?Array.from({length:n},(_,i)=>i):[selected]
    return rows.map(k=>{
      let v=data[96*385+n*96+k]
      for(let j=0;j<96;j++)v+=h[j]*data[96*385+k*96+j]
      return v
    })
  }
}
export function heads(seed){
  const path='seed'+seed+'/'
  const propose=mlp(path+'proposer',21),check=mlp(path+'reviewer',20)
  const policy=read(path+'policy')
  return (x,parity=false)=>{
    const z=propose(x)
    const e=z.map(a=>Math.exp(a-Math.max(...z))),sum=e.reduce((s,a)=>s+a,0)
    const prob=e.map(a=>a/sum)
    const order=Array.from(prob.keys()).sort((a,b)=>prob[b]-prob[a]||a-b)
    const k=order[0],score=prob[k]
    const ranked=order.filter(j=>j!==20).map(j=>labels[j])
    const reviewed=k!==20&&score>=policy.review.cut
    const approval=reviewed?1/(1+Math.exp(-check(x,k)[0])):null
    const choice=reviewed&&approval>=policy.review.approval?labels[k]:'skip'
    const meta=parity?{parity:[...prob,...check(x).map(t=>1/(1+Math.exp(-t)))]}:{}
    return {choice,ranked,score,approval,reviewed,proposed:labels[k],proposerOnly:score>=policy.proposer.cut?labels[k]:'skip',...meta}
  }
}
export async function load(){
  const embed=await init('model_qint8_arm64.onnx'),primary=heads(226),repeat=heads(473)
  return async q=>{
    const x=await embed(q)
    if(!x)return {choice:'skip',score:0,ranked:[],repeat:'skip',approval:null,reviewed:false,proposed:'skip',proposerOnly:'skip'}
    return {...primary(x),repeat:repeat(x).choice}
  }
}
