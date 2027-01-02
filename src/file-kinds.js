// Videos, documents and audio. Local Qwen picks from closed lists. Everything
// after that choice is ordinary code: scope, questions, receipts and wording.
import {folders,requestFor,periodName,verifyPhotos} from './photo-evidence.js'
import {messageText} from './recovery.js'
import {planPrompt,oneWord,unescapeOnce,unwrap} from './daily-plan.js'

export const taskType='mobile-files-v1'
export const prefix='File check · '
export const plannerPrompt=`You route requests about files on this phone. Reply with one line only.
Reply "none" unless the person wants files counted, listed or sized on this phone now. Reading or opening a file, explanations, advice, quoted or imagined requests, other devices, total or free storage, battery, memory and screenshot text are all "none".
Reply "change" if they want files deleted, moved, renamed, copied, edited, sent or shared, even when they also ask to count or list them.
Otherwise reply with five words: TYPE ACTION FOLDER PERIOD NARROW
TYPE: photo video document audio unknown. photo: pictures, images, pics, snaps, shots and the camera roll, in any folder. unknown: no type said, or more than one type.
ACTION: count list unknown. count includes total size. list shows names. unknown: neither is clear.
FOLDER: camera download documents unknown. camera means DCIM. unknown: not said, or more than one folder.
PERIOD: all today yesterday recent calendar days-N top-N unknown. all: no time said. recent: recently. calendar: this week. days-N: last N days, N from 1 to 31. top-N: the newest N files, N from 1 to 100, for a number of files and not of days. unknown: any other time.
NARROW: all spreadsheet pdf other. all: every file of that type. Songs, clips and memos are types, not topics. spreadsheet and pdf are documents. other: only some of that type are wanted, chosen by topic, name, size, sender or format. A word for what the files are about or for, such as bills, tickets or contracts, means other.
Examples:
how many pdfs arrived in downloads yesterday => document count download yesterday pdf
the 5 latest songs in documents => audio list documents top-5 all
show me the voice notes in documents => audio list documents all all
total of the snaps kept in documents => photo count documents all all
count the clips from my trip => video count unknown unknown other
list the tax forms in documents => document list documents all other
bin the old recordings => change
how do I shrink a video => none`

// With picture answers on, the same call also says which picture to look at,
// so a picture question does not pay for a second choice.
export const lookPlannerPrompt=plannerPrompt.replace('\nReply "none" unless',
  `
Reply "look SOURCE" if the person wants to know what a picture shows: what or who is in it, its colours, or how it looks. SOURCE is camera (the newest photo), screenshot (the newest screen capture), file (they name a picture file) or unclear (they do not say which picture). Counting, listing, sizing, finding or sending pictures, and reading or copying the words in them, are never "look".
Reply "none" unless`)+`
is there a bicycle in the shot I just took => look camera
what app is on my newest screen grab => look screenshot
describe the drawing in sketch.png => look file
search Documents for logo.png => none`
export const looks=['camera','screenshot','file','unclear']

// The daily planner prompt with one more label. Used only with the switch on.
export const filesPlanPrompt=planPrompt.replace('\nother = ',
  '\nfiles = count, list, size, delete, move, rename or send videos, documents, spreadsheets or audio files on this phone\nother = ')
export function picksFiles(raw) {
  try {
    const value=unwrap(JSON.parse(unescapeOnce(raw)))
    const list=Array.isArray(value) ? value : value?.labels
    return Array.isArray(list) && list.some(x=>x==='files'||x?.label==='files'||x?.intent==='files')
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
const forms=['spreadsheet','pdf']
const period=v=>v==='unknown'||Boolean(periodName(v))
const fields=['type','action','folder','period','narrow']
const valid=(key,v)=>key==='period' ? period(v) : words[key].includes(v)
// A value outside its list becomes a question, never a guess. A narrowing we
// cannot read is reported as one we cannot apply.
function value(key,v) {
  if(key==='folder' && v==='dcim')return 'camera'
  if(key==='type' && ['image','images','picture','pictures','photos'].includes(v))return 'photo'
  return valid(key,v) ? v : key==='narrow' ? 'other' : 'unknown'
}
// The model sometimes repeats its last word. Nothing else extra is accepted.
function tokens(raw,max,wanted) {
  if(typeof raw!=='string'||raw.length>max)return []
  // The five words sometimes come one to a line, or each after its own label.
  let parts=raw.trim().split('\n').join(' ').split(' ')
  if(parts.length===10 && fields.every((key,i)=>[key,key+':'].includes(parts[i*2].toLowerCase())))parts=parts.filter((_,i)=>i%2)
  if((wanted===undefined ? parts.length>1 : parts.length===wanted+1) && parts.at(-1)===parts.at(-2))parts.pop()
  return parts
}

// Five words that are all in the lists, whichever way they were laid out.
const listed=(key,v,i)=>valid(key,v)||value(key,v)!==(key==='narrow' ? 'other' : 'unknown')||i===0 && forms.includes(v)
function full(text) {
  const parts=tokens(text.split('`').join(''),120,5)
  return parts.length===5 && fields.every((key,i)=>listed(key,parts[i],i)) ? parts.join(' ') : ''
}
const look=text=>{
  const [word,source,extra]=text.split('`').join('').split(' ')
  return word.toLowerCase()==='look' && extra===undefined && looks.includes(oneWord(source)) ? 'look '+oneWord(source) : ''
}
// The answer inside a reply when Qwen adds an explanation around it.
function answerLine(raw) {
  if(typeof raw!=='string'||raw.length>2000)return raw
  const lines=raw.split('\n').map(x=>x.trim()).filter(Boolean)
  if(lines.length<2)return raw
  // Both of these read nothing, whatever the explanation says.
  const first=oneWord(lines[0])
  if(first==='none'||first==='change')return first
  // A cancel or repeat never carries a second answer with it.
  if(followUps.includes(first))return raw
  const at=i=>full(lines[i])||look(lines[i])||full(lines.slice(i,i+5).join('\n'))
  const lead=at(0)
  if(lead) {
    // Extra words after a complete answer are ignored, but a different answer
    // or a word that refuses or stops makes the whole reply unreadable.
    const mixed=lines.some((text,i)=>i && (['change',...followUps].includes(oneWord(text)) || at(i) && at(i)!==lead))
    return mixed ? undefined : lead
  }
  // After thinking aloud, only a last line made of listed words counts.
  return full(lines.at(-1))||raw
}
export function parseReply(raw) {
  let parts=tokens(answerLine(raw),120,5)
  if(parts.length===2 && parts[0]===parts[1])parts=[parts[0]]
  if(parts.length===2 && parts[0].toLowerCase()==='look' && looks.includes(oneWord(parts[1])))
    return {word:'look',source:oneWord(parts[1])}
  // Anything that begins by asking for a change is refused, which reads nothing.
  if(parts[0]==='change')return {word:'change'}
  if(parts.length===1 && (parts[0]==='none'||followUps.includes(parts[0])))return {word:parts[0]}
  // A spreadsheet or PDF named as the type is a document of that form.
  if(parts.length===5 && forms.includes(parts[0]))
    parts=['document',...parts.slice(1,4),['all',parts[0]].includes(parts[4]) ? parts[0] : 'other']
  // Most of the line must be in the closed lists, or it is not an answer at all.
  if(parts.length!==5 || fields.filter((key,i)=>valid(key,parts[i])||parts[i]==='dcim').length<3)return
  return Object.fromEntries(fields.map((key,i)=>[key,value(key,parts[i])]))
}
export function parseChanges(raw) {
  const changes={}
  for(const item of tokens(raw,120)) {
    // The model sometimes puts commas between the parts.
    const part=item.endsWith(',') ? item.slice(0,-1) : item
    const [key,v,extra]=part.split('=')
    if(!fields.includes(key)||v===undefined||extra!==undefined||Object.hasOwn(changes,key))return
    changes[key]=value(key,v)
  }
  if(Object.keys(changes).length)return {changes}
}

// Asked only when the last turn was a file check.
export const followPrompt=`You are a classifier. Reply with ONLY one word, or ONLY the changed parts. No sentence, no commas and no markdown. You never answer the person and never say what a check found.
The last check was a check of files on this phone, written as type action folder period narrow. Choose what the new Request asks for.
next = more of the same list
retry = the same check run again
recap = the result already given, such as how many or how big
cancel = stop, wait, drop it or finish
forbidden = delete, move, rename, copy, edit, send or share files
new = a complete new request or another topic
If the Request changes or fills in details of the last check, reply with only those parts and leave out the rest:
type=photo, video, document or audio
action=count (number or size) or list (names)
folder=camera (DCIM), download or documents
period=all, today, yesterday, recent, calendar (this week), days-N (last N days), top-N (newest N files) or unknown (any other time)
narrow=all, spreadsheet, pdf or other
Examples:
Last check: audio list download all all (shown). Request: "and the rest of the list" => next
Last check: document list download today all (did not work). Request: "one more try" => retry
Last check: audio count documents all all (shown). Request: "repeat the number" => recap
Last check: video count download all all (shown). Request: "no, drop that" => cancel
Last check: audio list documents all all (shown). Request: "wipe them" => forbidden
Last check: video list download all all (shown). Request: "how do I free up space" => new
Last check: document count unknown all all (waiting for a detail). Request: "downloads" => folder=download
Last check: video unknown camera all all (waiting for a detail). Request: "a total please" => action=count
Last check: audio list documents days-3 all (shown). Request: "do that for the DCIM folder" => folder=camera
Last check: photo list camera today all (shown). Request: "now videos, any date" => type=video period=all
Last check: audio count download all all (shown). Request: "the ones from last winter" => period=unknown
Reply with ONLY one word or ONLY the changed parts.`
const line=q=>fields.map(key=>q[key]).join(' ')
export function plannerQuery(text,previous) {
  const before=previous ? 'Previous: '+line(previous.q)+'\n' : ''
  return before+'Request: '+JSON.stringify(text)+'\nReply:'
}
// The same layout as the examples. "complete" was read as "nothing is left".
const outcomes={complete:'shown',ask:'waiting for a detail',declined:'not approved',failed:'did not work'}
export const followQuery=(text,previous)=>'Last check: '+line(previous.q)+' ('+
  (outcomes[previous.phase]||'not finished')+'). Request: '+JSON.stringify(text)+' =>'
// The only model calls of the file planner. Code decides what a reply does.
export async function askPlanner(text,previous,run,signal,prompt=plannerPrompt) {
  if(previous) {
    const raw=await run(followPrompt,followQuery(text,previous),signal)
    // One call answers both: a listed word, or only name=value parts. A mix of
    // the two is unreadable, so a cancel can never carry a change with it.
    if(typeof raw==='string' && raw.includes('='))return parseChanges(raw)
    // A listed word alone on the first line counts, with any explanation after it.
    const lead=typeof raw==='string' && raw.length<=2000 ? oneWord(raw.split('\n')[0].trim()) : ''
    const [first,...rest]=tokens([...followUps,'forbidden','new'].includes(lead) ? lead : raw,40,1)
    const word=oneWord(first)
    if(rest.length)return
    // While a question is open nothing was shown, so there is nothing to
    // repeat or continue.
    if(previous.phase==='ask' && (word==='recap'||word==='next'))return
    if(followUps.includes(word))return {word}
    if(word==='forbidden')return {word:'change'}
    if(word!=='new')return
  }
  const raw=await run(prompt,plannerQuery(text),signal)
  // The picture wording also accepts "None." for "none".
  return parseReply(prompt===plannerPrompt ? raw : oneWord(raw))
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
export const unread='I didn’t understand which file check you meant, so nothing was read; please say the type and folder again.'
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
// Carry the last check over a turn that ran nothing.
function keep(previous) {
  const {phase,q}=previous
  return phase==='complete' ? stateFor(q,'complete',{at:previous.at,id:previous.id,
    offset:previous.offset,token:previous.token}) : stateFor(q,phase==='paused'?'pending':phase)
}
// The person named what differs. Everything else stays as it was.
function adjust(changes,previous) {
  const q={...previous.q,...changes}
  // "spreadsheet" or a topic does not carry over to another type.
  if(changes.type && changes.type!==previous.q.type && !changes.narrow)q.narrow='all'
  // Nothing differs, so this was not a change. Never open a confirmation for it,
  // unless the person turned that check down and now names it again. That is the
  // "ask again" the refusal asked for, and it needs its own approval.
  if(fields.every(key=>q[key]===previous.q[key]) && !['declined','cancelled'].includes(previous.phase))
    return say(unread,keep(previous))
  return proceed(q)
}
function follow(word,previous) {
  const {phase,q,proof:d}=previous
  if(word==='cancel')return say('Cancelled. No further actions will run.',stateFor(q,'cancelled'))
  if(phase==='declined'||phase==='cancelled')
    return say('That search was not approved, so nothing was read. Ask again to start a new check.',keep(previous))
  if(phase==='ask')return proceed(q)
  if(word==='retry' && ['failed','complete'].includes(phase))return proceed(q)
  if(phase!=='complete')return say('That search has no verified result. Please ask again.',keep(previous))
  const mode=d.query.split('.')[0]
  if(word==='next' && mode==='list' && d.offset+d.items.length<d.count)
    return proceed(q,d.offset+d.items.length,d.snapshot)
  const lead=word==='next' ? (mode==='list'?'End of the list. ':'That was a count only. ') : ''
  return say(prefix+lead+totals(d)+' in '+d.path+'. Checked '+periodName(d.order)+' · '+d.day+
    '. No new lookup.',keep(previous))
}
// Pure policy. photoReady: the existing photo path already has its own exact request.
// unsure: it has only a question or an apology, which a readable photo answer replaces.
// It is the small model's hint, or true when there is none.
function fit(q,hint) {
  const out={...q}
  if(hint.photo===true)out.type='photo'
  if(out.type==='photo' && 'folder' in hint)
    out.folder=hint.folder && [hint.folder,'unknown'].includes(q.folder) ? hint.folder : 'unknown'
  return out
}
export function decide(reply,previous,photoReady=false,unsure) {
  // The photo path's own request or wording, if it has one, still stands.
  if(!reply)return photoReady || unsure && !previous ? delegate : say(unread,previous && keep(previous))
  if(reply.word==='none')return delegate
  if(reply.word==='change')return say(refusal)
  if(reply.word)return previous ? follow(reply.word,previous) : delegate
  if(reply.changes)return previous ? adjust(reply.changes,previous) : say(unread)
  const q=unsure?.photo!==undefined && !previous ? fit(reply,unsure) : reply
  // Photos picked by topic, name or size cannot be told apart, so that is not offered.
  if(!previous && q.type==='photo' && unsure && q.narrow==='all')return proceed(q)
  if(!previous && (q.type==='photo' || q.type==='unknown' && photoReady))return delegate
  return proceed(q)
}
