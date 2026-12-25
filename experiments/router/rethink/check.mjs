import fs from 'node:fs'
import assert from 'node:assert/strict'
const nodes={}
global.Option=class{}
global.document={getElementById(id){return nodes[id]??={value:id==='mode'?'all':'',add(){},replaceChildren(){},insertRow(){return {insertCell(){return {}}}}}}}
const script=fs.readFileSync('rethink/report.html','utf8').split('<script>')[1].split('</script>')[0]
new Function('assert',script+`
for(const k of Object.keys(names)){
 assert.ok(head.includes(k));$('b').value=k
 for(const [mode,n] of [['all',1408],['switch',256],['restore',96]]){
  $('mode').value=mode;draw();assert.equal($('count').textContent,n+' prompts')
 }
}
$('b').value='updated';$('mode').value='change';draw()
assert.equal($('count').textContent,data.filter(a=>a[head.indexOf('previous')]!==a[head.indexOf('updated')]).length+' prompts')
`)(assert)
console.log('Report filters and decision columns verified')
const counts=JSON.parse(fs.readFileSync('rethink/diagnostics.json')).updated.switch
new Function('assert','stats',script+`
for(const [k,n] of [['veto',stats.correct_to_pass||0],['flip',stats.correct_to_wrong||0],['kept',stats.correct_to_correct||0],['fixed',stats.wrong_to_correct||0],['steady',128],['rev',data.filter(x=>x[6]==='2').length]]){
 $('mode').value=k;draw();assert.equal($('count').textContent,n+' prompts')
}`)(assert,counts)
