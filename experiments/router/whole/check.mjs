import fs from 'node:fs'
import assert from 'node:assert/strict'
const nodes={}
global.Option=class{}
global.document={getElementById(id){return nodes[id]??={value:id==='mode'?'all':'',add(){},replaceChildren(){},insertRow(){return {insertCell(){return {}}}}}}}
const script=fs.readFileSync('whole/report.html','utf8').split('<script>')[1].split('</script>')[0]
new Function('assert',script+`
for(const k of Object.keys(names)){
 assert.ok(head.includes(k));$('b').value=k
 for(const [mode,n] of [['all',k.startsWith('probe_')?992:1696],['both',288],['mention',288],['reject',288],['extra',64],['only',64]]){
  $('mode').value=mode;draw();assert.equal($('count').textContent,n+' prompts')
 }
}
$('mode').value='all';$('probe').onclick();assert.equal($('count').textContent,'992 prompts')
$('routes').onclick();assert.equal($('count').textContent,'1696 prompts')
$('mode').value='change';draw()
assert.equal($('count').textContent,data.filter(a=>a[head.indexOf('previous')]!==a[head.indexOf('updated')]).length+' prompts')
`)(assert)
console.log('Verified report and matched proposal filters')
