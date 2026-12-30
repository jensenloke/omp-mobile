// Explicit /phone requests only. Ranking can reorder this menu but cannot run a check.
// The command does not submit a chat message, grant a model tool or reuse a prior choice.
import {spawn, spawnSync} from "node:child_process";
import {fileURLToPath} from "node:url";
import {receipt} from "./daily.js";
import {nativeBattery} from "./native-battery.js";
import {readSummary} from "./verified-read.js";

const cancel = "Cancel";
const choices = new Map([
  ["battery", ["Battery and charging", ["battery"]]],
  ["storage", ["Free and used storage", ["storage"]]],
  ["memory", ["Available and total RAM", ["memory"]]],
  ["power_space", ["Battery and storage", ["battery", "storage"]]],
  ["screenshots", ["Screenshots · sizes and dates", ["screenshots"]]],
  ["space_screens", ["Storage + screenshot sizes", ["storage", "screenshots"]]],
  ["model", ["Phone model", ["model"]]],
  ["android", ["Android version", ["android"]]],
  ["sdk", ["Android API level", ["sdk"]]],
  ["chipset", ["Chipset", ["chipset"]]],
  ["appcount", ["App count · saved snapshot", ["appcount"]]]
]);
const requests = new Map([
  ["battery", {command:"termux-battery-status"}],
  ["storage", {command:"df -h /sdcard"}],
  ["memory", {command:"free -h"}],
  ["model", {command:"getprop ro.product.model"}],
  ["android", {command:"getprop ro.build.version.release"}],
  ["sdk", {command:"getprop ro.build.version.sdk"}],
  ["chipset", {command:"getprop ro.soc.model"}],
  ["appcount", {op:"apps", query:"--count"}],
  ["screenshots", {op:"phone_review", query:"screenshots"}]
]);

// Pass the question on stdin. Keep it out of argv, notifications and error messages.
export function suggest(text, signal) {
  const script = fileURLToPath(new URL("./suggest.mjs", import.meta.url));
  return new Promise(resolve => {
    const proc = spawn("/home/jensen/.local/bin/node",
      [script, "/data/data/com.termux/files/home/router-lab-v1"],
      {cwd:"/", signal, timeout:5000, stdio:["pipe","pipe","ignore"]});
    let output = "";
    proc.stdout.setEncoding("utf8");
    proc.stdout.on("data", data => { if (output.length < 128) output += data; });
    proc.stdin.on("error", () => resolve(null));
    proc.on("error", () => resolve(null));
    proc.on("close", code => {
      try {
        resolve(code === 0 && output.length <= 128 ? JSON.parse(output) : null);
      } catch { resolve(null); }
    });
    proc.stdin.end(text);
  });
}

// Only the metadata operation exists here. No path, OCR, image data or user text.
function screenshotSizes() {
  const path = fileURLToPath(new URL("../runtime/phone_review.py", import.meta.url));
  const result = spawnSync("/usr/bin/python3", ["-IB", path], {
    cwd:"/", timeout:17000, maxBuffer:32768, encoding:"utf8",
    input:JSON.stringify(requests.get("screenshots"))
  });
  if (result.error || result.status !== 0) throw Error("Screenshot inventory unavailable");
  return result.stdout;
}

// Selection values are exclusively the fixed labels below. Even a malformed
// ranker response cannot introduce new actions or change the default to a read.
export function menuFor(ranking) {
  const {suggested, nearby} = ranking ?? {};
  const valid = (suggested === null || choices.has(suggested)) && Array.isArray(nearby) &&
    nearby.length === 2 && nearby.every(k => choices.has(k) && k !== suggested) &&
    nearby[0] !== nearby[1];
  const first = valid && suggested;
  const ordered = new Map();
  const append = id => ordered.set(choices.get(id)[0], id);
  if (first) append(first);
  ordered.set(cancel, null);
  if (valid) nearby.forEach(append);
  for (const key of choices.keys()) append(key);
  return {first, ordered};
}

const propNames = new Map([["model","Phone model"], ["chipset","Chipset"],
  ["android","Android version"], ["sdk","Android API level"]]);
function validBattery(text) {
  try {
    const b = JSON.parse(text);
    return b && b.present !== false && !b.error && Number.isInteger(b.percentage) &&
      b.percentage >= 0 && b.percentage <= 100 && Number.isFinite(b.temperature) &&
      ["status", "health", "plugged"].every(k => typeof b[k] === "string" &&
        b[k].length > 0 && b[k].length <= 32 &&
        Array.from(b[k]).every(c => "ABCDEFGHIJKLMNOPQRSTUVWXYZ_".includes(c)));
  } catch { return false; }
}

function validMemory(text) {
  const rows = text.split("\n").filter(line => line.startsWith("Mem:"));
  if (rows.length !== 1) return false;
  const parts = rows[0].split(" ").filter(Boolean);
  if (parts.length !== 7) return false;
  const units = ["B","Ki","Mi","Gi","Ti"];
  const bytes = value => {
    const power = units.findIndex(k => value.endsWith(k));
    if (power < 0) return value === "0" ? 0 : NaN;
    return Number(value.slice(0, -units[power].length)) * 1024 ** power;
  };
  const total = bytes(parts[1]), free = bytes(parts[6]);
  return total > 0 && Number.isFinite(total) && free >= 0 && free <= total;
}

export function formatCheck(id, text) {
  if (typeof text !== "string" || !text.trim() || text.length > 32768) return;
  if (propNames.has(id)) {
    if (text.length > 64 || text.trim() !== text || ["no output","unknown","null","unavailable"].includes(text.toLowerCase()) ||
        !Array.from(text).every(c => "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 ._-+".includes(c)))
      return;
    if (id === "sdk" && (!Number.isSafeInteger(Number(text)) || Number(text) < 1 ||
        String(Number(text)) !== text)) return;
    if (id === "android" && !text.split(".").every(n => n.length > 0 &&
        Array.from(n).every(c => "0123456789".includes(c)))) return;
    return propNames.get(id) + " · " + text;
  }
  if (id === "appcount") {
    const label = readSummary(requests.get(id), text);
    if (label && Number.isFinite(Date.parse(label.split(" ")[2]))) return label;
    return;
  }
  if (id === "battery" && !validBattery(text)) return;
  if (id === "memory" && !validMemory(text)) return;
  if (!requests.has(id)) return;
  if (id === "screenshots") {
    const summary = receipt(id, text);
    return summary && summary + "\nSizes and dates only. No images opened.";
  }
  return receipt(id, text);
}

function allowed(api, ctx) {
  return process.env.OMP_MOBILE_PROFILE === "phone" && process.env.OMP_MOBILE_DAILY === "1" &&
    process.env.OMP_MOBILE_FILES === "1" && ctx.hasUI === true && typeof ctx.ui?.select === "function" &&
    ctx.model?.provider === "phone" && ctx.model?.id === "qwen4-35b-a3b-32k" &&
    ctx.isIdle?.() === true && !ctx.hasPendingMessages?.() && !ctx.signal?.aborted &&
    api.getActiveTools?.()?.includes?.("workbench") === true;
}

// OMP's own dialog timeout selects the highlighted row. Never set it on a
// confirmation. Abort the picker instead and reject even a late resolved label.
// The wall clock covers sleep on devices that suspend a monotonic clock.
async function choose(ui, title, labels, signal) {
  const expiry = new AbortController();
  const picker = AbortSignal.any([signal, expiry.signal]);
  const lifetime = 45000;
  const wall = Date.now(), start = performance.now();
  const timer = setTimeout(() => expiry.abort(), lifetime);
  try {
    const label = await ui.select(title, labels, {signal:picker, initialIndex:0});
    if (picker.aborted || Date.now() - wall >= lifetime || performance.now() - start >= lifetime)
      return;
    return label;
  } catch (err) {
    if (!picker.aborted) throw err;
  } finally { clearTimeout(timer); }
}

export function createPhoneChecks(api, lookup,
    {rank = suggest, battery = nativeBattery, inventory = screenshotSizes} = {}) {
  let current;
  const reset = () => {
    const old = current;
    current = undefined;
    old?.abort();
    old?.clearStatus?.();
  };
  for (const event of ["session_start","session_shutdown","agent_start","model_select"]) api.on(event, reset);
  async function run(question, ctx) {
    if (!allowed(api, ctx))
      return ctx.ui?.notify("Open an idle omp 35b session with Workbench enabled for phone checks.", "warning");
    if (current) return ctx.ui.notify("Finish or cancel the open phone check first.", "warning");
    const own = current = new AbortController();
    const signal = ctx.signal ? AbortSignal.any([ctx.signal, own.signal]) : own.signal;
    const active = () => current === own && !signal.aborted && allowed(api, ctx);
    try {
      let ranking;
      if (question !== "menu" && question.trim() && question.length <= 256 &&
          Array.from(question).every(c => c >= " " && c !== "\u007f")) {
        own.clearStatus = () => ctx.ui.setStatus?.("phone-check", undefined);
        ctx.ui.setStatus?.("phone-check", "Finding a phone check…");
        try { ranking = await rank(question, signal); } catch { /* manual menu stays available */ }
        finally {
          if (current === own) own.clearStatus();
          own.clearStatus = undefined;
        }
      }
      if (!active()) return;
      const {first, ordered} = menuFor(ranking);
      const title = first ? "Suggested check · Enter to run · Esc cancels" :
        question === "menu" ? "Choose a phone check" : "No clear match · choose a check";
      const label = await choose(ctx.ui, title, [...ordered.keys()], signal);
      if (!active()) return;
      const key = ordered.get(label);
      if (!key) return ctx.ui.notify("Cancelled. No phone check ran.", "info");
      const lines = [];
      let failed = false;
      for (const id of choices.get(key)[1]) {
        if (!active()) return;
        try {
          let raw;
          if (id === "battery") raw = await battery();
          if (!active()) return;
          if (id === "screenshots") raw = inventory();
          else if (raw === undefined) raw = lookup({...requests.get(id)});
          const text = formatCheck(id, raw);
          if (!text) throw Error("Missing or invalid reading");
          lines.push(text);
        } catch {
          failed = true;
          lines.push(choices.get(id)[0] + " unavailable. No verified result.");
          if (choices.get(key)[1].length > lines.length) lines.push("Remaining check skipped.");
          break;
        }
      }
      if (active()) ctx.ui.notify(lines.join("\n"), failed ? "warning" : "info");
    } finally {
      if (current === own) reset();
    }
  }
  return {run, reset};
}
