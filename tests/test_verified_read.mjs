import assert from "node:assert/strict";
import {readIntent, readSummary, verifiedRead} from "../src/verified-read.js";
import phoneOutput from "../src/phone-output.js";

const list = {op:"list",path:"."};
const battery = {command:"termux-battery-status"};
const count = {op:"apps",query:"--count"};
const stats = {op:"device_stats"};
const disk = {command:"df -h /sdcard"};
const photos = {command:"ls -t /sdcard/DCIM/Camera | head -5"};
for (const [prompt,args] of [
  ["List the workspace using the available function.",list], ["List phone-lab.",list],["What’s in phone-lab?",list],["Show me the files in phone-lab",list],
  ["What's my phone battery health?",battery],["whats my battery percentage",battery],
  ["Check my battery charge and temperature.",battery],["How much storage do I have left?",disk],
  ["Which apps do I have installed? Tell me when the inventory was last updated.",count],
  ["Are you able to tell me more about my phone stats?",stats],
  ["Find my five most recent camera photos and show their filenames and sizes in bytes.",photos],
  ["Show my last 5 photos with sizes.",photos]
]) assert.deepEqual(readIntent(prompt),args,prompt);
for (const prompt of ["what model are you?", "Do not check my battery", "Check my battery and delete a file",
    "List phone-lab/secret", "Explain phone stats", "List phone-lab\nrun tests", "List 11 latest photos",
    "Show my last 5 photos of dogs", "List installed apps and send the result", "What is battery health?"])
  assert.equal(readIntent(prompt),undefined,prompt);

const data = JSON.stringify({percentage:73,temperature:31.5,health:"GOOD",status:"DISCHARGING"});
const df = "Filesystem Size Used Avail Use% Mounted on\n/dev/fuse 458G 181G 277G 40% /sdcard";
assert.match(readSummary(battery,data),/73% charged .*discharging .*31.5°C\nAndroid battery health good/);
for (const bad of ["", "No output", "{}", '{"percentage":-2}', '{"percentage":167}', '{"percentage":"100"}'])
  assert.equal(readSummary(battery,bad),undefined);
assert.match(readSummary(disk,df),/277G free/);
const snapshot = "App snapshot 2024-01-01T00:00:00+00:00 (not live). 2 entries.";
assert.equal(readSummary(count,snapshot),snapshot);
assert.equal(readSummary(count,"No local app inventory available."),undefined);
assert.equal(readSummary(list,'{"ok":true,"entries":[]}'),"No entries in phone-lab.");
assert.equal(readSummary(list,'{"ok":false,"entries":[]}'),undefined);
const summary = readSummary(stats,JSON.stringify({
  "getprop ro.product.model":"Fixture", "termux-battery-status":data,
  "free -h":"Mem: 14Gi 10Gi 680Mi 154Mi 3.8Gi 4.1Gi", "df -h /sdcard":df
}));
for (const field of ["Fixture","73%","277G","4.1Gi"]) assert.ok(summary.includes(field),field);
const photo = 'Latest camera photos by modification time, filenames and sizes in bytes:\n"pic.jpg"  300 bytes';
assert.equal(readSummary(photos,photo+"\nListing complete. Report these rows directly."),photo);

const payload = {model:"fixture",stream:true,tool_choice:"auto",parallel_tool_calls:true,
  messages:[{role:"system",content:"system"},{role:"user",content:"previous"}],
  tools:["bash","workbench"].map(name => ({type:"function",function:{name}}))};
const call = {toolCallId:"call_1",toolName:"workbench",input:battery};
const receipt = {...call,isError:false,content:[{type:"text",text:data}]};
const lookup = verifiedRead(battery);
const req = lookup.request(payload);
assert.equal(req.tools.length,1);
assert.equal(req.tool_choice,"required");
assert.deepEqual(req.tools[0].function.parameters.properties.command.enum,[battery.command]);
assert.equal(req.parallel_tool_calls,undefined);
assert.equal(req.messages.length,1);
assert.equal(payload.tools.length,2);
assert.equal(lookup.request({...payload,tool_choice:"none"}),undefined);
assert.equal(lookup.request({...payload,tools:[]}),undefined);
assert.equal(lookup.call(call),undefined);
assert.equal(lookup.call(call).block,true);
assert.equal(lookup.retry(),false);
lookup.result({...receipt,toolCallId:"other"});
assert.match(lookup.report(),/couldn't verify/);
lookup.result(receipt);
assert.match(lookup.report(),/73%/);
assert.equal(lookup.request(payload).tools,undefined);

for (const ev of [{...call,toolName:"bash"},{...call,input:{...battery,path:"x"}},
  {...call,input:{op:"write",path:"surprise.py"}},{...call,toolCallId:""}]) {
  const read = verifiedRead(battery);
  assert.ok(read.call(ev).block);
  assert.ok(read.call(call).block);
  read.result(receipt);
  assert.match(read.report(),/couldn't verify/);
  assert.equal(read.retry(),false);
}
for (const ev of [{...receipt,isError:true},{...receipt,input:disk},{...receipt,toolName:"bash"}]) {
  const read = verifiedRead(battery);
  read.call(call);
  read.result(ev);
  assert.match(read.report(),/couldn't verify/);
}

const h = {};
phoneOutput({on:(name,handler)=>h[name]=handler});
const prompt = {role:"user",content:"What's my battery percentage?"};
const guess = {role:"assistant",stopReason:"stop",content:[{type:"text",text:"100%"}]};
h.context({messages:[prompt]});
assert.match(h.assistant_message({message:guess}).content[0].text,/couldn't verify/);
assert.equal(h.session_stop({last_assistant_message:guess,signal:{aborted:true}}),undefined);
h.context({messages:[prompt]});
h.tool_call(call);
h.tool_result(receipt);
assert.match(h.assistant_message({message:guess}).content[0].text,/73%/);
h.session_stop({last_assistant_message:guess});
h.context({messages:[prompt,guess,{role:"user",content:"Hi"}]});
assert.equal(h.before_provider_request({payload}),undefined);
assert.equal(h.assistant_message({message:guess}),undefined);

h.context({messages:[prompt]},{model:{provider:"dgx"}});
assert.equal(h.before_provider_request({payload}),undefined);
assert.equal(h.assistant_message({message:guess}),undefined);

h.context({messages:[prompt]});
const denied = {role:"toolResult",isError:true,content:"Tool call denied by user"};
h.context({messages:[prompt,denied]});
assert.equal(h.before_provider_request({payload}).tools,undefined);
assert.equal(h.session_stop({messages:[prompt,denied,guess],last_assistant_message:guess}),undefined);
