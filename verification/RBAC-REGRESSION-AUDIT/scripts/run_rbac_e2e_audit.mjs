/**
 * Sanitized Headless Chrome DevTools Protocol (CDP) E2E Audit Runner
 * Covers all 10 RBAC Roles (sidebar + allowed pages + forbidden direct URL guards)
 * and Hospital Workflows A (Outpatient 14-step), B (Imaging/DICOM/Mock AI+Hermes/DoctorReview/Release/Anti-IDOR),
 * C (Emergency Priority + Inpatient Bed Lifecycle), D (First-Login Password Change + Live Session Revocation + Audit),
 * and E (F5 Reload Session Persistence + Zero Runtime/500 Error Verification).
 *
 * Requires DEV_SEED_PASSWORD from environment; contains no production secrets or real patient PII.
 */
import { spawn } from 'node:child_process'
import net from 'node:net'
import { mkdir, mkdtemp, readFile, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = dirname(fileURLToPath(import.meta.url))
const PASSWORD = process.env.DEV_SEED_PASSWORD
if (!PASSWORD) {
  throw new Error('DEV_SEED_PASSWORD environment variable is required')
}
const WSL_BACKEND_HOST = process.env.WSL_BACKEND_HOST || '127.0.0.1'
const WSL_BACKEND_PORT = Number(process.env.WSL_BACKEND_PORT || 8000)
const FRONTEND_URL = process.env.FRONTEND_URL || 'http://localhost:5173'
const DICOM_B64 = process.env.DICOM_FILE_PATH
  ? (await readFile(process.env.DICOM_FILE_PATH)).toString('base64')
  : (process.env.SYNTHETIC_DICOM_B64 || '')
const OUT_DIR = process.env.OUT_DIR || resolve(__dirname, '..')
const SHOT_DIR = join(OUT_DIR, 'screenshots')

const pause = ms => new Promise(r => setTimeout(r, ms))
async function until(fn, name, timeoutMs = 35000) {
  const end = Date.now() + timeoutMs
  let lastErr = null
  while (Date.now() < end) {
    try {
      const v = await fn()
      if (v) return v
    } catch (e) {
      lastErr = e
    }
    await pause(250)
  }
  throw new Error(`Timeout waiting for ${name}${lastErr ? ': ' + lastErr.message : ''}`)
}

async function ensureLocalhost8000Bridge() {
  const probe = await fetch('http://localhost:8000/api/v1/health').then(r => r.ok).catch(() => false)
  if (probe) {
    console.log('[BRIDGE] http://localhost:8000 already directly reachable.')
    return null
  }
  const server = net.createServer(clientSocket => {
    const upstream = net.connect(WSL_BACKEND_PORT, WSL_BACKEND_HOST)
    clientSocket.pipe(upstream)
    upstream.pipe(clientSocket)
    clientSocket.on('error', () => upstream.destroy())
    upstream.on('error', () => clientSocket.destroy())
  })
  await new Promise((resolvePort, rejectPort) => {
    server.once('error', rejectPort)
    server.listen(8000, '127.0.0.1', resolvePort)
  })
  console.log(`[BRIDGE] Forwarding 127.0.0.1:8000 -> ${WSL_BACKEND_HOST}:${WSL_BACKEND_PORT}`)
  return server
}

await mkdir(SHOT_DIR, { recursive: true })
const bridge = await ensureLocalhost8000Bridge()
const profile = await mkdtemp(join(tmpdir(), 'medvision-rbac-uat-'))
const CDP_PORT = Number(process.env.CDP_PORT || 9288)
const chrome = spawn(
  process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe',
  [
    '--headless=new',
    '--no-first-run',
    '--no-default-browser-check',
    `--remote-debugging-port=${CDP_PORT}`,
    '--user-data-dir=' + profile,
    'about:blank',
  ],
  { windowsHide: true, stdio: 'ignore' }
)

let ws
let msgId = 0
const calls = new Map()
const runtimeExceptions = []
const server500Errors = []
const results = {
  roles: {},
  flows: {},
  screenshots: [],
  runtimeExceptions,
  server500Errors,
}

try {
  const pageTarget = await until(async () => {
    const pages = await (await fetch(`http://127.0.0.1:${CDP_PORT}/json/list`)).json()
    return pages.find(p => p.type === 'page' && p.webSocketDebuggerUrl)
  }, 'Chrome DevTools page target')
  ws = new WebSocket(pageTarget.webSocketDebuggerUrl)
  await new Promise(r => (ws.onopen = r))
  ws.onmessage = e => {
    const m = JSON.parse(e.data)
    if (m.id) {
      const pending = calls.get(m.id)
      if (pending) {
        calls.delete(m.id)
        m.error ? pending.reject(new Error(m.error.message || JSON.stringify(m.error))) : pending.resolve(m.result)
      }
    }
    if (m.method === 'Runtime.exceptionThrown') {
      runtimeExceptions.push(m.params.exceptionDetails?.text || 'RuntimeException')
    }
    if (m.method === 'Network.responseReceived') {
      const { status, url } = m.params.response || {}
      if (status >= 500) {
        server500Errors.push({ status, url })
      }
    }
  }

  const send = (method, params = {}) =>
    new Promise((resolveMsg, rejectMsg) => {
      const n = ++msgId
      calls.set(n, { resolve: resolveMsg, reject: rejectMsg })
      setTimeout(() => {
        if (calls.delete(n)) rejectMsg(new Error(`${method} timeout`))
      }, 25000).unref()
      ws.send(JSON.stringify({ id: n, method, params }))
    })

  const evaluate = async expression => {
    const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
    if (r.exceptionDetails) {
      throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text)
    }
    return r.result.value
  }

  const nav = async path => {
    await send('Page.navigate', { url: FRONTEND_URL + path })
    await pause(450)
    await until(() => evaluate('document.readyState === "complete"'), `readyState ${path}`)
    await pause(250)
  }

  const capture = async name => {
    await until(() => evaluate('document.readyState === "complete"'), `capture ready ${name}`)
    const snap = await send('Page.captureScreenshot', { format: 'png' })
    await writeFile(join(SHOT_DIR, name), Buffer.from(snap.data, 'base64'))
    results.screenshots.push(name)
  }

  const setViewport = async (width, height) => {
    await send('Emulation.setDeviceMetricsOverride', {
      width,
      height,
      deviceScaleFactor: 1,
      mobile: width < 768,
    })
    await pause(250)
  }

  const setInput = (selector, value) =>
    evaluate(`(()=>{
      const el = document.querySelector(${JSON.stringify(selector)});
      if (!el) throw new Error('Missing selector: ' + ${JSON.stringify(selector)});
      const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
      Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, ${JSON.stringify(value)});
      el.dispatchEvent(new Event('input', { bubbles: true }));
    })()`)

  const login = async (emailPrefix, pw = PASSWORD) => {
    const email = (emailPrefix.includes('@') || emailPrefix.includes('.')) ? emailPrefix : `${emailPrefix}@example.com`
    await nav('/login')
    await until(() => evaluate('Boolean(document.querySelector("input[autocomplete=username], input[type=email]"))'), 'login form')
    await evaluate(`(()=>{
      const el = document.querySelector("input[autocomplete=username]") || document.querySelector("input[type=email]");
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(el, ${JSON.stringify(email)});
      el.dispatchEvent(new Event('input', { bubbles: true }));
    })()`)
    await setInput('input[type=password]', pw)
    await evaluate('document.querySelector("button[type=submit]").click()')
    await until(() => evaluate('!location.pathname.includes("/login")'), `login ${email}`)
    await pause(400)
  }

  const logout = async () => {
    await evaluate(`(async()=>{
      const btn = Array.from(document.querySelectorAll('button')).find(b =>
        b.textContent.includes('Đăng xuất') || b.textContent.includes('Sign out')
      );
      if (btn) {
        btn.click();
      } else {
        const { signOut } = await import('/src/services/api/client.ts');
        await signOut();
        location.href = '/login';
      }
    })()`)
    await until(() => evaluate('location.pathname === "/login"'), 'logout')
  }

  const apiCall = code =>
    evaluate(`(async()=>{
      const { api } = await import('/src/services/api/client.ts');
      return await (${code})(api);
    })()`)

  const getSidebarPaths = () =>
    evaluate(`Array.from(document.querySelectorAll('nav a[href]')).map(a => new URL(a.href).pathname)`)

  const hasNoAccessAlert = () =>
    evaluate(`Boolean(
      Array.from(document.querySelectorAll('[role="alert"]')).find(el =>
        /không có quyền|do not have access|not authorized|no access/i.test(el.textContent || '')
      )
    )`)

  await send('Page.enable')
  await send('Runtime.enable')
  await send('Network.enable')
  await setViewport(1440, 920)

  await nav('/')
  await evaluate('localStorage.setItem("medvision.language", "vi")')
  await nav('/')
  await capture('00-public-home-1440.png')
  await setViewport(390, 844)
  await nav('/')
  await capture('00-public-home-mobile-390.png')
  await setViewport(1440, 920)

  // PHASE 1: VERIFY ALL 10 ROLES SIDEBAR, ALLOWED PAGES & FORBIDDEN URL GUARDS
  const roleSpecs = [
    {
      role: 'ADMIN',
      login: 'admin',
      expectedSidebar: ['/admin/dashboard', '/admin/hospital', '/admin/public-content', '/admin/users', '/admin/roles', '/admin/permissions', '/admin/ai-jobs', '/admin/audit'],
      forbiddenUrls: ['/reception/dashboard', '/doctor/queue', '/cashier/queue', '/pharmacy/queue', '/staff/studies', '/patient/today'],
    },
    {
      role: 'STAFF',
      login: 'staff',
      expectedSidebar: ['/staff/dashboard', '/reception/patients', '/reception/queue'],
      forbiddenUrls: ['/reception/dashboard', '/staff/studies', '/staff/patients', '/doctor/queue', '/cashier/queue', '/admin/users'],
    },
    {
      role: 'RECEPTIONIST',
      login: 'receptionist',
      expectedSidebar: ['/reception/dashboard', '/reception/patients', '/reception/queue'],
      forbiddenUrls: ['/doctor/queue', '/cashier/queue', '/pharmacy/queue', '/staff/studies', '/admin/users'],
    },
    {
      role: 'DOCTOR',
      login: 'doctor',
      expectedSidebar: ['/doctor/dashboard', '/doctor/queue', '/doctor/worklist'],
      forbiddenUrls: ['/reception/dashboard', '/cashier/queue', '/pharmacy/queue', '/inpatient/admissions', '/admin/users'],
    },
    {
      role: 'CASHIER',
      login: 'cashier',
      expectedSidebar: ['/cashier/queue'],
      forbiddenUrls: ['/reception/queue', '/reception/patients', '/doctor/queue', '/pharmacy/queue', '/admin/users'],
    },
    {
      role: 'PHARMACIST',
      login: 'pharmacist',
      expectedSidebar: ['/pharmacy/queue'],
      forbiddenUrls: ['/cashier/queue', '/doctor/queue', '/reception/patients', '/inpatient/admissions', '/admin/users'],
    },
    {
      role: 'LAB_STAFF',
      login: 'lab_staff',
      expectedSidebar: ['/lab/queue'],
      forbiddenUrls: ['/imaging/queue', '/staff/studies', '/doctor/queue', '/cashier/queue', '/admin/users'],
    },
    {
      role: 'IMAGING_STAFF',
      login: 'imaging_staff',
      expectedSidebar: ['/imaging/queue', '/staff/studies'],
      forbiddenUrls: ['/lab/queue', '/doctor/queue', '/doctor/worklist', '/cashier/queue', '/admin/users'],
    },
    {
      role: 'INPATIENT_STAFF',
      login: 'inpatient_staff',
      expectedSidebar: ['/inpatient/admissions'],
      forbiddenUrls: ['/doctor/queue', '/cashier/queue', '/pharmacy/queue', '/staff/studies', '/admin/users'],
    },
    {
      role: 'PATIENT',
      login: 'patient1',
      expectedSidebar: ['/patient/today', '/patient/visits', '/patient/dashboard', '/patient/studies', '/patient/reports'],
      forbiddenUrls: ['/doctor/queue', '/reception/patients', '/cashier/queue', '/staff/studies', '/admin/users'],
    },
  ]

  for (const spec of roleSpecs) {
    console.log(`[ROLE-UI] Auditing ${spec.role}...`)
    await login(spec.login)
    await until(async () => (await getSidebarPaths()).length > 0, `${spec.role} sidebar`)
    const actualSidebar = await getSidebarPaths()
    if (JSON.stringify(actualSidebar) !== JSON.stringify(spec.expectedSidebar)) {
      throw new Error(`${spec.role} sidebar mismatch: expected ${JSON.stringify(spec.expectedSidebar)}, got ${JSON.stringify(actualSidebar)}`)
    }
    for (const p of spec.expectedSidebar) {
      await nav(p)
      await pause(350)
      if (await hasNoAccessAlert()) {
        throw new Error(`${spec.role} unexpectedly blocked on allowed route ${p}`)
      }
    }
    await capture(`role-${spec.role.toLowerCase()}-home.png`)

    if (spec.role === 'STAFF') {
      await nav('/reception/queue')
      await pause(400)
      const staffQueueText = await evaluate('document.body.innerText')
      if (staffQueueText.includes('Gọi bệnh nhân tiếp theo')) {
        throw new Error('STAFF read-only queue page still shows write button "Gọi bệnh nhân tiếp theo"!')
      }
      if (!staffQueueText.includes('Hướng dẫn người bệnh')) {
        throw new Error('STAFF read-only queue guidance title missing!')
      }
      await capture('role-staff-readonly-queue.png')
    }

    for (const badUrl of spec.forbiddenUrls) {
      await nav(badUrl)
      await until(() => hasNoAccessAlert(), `${spec.role} guard on ${badUrl}`)
    }
    await capture(`role-${spec.role.toLowerCase()}-blocked-guard.png`)

    results.roles[spec.role] = {
      status: 'PASS',
      sidebarVerified: actualSidebar,
      forbiddenRoutesBlocked: spec.forbiddenUrls,
    }
    await logout()
  }

  // FLOW D (PART 1) + FLOW A: ADMIN CATALOG -> FULL 14-STEP OUTPATIENT E2E
  const suffix = Date.now().toString().slice(-6)
  console.log(`[FLOW-D/A] Setting up E2E hospital catalog & running 14-step Outpatient flow (${suffix})...`)

  await login('admin')
  const catalog = await apiCall(`async (api) => {
    const post = (u, b) => api(u, { method: 'POST', body: JSON.stringify(b) });
    const floor = await post('/admin/floors', { code: 'UAT-' + ${JSON.stringify(suffix)}, name: 'Tầng UAT ' + ${JSON.stringify(suffix)}, sort_order: 88 });
    const clinic = await post('/admin/departments', { code: 'CL-' + ${JSON.stringify(suffix)}, name_vi: 'Khoa Khám UAT', name_en: 'UAT Clinic', kind: 'CLINICAL' });
    const lab = await post('/admin/departments', { code: 'LB-' + ${JSON.stringify(suffix)}, name_vi: 'Khoa XN UAT', name_en: 'UAT Lab', kind: 'DIAGNOSTIC' });
    const ward = await post('/admin/departments', { code: 'WD-' + ${JSON.stringify(suffix)}, name_vi: 'Khoa Nội trú UAT', name_en: 'UAT Ward', kind: 'INPATIENT' });
    const clinicRoom = await post('/admin/rooms', { department_id: clinic.id, floor_id: floor.id, code: 'PK-' + ${JSON.stringify(suffix)}, name: 'Phòng khám UAT', room_type: 'CONSULTATION' });
    const clinicRoom2 = await post('/admin/rooms', { department_id: clinic.id, floor_id: floor.id, code: 'PK2-' + ${JSON.stringify(suffix)}, name: 'Phòng khám UAT 2', room_type: 'CONSULTATION' });
    const labRoom = await post('/admin/rooms', { department_id: lab.id, floor_id: floor.id, code: 'XN-' + ${JSON.stringify(suffix)}, name: 'Phòng XN UAT', room_type: 'LAB' });
    const wardRoom = await post('/admin/rooms', { department_id: ward.id, floor_id: floor.id, code: 'NT-' + ${JSON.stringify(suffix)}, name: 'Buồng bệnh UAT', room_type: 'WARD' });
    const labService = await post('/admin/services', { code: 'SV-' + ${JSON.stringify(suffix)}, name_vi: 'Định lượng CRP UAT', name_en: 'UAT CRP', category: 'LAB', default_department_id: lab.id, default_room_id: labRoom.id, unit: 'mg/L', price: '110000' });
    const bed1 = await post('/admin/beds', { room_id: wardRoom.id, code: 'B1' });
    const bed2 = await post('/admin/beds', { room_id: wardRoom.id, code: 'B2' });
    return { floor, clinic, lab, ward, clinicRoom, clinicRoom2, labRoom, wardRoom, labService, bed1, bed2 };
  }`)
  await logout()

  await login('receptionist')
  const regData = await apiCall(`async (api) => {
    const post = (u, b) => api(u, { method: 'POST', body: JSON.stringify(b) });
    const reg = await post('/reception/patients', {
      full_name: 'Trần Kiểm Thử UAT ' + ${JSON.stringify(suffix)},
      date_of_birth: '1994-08-20',
      sex: 'MALE',
      phone: '0988' + ${JSON.stringify(suffix)},
      citizen_id: '048094' + ${JSON.stringify(suffix)},
      insurance_number: 'DN448' + ${JSON.stringify(suffix)}
    });
    const enc = await post('/encounters', {
      patient_id: reg.patient.id,
      reason_for_visit: 'Sốt và ho kéo dài 4 ngày',
      initial_symptoms: 'Ho đờm, sốt nhẹ chiều',
      priority: 'ROUTINE'
    });
    const intake = await post('/encounters/' + enc.id + '/intake', {
      department_id: ${JSON.stringify(catalog.clinic.id)},
      room_id: ${JSON.stringify(catalog.clinicRoom.id)},
      priority: 'ROUTINE'
    });
    return { reg, enc, ticket: intake.ticket };
  }`)
  await nav('/reception/patients')
  await pause(400)
  await capture('flowA-01-reception-patients.png')
  await logout()

  await login('staff')
  const staffLookupCheck = await apiCall(`async (api) => {
    const list = await api('/patients?q=' + encodeURIComponent(${JSON.stringify(regData.reg.patient.code)}));
    const p = list.items.find(x => x.id === ${JSON.stringify(regData.reg.patient.id)});
    const enc = await api('/encounters/' + ${JSON.stringify(regData.enc.id)});
    return {
      hasRawCitizenId: p ? ('citizen_id' in p) : true,
      maskedCitizenId: p?.citizen_id_masked || '',
      encInvoice: enc.invoice
    };
  }`)
  if (staffLookupCheck.hasRawCitizenId || !String(staffLookupCheck.maskedCitizenId).startsWith('*')) {
    throw new Error('STAFF leaked unmasked citizen_id: ' + JSON.stringify(staffLookupCheck))
  }
  await logout()

  await login('doctor')
  await nav('/doctor/dashboard')
  await evaluate('location.reload()')
  await until(() => evaluate('location.pathname === "/doctor/dashboard" && !document.body.innerText.includes("Please sign in")'), 'F5 session persistence')
  const docStep1 = await apiCall(`async (api) => {
    const post = (u, b) => api(u, { method: 'POST', body: b === undefined ? undefined : JSON.stringify(b) });
    const ticket = await post('/queue/rooms/' + ${JSON.stringify(catalog.clinicRoom.id)} + '/call-next');
    await post('/queue/tickets/' + ticket.id + '/start');
    await api('/encounters/' + ${JSON.stringify(regData.enc.id)} + '/consultation', {
      method: 'PUT',
      body: JSON.stringify({
        initial_symptoms: 'Ho đờm, sốt nhẹ chiều',
        symptom_duration: '4 ngày',
        physical_examination: 'Phổi rải rác ran ẩm đáy phải',
        vital_signs: 'Mạch 88 l/p, Nhiệt độ 38.2 °C, HA 120/75 mmHg, SpO2 97%',
        initial_notes: 'Nghi viêm phế quản phổi',
        organ_system: 'RESPIRATORY'
      })
    });
    const cds = await post('/encounters/' + ${JSON.stringify(regData.enc.id)} + '/decision-support');
    const order = await post('/encounters/' + ${JSON.stringify(regData.enc.id)} + '/orders', {
      reason: 'Đánh giá đáp ứng viêm',
      items: [{
        service_id: ${JSON.stringify(catalog.labService.id)},
        priority: 'URGENT',
        notes: 'Cần kết quả sớm',
        destination_room_id: ${JSON.stringify(catalog.labRoom.id)}
      }]
    });
    await post('/patients/' + ${JSON.stringify(regData.reg.patient.id)} + '/history', {
      description: 'Viêm mũi dị ứng theo mùa'
    });
    await post('/patients/' + ${JSON.stringify(regData.reg.patient.id)} + '/medications', {
      name: 'Cetirizine',
      dose: '10mg tối'
    });
    await post('/queue/tickets/' + ticket.id + '/complete');
    return { cds, item: order.items[0] };
  }`)
  await nav('/doctor/encounters/' + regData.enc.id)
  await until(async () => (await evaluate('document.body.innerText')).includes('Trần Kiểm Thử UAT'), 'Doctor encounter UI')
  await capture('flowA-02-doctor-encounter.png')
  await logout()

  await login('lab_staff')
  await nav('/lab/queue')
  await pause(400)
  await apiCall(`async (api) => {
    await api('/diagnostic-items/' + ${JSON.stringify(docStep1.item.id)} + '/start', { method: 'POST' });
    await api('/diagnostic-items/' + ${JSON.stringify(docStep1.item.id)} + '/attachments?title=crp-uat.pdf', {
      method: 'POST',
      headers: { 'Content-Type': 'application/pdf' },
      body: new Blob(['%PDF-1.4 UAT Lab Report'])
    });
    await api('/diagnostic-items/' + ${JSON.stringify(docStep1.item.id)} + '/result', {
      method: 'POST',
      body: JSON.stringify({ value: '18.4', unit: 'mg/L', reference_range: '0 - 5', flag: 'HIGH', notes: 'Tăng CRP' })
    });
  }`)
  await capture('flowA-03-lab-queue.png')
  await logout()

  await login('doctor')
  const docStep2 = await apiCall(`async (api) => {
    const post = (u, b) => api(u, { method: 'POST', body: b === undefined ? undefined : JSON.stringify(b) });
    const ticket = await post('/queue/rooms/' + ${JSON.stringify(catalog.clinicRoom.id)} + '/call-next');
    await post('/queue/tickets/' + ticket.id + '/start');
    await post('/encounters/' + ${JSON.stringify(regData.enc.id)} + '/diagnosis', {
      code: 'J18.9',
      name: 'Viêm phổi cộng đồng mức độ nhẹ',
      notes: 'Điều trị ngoại trú tái khám sau 5 ngày'
    });
    return await post('/encounters/' + ${JSON.stringify(regData.enc.id)} + '/treatment', {
      prescriptions: [
        { medication: 'Amoxicillin/Clavulanate', dose: '1 viên', frequency: '2 lần/ngày', duration: '7 ngày', quantity: 14, strength: '875/125mg', form: 'Viên', route: 'Uống', instructions: 'Sau ăn', notes: '' },
        { medication: 'Paracetamol', dose: '1 viên', frequency: 'Khi sốt >= 38.5°C', duration: '3 ngày', quantity: 6, strength: '500mg', form: 'Viên', route: 'Uống', instructions: 'Cách 6 giờ', notes: '' }
      ],
      activity_advice: 'Nghỉ ngơi, giữ ấm',
      diet_advice: 'Uống nhiều nước ấm',
      follow_up: 'Tái khám sau 5 ngày',
      warning_signs: 'Khó thở, sốt cao không hạ',
      notes: ''
    });
  }`)
  await logout()

  await login('cashier')
  await nav('/cashier/queue')
  await until(async () => (await evaluate('document.body.innerText')).includes('Thanh toán viện phí'), 'Cashier Billing UI')
  await capture('flowA-04-cashier-billing-before-pay.png')
  const cashierResult = await apiCall(`async (api) => {
    const post = (u, b) => api(u, { method: 'POST', body: b === undefined ? undefined : JSON.stringify(b) });
    const rows = await api('/billing/queue');
    const invoice = rows.find(r => r.id === ${JSON.stringify(docStep2.invoice.id)});
    if (!invoice || !invoice.location) throw new Error('Billing queue item or embedded location missing');
    let loc = invoice.location;
    for (let i = 0; i < 30 && loc.ticket_status === 'WAITING'; i++) {
      const called = await post('/queue/rooms/' + loc.room_id + '/call-next');
      if (called.id === loc.ticket_id) { loc = { ...loc, ticket_status: 'CALLED' }; break; }
      await post('/queue/tickets/' + called.id + '/skip');
    }
    if (loc.ticket_status === 'CALLED') {
      await post('/queue/tickets/' + loc.ticket_id + '/start');
    }
    const paid = await post('/invoices/' + invoice.id + '/pay', {
      amount: invoice.total,
      payment_method: 'TRANSFER',
      reference: 'UAT-PAY-' + ${JSON.stringify(suffix)},
      note: 'Đã đối soát QR'
    });
    let doublePayStatus = 0;
    try {
      await post('/invoices/' + invoice.id + '/pay', { amount: invoice.total, payment_method: 'CASH' });
    } catch (e) { doublePayStatus = e.status; }
    let readRoomQueueStatus = 0;
    try {
      await api('/queue/rooms/' + ${JSON.stringify(catalog.clinicRoom.id)});
    } catch (e) { readRoomQueueStatus = e.status; }
    return { paidStatus: paid.status, doublePayStatus, readRoomQueueStatus };
  }`)
  if (cashierResult.doublePayStatus !== 422 || cashierResult.readRoomQueueStatus !== 403) {
    throw new Error('Cashier security/idempotency check failed: ' + JSON.stringify(cashierResult))
  }
  await logout()

  await login('pharmacist')
  await nav('/pharmacy/queue')
  await pause(400)
  await capture('flowA-05-pharmacy-queue.png')
  const pharmResult = await apiCall(`async (api) => {
    const post = u => api(u, { method: 'POST' });
    const rows = await api('/pharmacy/queue');
    const row = rows.find(r => r.encounter_code === ${JSON.stringify(regData.enc.code)});
    if (!row) throw new Error('Pharmacy dispense row not found');
    await post('/pharmacy/' + row.id + '/preparing');
    for (const item of row.items) {
      await post('/pharmacy/' + row.id + '/items/' + item.id + '/dispense');
    }
    await post('/pharmacy/' + row.id + '/ready');
    await post('/pharmacy/' + row.id + '/dispensed');
    let doubleDispenseStatus = 0;
    try { await post('/pharmacy/' + row.id + '/dispensed'); } catch (e) { doubleDispenseStatus = e.status; }
    return { doubleDispenseStatus };
  }`)
  if (pharmResult.doubleDispenseStatus !== 409) {
    throw new Error('Pharmacist double-dispense guard failed: ' + JSON.stringify(pharmResult))
  }
  await logout()
  results.flows.FlowA_Outpatient = { status: 'PASS', encounterCode: regData.enc.code, cashierResult, pharmResult }

  // FLOW B: IMAGING + DICOM VIEWER + MOCK AI + HERMES + DOCTOR REVIEW/SIGN/RELEASE + PATIENT ISOLATION
  console.log('[FLOW-B] Running Imaging + DICOM + Mock AI/Hermes + Doctor Review + Report Sign/Release + Patient Isolation...')
  await login('imaging_staff')
  const imgSetup = await apiCall(`async (api) => {
    const patients = await api('/patients?q=DEMO-P001');
    const p1 = patients.items.find(p => p.code === 'DEMO-P001');
    let historyWriteStatus = 0;
    try {
      await api('/patients/' + p1.id + '/history', { method: 'POST', body: JSON.stringify({ description: 'Should fail' }) });
    } catch (e) { historyWriteStatus = e.status; }
    const study = await api('/studies', {
      method: 'POST',
      body: JSON.stringify({ patient_id: p1.id, description: 'UAT Chest X-Ray AI Flow ' + ${JSON.stringify(suffix)} })
    });
    await api('/studies/' + study.id + '/clinical', {
      method: 'PUT',
      body: JSON.stringify({ chief_complaint: 'Khó thở nhẹ cần chụp X-quang phổi', history: 'Không hút thuốc', notes: 'KTV chuẩn bị tư thế PA' })
    });
    const bytes = Uint8Array.from(atob(${JSON.stringify(DICOM_B64)}), c => c.charCodeAt(0));
    const uploaded = await api('/studies/' + study.id + '/dicom', {
      method: 'POST',
      headers: { 'Content-Type': 'application/dicom' },
      body: new Blob([bytes])
    });
    return { p1Id: p1.id, studyId: study.id, instanceId: uploaded.id, historyWriteStatus };
  }`)
  if (imgSetup.historyWriteStatus !== 403) {
    throw new Error('IMAGING_STAFF was not blocked from POST /patients/{id}/history! Status: ' + imgSetup.historyWriteStatus)
  }

  await nav('/staff/patients/' + imgSetup.p1Id)
  await pause(500)
  const patDetailButtons = await evaluate(`Array.from(document.querySelectorAll('button')).map(b => b.textContent.trim())`)
  if (patDetailButtons.some(t => /Thêm tiền sử|Add history|Thêm thuốc|Add medication/i.test(t))) {
    throw new Error('PatientDetailPage leaked clinical write buttons to IMAGING_STAFF: ' + JSON.stringify(patDetailButtons))
  }
  await capture('flowB-01-imaging-patient-detail-readonly.png')

  await nav('/staff/studies/' + imgSetup.studyId + '/viewer')
  await pause(2500)
  const viewerBefore = (await send('Page.captureScreenshot', { format: 'png' })).data
  await evaluate(`Array.from(document.querySelectorAll('button')).find(b => /Invert|Đảo bản|Đảo màu/i.test(b.textContent || ''))?.click()`)
  await pause(500)
  const viewerAfter = (await send('Page.captureScreenshot', { format: 'png' })).data
  if (viewerBefore === viewerAfter) {
    throw new Error('DICOM Viewer Invert control did not alter rendered viewport!')
  }
  await capture('flowB-02-dicom-viewer-imaging-staff.png')

  await apiCall(`async (api) => {
    await api('/studies/' + ${JSON.stringify(imgSetup.studyId)} + '/ingest', { method: 'POST' });
    await api('/studies/' + ${JSON.stringify(imgSetup.studyId)} + '/ai-jobs', {
      method: 'POST',
      body: JSON.stringify({ idempotency_key: 'uat-ai-idempotency-key-' + ${JSON.stringify(suffix)} })
    });
  }`)
  await until(
    () => apiCall(`async (api) => (await api('/studies/' + ${JSON.stringify(imgSetup.studyId)})).status === 'AI_COMPLETED'`),
    'AI job drain to AI_COMPLETED',
    30000
  )
  await apiCall(`async (api) => {
    await api('/studies/' + ${JSON.stringify(imgSetup.studyId)} + '/hermes-runs', { method: 'POST' });
  }`)
  await until(
    () => apiCall(`async (api) => ['READY_FOR_REVIEW', 'NEED_MORE_DATA'].includes((await api('/studies/' + ${JSON.stringify(imgSetup.studyId)})).status)`),
    'Hermes assessment drain to READY_FOR_REVIEW',
    30000
  )

  const imgForbiddenReview = await apiCall(`async (api) => {
    let reviewCode = 0, reportCode = 0;
    try { await api('/studies/' + ${JSON.stringify(imgSetup.studyId)} + '/review/start', { method: 'POST' }); } catch (e) { reviewCode = e.status; }
    try { await api('/studies/' + ${JSON.stringify(imgSetup.studyId)} + '/reports', { method: 'POST', body: JSON.stringify({ content: 'Illegal' }) }); } catch (e) { reportCode = e.status; }
    return { reviewCode, reportCode };
  }`)
  if (imgForbiddenReview.reviewCode !== 403 || imgForbiddenReview.reportCode !== 403) {
    throw new Error('IMAGING_STAFF not blocked from review/report: ' + JSON.stringify(imgForbiddenReview))
  }
  await logout()

  await login('doctor')
  const draftReport = await apiCall(`async (api) => {
    const post = (u, b) => api(u, { method: 'POST', body: b === undefined ? undefined : JSON.stringify(b) });
    const aiBundle = await api('/studies/' + ${JSON.stringify(imgSetup.studyId)} + '/ai');
    const aiResults = aiBundle.results || [];
    const review = await post('/studies/' + ${JSON.stringify(imgSetup.studyId)} + '/review/start');
    if (aiResults[0]?.findings?.[0]) {
      await post('/studies/' + ${JSON.stringify(imgSetup.studyId)} + '/review/items', {
        action: 'ACCEPT',
        original_finding_id: aiResults[0].findings[0].id,
        reason: 'Bác sĩ đồng thuận tổn thương gợi ý trên vùng đáy phổi'
      });
    }
    await post('/studies/' + ${JSON.stringify(imgSetup.studyId)} + '/review/items', {
      action: 'ADD',
      correction: 'Bóng tim trong giới hạn bình thường, góc sườn hoành sáng',
      reason: 'Nhận định độc lập của bác sĩ Chẩn đoán hình ảnh'
    });
    await post('/studies/' + ${JSON.stringify(imgSetup.studyId)} + '/review/annotations', {
      instance_id: ${JSON.stringify(imgSetup.instanceId)},
      note: 'Chú thích lâm sàng của bác sĩ trên phim',
      x: 1,
      y: 1
    });
    await post('/studies/' + ${JSON.stringify(imgSetup.studyId)} + '/review/complete');
    const rep = await post('/studies/' + ${JSON.stringify(imgSetup.studyId)} + '/reports', {
      content: 'KẾT LUẬN CHẨN ĐOÁN HÌNH ẢNH UAT: Theo dõi thâm nhiễm nhẹ đáy phổi phải, bóng tim bình thường.'
    });
    return { aiCount: aiResults.length, reviewId: review.id, reportId: rep.id, reportStatus: rep.status };
  }`)
  await nav('/doctor/studies/' + imgSetup.studyId)
  await pause(600)
  await capture('flowB-03-doctor-study-review-draft.png')
  await logout()

  await login('patient1')
  const preReleaseCheck = await apiCall(`async (api) => {
    const studyReports = await api('/studies/' + ${JSON.stringify(imgSetup.studyId)} + '/reports');
    let releasedDetailCode = 0;
    try { await api('/reports/released/' + ${JSON.stringify(draftReport.reportId)}); releasedDetailCode = 200; }
    catch (e) { releasedDetailCode = e.status; }
    return { visibleVersions: studyReports.versions?.length || 0, releasedDetailCode };
  }`)
  if (preReleaseCheck.visibleVersions !== 0 || preReleaseCheck.releasedDetailCode !== 404) {
    throw new Error('CRITICAL: DRAFT report leaked to PATIENT1 before sign & release: ' + JSON.stringify(preReleaseCheck))
  }
  await logout()

  await login('doctor')
  await apiCall(`async (api) => {
    await api('/reports/' + ${JSON.stringify(draftReport.reportId)} + '/sign', {
      method: 'POST',
      body: JSON.stringify({ confirmed: true, revision: 1 })
    });
    await api('/reports/' + ${JSON.stringify(draftReport.reportId)} + '/release', {
      method: 'POST',
      body: JSON.stringify({ confirmed: true, revision: 1 })
    });
  }`)
  await logout()

  await login('patient1')
  await nav('/patient/studies/' + imgSetup.studyId)
  await until(async () => (await evaluate('document.body.innerText')).includes('KẾT LUẬN CHẨN ĐOÁN HÌNH ẢNH UAT'), 'Patient1 released report UI')
  const patient1StudyBody = await evaluate('document.body.innerText')
  if (patient1StudyBody.includes('Synthetic demonstration finding')) {
    throw new Error('Internal Mock AI raw finding leaked to PATIENT1 UI!')
  }
  await capture('flowB-04-patient1-released-report.png')
  await logout()

  await login('patient2')
  await nav('/patient/studies/' + imgSetup.studyId)
  await pause(600)
  const p2IdorCode = await apiCall(`async (api) => {
    try { await api('/studies/' + ${JSON.stringify(imgSetup.studyId)} + '?own=true'); return 200; }
    catch (e) { return e.status; }
  }`)
  if (p2IdorCode !== 404) {
    throw new Error('Anti-IDOR failed for PATIENT2! Expected 404, got ' + p2IdorCode)
  }
  await capture('flowB-05-patient2-anti-idor-404.png')
  await logout()
  results.flows.FlowB_Imaging_AI_Report = { status: 'PASS', studyId: imgSetup.studyId, reportId: draftReport.reportId, p2IdorCode }

  // FLOW C: INPATIENT EMERGENCY PRIORITY + BED ASSIGN / TRANSFER / DISCHARGE
  console.log('[FLOW-C] Running Emergency Queue Priority + Inpatient Bed Lifecycle...')
  await login('receptionist')
  const inpEnc = await apiCall(`async (api) => {
    const post = (u, b) => api(u, { method: 'POST', body: JSON.stringify(b) });
    const eRoutine = await post('/encounters', { patient_id: ${JSON.stringify(regData.reg.patient.id)}, reason_for_visit: 'Khám định kỳ', priority: 'ROUTINE' });
    await post('/encounters/' + eRoutine.id + '/intake', { department_id: ${JSON.stringify(catalog.clinic.id)}, room_id: ${JSON.stringify(catalog.clinicRoom2.id)}, priority: 'ROUTINE' });
    const eEmerg = await post('/encounters', { patient_id: ${JSON.stringify(regData.reg.patient.id)}, reason_for_visit: 'Khó thở cấp cần nhập viện', priority: 'EMERGENCY' });
    await post('/encounters/' + eEmerg.id + '/intake', { department_id: ${JSON.stringify(catalog.clinic.id)}, room_id: ${JSON.stringify(catalog.clinicRoom2.id)}, priority: 'EMERGENCY' });
    return { eRoutine, eEmerg };
  }`)
  await logout()

  await login('doctor')
  const admOrder = await apiCall(`async (api) => {
    const post = (u, b) => api(u, { method: 'POST', body: b === undefined ? undefined : JSON.stringify(b) });
    const called = await post('/queue/rooms/' + ${JSON.stringify(catalog.clinicRoom2.id)} + '/call-next');
    if (called.encounter_id !== ${JSON.stringify(inpEnc.eEmerg.id)}) {
      throw new Error('EMERGENCY priority queue jump failed!');
    }
    await post('/queue/tickets/' + called.id + '/start');
    return await post('/encounters/' + ${JSON.stringify(inpEnc.eEmerg.id)} + '/admission', {
      department_id: ${JSON.stringify(catalog.ward.id)},
      reason: 'Suy hô hấp độ I cần theo dõi nội trú'
    });
  }`)
  await logout()

  await login('inpatient_staff')
  await nav('/inpatient/admissions')
  await pause(400)
  await apiCall(`async (api) => {
    const post = (u, b) => api(u, { method: 'POST', body: b === undefined ? undefined : JSON.stringify(b) });
    await post('/admissions/' + ${JSON.stringify(admOrder.id)} + '/assign-bed', { bed_id: ${JSON.stringify(catalog.bed1.id)} });
    await post('/admissions/' + ${JSON.stringify(admOrder.id)} + '/transfer-bed', { bed_id: ${JSON.stringify(catalog.bed2.id)} });
    await post('/admissions/' + ${JSON.stringify(admOrder.id)} + '/discharge');
  }`)
  await capture('flowC-01-inpatient-admissions.png')
  await logout()
  results.flows.FlowC_Inpatient = { status: 'PASS', admissionId: admOrder.id }

  // FLOW D (PART 2): FIRST-LOGIN CHANGE PASSWORD & LIVE SESSION REVOCATION
  console.log('[FLOW-D] Verifying first-login password change redirect, Admin role change session revocation & audit sanitization...')
  const newPatientUsername = regData.reg.username
  const newPatientTempPass = regData.reg.temporary_password
  const newPatientChangedPass = 'UAT-Changed-TestPass-2026!'

  await login(newPatientUsername, newPatientTempPass)
  await until(() => evaluate('location.pathname === "/change-password"'), 'First-login redirect to /change-password')
  await capture('flowD-01-must-change-password.png')
  await apiCall(`async (api) => {
    await api('/auth/change-password', {
      method: 'POST',
      body: JSON.stringify({ current_password: ${JSON.stringify(newPatientTempPass)}, new_password: ${JSON.stringify(newPatientChangedPass)} })
    });
  }`)
  await logout()

  await login(newPatientUsername, newPatientChangedPass)
  await nav('/patient/visits')
  await until(async () => (await evaluate('document.body.innerText')).includes(regData.enc.code), 'New patient sees own completed visit')
  await capture('flowD-02-new-patient-visits-after-pw-change.png')
  await logout()

  const tempEmail = `uat.staff.${suffix}@example.com`
  const tempPass1 = 'UAT-Ephemeral-Pass-2026!'
  const tempDisplayName = 'UAT Temp Staff ' + suffix

  await login('admin')
  const createdUser = await apiCall(`async (api) => {
    return await api('/admin/users', {
      method: 'POST',
      body: JSON.stringify({
        email: ${JSON.stringify(tempEmail)},
        display_name: ${JSON.stringify(tempDisplayName)},
        password: ${JSON.stringify(tempPass1)},
        roles: ['STAFF']
      })
    });
  }`)
  const preRevokeSession = await evaluate(`(async()=>{
    const r = await fetch('http://localhost:8000/api/v1/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: ${JSON.stringify(tempEmail)}, password: ${JSON.stringify(tempPass1)} })
    });
    return await r.json();
  })()`)
  const revokeCheck = await apiCall(`async (api) => {
    await api('/admin/users/' + ${JSON.stringify(createdUser.id)}, {
      method: 'PATCH',
      body: JSON.stringify({ display_name: ${JSON.stringify(tempDisplayName)}, is_active: true, roles: ['CASHIER'] })
    });
    const rOldTokenAfterRoleChange = await fetch('http://localhost:8000/api/v1/auth/me', {
      headers: { Authorization: 'Bearer ' + ${JSON.stringify(preRevokeSession.access_token)} }
    });
    const rNewLogin = await fetch('http://localhost:8000/api/v1/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: ${JSON.stringify(tempEmail)}, password: ${JSON.stringify(tempPass1)} })
    });
    const newSession = await rNewLogin.json();
    const rPatientsAfterSwap = await fetch('http://localhost:8000/api/v1/patients', {
      headers: { Authorization: 'Bearer ' + newSession.access_token }
    });
    const rBillingAfterSwap = await fetch('http://localhost:8000/api/v1/billing/queue', {
      headers: { Authorization: 'Bearer ' + newSession.access_token }
    });
    await api('/admin/users/' + ${JSON.stringify(createdUser.id)}, {
      method: 'PATCH',
      body: JSON.stringify({ display_name: ${JSON.stringify(tempDisplayName)}, is_active: false, roles: ['CASHIER'] })
    });
    const rMeAfterDeactivate = await fetch('http://localhost:8000/api/v1/auth/me', {
      headers: { Authorization: 'Bearer ' + newSession.access_token }
    });
    const audit = await api('/admin/audit');
    const rawAuditStr = JSON.stringify(audit);
    const leakedSensitive = rawAuditStr.includes('048094' + ${JSON.stringify(suffix)}) || rawAuditStr.includes(${JSON.stringify(tempPass1)}) || rawAuditStr.includes('Viêm phổi cộng đồng');
    return {
      oldTokenAfterRoleChange: rOldTokenAfterRoleChange.status,
      patientsAfterRoleSwap: rPatientsAfterSwap.status,
      billingAfterRoleSwap: rBillingAfterSwap.status,
      statusAfterDeactivate: rMeAfterDeactivate.status,
      auditCount: audit.items?.length || 0,
      leakedSensitive
    };
  }`)
  if (
    revokeCheck.oldTokenAfterRoleChange !== 401 ||
    revokeCheck.patientsAfterRoleSwap !== 403 ||
    revokeCheck.billingAfterRoleSwap !== 200 ||
    revokeCheck.statusAfterDeactivate !== 401 ||
    revokeCheck.leakedSensitive
  ) {
    throw new Error('Live role-swap, session deactivation, or audit sanitization failed: ' + JSON.stringify(revokeCheck))
  }
  await nav('/admin/audit')
  await pause(400)
  await capture('flowD-03-admin-audit.png')
  await logout()
  results.flows.FlowD_Admin_Security = { status: 'PASS', revokeCheck }

  if (runtimeExceptions.length > 0) {
    throw new Error('Browser uncaught runtime exceptions: ' + JSON.stringify(runtimeExceptions))
  }
  if (server500Errors.length > 0) {
    throw new Error('HTTP 500 server errors detected: ' + JSON.stringify(server500Errors))
  }

  results.overall = 'PASS'
  await writeFile(join(OUT_DIR, 'e2e_browser_audit_results.json'), JSON.stringify(results, null, 2))
  console.log('[SUCCESS] ALL 10 ROLES UI + FLOWS A/B/C/D/E PASSED WITH 0 RUNTIME/500 ERRORS!')
} finally {
  if (ws?.readyState === 1) ws.send(JSON.stringify({ id: ++msgId, method: 'Browser.close' }))
  await pause(300)
  ws?.close()
  chrome.kill()
  bridge?.close()
}
