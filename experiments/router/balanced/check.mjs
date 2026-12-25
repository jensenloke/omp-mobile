import fs from 'node:fs'
import assert from 'node:assert/strict'
let script=fs.readFileSync('balanced/report.html','utf8').split('<script>')[1].split('</script>')[0]
const nodes={}
global.Option=class{}
global.document={getElementById(id){return nodes[id]??={value:'',selectedIndex:0,add(){},replaceChildren(){},insertRow(){return {insertCell(){return {}}}}}}}
new Function('assert','M',script+`
assert.equal(Object.keys(C).length,29)
for(const k in C){
  $('a').value=k
  const m=M[k]
  for(const [j,n] of [1216,1024,128,64,m.main[1]+m.by.free[1],672-m.main[0]-m.main[2]-m.by.free[0]-m.by.free[2]-m.by.contrast[0]-m.by.contrast[2],m.main[2]+m.by.free[2]+m.by.contrast[2]].entries()){
    $('category').selectedIndex=j;draw();assert.equal($('count').textContent,n+' prompts',k+' '+j)
  }
}
`)(assert,JSON.parse(fs.readFileSync('balanced/summary.json')))
console.log('All 29 methods and seven filters agree with saved results')
