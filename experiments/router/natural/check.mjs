import fs from 'node:fs'
import assert from 'node:assert/strict'
let html=fs.readFileSync('natural/report.html','utf8'),script=html.split('<script>')[1].split('</script>')[0]
const nodes={};global.Option=class{}
global.document={createElement(){return {}},getElementById(k){return nodes[k]??={value:k==='g'?'phone':'',add(){},replaceChildren(){},insertRow(){return {insertCell(){return {append(){}}}}}}}}
new Function('assert',script+`
assert.equal(Object.keys(C).length,21)
for(const [k,v] of Object.entries({phone:7,search:61,android:437,wild:66,overlap:12})){
 el('g').value=k;draw();assert.equal(el('total').textContent,v+' records')
}
el('d').checked=true;el('g').value='android';el('b').value='prior';draw();assert.equal(el('total').textContent,'11 records')
`)(assert)
console.log('Verified all populations and paired differences')
