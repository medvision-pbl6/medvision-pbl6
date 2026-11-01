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

await clickText('Sign out');await loginUI('admin');await waitText('Administration');
await navigate('/admin/users');await clickText('Create user');const stamp=Date.now(),email='synthetic-ui-'+stamp+'@example.com';
await fill('Display name','Synthetic UI account '+stamp);await fill('Email',email);await fill('Initial password',password);
await evaluate('Array.from(document.querySelectorAll("label")).find(l=>l.textContent==="Staff"||l.textContent==="STAFF").click()');
await clickText('Save user');await waitText('User saved successfully.');await fill('Search users',email);await waitText(email);
await clickText('Edit');await fill('Display name','Synthetic edited account '+stamp);await evaluate('Array.from(document.querySelectorAll("label")).find(l=>l.textContent==="Active").click()');await clickText('Save user');await waitText('User saved successfully.');
await navigate('/admin/users');await fill('Search users',email);await waitText('Synthetic edited account '+stamp);await waitText('Inactive');await until(async()=>{const b=await body();return b.includes('Patient, Staff')||b.includes('PATIENT, STAFF')},'Patient, Staff');
const saved=await evaluate('(async()=>{const {api}=await import("/src/services/api/client.ts");return api("/admin/users?q='+email+'")})()');if(saved.items.length!==1||saved.items[0].is_active||saved.items[0].roles.length!==2)throw Error('Admin user mutation not persisted');
await fill('Search users','absent-'+stamp);await until(async()=>{const b=await body();return b.includes('No records match')||b.includes('No data')},'empty users');
await navigate('/admin/roles');await fill('Search roles','DOCTOR');await waitText('reviews.write');await fill('Search roles','');await waitText('ADMIN');
await navigate('/admin/permissions');await fill('Search permissions','reports.read-own');await waitText('PATIENT');await fill('Search permissions','');await waitText('reports.read-own');
await navigate('/admin/ai-jobs');const studyCode=await until(()=>evaluate('document.querySelector("tbody button")?.textContent'),'job row');await clickText(studyCode);await waitText('Attempt 1');await clickText('Close job details');
await fill('Study code','absent-'+stamp);await until(async()=>{const b=await body();return b.includes('No records match')||b.includes('No data')},'empty jobs');await fill('Study code',studyCode);await waitText(studyCode);await clickText('Refresh jobs');await navigate('/admin/ai-jobs');await waitText(studyCode);
await navigate('/admin/audit');await fill('Filter action','admin.user');await until(async()=>{const b=await body();return b.includes('admin.user.update')||b.includes('Update user')},'audit row');await navigate('/admin/audit');await fill('Filter action','absent-'+stamp);await until(async()=>{const b=await body();return b.includes('No records match')||b.includes('No data')},'empty audit');
await navigate('/admin/dashboard');await waitText('Administration');
const shot=await send('Page.captureScreenshot',{format:'png'});await writeFile(join(tmpdir(),'medvision-admin-dashboard.png'),Buffer.from(shot.data,'base64'));
if(errors.length)throw Error('Browser exceptions: '+JSON.stringify(errors));
console.log('ADMIN_USERS_CREATE_EDIT_MULTIPLE_ROLES_RELOAD_ACCESS_GRANTS_JOBS_ATTEMPTS_AUDIT PASS');
console.log('FUNCTIONAL_M6 PASS');
}finally{if(ws?.readyState===1)ws.send(JSON.stringify({id:++id,method:'Browser.close'}));await pause(400);ws?.close();chrome.kill()}
