import {readFileSync} from "node:fs";

const keyFile="/data/data/com.termux/files/home/.local/share/local-ai-mobile/omp.key";

// Called only for the existing, fixed Workbench lookup or /phone battery.
// The body cannot carry model arguments. A 404 from an older adapter means
// no read ran. Never retry a timeout, rejection, or invalid response.
export async function nativeBattery(send=fetch, key=()=>readFileSync(keyFile,"utf8").trim()) {
  const token=key();
  if (!token) throw Error("Missing phone adapter key");
  const r=await send("http://127.0.0.1:18765/v1/omp/battery",{
    method:"POST",redirect:"error",signal:AbortSignal.timeout(8500),
    headers:{"Authorization":"Bearer "+token,"Content-Type":"application/json","X-OMP-Battery":"1"},
    body:"{}"
  });
  if (r.status===404) return;
  if (r.status!==200 || r.headers.get("Cache-Control")!=="no-store") throw Error("Battery lookup failed");
  const raw=await r.text();
  if (raw.length>1024) throw Error("Invalid battery receipt");
  const b=JSON.parse(raw);
  if (!b || Object.keys(b).length!==5 || !Number.isInteger(b.percentage) ||
      b.percentage<0 || b.percentage>100 || !Number.isFinite(b.temperature) ||
      !["health","status","plugged"].every(k=>typeof b[k]==="string" && b[k].length>0 &&
        b[k].length<=32 && Array.from(b[k]).every(c=>"ABCDEFGHIJKLMNOPQRSTUVWXYZ_".includes(c))))
    throw Error("Invalid battery receipt");
  return JSON.stringify(b);
}
