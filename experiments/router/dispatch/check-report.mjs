// Run from a restored lab root with Playwright installed. No phone or network required.
import assert from 'node:assert/strict'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import {chromium} from 'playwright'

const pageURL=pathToFileURL(resolve('dispatch/report.html')).href
const browser=await chromium.launch({headless:true})
try{
 for(const width of [390,1300]){
  const page=await browser.newPage({viewport:{width,height:900},offline:true,reducedMotion:'reduce'})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('request',r=>{if(r.url()!==pageURL)errors.push('Unexpected resource')})
  await page.goto(pageURL)
  assert.deepEqual(errors,[])
  const snapshot=await page.evaluate(()=>JSON.parse(document.getElementById('evidence').textContent))
  const ids=Object.keys(snapshot.live.sizes['2'].all)
  assert.equal(ids.length,11)
  assert.equal(await page.locator('#hybrids .panel').count(),2)
  assert.ok((await page.locator('#state').textContent()).includes(snapshot.live.observations===snapshot.total&&!Object.keys(snapshot.live.issues).length?'Completed':'Partial'))
  await page.evaluate(()=>{for(const d of document.querySelectorAll('details'))d.open=true})
  for(const n of [2,10,20]){
   const b=page.locator('[data-size="'+n+'"]')
   await b.click()
   assert.equal(await b.getAttribute('aria-pressed'),'true')
   assert.equal(await page.locator('#branches .branch').count(),3)
   for(const group of ['core','added','device','fixture','arguments','all']){
    await page.selectOption('#cut',group)
    const rows=snapshot.live.sizes[n][group]
    assert.equal(await page.locator('#results tbody tr').count(),11)
    const expected=Object.values(rows).reduce((v,r)=>v+r.n,0)
    const total=await page.locator('#results tbody tr td:nth-child(2)').evaluateAll(nodes=>nodes.reduce((v,n)=>v+Number(n.innerText),0))
    assert.equal(total,expected)
    const valid=await page.locator('#results tr.highlight td:nth-child(3)').innerText()
    assert.equal(valid,rows.adaptive.positive?rows.adaptive.complete+' / '+rows.adaptive.positive:'—')
   }
   for(const k of ids){
    await page.selectOption('#inspect',k)
    await page.selectOption('#right',k)
    assert.equal(await page.locator('#matched').isVisible(),k!=='adaptive')
   }
   for(const [a,c] of [['adaptive','hybrid'],['hybrid','adaptive'],['flat','tuned'],['adaptive','hybrid']]){
    await page.selectOption('#left',a)
    await page.selectOption('#right',c)
    const pair=snapshot.live.sizes[n].pairs[a+'-'+c]||snapshot.live.sizes[n].pairs[c+'-'+a]
    assert.equal(await page.locator('#matched tbody tr').count(),2)
    assert.equal(Number(await page.locator('#matched tbody tr:first-child td:nth-child(2)').textContent()),pair.shared.left.n)
   }
   for(const group of ['by_tool','by_kind']){
    await page.selectOption('#stratum',group)
    assert.equal(await page.locator('#strata tbody tr').count(),Object.keys(snapshot.dry.sizes[n][group]).length)
   }
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth))
   assert.deepEqual(errors,[])
   const text=await page.locator('body').innerText()
   for(const forbidden of ['undefined','NaN','[object Object]','null%','Infinity','/Users/','/home/','Bearer '])assert.ok(!text.includes(forbidden),forbidden)
  }
  console.log('Passed',width+'px',snapshot.live.observations,'live observations')
  await page.close()
 }
}finally{await browser.close()}
