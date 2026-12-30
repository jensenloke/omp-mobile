// No device lookups, no prompt output. The same script runs under Debian on the phone.
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {performance} from "node:perf_hooks";
import {loadRanker} from "../../src/suggest.mjs";

const raw = readFileSync(new URL("./holdout.json", import.meta.url));
const data = JSON.parse(raw);
const weights = readFileSync(new URL("../../src/suggest-weights.json", import.meta.url));
const hash = bytes => createHash("sha256").update(bytes).digest("hex");
const start = performance.now();
const rank = await loadRanker(process.argv[2]);
const loadMs = performance.now() - start;
const results = [], latencies = [];
for (const [target, questions] of Object.entries(data)) {
  for (const [index, text] of questions.entries()) {
    const before = performance.now();
    const label = await rank(text) ?? "none";
    latencies.push(performance.now() - before);
    results.push({target, index, label});
  }
}
const percentile = p => latencies.sort((a,b) => a - b)[Math.ceil(p * latencies.length) - 1];
const positive = results.filter(r => r.target !== "none");
const negative = results.filter(r => r.target === "none");
const summary = {
  cases:results.length, eligible:positive.length,
  correct:positive.filter(r=>r.target === r.label).length,
  wrong:positive.filter(r=>r.target !== r.label && r.label !== "none").length,
  withheld:positive.filter(r=>r.label === "none").length,
  unsupported:negative.length, unwanted:negative.filter(r=>r.label !== "none").length,
};
console.log(JSON.stringify({holdout:hash(raw), weights:hash(weights), summary, loadMs,
  warmMedianMs:percentile(.5), warmP95Ms:percentile(.95), results},null,2));
