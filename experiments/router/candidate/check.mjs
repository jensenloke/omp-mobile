import fs from 'node:fs'
import assert from 'node:assert/strict'
const nodes={}
global.Option=class{}
global.document={getElementById(id){return nodes[id]??={value:'',add(){},replaceChildren(){},insertRow(){return {insertCell(){return {}}}}}}}
const script=fs.readFileSync('candidate/report.html','utf8').split('<script>')[1].split('</script>')[0]
new Function('assert',script+`
assert.equal(Object.keys(C).length,45)
for(const k in C){
 $('a').value=k
 for(const [i,n] of [[0,6],[-1,1152],[-2,512],[-3,32]]){
  $('set').value=i;draw();assert.equal($('count').textContent,n+' prompts')
 }
}
$('raw').checked=true;$('a').value='cross';$('set').value=-1;draw()
assert.equal($('raw').disabled,false)
$('diff').checked=true;draw();assert.equal($('count').textContent,D.filter((x,i)=>x.set<500&&R.cross[i]!==R.jointrole[i]).length+' prompts')
`)(assert)
console.log('All 45 methods and interactive filters verified')
