// The model supplies concepts only. Permissions, paths, date interpretation,
// evidence and continuation all belong to this client.
import {spawnSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
import {messageText} from './recovery.js'
import {supportedLevel} from './level.js'
import {folders,requestFor,periodName,verifyPhotos,totals,prefix,title} from './photo-evidence.js'

const model=fileURLToPath(new URL('./conversation-model.mjs',import.meta.url))
const bundle='/data/data/com.termux/files/home/router-lab-v1'
export const visualLimit='The model supports images, but this phone connection doesn’t accept them yet (text-only). I can read English text in the newest screenshot if you ask and approve. No live reading was taken.'
const attribution='I can check total and available RAM, but I can’t see a reliable breakdown by app here. A single total can’t identify the cause. Check Android Settings → Developer options → Memory for app usage, if available.'
export const explain='The model supports images, but this connection is text-only for now. With your permission I can count photos or list names, sizes and file modification dates in one folder. I show the folder and date range for you to confirm first. I can’t see image contents here. No lookup ran.'
const cancelled='Cancelled. No further actions will run.'
export const declined='Photo search declined. I didn’t read the folder. Ask again to start a new check.'
const orphan='No active photo request. What should I check, and for which dates?'
const uncertain='I’m unsure what you want me to check. Please specify the type of file, folder and dates. No lookup ran.'
const noPhoto='I can count or list image files in one folder. I couldn’t verify that you wanted a photo check on this phone. No lookup ran.'
const chooseCheck='I couldn’t tell which phone check you wanted to keep. Use /phone menu to choose one. No lookup ran.'
const oneFolder='I can check one folder on this phone, without subfolders. Choose DCIM/Camera, Downloads or Documents and tell me what to count or list. No lookup ran.'
const timeQuestion='Which period should I use for the photos? Try “today”, “yesterday”, “last 3 days”, “latest 5” or “all”. Dates use file modification time.'
function predict(text) {
  const r=spawnSync('/home/jensen/.local/bin/node',[model,bundle],{cwd:'/',encoding:'utf8',input:text,timeout:5500,maxBuffer:4096})
  return r.status===0 ? JSON.parse(r.stdout) : undefined
}

export function mediaState(ctx) {
  // Only the last mobile task on this branch may be continued. Confirmations
  // and in-flight operations are deliberately never reconstructed.
  const branch=ctx?.sessionManager?.getBranch?.()||[]
  const entry=branch.findLast(e=>e.customType==='mobile-task-v1')
  const data=entry?.data
  const c=data?.media
  if(!c || c.version!==1 || (!(c.phase==='what'&&c.mode===null) && !['list','stats'].includes(c.mode)) ||
      ![...folders.keys(),null].includes(c.folder)||!(c.period===null || periodName(c.period)) ||
      !['where','when','what','failed','declined','complete','paused'].includes(c.phase) ||
      !Number.isSafeInteger(c.at)||c.at>Date.now()+10000 || Date.now()-c.at>12*3600*1000)return
  const tail=branch.slice(branch.lastIndexOf(entry)+1)
  if(tail.filter(e=>e.message?.role==='user').length>1)return
  const scope={mode:c.mode,folder:c.folder,period:c.period,phase:c.phase}
  if(data.inFlight!==false || c.phase==='paused')return {...scope,phase:'paused'}
  if(c.phase!=='complete')return scope
  if(!c.id || typeof c.id!=='string' || data.ids?.length!==1 || data.ids[0]!==c.id ||
      data.done?.length!==1 || data.done[0]!=='photos')return {...scope,phase:'paused'}
  // Recheck the original tool result. Never trust a previous assistant answer
  // or an unverified task checkpoint to provide a total or page cursor.
  const rows=branch.filter(e=>e.message?.role==='toolResult' && e.message.toolCallId===c.id)
  const event=rows[0]?.message
  const args=requestFor({...scope,offset:c.offset,snapshot:c.token})
  const proof=rows.length===1 && event.toolName==='workbench' && event.isError===false && args &&
    verifyPhotos(args,event.details?.photoInventory ? JSON.stringify(event.details.photoInventory) : messageText(event),c.at)
  if(!proof)return {...scope,phase:'paused'}
  return {...scope,proof,id:c.id,at:c.at}
}
const asState=(p,phase,more={})=>({version:1,at:Date.now(),mode:p.mode,folder:p.folder||null,period:p.period||null,phase,...more})
export function completedMedia(p,d,id,at=Date.now()) {
  return asState(p,'complete',{at,id,offset:d.offset,token:d.offset?d.snapshot:'start'})
}
const say=(kind,answer,media)=>({kind,answer,media})
// A photo request the small model could not settle. Qwen may read it once more
// from closed lists. If that settles nothing, this answer stands.
const unsure=d=>({...d,unsure:true})
function plan(p) {
  if(!p.mode) {
    const detail=[folders.get(p.folder),periodName(p.period)].filter(Boolean).join(' · ')
    return say('what','Do you want photo names and sizes, or just the count and total size? Reply “names” or “just statistics”.'+
      (detail?'\n'+detail:''),asState({...p,mode:null},'what'))
  }
  if(!p.period)return say('when',timeQuestion,asState(p,'when'))
  if(!p.folder) {
    const output=p.mode==='stats'?'count and total size':'list of names and sizes'
    return say('where','Which folder should I use for the photo '+output+'? DCIM/Camera, Downloads or Documents?\nI’ll use file modification dates · '+periodName(p.period)+'.',asState(p,'where'))
  }
  const args=requestFor(p)
  if(!args)return say('clarify',uncertain)
  return {kind:'photos',args,media:asState(p,'paused')}
}
function periodOf(key,amounts) {
  if(!Array.isArray(amounts)||amounts.length>1)return null
  if(['days','top'].includes(key)) {
    if(amounts.length!==1)return null
    const x=key+'-'+amounts[0]
    return periodName(x)?x:null
  }
  if(amounts.length)return null
  if(key==='two')return 'days-2'
  if(key==='week')return 'calendar'
  if(key==='seven')return 'days-7'
  if(key==='one')return 'top-1'
  return periodName(key)?key:null
}
function reference(kind,p) {
  if(p.phase==='declined')return say('declined',declined)
  if(p.phase==='paused')return say('paused','That search has no verified result. Please request a new photo check.')
  if(kind==='retry' && ['failed','complete'].includes(p.phase))return plan(p)
  if(p.phase==='failed')return say('failed','The last folder check failed. Say “retry” to review a fresh search.',asState(p,'failed'))
  if(p.phase!=='complete')return plan(p)
  const d=p.proof
  if(kind==='next' && d.query==='list' && d.offset+d.items.length<d.count)
    return plan({...p,offset:d.offset+d.items.length,snapshot:d.snapshot})
  const lead=kind==='next'?(d.query==='list'?'End of the list. ':'That was a count only. '):''
  return say('recap',prefix+lead+totals(d)+' in '+d.path+'. Previously checked by modification date · '+
    periodName(d.order)+' · '+d.day+' · '+d.zone+'. No new lookup.',completedMedia(p,d,p.id,p.at))
}

function followUp(kind,p,scores) {
  if(['declined','paused'].includes(p.phase))return reference('recap',p)
  const [label,score]=scores.resume?.[0]||[]
  const [nav,weight]=scores.navigation?.[0]||[]
  const decision=reference(kind,p)
  if(!decision.args)return decision
  // A reference can describe an action without requesting it. Every proposed
  // extra read must have its own positive decision and fresh confirmation.
  if(nav===kind && label===kind && [weight,score].every(n=>Number.isFinite(n)&&n>=.8&&n<=1) &&
     Math.max(weight,score)>=.9)return decision
  const media=p.phase==='complete'?completedMedia(p,p.proof,p.id,p.at):asState(p,p.phase)
  return say('clarify','No new search ran. Say “next page” to continue a list, “retry” to repeat a check, or “cancel” to stop.',media)
}

// What happened to the last photo request, when the planner hears a question about
// progress. It never carries a request, so it cannot start or approve a read.
export function photoProgress(ctx) {
  const p=mediaState(ctx)
  if(!p)return
  const d=reference('recap',p)
  if(!d.args)return {...d,media:d.media||asState(p,p.phase)}
}

function askAgain(p) {
  // Preserve only the unsatisfied request. Never replay a previous call or
  // treat an uncertain answer as a location, an approval or a new date.
  if(p?.phase==='where')return plan({mode:p.mode,period:p.period,folder:null})
  return say('clarify',uncertain)
}

// Pure policy. A follow-up prediction carries no privilege. It can complete
// the scope of a pending request, but cannot create one all by itself.
export function interpret(scores,p) {
  const [k,confidence]=scores.intent[0]
  // Changing the date or quantity can reuse a previous search just as a
  // retry can. Check for withdrawal before inheriting any of its fields.
  if(p && !['declined','paused'].includes(p.phase) &&
      ['scope','ambiguous','next','retry','recap'].includes(k)) {
    for(const [group,min] of [[scores.navigation,.5],[scores.resume,.8]]) {
      const [act,score]=group?.[0]||[]
      if(act==='cancel' && Number.isFinite(score) && score>=min && score<=1)
        return say('cancel',cancelled)
    }
  }
  if(k==='ambiguous' && p && ['declined','paused'].includes(p.phase))return reference('recap',p)
  if(k==='ambiguous')return p ? plan({...p,folder:null}) :
    say('clarify','I can check one folder at a time. Which folder do you want and what should I look for?')
  if(k==='cancel' && confidence>=.52)return say('cancel',cancelled)
  if(k==='help' && confidence>=.67)return {kind:'help'}
  if(k==='attribution' && confidence>=.65)return say(k,attribution)
  if(k==='question' && confidence>=.60)return say(k,explain)
  const [check,certainty]=scores.applicability?.[0]||[]
  // Review the whole instruction. Never reinterpret a negative, old, off-device
  // or different task as a supported read, even with a confident folder.
  if(k==='scope'||k==='photo') {
    if(check==='withdraw')return say('cancel',cancelled)
    const [purpose,probability]=scores.control?.[0]||[]
    if(purpose==='withdraw' && probability>=.85)return say('cancel',cancelled)
    // A firm verdict stands. A weak one against a photo request is not the last word.
    const weigh=(d,firm=.8)=>k==='photo' && !(certainty>=firm) ? unsure(d) : d
    if(check==='visual')return weigh(say('visual',visualLimit))
    if(check==='explain')return weigh(say('question',explain))
    if(check==='files')return weigh(say('clarify',noPhoto),2)
    if(check==='device')return weigh(say('clarify',chooseCheck))
    if(check==='past')return weigh(say('past','I took that as a comment about an earlier check. No new search ran. Ask for a fresh photo check if you need one.'))
    const [act,strength]=scores.resume?.[0]||[]
    if(Number.isFinite(strength) && strength>=.8 && strength<=1) {
      if(act==='cancel')return say('cancel',cancelled)
      if(act==='mention')return say('clarify','I didn’t take that as a request to search. No lookup ran. To start one, ask for a photo count or a list of names.')
    }
    if(check==='outside')return weigh(say('clarify',oneFolder))
    if(check==='multiple')return weigh(say('clarify','I can do one photo check at a time. Which part would you like first? No lookup ran.'))
    if((scores.applicability || scores.scopeWords) &&
       (!['order','time','supported'].includes(check) || !Number.isFinite(certainty) || certainty<.55 || certainty>1))
      return weigh(say('clarify',uncertain),2)
    // Both views of the scope must agree. Their average score is a
    // development threshold for abstention, never authorization to read.
    if(scores.scopeWords) {
      const [wordScope,w]=scores.scopeWords[0]||[]
      if(check==='supported' && (wordScope!=='supported' || ![w,certainty].every(x=>Number.isFinite(x)&&x>=.6&&x<=1)
          || (w+certainty)/2<.75))return weigh(say('clarify',noPhoto),2)
    }
  }
  if(check==='order' && (k==='photo'||k==='scope'||(k==='visual' && certainty>=.90)))
    return say('clarify','This photo check lists files by modification date, newest first. Ask for the latest few photos or for a count and total size. No lookup ran.')
  if(k==='visual' && (confidence>=.62 || (confidence>=.5 && scores.intent[1]?.[0]==='photo')))return say(k,visualLimit)
  if(['next','recap','retry'].includes(k)) {
    if(!p)return
    return confidence>=.5 ? followUp(k,p,scores) : say('clarify',uncertain)
  }
  if(!['scope','photo'].includes(k)) {
    // A location in an uncertain answer to a folder question is never a
    // reason to pass a guessed path to the workspace or a device reader.
    if(p?.phase==='where' && scores.mentions?.length && k==='other') {
      if(!Number.isFinite(certainty) || certainty<.8)return askAgain(p)
      if(check==='withdraw')return say('cancel',cancelled)
      if(check==='files')return say('clarify',noPhoto)
      if(check==='outside')return say('clarify',oneFolder)
      if(check==='device')return say('clarify',chooseCheck)
      return askAgain(p)
    }
    if(p && k!=='other')return askAgain(p)
    return
  }
  if(k==='photo' && confidence<.73) {
    const alternative=scores.intent[1]?.[0]
    if(alternative==='visual')return say('visual',visualLimit)
    if(alternative==='question')return unsure(say('question',explain))
    if(p || alternative==='cancel')return say('clarify',uncertain)
    return
  }
  if(k==='scope' && confidence<.54)return p?askAgain(p):undefined
  const [mode,mc]=scores.mode[0], [folder,fc]=scores.folder[0]
  // A location can refer to all of the previously requested images. A
  // separate date prediction for a reply may preserve the existing range.
  const periodScores=k==='scope' && p && scores.referencePeriod ? scores.referencePeriod : scores.period
  const [period,tc]=periodScores[0]
  if(k==='scope' && !p)return folders.has(folder) && fc>.6 ? say('orphan',orphan) : undefined
  if(k==='scope' && ['declined','paused'].includes(p.phase))return reference('recap',p)
  const prior=k==='scope'?p:undefined
  const output=mode==='none'?prior?.mode:mc>=.62?mode:undefined
  let place=folder==='none'?prior?.folder:fc>=.7 && folders.has(folder)?folder:null
  const mentioned=scores.mentions||[]
  if(mentioned.length) {
    // A disagreement about the role of an explicit location requires a
    // new choice. The original plan survives without the disputed location.
    const [role,score]=scores.role?.[0]||[]
    if(mentioned.length===1) {
      // For a single location the role model adds a conservative check
      // to marginal requests. Strong intent and location already agree.
      if(folder!==mentioned[0] || (!(confidence>=.80 && fc>=.95) && (role!=='only'||score<.60)))place=null
    } else {
      const selected=role==='first'?mentioned[0]:role==='second'?mentioned[1]:null
      place=mentioned.length===2 && score>=.90 && selected===folder && fc>.50 ? selected:null
    }
  }
  const time=check==='time'?null:period==='none'&&!scores.amounts?.length?(prior?prior.period:'all'):
    tc>=.54?periodOf(period,scores.amounts):null
  if(prior && folder==='none' && period==='none' && mode==='none')return askAgain(p)
  const next=plan({mode:['list','stats'].includes(output)?output:null,folder:place,period:time})
  // A date that no check covers stays a question. Only an unread detail is asked of Qwen.
  return ['when','what'].includes(next.kind) && k==='photo' && check!=='time' ? unsure(next) : next
}
// The small model formed no reply at all, yet the request may be about photos: a
// weak photo reading, or a weak reference to a result when there is none.
export function maybePhoto(scores,p) {
  const [k,confidence]=scores?.intent?.[0]||[]
  return !p && (k==='photo' || ['next','recap','retry'].includes(k) && !(confidence>=.75))
}
// What the small model is sure of even then. Qwen's reading must fit it: a folder
// counts only when both heard it, and a sure photo request is not about videos.
export function photoHint(scores) {
  const [k,p]=scores?.intent?.[0]||[]
  const [folder,f]=scores?.folder?.[0]||[]
  const files=[scores?.applicability,scores?.scopeWords].some(x=>x?.[0]?.[0]==='files')
  return {photo:k==='photo' && p>=.8 && !files,folder:folders.has(folder) && f>=.9 ? folder : undefined}
}
// Both reviewers must read the request as being about particular files.
// This can only withhold a device total. It never selects or permits a read.
export function aboutFiles(scores) {
  const [a,p]=scores?.applicability?.[0]||[]
  const [b,q]=scores?.scopeWords?.[0]||[]
  return a==='files' && b==='files' && [p,q].every(x=>Number.isFinite(x)&&x>=.6&&x<=1) && (p+q)/2>=.75
}

// A looser view for use only after a call has failed or a reply was malformed.
// It ends the attempt. It never blocks a first request or permits a read.
export function maybeFiles(scores) {
  return [scores?.applicability,scores?.scopeWords].some(x=>['files','outside'].includes(x?.[0]?.[0]))
}

export function inspect(text,ctx,predictor=predict,observe) {
  if(!text || text.length>512 || supportedLevel(text))return
  const previous=mediaState(ctx)
  try {
    const scores=predictor(text)
    if(scores) {
      const dialogue=interpret(scores,previous)
      observe?.(aboutFiles(scores),maybeFiles(scores),
        (dialogue ? dialogue.unsure : maybePhoto(scores,previous)) ? photoHint(scores) : undefined)
      if(!previous && ['cancel','help','question'].includes(dialogue?.kind) && scores.control?.[0])
        return {...dialogue,control:scores.control[0]}
      return dialogue
    }
  } catch {}
  if(previous)return say('clarify','The local intent check was unavailable. No photo search ran.')
}

// No built-in picker timeout. It accepts the highlighted row in OMP.
// Abort instead, including late replies after sleep or a cancelled turn.
// OMP drops an extension callback after 30 seconds and sends the request on as it
// was. Planning and the approval share one callback, so they share one end time.
export const hostMs=29000
// The least time worth giving a person to read and approve one check.
export const approvalMs=10000
export async function approvePhotos(ctx,args,signal,lifetime=18000,
    heading,label='Read photo metadata once') {
  if(!ctx?.hasUI||signal.aborted||typeof ctx.ui?.select!=='function')return false
  const expiry=new AbortController()
  const picker=AbortSignal.any([signal,expiry.signal])
  const wall=Date.now(),mono=performance.now()
  const timer=setTimeout(()=>expiry.abort(),lifetime)
  try {
    const result=await ctx.ui.select(heading??title(args),['Cancel',label],{signal:picker,initialIndex:0})
    return !picker.aborted && result===label && Date.now()-wall<lifetime && performance.now()-mono<lifetime
  } catch {
    return false
  } finally {clearTimeout(timer)}
}
