import assert from "node:assert/strict";
import {registerHex} from "../src/hex.js";
let shortcut, command, close, count = 0, resolve;
const pasted=[], warnings=[];
const ctx={hasUI:true,ui:{
  setStatus(){},pasteToEditor(text){pasted.push(text);},notify(text){warnings.push(text);}
}};
registerHex({
  on(name,handler){if(name==="session_shutdown") close=handler;},
  registerShortcut(key,options){assert.equal(key,"f12");shortcut=options.handler;},
  registerCommand(name,options){assert.equal(name,"hex");command=options.handler;}
},async()=>{count++;return new Promise(done=>{resolve=done;});});
await shortcut({hasUI:false});
assert.equal(count,0);
const one = shortcut(ctx);
await shortcut(ctx);
assert.equal(count,1);
resolve("TEXT what's my\nbattery?\r\x1b");
await one;
assert.deepEqual(pasted,["what's my battery?"]);
for(const response of ["CANCEL","TEXT   ","DISABLED","UNAVAILABLE","LONG","OTHER"]){
  const next=command("",ctx);
  resolve(response);
  await next;
}
assert.equal(warnings.length,4);
assert.equal(pasted.length,1);
const pending=shortcut(ctx);
close();
resolve("TEXT stale result");
await pending;
assert.equal(pasted.length,1);
