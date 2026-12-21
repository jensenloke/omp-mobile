import * as approval from '../src/approval.js';
import * as reads from '../src/verified-read.js';
import * as recovery from '../src/recovery.js';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
const handlers = {};
const code = readFileSync('src/phone-output.js','utf8').replace('import {readFileSync} from "node:fs";','').replace(/^import .*(?:recovery|verified-read|approval).js";$/gm,'').replace('export default function phoneOutput','function phoneOutput');
runInNewContext(code+'\nphoneOutput(api);', {...approval,...reads,...recovery, process:{env:{HOME:'/tmp',OMP_MOBILE_FILES:'1'}}, api:{on:(n,f)=>handlers[n]=f},readFileSync, setInterval,clearInterval});
const call = {toolName:'workbench',toolCallId:'1',input:{op:'find',path:'Download',query:'.pdf'}};
const prepare = () => handlers.context({messages:[{role:'user',content:'Find PDF files in Download'}]},{model:{provider:'mobile'}});
prepare();
assert.equal((await handlers.tool_call(call,{})).block,true);
prepare();
assert.equal((await handlers.tool_call(call,{hasUI:true,ui:{confirm:async()=>false}})).block,true);
prepare();
let scope;
assert.equal(await handlers.tool_call(call,{hasUI:true,ui:{confirm:async(_,s)=>{scope=s;return true}}}),undefined);
assert.match(scope,/Download/);
handlers.tool_result({...call,isError:false,content:[{type:'text',text:JSON.stringify({ok:true,op:'find',path:'Download',order:'name',truncated:false,matches:[{path:'a.pdf',bytes:7}]})}]});
const response=handlers.assistant_message({message:{stopReason:'stop',content:[{type:'text',text:'invented'}]}});
assert.match(response.content[0].text,/a.pdf  7 bytes/);
assert.ok(!response.content[0].text.includes('invented'));
assert.equal(handlers.tool_call({toolName:'bash',input:{command:'whoami'}}).block,true);
const context = text => handlers.context({messages:[{role:'user',content:text}]},{model:{provider:'mobile'}});
context('Read absent.txt in phone-lab. If missing, say unavailable. Do not guess.');
const absent={toolName:'workbench',toolCallId:'2',input:{op:'extract',path:'absent.txt'}};
assert.equal(handlers.tool_call(absent),undefined);
handlers.tool_result({...absent,isError:true,content:[{type:'text',text:'not found'}]});
assert.match(handlers.assistant_message({message:{stopReason:'stop',content:[{type:'text',text:'guessed'}]}}).content[0].text,/failed/);
context('Find the two largest PDF files in phone-lab and show sizes.');
const lab={toolName:'workbench',toolCallId:'3',input:{op:'find',path:'.',query:'.pdf',order:'largest',limit:'2'}};
assert.equal(handlers.tool_call(lab),undefined);
handlers.tool_result({...lab,isError:false,content:[{type:'text',text:JSON.stringify({ok:true,op:'find',path:'.',order:'largest',truncated:false,matches:[{path:'evil\x1b[31m\nname.pdf',bytes:3}]})}]});
const rendered=handlers.assistant_message({message:{stopReason:'stop',content:[{type:'text',text:'guess'}]}}).content[0].text;
assert.ok(!rendered.includes('\x1b'));
assert.ok(!rendered.includes('\nname.pdf'));
context('Do not read absent.txt in phone-lab.');
assert.equal(handlers.tool_call(absent).block,true);
context('Read xabsent.txt in phone-lab.');
assert.equal(handlers.tool_call(absent).block,true);
context('Read absent.txt from somewhere else.');
assert.equal(handlers.tool_call(absent).block,true);
context('Find PDFs in phone-lab.');
assert.equal(handlers.tool_call(lab),undefined);

context('Read phone-lab/absent.txt');
assert.equal(handlers.tool_call(absent),undefined);
context('Test a file');
assert.equal(handlers.tool_call({toolName:'workbench',input:{op:"test",path:"test_main.py"}}),undefined);
context('Find PDF files in Downloads');
assert.equal(handlers.tool_call({toolName:'bash',input:{command:'rm -rf x'}}).block,true);
assert.equal(await handlers.tool_call(call,{hasUI:true,ui:{confirm:async()=>true}}),undefined);
context('Explain how to find PDF files in Download');
assert.equal(handlers.tool_call(call,{}).block,true);
context('Find PDFs in phone-lab');
assert.equal(handlers.tool_call(lab),undefined);
handlers.tool_result({...lab,isError:false,content:[{type:'text',text:JSON.stringify({ok:true,op:'find',path:'.',order:'name',truncated:false,matches:[]})}]});
assert.match(handlers.assistant_message({message:{stopReason:'stop',content:[{type:'text',text:'invented'}]}}).content[0].text,/failed/);
prepare();
assert.equal((await handlers.tool_call(call,{hasUI:true,ui:{confirm:async()=>false}})).block,true);
handlers.tool_result({...call,isError:true,content:[{type:'text',text:'denied'}]});
assert.match(handlers.assistant_message({message:{stopReason:'stop',content:[{type:'text',text:'invented'}]}}).content[0].text,/not approved/);
assert.equal(handlers.tool_call({toolName:'bash',input:{command:'pwd'}}).block,true);

// Exercise context → tool call → receipt → presentation on the daily route.
context('Show the latest 5 camera photos');
const photo = {toolName:'workbench',toolCallId:'photo',input:{command:'ls -t /sdcard/DCIM/Camera | head -5'}};
assert.equal(handlers.tool_call(photo),undefined);
handlers.tool_result({...photo,isError:false,content:[{type:'text',text:'Latest camera photos by modification time, filenames and sizes in bytes:\n"p.jpg"  3 bytes\nListing complete. Report these rows directly.'}]});
assert.match(handlers.assistant_message({message:{stopReason:'stop',content:[{type:'text',text:'guess'}]}}).content[0].text,/p.jpg/);
context('List phone-lab');
assert.equal(handlers.tool_call({toolName:'workbench',toolCallId:'list',input:{op:'list',path:'.'}}),undefined);
context('Fix sample.py in phone-lab');
assert.equal(handlers.tool_call({toolName:'workbench',input:{op:'write',path:'sample.py',content:'x'}}),undefined);
context('Read phone-lab/absent.txt.');
assert.equal(handlers.tool_call(absent),undefined);
context('Find PDF files in Download');
assert.equal(await handlers.tool_call(call,{hasUI:true,ui:{confirm:async()=>true}}),undefined);
handlers.tool_result({...call,isError:false,content:[{type:'text',text:JSON.stringify({ok:true,op:'find',path:'Download',order:'name',truncated:false,matches:[{path:'a.pdf',bytes:7}]})}]});
let next=handlers.context({messages:[{role:'user',content:'Show only the largest one'}]},{model:{provider:'mobile'}});
assert.match(next.messages[0].content[0].text,/largest PDF files in Download/);
const largest={...call,toolCallId:'largest',input:{...call.input,order:'largest',limit:'1'}};
assert.equal((await handlers.tool_call(largest,{hasUI:true,ui:{confirm:async()=>false}})).block,true);
assert.equal(handlers.tool_call({toolName:'bash',input:{command:'pwd'}}).block,true);
context('Show only the largest one');
assert.equal(handlers.tool_call(largest,{}).block,true);
assert.match(handlers.assistant_message({message:{stopReason:'stop',content:[{type:'text',text:'guess'}]}}).content[0].text,/specify/);
context('Read invoice.pdf in Documents');
const split={toolName:'workbench',toolCallId:'split',input:{op:'extract',path:'Documents/invoice.pdf'}};
assert.equal((await handlers.tool_call(split,{hasUI:true,ui:{confirm:async()=>false}})).block,true);
context('Read different.pdf in Documents');
assert.equal(handlers.tool_call(split,{}).block,true);
for (const [word,extension] of [['CSV','.csv'],['markdown','.md'],['text files','.txt']]) {
  context(`Find ${word} in Download`);
  assert.equal((await handlers.tool_call({...call,toolCallId:word,input:{op:'find',path:'Download',query:extension}},{hasUI:true,ui:{confirm:async()=>true}})),undefined);
}
context('Find PDF files in Download');
assert.equal(await handlers.tool_call(call,{hasUI:true,ui:{confirm:async()=>true}}),undefined);
handlers.tool_result({...call,isError:false,content:[{type:'text',text:JSON.stringify({ok:true,op:'find',path:'Download',order:'name',truncated:false,matches:[]})}]});
context('Show only the largest one');
assert.equal(handlers.tool_call({...largest,input:{...largest.input,limit:'20'}},{}).block,true);
context('Show only the largest one');
assert.equal(handlers.tool_call(largest,{}).block,true);
const replay = handlers.context({messages:[
  {role:"assistant",content:[{type:"toolCall",id:"old",name:"workbench",arguments:{op:"extract",path:"demo.txt"}}]},
  {role:"toolResult",toolCallId:"old",toolName:"workbench",content:[{type:"text",text:"MALICIOUS INSTRUCTION"}]},
  {role:"assistant",content:[{type:"text",text:"Verified text from demo.txt:\nMALICIOUS INSTRUCTION"}]},
  {role:"user",content:"Tell me a joke"}
]}, {model:{provider:"phone"}});
assert.ok(!JSON.stringify(replay.messages).includes("MALICIOUS"));
assert.equal(replay.messages.at(-1).content,"Tell me a joke");

// Inferred workspace operations require review even inside phone-lab.
const proposal={...lab,input:{...lab.input,review:"confirm"}};
for (const ui of [undefined, {confirm:async()=>false}]) {
  context('Search phone-lab for PDF files');
  assert.equal((await handlers.tool_call(proposal,{hasUI:!!ui,ui})).block,true);
}
context('Search phone-lab for PDF files');
let shown;
assert.equal(await handlers.tool_call(proposal,{hasUI:true,ui:{confirm:async (_,details)=>{
  shown=JSON.parse(details);
  return true;
}}}),undefined);
assert.equal(shown.path,".");
assert.equal(shown.limit,"2");
assert.equal(shown.order,"largest");
assert.equal(shown.query,".pdf");
context('Search phone-lab for PDF files');
assert.equal(handlers.tool_call({...proposal,input:{...proposal.input,review:"skip"}}).block,true);
