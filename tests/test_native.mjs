import assert from "node:assert/strict";
import {nativeBattery} from "../src/native-battery.js";
const sample={percentage:51,temperature:32,status:"CHARGING",plugged:"PLUGGED_AC",health:"GOOD"};
let hits=0;
function fixture(data,status=200,cache="no-store"){
  return async (address,request)=>{
    hits++;
    assert.equal(address,"http://127.0.0.1:18765/v1/omp/battery");
    assert.equal(request.method,"POST");
    assert.equal(request.redirect,"error");
    assert.equal(request.headers.Authorization,"Bearer fixture");
    assert.equal(request.headers["X-OMP-Battery"],"1");
    assert.equal(request.body,"{}");
    return new Response(JSON.stringify(data),{status,headers:{"Cache-Control":cache}});
  };
}
const key=()=>"fixture";
for(const percentage of [51,52]) {
  const data={...sample,percentage};
  assert.deepEqual(JSON.parse(await nativeBattery(fixture(data),key)),data);
}
assert.equal(hits,2);
assert.equal(await nativeBattery(fixture({},404),key),undefined);
for(const overrides of [{percentage:null},{percentage:101},{percentage:false},{status:""},
                        {health:"a\nb"},{plugged:3},{extra:true},{temperature:"NaN"}]){
  await assert.rejects(nativeBattery(fixture({...sample,...overrides}),key));
}
for(const fn of [fixture({},401),fixture({},503),fixture(sample,200,"public"),async()=>{throw Error("timeout");}]){
  await assert.rejects(nativeBattery(fn,key));
}
await assert.rejects(nativeBattery(fixture(sample),()=>""));
assert.equal(hits,14);
console.log("Native battery client checks passed");
