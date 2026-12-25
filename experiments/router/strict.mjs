import {guarded} from './router.mjs'
// Choose abstention for underspecified subjects and definition-like questions.
export async function strict(q,semantic){
 const s=q.trim().toLowerCase()
 const personal=/\b(?:my|i|myself)\b/.test(s)
 const request=/^(?:please )?(?:check|tell me|show|give me)\b/.test(s)
 if(!personal&&!request)return 'pass'
 return guarded(q,semantic)
}
