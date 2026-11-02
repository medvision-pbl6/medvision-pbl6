import { spawn, execFileSync } from 'node:child_process';
import { mkdtemp, readFile, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os'; import { join } from 'node:path';
const pause = ms => new Promise(r => setTimeout(r, ms));
async function until(fn, name) { const end = Date.now() + 30000; while (Date.now() < end) { try { const v = await fn(); if (v) return v } catch { } await pause(300) } throw Error(name + ' timed out') }
const env = await readFile('.env', 'utf8'); if (!/^APP_ENV=development\s*$/m.test(env) || !/^INTEGRATION_MODE=mock\s*$/m.test(env)) throw Error('Browser verification requires development mock environment'); const password = env.match(/^DEV_SEED_PASSWORD=(.*)$/m)[1].trim().replace(/^["']|["']$/g, '');
const raw = execFileSync('docker', ['compose', 'exec', '-T', 'backend', 'python', '-c', 'import base64; from tests.test_imaging import synthetic_dicom; print(base64.b64encode(synthetic_dicom()).decode())'], { encoding: 'utf8', windowsHide: true }).trim();
const profile = await mkdtemp(join(tmpdir(), 'medvision-viewer-'));
const chrome = spawn(process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe', ['--headless=new', '--no-first-run', '--no-default-browser-check', '--remote-debugging-port=9242', '--user-data-dir=' + profile, 'about:blank'], { windowsHide: true, stdio: 'ignore' });
let ws, id = 0; const calls = new Map(), errors = [];
try {
    const pages = await until(async () => await (await fetch('http://127.0.0.1:9242/json')).json(), 'Chrome');
    ws = new WebSocket(pages.find(p => p.type === 'page').webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
    ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { const p = calls.get(m.id); if (p) { calls.delete(m.id); m.error ? p.reject(m.error) : p.resolve(m.result) } } if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails) };
    const send = (method, params = {}) => new Promise((resolve, reject) => { const n = ++id; calls.set(n, { resolve, reject }); setTimeout(() => { if (calls.delete(n)) reject(Error(method + ' timeout')) }, 15000).unref(); ws.send(JSON.stringify({ id: n, method, params })) });
    const evaluate = async expression => { const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value };
    await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 1100, deviceScaleFactor: 1, mobile: false }); await send('Page.enable'); await send('Runtime.enable'); await send('Page.navigate', { url: 'http://localhost:5173/login' }); await pause(400); await evaluate('localStorage.setItem("medvision.language","en");location.reload()'); await pause(500);
    await until(() => evaluate('Boolean(document.querySelector("input[autocomplete=username]"))'), 'login form');
    await evaluate('(()=>{const set=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").set;const fields=[[document.querySelector("input[autocomplete=username]"),"staff@example.com"],[document.querySelector("input[type=password]"),' + JSON.stringify(password) + ']];for(const[e,v]of fields){set.call(e,v);e.dispatchEvent(new Event("input",{bubbles:true}))}})()');
    await evaluate('document.querySelector("button[type=submit]").click()');
    await until(() => evaluate('location.pathname==="/staff/dashboard"'), 'UI login');
    console.log('UI_LOGIN PASS');
    const study = await evaluate('(async()=>{const {api}=await import("/src/services/api/client.ts");const patients=await api("/patients?q=DEMO-P001");const study=await api("/studies",{method:"POST",body:JSON.stringify({patient_id:patients.items.find(p=>p.code==="DEMO-P001").id,description:"Synthetic browser verification"})});await api("/studies/"+study.id+"/clinical",{method:"PUT",body:JSON.stringify({chief_complaint:"Synthetic browser symptom"})});const bytes=Uint8Array.from(atob(' + JSON.stringify(raw) + '),c=>c.charCodeAt(0));await api("/studies/"+study.id+"/dicom",{method:"POST",headers:{"Content-Type":"application/dicom"},body:new Blob([bytes])});return study.id})()');
    console.log('SYNTHETIC_STUDY', study);
    await send('Page.navigate', { url: 'http://localhost:5173/staff/studies/' + study + '/viewer' });
    await pause(12000);
    console.log('VIEWER_DOM', await evaluate('document.body.innerText'));
    console.log('BROWSER_ERRORS', JSON.stringify(errors));
    const screenshot = await send('Page.captureScreenshot', { format: 'png' }); await writeFile(join(tmpdir(), 'medvision-viewer.png'), Buffer.from(screenshot.data, 'base64'));
    console.log('SCREENSHOT', join(tmpdir(), 'medvision-viewer.png'));

    const clickText = async text => { await until(() => evaluate('Array.from(document.querySelectorAll("button")).some(b=>b.textContent.trim().toLowerCase()===' + JSON.stringify(text.toLowerCase()) + '&&!b.disabled)'), 'button ' + text); await evaluate('Array.from(document.querySelectorAll("button")).find(b=>b.textContent.trim().toLowerCase()===' + JSON.stringify(text.toLowerCase()) + '&&!b.disabled).click()') };
    const fill = async (label, value) => { await evaluate('(()=>{const label=Array.from(document.querySelectorAll("label")).find(l=>l.textContent.startsWith(' + JSON.stringify(label) + '));const e=document.getElementById(label.htmlFor);const proto=e.tagName==="TEXTAREA"?HTMLTextAreaElement.prototype:HTMLInputElement.prototype;Object.getOwnPropertyDescriptor(proto,"value").set.call(e,' + JSON.stringify(value) + ');e.dispatchEvent(new Event("input",{bubbles:true}))})()'); await pause(100) };
    const body = () => evaluate('document.body.innerText');
    const waitText = text => until(async () => (await body()).includes(text), text);
    const originalShot = (await send('Page.captureScreenshot', { format: 'png' })).data;
    await clickText('Zoom in'); await clickText('Right'); await clickText('Reset'); await clickText('Invert'); await pause(500);
    const invertedShot = (await send('Page.captureScreenshot', { format: 'png' })).data;
    if (originalShot === invertedShot) throw Error('Viewer controls did not change rendered output');
    await clickText('Invert');
    console.log('VIEWER_CONTROLS PASS');
    const navigate = async path => { await send('Page.navigate', { url: 'http://localhost:5173' + path }); await pause(1000) };
    const loginUI = async role => { await navigate('/login'); await until(() => evaluate('Boolean(document.querySelector("input[autocomplete=username]"))'), 'login form'); await evaluate('(()=>{const set=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").set;const fields=[[document.querySelector("input[autocomplete=username]"),' + JSON.stringify(role + '@example.com') + '],[document.querySelector("input[type=password]"),' + JSON.stringify(password) + ']];for(const[e,v]of fields){set.call(e,v);e.dispatchEvent(new Event("input",{bubbles:true}))}})()'); await clickText('Sign in'); await until(() => evaluate('!location.pathname.includes("/login")'), 'sign in ' + role) };
    await navigate('/staff/studies/' + study);
    await clickText('Finish ingestion');
    await clickText('Request AI analysis');
    await waitText('DEVELOPMENT MOCK');
    console.log('REAL_CELERY_AI PASS');
    await clickText('Request Hermes assessment');
    await waitText('Ready for review');
    console.log('REAL_CELERY_HERMES PASS');
    await clickText('Sign out'); await loginUI('doctor');

    const studyCode = await evaluate('(async()=>{const {api}=await import("/src/services/api/client.ts");return (await api("/studies/' + study + '")).code})()');
    await navigate('/doctor/worklist'); await fill('Patient or study code', studyCode); await fill('From date', new Date().toISOString().slice(0, 10)); await fill('To date', new Date().toISOString().slice(0, 10)); await clickText('Refresh studies'); await waitText(studyCode);
    console.log('DOCTOR_WORKLIST_FILTER_REFRESH PASS');

    await navigate('/doctor/studies/' + study);
    await clickText('Claim and start review');
    await navigate('/doctor/studies/' + study + '/viewer');
    await until(() => evaluate('Array.from(document.querySelectorAll("label")).some(l=>l.textContent.includes("Enter a note, then click the image")||l.textContent.includes("Note, then click image"))'), 'annotation input');
    await fill('Enter a note, then click the image', 'Synthetic doctor image note');
    await evaluate('(()=>{const label=Array.from(document.querySelectorAll("label")).find(l=>l.textContent.includes("AI / Grad-CAM")||l.textContent.includes("AI overlay"));label.click();const svg=document.querySelector("svg[aria-label]");const r=svg.getBoundingClientRect();svg.dispatchEvent(new MouseEvent("click",{bubbles:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2}))})()');
    await until(() => evaluate('document.querySelector("svg[aria-label]")?.textContent.toLowerCase().includes("doctor: synthetic doctor image note")'), 'doctor annotation overlay');
    await until(() => evaluate('document.querySelector("svg[aria-label]")?.textContent.toLowerCase().includes("mock ai: synthetic demonstration finding")'), 'AI overlay');
    console.log('AI_OVERLAY_DOCTOR_ANNOTATION_UI PASS');
    await navigate('/doctor/studies/' + study);
    await clickText('Record doctor action');
    await waitText('Doctor: Accept');

    const choose = async (label, value) => { const selector = 'Array.from(document.querySelectorAll("[role=combobox]")).find(e=>(e.getAttribute("aria-labelledby")||"").split(" ").map(id=>document.getElementById(id)?.textContent||"").join(" ").includes(' + JSON.stringify(label) + '))'; await until(() => evaluate('Boolean(' + selector + ')'), "select " + label); await evaluate(selector + '.dispatchEvent(new MouseEvent("mousedown",{bubbles:true,button:0}))'); await evaluate(selector + '.click()'); await until(() => evaluate('Array.from(document.querySelectorAll("[role=option]")).some(o=>o.textContent.toLowerCase()===' + JSON.stringify(value.toLowerCase()) + ')'), 'option ' + value); await evaluate('Array.from(document.querySelectorAll("[role=option]")).find(o=>o.textContent.toLowerCase()===' + JSON.stringify(value.toLowerCase()) + ').click()') };
    await choose('Doctor action', 'Edit'); await fill('Doctor correction', 'Synthetic corrected finding'); await fill('Reason (required)', 'Synthetic edit rationale'); await clickText('Record doctor action'); await waitText('Doctor: Edit');
    await choose('Doctor action', 'Reject'); await fill('Reason (required)', 'Synthetic rejection rationale'); await clickText('Record doctor action'); await waitText('Doctor: Reject');
    await choose('Doctor action', 'Accept'); await clickText('Record doctor action'); await waitText('Doctor: Accept');

    await fill('Doctor finding', 'Synthetic independent doctor finding');
    await fill('Context / reason', 'Browser verification only');
    await clickText('Add doctor finding');
    await waitText('DOCTOR · Add');
    await clickText('Complete review');

    await navigate('/doctor/studies/' + study); await waitText('Synthetic independent doctor finding');
    const savedReview = await evaluate('(async()=>{const {api}=await import("/src/services/api/client.ts");return {review:await api("/studies/' + study + '/review"),ai:await api("/studies/' + study + '/ai")}})()');
    for (const action of ['ACCEPT', 'EDIT', 'REJECT', 'ADD']) if (!savedReview.review.items.some(row => row.action === action)) throw Error('Missing persisted review action ' + action);
    if (savedReview.ai.results[0].findings[0].label !== 'Synthetic demonstration finding') throw Error('Doctor changed original AI');
    console.log('DOCTOR_ALL_ACTIONS_RELOAD_IMMUTABLE_AI PASS');
    await writeFile(join(tmpdir(), 'medvision-doctor-study.json'), JSON.stringify({ study }));

    await until(() => evaluate('Array.from(document.querySelectorAll("label")).some(l=>l.textContent.includes("Doctor-authored report"))'), 'report editor');
    await fill('Doctor-authored report', 'Synthetic browser E2E final report. Not for clinical use.');
    await clickText('Save report draft');
    await clickText('Sign saved report');
    await clickText('Confirm sign');
    await clickText('Release to patient');
    await clickText('Confirm release');
    await waitText('Released');
    console.log('DOCTOR_REVIEW_SIGN_RELEASE_UI PASS');
    await clickText('Sign out'); await loginUI('patient1');
    await navigate('/patient/studies/' + study);
    await waitText('Synthetic browser E2E final report. Not for clinical use.');
    if ((await body()).includes('Synthetic demonstration finding')) throw Error('Internal AI exposed to patient');
    console.log('PATIENT_RELEASED_REPORT_UI PASS');
    await clickText('Sign out'); await loginUI('patient2');
    await navigate('/patient/studies/' + study); await waitText('Study not found');
    console.log('PATIENT_ISOLATION_UI PASS');
    await clickText('Sign out'); await loginUI('admin');
    await navigate('/admin/audit'); await until(async () => { const b = await body(); return b.includes('report.read') || b.includes('Read report') }, 'report.read');
    await navigate('/admin/users'); await waitText('staff@example.com');
    console.log('ADMIN_AUDIT_USERS_UI PASS');
    if (errors.length) throw Error('Browser exceptions: ' + JSON.stringify(errors));
    console.log('MVP_BROWSER_E2E PASS');

} catch (error) { console.log("FAILURE_DOM", await (async () => { const n = ++id; const p = new Promise((resolve, reject) => calls.set(n, { resolve, reject })); ws.send(JSON.stringify({ id: n, method: "Runtime.evaluate", params: { expression: "document.body.innerText", returnByValue: true } })); return (await p).result.value })()); throw error } finally { if (ws?.readyState === 1) ws.send(JSON.stringify({ id: ++id, method: 'Browser.close' })); await pause(400); ws?.close(); chrome.kill() }

