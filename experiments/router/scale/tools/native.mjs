// The only live operations use the same fixed commands as the phone workbench.
import workbench from '../../../../src/workbench.js'
import {readSummary,storageFields} from '../../../../src/verified-read.js'

const commands={
  battery:'termux-battery-status', storage:'df -h /sdcard', memory:'free -h',
  model:'getprop ro.product.model', android:'getprop ro.build.version.release',
  chipset:'getprop ro.soc.model', sdk:'getprop ro.build.version.sdk'
}
export const isDevice=id=>typeof id==='string' && Object.hasOwn(commands,id)
let run
workbench({on(){},registerTool(t){run=t.execute}})

const digits=s=>s.length>0 && [...s].every(c=>'0123456789'.includes(c))
function amount(s){
  if(!s)return false
  const n=[...s].findIndex(c=>!'.0123456789'.includes(c))
  const number=n<0?s:s.slice(0,n)
  const parts=number.split('.')
  return parts.length<=2 && parts.every(digits) && Number.isFinite(Number(number)) &&
    (n<0 || ['B','K','M','G','T','Ki','Mi','Gi','Ti','KiB','MiB','GiB','TiB'].includes(s.slice(n)))
}
const words=s=>s.trim().replaceAll('\t',' ').split(' ').filter(Boolean)
function measurements(id,raw){
  if(!isDevice(id)||typeof raw!=='string')return
  if(id==='battery'||id==='storage'){
    if(!readSummary({command:commands[id]},raw,true))return
    if(id==='storage'){
      const {free,occupied,total,used}=storageFields(raw)
      if([free,occupied,total].every(amount)&&Number(used.slice(0,-1))<=100)return {free,used:occupied,total}
      return
    }
    const b=JSON.parse(raw), result={percentage:b.percentage+'%'}
    for(const k of ['status','plugged','health']){
      const value=b[k]
      if(typeof value==='string' && value.length>0 && value.length<=32 &&
         [...value].every(c=>'ABCDEFGHIJKLMNOPQRSTUVWXYZ_'.includes(c)))result[k]=value
    }
    if(Number.isFinite(b.temperature))result.temperature=b.temperature+'°C'
    return result
  }
  if(id==='memory'){
    const [header,line]=raw.trim().split('\n').map(words)
    if(line?.length!==7||line[0]!=='Mem:'||header.join(' ')!=='total used free shared buff/cache available'||
       !line.slice(1).every(amount))return
    return {memory:'RAM total '+line[1]+', used '+line[2]+', free '+line[3]+', available '+line[6]}
  }
  const value=raw.trim()
  if(id==='sdk')return digits(value)&&value.length<=3&&Number(value)>0?{sdk:value}:undefined
  if(id==='android')return value.length<=32&&value.split('.').every(digits)?{android:value}:undefined
  if(!value||value.length>64||['unknown','no output','unavailable'].includes(value.toLowerCase()))return
  if([...value].every(c=>'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_. -+'.includes(c)))return {[id]:value}
}

export async function device(id,reader=run){
  if(!isDevice(id))throw Error('Unknown device tool')
  const res=await reader('read-only',{command:commands[id]})
  const result=!res?.isError && measurements(id,res?.content?.[0]?.text)
  if(!result)throw Error('Unverified device result')
  const fields=Object.keys(result)
  const text=fields.map(k=>(id===k?id:id+' '+k)+': '+result[k]).join('\n')
  return {fields,text,verified:true}
}
