import {spawn,execFileSync} from 'node:child_process';
import {mkdtemp,readFile,writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';import {join} from 'node:path';
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn,name){const end=Date.now()+30000;while(Date.now()<end){try{const v=await fn();if(v)return v}catch{}await pause(300)}throw Error(name+' timed out')}
const env=await readFile('.env','utf8');if(!/^APP_ENV=development\s*$/m.test(env)||!/^AI_PROVIDER=http\s*$/m.test(env))throw Error('Browser verification requires development real AI');const password=env.match(/^DEV_SEED_PASSWORD=(.*)$/m)[1].trim().replace(/^["']|["']$/g,'');
const profile=await mkdtemp(join(tmpdir(),'medvision-viewer-'));
const chrome=spawn(process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-first-run','--no-default-browser-check','--remote-debugging-port=9242','--user-data-dir='+profile,'about:blank'],{windowsHide:true,stdio:'ignore'});
let evaluate;let ws,id=0;const calls=new Map(),errors=[];
try{
const pages=await until(async()=>await (await fetch('http://127.0.0.1:9242/json')).json(),'Chrome');
ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const p=calls.get(m.id);if(p){calls.delete(m.id);m.error?p.reject(m.error):p.resolve(m.result)}}if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails)};
const send=(method,params={})=>new Promise((resolve,reject)=>{const n=++id;calls.set(n,{resolve,reject});setTimeout(()=>{if(calls.delete(n))reject(Error(method+' timeout'))},15000).unref();ws.send(JSON.stringify({id:n,method,params}))});
evaluate=async expression=>{const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);return r.result.value};
await send('Emulation.setDeviceMetricsOverride',{width:1280,height:1100,deviceScaleFactor:1,mobile:false});await send('Page.enable');await send('Page.addScriptToEvaluateOnNewDocument',{source:"localStorage.setItem('medvision.language','en')"});await send('Runtime.enable');await send('Page.navigate',{url:'http://localhost:5173/login'});
await until(()=>evaluate('Boolean(document.querySelector("input[type=email]"))'),'login form');
await evaluate('(()=>{const set=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").set;const fields=[[document.querySelector("input[type=email]"),"doctor@example.com"],[document.querySelector("input[type=password]"),'+JSON.stringify(password)+']];for(const[e,v]of fields){set.call(e,v);e.dispatchEvent(new Event("input",{bubbles:true}))}})()');
await evaluate('document.querySelector("button[type=submit]").click()');
await until(()=>evaluate('location.pathname==="/doctor/dashboard"'),'UI login');
console.log('UI_LOGIN PASS');

const evidence=JSON.parse(await readFile('docs/verification/real-ai/e2e.json','utf8'));
const study=evidence.study_id;
const navigate=async path=>{await send('Page.navigate',{url:'http://localhost:5173'+path});await pause(1000)};
const clickText=async text=>{await until(()=>evaluate('Array.from(document.querySelectorAll("button")).some(b=>b.textContent.trim()==='+JSON.stringify(text)+'&&!b.disabled)'),'button '+text);await evaluate('Array.from(document.querySelectorAll("button")).find(b=>b.textContent.trim()==='+JSON.stringify(text)+'&&!b.disabled).click()');await pause(250)};
await navigate('/doctor/studies/'+study);
await until(()=>evaluate('document.body.innerText.includes("REAL AI")'),'real AI results');
let body=await evaluate('document.body.innerText');
if(!body.includes('Threshold:') || !body.includes(evidence.checkpoint_sha256) || body.includes('no inference performed'))throw Error('Missing real AI metadata');
await evaluate('(async()=>{const {default:i18n}=await import("/src/i18n/index.ts");await i18n.changeLanguage("vi")})()');
await until(()=>evaluate('document.body.innerText.includes("Tim to (Cardiomegaly)")'),'Vietnamese labels');
await evaluate('(async()=>{const {default:i18n}=await import("/src/i18n/index.ts");await i18n.changeLanguage("en")})()');
await navigate('/doctor/studies/'+study+'/viewer');
await until(()=>evaluate('Boolean(document.querySelector("canvas"))'),'viewer canvas');
await evaluate('Array.from(document.querySelectorAll("label")).find(l=>l.textContent.includes("AI / Grad-CAM")).click()');
await until(()=>evaluate('Boolean(document.querySelector("svg[aria-label^=Grad-CAM] image"))'),'real heatmap');
const geometry=async()=>evaluate(`(async()=>{
  const coreUrl=performance.getEntriesByType('resource').find(e=>e.name.includes('/@cornerstonejs_core.js?v='))?.name;
  if(!coreUrl)throw Error('Cornerstone loaded module URL missing');
  const core=await import(coreUrl);
  const view=core.getRenderingEngines().flatMap(e=>e.getViewports()).find(v=>v.getCurrentImageId?.());
  if(!view)throw Error('No Cornerstone viewport');
  const image=view.getImageData().imageData;
  const svgImage=document.querySelector('svg[aria-label="Grad-CAM heatmap"] image');
  const matrix=svgImage.transform.baseVal.consolidate().matrix;
  const points=[[0,0],[383,0],[0,383],[383,383],[191.5,191.5],[21.3,105.7]];
  let max=0;
  for(const[u,v]of points){
    const source=[(u+.5)*768/384-.5,(v+.5)*512/384-.5,0];
    const expected=view.worldToCanvas(core.utilities.transformIndexToWorld(image,source));
    const actual=[matrix.a*(u+.5)+matrix.c*(v+.5)+matrix.e,matrix.b*(u+.5)+matrix.d*(v+.5)+matrix.f];
    max=Math.max(max,Math.hypot(actual[0]-expected[0],actual[1]-expected[1]));
  }
  return {rotation_degrees:view.getRotation(),max_error_css_px:max,matrix:[matrix.a,matrix.b,matrix.c,matrix.d,matrix.e,matrix.f]};
})()`);
const transforms={initial:await geometry()};
for(const control of ['Zoom +','Right','Down','Invert','Reset']){await clickText(control);transforms[control]=await geometry()}
await evaluate(`(async()=>{const u=performance.getEntriesByType('resource').find(e=>e.name.includes('/@cornerstonejs_core.js?v=')).name;const c=await import(u);const v=c.getRenderingEngines().flatMap(e=>e.getViewports()).find(v=>v.getCurrentImageId?.());v.setViewPresentation({...v.getViewPresentation(),rotation:90});v.render();if(Math.abs(v.getRotation()-90)>0.001)throw Error('Rotation not applied')})()`);await pause(300);transforms.rotation90=await geometry();await clickText('Reset');
for(const[value]of Object.values(transforms).map(v=>[v.max_error_css_px]))if(value>0.01)throw Error('Heatmap coordinate mismatch '+value);
await send('Emulation.setDeviceMetricsOverride',{width:1050,height:900,deviceScaleFactor:1,mobile:false});await pause(800);transforms.resize=await geometry();
if(transforms.resize.max_error_css_px>0.01)throw Error('Resize mismatch');
const screenshot=await send('Page.captureScreenshot',{format:'png'});
await writeFile(join(tmpdir(),'medvision-real-gradcam.png'),Buffer.from(screenshot.data,'base64'));
const selector='document.querySelector("[role=combobox]")';
await evaluate(selector+'.dispatchEvent(new MouseEvent("mousedown",{bubbles:true,button:0}))');await evaluate(selector+'.click()');
await until(()=>evaluate('document.querySelectorAll("[role=option]").length===14'),'14 class heatmaps');
await evaluate('Array.from(document.querySelectorAll("[role=option]")).find(e=>e.textContent.includes("Cardiomegaly")).click()');
await pause(500);
await navigate('/doctor/studies/'+study);
await evaluate('(async()=>{const {signOut}=await import("/src/services/api/client.ts");await signOut()})()');
await navigate('/login');
await until(()=>evaluate('Boolean(document.querySelector("input[type=email]"))'),'patient login');
await evaluate('(()=>{const set=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").set;for(const[e,v]of [[document.querySelector("input[type=email]"),"patient1@example.com"],[document.querySelector("input[type=password]"),'+JSON.stringify(password)+']]){set.call(e,v);e.dispatchEvent(new Event("input",{bubbles:true}))}})()');
await evaluate('document.querySelector("button[type=submit]").click()');
await until(()=>evaluate('location.pathname==="/patient/dashboard"'),'patient signed in');
await navigate('/patient/studies/'+study);
await until(()=>evaluate('document.body.innerText.includes("Nonclinical real-AI end-to-end verification.")'),'released patient report');
if(await evaluate('document.body.innerText.includes("REAL AI")'))throw Error('AI internals exposed to patient');
if(errors.length)throw Error(JSON.stringify(errors));
const report={study_id:study,doctor_real_results:'PASS',vi_en_labels:'PASS',real_heatmap:'PASS',class_selector_count:14,transforms,patient_released_report:'PASS',browser_exceptions:errors.length};
await writeFile('docs/verification/real-ai/browser.json',JSON.stringify(report,null,2));
console.log(JSON.stringify(report,null,2));
}catch(error){console.log('DIAGNOSTIC',await evaluate('({body:document.body.innerText,images:document.querySelectorAll(\"svg image\").length,checks:Array.from(document.querySelectorAll(\"input[type=checkbox]\")).map(e=>e.checked)})'));console.log('EXCEPTIONS',JSON.stringify(errors));throw error}finally{if(ws?.readyState===1)ws.send(JSON.stringify({id:++id,method:'Browser.close'}));await pause(400);ws?.close();chrome.kill()}
