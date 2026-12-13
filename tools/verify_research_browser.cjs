// Requires the disposable --browser-server fixture. Refuses operational servers.
const {chromium}=require('playwright');
const path=require('path'),os=require('os'),fs=require('fs');
(async()=>{
 const base='http://127.0.0.1:8767',out=process.env.RESEARCH_EVIDENCE_DIR||path.join(os.tmpdir(),'ics-research-browser-evidence');fs.mkdirSync(out,{recursive:true});
 const browser=await chromium.launch({executablePath:process.env.STUDIO_CHROMIUM_PATH||undefined,headless:true,args:['--no-sandbox']});
 try{
 const page=await browser.newPage({viewport:{width:1440,height:1000}}),errors=[];
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
 await page.route('**/*',r=>r.request().url().startsWith(base+'/')?r.continue():r.abort());
 const response=await page.goto(base+'/');if(response.headers()['x-ics-test-fixture']!=='research-offline')throw Error('Refusing non-fixture server');
 await page.waitForSelector('#stats .card');await page.getByRole('button',{name:'Pesquisa',exact:true}).click();
 let f=page.locator('#researchBriefForm');await f.locator('[name=request_id]').fill('BROWSER-RESEARCH');await f.locator('[name=need]').fill('Organização de cosméticos — teste sintético');await f.locator('button').click();
 await page.waitForFunction(()=>document.querySelectorAll('#researchCandidates>.card').length===2);
 if((await page.locator('#researchCandidates').textContent()).split('INSUFFICIENT_DATA').length<3)throw Error('Missing explicit insufficient states');
 const before=await page.evaluate(()=>fetch('/api/state').then(r=>r.json()));if(before.products.length)throw Error('Catalog populated before approval');
 for(let index=0;index<2;index++){
  const card=page.locator('#researchCandidates>.card').nth(index),form=card.locator('form');
  for(const ck of await form.locator('input[type=checkbox]').all())await ck.check();
  await form.locator('[name=need_score]').fill('90');await form.locator('[name=identity_score]').fill('90');await form.locator('[name=delivery_score]').fill('80');
  await form.locator('[name=note]').fill('Conferência integral de dados sintéticos; sem validade comercial. Notas de necessidade e identidade 90 para testar comparação.');
  await form.getByRole('button',{name:'Salvar revisão das evidências'}).click();
  await page.waitForFunction(i=>document.querySelectorAll('#researchCandidates>.card')[i].textContent.includes('Adequação: COMPARABLE'),index);
 }
 for(const ck of await page.locator('[name=research_selection]').all())await ck.check();
 page.on('dialog',d=>d.accept());await page.locator('#researchPromote').click();
 await page.waitForFunction(()=>document.querySelector('#notice').textContent.includes('proveniência preservada'));
 await page.screenshot({path:path.join(out,'research-ranked-and-promoted.png'),fullPage:true});
 await page.getByRole('button',{name:'Catálogo',exact:true}).click();
 await page.waitForFunction(()=>document.querySelector('#catalogTable table').textContent.includes('Amazon')&&document.querySelector('#catalogTable table').textContent.includes('Mercado Livre'));
 await page.locator('#filterMarket').selectOption('Amazon');if((await page.locator('#catalogTable table').textContent()).includes('Mercado Livre'))throw Error('Filter ignored');await page.locator('#filterMarket').selectOption('');
 await page.screenshot({path:path.join(out,'research-catalog-two-offers.png'),fullPage:true});
 await page.setViewportSize({width:390,height:844});await page.getByRole('button',{name:'Pesquisa',exact:true}).click();
 await page.screenshot({path:path.join(out,'research-mobile.png'),fullPage:true});
 if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('Mobile horizontal overflow');
 // Separate unpromoted research: explicit rejection with reason, history and reload.
 await page.setViewportSize({width:1440,height:1000});
 await f.locator('[name=request_id]').fill('BROWSER-REJECT');await f.locator('button').click();
 await page.waitForFunction(()=>document.querySelector('#researchCurrent').textContent.includes('BROWSER-REJECT')&&document.querySelectorAll('#researchCandidates>.card').length===2);
 let rejectedCard=page.locator('#researchCandidates>.card').first();
 await rejectedCard.getByRole('textbox',{name:'Motivo da rejeição'}).fill('Rejeição sintética: evidência inadequada, nenhuma publicação.');
 await rejectedCard.getByRole('button',{name:'Rejeitar candidato',exact:true}).click();
 await page.waitForFunction(()=>document.querySelector('#researchCandidates').textContent.includes('REJECTED ·'));
 await page.reload();await page.waitForSelector('#stats .card');await page.getByRole('button',{name:'Pesquisa',exact:true}).click();
 await page.locator('#researchHistory').selectOption('BROWSER-REJECT');await page.locator('#researchHistoryForm button').click();
 await page.waitForFunction(()=>document.querySelector('#researchCandidates').textContent.includes('REJECTED ·'));
 const rejected=page.locator('#researchCandidates>.card').filter({hasText:'REJECTED ·'});
 if(!await rejected.locator('[name=research_selection]').isDisabled())throw Error('Rejected candidate selectable');
 await page.setViewportSize({width:390,height:844});
 await page.screenshot({path:path.join(out,'research-rejected-mobile.png'),fullPage:true});
 if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('Rejected mobile overflow');
 if(errors.length)throw Error(errors.join('\n'));
 const state=await page.evaluate(()=>fetch('/api/state').then(r=>r.json()));if(state.products.length!==1||state.offers.length!==2||state.research_promotions.length!==1)throw Error('Unexpected promoted catalog');
 console.log('PASS Chromium offline: briefing, fake discovery with runtime, two candidates, INSUFFICIENT_DATA, evidence review, independent indicators, human approval, one product/two offers, provenance manifest, catalog filter, mobile and persisted rejection after reload. Zero pageerrors/console errors. External network blocked.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
