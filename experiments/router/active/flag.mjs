import fs from 'node:fs'
export function head(k){
 const fresh=k.startsWith('lead'),width=fresh?4:3
 const folder=fresh?'active/a/':k==='intent'?'revision/':'suffice/'
 const w=new Float32Array(Uint8Array.from(fs.readFileSync(folder+k+'/flag.bin')).buffer)
 if(w.length!==385*width)throw Error(k)
 return x=>{
  const z=Array.from(w.slice(-width))
  for(let i=0;i<x.length;i++)for(let j=0;j<width;j++)z[j]+=x[i]*w[i*width+j]
  return {score:Math.log(Math.exp(z[1])+Math.exp(z[2]))-z[0],label:z.indexOf(Math.max(...z)),z}
 }
}
