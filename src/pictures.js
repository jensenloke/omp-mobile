// Picture answers. Local Qwen picks which picture from a closed list. The phone
// adapter finds it, and Qwen 4B reads it after one approval.
import {readFileSync} from 'node:fs'

export const prefix='Picture answer · '
export const redacted='Picture checked locally. Name and answer omitted.'
export const picturePrompt=`You are a classifier. Reply with ONLY one word from the list. No sentence. You cannot see any picture and never describe one.
Decide whether the person wants to know what a picture shows, and if so which picture.
camera = what the newest photo they took shows
screenshot = what the newest screen capture shows
file = what a picture file they name shows
unclear = what a picture shows, but not which picture
none = anything else, even if a picture file is named: where a file is, whether it exists, its size, date or name, counting, listing, finding, renaming, deleting or sending pictures, reading or copying the words in a screenshot, explanations, advice, quoted or imagined requests, other devices
A "Previous:" line means you just asked which picture they meant.
Examples:
Request: "what is in the last photo I took" => camera
Request: "does my latest screen capture show an error box" => screenshot
Request: "describe Download/menu.jpg" => file
Request: "what can you see in that picture" => unclear
Request: "how many photos did I take today" => none
Request: "search Documents for logo.png" => none
Request: "which folder has trip.png" => none
Request: "type out the text from my screenshot" => none
Previous: which picture
Request: "the screen one" => screenshot
Reply with ONLY one word: camera, screenshot, file, unclear or none.`
export const choices=['camera','screenshot','file','unclear','none']

const endings=['.png','.jpg','.jpeg','.webp','.heic','.heif','.avif']
const edge='"\'`“”‘’()[]<>{}?!,;:.'
function trim(word) {
  let a=0,b=word.length
  while(a<b && edge.includes(word[a]) && word[a]!=='.')a++
  while(b>a && edge.includes(word[b-1]))b--
  return word.slice(a,b)
}
// Runs after the model chose, to take the name from the person's own words.
export function nameIn(text) {
  const quoted=text.split(/["“”`]/).filter((_,i)=>i%2)
  for(const word of [...quoted,...text.split(/\s+/)]) {
    const clean=trim(word)
    if(!endings.some(e=>clean.toLowerCase().endsWith(e)))continue
    const parts=clean.split('/')
    const name=parts.pop()
    if(name && !name.startsWith('.'))return {name,...(parts.length?{folder:parts.join('/')}:{})}
  }
}

export const which='Which picture: the newest camera photo, the newest screenshot, or a file name such as Download/menu.jpg?'
const problems={
  not_installed:'Picture answers aren’t installed on this phone yet. They need the picture projector file and the adapter update. No picture was opened.',
  none:'I found no picture there. Nothing was opened.',
  missing:'I couldn’t find a picture with that name in Download, Documents, Camera, Pictures or Screenshots. Nothing was opened.',
  unsupported:'I can only look at PNG or JPEG pictures, and that one is another format. It was not opened.',
  too_big:'That picture is too large for me to look at. It was not opened.',
  changed:'The picture changed after you approved it, so I didn’t look. Please ask again.',
  expired:'The approval expired before I could look. Please ask again.',
  busy:'Another local answer is still running. Ask again when it finishes.',
  low_memory:'There isn’t enough free memory to look at a picture now. Close other apps and ask again.',
  hot:'The phone is too hot to look at a picture now. Let it cool and ask again.',
  timeout:'Looking at the picture took too long, so I stopped it. I did not retry.',
  crashed:'The picture model stopped without an answer. I did not retry.',
  cancelled:'Cancelled. The picture model was stopped.',
  unreadable:'I couldn’t read that picture. I did not retry.'
}
export function problem(reply) {
  if(reply?.code==='ambiguous' && Array.isArray(reply.folders))
    return 'That name is in '+reply.folders.join(' and ')+'. Ask again with the folder, such as '+reply.folders[0]+'/name.'
  return problems[reply?.code]||problems.unreadable
}
const shown=value=>typeof value==='string' && value.length>0 && value.length<=200 &&
  !/[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u2028-\u202e\u2060-\u206f\ufeff`]/.test(value)
export function found(reply) {
  return reply?.ok===true && /^[0-9a-f]{32}$/.test(reply.token) && shown(reply.folder) && shown(reply.name) &&
    Number.isSafeInteger(reply.bytes) && reply.bytes>0 && Number.isSafeInteger(reply.mtime)
}
export function title(file) {
  return 'Look at this picture?\n'+file.folder+'/'+file.name+'\n'+(file.bytes/1048576).toFixed(1)+' MiB · changed '+
    new Date(file.mtime*1000).toLocaleString()+'\nQwen 4B looks at this one picture on the phone. Nothing is uploaded.'
}
export function answer(file,text) {
  const clean=String(text).replace(/[\u0000-\u0009\u000b-\u001f\u007f-\u009f\u200b-\u200f\u2028-\u202e\u2060-\u206f\ufeff]/g,'').slice(0,1200)
  return prefix+'Qwen 4B looked at '+file.folder+'/'+file.name+' and can be wrong.\n'+clean
}

// Loopback only, with the phone adapter's own key. Never a configurable address.
export async function service(body,signal) {
  try {
    const key=readFileSync('/data/data/com.termux/files/home/.local/share/local-ai-mobile/omp.key','utf8').trim()
    const limit=AbortSignal.timeout(body.action==='find'?10000:170000)
    const r=await fetch('http://127.0.0.1:18765/v1/omp/picture',{
      method:'POST',redirect:'error',signal:signal?AbortSignal.any([signal,limit]):limit,
      headers:{'Content-Type':'application/json',Authorization:'Bearer '+key,'X-OMP-Picture':'1'},
      body:JSON.stringify(body)
    })
    // An adapter without the picture route answers 404.
    if(r.status===404)return {ok:false,code:'not_installed'}
    return r.ok ? await r.json() : {ok:false,code:'unreadable'}
  } catch {
    return {ok:false,code:signal?.aborted?'cancelled':'unreadable'}
  }
}
