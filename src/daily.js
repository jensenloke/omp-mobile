// Daily phone profile. The models select capabilities, OMP owns every execution.
// No command, file path, result or consent is accepted from a classifier.
import {spawnSync} from "node:child_process";
import {readFileSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {readSummary, verifiedRead, storageFields} from "./verified-read.js";
import {messageText} from "./recovery.js";
import {planPrompt,scopePrompt,singlePrompt} from "./daily-plan.js";
import {inspect,approvePhotos,completedMedia,declined,visualLimit} from "./conversation.js";
import {prefix as photoPrefix,totals,answerFor,problemFor,verifyPhotos} from "./photo-evidence.js";
import {directLevel} from "./level.js";

const home = "/data/data/com.termux/files/home";
const taskType = "mobile-task-v1";
const ops = new Map([
  ["storage",{command:"df -h /sdcard"}], ["battery",{command:"termux-battery-status"}],
  ["memory",{command:"free -h"}], ["model",{command:"getprop ro.product.model"}],
  ["stats",{op:"device_stats"}], ["screenshots",{op:"phone_review",query:"screenshots"}],
  ["screen_text",{op:"phone_review",query:"screen_text"}]
]);
const controls = new Set(["help","progress","continue","cancel","chat","other","visual"]);
const direct = new Map([["free","storage"],["used","storage"],["total","storage"],
  ...["percentage","temperature","status","plugged","health"].map(k => [k,"battery"])]);
const denied = {block:true,reason:"Only the current confirmed phone lookup is permitted once."};
const match = (expected,input) => expected && input &&
  Object.keys(input).length === Object.keys(expected).length && Object.keys(expected).every(k=>expected[k]===input[k]);

export function parsePlan(raw) {
  if (typeof raw!=="string" || raw.length>1024) return;
  let ids;
  try { ids = JSON.parse(raw); } catch { return; }
  // Some models wrap the same array under a single labels key. Check
  // canonical JSON first, so duplicate keys and extra instructions fail.
  const canonical=Array.from(raw).filter(c=>!" \n\r\t".includes(c)).join("");
  if (canonical!==JSON.stringify(ids)) return;
  if (!Array.isArray(ids)) {
    if (!Array.isArray(ids?.labels) || Object.keys(ids).length!==1) return;
    ids=ids.labels;
  }
  if (ids.length && ids.every(item=>typeof item?.label==="string" && Object.keys(item).length===1))
    ids=ids.map(item=>item.label);
  if (Array.isArray(ids) && ids.length===2 && ids.includes("chat") && ids.includes("help")) return ["help"];
  if (!Array.isArray(ids) || ids.length < 1 || ids.length > 5 || new Set(ids).size !== ids.length) return;
  if (ids.length===1 && controls.has(ids[0])) return ids;
  if (!ids.every(k=>ops.has(k))) return;
  return ids;
}

function propose(text) {
  const script = fileURLToPath(new URL("./daily-model.mjs",import.meta.url));
  const r = spawnSync("/home/jensen/.local/bin/node",[script,home+"/router-lab-v1"], {
    cwd:"/",input:JSON.stringify({text}),encoding:"utf8",timeout:9000,maxBuffer:4096
  });
  if (r.status === 0) return JSON.parse(r.stdout);
}
async function classify(instruction,query,signal) {
  const key = readFileSync(home+"/.local/share/local-ai-mobile/omp.key","utf8").trim();
  if (!key) return;
  const timeout = AbortSignal.timeout(85000);
  const r = await fetch("http://127.0.0.1:18765/v1/chat/completions",{
    method:"POST",redirect:"error",signal:signal ? AbortSignal.any([signal,timeout]) : timeout,
    headers:{"Content-Type":"application/json",Authorization:"Bearer "+key},
    body:JSON.stringify({model:"qwen4-35b-a3b-32k",stream:false,max_tokens:48,temperature:0,
      messages:[{role:"system",content:instruction},{role:"user",content:query}]})
  });
  if (!r.ok) return;
  const choices = (await r.json()).choices;
  if (!Array.isArray(choices) || choices.length!==1) return;
  const reply=choices[0], m=reply?.message;
  if (reply?.finish_reason!=="stop" || m?.role!=="assistant" || m.tool_calls!=null ||
      m.function_call!=null || m.refusal!=null || typeof m.content!=="string") return;
  return m.content.trim();
}

// A topic may be a quoted phrase or a fact in an image. The second pass
// sees the raw user request, never the first decision or a generated command.
export function reconcileSource(labels,source) {
  if (source==="PICTURE") return ["visual"];
  if (source==="WORDS") return ["chat"];
  if (source==="STOP") return ["cancel"];
  if (source==="SPACE" && labels.includes("storage")) return ["storage"];
  if (source==="BOTH" && labels.includes("storage") && labels.includes("memory")) return labels;
  if (source==="LIVE" && labels.length===1) return labels;
}
export function singleEligible(guess,id,previous) {
  if(guess?.source!=="active" || guess.ready!==1 || !["battery","storage"].includes(id) ||
    direct.get(guess.choice)!==id ||
    !Number.isFinite(guess.risk) || guess.risk<0 || guess.risk>=.8 ||
    (previous && (previous.inFlight!==false || previous.state!=="complete" ||
      !Array.isArray(previous.tasks) || !Array.isArray(previous.done) || !Array.isArray(previous.ids) ||
      previous.tasks.length!==previous.done.length || previous.done.length!==previous.ids.length))) return false;
  return guess.reviewed===true
    ? Number.isFinite(guess.approval) && guess.approval>=.8 && guess.approval<=1
    : guess.reviewed===false && Number.isFinite(guess.direct) && guess.direct>=.9 && guess.direct<=1;
}
async function sourceCheck(request,ids,signal,run) {
  const scope=await run(scopePrompt,"Which source? "+JSON.stringify(request)+
    "\nSource (PICTURE, WORDS, STOP, SPACE, BOTH, LIVE, OTHER):",signal);
  return reconcileSource(ids,scope);
}
// A shorter first question for an independently selected single reading.
// X and invalid outputs cannot cause execution. The broad planner must
// start from the original message. Disagreement and lost source checks stop.
export async function singlePlan(request,proposed,signal,run=classify) {
  if(!["battery","storage"].includes(proposed) || signal?.aborted)return {stop:true};
  const tag=await run(singlePrompt,JSON.stringify(request),signal);
  if(signal?.aborted)return {stop:true};
  if(tag==="X")return {full:true};
  const selected=tag==="B"?"battery":tag==="D"?"storage":undefined;
  if(selected!==proposed)return {stop:true};
  const labels=await sourceCheck(request,[selected],signal,run);
  return signal?.aborted?{stop:true}:{labels};
}
export async function plan(request,previous,signal,run=classify) {
  const ids=parsePlan(await run(planPrompt,JSON.stringify({previous,request})+"\nJSON array:",signal));
  if (!ids || !ops.has(ids[0])) return ids;
  const ambiguous=ids.includes("memory") && ids.includes("storage");
  if (!ambiguous && (ids.length>1 || ops.get(ids[0]).op==="phone_review")) return ids;
  return sourceCheck(request,ids,signal,run);
}

const natural = n => Number.isSafeInteger(n) && n>=0;
function reviewSummary(query,text) {
  const r=JSON.parse(text);
  if (r.ok!==true || r.query!==query || !natural(r.count) || !natural(r.bytes) ||
      !Array.isArray(r.items) || r.items.length!==Math.min(r.count,query==="screen_text"?1:5) ||
      !r.items.every((v,i)=>natural(v.bytes) && v.bytes<=r.bytes && natural(v.mtime) &&
        v.mtime<1e11 && (!i || r.items[i-1].mtime>=v.mtime))) return;
  const shown=r.items.reduce((n,v)=>n+v.bytes,0);
  if (shown>r.bytes || (r.count===r.items.length && shown!==r.bytes)) return;
  if (query==="screen_text") {
    if (r.count && typeof r.text==="string" && r.text.length<=2400 && r.text.trim() && Array.from(r.text).every(c=>c>=" " && ![127,155,8238,8237].includes(c.codePointAt(0))))
      return "Offline OCR · latest screenshot · text may contain errors\n"+r.text;
    return;
  }
  const size=n=>n<1048576 ? Math.ceil(n/1024)+" KiB" : (n/1048576).toFixed(1)+" MiB";
  const lines=[r.count+" screenshots · "+size(r.bytes)+" total"];
  if (r.items.length) lines.push("Most recent by modification time", ...r.items.map(item=>
    new Date(item.mtime*1000).toLocaleString()+" · "+size(item.bytes)));
  return lines.join("\n");
}
export function receipt(id,text) {
  try {
    if (!text || text.length>65536) return;
    if (id==="screenshots" || id==="screen_text") return reviewSummary(id,text);
    if (id==="memory") {
      const parts=text.split("\n").find(t=>t.startsWith("Mem:"))?.split(" ").filter(Boolean);
      const value=s=>{
        if (!s) return false;
        const suffix=["Ki","Mi","Gi","Ti","B"].find(k=>s.endsWith(k));
        const digits=suffix ? s.slice(0,-suffix.length) : s;
        return digits.length>0 && digits.split(".").length<=2 &&
          digits.split(".").every(d=>d.length && Array.from(d).every(c=>"0123456789".includes(c))) &&
          Number.isFinite(Number(digits));
      };
      if (parts?.length===7 && parts.slice(1).every(value)) return "RAM "+parts[6]+" available of "+parts[1];
      return;
    }
    if (id==="model") {
      if (text.trim() && text.trim()!=="No output" && text.length<=64 && Array.from(text).every(c=>c>=" " && c<="~")) return "Phone model "+text;
      return;
    }
    const result=readSummary(ops.get(id),text,true);
    if (result && id==="storage") {
      const {total,occupied,free,used}=storageFields(text);
      const amount=value=>{
        const suffix="KMGTPE".indexOf(value.at(-1));
        return suffix<0 ? Number(value) : Number(value.slice(0,-1))*1024**(suffix+1);
      };
      const pc=Number(used.slice(0,-1)),size=amount(total);
      if (![size,amount(occupied),amount(free),pc].every(Number.isFinite) ||
          pc>100 || size<=0 || amount(occupied)>size || amount(free)>size) return;
      return result+" · "+occupied+" used";
    }
    return result;
  } catch { return; }
}
const note="I checked sizes and dates only. I can read English text from the latest screenshot if you ask and approve. I can’t interpret its visuals.";
function status(s) {
  if (s?.state==="cancelled") return "That request was cancelled. Nothing will restart automatically.";
  if (!s?.tasks?.length) return "There’s no verified phone task to continue here. Please tell me what to check.";
  const lines=[];
  if (s.done.length) {
    const names={storage:"storage",battery:"battery",memory:"RAM",model:"phone model",stats:"phone stats",screenshots:"screenshot metadata",screen_text:"screenshot text"};
    lines.push("I checked "+s.done.map(k=>names[k]).join(" and ")+". No Bash approval was needed.");
  }
  if (s.tasks.some(k=>!s.done.includes(k))) lines.push("Unverified: "+s.tasks.filter(k=>!s.done.includes(k)).join(", ")+". Please request a fresh check.");
  if (s.state==="metadata_only") lines.push(note);
  return lines.join("\n");
}
function prior(ctx) {
  // Read only the current branch. A normal conversational turn closes a task.
  const entries=ctx?.sessionManager?.getBranch?.() || [];
  const entry=entries.findLast(e=>e.customType===taskType);
  const data=entry?.data;
  if (!data || !Array.isArray(data.tasks) || !Array.isArray(data.done) ||
      !data.tasks.every(k=>ops.has(k)) || !data.done.every(k=>data.tasks.includes(k))) return;
  if (entries.slice(entries.lastIndexOf(entry)+1).filter(e=>e.message?.role==="user").length>1) return;
  const ids=Array.isArray(data.ids) ? data.ids : [];
  if (new Set(data.tasks).size!==data.tasks.length || !data.done.every((k,i)=>data.tasks[i]===k) ||
      !ids.every(id=>typeof id==="string") || new Set(ids).size!==ids.length) return;
  return {state:data.state,tasks:[...data.tasks],done:[...data.done],ids:[...ids],
    inFlight:data.inFlight!==false};
}
function settled(s,ctx) {
  if (!s || !["complete","metadata_only"].includes(s.state) || s.inFlight ||
      !s.done.length || s.done.length!==s.tasks.length || s.ids.length!==s.done.length ||
      (s.state==="metadata_only")!==(s.done.includes("screenshots") && !s.done.includes("screen_text"))) return false;
  const branch=ctx?.sessionManager?.getBranch?.() || [];
  return s.ids.every((id,i)=>{
    const rows=branch.filter(e=>e.message?.role==="toolResult" && e.message.toolCallId===id);
    const result=rows[0]?.message;
    return id && rows.length===1 && result.toolName==="workbench" && result.isError===false &&
      Boolean(receipt(s.done[i],messageText(result)));
  });
}
function ack(payload) {
  const {tools,tool_choice,parallel_tool_calls,max_completion_tokens,...base}=payload;
  return {...base,max_tokens:12,messages:[{role:"user",content:"Reply only OK."}]};
}

// The host limits each extension callback. A cold two-pass planner can
// outlast a single callback. The preparation phase has no tool or journal
// side effects. The request phase alone may accept a decision for this turn.
async function bounded(promise,ms) {
  let timer;
  try {
    return await Promise.race([promise,new Promise(resolve=>{
      timer=setTimeout(()=>resolve(undefined),ms);
    })]);
  } finally { clearTimeout(timer); }
}
const eligible = payload=>payload?.tools?.some(tool=>tool.function?.name==="workbench") &&
  [undefined,"auto"].includes(payload.tool_choice);
export function createDaily(api, classifier=propose, planner=plan,
                            {prepareMs=18500,requestMs=24000,shortPlanner=planner===plan?singlePlan:null}={}) {
  let turn, permit;
  function reset(){ turn?.controller.abort(); turn=permit=undefined; }
  const save=t=>{
    const {state,tasks,done,source,reviewed,ready,decision,ids}=t;
    api.appendEntry(taskType,{state,tasks:[...tasks],done:[...done],source,reviewed,ready,decision,ids:[...ids],inFlight:Boolean(t.inFlight),...(t.media?{media:t.media}:{}),...(t.shortCheck?{shortCheck:t.shortCheck}:{})});
  };
  function stop(t,message) {
    t.answer=message;
    t.halted=true;
    t.state="incomplete";
    permit=undefined;
    save(t);
  }
  async function decide(t) {
    const previous=prior(t.ctx);
    if (t.dialogue) {
      const {kind,control}=t.dialogue;
      // A question about a finished action can look like a new stop order
      // or a capability question. Only review an already non-executing reply.
      if (["cancel","help","question"].includes(kind) && control && settled(previous,t.ctx)) {
        const [act,p]=control;
        const certain=Number.isFinite(p) && p>=.85 && p<=1;
        let progress=act==="progress" && certain;
        const uncertain=kind==="cancel" && (!certain || !["progress","withdraw"].includes(act));
        if (uncertain) {
          try {
            const answer=await planner(t.text,{state:previous.state,tasks:previous.tasks},t.signal);
            progress=Array.isArray(answer) && answer.length===1 && answer[0]==="progress";
          } catch {}
        }
        if (progress) return {previous,dialogue:{kind:"progress",answer:status(previous)},consulted:uncertain};
        return {dialogue:t.dialogue,consulted:uncertain};
      }
      return {dialogue:t.dialogue};
    }
    let guess;
    try { guess=classifier(t.text); } catch {}
    const id=guess?.source==="active" ? direct.get(guess.choice) :
      guess?.source==="scale" && ["memory","model"].includes(guess.choice) ? guess.choice : undefined;
    let labels;
    // Only a supported whole utterance and an unambiguous MiniLM level
    // decision can skip planning. Keep the original fallback intact.
    const prev=previous?.tasks.length ? {state:previous.state,tasks:previous.tasks} : null;
    const fast=directLevel(t.text,guess,previous);
    if (fast) labels=["battery"];
    else try {
      if(shortPlanner && singleEligible(guess,id,previous)) {
        const review=await shortPlanner(t.text,id,t.signal);
        if(t.signal.aborted)return {};
        if(review?.full) {
          t.shortCheck="full";
          labels=await planner(t.text,prev,t.signal);
        } else {
          t.shortCheck=review?.labels?"checked":"withheld";
          labels=review?.labels;
        }
      } else labels=await planner(t.text,prev,t.signal);
    } catch {}
    return {previous,guess,id,fast,labels:parsePlan(JSON.stringify(labels))};
  }
  function decision(t) {
    return t.planning ??= decide(t).catch(()=>({}));
  }
  function commit(t,{previous,guess,id,fast,labels,dialogue,consulted}) {
    if (dialogue) {
      t.decision=dialogue.kind;
      t.source=consulted?"qwen":"minilm-conversation";
      t.ready=true;
      if (dialogue.kind==="progress" && previous) Object.assign(t,previous);
      t.media=dialogue.media;
      t.answer=dialogue.kind==="help" ? t.help : dialogue.answer;
      if (dialogue.kind==="cancel") t.state="cancelled";
      if (dialogue.args) {
        t.tasks=["photos"];
        t.state="pending";
      } else if (t.media?.phase==="complete") {
        t.state="complete";
        t.tasks=["photos"]; t.done=["photos"]; t.ids=[t.media.id];
      }
      save(t);
      return;
    }
    t.ready=guess?.ready===1;
    t.reviewed=guess?.reviewed===true;
    if (!labels && previous?.tasks.length) {
      Object.assign(t,previous);
      t.decision="unresolved";
      t.answer="I couldn’t verify a new instruction. "+status(previous);
      save(t);
      return;
    }
    if (!labels) {
      stop(t,"I couldn’t identify a safe action. Please specify what you want checked. No tool ran.");
      return;
    }
    const k=labels[0];
    if (labels.includes("screen_text") && id && labels.includes(id)) {
      stop(t,"I can check the live phone or read text in the newest screenshot with approval. Please specify which source you mean. No lookup ran.");
      return;
    }
    if (id && ops.has(k)) {
      if (!labels.includes(id)) {
        stop(t,"The two checks disagreed about the requested reading. Please clarify what to check. No tool ran.");
        return;
      }
      t.source=fast ? "minilm+level" : guess.reviewed ? "minilm-review+qwen" : "minilm+qwen";
    }
    t.decision=k;
    if (k==="chat" || k==="other") {
      t.pass=k;
      return;
    }
    if (k==="visual") {
      t.answer=visualLimit;
    } else if (k==="progress" || k==="continue") {
      Object.assign(t,previous || {});
      // Only unfinished, unissued reads can resume. A lost receipt, a denial
      // or any OCR step needs a fresh user request and, for OCR, fresh consent.
      if (k==="continue" && t.state==="pending" && !t.inFlight && t.done.length &&
          t.ids.length===t.done.length && t.done.length<t.tasks.length &&
          !t.tasks.slice(t.done.length).includes("screen_text")) {
        t.lines.push("Previously checked "+t.done.join(" and ")+".");
      } else t.answer=status(previous);
    } else if (k==="cancel") {
      t.state="cancelled"; t.answer="Cancelled. No further actions will run.";
    } else if (k==="help") {
      t.answer=previous?.state==="metadata_only" ? status(previous) : t.help;
      if (previous) Object.assign(t,previous);
    } else {
      t.tasks=labels; t.state="pending";
    }
    save(t);
  }
  return {
    reset,
    inspect,
    photoAnswer(text) { return text?.includes(photoPrefix); },
    begin(text,ctx,dialogue) {
      reset();
      if (!text?.trim() || text.length>2048) return;
      const controller=new AbortController();
      const signal=ctx.signal ? AbortSignal.any([ctx.signal,controller.signal]) : controller.signal;
      turn={text,ctx,dialogue,controller,signal,ids:[],tasks:[],done:[],lines:[],state:"idle",reviewed:false,source:"qwen"};
    },
    get active(){return Boolean(turn && !turn.pass);},
    get present(){return Boolean(turn);},
    get chat(){return turn?.pass==="chat";},
    async prepare(payload) {
      const t=turn;
      if (!t || t.started || t.planning || t.signal.aborted || !eligible(payload)) return;
      await bounded(decision(t),prepareMs);
    },
    async request(payload,help,fallback) {
      const t=turn;
      if (!t.started) {
        if (!eligible(payload)) { reset(); return fallback(); }
        t.help=help || "Phone workspace is available.";
        t.started=true;
        const result=await bounded(decision(t),requestMs);
        if (t!==turn || t.signal.aborted || t.halted) return ack(payload);
        if (result===undefined) {
          t.controller.abort();
          stop(t,"Planning took too long. No lookup ran. Try /phone menu to choose a check directly.");
          return ack(payload);
        }
        commit(t,result);
        t.selected=true;
      }
      if (t!==turn || t.signal.aborted || !t.selected) return ack(payload);
      if (t.pass) return fallback();
      if (t.current && !t.halted) stop(t,"No matching tool result arrived. No further read ran.");
      if (t.answer || t.halted || t.done.length===t.tasks.length) return ack(payload);
      const key=t.tasks[t.done.length];
      const spec=payload.tools?.find(tool=>tool.type==="function" && tool.function?.name==="workbench")?.function.parameters;
      const args=key==="photos" ? t.dialogue.args : ops.get(key);
      if (!spec || !Object.keys(args).every(k=>{
        const f=spec.properties?.[k];
        return f?.type==="string" && Object.keys(f).every(name=>["type","description"].includes(name));
      }) || spec.required?.some(k=>k!=="i" && !Object.hasOwn(args,k))) {
        stop(t,"This tool is unavailable with the current permissions. No new action ran.");
        return ack(payload);
      }
      if (key==="photos") {
        if (t.reviewing) return ack(payload);
        t.reviewing=true;
        const approved=await approvePhotos(t.ctx,args,t.signal);
        if (t!==turn || t.signal.aborted || t.halted) return ack(payload);
        if (!approved) {
          t.media={...t.media,phase:"declined"};
          t.state="cancelled";
          t.answer=declined;
          save(t);
          return ack(payload);
        }
        t.approved=Object.freeze({...args});
      }
      t.current={key,args};
      return verifiedRead(t.current.args,true).request(payload) || ack(payload);
    },
    async call(event,ctx) {
      const t=turn, c=t?.current;
      const {i,...input}=event.input || {};
      if (!c || c.id || t.halted || t.signal.aborted || t.ctx.signal?.aborted || ctx?.signal?.aborted ||
          (c.key==="photos" && !match(t.approved,c.args)) ||
          (i!==undefined && typeof i!=="string") || typeof event.toolCallId!=="string" || !event.toolCallId || t.ids.includes(event.toolCallId) ||
          event.toolName!=="workbench" || !match(c.args,input)) return denied;
      c.id=event.toolCallId;
      t.inFlight=true;
      save(t);
      if (c.key==="screen_text") {
        let yes=false;
        try {
          yes=ctx.hasUI && await ctx.ui.confirm("Read the newest screenshot?",
            "Run local English OCR on the newest screenshot now. Recognised text will appear in this private session log. No upload.");
        } catch {}
        if (turn!==t || t.halted || yes!==true || ctx.signal?.aborted || t.ctx.signal?.aborted) {
          if (turn===t) stop(t,"Screenshot text wasn’t approved. No image was opened.");
          return denied;
        }
      }
      c.authorized=true;
      if (c.args.op==="phone_review" || c.key==="photos") permit={id:c.id,args:c.args,signal:ctx?.signal};
      t.approved=undefined;
      return {input:{...c.args}};
    },
    consume(id,args) {
      if (!permit || !turn?.current?.authorized || turn.ctx.signal?.aborted || turn.signal.aborted || permit.signal?.aborted ||
          turn.halted || permit.id!==id || !match(permit.args,args)) return false;
      turn.current.consumed=true;
      permit=undefined;
      return true;
    },
    result(event) {
      const t=turn, c=t?.current;
      if (!c || !c.id || t.halted || event.toolCallId!==c.id) return;
      permit=undefined;
      const {i,...input}=event.input || {};
      const block=event.content;
      const single=typeof block==="string" || (Array.isArray(block) && block.length===1 &&
        block[0]?.type==="text" && typeof block[0].text==="string");
      if (c.key==="photos") {
        const valid=single && c.authorized && c.consumed && !t.signal.aborted &&
          (i===undefined || typeof i==="string") && event.toolName==="workbench" && match(c.args,input);
        const text=valid ? messageText(event) : "";
        const at=Date.now();
        const data=valid && event.isError===false && verifyPhotos(c.args,text,at);
        if (!data) {
          const reason=valid && event.isError===true ? text : "";
          t.media={...t.media,phase:["changed","oversize"].includes(reason)?"paused":"failed"};
          t.inFlight=false;
          t.current=undefined;
          return stop(t,problemFor(reason,c.args.path));
        }
        t.media=completedMedia(t.media,data,c.id,at);
        t.inFlight=false;
        t.state="complete";
        t.current=undefined;
        t.ids.push(c.id); t.done.push(c.key);
        t.answer=answerFor(data);
        save(t);
        // The terminal shows a short observation. Keep the original
        // structured proof in local tool details for verified follow-ups.
        return {content:[{type:"text",text:totals(data)+" · metadata only"}],
          details:{photoInventory:data}};
      }
      const result=single && c.authorized && !t.ctx.signal?.aborted && (c.args.op!=="phone_review" || c.consumed) &&
        (i===undefined || typeof i==="string") && event.toolName==="workbench" && event.isError===false && match(c.args,input) &&
        receipt(c.key,messageText(event));
      if (!result) return stop(t,"I couldn’t verify "+c.key+". No further lookup ran.");
      t.lines.push(result);
      t.done.push(c.key);
      t.ids.push(c.id);
      t.inFlight=false;
      t.current=undefined;
      if (t.tasks.length===t.done.length) {
        t.state=t.done.includes("screenshots") && !t.done.includes("screen_text") ? "metadata_only" : "complete";
        if (t.state==="metadata_only") t.lines.push(note);
      }
      save(t);
    },
    finish() {
      const t=turn;
      if (!t.selected && !t.halted) {
        t.controller.abort();
        stop(t,"The request ended before planning completed. No lookup ran.");
      }
      if (!t.answer && t.done.length!==t.tasks.length) stop(t,"The lookup ended without a verified result.");
      return {content:[{type:"text",text:[...t.lines,t.answer].filter(Boolean).join("\n") || "No verified result."}]};
    }
  };
}
