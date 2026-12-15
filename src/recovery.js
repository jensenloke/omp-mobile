// Recovery is scoped to the current request. Only OMP-issued calls and their
// matching workbench receipts count. Assistant text is never executed.
export function messageText(msg) {
  if (typeof msg?.content === "string") return msg.content;
  return (msg?.content || []).filter(c => c.type === "text").map(c => c.text).join("\n");
}

export function inventoryQuestion(text) {
  return /^(?:please )?(?:(?:what|which|how many) (?:apps|applications) (?:do i have installed|are installed)|(?:list|show|count) (?:all )?(?:my )?installed apps)(?: on my phone)?[?.!]?(?: (?:please )?tell me when the inventory was last updated[?.!]?)?$/i.test(text.trim());
}

export function writeConfirmed(result) {
  if (result.isError || result.toolName !== "workbench") return false;
  try {
    const receipt = JSON.parse(messageText(result));
    return receipt.ok === true && Number.isSafeInteger(receipt.bytes) && receipt.bytes > 0;
  } catch { return false; }
}

export function pendingTest(request, history) {
  if (![2,4].includes(history.length) || !/\bphone-lab\b/i.test(request) ||
      !/\b(?:write|create|add) (?:a |the )?(?:unit )?tests? (?:and |then )?run (?:it|them|the tests?)\b/i.test(request) ||
      /\b(?:no|not|never|don.t|without|avoid|only|example|pretend|explain|instead|unless|if|skip|wait|before|except|stop)\b/i.test(request)) return;
  let path;
  for (let i = 0; i < history.length; i += 2) {
    const a = history[i], r = history[i+1];
    if (a.role !== "assistant" || !Array.isArray(a.content) || r.role !== "toolResult") return;
    const calls = a.content.filter(c => c.type === "toolCall");
    const call = calls[0], args = call?.arguments;
    if (calls.length !== 1 || !call.id || call.id !== r.toolCallId || call.name !== "workbench" ||
        args?.op !== "write" || typeof args.path !== "string" || !writeConfirmed(r)) return;
    if (i === 0) {
      const match = /^((?:[A-Za-z0-9_-]+\/)*)((?!test_)[A-Za-z_][A-Za-z0-9_]*\.py)$/.exec(args.path);
      if (!match) return;
      path = match[1] + "test_" + match[2];
    } else if (args.path !== path) return;
  }
  return {op: history.length === 2 ? "write" : "test", path};
}

export function recoveryPrompt(step) {
  if (step.op === "apps")
    return "Use one real workbench call with op=apps query=--count now. Report only the dated snapshot count and timestamp, or say unavailable.";
  return "The requested tests have not run. Call workbench now with op=" + step.op + " path=" + step.path +
    (step.op === "write" ? " and content containing a complete unittest module. Then use op=test on that same path." : ".") +
    " Use real tool calls, no markdown or prose. Report only verified results.";
}

// Gate every tool in the hidden continuation, including extra calls in a batch.
// Advance to a test only after the matching write has actually succeeded.
export function recoveryGate(step) {
  let waiting;
  return {
    call({toolName, toolCallId, input}) {
      const blocked = {block:true, reason:"Recovery is limited to the requested workspace step. Stop and report what remains."};
      if (!step || waiting || !toolCallId || toolName !== "workbench" || input?.op !== step.op) return blocked;
      if (step.op === "apps") {
        if (Object.keys(input).some(k => !["op","query"].includes(k))) return blocked;
        step = null;
        return {input:{op:"apps", query:"--count"}};
      }
      if (input.path !== step.path) return blocked;
      if (step.op === "write") {
        if (Object.keys(input).length !== 3 || typeof input.content !== "string" || !input.content.trim()) return blocked;
        waiting = toolCallId;
      } else {
        if (Object.keys(input).length !== 2) return blocked;
        step = null;
      }
    },
    result(event) {
      if (!waiting || event.toolCallId !== waiting) return;
      waiting = undefined;
      step = writeConfirmed(event) ? {op:"test",path:step.path} : null;
      if (step) return {additionalContext:recoveryPrompt(step)};
    }
  };
}
