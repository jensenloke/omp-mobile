// A completed assistant text block cannot put a command into OMP's approval UI.
// Use structured events only. Never parse, replay or submit commands from prose.
import {messageText} from "./recovery.js";

const missing = "No Bash approval is pending. OMP received no Bash tool call for that request.";
const followUp = /^(?:i (?:still )?(?:don'?t|can'?t|cannot|didn'?t|couldn'?t) see (?:an? |the |thw |any )?(?:bash )?(?:approval|prompt|pop[- ]?up)(?: prompt)?|where(?:'s| is) (?:the |my )?(?:bash )?(?:approval|prompt)(?: prompt)?|no (?:approval|prompt)(?: prompt)?(?: appeared)?)$/i;
const again = /^i still (?:don'?t|can'?t|cannot) see it$/i;
const clean = m => messageText(m).toLowerCase().replace(/’/g,"'").trim().replace(/[.!?]+$/, "");

export function approvalQuestion(messages) {
  let end = messages.findLastIndex(m => m.role === "user");
  if (end < 0) return;
  let q = clean(messages[end]);
  if (again.test(q)) {
    end = messages.findLastIndex((m,i) => i < end && m.role === "user");
    if (end < 0) return;
    q = clean(messages[end]);
  }
  if (!followUp.test(q)) return;
  // Skip only consecutive approval questions, never other user requests.
  let start = end-1;
  while (start >= 0) {
    const m = messages[start];
    if (m.role === "user" && !followUp.test(clean(m)) && !again.test(clean(m))) break;
    start--;
  }
  if (start < 0) return "I can't verify an earlier Bash request in this conversation. No command was resubmitted.";
  return approvalStatus(messages.slice(start+1,end));
}

export function approvalStatus(history) {
  const calls = history.flatMap(m => m.role === "assistant" && Array.isArray(m.content)
    ? m.content.filter(c => c.type === "toolCall" && c.id) : []);
  const result = call => history.find(m => m.role === "toolResult" &&
    m.toolName === call.name && m.toolCallId === call.id);
  const bash = calls.findLast(c => c.name === "bash");
  if (bash) {
    const receipt = result(bash);
    if (!receipt) return "OMP recorded a Bash request, but I can't verify its outcome. No command was resubmitted.";
    if (receipt.isError) return "The Bash request was declined or failed. No approval is pending.";
    return "Bash already returned a result. No approval is pending.";
  }
  const read = calls.findLast(c => c.name === "workbench" &&
    (c.arguments?.op === "device_stats" || c.arguments?.op === "list" ||
     c.arguments?.op === "read" || c.arguments?.op === "apps" || typeof c.arguments?.command === "string"));
  if (read && result(read)?.isError === false)
    return "The read-only Phone workspace tool returned the result directly. No Bash approval was needed.";
  return missing;
}

export function falseApproval(text) {
  return /\b(?:please |kindly )?approve (?:it|(?:this|that|the|my) (?:bash|command|tool|request|action|execution))\b|\b(?:waiting|awaiting|pending|submitted|sent|queued|requested)\b.{0,55}\b(?:approval|approve|permission|confirmation)\b|\b(?:bash|command|approval request|tool call)\b.{0,45}\b(?:submitted|queued|sent for approval|awaiting approval|pending approval)\b|\b(?:approval|permission) (?:is |has been )?(?:pending|requested|sent)\b/i.test(text);
}

export function publicQuestion(text) {
  return /^(?:(?:can|could|would) you (?:tell me )?|(?:ok |please )?tell me |ok )?who (?:is|are|was|were) (?:the )?(?:current )?(?:president|prime minister|chancellor|mayor|king|queen) (?:of|in) [\p{L} .'-]+[?!.]*$/iu.test(text.trim());
}
