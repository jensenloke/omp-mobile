// Label selection only. No generated arguments, shell or file paths.
export const planPrompt = `You are a classifier. Reply with ONLY a JSON array of labels. No markdown.
Select requested outcomes, not topics mentioned. Use the final intent. Narrow a term to the user's specified meaning. Include multiple targets only if separately requested. No live reads for quoted speech, examples, hypothetical advice, other devices or questions about what an image shows.
storage = disk space, storage usage or space concerns
battery = current battery, charging or health
memory = specifically RAM or working memory
model = handset model
stats = phone overview
screenshots = review or inventory screen captures, sizes and dates
screen_text = explicitly extract words in the newest screenshot
visual = interpret what an image depicts, including values shown in a photo
help = general capabilities and tools
progress = prior result, approval or why stopped
continue = proceed with previous request
cancel = withdrawal, refusal or wait
chat = explanations, examples, advice or ordinary discussion
other = other actions, including shell or coding
When previous is present, a reference to doing it means ["continue"]. Do not repeat completed actions. Never infer consent for image text.
Charge and free RAM now => ["battery","memory"]
What functions are available => ["help"]
Where is the confirmation => ["progress"]
Read the words in the last screen capture => ["screen_text"]
Go ahead please => ["continue"]
Reply ONLY with a JSON array.`;

export const scopePrompt = `Classify only what source the person wants. Answer with exactly one word. No explanation.
PICTURE = asking about something shown in an image
WORDS = asking to repeat, edit, discuss or explain wording
STOP = cancelled or told to wait
SPACE = just disk space, including memory for files
BOTH = both RAM and disk space
LIVE = read current state of the person's own phone
OTHER = none of these`;

// A one-word reply may be capitalised or end in one full stop.
export function oneWord(raw) {
  if(typeof raw!=='string')return raw
  let word=raw.trim()
  if(word.endsWith('.'))word=word.slice(0,-1)
  return word.includes(' ') ? raw : word.toLowerCase()
}
// A label array may arrive with its quotes escaped once.
export function unescapeOnce(raw) {
  try { JSON.parse(raw); return raw } catch { return String(raw).split('\\"').join('"') }
}
// ...or wrapped in one extra single-item array.
export const unwrap=value=>Array.isArray(value) && value.length===1 && Array.isArray(value[0]) ? value[0] : value
// A label may also arrive as {"label":"x"} or {"intent":"x"}. Any other shape stays as it is,
// and the closed label list still decides what is accepted.
export function labelled(item) {
  const keys=item && typeof item==='object' ? Object.keys(item) : []
  return keys.length===1 && ['label','intent'].includes(keys[0]) && typeof item[keys[0]]==='string' ? item[keys[0]] : undefined
}
