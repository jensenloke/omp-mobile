import fs from 'node:fs'
export function head(k){
 const w=new Float32Array(Uint8Array.from(fs.readFileSync((k==='intent'?'revision/':'suffice/')+k+'/flag.bin')).buffer)
 if(w.length!==1155)throw Error(k)
 return x=>{
  const z=Array.from(w.slice(-3))
  for(let i=0;i<x.length;i++)for(let j=0;j<3;j++)z[j]+=x[i]*w[i*3+j]
  return {score:Math.log(Math.exp(z[1])+Math.exp(z[2]))-z[0],label:z.indexOf(Math.max(...z)),z}
 }
}
