// Videos, documents and audio. Local Qwen picks from closed lists. Everything
// after that choice is ordinary code: scope, questions, receipts and wording.
import {folders,requestFor,periodName,verifyPhotos} from './photo-evidence.js'
import {messageText} from './recovery.js'
import {planPrompt} from './daily-plan.js'

export const taskType='mobile-files-v1'
export const prefix='File check · '
export const plannerPrompt=`You route requests about files on this phone. Reply with one line only.
Reply "none" unless the person wants files counted, listed or sized on this phone now. Reading or opening a file, explanations, advice, quoted or imagined requests, other devices, total or free storage, battery, memory and screenshot text are all "none".
Reply "change" if they want files deleted, moved, renamed, copied, edited, sent or shared.
Otherwise reply with five words: TYPE ACTION FOLDER PERIOD NARROW
TYPE: photo video document audio unknown. unknown: no type said, or more than one type.
ACTION: count list unknown. count includes total size. list shows names. unknown: neither is clear.
FOLDER: camera download documents unknown. camera means DCIM. unknown: not said, or more than one folder.
PERIOD: all today yesterday recent calendar days-N top-N unknown. all: no time said. recent: recently. calendar: this week. days-N: last N days, N from 1 to 31. top-N: the newest N files, N from 1 to 100, for a number of files and not of days. unknown: any other time.
NARROW: all spreadsheet pdf other. all: every file of that type. Songs, clips and memos are types, not topics. spreadsheet and pdf are documents. other: only some of that type are wanted, chosen by topic, name, size, sender or format.
A "Previous:" line is the last file check. Then "next" means more of that list, "retry" means run it again, "recap" means a question about its result, "cancel" means drop it. A short answer to its question, or a changed detail, gets five words, keeping the other Previous words.
Examples:
how many pdfs arrived in downloads yesterday => document count download yesterday pdf
the 5 latest songs in documents => audio list documents top-5 all
show me the voice notes in documents => audio list documents all all
count the clips from my trip => video count unknown unknown other
bin the old recordings => change
how do I shrink a video => none`

// The daily planner prompt with one more label. Used only with the switch on.
export const filesPlanPrompt=planPrompt.replace('\nother = ',
  '\nfiles = count, list, size, delete, move or send video, document or audio files on this phone\nother = ')
export function picksFiles(raw) {
  try {
    const value=JSON.parse(raw)
    const list=Array.isArray(value) ? value : value?.labels
    return Array.isArray(list) && list.some(x=>x==='files'||x?.label==='files')
  } catch { return false }
}

const types={photo:'photos',video:'videos',document:'documents',audio:'audio files',
  spreadsheet:'spreadsheets',pdf:'PDF files'}
const singular={video:'video',document:'document',audio:'audio file',spreadsheet:'spreadsheet',pdf:'PDF file'}
const office=['.xls','.xlsx','.xlsm','.ods','.csv','.tsv','.numbers']
export const extensions={
  video:['.mp4','.m4v','.mov','.mkv','.webm','.3gp','.3g2','.avi','.mpg','.mpeg'],
  audio:['.mp3','.m4a','.aac','.wav','.ogg','.oga','.opus','.flac','.amr','.wma'],
  document:['.pdf','.doc','.docx','.odt','.rtf','.txt','.md','.ppt','.pptx','.odp','.pages',...office],
  spreadsheet:office,pdf:['.pdf']
}
const words={
  type:['photo','video','document','audio','unknown'],action:['count','list','unknown'],
  folder:['camera','download','documents','unknown'],narrow:['all','spreadsheet','pdf','other']
}
const followUps=['next','retry','recap','cancel']
const period=v=>v==='unknown'||Boolean(periodName(v))

export function parseReply(raw) {
  if(typeof raw!=='string'||raw.length>80)return
  const line=raw.trim()
  if(line==='none'||line==='change'||followUps.includes(line))return {word:line}
  const parts=line.split(' ')
  // The model sometimes repeats its last word. Nothing else extra is accepted.
  if(parts.length===6 && parts[5]===parts[4])parts.pop()
  if(parts.length!==5)return
  const [type,action,folder,when,narrow]=parts
  if(!words.type.includes(type)||!words.action.includes(action)||!words.folder.includes(folder)||
      !period(when)||!words.narrow.includes(narrow))return
  return {type,action,folder,period:when,narrow}
}
const line=q=>[q.type,q.action,q.folder,q.period,q.narrow].join(' ')
export function plannerQuery(text,previous) {
  const before=previous ? 'Previous: '+line(previous.q)+' ('+previous.phase+')\n' : ''
  return before+'Request: '+JSON.stringify(text)+'\nReply:'
}

const kindOf=q=>q.type==='document' && ['spreadsheet','pdf'].includes(q.narrow) ? q.narrow : q.type
export function argsFor(q,offset=0,snapshot) {
  if(!folders.has(q.folder)||!periodName(q.period)||!['count','list'].includes(q.action)||!extensions[kindOf(q)])return
  const mode=q.action==='count'?'stats':'list'
  const base=requestFor({folder:q.folder,mode,period:q.period,offset,snapshot})
  if(base)return {...base,op:'file_inventory',query:mode+'.'+kindOf(q)}
}
// The words of a narrower request are not something names and sizes can answer.
function limits(q) {
  const kind=kindOf(q)
  if(q.narrow!=='other' && !(q.type!=='document' && q.narrow!=='all'))return ''
  return 'I can’t pick files out by topic, name, size or sender. This covers all '+types[kind]+' in the folder.'
}
const matched=kind=>'Matched by name ending: '+extensions[kind].join(' ')
export function title(args,q) {
  const [mode,kind]=args.query.split('.')
  const page=args.offset==='0'?'':' from item '+(Number(args.offset)+1)
  return ['Review file search · '+args.path,
    (mode==='stats'?'Count and total bytes of ':'List names, dates and sizes of ')+types[kind]+page+
      ' · modified '+periodName(args.order),
    limits(q),'One folder, no subfolders. Contents are not read.'].filter(Boolean).join('\n')
}

export function verifyFiles(args,text,now=Date.now()) {
  const [mode,kind]=String(args.query).split('.')
  if(!['stats','list'].includes(mode)||!extensions[kind])return
  // Reuse the photo receipt checks, then check the type of every name.
  const d=verifyPhotos(args,text,now,'file_inventory')
  if(d && d.items.every(i=>{
    const name=i.name.toLowerCase()
    // A shortened, escaped name has lost its ending.
    return name.includes(' [escaped ') || extensions[kind].some(e=>name.endsWith(e))
  }))return d
}
function bytesText(value) {
  const units=['bytes','KiB','MiB','GiB','TiB']
  let n=value,i=0
  while(n>=1024 && i<units.length-1){n/=1024;i++}
  return value+' bytes'+(i>=2?' ('+n.toFixed(1)+' '+units[i]+')':'')
}
export function totals(d) {
  const kind=d.query.split('.')[1]
  return (d.count===0?'No matching '+types[kind]:d.count+' '+(d.count===1?singular[kind]:types[kind]))+
    ' · '+bytesText(d.bytes)
}
export function answerFor(d,q) {
  const [mode,kind]=d.query.split('.')
  const out=[prefix+d.path+' · '+totals(d),
    'File modification dates · '+periodName(d.order)+' · '+d.zone+' · as of '+d.day,
    matched(kind)+'. No subfolders, contents not read.']
  if(limits(q))out.push(limits(q))
  const tick=String.fromCharCode(96)
  if(mode==='list' && d.items.length) {
    const last=d.offset+d.items.length
    if(d.count>10)out.push('Showing '+(d.offset+1)+'–'+last+' of '+d.count+', newest first.')
    for(const i of d.items)out.push(tick+i.name+tick+' · '+bytesText(i.bytes)+' · '+i.date)
    if(last<d.count)out.push('Say “next” for more.')
  }
  return out.join('\n')
}
export function problemFor(code,path) {
  const reasons=new Map([['missing','The folder is missing or a file moved.'],
    ['access','Android denied access. Check the Termux storage permission.'],
    ['oversize','The scan reached its 20,000-entry or size limit. No total is verified.'],
    ['changed','The folder or date changed. Ask again for up-to-date results.'],
    ['timezone','The Android time zone was unavailable. Check the phone clock.']])
  return 'I couldn’t verify '+path+'. '+(reasons.get(code)||'The folder lookup was unavailable.')+
    (['oversize','changed'].includes(code)?'':' Check the folder and say “retry”.')
}

const phases=['ask','pending','complete','declined','failed','cancelled']
export const stateFor=(q,phase,more={})=>({version:1,at:Date.now(),phase,
  q:{type:q.type,action:q.action,folder:q.folder,period:q.period,narrow:q.narrow},...more})
// Only the previous turn on this branch. A stored request carries no permission.
export function fileState(ctx) {
  const branch=ctx?.sessionManager?.getBranch?.()||[]
  const at=branch.findLastIndex(e=>e.customType===taskType)
  const s=branch[at]?.data
  if(!s||s.version!==1||!phases.includes(s.phase)||!s.q||!words.type.includes(s.q.type)||
      !words.action.includes(s.q.action)||!words.folder.includes(s.q.folder)||!period(s.q.period)||
      !words.narrow.includes(s.q.narrow)||!Number.isSafeInteger(s.at)||s.at>Date.now()+10000||
      Date.now()-s.at>12*3600*1000||branch.slice(at+1).filter(e=>e.message?.role==='user').length>1)return
  if(s.phase!=='complete')return {phase:s.phase,q:s.q}
  // Recheck the original tool result before trusting a total or a page cursor.
  const rows=branch.filter(e=>e.message?.role==='toolResult' && e.message.toolCallId===s.id)
  const event=rows[0]?.message
  const args=argsFor(s.q,s.offset,s.token)
  const proof=typeof s.id==='string' && s.id && rows.length===1 && event.toolName==='workbench' &&
    event.isError===false && args &&
    verifyFiles(args,event.details?.fileInventory ? JSON.stringify(event.details.fileInventory) : messageText(event),s.at)
  return proof ? {phase:'complete',q:s.q,proof,id:s.id,at:s.at,offset:s.offset,token:s.token} : {phase:'paused',q:s.q}
}

const say=(answer,state)=>({kind:'say',answer,state})
const delegate={kind:'delegate'}
export const refusal='I can’t delete, move, rename, copy, edit or send files here. Nothing was changed.'
const questions=[
  ['type','Which type: photos, videos, documents or audio? One at a time.'],
  ['folder','Which folder: camera (DCIM/Camera), Downloads or Documents?'],
  ['action','Do you want the count and total size, or the list of names?'],
  ['period','Which dates: today, yesterday, last 3 days, this week, latest 5 or all?']
]
function proceed(q,offset,snapshot) {
  for(const [field,question] of questions)
    if(q[field]==='unknown')return say(question,stateFor(q,'ask'))
  if(q.type==='photo') {
    // The existing photo request, confirmation and receipt path.
    const mode=q.action==='count'?'stats':'list'
    const args=requestFor({folder:q.folder,mode,period:q.period})
    return {kind:'photos',dialogue:{kind:'photos',args,
      media:{version:1,at:Date.now(),mode,folder:q.folder,period:q.period,phase:'paused'}}}
  }
  const args=argsFor(q,offset,snapshot)
  if(!args)return say('I couldn’t form that check. No lookup ran.',stateFor(q,'cancelled'))
  return {kind:'read',args,q,state:stateFor(q,'pending')}
}
function follow(word,previous) {
  const {phase,q,proof:d}=previous
  const keep=()=>phase==='complete' ? stateFor(q,'complete',{at:previous.at,id:previous.id,
    offset:previous.offset,token:previous.token}) : stateFor(q,phase==='paused'?'pending':phase)
  if(word==='cancel')return say('Cancelled. No further actions will run.',stateFor(q,'cancelled'))
  if(phase==='declined'||phase==='cancelled')
    return say('That search was not approved, so nothing was read. Ask again to start a new check.',keep())
  if(phase==='ask')return proceed(q)
  if(word==='retry' && ['failed','complete'].includes(phase))return proceed(q)
  if(phase!=='complete')return say('That search has no verified result. Please ask again.',keep())
  const mode=d.query.split('.')[0]
  if(word==='next' && mode==='list' && d.offset+d.items.length<d.count)
    return proceed(q,d.offset+d.items.length,d.snapshot)
  const lead=word==='next' ? (mode==='list'?'End of the list. ':'That was a count only. ') : ''
  return say(prefix+lead+totals(d)+' in '+d.path+'. Checked '+periodName(d.order)+' · '+d.day+
    '. No new lookup.',keep())
}
// Pure policy. photoReady: the existing photo path already has its own exact request.
export function decide(reply,previous,photoReady=false) {
  if(!reply)return previous ? say('I couldn’t read that request. No lookup ran.') : delegate
  if(reply.word==='none')return delegate
  if(reply.word==='change')return say(refusal)
  if(reply.word)return previous ? follow(reply.word,previous) : delegate
  let q=reply
  // A short answer only fills the gaps of the question that was just asked.
  if(previous?.phase==='ask' && (q.type==='unknown' || ['unknown',q.type].includes(previous.q.type))) {
    q={...q}
    for(const key of ['type','action','folder','period'])if(q[key]==='unknown')q[key]=previous.q[key]
    if(q.period==='all' && previous.q.period!=='unknown')q.period=previous.q.period
    if(q.narrow==='all')q.narrow=previous.q.narrow
  }
  if(!previous && (q.type==='photo' || q.type==='unknown' && photoReady))return delegate
  return proceed(q)
}
