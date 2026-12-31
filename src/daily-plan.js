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

// Deliberately independent of the local proposal. This pass cannot set
// arguments. All other tasks stay on the ordinary multi-outcome planner.
export const singlePrompt = `Classify only an explicit request for ONE current reading on this phone.
B = battery level, charging, health or temperature
D = free, used or total disk space
X = anything else, including multiple tasks, cancellation, another device, quotes, examples, advice, earlier readings or images
Reply with one letter.`;
