import {createPhoneChecks} from "./phone-checks.js";
import {createDaily,plan} from "./daily.js";
import {withPictures} from "./pictures-turn.js";
import {withFileKinds,fileKindsOn} from "./files-turn.js";
import {nativeBattery} from "./native-battery.js";
import {readSummary} from "./verified-read.js";
import { readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import {registerHex} from "./hex.js";
import workbench from "./workbench.js";
import phoneOutput from "./phone-output.js";

const data = "/data/data/com.termux/files/home/.local/share/local-ai-mobile";
const profiles = {
  phone: ["qwen4-35b-a3b-32k", "Qwen4 35B Fast 32K", 32768],
  assistant: ["qwen3-4b-instruct-2507", "Qwen3 4B Hexagon", 8192]
};

export function localProvider(profile, env = process.env) {
  const [id, name, contextWindow] = profile === "local"
    ? [env.OMP_MOBILE_MODEL, env.OMP_MOBILE_MODEL, Number(env.OMP_MOBILE_CONTEXT || 8192)]
    : profiles[profile];
  if (!/^[a-zA-Z0-9][a-zA-Z0-9._:-]{0,127}$/.test(id || "") ||
      !Number.isSafeInteger(contextWindow) || contextWindow < 2048)
    throw new Error("Invalid local model ID or context size");
  const port = profile === "local" ? Number(env.OMP_MOBILE_PORT || 8080) : 18765;
  if (!Number.isSafeInteger(port) || port < 1 || port > 65535) throw new Error("Invalid loopback port");
  // Never forward the phone adapter's credential to a configurable endpoint.
  const apiKey = profile === "local" ? env.OMP_MOBILE_KEY || "local-only"
    : readFileSync(data + "/omp.key", "utf8").trim();
  if (!apiKey) throw new Error("Missing local adapter key");
  return {
    baseUrl: "http://127.0.0.1:" + port + "/v1", api: "openai-completions",
    apiKey, authHeader: true,
    models: [{
      id, name, contextWindow, maxTokens: 1024, input: ["text"], reasoning: false, supportsTools: true,
      cost: {input: 0, output: 0, cacheRead: 0, cacheWrite: 0},
      compat: {supportsDeveloperRole: false, supportsReasoningEffort: false, maxTokensField: "max_tokens"}
    }]
  };
}

function metrics() {
  const stats = JSON.parse(readFileSync(data + "/last-stats.json", "utf8"));
  const fields = ["prefill_tps", "decode_tps", "first_ms", "total_ms"];
  return "Last adapter request (shared) " + new Date(stats.measured_at).toISOString() + "\n" +
    fields.filter(k => Number.isFinite(stats[k])).map(k => k + " " + stats[k].toFixed(2)).join(" · ");
}

function lookup(request) {
  const path = fileURLToPath(new URL("../runtime/workbench.py", import.meta.url));
  const out = spawnSync("/usr/bin/python3", ["-IB", path], {
    cwd: "/", timeout: 12000, encoding: "utf8",
    input: JSON.stringify(request)
  });
  if (out.status !== 0) throw new Error("Lookup unavailable");
  return out.stdout.trim();
}

function photos(n) {
  const listing = lookup({command:"ls -t /sdcard/DCIM/Camera | head -" + n});
  return JSON.parse(listing).map(row =>
    JSON.stringify(row.name).replace(/[\u007f-\u009f\u202a-\u202e\u2066-\u2069]/g, "?") +
    "  " + row.bytes + " bytes").join("\n") || "No matching photos";
}

export function makeDaily(api,profile,env=process.env) {
  const phoneDaily=profile === "phone" && env.OMP_MOBILE_DAILY === "1";
  // Videos, documents and audio. OMP_MOBILE_FILE_KINDS=0 turns them off.
  const route=(wrap,onPlanned)=>fileKindsOn(env) ?
    withFileKinds(api,planner=>createDaily(api,undefined,wrap(planner)),undefined,{onPlanned}) :
    createDaily(api,undefined,wrap(plan));
  // Picture answers are on unless OMP_MOBILE_PICTURES=0. Without the projector
  // and adapter route on the phone, the reply says they aren't installed.
  return phoneDaily && env.OMP_MOBILE_PICTURES !== "0" ? withPictures(route) : route(planner=>planner);
}

export default function mobile(api) {
  const profile = process.env.OMP_MOBILE_PROFILE;
  const active = ["phone", "assistant", "local", "dgx"].includes(profile);
  const checks = profile === "phone" && process.env.OMP_MOBILE_DAILY === "1"
    ? createPhoneChecks(api, lookup) : undefined;
  api.registerCommand("phone", {
    description: checks ? "Ask for a phone check, then confirm · /phone menu" :
      "Mobile profile, adapter stats, app count or recent photos",
    handler: async (args, ctx) => {
      const notify = text => ctx.ui.notify(text, "info");
      if (!active) return notify("Start a fresh shell session with omp-mobile local, phone, assistant or dgx.");
      const input = args.trim();
      try {
        if (profile==="phone" && process.env.OMP_MOBILE_DAILY==="1" && ["storage","battery"].includes(input)) {
          const args={command:input==="storage" ? "df -h /sdcard" : "termux-battery-status"};
          const native=input==="battery" ? await nativeBattery() : undefined;
          return notify(readSummary(args,native ?? lookup(args),true) || "Reading unavailable.");
        }
        if (input === "stats" && ["phone", "assistant"].includes(profile)) return notify(metrics());
        if (input === "apps") return notify(lookup({op:"apps", query:"--count"}));
        const match = /^photos(?: ([1-9]|10))?$/.exec(input);
        if (match) return notify(photos(match[1] || 5));
        if (checks && !["", "help", "status"].includes(input)) return await checks.run(input, ctx);
        const help = profile==="phone" && process.env.OMP_MOBILE_DAILY==="1"
          ? " · /phone battery · /phone storage · /phone stats\nTry /phone Am I charging? or /phone menu. Enter runs the selected check. Esc cancels."
          : ["phone", "assistant"].includes(profile) ? " · /phone stats" : "";
        notify("Profile " + profile + " · /phone apps · /phone photos [1-10]" + help);
      } catch (err) {
        ctx.ui.notify("Mobile data unavailable. Check local permissions or adapter state.", "warning");
      }
    }
  });
  if (!active) return;
  registerHex(api);
  let createOnly;
  const daily=makeDaily(api,profile);
  if (profile !== "dgx") {
    // Retain existing phone/* session IDs on hosts with a managed registry.
    if (profile === "local" || process.env.OMP_MOBILE_USE_EXISTING !== "1") {
      api.registerProvider("mobile", localProvider(profile));
    }
    createOnly = phoneOutput(api,daily);
  }
  workbench(api, createOnly,daily.consume);
}
