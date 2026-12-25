import fs from 'node:fs'
import assert from 'node:assert/strict'
const nodes={}
global.Option=class{}
global.document={getElementById(id){return nodes[id]??={value:id==='mode'?'all':'',add(){},replaceChildren(){},insertRow(){return {insertCell(){return {}}}}}}}
const script=fs.readFileSync(process.argv.includes('--local')?'active/local/report.html':'active/report.html','utf8').split('<script>')[1].split('</script>')[0]
new Function('assert',script+`
for(const k of Object.keys(names)){
 assert.ok(head.includes(k));$('b').value=k
 for(const [mode,n] of [['all',2112],['cancel',320],['withdraw',128],['restore',128],['switch',320],['both',192],['mention',192],['reject',192],['extra',64],['only',64]]){
  $('mode').value=mode;draw();assert.equal($('count').textContent,n+' prompts')
 }
}
$('mode').value='all';
$('routes').onclick();assert.equal($('count').textContent,'2112 prompts')
$('mode').value='change';draw()
assert.equal($('count').textContent,data.filter(a=>a[head.indexOf('previous')]!==a[head.indexOf('updated')]).length+' prompts')
`)(assert)
console.log('Verified report and matched proposal filters')
