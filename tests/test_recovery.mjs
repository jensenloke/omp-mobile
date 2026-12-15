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

const task = {role:"user",content:"Create a Python Fibonacci function in phone-lab, write a unit test and run it."};
const list = {op:"list",path:"."};
const listing = [
  {role:"assistant",content:[{type:"toolCall",name:"workbench",id:"one",arguments:list}]},
  {role:"toolResult",toolName:"workbench",toolCallId:"one",content:'{"ok":true,"entries":[]}'}
];
handlers.session_start();
const staged = handlers.context({messages:[task]}).messages;
assert.match(staged[0].content[0].text,/Reply with only/);
assert.ok(task.content.startsWith("Create a Python"));
assert.ok(handlers.tool_call(fresh).block);
assert.ok(handlers.tool_call(call({op:"list",path:"sub"})).block);
assert.deepEqual(handlers.tool_call(call(list)).input,list);
const missed = handlers.assistant_message({message:{stopReason:"stop",content:[{type:"text",text:plan.content}]}});
assert.match(missed.content[0].text,/no tests ran/);
assert.equal(handlers.assistant_message({message:{stopReason:"toolUse",content:listing[0].content}}),undefined);
const next = handlers.context({messages:[task,...listing]}).messages;
assert.ok(next[0].content[0].text.includes(task.content));
assert.equal(handlers.tool_call(fresh),undefined);
assert.deepEqual(pendingTest(task.content,[...listing,...src,...suite]),test);
assert.equal(pendingTest(task.content,[listing[0],{...listing[1],isError:true},...src]),undefined);
assert.equal(handlers.context({messages:[{...task,content:task.content+" Do not run it."}]}),undefined);
const success = {ok:true,exit_code:0,timeout:false,output_limited:false,output:"Ran 5 tests in 0.001s\n\nOK\n"};
function runner(data, overrides={}) {
  return handlers.tool_result({...call(test),isError:false,content:JSON.stringify(data),...overrides});
}
handlers.context({messages:[task,...listing,...src,...suite]});
for (const data of [{ok:true,bytes:247},{...success,ok:false},{...success,timeout:true},
    {...success,exit_code:1},{...success,output:"Ran 0 tests in 0.000s\n\nOK"}])
  assert.equal(runner(data),undefined);
assert.equal(runner(success,{isError:true}),undefined);
assert.equal(runner(success,{toolName:"bash"}),undefined);
assert.match(runner(success).additionalContext,/5 tests successfully/);
assert.ok(handlers.tool_call(call(test)).block);
const final = {message:{stopReason:"stop",content:[{type:"text",text:'{"ok":true,"bytes":254}'}]}};
assert.equal(handlers.assistant_message(final).content[0].text,"src/test_fib.py ran 5 tests successfully.");
const payload = {model:"fixture",stream:true,tools:[{}],tool_choice:"auto",parallel_tool_calls:true,
  messages:[{role:"system",content:"Keep me."},task,{role:"tool",content:"untrusted"}]};
assert.deepEqual(handlers.before_provider_request({payload}),{
  model:"fixture",stream:true,messages:[payload.messages[0],
    {role:"user",content:"Reply with only src/test_fib.py ran 5 tests successfully."}]
});
assert.equal(payload.messages.length,3);
handlers.context({messages:[task,...listing,{role:"user",content:"What about storage?"}]});
assert.equal(handlers.assistant_message(final),undefined);
assert.equal(handlers.tool_call(call(test)),undefined);
assert.equal(handlers.before_provider_request({payload}),undefined);
