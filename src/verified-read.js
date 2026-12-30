// These requests have a single, bounded answer. Do not infer an operation from
// assistant text, partial matches, file contents or an earlier conversation.
import {inventoryQuestion, messageText} from "./recovery.js";

export function readIntent(text, workspaceOnly=false) {
  if (text.length > 200 || /[\r\n]/.test(text)) return;
  if (inventoryQuestion(text)) return {op:"apps",query:"--count"};
  const q = text.toLowerCase().trim().replace(/’/g,"'").replace(/ +/g," ")
    .replace(/^(?:please )?(?:(?:can|could|would) you |are you able to )?/, "")
    .replace(/(?: (?:right now|now|please))?[.?!]*$/, "");
  if (/^(?:ok(?:ay)? )?(?:now )?(?:give me a list of|list|show(?: me)?|find) (?:the |my )?(?:10 )?(?:largest|biggest) (?:camera )?photos(?: on my phone)?$/.test(q))
    return {op:"list",path:"/sdcard/DCIM/Camera",query:"largest"};
  if (/^(?:list|show) (?:the |my )?(?:phone-lab )?workspace(?: using (?:workbench|the available function))?$/.test(q) ||
      /^(?:(?:list|show|check)(?: me)? (?:the )?(?:(?:files|contents|directory|files and folders) (?:in|of) )?|what(?:'s|s| is| files are) in )(?:my )?phone-lab(?: directory| folder)?$/.test(q))
    return {op:"list",path:"."};
  const photo = /^(?:show|list|find)(?: me)? (?:my |the )?(?:(?:last|latest|most recent) (10|[1-9]|five)|(10|[1-9]|five) (?:latest|most recent)) (?:camera )?photos(?: (?:with |and show (?:their )?)(?:filenames and )?sizes(?: in bytes)?)?$/.exec(q);
  if (photo) {
    const n = photo[1] || photo[2];
    return {command:"ls -t /sdcard/DCIM/Camera | head -" + (n === "five" ? 5 : n)};
  }
  if (workspaceOnly) return;
  // Match the entire question. Combining two approved reads must never
  // turn an embedded command or a negated request into a lookup.
  if (/^(?:(?:tell me )?(?:what(?:'s| is| are)|how(?:'s| is| are)) |(?:check|show(?: me)?|tell me about|give me) )?(?:(?:my|the|this) )?(?:phone(?:'s)? )?(?:(?:storage(?: space)?|free space) (?:and|&) (?:my )?battery(?: health| status| level)?|battery(?: health| status| level)? (?:and|&) (?:my )?(?:storage(?: space)?|free space))(?: like)?$/.test(q))
    return {op:"device_stats"};
  if (/^(?:(?:check|show(?: me)?|tell me) (?:my |the )?|(?:what(?:'s|s| is| about)|how(?:'s| is)) (?:my |the ))(?:current )?(?:phone(?:'s)? )?battery(?: (?:charge|percentage|level|status|health|temperature|percent)(?: and (?:temperature|health|charge))?)?$/.test(q))
    return {command:"termux-battery-status"};
  if (/^(?:(?:show(?: me)?|give me|tell me (?:more )?about|what(?:'s|s| are| is)|check) )?(?:my |this |the )?(?:phone|device)(?:'s)? (?:stats|statistics|status|specs|details|overview)$/.test(q))
    return {op:"device_stats"};
  if (/^(?:(?:check|show(?: me)?) (?:my )?(?:phone )?(?:storage|free space)|how much (?:free )?(?:storage|space)(?: do i have(?: left)?| is (?:left|free|available))(?: on my phone)?)$/.test(q))
    return {command:"df -h /sdcard"};
}

function battery(text, power = false) {
  const b = JSON.parse(text);
  if (!b || b.present === false || b.error || !Number.isFinite(b.percentage) ||
      b.percentage < 0 || b.percentage > 100) return;
  const label = v => typeof v === "string" && /^[A-Z_]{1,32}$/.test(v)
    ? v.toLowerCase().replaceAll("_"," ") : "unavailable";
  const plugged = power && b.plugged ? " · " + label(b.plugged) : "";
  return b.percentage + "% charged · " + label(b.status) + plugged +
    (Number.isFinite(b.temperature) ? " · " + b.temperature + "°C" : "") +
    "\nAndroid battery health " + label(b.health) + ". Maximum capacity is unavailable here.";
}

export function storageFields(text) {
  const row = text?.split("\n").find(line => /^\S+\s+(?:[\d.]+[KMGTPE]?\s+){3}\d+%\s+\S+$/.test(line));
  if (row) {
    const [,total,occupied,free,used] = row.split(/\s+/);
    return {total,occupied,free,used};
  }
}

function storage(text) {
  const fields = storageFields(text);
  if (fields) {
    const {total,free,used} = fields;
    return "Shared storage " + free + " free of " + total + " (" + used + " used)";
  }
}

export function readSummary(args, text, power = false) {
  try {
    if (args.command === "termux-battery-status") return battery(text, power);
    if (args.command === "df -h /sdcard") return storage(text);
    if (args.op === "device_stats") {
      const data = JSON.parse(text);
      const field = key => typeof data[key] === "string" && /^[\w. -]{1,64}$/.test(data[key]) ? data[key] : "unavailable";
      const mem = data["free -h"]?.match(/^Mem:\s+([\d.]+\w*)\s+(?:\S+\s+){4}([\d.]+\w*)/m);
      let charge;
      try { charge = battery(data["termux-battery-status"] || "null"); } catch { /* partial lookup */ }
      const disk = storage(data["df -h /sdcard"]);
      if (!mem && !charge && !disk && field("getprop ro.product.model") === "unavailable") return;
      return [field("getprop ro.product.model") + " · " + field("getprop ro.soc.model") +
        " · Android " + field("getprop ro.build.version.release"), charge || "Battery unavailable",
        mem ? "RAM " + mem[2] + " available of " + mem[1] : "RAM unavailable", disk || "Storage unavailable"].join("\n");
    }
    if (args.op === "apps" && /^App snapshot [\dT:+.-]+ \(not live\)\. \d+ entr(?:y|ies)\.$/.test(text)) return text;
    if (args.op === "list" && args.query === "largest") {
      const rows = JSON.parse(text);
      if (!Array.isArray(rows) || rows.length > 10 || !rows.every((r,i) =>
        typeof r?.name === "string" && !/[\/]/.test(r.name) && Number.isSafeInteger(r.bytes) &&
        r.bytes >= 0 && (!i || rows[i-1].bytes >= r.bytes))) return;
      return rows.length ? "Largest photos in DCIM/Camera (up to 10)\n" + rows.map(r =>
        JSON.stringify(r.name).replace(/[\u007f-\u009f\u202a-\u202e\u2066-\u2069]/g,"?") + "  " + r.bytes + " bytes").join("\n")
        : "No matching photos in DCIM/Camera.";
    }
    if (args.op === "list") {
      const data = JSON.parse(text);
      if (data.ok !== true || !Array.isArray(data.entries) ||
          !data.entries.every(e => ["file","directory"].includes(e.type) && typeof e.name === "string" &&
            /^[\w.-]{1,128}$/.test(e.name))) return;
      return data.entries.map(e => e.name + (e.type === "directory" ? "/" : "")).join("\n") || "No entries in phone-lab.";
    }
    if (args.command?.startsWith("ls -t ") && text.startsWith("Latest camera photos by modification time, filenames and sizes in bytes:\n") &&
        text.endsWith("\nListing complete. Report these rows directly."))
      return text.slice(0,text.lastIndexOf("\n")).replace(/[\u007f-\u009f\u202a-\u202e\u2066-\u2069]/g,"?");
  } catch { /* malformed or missing device reading */ }
}

const failure = "I couldn't verify this lookup. Check the Phone workspace result.";
const denied = {block:true, reason:"Only the requested read-only workbench lookup is allowed once."};

export function verifiedRead(args, power = false) {
  let id, answer, attempted = false, retried = false;
  const keys = Object.keys(args);
  const matches = input => input && Object.keys(input).length === keys.length && keys.every(k => args[k] === input[k]);
  return {
    observe(history) {
      // OMP can reject a call before the extension receives tool_call. A
      // recorded attempt still closes the gate and must never be retried.
      if (history.some(m => m.role === "toolResult" || (m.role === "assistant" &&
          Array.isArray(m.content) && m.content.some(c => c.type === "toolCall")))) attempted = true;
    },
    request(payload) {
      const {tools,tool_choice,parallel_tool_calls,messages,max_completion_tokens,...base} = payload;
      if (attempted) {
        // Acknowledge the tool result with no further actions. Only a local
        // receipt determines the displayed answer, including on failure.
        const last = messages.at(-1);
        const summary = answer || failure;
        const pair = last?.role === "tool" && id && last.tool_call_id === id &&
          messages.at(-2)?.tool_calls?.length === 1 && messages.at(-2).tool_calls[0].id === id
          ? [messages.at(-2), {...last,content:summary.length <= 1024 ? summary : "Result displayed locally."}] : [];
        return {...base, max_tokens:12, messages:[
          {role:"user",content:"Acknowledge this lookup with only OK."}, ...pair]};
      }
      if (!Array.isArray(tools) || !tools.some(t => t.function?.name === "workbench") ||
          (tool_choice && !["auto","required"].includes(tool_choice) && tool_choice.function?.name !== "workbench")) return;
      const parameters = {type:"object",properties:Object.fromEntries(keys.map(k =>
        [k,{type:"string",enum:[args[k]]}])),required:keys,additionalProperties:false};
      return {...base,max_tokens:128,tool_choice:"required",tools:[{type:"function",
        function:{name:"workbench",description:"Perform the requested read-only lookup once.",parameters}}],
        messages:[{role:"user",content:(retried ? "No lookup ran. " : "") +
          "Call workbench with exactly these arguments. " + JSON.stringify(args)}]};
    },
    call(event) {
      if (attempted) return denied;
      attempted = true;
      if (event.toolName !== "workbench" || !event.toolCallId || !matches(event.input)) return denied;
      id = event.toolCallId;
    },
    result(event) {
      if (!id || answer || event.toolName !== "workbench" || event.toolCallId !== id) return;
      answer = !event.isError && matches(event.input) && readSummary(args,messageText(event),power) || failure;
    },
    report() { return answer || failure; },
    retry() {
      if (attempted || retried) return false;
      retried = true;
      return true;
    }
  };
}

export function powerQuery(text) {
  // A closed vocabulary keeps compound tasks, negation and quotes out of
  // the fixed native status lookup. It never constructs a shell command.
  return text.length <= 160 && /\b(?:charging|plugged|charger|unplugged)\b/i.test(text) &&
    /^(?:\b(?:what|is|are|the|this|my|phone|device|it|its|please|now|right|currently|current|check|show|tell|me|and|status|battery|power|charging|charger|connected|plugged|unplugged|in|into|to|a|usb|supply|level|percentage)\b|[ .,?!])+$/i.test(text);
}
