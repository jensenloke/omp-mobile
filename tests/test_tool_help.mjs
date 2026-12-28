import assert from "node:assert/strict";
import phoneOutput from "../src/phone-output.js";
import workbench from "../src/workbench.js";

process.env.OMP_MOBILE_FILES="1";
process.env.OMP_MOBILE_PROFILE="phone";
delete process.env.OMP_COMPACT_TOOLS;
const hooks={};
let work;
workbench({on(){},registerTool(t){work=t;}});
phoneOutput({on:(name,fn)=>hooks[name]=fn});
const model="qwen4-35b-a3b-32k";
const bash={type:"function",function:{name:"bash",parameters:{properties:{command:{type:"string"}}}}};
const wb={type:"function",function:{name:"workbench",description:work.description,parameters:work.parameters}};
const user=content=>({role:"user",content});
const completion=text=>({role:"assistant",stopReason:"stop",content:[{type:"text",text}]});
const question=user("Can you tell me what you can do now? What kinds of tools can you call?");
const generic=completion("A Bash command is sent for approval only when you request one.");
const claim=completion("I submitted a request for approval. Please approve it.");
const example=completion('The tool accepts {"command":"pwd"}.');
const call={role:"assistant",stopReason:"toolUse",content:[{type:"toolCall",name:"bash",id:"call-1"}]};
const result={role:"toolResult",toolName:"bash",toolCallId:"call-1",isError:false,content:"ok"};
function turn(tools=[bash,wb],messages=[question],provider="phone",overrides={}) {
  hooks.context({messages},{model:{provider,id:model}});
  return hooks.before_provider_request({payload:{model,messages,tools,...overrides}});
}
function presented(message) {
  return hooks.assistant_message({message})?.content[0].text;
}
function stop(prompt,answer) {
  return hooks.session_stop({last_assistant_message:answer,messages:[prompt,answer]});
}

for(const msg of [generic,claim,example]) {
  for(const prompt of [question,user("What can you do on my phone?")]) {
    hooks.session_start();
    const menu=turn([wb,bash],[prompt]).tools;
    assert.deepEqual(menu.map(t=>t.function.name),["workbench","bash"]);
    const text=presented(msg);
    assert.ok(text.includes("Workbench") && text.includes("Bash"),text);
    assert.ok(text.includes("No tool was called."),text);
    assert.ok(!text.includes("No Bash approval") && !text.includes("pwd"));
    assert.ok(!text.includes(msg.content[0].text));
    assert.equal(stop(prompt,completion(text)),undefined);
  }
}
// No stale menu across filtered calls, new turns, or session changes.
turn([bash]);
assert.ok(!presented(generic).includes("Workbench"));
turn([wb]);
assert.ok(!presented(generic).includes("Bash"));
process.env.OMP_COMPACT_TOOLS="1";
turn([wb]);
assert.ok(!presented(generic).includes("edit"));
delete process.env.OMP_COMPACT_TOOLS;
// Interactive OMP adds a required intent label to both tools. It does
// not restrict which operations are available or authorize any call.
const traced = structuredClone([bash,wb]);
for (const tool of traced) {
  const params = tool.function.parameters;
  params.properties.i = {type:"string", description:"Intent label"};
  params.required = tool.function.name === "bash" ? ["command","i"] : ["i"];
}
const tracedRequest = turn(traced);
assert.deepEqual(tracedRequest.tools.map(t => t.function.parameters.required), [["command","i"],["i"]]);
const helpWithIntent = presented(generic);
assert.ok(helpWithIntent.includes("Bash can run shell commands after you approve them."));
assert.ok(helpWithIntent.includes("Workbench can check device stats"));
assert.ok(helpWithIntent.includes("edit and test code in phone-lab"));
assert.equal(stop(question,completion(helpWithIntent)),undefined);
traced[0].function.parameters.properties.i.enum = ["restricted"];
traced[1].function.parameters.properties.i.type = "boolean";
turn(traced);
const limited = presented(generic);
assert.ok(!limited.includes("run shell commands") && !limited.includes("edit and test"));
// A restricted tool contract is not evidence for the full set of actions.
for (const narrow of [
  p => { p.properties.op.enum = ["list"]; },
  p => { p.properties.command.const = "free -h"; },
  p => { p.required = ["query"]; },
  p => { p.oneOf = [{required:["review"]}]; }
]) {
  const restricted = structuredClone(wb);
  narrow(restricted.function.parameters);
  turn([restricted]);
  const text = presented(generic);
  assert.ok(text.includes("Workbench") && text.includes("No tool was called."));
  for (const label of ["edit","search","device stats","app details"]) assert.ok(!text.includes(label),text);
}
for (const tools of [[], [{type:"function",function:{name:"workbench"}}]]) {
  turn(tools);
  assert.ok(!presented(generic).includes("Workbench"));
}
turn();
hooks.before_provider_request({payload:{model,messages:[question],tools:[bash,wb],tool_choice:"none"}});
assert.ok(!presented(generic).includes("Workbench"));
turn();
hooks.context({messages:[question]},{model:{provider:"phone",id:model}});
assert.ok(!presented(generic).includes("Workbench"));
turn();
hooks.session_start();
assert.equal(presented(generic),undefined);
turn([bash,wb],[question],"dgx");
assert.equal(presented(generic),undefined);
turn();
assert.equal(presented(completion("I can run tests in the workspace.")),undefined);
assert.equal(presented(call),undefined);
for(const [history,expected] of [
  [[call],"can't verify"],
  [[call,result],"already returned"],
  [[call,{...result,isError:true}],"declined or failed"],
  [[call,{...result,toolCallId:"different"}],"can't verify"]
]) {
  turn([bash,wb],[question,...history]);
  assert.ok(presented(claim).includes(expected));
}
const followup = user("Where is the Bash approval?");
assert.equal(turn([bash,wb],[question,claim,followup]).tools,undefined);
assert.ok(presented(claim).includes("no Bash tool call"));
assert.equal(hooks.tool_call({toolName:"bash",input:{command:"pwd"}}).block,true);
assert.equal(stop(followup,claim),undefined);

// Explicit bounded reads still require their exact arguments and one retry.
// The synthetic provider may reply with approval prose, but it cannot satisfy a read.
for(const text of ["What is my battery percentage?", "Show my phone stats", "How many apps are installed?"]) {
  hooks.session_start();
  const prompt=user(text);
  const payload=turn([bash,wb],[prompt]);
  assert.equal(payload.tool_choice,"required");
  assert.deepEqual(payload.tools.map(t=>t.function.name),["workbench"]);
  assert.ok(presented(claim).includes("couldn't verify"));
  assert.equal(stop(prompt,claim)?.continue,true);
  assert.equal(stop(prompt,claim),undefined);
}
// Plain action narration still gets the existing restricted continuation.
hooks.session_start();
const live=user("Check the installed Git version on my phone.");
const plan=completion("Let me check that.");
turn([bash,wb],[live]);
assert.equal(presented(plan),undefined);
assert.equal(stop(live,plan)?.continue,true);
assert.equal(hooks.tool_call({toolName:"bash",input:{command:"pwd"}}).block,true);
hooks.session_start();
turn([bash,wb],[live]);
assert.equal(stop(live,completion("I can use Workbench. Let me check that."))?.continue,true);
hooks.session_start();
const capability = user("What can you do on my phone?");
turn([bash,wb],[capability]);
const sample = completion('For example, {"op":"list","path":"."}.');
assert.equal(presented(sample),undefined);
assert.equal(stop(capability,sample),undefined);
hooks.session_start();
turn([bash,wb],[live]);
const text=presented(example);
assert.ok(text.includes("No tool was called."));
assert.equal(stop(live,completion(text)),undefined);

// The same old replay cue is still available on the legacy profile.
const available=completion("I can run tests with Workbench.");
const help=user("What can you do on my phone?");
for(const id of [model,"qwen3.5-4b-32k"]) {
  hooks.session_start();
  hooks.context({messages:[help]},{model:{id,provider:"phone"}});
  hooks.before_provider_request({payload:{model:id,messages:[help],tools:[bash,wb]}});
  assert.equal(presented(available),undefined);
  assert.equal(stop(help,available)?.continue,id===model?undefined:true);
}

// A real receipt for a requested read still wins over any later claim.
hooks.session_start();
const battery=user("What's my battery percentage?");
const fixed=turn([bash,wb],[battery]);
assert.equal(fixed.tool_choice,"required");
const read={toolName:"workbench",toolCallId:"battery-fixture",input:{command:"termux-battery-status"}};
assert.equal(hooks.tool_call(read),undefined);
hooks.tool_result({...read,isError:false,content:[{type:"text",text:'{"percentage":62,"status":"DISCHARGING"}'}]});
assert.ok(presented(claim).includes("62% charged"));
assert.equal(stop(battery,claim),undefined);
