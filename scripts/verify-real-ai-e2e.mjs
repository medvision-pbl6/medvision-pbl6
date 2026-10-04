import {spawn,execFileSync} from 'node:child_process';
import {mkdtemp,readFile,writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';import {join} from 'node:path';
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn,name){const end=Date.now()+120000;while(Date.now()<end){try{const v=await fn();if(v)return v}catch{}await pause(300)}throw Error(name+' timed out')}
const env=await readFile('.env','utf8');if(!/^APP_ENV=development\s*$/m.test(env)||!/^AI_PROVIDER=http\s*$/m.test(env))throw Error('Browser verification requires development REAL AI');const password=env.match(/^DEV_SEED_PASSWORD=(.*)$/m)[1].trim().replace(/^["']|["']$/g,'');
const profile=await mkdtemp(join(tmpdir(),'medvision-viewer-'));
const chrome=spawn(process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-first-run','--no-default-browser-check','--remote-debugging-port=9242','--user-data-dir='+profile,'about:blank'],{windowsHide:true,stdio:'ignore'});
let evaluate,aiStopped=false;let ws,id=0;const calls=new Map(),errors=[];
try{
const pages=await until(async()=>await (await fetch('http://127.0.0.1:9242/json')).json(),'Chrome');
ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const p=calls.get(m.id);if(p){calls.delete(m.id);m.error?p.reject(m.error):p.resolve(m.result)}}if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails)};
const send=(method,params={})=>new Promise((resolve,reject)=>{const n=++id;calls.set(n,{resolve,reject});setTimeout(()=>{if(calls.delete(n))reject(Error(method+' timeout'))},15000).unref();ws.send(JSON.stringify({id:n,method,params}))});
evaluate=async expression=>{const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);return r.result.value};
await send('Emulation.setDeviceMetricsOverride',{width:1280,height:1100,deviceScaleFactor:1,mobile:false});await send('Page.enable');await send('Page.addScriptToEvaluateOnNewDocument',{source:"localStorage.setItem('medvision.language','en')"});await send('Runtime.enable');await send('Page.navigate',{url:'http://localhost:5173/login'});
await until(()=>evaluate('Boolean(document.querySelector("input[autocomplete=username]"))'),'login form');
await evaluate('(()=>{const set=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").set;const fields=[[document.querySelector("input[autocomplete=username]"),"staff@example.com"],[document.querySelector("input[type=password]"),'+JSON.stringify(password)+']];for(const[e,v]of fields){set.call(e,v);e.dispatchEvent(new Event("input",{bubbles:true}))}})()');
await evaluate('document.querySelector("button[type=submit]").click()');
await until(()=>evaluate('location.pathname==="/staff/dashboard"'),'UI login');
console.log('UI_LOGIN PASS');

const clickText=async text=>{await until(()=>evaluate('Array.from(document.querySelectorAll("button")).some(b=>b.textContent.trim().toLowerCase()==='+JSON.stringify(text.toLowerCase())+'&&!b.disabled)'),'button '+text);await evaluate('Array.from(document.querySelectorAll("button")).find(b=>b.textContent.trim().toLowerCase()==='+JSON.stringify(text.toLowerCase())+'&&!b.disabled).click()')};
const fill=async(label,value)=>{await until(()=>evaluate('Array.from(document.querySelectorAll("label")).some(l=>l.textContent.startsWith('+JSON.stringify(label)+'))'),"field "+label);await evaluate('(()=>{const label=Array.from(document.querySelectorAll("label")).find(l=>l.textContent.startsWith('+JSON.stringify(label)+'));const e=document.getElementById(label.htmlFor);const proto=e.tagName==="TEXTAREA"?HTMLTextAreaElement.prototype:HTMLInputElement.prototype;Object.getOwnPropertyDescriptor(proto,"value").set.call(e,'+JSON.stringify(value)+');e.dispatchEvent(new Event("input",{bubbles:true}))})()');await pause(100)};
const body=()=>evaluate('document.body.innerText');
const waitText=text=>until(async()=>(await body()).includes(text),text);
const navigate=async path=>{await send('Page.navigate',{url:'http://localhost:5173'+path});await pause(900)};
const loginUI=async role=>{await navigate('/login');await until(()=>evaluate('Boolean(document.querySelector("input[autocomplete=username]"))'),'login form');await fill('Account or email',role+'@example.com');await fill('Password',password);await clickText('Sign in');await until(()=>evaluate('!location.pathname.includes("/login")'),'sign in '+role)};


const stamp=Date.now();
await navigate('/staff/patients');
await fill('Search name or patient code','DEMO-P001');
await waitText('Demo Patient 1');
const patientPath=await until(()=>evaluate('Array.from(document.querySelectorAll("a")).find(a=>a.textContent.trim()==="Demo Patient 1")?.getAttribute("href")'),'test patient');
await navigate(patientPath);
const createPath=await evaluate('Array.from(document.querySelectorAll("a")).find(a=>a.textContent==="Create study").getAttribute("href")');
await navigate(createPath);
await fill('Examination / description','Nonclinical REAL AI browser verification '+stamp);
await clickText('Create study');await waitText('Prepare study');
const study=await evaluate('location.pathname.split("/")[3]');
await fill('Chief complaint','Synthetic complaint for model integration');
await fill('History','No real patient data');
await fill('Clinical notes','Engineering verification only');
await fill('Symptoms (one per line)','Synthetic symptom');
await clickText('Save clinical information');await waitText('Continue to DICOM');
await fill('Test name','Synthetic lab');await fill('Value','1');await fill('Unit','test');await fill('Reference range','0-2');
await clickText('Add laboratory result');await waitText('Laboratory result saved.');
await clickText('Continue to DICOM');
const python='import pydicom;from pydicom.uid import generate_uid;d=pydicom.dcmread("/tmp/medvision-synthetic.dcm");d.SOPInstanceUID=generate_uid();d.file_meta.MediaStorageSOPInstanceUID=d.SOPInstanceUID;d.StudyInstanceUID=generate_uid();d.SeriesInstanceUID=generate_uid();d.save_as("/tmp/medvision-browser.dcm",enforce_file_format=True)';
execFileSync('docker',['compose','exec','-T','backend','python','-c',python],{windowsHide:true});
const file=join(tmpdir(),'medvision-real-ui-'+stamp+'.dcm');
execFileSync('docker',['compose','cp','backend:/tmp/medvision-browser.dcm',file],{windowsHide:true,stdio:'pipe'});
const input=await until(async()=>{const found=await send('Runtime.evaluate',{expression:'document.querySelector(\'input[type=file]\')',returnByValue:false});return found.result.objectId?found:null},'DICOM file input');
await send('DOM.setFileInputFiles',{objectId:input.result.objectId,files:[file]});
await waitText('Uploaded successfully.');await clickText('Finish ingestion');await waitText('Ingestion completed.');
await navigate('/staff/studies/'+study);await clickText('Request AI analysis');
const apiRead=path=>evaluate('(async()=>{const {api}=await import("/src/services/api/client.ts");return await api('+JSON.stringify(path)+')})()');
const states=['QUEUED'];
let ai;
await until(async()=>{ai=await apiRead('/studies/'+study+'/ai');const status=ai.jobs[0]?.status;if(status&&!states.includes(status))states.push(status);if(status==='FAILED')throw Error(JSON.stringify(ai));return status==='COMPLETED'},'real Celery completion');
const result=ai.results[0], snapshot=JSON.stringify(result);
if(ai.results.length!==1||result.is_mock||result.provenance.provider!=='real'||result.findings.length!==14)throw Error('Not a real 14-class result');
const reference=JSON.parse(await readFile('docs/verification/real-ai/model-audit.json','utf8'));
const differences=reference.labels.map((label,index)=>Math.abs(result.findings.find(f=>f.label===label).probability-reference.scores[index]));
if(Math.max(...differences)>1e-6)throw Error('Original/worker score mismatch');
if(!result.findings.every(f=>f.threshold===reference.thresholds[f.label]&&f.positive===(f.probability>=f.threshold)&&f.localizations.length===1))throw Error('Threshold/heatmap persistence mismatch');
const studyData=await apiRead('/studies/'+study);
await clickText('Request Hermes assessment');
await until(async()=>{const h=await apiRead('/studies/'+study+'/hermes');return h.runs[0]?.status==='COMPLETED'},'mock Hermes completion');
const hermes=await apiRead('/studies/'+study+'/hermes');
if(!hermes.assessments[0].is_mock||hermes.runs[0].ai_result_id!==result.id)throw Error('Wrong Hermes input');
console.log('FRESH_STAFF_REAL_CELERY_MOCK_HERMES PASS',study);
await clickText('Sign out');await loginUI('doctor');
await navigate('/doctor/worklist');await fill('Patient or study code',studyData.code);await clickText('Refresh studies');await waitText(studyData.code);
await navigate('/doctor/studies/'+study);await waitText('REAL AI');await waitText('DEVELOPMENT MOCK · no medical reasoning performed');
if((await body()).includes('no medical inference performed'))throw Error('Real AI mislabeled mock');
await evaluate('(async()=>{const {default:i18n}=await import("/src/i18n/index.ts");await i18n.changeLanguage("vi")})()');
await waitText('Tim to (Cardiomegaly)');await waitText('Điểm dự đoán của mô hình');
await evaluate('(async()=>{const {default:i18n}=await import("/src/i18n/index.ts");await i18n.changeLanguage("en")})()');
await waitText('Model score for a radiographic finding');
await clickText('Claim and start review');
await navigate('/doctor/studies/'+study+'/viewer');
await until(()=>evaluate('Array.from(document.querySelectorAll("button")).some(b=>b.textContent==="Zoom in"&&!b.disabled)'),'original DICOM');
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
  return {max_error_css_px:max,matrix:[matrix.a,matrix.b,matrix.c,matrix.d,matrix.e,matrix.f]};
})()`);

const transforms={initial:await geometry()};
for(const control of ['Zoom in','Right','Down','Invert','Reset']){await clickText(control);await pause(300);transforms[control]=await geometry()}
await fill('Window center','1500');await fill('Window width','1000');await clickText('Apply window');await pause(300);transforms.window_level=await geometry();
for(const item of Object.values(transforms))if(item.max_error_css_px>0.01)throw Error('Heatmap alignment mismatch');
const checkClass=async label=>{
  const expected=result.findings.find(f=>f.label===label).localizations[0];
  return until(async()=>{
    const actual=await evaluate('(async()=>{const img=document.querySelector("svg[aria-label^=Grad-CAM] image");if(!img)return null;const bytes=await(await fetch(img.getAttribute("href"))).arrayBuffer();return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes))).map(v=>v.toString(16).padStart(2,"0")).join("")})()');
    return actual===expected.geometry.artifact_sha256 ? {label,artifact_sha256:actual}:false;
  },'class artifact '+label);
};
const classes=[await checkClass(result.findings[0].label)];
const choose=async(label,value,index=0)=>{
 const selector='Array.from(document.querySelectorAll("[role=combobox]")).filter(e=>(e.getAttribute("aria-labelledby")||"").split(" ").map(id=>document.getElementById(id)?.textContent||"").join(" ").includes('+JSON.stringify(label)+'))['+index+']';
 await evaluate(selector+'.dispatchEvent(new MouseEvent("mousedown",{bubbles:true,button:0}))');await evaluate(selector+'.click()');
 await until(()=>evaluate('Array.from(document.querySelectorAll("[role=option]")).some(o=>o.textContent.includes('+JSON.stringify(value)+'))'),'option '+value);
 await evaluate('Array.from(document.querySelectorAll("[role=option]")).find(o=>o.textContent.includes('+JSON.stringify(value)+')).click()');
 await until(()=>evaluate(selector+'.textContent.includes('+JSON.stringify(value)+')'),'selected '+value);
 await until(()=>evaluate('document.querySelectorAll(\"[role=option]\").length===0'),'menu closed');await pause(350);
};
await choose('Grad-CAM','Cardiomegaly');classes.push(await checkClass('Cardiomegaly'));
await choose('Grad-CAM','Pneumothorax');classes.push(await checkClass('Pneumothorax'));
const screenshot=await send('Page.captureScreenshot',{format:'png'});
await writeFile(join(tmpdir(),'medvision-real-gradcam-final.png'),Buffer.from(screenshot.data,'base64'));
try{
 aiStopped=true;execFileSync('docker',['compose','stop','ai-service'],{windowsHide:true,stdio:'pipe'});
 await navigate('/doctor/studies/'+study+'/viewer');
 await until(()=>evaluate('Array.from(document.querySelectorAll("button")).some(b=>b.textContent==="Zoom in"&&!b.disabled)'),'DICOM with AI down');
 for(const text of ['Zoom in','Right','Apply window','Invert','Reset'])await clickText(text);
 const originals=await apiRead('/studies/'+study+'/imaging');
 const manual=await evaluate('(async()=>{const {api}=await import("/src/services/api/client.ts");const b=await api("/imaging/instances/'+result.findings[0].instance_id+'/frames/0",{},true,"binary");return b.byteLength})()');
 if(!originals.items.length||manual!==512*768*4)throw Error('Original unavailable with AI down');
}finally{execFileSync('docker',['compose','start','ai-service'],{windowsHide:true,stdio:'pipe'});aiStopped=false}
console.log('REAL_HEATMAP_ALIGNMENT_SWITCHING_AI_DOWN PASS');
await clickText('Sign out');await loginUI('doctor');
await navigate('/doctor/studies/'+study);await waitText('Record doctor action');
for(let index=0;index<14;index++){
 await evaluate('Array.from(document.querySelectorAll("button")).filter(b=>b.textContent==="Record doctor action")['+index+'].click()');
 await until(async()=>{const r=await apiRead('/studies/'+study+'/review');return new Set(r.items.filter(x=>x.original_finding_id).map(x=>x.original_finding_id)).size===index+1},'review finding '+index);
}
await choose('Doctor action','Edit',0);await fill('Doctor correction','Independent synthetic correction');await fill('Reason (required)','Synthetic edit rationale');await clickText('Record doctor action');await waitText('Doctor: Edit');
await choose('Doctor action','Accept',0);
await choose('Doctor action','Reject',1);await fill('Reason (required)','Synthetic rejection rationale');
await evaluate('Array.from(document.querySelectorAll("button")).filter(b=>b.textContent==="Record doctor action")[1].click()');await waitText('Doctor: Reject');
await fill('Doctor finding','Independent synthetic doctor finding');await fill('Context / reason','Engineering verification only');await clickText('Add doctor finding');await waitText('DOCTOR · Add');
await clickText('Complete review');
await until(()=>evaluate('Array.from(document.querySelectorAll("label")).some(l=>l.textContent.includes("Doctor-authored report"))'),'report editor');
const reportText='Nonclinical REAL AI browser report '+stamp+'. Doctor-authored; not for clinical use.';
await fill('Doctor-authored report',reportText);await clickText('Save report draft');await clickText('Sign saved report');await clickText('Confirm sign');await clickText('Release to patient');await clickText('Confirm release');
const reports=await until(async()=>{const r=await apiRead('/studies/'+study+'/reports');return r.versions.some(v=>v.released_at)?r:false},'released report');
const finalAI=await apiRead('/studies/'+study+'/ai');
if(JSON.stringify(finalAI.results[0])!==snapshot)throw Error('AI mutated by doctor review');
const review=await apiRead('/studies/'+study+'/review');
for(const action of ['ACCEPT','EDIT','REJECT','ADD'])if(!review.items.some(i=>i.action===action))throw Error('Missing action '+action);
await clickText('Sign out');await loginUI('patient1');await navigate('/patient/studies/'+study);await waitText(reportText);
if((await body()).includes('REAL AI\n')||(await body()).includes('Cardiomegaly')||(await body()).includes('Grad-CAM'))throw Error('Patient internal AI leak');
const denied=await evaluate('(async()=>{const {api}=await import("/src/services/api/client.ts");const paths=["/studies/'+study+'/ai","/studies/'+study+'/review","'+result.findings[0].localizations[0].artifact_url+'"];return await Promise.all(paths.map(async p=>{try{await api(p);return 200}catch(e){return e.status}}))})()');
if(!denied.every(x=>x===403))throw Error('Patient internal endpoint exposed');
await clickText('Sign out');await loginUI('patient2');await navigate('/patient/studies/'+study);await waitText('NOT FOUND');
const otherDenied=await evaluate('(async()=>{const {api}=await import("/src/services/api/client.ts");try{await api("/reports/released/'+reports.versions[0].id+'");return 200}catch(e){return e.status}})()');
if(otherDenied!==404)throw Error('Other patient accessed report');
await clickText('Sign out');await loginUI('admin');await navigate('/admin/ai-jobs');await fill('Study code',studyData.code);await clickText(studyData.code);await waitText('http');await clickText('Close job details');await navigate('/admin/audit');await waitText('Read report');
if(errors.length)throw Error(JSON.stringify(errors));
const evidence={verified_at:new Date().toISOString(),patient_id:studyData.patient_id,study_id:study,study_code:studyData.code,ai_job_id:ai.jobs[0].id,ai_run_id:ai.runs[0].id,ai_result_id:result.id,report_id:reports.versions[0].id,model_version:result.model.version,checkpoint_sha256:result.provenance.checkpoint_sha256,provenance:result.provenance,preprocessing_version:result.preprocessing_version,threshold_version:result.threshold.version,created_at:result.created_at,states,findings:14,heatmaps:14,max_original_score_difference:Math.max(...differences),transforms,class_artifacts:classes,ai_down_original_viewer:'PASS',hermes_mode:'mock',hermes_real_result_id:hermes.runs[0].ai_result_id,doctor_actions:['ACCEPT','EDIT','REJECT','ADD'],ai_immutable_after_review:true,patient_release:'PASS',patient_internal_denied:denied,other_patient_denied:otherDenied,admin_jobs_audit:'PASS',browser_exceptions:errors.length};
await writeFile('docs/verification/real-ai/final-browser-e2e.json',JSON.stringify(evidence,null,2));
console.log(JSON.stringify(evidence,null,2));
}catch(error){console.log('BROWSER_FAILURE',await evaluate('document.body.innerText'));console.log('EXCEPTIONS',JSON.stringify(errors));throw error}finally{
 if(aiStopped)execFileSync('docker',['compose','start','ai-service'],{windowsHide:true,stdio:'pipe'});
 if(ws?.readyState===1)ws.send(JSON.stringify({id:++id,method:'Browser.close'}));await pause(400);ws?.close();chrome.kill()
}
