// Optional PDF copies and responsive checks for these local reports.
const { chromium } = require('playwright');
const { pathToFileURL } = require('node:url');
const { resolve } = require('node:path');
const assert = require('node:assert/strict');

(async function printReports(){
  const browser = await chromium.launch({channel: 'chrome', headless: true});
  try {
    for (const name of (['bullet','reserve','clocks','tempo'].includes(process.argv[2]) ? [process.argv[2]] : ['human','model'])) {
      const page = await browser.newPage({viewport:{width: 1000, height: 1250}});
      const errors = [];
      page.on('pageerror', e => errors.push(String(e)));
      await page.goto(pathToFileURL(resolve('study',name+'.html')).href);
      await page.emulateMedia({media:'print'});
      const gaps = await page.locator('article').evaluateAll(els=>els.map(el=>{
        const f=el.querySelector('footer');
        return Math.round(f.getBoundingClientRect().top - f.previousElementSibling.getBoundingClientRect().bottom);
      }));
      console.log(name,'space above footer', gaps);
      assert.ok(gaps.every(x=>x>2));
      await page.pdf({path:'study/'+name+'.pdf',preferCSSPageSize:true,printBackground:true});
      await page.emulateMedia({media:'screen'});
      if (process.env.OHT_PREVIEW) {
        for (const [i,el] of (await page.locator('article').all()).entries())
          await el.screenshot({path:process.env.OHT_PREVIEW+'/'+name+i+'.png'});
      }
      for(const width of [1000,375]){
        await page.setViewportSize({width,height:1200});
        for (const picker of await page.locator('select').all()){
          const options = await picker.locator('option').all();
          for(let i=0;i<options.length;i++){
            await picker.selectOption({index:i});
            const valid=await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth &&
              !/NaN|undefined|Infinity/.test(document.body.innerText));
            assert.ok(valid, name+' '+width+' option '+i);
          }
        }
      }
      assert.deepEqual(errors,[]);
      await page.close();
    }
  } finally {
    await browser.close();
  }
})().catch(e=>{console.error(e);process.exitCode=1});
