import fs from 'node:fs'
import assert from 'node:assert/strict'
let script=fs.readFileSync('transfer/report.html','utf8').split('<script>')[1].split('</script>')[0]
const nodes={}
global.Option=class{}
global.document={getElementById(id){return nodes[id]??={value:'',selectedIndex:0,add(){},replaceChildren(){},insertRow(){return {insertCell(){return {}}}}}}}
new Function('assert','M',script+`
assert.equal(Object.keys(C).length,25)
for(const k in C){
  $('a').value=k
  const m=M[k]
  for(const [j,n] of [1039,960,79,m.main[1]+m.free[1],679-m.main[0]-m.main[2]-m.free[0]-m.free[2],m.main[2]+m.free[2]].entries()){
    $('category').selectedIndex=j;draw();assert.equal($('count').textContent,n+' prompts',k+' '+j)
  }
}
`)(assert,JSON.parse(fs.readFileSync('transfer/summary.json')))
console.log('All 25 methods and six filters agree with saved results')
