// Optional local smoke test using an installed Playwright and its own isolated browser.
import {chromium} from 'playwright'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
import assert from 'node:assert/strict'
const browser=await chromium.launch({headless:true})
try{
 for(const width of [390,1300]){
  const page=await browser.newPage({viewport:{width,height:880}})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.goto(pathToFileURL(resolve('scale/report.html')).href)
  for(const n of [2,10,20]){
   await page.locator('[data-n="'+n+'"]').click()
   for(const cut of ['core','added','arguments','fixture','device','all']){
    await page.selectOption('#cut',cut)
    assert.equal(await page.locator('#results tbody tr').count(),7)
   }
   for(const key of ['original','rules','flat','mini','hybrid','hierarchy','shortlist']){
    await page.selectOption('#path',key)
    await page.selectOption('#right',key)
   }
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth))
   assert.deepEqual(errors,[])
   const text=await page.locator('main').innerText()
   for(const value of ['undefined','NaN','[object Object]'])assert.ok(!text.includes(value))
  }
  console.log('Passed',width)
  await page.close()
 }
}finally{await browser.close()}
