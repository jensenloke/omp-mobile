import assert from "node:assert/strict";
import {inventoryQuestion, pendingTest, recoveryGate} from "../src/recovery.js";
import phoneOutput from "../src/phone-output.js";

const question = "Which apps do I have installed? Tell me when the inventory was last updated.";
assert.ok(inventoryQuestion(question));
for (const q of ["Is Termux installed?", "Do not list installed apps.", "Show installed apps and delete one."])
  assert.equal(inventoryQuestion(q),false);
const handlers = {};
phoneOutput({on:(k,f) => handlers[k] = f});
const plan = {role:"assistant",content:'I will do that. {"op":"write","path":"unsafe.py"}',stopReason:"stop"};
const stop = (q, history, extra={}) => handlers.session_stop({
  messages:[{role:"user",content:q},...history,plan],last_assistant_message:plan,...extra
});
const call = (input, id="ok") => ({toolName:"workbench",toolCallId:id,input});
const all = call({op:"apps",query:"all"});
assert.equal(stop(question,[]).continue,true);
assert.equal(handlers.tool_call(all).input.query,"--count");
assert.ok(handlers.tool_call(all).block);
stop(question,[],{stop_hook_active:true});
handlers.context({messages:[{role:"user",content:"Is Gallery installed?"}]});
assert.equal(handlers.tool_call(call({op:"apps",query:"Gallery"})),undefined);

const prompt = "In phone-lab create a Python function, write a unit test and run it.";
function pair(path, change={}) {
  return [{role:"assistant",content:[{type:"toolCall",name:"workbench",id:path,arguments:{op:"write",path}}]},
    {role:"toolResult",toolName:"workbench",toolCallId:path,content:'{"ok":true,"bytes":12}',...change}];
}
const src = pair("src/fib.py"), suite = pair("src/test_fib.py");
const write = {op:"write",path:"src/test_fib.py"};
const test = {...write,op:"test"};
assert.deepEqual(pendingTest(prompt,src),write);
assert.deepEqual(pendingTest(prompt,[...src,...suite]),test);
for (const history of [[],pair("../fib.py"),suite,pair("x.py",{isError:true}),
    pair("x.py",{toolCallId:"wrong"}), pair("x.py",{content:"Tool call denied by user"}),
    pair("x.py",{content:'{"ok":true,"bytes":0}'}),[...src,...pair("test_other.py")]])
  assert.equal(pendingTest(prompt,history),undefined);
for (const q of [prompt+" Don't run it.", "Show an example. "+prompt, "Write a unit test and run it."])
  assert.equal(pendingTest(q,src),undefined);
assert.equal(stop(prompt,src,{signal:{aborted:true}}),undefined);
assert.equal(stop(prompt,src,{stop_hook_active:true}),undefined);
assert.equal(stop(prompt,src).continue,true);
assert.ok(handlers.tool_call({...call(write),toolName:"bash"}).block);
assert.ok(handlers.tool_call(call({...write,content:"  "})).block);
assert.ok(handlers.tool_call(call({...write,content:"x",path:"bad.py"})).block);
assert.ok(handlers.tool_call(call(test)).block);
const fresh = call({...write,content:"import unittest"});
assert.equal(handlers.tool_call(fresh),undefined);
assert.ok(handlers.tool_call(fresh).block);
handlers.tool_result({...suite[1],toolCallId:"mismatch"});
assert.ok(handlers.tool_call(call(test)).block);
handlers.tool_result({...suite[1],toolCallId:"ok"});
assert.equal(handlers.tool_call(call(test)),undefined);
assert.ok(handlers.tool_call(call(test)).block);
const failed = recoveryGate(write);
failed.call(fresh);
failed.result({...suite[1],toolCallId:"ok",isError:true});
assert.ok(failed.call(call(test)).block);
