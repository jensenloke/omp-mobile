// Descriptive follow-up. The menu ordering was chosen after seeing aggregate
// pilot results. No prompt, device content or tool execution in this report.
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {menuFor} from "../../src/phone-checks.js";
import {loadRanker} from "../../src/suggest.mjs";

const panel = process.argv[3] ?? "holdout";
if (!["holdout","followup"].includes(panel)) throw Error("Unknown panel");
const raw = readFileSync(new URL("./" + panel + ".json", import.meta.url));
const rank = await loadRanker(process.argv[2], true);
const manual = [...menuFor(null).ordered.values()];
const rows = [];
for (const [id, texts] of Object.entries(JSON.parse(raw))) {
  for (const [index,text] of texts.entries()) {
    const options = [...menuFor(await rank(text)).ordered.values()];
    if (new Set(options).size !== manual.length || !manual.every(v=>options.includes(v)))
      throw Error("ranker changed available actions");
    const target = id === "none" ? null : id;
    rows.push({id, index, initial:options[0], down:options.indexOf(target), manual:manual.indexOf(target)});
  }
}
const active = rows.filter(x => x.id !== "none");
function moves(key) {
  const n = active.map(r=>r[key]);
  return {enter:n.filter(k=>k===0).length, downOnce:n.filter(k=>k===1).length,
    downTwice:n.filter(k=>k===2).length, threeOrMore:n.filter(k=>k>=3).length,
    meanDown:n.reduce((a,b)=>a+b,0)/n.length};
}
console.log(JSON.stringify({holdout:createHash("sha256").update(raw).digest("hex"),
  eligible:active.length, ranked:moves("down"), fixed:moves("manual"),
  wrongFirst:active.filter(x => x.initial !== null && x.initial !== x.id).length,
  withheld:active.filter(x => x.initial === null).length,
  cancelFirst:rows.filter(x=>x.id==="none" && x.down===0).length,
  unsupported:rows.length-active.length,rows},null,2));
