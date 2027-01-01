// Extra ceiling for synthetic conversations. Logs no content.
import {appendFileSync,readFileSync} from "node:fs";
export default function guard(api) {
  const log=kind=>appendFileSync(process.env.PI_CODING_AGENT_DIR+"/events",kind+"\n",{mode:0o600});
  if(readFileSync("/sdcard/.proof","utf8")!=="inventory-fixture" ||
     readFileSync("/home/jensen/projects/phone-lab/.proof","utf8")!=="workspace-fixture")
    throw Error("Missing isolated storage");
  api.on("tool_call",event=>{
    const {op,path}=event.input||{};
    if(event.toolName==="workbench" && ["file_inventory","photo_inventory"].includes(op) &&
       ["DCIM/Camera","Download","Documents"].includes(path)) { log("allowed"); return; }
    log("blocked");
    return {block:true,reason:"This test permits only bounded reads of the synthetic folders."};
  });
  api.on("agent_end",()=>log("end"));
  log("ready");
}
