// These closed fields are constructed exclusively on the client. The model
// never supplies a filesystem path or a continuation token.
export const folders = new Map([['camera','DCIM/Camera'],['download','Download'],['documents','Documents']])
const names=new Map([
  ['recent','last 3 calendar days including today'],['today','today'],
  ['yesterday','yesterday'],['calendar','this week since Monday'],['all','all dates']
])
for(let i=1;i<=31;i++)names.set('days-'+i,i===1?'today':'last '+i+' calendar days including today')
for(let i=1;i<=100;i++)names.set('top-'+i,i===1?'newest file':'newest '+i)
export const periodName=k=>names.get(k)
const integer=(x,hi=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(x) && x>=0 && x<=hi
const digest=x=>typeof x==='string' && x.length===64 && Array.from(x).every(c=>'0123456789abcdef'.includes(c))
const exact=(obj,keys)=>obj && typeof obj==='object' && !Array.isArray(obj) &&
  Object.keys(obj).length===keys.length && keys.every(k=>Object.hasOwn(obj,k))
const validDate=x=>typeof x==='string' && x.length===10 && Number.isFinite(Date.parse(x)) &&
  new Date(x).toISOString().slice(0,10)===x
function localDate(zone,stamp) {
  const fmt=new Intl.DateTimeFormat('en-CA',{year:'numeric',month:'2-digit',day:'2-digit',timeZone:zone})
  const parts=Object.fromEntries(fmt.formatToParts(stamp).map(p=>[p.type,p.value]))
  return [parts.year,parts.month,parts.day].join('-')
}
function included(period,day,date) {
  const diff=(Date.parse(day)-Date.parse(date))/86400000
  if(period==='yesterday')return diff===1
  if(period==='all'||period.startsWith('top-'))return true
  const n=period==='today'?1:period==='recent'?3:period==='calendar'?
    (new Date(day).getUTCDay() || 7):Number(period.slice(5))
  return diff>=0 && diff<n
}
export function requestFor(plan) {
  const {folder,mode,period,offset=0,snapshot}=plan
  if(!folders.has(folder) || !names.has(period) || !['list','stats'].includes(mode) ||
     !integer(offset,19990) || offset%10 || (offset && (mode!=='list'||!digest(snapshot))))return
  return {op:'photo_inventory',path:folders.get(folder),query:mode,order:period,
    limit:'10',offset:String(offset),review:offset?snapshot:'start'}
}
export function title(args){
  const action=args.query==='stats'?'Count and total bytes':'List names, dates and sizes'
  const page=args.offset==='0'?'':' from item '+(Number(args.offset)+1)
  return 'Review photo search · '+args.path+'\n'+action+page+' · modified '+names.get(args.order)+
    '\nOne folder, no image contents. Results stay in this session.'
}
function clean(name) {
  if(typeof name!=='string'||!name.length||name.length>300||name.startsWith('.'))return false
  for(const c of name) {
    const n=c.codePointAt(0)
    if(c==='/'||n===96||n<32||(n>=127 && n<=159)||(n>=0x200b&&n<=0x200f)||
        (n>=0x2028&&n<=0x202e)||(n>=0x2060&&n<=0x206f)||n===0xfeff)return false
  }
  return true
}
function outOfOrder(a,b) {
  if(a.modified!==b.modified)return a.modified<b.modified
  return Buffer.compare(Buffer.from(a.name),Buffer.from(b.name))>=0
}
export function verifyPhotos(args,text,now=Date.now(),op='photo_inventory') {
  try {
    if(typeof text!=='string' || text.length>32768)return
    const d=JSON.parse(text)
    const offset=Number(args.offset)
    if(!exact(d,['op','path','query','order','offset','zone','day','count','bytes','snapshot','items']) ||
       d.op!==op||d.op!==args.op||d.path!==args.path||d.query!==args.query||
       d.order!==args.order||d.offset!==offset||!names.has(d.order)||!integer(d.count,20000)||
       !integer(d.bytes)||!digest(d.snapshot)||(!d.count && d.bytes)||
       (offset && (args.review!==d.snapshot || offset>=d.count))||
       (d.order.startsWith('top-') && d.count>Number(d.order.slice(4)))||
       !Array.isArray(d.items)||d.items.length!==(d.query.startsWith('stats')?0:Math.min(d.count-offset,10))||
       !validDate(d.day)||typeof d.zone!=='string'||!d.zone||d.zone.length>80||localDate(d.zone,now)!==d.day)return
    const seen=new Set()
    let sum=0,prev
    for(const item of d.items) {
      if(!exact(item,['name','date','modified','bytes'])||!validDate(item.date)||
        !clean(item.name)||seen.has(item.name)||!integer(item.bytes)||!Number.isSafeInteger(item.modified)||
        localDate(d.zone,item.modified)!==item.date||!included(d.order,d.day,item.date)||
        (prev && outOfOrder(prev,item)))return
      seen.add(item.name)
      sum+=item.bytes
      prev=item
    }
    if(sum>d.bytes||d.count===d.items.length && d.bytes!==sum)return
    return d
  } catch { return }
}
export const prefix='Photo check · '
function bytesText(value) {
  const units=['bytes','KiB','MiB','GiB','TiB']
  let n=value,i=0
  while(n>=1024 && i<units.length-1) { n/=1024; i++ }
  return value+' bytes'+(i>=2?' ('+n.toFixed(1)+' '+units[i]+')':'')
}
export function totals(d) {
  return (d.count===0?'No matching photos':d.count+(d.count===1?' photo':' photos'))+' · '+bytesText(d.bytes)
}
export function answerFor(d) {
  const list=[prefix+d.path+' · '+totals(d),
    'File modification dates · '+periodName(d.order)+' · '+d.zone+' · as of '+d.day]
  const tick=String.fromCharCode(96)
  if(d.items.length) {
    const last=d.offset+d.items.length
    if(d.count>10)list.push('Showing '+(d.offset+1)+'–'+last+' of '+d.count+', newest first.')
    for(const item of d.items)
      list.push(tick+item.name+tick+' · '+bytesText(item.bytes)+' · '+item.date)
    if(last<d.count)list.push('Say “next” for more.')
  }
  return list.join('\n')
}
export function problemFor(code,path) {
  const reasons=new Map([['missing','The folder is missing or a file moved.'],
    ['access','Android denied access. Check the Termux storage permission.'],
    ['oversize','The scan reached its 20,000-entry or size limit. No total is verified.'],
    ['changed','The folder or date changed. Start a new search for up-to-date results.'],
    ['timezone','The Android time zone was unavailable. Check the phone clock.']])
  return 'I couldn’t verify '+path+'. '+(reasons.get(code)||'The folder lookup was unavailable.')+
    (['oversize','changed'].includes(code)?'':' Check the folder and say “retry”.')
}
