// Logistic classifier trained on complete utterances. An unfamiliar word,
// little adjacent-pair support or a low score sends the request to Qwen.
// This gate cannot select a command or authorize execution.
import {bias, weights, vocabulary, edges} from "./level-weights.js";
const known = new Set(vocabulary), pairs = new Set(edges);
export function supportedLevel(text) {
  if (typeof text !== "string" || !text.length || text.length > 120) return false;
  // Preserve quotation, sentence boundaries, and all words. Unknown text
  // must never be silently removed before scoring a prefix of a request.
  text = text.replaceAll("’","'");
  for (const c of text) if (c < " " || c > "~") return false;
  let q = text.trim().toLowerCase();
  if (q.endsWith("?") || q.endsWith(".")) q = q.slice(0,-1);
  const words = q.split(" ").filter(Boolean);
  if (words.length < 2 || words.length > 14 || words.some(w=>!known.has(w))) return false;
  // The supporting class was trained exclusively on explicit battery requests.
  if (!words.includes("battery")) return false;
  const tokens = ["^", ...words, "$"], features = new Set();
  let seen = 0;
  for (let n=1; n<=3; n++) {
    for (let i=0; i+n<=tokens.length; i++) {
      const feature=tokens.slice(i,i+n).join(" ");
      if (n===2 && pairs.has(feature)) seen++;
      features.add(feature);
    }
  }
  if (seen < .7*(tokens.length-1)) return false;
  let score = bias;
  for (const f of features) if (Object.hasOwn(weights,f)) score+=weights[f];
  return score >= 1.5;
}

export function directLevel(text, guess, prior) {
  if (prior && (prior.state !== "complete" || prior.inFlight !== false ||
      prior.tasks.length !== 1 || prior.done.length !== 1 || prior.ids.length !== 1 ||
      prior.tasks[0] !== "battery" || prior.done[0] !== "battery" || !prior.ids[0])) return false;
  return guess?.ready === 1 && guess.source === "active" && guess.choice === "percentage" &&
    guess.reviewed === false && Number.isFinite(guess.direct) && guess.direct >= .97 && guess.direct <= 1 &&
    Number.isFinite(guess.risk) && guess.risk >= 0 && guess.risk <= .01 && supportedLevel(text);
}
