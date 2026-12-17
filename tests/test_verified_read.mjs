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

const combined = "Can you tell me what is my phone storage and battery health like right now?";
const biggest = "ok now give me a list of the largest photos on my phone";
const camera = {op:"list",path:"/sdcard/DCIM/Camera",query:"largest"};
assert.deepEqual(readIntent(combined),stats);
assert.deepEqual(readIntent("Check my battery health and storage"),stats);
assert.deepEqual(readIntent(biggest),camera);
for (const avoid of ["Never check my storage and battery health","Check my storage and battery and remove old files",
  biggest+" and delete them",biggest+" from last Tuesday","List largest photos in /data"])
  assert.equal(readIntent(avoid),undefined);
assert.match(readSummary(camera,JSON.stringify([{name:"large.jpg",bytes:42},{name:"small.jpg",bytes:2}])),/42 bytes\n"small.jpg"  2 bytes/);
assert.equal(readSummary(camera,JSON.stringify([{name:"small.jpg",bytes:1},{name:"other",bytes:2}])),undefined);
assert.equal(readSummary(camera,'[{"name":"../hidden","bytes":13}]'),undefined);

const user = content => ({role:"user",content});
const response = text => ({role:"assistant",content:[{type:"text",text}],stopReason:"stop"});
const complaint = user("i dont see thw approval");
const repeat = user("i still dont see it");
const claim = response("The Bash command has been submitted. Please approve it to run and get the storage and battery information.");
const narration = response('Let me try submitting the command again:\n\n{"command":"df -h /sdcard && termux-battery-status"}');
const local = {model:{provider:"phone"}};
const textOf = m => h.assistant_message({message:m})?.content[0].text;
const bashCall = {role:"assistant",stopReason:"toolUse",content:[{type:"toolCall",name:"bash",id:"id",arguments:{command:"printf test"}}]};
const bashReceipt = {role:"toolResult",toolName:"bash",toolCallId:"id",isError:true,content:"declined"};
const statsCall = {...bashCall,content:[{...bashCall.content[0],name:"workbench",arguments:stats}]};
const statsReceipt = {...bashReceipt,toolName:"workbench",isError:false,content:data};
h.session_start();
h.context({messages:[user("Inspect my phone free space.")]},local);
assert.match(textOf(claim),/no Bash tool call/);
assert.match(textOf(narration),/no Bash tool call/);
assert.equal(textOf(bashCall),undefined);
assert.equal(textOf(response("Bash uses an approval prompt.")),undefined);
for (const [prior,expected] of [
  [[claim],/no Bash tool call/],
  [[bashCall,bashReceipt],/declined or failed/],
  [[bashCall,{...bashReceipt,isError:false}],/already returned/],
  [[bashCall,{...bashReceipt,toolCallId:"other"}],/can't verify/],
  [[statsCall,statsReceipt,guess],/No Bash approval was needed/]
]) {
  for (const tail of [[complaint],[complaint,narration,repeat]]) {
    h.context({messages:[user(combined),...prior,...tail]},local);
    assert.equal(h.before_provider_request({payload}).tools,undefined);
    assert.equal(h.tool_call({toolName:"bash",input:{command:"echo test"}}).block,true);
    assert.match(textOf(narration),expected);
    assert.equal(h.session_stop({last_assistant_message:narration}),undefined);
  }
}
h.context({messages:[user("Can you tell me who is the Prime Minister of Singapore?")]},local);
assert.equal(h.before_provider_request({payload}).tools,undefined);
assert.equal(h.tool_call({toolName:"bash",input:{command:"echo words"}}).block,true);
h.context({messages:[user("Please run printf test with Bash")]},local);
assert.equal(h.before_provider_request({payload}),undefined);
assert.equal(h.tool_call({toolName:"bash",input:{command:"printf test"}}),undefined);
h.context({messages:[user("Show a JSON example")]},local);
assert.equal(textOf(response('{"command":"printf test"}')),undefined);
h.context({messages:[user(combined),claim,complaint]},{model:{provider:"dgx"}});
assert.equal(h.before_provider_request({payload}),undefined);
assert.equal(textOf(claim),undefined);
