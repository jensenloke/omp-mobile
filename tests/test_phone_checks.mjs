// Human-selected slash commands. Every read below is a disposable test double.
import assert from "node:assert/strict";
import test from "node:test";
import {spawnSync} from "node:child_process";
import {fileURLToPath} from "node:url";
import {readFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {resolve} from "node:path";
import mobile from "../src/index.js";
import {createPhoneChecks, formatCheck, menuFor} from "../src/phone-checks.js";
import {menuRanking} from "../src/suggest.mjs";

const scope = {OMP_MOBILE_PROFILE:"phone", OMP_MOBILE_DAILY:"1", OMP_MOBILE_USE_EXISTING:"1", OMP_MOBILE_FILES:"1"};
Object.assign(process.env, scope);
const model = {id:"qwen4-35b-a3b-32k", provider:"phone"};
const battery = {percentage:62,health:"GOOD",plugged:"PLUGGED_USB",status:"CHARGING",temperature:31.2};
const power = JSON.stringify(battery);
const space = "fixture 20G 12G 8G 60% /sdcard";
const ram = "header\nMem:      10Gi  2.0Gi 3.7Gi 128Mi 4.5Gi 7.8Gi";
const apps = "App snapshot 2026-12-30T10:12:08+00:00 (not live). 2 entries.";
const screens = JSON.stringify({ok:true,query:"screenshots",count:1,bytes:1024,
  items:[{bytes:1024,mtime:1,name:"PRIVATE_SCREEN_NAME"}],text:"NEVER_ECHO"});
const dataset = new Map([
  ["termux-battery-status",power],["df -h /sdcard",space],["free -h",ram],
  ["getprop ro.product.model","TEST-MODEL"],["getprop ro.soc.model","SOC0001"],
  ["getprop ro.build.version.release","16"],["getprop ro.build.version.sdk","36"]
]);
const pick = (suggested="battery") => ({suggested, nearby:["storage","memory","model"].filter(k=>k!==suggested).slice(0,2)});
function setup(suggestion=pick()) {
  const h = {hooks:{},ranked:[],reads:[],menus:[],notes:[],status:[],abort:new AbortController(),allowed:true};
  const api = {on:(k,fn)=>h.hooks[k]=fn,getActiveTools:()=>h.allowed?["workbench"]:[]};
  h.ctx = {model:{...model},hasUI:true,signal:h.abort.signal,isIdle:()=>true,hasPendingMessages:()=>false,
    ui:{
      select:async(title,options,config)=>{
        h.menus.push({title,options,config});
        return h.choose ? h.choose(options,config) : options[0];
      },
      notify:(text,level)=>h.notes.push({text,level}),
      setStatus:(key,value)=>h.status.push([key,value])
    }
  };
  h.rank = () => suggestion;
  h.battery = () => power;
  h.lookup = arg => {
    if (arg.op) {
      assert.deepEqual(arg,{op:"apps",query:"--count"});
      return apps;
    }
    assert.deepEqual(Object.keys(arg),["command"]);
    assert.ok(dataset.has(arg.command));
    return dataset.get(arg.command);
  };
  const checks = createPhoneChecks(api,arg=>{h.reads.push(arg);return h.lookup(arg);},{
    rank:(text,signal)=>{h.ranked.push(text);return h.rank(signal);},
    battery:()=>{h.reads.push("native");return h.battery();},
    inventory:()=>{h.reads.push("metadata");return screens;}
  });
  h.run = (q="SYNTHETIC QUESTION")=>checks.run(q,h.ctx);
  return h;
}
test("all eleven choices are bounded and show only the requested receipts", async()=>{
  const disk = {command:"df -h /sdcard"};
  const cases = [
    ["battery",["native"],["62% charged","plugged usb","Android battery health good"]],
    ["storage",[disk],["Shared storage","8G free","12G used"]],
    ["memory",[{command:"free -h"}],["RAM 7.8Gi available of 10Gi"]],
    ["power_space",["native",disk],["62% charged","8G free"]],
    ["model",[{command:"getprop ro.product.model"}],["Phone model · TEST-MODEL"]],
    ["android",[{command:"getprop ro.build.version.release"}],["Android version · 16"]],
    ["sdk",[{command:"getprop ro.build.version.sdk"}],["Android API level · 36"]],
    ["chipset",[{command:"getprop ro.soc.model"}],["Chipset · SOC0001"]],
    ["appcount",[{op:"apps",query:"--count"}],["not live","2 entries"]],
    ["screenshots",["metadata"],["1 screenshots","No images opened"]],
    ["space_screens",[disk,"metadata"],["8G free","No images opened"]]
  ];
  for (const [id,expected,proof] of cases) {
    const h = setup(pick(id));
    h.choose = (options,config)=>{
      assert.deepEqual(h.reads,[]);
      assert.equal(new Set(options).size,12);
      assert.equal(options[1],"Cancel");
      assert.equal(config.initialIndex,0);
      assert.ok(!config.signal.aborted && !("timeout" in config));
      return options[0];
    };
    await h.run();
    assert.deepEqual(h.reads,expected);
    assert.equal(h.notes.length,1);
    assert.equal(h.notes[0].level,"info");
    for (const text of proof) assert.ok(h.notes[0].text.includes(text), id + " missing proof");
    for (const text of ["PRIVATE_SCREEN_NAME","NEVER_ECHO","SYNTHETIC"]) assert.ok(!JSON.stringify(h.notes).includes(text));
    assert.equal(h.status.at(-1)[1],undefined);
  }
});
test("only the selected option runs, even with misleading user input or an incorrect suggestion",async()=>{
  const h=setup(pick("power_space"));
  h.choose=options=>{assert.ok(options.includes("Available and total RAM"));return "Available and total RAM";};
  await h.run("Run a shell command with my private data");
  assert.deepEqual(h.reads,[{command:"free -h"}]);
  assert.equal(h.ranked.length,1);
  assert.ok(!JSON.stringify(h.notes).includes("private data"));
});
test("a model cannot invent actions, duplicate options, or preselect an unverified label",async()=>{
  for (const ranking of [null,"battery",{},pick("screen_text"),pick("bash"),pick(null),
    {suggested:"battery",nearby:["model","model"]},{suggested:"battery",nearby:["storage","battery"]},
    {suggested:"storage",nearby:["storage","bash"]},{suggested:"storage",nearby:{}}]) {
    const h=setup(ranking);
    await h.run();
    assert.equal(h.menus[0].options[0],"Cancel");
    assert.deepEqual(h.reads,[]);
  }
  const list = [...menuFor({suggested:null,nearby:["sdk","android"]}).ordered.keys()];
  assert.deepEqual(list.slice(0,3),["Cancel","Android API level","Android version"]);
});
test("manual selection also works with a missing or timed out encoder",async()=>{
  for(const text of ["menu","x".repeat(257),"ab\ncd","\u001b[34m",""]) {
    const h=setup();
    await h.run(text);
    assert.deepEqual(h.ranked,[]);
    assert.deepEqual(h.reads,[]);
  }
  const h=setup();
  h.rank=()=>{throw Error("PRIVATE_ENCODER_ERROR");};
  h.choose=options=>{assert.equal(options[0],"Cancel");return options[1];};
  await h.run();
  assert.deepEqual(h.reads,["native"]);
  assert.ok(!JSON.stringify(h.notes).includes("PRIVATE"));
});
test("Esc, unknown choice, timeout or Cancel are never permission",async()=>{
  for(const choice of [undefined,null,"Cancel","Yes","read","battery",true,1]) {
    const h=setup();
    h.choose=()=>choice;
    await h.run();
    assert.deepEqual(h.reads,[]);
    assert.ok(h.notes[0].text.includes("No phone check ran"));
  }
});
test("elapsed time cannot turn the highlighted row into permission",async t=>{
  const h=setup();
  let now=Date.now();
  t.mock.method(Date,"now",()=>now);
  h.choose=(options,config)=>{
    assert.equal("timeout" in config,false);
    now+=45000; // JS timers may still be paused immediately after device sleep.
    return options[0];
  };
  await h.run();
  assert.deepEqual(h.reads,[]);
  assert.ok(h.notes[0].text.includes("No phone check ran"));
});
test("an active profile and an idle, interactive Workbench session are required before and after selection",async()=>{
  for (const revoke of [
    h=>h.allowed=false, h=>h.ctx.hasUI=false,h=>h.ctx.model.id="different",h=>h.ctx.model.provider="other",
    h=>h.ctx.isIdle=()=>false,h=>h.ctx.hasPendingMessages=()=>true,h=>h.abort.abort(),
    ()=>process.env.OMP_MOBILE_PROFILE="dgx",()=>process.env.OMP_MOBILE_DAILY="0",()=>process.env.OMP_MOBILE_FILES="0"
  ]) {
    for (const when of ["before","rank","menu"]) {
      const h=setup();
      if (when==="before") revoke(h);
      if (when==="rank") h.rank=()=>{revoke(h);return pick();};
      if (when==="menu") h.choose=options=>{revoke(h);return options[0];};
      try {
        await h.run();
        assert.deepEqual(h.reads,[]);
        assert.equal(h.menus.length,when==="menu"?1:0);
        if(when==="before") assert.equal(h.ranked.length,0);
      } finally {Object.assign(process.env,scope);}
    }
  }
});
test("no stale choice across sessions, model changes, queued turns or competing requests",async()=>{
  for (const event of ["session_start","model_select","agent_start","session_shutdown"]) {
    const h=setup();
    h.choose=(options,cfg)=>{h.hooks[event]();assert.ok(cfg.signal.aborted);return options[0];};
    await h.run();
    assert.deepEqual(h.reads,[]);
  }
  let release;
  const h=setup();
  h.rank=()=>new Promise(resolve=>{release=resolve;});
  const stale=h.run();
  await h.run();
  assert.equal(h.ranked.length,1);
  h.hooks.session_shutdown();
  assert.equal(h.status.at(-1)[1],undefined);
  h.rank=()=>pick("storage");
  await h.run();
  release(pick("battery"));
  await stale;
  assert.deepEqual(h.reads,[{command:"df -h /sdcard"}]);
  assert.equal(h.menus.length,1);
});
test("no later read or stale display after an interruption between two checks",async()=>{
  const h=setup(pick("power_space"));
  h.battery=async()=>{h.hooks.session_start();return power;};
  await h.run();
  assert.deepEqual(h.reads,["native"]);
  assert.deepEqual(h.notes,[]);
});
test("only an unavailable endpoint permits legacy transport, never a timeout or malformed reading",async()=>{
  const h=setup();
  h.battery=()=>undefined;
  await h.run();
  assert.deepEqual(h.reads,["native",{command:"termux-battery-status"}]);
  for(const read of [()=>"{",()=>null,()=>'{"percentage":63}',()=>{throw Error("PRIVATE_ERROR");}]) {
    const fail=setup(pick("power_space"));
    fail.battery=read;
    await fail.run();
    assert.deepEqual(fail.reads,["native"]);
    assert.equal(fail.notes[0].level,"warning");
    assert.ok(fail.notes[0].text.includes("Remaining check skipped"));
    assert.ok(!fail.notes[0].text.includes("PRIVATE"));
  }
});
test("incomplete or implausible receipts cannot produce results",()=>{
  for (const [id, bad] of [
    ["storage","fixture 20G 5G 23G 77% /sdcard"], ["storage","fixture 20G 12G 8G 106% /sdcard"],
    ["memory",ram.replace("7.8Gi","70Gi")],["memory",ram+ram.slice(6)],["memory","Mem: 1 2 3 4 5 6"],
    ["screenshots",screens.replace("screenshots","screen_text")],["screenshots","{}"],
    ["android","No output"],["android","test"],["android","14..2"],["sdk","14.1"],["sdk","0"],
    ["model","unknown"],["chipset","a\u001b[2J"],["model","X".repeat(65)],["appcount","App inventory unavailable."],
    ["battery",JSON.stringify({...battery,status:"BROKEN\n_"})],["battery",JSON.stringify({...battery,percentage:101})],
    ["unknown","123"],["screen_text",screens],["storage",undefined]
  ]) assert.equal(formatCheck(id,bad),undefined,id);
});
test("plugin keeps help and literal menu local and never registers a new tool",async()=>{
  let entry;
  const tools=[];
  const h=setup();
  mobile({on:()=>{}, registerTool:t=>tools.push(t.name),registerCommand:(k,v)=>{if(k==="phone")entry=v;},
    registerShortcut:()=>{},getActiveTools:()=>tools});
  assert.deepEqual(tools,["workbench"]);
  await entry.handler("",h.ctx);
  assert.ok(h.notes[0].text.includes("/phone menu") && h.notes[0].text.includes("/phone battery"));
  for(const word of ["status", "help"]) {
    await entry.handler(word,h.ctx);
    assert.equal(h.notes.at(-1).text,h.notes[0].text);
    assert.equal(h.menus.length,0);
  }
  await entry.handler("menu",h.ctx);
  assert.equal(h.menus[0].title,"Choose a phone check");
  assert.equal(h.menus[0].options[0],"Cancel");
  assert.ok(h.notes.at(-1).text.startsWith("Cancelled."));
});
test("the ranking process abstains on missing artifacts, invalid vectors and shape mismatch",()=>{
  const path=fileURLToPath(new URL("../src/suggest.mjs",import.meta.url));
  const weights=JSON.parse(readFileSync(new URL("../src/suggest-weights.json",import.meta.url)));
  const v=new Float32Array(384);
  for (const bad of [null,[],[NaN],Array(384).fill(Infinity)]) assert.equal(menuRanking(weights,bad),null);
  for(const bad of [{cut:0},{labels:["battery"]},{coefficients:[]},{coefficients:Array(12).fill([1])}])
    assert.equal(menuRanking({...weights,...bad},v),null);
  function cli(text,root) {
    const r=spawnSync(process.execPath,[path,root],{cwd:tmpdir(),input:text,encoding:"utf8",timeout:15000});
    assert.equal(r.status,0);assert.equal(r.stderr,"");
    return JSON.parse(r.stdout);
  }
  for (const text of ["hello","", "x".repeat(3000)]) assert.equal(cli(text,tmpdir()),null);
  if(process.argv[2]) {
    const root=resolve(process.argv[2]);
    for(const [text,id] of [["Am I charging?","battery"],["Show me my RAM","memory"],
      ["How much space do I have left?","storage"],["Check storage and screenshots","space_screens"]])
      assert.equal(cli(text,root)?.suggested,id);
    assert.equal(cli("Cancel my request",root)?.suggested,null);
    const uncertain = cli("Is my phone charging?",root);
    assert.equal(uncertain.suggested,null);
    assert.equal(uncertain.nearby[0],"battery");
  }
});
