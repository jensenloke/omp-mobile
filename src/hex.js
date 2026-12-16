import {execFile} from "node:child_process";
import {promisify} from "node:util";
import {fileURLToPath} from "node:url";

const execute = promisify(execFile);
const script = fileURLToPath(new URL("../runtime/hex.py",import.meta.url));

async function request(signal) {
  const {stdout} = await execute("/usr/bin/python3",["-IB",script,"--dictate"],
    {signal,timeout:122000,maxBuffer:65536,encoding:"utf8"});
  return stdout.trim();
}

// Keep the answer in the same composer. Never synthesize Enter, execute speech,
// copy it to the clipboard, or re-route a cancelled request to another engine.
export function registerHex(api, getSpeech = request) {
  let active;
  api.on("session_shutdown", () => active?.abort());
  const handler = async ctx => {
    if (!ctx.hasUI || active) return;
    const editor = ctx.ui;
    const own = new AbortController();
    active = own;
    editor.setStatus("hex", "Hex · speak, then tap ✓");
    try {
      const response = await getSpeech(own.signal);
      if (own.signal.aborted) return;
      if (response === "CANCEL") return;
      if (response === "DISABLED") return editor.notify("Enable Answer apps’ speech requests in Hex → Labs → Keyboard.", "warning");
      if (response === "UNAVAILABLE") return editor.notify("Install OMP Hex Bridge and keep Termux visible.", "warning");
      if (response === "LONG") return editor.notify("Dictation too long. Try a shorter phrase.", "warning");
      if (!response.startsWith("TEXT ")) throw new Error("Missing transcript");
      const text = response.slice(5).replace(/[\u0000-\u001f\u007f-\u009f\u2028\u2029]+/g, " ").trim();
      if (text) editor.pasteToEditor(text);
    } catch {
      if (!own.signal.aborted) editor.notify("Hex did not respond. Check OMP Hex Bridge and try again with Termux visible.", "warning");
    } finally {
      if (active === own) active = undefined;
      if (!own.signal.aborted) editor.setStatus("hex", undefined);
    }
  };
  api.registerShortcut("f12", {description:"Dictate into the OMP prompt with Hex",handler});
  api.registerCommand("hex", {description:"Dictate into this prompt with Hex",handler:(_args,ctx) => handler(ctx)});
}
