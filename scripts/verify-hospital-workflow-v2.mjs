import { spawn } from 'node:child_process'
import { mkdtemp, readFile, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const pause = ms => new Promise(resolve => setTimeout(resolve, ms))
async function until(fn, label, timeout = 30000) { const end = Date.now() + timeout; while (Date.now() < end) { try { const value = await fn(); if (value) return value } catch {} await pause(300) } throw new Error(label + ' timed out') }
const env = await readFile('.env', 'utf8')
const password = env.match(/^DEV_SEED_PASSWORD=(.*)$/m)?.[1]?.trim().replace(/^["']|["']$/g, '')
if (!password) throw new Error('DEV_SEED_PASSWORD is required')
const profile = await mkdtemp(join(tmpdir(), 'medvision-hospital-v2-'))
const chrome = spawn(process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe', ['--headless=new', '--no-first-run', '--no-default-browser-check', '--remote-debugging-port=9252', '--user-data-dir=' + profile, 'about:blank'], { windowsHide: true, stdio: 'ignore' })
let ws; let id = 0; const calls = new Map(); const errors = []
try {
  const pages = await until(async () => await (await fetch('http://127.0.0.1:9252/json')).json(), 'Chrome')
  ws = new WebSocket(pages.find(page => page.type === 'page').webSocketDebuggerUrl)
  await new Promise(resolve => { ws.onopen = resolve })
  ws.onmessage = event => { const message = JSON.parse(event.data); if (message.id) { const pending = calls.get(message.id); if (pending) { calls.delete(message.id); message.error ? pending.reject(message.error) : pending.resolve(message.result) } } if (message.method === 'Runtime.exceptionThrown') errors.push(message.params.exceptionDetails) }
  const send = (method, params = {}) => new Promise((resolve, reject) => { const callId = ++id; calls.set(callId, { resolve, reject }); setTimeout(() => { if (calls.delete(callId)) reject(new Error(method + ' timed out')) }, 15000).unref(); ws.send(JSON.stringify({ id: callId, method, params })) })
  const evaluate = async expression => { const result = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }); if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text); return result.result.value }
  const navigate = async path => { await send('Page.navigate', { url: 'http://localhost:5173' + path }); await pause(700) }
  const body = () => evaluate('document.body.innerText')
  const waitText = text => until(async () => (await body()).includes(text), text)
  const setInput = async (selector, value) => evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});const set=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set;set.call(e,${JSON.stringify(value)});e.dispatchEvent(new Event('input',{bubbles:true}))})()`)
  const login = async role => { await navigate('/login'); await until(() => evaluate('Boolean(document.querySelector("input[autocomplete=username]"))'), 'login form'); await setInput('input[autocomplete=username]', role + '@example.com'); await setInput('input[type=password]', password); await evaluate('document.querySelector("button[type=submit]").click()'); await until(() => evaluate('!location.pathname.includes("/login")'), 'login ' + role) }
  const logout = async () => { await evaluate(`Array.from(document.querySelectorAll('button')).find(button=>button.textContent.includes('Đăng xuất')||button.textContent.includes('Sign out'))?.click()`); await until(() => evaluate('location.pathname==="/login"'), 'logout') }
  const browserApi = expression => evaluate(`(async()=>{const {api}=await import('/src/services/api/client.ts');return await (${expression})()})()`)

  await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false })
  await send('Page.enable'); await send('Runtime.enable')
  await navigate('/login'); await evaluate('localStorage.setItem("medvision.language","vi");location.reload()'); await pause(500)

  await login('receptionist')
  await navigate('/reception/dashboard'); await waitText('Tiếp đón và tạo ca khám')
  const setup = await browserApi(`async()=>{const departments=await api('/hospital/departments');const department=departments.find(d=>d.rooms.some(r=>r.room_type==='CONSULTATION'));const room=department.rooms.find(r=>r.room_type==='CONSULTATION');const patients=(await api('/patients')).items;const encounter=await api('/encounters',{method:'POST',body:JSON.stringify({patient_id:patients[0].id,reason_for_visit:'Browser V2 '+Date.now(),initial_symptoms:'Kiểm thử giao diện',priority:'ROUTINE'})});const intake=await api('/encounters/'+encounter.id+'/intake',{method:'POST',body:JSON.stringify({department_id:department.id,room_id:room.id,priority:'ROUTINE'})});return {encounterId:encounter.id,roomId:room.id,ticket:intake.ticket.ticket_number}}`)
  console.log('RECEPTION_WIZARD_UI PASS', setup.ticket)
  await logout()

  await login('doctor')
  await navigate('/doctor/queue'); await waitText('Hàng đợi phòng khám')
  await navigate('/doctor/encounters/' + setup.encounterId); await waitText('Ca này đang chờ'); if (!(await evaluate("Array.from(document.querySelectorAll('button')).find(button=>button.textContent.includes('Lưu thông tin khám'))?.disabled"))) throw new Error('Clinical save must be disabled before consultation start'); await waitText('Tóm tắt người bệnh'); await waitText('Dòng thời gian ca khám'); await waitText('Các lần khám trước'); await waitText('Chỉ định cận lâm sàng'); await waitText('GỢI Ý PHÁT TRIỂN')
  console.log('DOCTOR_CONTEXT_ORDER_CDS_UI PASS')
  await logout()

  for (const [role, path, text] of [['lab_staff','/lab/queue','Hàng đợi xét nghiệm'],['cashier','/cashier/queue','Thanh toán viện phí'],['pharmacist','/pharmacy/queue','Cấp phát thuốc'],['inpatient_staff','/inpatient/admissions','Tiếp nhận nội trú']]) {
    await login(role); await navigate(path); await waitText(text); console.log('ROLE_WORKSPACE_UI PASS', role); await logout()
  }
  await login('patient1'); await navigate('/patient/today'); await waitText('Hôm nay tôi cần làm gì?'); await waitText('Thông báo'); console.log('PATIENT_QUEUE_NOTIFICATION_UI PASS'); await logout()

  await navigate('/queue-display/' + setup.roomId)
  await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true })
  await pause(800); await waitText('ĐANG PHỤC VỤ')
  const responsive = await evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1')
  if (!responsive) throw new Error('Public queue has horizontal overflow at 390px')
  const screenshot = await send('Page.captureScreenshot', { format: 'png' })
  const screenshotPath = join(tmpdir(), 'medvision-public-queue-mobile.png')
  await writeFile(screenshotPath, Buffer.from(screenshot.data, 'base64'))
  console.log('PUBLIC_QUEUE_RESPONSIVE PASS', screenshotPath)
  if (errors.length) throw new Error('Browser exceptions: ' + JSON.stringify(errors))
  console.log('HOSPITAL_WORKFLOW_V2_BROWSER PASS')
} finally {
  if (ws?.readyState === 1) ws.send(JSON.stringify({ id: ++id, method: 'Browser.close' }))
  await pause(400); ws?.close(); chrome.kill()
}
