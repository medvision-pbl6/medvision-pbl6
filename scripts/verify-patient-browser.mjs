import {spawn,execFileSync} from 'node:child_process';
import {mkdtemp,readFile,writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';import {join} from 'node:path';
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn,name){const end=Date.now()+30000;while(Date.now()<end){try{const v=await fn();if(v)return v}catch{}await pause(300)}throw Error(name+' timed out')}
const env=await readFile('.env','utf8');if(!/^APP_ENV=development\s*$/m.test(env)||!/^INTEGRATION_MODE=mock\s*$/m.test(env))throw Error('Browser verification requires development mock environment');const password=env.match(/^DEV_SEED_PASSWORD=(.*)$/m)[1].trim().replace(/^["']|["']$/g,'');
const profile=await mkdtemp(join(tmpdir(),'medvision-viewer-'));
const chrome=spawn(process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-first-run','--no-default-browser-check','--remote-debugging-port=9242','--user-data-dir='+profile,'about:blank'],{windowsHide:true,stdio:'ignore'});
let ws,id=0;const calls=new Map(),errors=[];
try{
const pages=await until(async()=>await (await fetch('http://127.0.0.1:9242/json')).json(),'Chrome');
ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const p=calls.get(m.id);if(p){calls.delete(m.id);m.error?p.reject(m.error):p.resolve(m.result)}}if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails)};
const send=(method,params={})=>new Promise((resolve,reject)=>{const n=++id;calls.set(n,{resolve,reject});setTimeout(()=>{if(calls.delete(n))reject(Error(method+' timeout'))},15000).unref();ws.send(JSON.stringify({id:n,method,params}))});
const evaluate=async expression=>{const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);return r.result.value};
await send('Emulation.setDeviceMetricsOverride',{width:1280,height:1100,deviceScaleFactor:1,mobile:false});await send('Page.enable');await send('Runtime.enable');await send('Page.navigate',{url:'http://localhost:5173/login'});await pause(400);await evaluate('localStorage.setItem("medvision.language","en");location.reload()');await pause(500);
await until(()=>evaluate('Boolean(document.querySelector("input[autocomplete=username]"))'),'login form');
await evaluate('(()=>{const set=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").set;const fields=[[document.querySelector("input[autocomplete=username]"),"staff@example.com"],[document.querySelector("input[type=password]"),'+JSON.stringify(password)+']];for(const[e,v]of fields){set.call(e,v);e.dispatchEvent(new Event("input",{bubbles:true}))}})()');
await evaluate('document.querySelector("button[type=submit]").click()');
await until(()=>evaluate('location.pathname==="/staff/dashboard"'),'UI login');
console.log('UI_LOGIN PASS');

const clickText=async text=>{await until(()=>evaluate('Array.from(document.querySelectorAll("button")).some(b=>b.textContent.trim().toLowerCase()==='+JSON.stringify(text.toLowerCase())+'&&!b.disabled)'),'button '+text);await evaluate('Array.from(document.querySelectorAll("button")).find(b=>b.textContent.trim().toLowerCase()==='+JSON.stringify(text.toLowerCase())+'&&!b.disabled).click()')};
const fill=async(label,value)=>{await evaluate('(()=>{const label=Array.from(document.querySelectorAll("label")).find(l=>l.textContent.startsWith('+JSON.stringify(label)+'));const e=document.getElementById(label.htmlFor);const proto=e.tagName==="TEXTAREA"?HTMLTextAreaElement.prototype:HTMLInputElement.prototype;Object.getOwnPropertyDescriptor(proto,"value").set.call(e,'+JSON.stringify(value)+');e.dispatchEvent(new Event("input",{bubbles:true}))})()');await pause(100)};
const body=()=>evaluate('document.body.innerText');
const waitText=text=>until(async()=>(await body()).includes(text),text);
const navigate=async path=>{await send('Page.navigate',{url:'http://localhost:5173'+path});await pause(900)};
const loginUI=async role=>{await navigate('/login');await until(()=>evaluate('Boolean(document.querySelector("input[autocomplete=username]"))'),'login form');await evaluate('(()=>{const set=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").set;const fields=[[document.querySelector("input[autocomplete=username]"),'+JSON.stringify(role+'@example.com')+'],[document.querySelector("input[type=password]"),'+JSON.stringify(password)+']];for(const[e,v]of fields){set.call(e,v);e.dispatchEvent(new Event("input",{bubbles:true}))}})()');await evaluate('document.querySelector("button[type=submit]").click()');await until(()=>evaluate('!location.pathname.includes("/login")'),'sign in '+role)};

await clickText('Sign out');await loginUI('patient1');await navigate('/patient/dashboard');await waitText('My dashboard');
await navigate('/patient/reports');await waitText('Read the signed reports');
const link=await until(()=>evaluate('Array.from(document.querySelectorAll("a")).find(a=>a.getAttribute("href")?.startsWith("/patient/reports/"))?.getAttribute("href")'),'released report row');
await fill('Study code or examination','no-such-report-'+Date.now());await until(async()=>{const b=await body();return b.includes('No released reports match')||b.includes('No data')},'empty reports');
await fill('Study code or examination','');await clickText('Refresh reports');
await navigate(link);await waitText('Report detail');await waitText('Doctor: Demo Doctor 1');
const content=await evaluate('(async()=>{const {api}=await import("/src/services/api/client.ts");return api("/reports/released/'+link.split('/').at(-1)+'")})()');
await waitText(content.content);await navigate(link);await waitText(content.content);
await navigate('/patient/studies/'+content.study_id);await waitText('Open report detail');
if((await body()).includes('AI results')||(await body()).includes('Clinical information'))throw Error('Internal panel exposed');
await navigate('/patient/studies');await clickText('Refresh studies');
await navigate('/patient/dashboard');await waitText('Released reports');
const shot=await send('Page.captureScreenshot',{format:'png'});await writeFile(join(tmpdir(),'medvision-patient-dashboard.png'),Buffer.from(shot.data,'base64'));
await clickText('Sign out');await loginUI('patient2');
await navigate(link);await waitText('Released report not found');
await navigate('/patient/studies/'+content.study_id);await waitText('Study not found');
await navigate('/patient/reports');await until(async()=>{const b=await body();return b.includes('No released reports match')||b.includes('No data')},'empty patient2 reports');
if(errors.length)throw Error('Browser exceptions: '+JSON.stringify(errors));
console.log('PATIENT_DASHBOARD_STUDIES_RELEASED_LIST_DETAIL_FILTER_RELOAD_ISOLATION PASS');
console.log('FUNCTIONAL_M5 PASS');
}finally{if(ws?.readyState===1)ws.send(JSON.stringify({id:++id,method:'Browser.close'}));await pause(400);ws?.close();chrome.kill()}
