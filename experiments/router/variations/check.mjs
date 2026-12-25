import fs from 'node:fs'
import assert from 'node:assert/strict'
const nodes={}
global.Option=class{}
global.document={getElementById(id){return nodes[id]??={value:0,add(){},replaceChildren(){this.n=0},insertRow(){this.n++;return {insertCell(){return {}},lastChild:{}}}}}}
const script=fs.readFileSync('variations/report.html','utf8').split('<script>')[1].split('</script>')[0]
new Function('assert',script+`
for(const k in C){
 $('model').value=k;let n=0
 for(let i=0;i<128;i++){$('family').value=i;draw();n+=$('body').n}
 assert.equal(n,1005)
}
assert.equal(Object.keys(C).length,21)
`)(assert)
console.log('All 21 models and 128 families verified')
