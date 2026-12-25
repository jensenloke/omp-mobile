import fs from 'node:fs'
import assert from 'node:assert/strict'
const script=fs.readFileSync('selective/report.html','utf8').split('<script>')[1].split('</script>')[0]
const nodes={}
global.document={getElementById(id){return nodes[id]??={value:id==='filter'?'All':'',add(){}}}}
global.Option=class{}
new Function('assert',script+`
for(let k in L){
 model.value=k;model.onchange()
 let check=([h,f,w])=>assert(el('stats').textContent.startsWith(h+' correct / 448　 ·　 '+f+' false / 448　 ·　 '+w+' wrong'))
 check(M[k].counts);el('match').onclick();check(M[k].match)
 el('reset').onclick();el('filter').value='False';el('filter').onchange();assert.equal(+el('count').textContent.split(' ')[0],M[k].counts[1])
 slider.value=slider.max;slider.oninput();check([0,0,0])
}
assert.equal(Object.keys(M).length,21)
`) (assert)
console.log('All eight interactive comparisons passed')
