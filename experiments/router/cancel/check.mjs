import fs from 'node:fs'
import assert from 'node:assert/strict'
const nodes={}
global.Option=class{}
global.document={getElementById(id){return nodes[id]??={value:id==='mode'?'all':'',add(){},replaceChildren(){},insertRow(){return {insertCell(){return {}}}}}}}
const script=fs.readFileSync('cancel/report.html','utf8').split('<script>')[1].split('</script>')[0]
new Function('assert',script+`
for(const k of Object.keys(names)){
 assert.ok(head.includes(k));$('b').value=k
 for(const [mode,n] of [['all',1280],['switch',256],['restore',96]]){
  $('mode').value=mode;draw();assert.equal($('count').textContent,n+' prompts')
 }
}
$('b').value='updated';$('mode').value='change';draw()
assert.equal($('count').textContent,data.filter(a=>a[head.indexOf('previous')]!==a[head.indexOf('updated')]).length+' prompts')
`)(assert)
console.log('Report filters and decision columns verified')
