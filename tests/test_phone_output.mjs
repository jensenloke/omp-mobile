import {createDaily} from "../src/daily.js";
import * as approval from "../src/approval.js";
import * as reads from "../src/verified-read.js";
import * as recovery from "../src/recovery.js";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {runInNewContext} from "node:vm";
const handlers = {};
let refresh, status;
const jobs = [[2,"35B"],[3,"4B"]];
const code = readFileSync("src/phone-output.js","utf8")
  .replace('import {createDaily} from "./daily.js";','')
  .replace('import {readFileSync} from "node:fs";','')
  .replace(/^import .*(?:recovery|verified-read|approval).js";$/gm,"")
  .replace("export default function phoneOutput","function phoneOutput");
runInNewContext(code+"\nphoneOutput(api);", {
  createDaily, ...recovery, ...reads, ...approval,
  process: {env:{HOME:"/home/probe"}},
  api: {on: (name, fn) => handlers[name] = fn},
  setInterval: fn => { refresh=fn; return 1; },
  clearInterval: () => {refresh=undefined;},
  readFileSync: () => JSON.stringify({jobs,started:Date.now()/1000}),
});
handlers.after_provider_response({headers:{"x-phone-job":"3"}}, {hasUI:true,ui:{setStatus:(_,s)=>status=s}});
assert.match(status, /waiting · 1 ahead/);
jobs.shift();
refresh();
assert.match(status,/active .*0 waiting/);
handlers.turn_end();
assert.equal(refresh,undefined);
assert.equal(status,undefined);
const run = command => handlers.tool_call({toolName:"bash",input:{command}});
assert.ok(run("getprop").input.command.includes("ro.product.model"));
assert.equal(run("getprop ro.build.version.sdk"),undefined);
assert.equal(run("getprop | head"),undefined);
const dump = "[ro.product.model]: [fixture]\n" + "[private.key]: [omitted]\n".repeat(2200);
const messages=[
  {role:"assistant",content:[{type:"toolCall",name:"bash",arguments:{command:"getprop"},id:"example"}]},
  {role:"toolResult",toolName:"bash",toolCallId:"example",content:[{type:"text",text:dump}]},
  {role:"toolResult",toolName:"bash",toolCallId:"other",content:[{type:"text",text:dump}],isError:true}
];
const result=handlers.context({messages}).messages;
assert.ok(result[1].content[0].text.includes("fixture"));
assert.ok(!result[1].content[0].text.includes("private.key"));
assert.ok(result[2].content[0].text.length<4096);
assert.equal(result[2].isError,true);
assert.equal(messages[1].content[0].text,dump);
const change=(path,op="read",name="workbench")=>handlers.tool_call({toolName:name,input:{op,path}});
for (const root of ["phone-lab","~/projects/phone-lab","/home/probe/projects/phone-lab"]) {
  assert.equal(change(root+"/demo/a.py").input.path,"demo/a.py");
  assert.equal(change(root,"list").input.path,".");
  assert.equal(change(root+"/x/../file.py"),undefined);
  assert.equal(change(root+"//tmp"),undefined);
  assert.equal(change(root+"/a.py","read","bash"),undefined);
}
for (const p of ["/data/probe/phone-lab/a.py","phone-lab-backup/a.py","../x","/tmp/a.py","demo/a.py"])
  assert.equal(change(p),undefined);
const ask={role:"user", content:"Check the installed tools on my phone."};
const plan={role:"assistant",stopReason:"stop",content:[{type:"text",text:"Let me check that."}]};
const stop=extra=>handlers.session_stop({messages:[ask,plan],last_assistant_message:plan,...extra});
assert.equal(stop({stop_hook_active:true}),undefined);
assert.equal(stop({messages:[ask,{role:"toolResult",isError:true},plan]}),undefined);
assert.equal(stop({messages:[{role:"user",content:"Don't check my phone"},plan]}),undefined);
assert.equal(stop({messages:[{role:"user",content:"Explain how to check my phone"},plan]}),undefined);
assert.equal(stop({last_assistant_message:{...plan,stopReason:"error"}}),undefined);
assert.equal(stop({last_assistant_message:{...plan,content:"The status is unavailable."}}),undefined);
assert.equal(stop({}).continue,true);
assert.equal(change("a.py","write").block,true);
assert.equal(run("printf hi").block,true);
assert.equal(change("a.py"),undefined);
assert.equal(change("b.py").block,true);
stop({stop_hook_active:true});
assert.equal(change("b.py"),undefined);
