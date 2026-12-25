import fs from 'node:fs'
import assert from 'node:assert/strict'
const nodes={}
global.document={getElementById(id){return nodes[id]??={value:id==='mode'?'all':'',replaceChildren(){},insertRow(){return {insertCell(){return {}}}}}}}
const script=fs.readFileSync('cascade/report.html','utf8').split('<script>')[1].split('</script>')[0]
new Function('assert',script+`
assert.equal($('count').textContent,'1696 prompts')
for(const [mode,count] of [['called',306],['error',65]]){
 $('mode').value=mode;draw();assert.equal($('count').textContent,count+' prompts')
}
$('mode').value='all';$('q').value='battery';draw();assert.equal($('count').textContent,data.filter(r=>r[2].toLowerCase().includes('battery')).length+' prompts')
`)(assert)
console.log('Verified report rows, search, error and verifier filters')
