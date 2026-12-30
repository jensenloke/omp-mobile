// Labels for a human-facing list only. This module has no access to the tool executor.
import {readFileSync} from "node:fs";
import {resolve} from "node:path";
import {fileURLToPath} from "node:url";
import {verifiedEncoder} from "./check-encoder.mjs";

export function menuRanking(model, vector) {
  if (vector?.length !== 384 || !vector.every(Number.isFinite)) return null;
  const {labels, coefficients, cut} = model;
  if (!Array.isArray(labels) || !Array.isArray(coefficients) || labels.length !== 12 ||
      new Set(labels).size !== labels.length || !labels.includes("none") ||
      labels.length !== coefficients.length || cut !== .95)
    return null;
  const logits = [];
  for (const [i, w] of coefficients.entries()) {
    if (!Array.isArray(w) || w.length !== vector.length + 1 || !w.every(Number.isFinite)) return null;
    let z = w[vector.length];
    for (let j = 0; j < vector.length; j++) z += vector[j] * w[j];
    if (!Number.isFinite(z)) return null;
    logits.push(z);
  }
  const best = Math.max(...logits);
  const label = labels[logits.indexOf(best)];
  const score = 1 / logits.reduce((total,z) => total + Math.exp(z - best), 0);
  // Only this first decision can put a check ahead of Cancel. Reordering the
  // manual list below it costs no extra model calls and never implies consent.
  const suggested = label !== "none" && score >= cut ? label : null;
  // A negative prediction still leaves Cancel first. Keep the two closest
  // read-only alternatives below it, including on unusual spelling.
  const nearby = labels.map((name,i) => ({name, z:logits[i]}))
    .filter(x => x.name !== "none" && x.name !== suggested)
    .sort((a,b) => b.z - a.z).slice(0,2).map(x => x.name);
  return {suggested, nearby};
}

export async function loadRanker(root, menu = false) {
  const model = JSON.parse(readFileSync(new URL("./suggest-weights.json", import.meta.url), "utf8"));
  const embed = await verifiedEncoder(root);
  return async text => {
    const ranking = menuRanking(model, await embed(text));
    return menu ? ranking : ranking?.suggested ?? null;
  };
}

async function main() {
  if (process.argv.length !== 3) return null;
  const parts = [];
  let n = 0;
  for await (const part of process.stdin) {
    n += part.length;
    if (n > 2048) return null;
    parts.push(part);
  }
  const text = Buffer.concat(parts).toString("utf8");
  if (!text.trim() || text.length > 256) return null;
  const rank = await loadRanker(process.argv[2], true);
  return rank(text);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const id = await main().catch(() => null);
  process.stdout.write(JSON.stringify(id) + "\n");
}
