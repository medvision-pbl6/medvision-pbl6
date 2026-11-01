import { spawn } from 'node:child_process'
import { mkdtemp, readFile, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const pause = ms => new Promise(r => setTimeout(r, ms))
async function until(fn, n, t = 30000) {
  const e = Date.now() + t
  while (Date.now() < e) {
    try {
      const v = await fn()
      if (v) return v
    } catch {}
    await pause(250)
  }
  throw Error(n + ' timed out')
}

const env = await readFile('.env', 'utf8')
const password = env.match(/^DEV_SEED_PASSWORD=(.*)$/m)?.[1]?.trim().replace(/^["']|["']$/g, '')
if (!password) throw Error('DEV_SEED_PASSWORD missing')

const profile = await mkdtemp(join(tmpdir(), 'medvision-audit-'))
const chrome = spawn(
  process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe',
  ['--headless=new', '--no-first-run', '--remote-debugging-port=9260', '--user-data-dir=' + profile, 'about:blank'],
  { windowsHide: true, stdio: 'ignore' }
)

let ws, id = 0
const calls = new Map(), errors = []
const evidenceDir = 'verification/role-workflow/2026-11-01/evidence'

try {
  const pages = await until(async () => await (await fetch('http://127.0.0.1:9260/json')).json(), 'Chrome')
  ws = new WebSocket(pages.find(p => p.type === 'page').webSocketDebuggerUrl)
  await new Promise(r => (ws.onopen = r))
  ws.onmessage = e => {
    const m = JSON.parse(e.data)
    if (m.id) {
      const p = calls.get(m.id)
      if (p) {
        calls.delete(m.id)
        m.error ? p.reject(m.error) : p.resolve(m.result)
      }
    }
    if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails)
  }

  const send = (method, params = {}) =>
    new Promise((resolve, reject) => {
      const n = ++id
      calls.set(n, { resolve, reject })
      setTimeout(() => {
        if (calls.delete(n)) reject(Error(method + ' timeout'))
      }, 20000).unref()
      ws.send(JSON.stringify({ id: n, method, params }))
    })

  const evaluate = async expression => {
    const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
    if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text)
    return r.result.value
  }

  const nav = async p => {
    await send('Page.navigate', { url: 'http://localhost:5173' + p })
    await pause(600)
  }

  const capture = async filename => {
    const snap = await send('Page.captureScreenshot', { format: 'png' })
    await writeFile(join(evidenceDir, filename), Buffer.from(snap.data, 'base64'))
    console.log(`Saved screenshot: ${filename}`)
  }

  const setViewport = async (width, height) => {
    await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: width < 768 })
    await pause(300)
  }

  const input = (s, v) =>
    evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(s)});Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(e,${JSON.stringify(v)});e.dispatchEvent(new Event('input',{bubbles:true}))})()`)

  const login = async role => {
    await nav('/login')
    await until(() => evaluate('Boolean(document.querySelector("input[autocomplete=username]"))'), 'login')
    await input('input[autocomplete=username]', role + '@example.com')
    await input('input[type=password]', password)
    await evaluate('document.querySelector("button[type=submit]").click()')
    await until(() => evaluate('!location.pathname.includes("login")'), 'login ' + role)
  }

  const logout = async () => {
    await evaluate(`Array.from(document.querySelectorAll('button')).find(b=>b.textContent.includes('Đăng xuất')||b.textContent.includes('Sign out'))?.click()`)
    await until(() => evaluate('location.pathname==="/login"'), 'logout')
  }

  const api = code => evaluate(`(async()=>{const {api}=await import('/src/services/api/client.ts');return await (${code})()})()`)

  await send('Page.enable')
  await send('Runtime.enable')
  await setViewport(1440, 900)

  // 1. PUBLIC HOMEPAGE & RESPONSIVE VIEWPORTS
  console.log('\n--- AUDITING PUBLIC HOMEPAGE & RESPONSIVE VIEWPORTS ---')
  await nav('/')
  await evaluate('localStorage.setItem("medvision.language","vi");location.reload()')
  await pause(600)
  await capture('public-homepage-1440px.png')

  const viewports = [
    { name: 'viewport-360px.png', w: 360, h: 740 },
    { name: 'viewport-390px.png', w: 390, h: 844 },
    { name: 'viewport-768px.png', w: 768, h: 1024 },
    { name: 'viewport-1024px.png', w: 1024, h: 768 },
    { name: 'viewport-1920px.png', w: 1920, h: 1080 },
  ]
  for (const vp of viewports) {
    await setViewport(vp.w, vp.h)
    await nav('/')
    await capture(vp.name)
  }
  await setViewport(1440, 900)

  // 2. AUDIT RECEPTIONIST WORKSPACE
  console.log('\n--- AUDITING RECEPTIONIST ROLE ---')
  await login('receptionist')
  await nav('/reception/dashboard')
  await capture('reception-dashboard.png')
  await nav('/reception/patients')
  await capture('reception-patients.png')
  await nav('/reception/queue')
  await capture('reception-queue.png')

  // Negative test: Receptionist accessing admin
  const recAdminAccess = await evaluate(`(async()=>{
    try {
      const {api} = await import('/src/services/api/client.ts');
      await api('/admin/users');
      return { allowed: true };
    } catch(e) {
      return { allowed: false, status: e.status, code: e.code };
    }
  })()`)
  console.log('RECEPTIONIST NEGATIVE ADMIN ACCESS:', recAdminAccess)
  await logout()

  // 3. AUDIT DOCTOR WORKSPACE
  console.log('\n--- AUDITING DOCTOR ROLE ---')
  await login('doctor')
  await nav('/doctor/dashboard')
  await capture('doctor-dashboard.png')
  await nav('/doctor/queue')
  await capture('doctor-queue.png')
  await nav('/doctor/worklist')
  await capture('doctor-worklist.png')

  // Negative test: Doctor accessing hospital admin catalog
  const docAdminAccess = await evaluate(`(async()=>{
    try {
      const {api} = await import('/src/services/api/client.ts');
      await api('/admin/departments', { method: 'POST', body: JSON.stringify({ code: 'X', name_vi: 'X', name_en: 'X', kind: 'CLINICAL' }) });
      return { allowed: true };
    } catch(e) {
      return { allowed: false, status: e.status, code: e.code };
    }
  })()`)
  console.log('DOCTOR NEGATIVE CATALOG ACCESS:', docAdminAccess)
  await logout()

  // 4. AUDIT LAB_STAFF WORKSPACE
  console.log('\n--- AUDITING LAB_STAFF ROLE ---')
  await login('lab_staff')
  await nav('/lab/queue')
  await capture('lab-queue.png')

  // Negative test: Lab staff trying to process billing or imaging
  const labBillingAccess = await evaluate(`(async()=>{
    try {
      const {api} = await import('/src/services/api/client.ts');
      await api('/billing/queue');
      return { allowed: true };
    } catch(e) {
      return { allowed: false, status: e.status, code: e.code };
    }
  })()`)
  console.log('LAB_STAFF NEGATIVE BILLING ACCESS:', labBillingAccess)
  await logout()

  // 5. AUDIT IMAGING_STAFF WORKSPACE
  console.log('\n--- AUDITING IMAGING_STAFF ROLE ---')
  await login('imaging_staff')
  await nav('/imaging/queue')
  await capture('imaging-queue.png')
  await nav('/staff/studies')
  await capture('imaging-studies.png')

  // Negative test: Imaging staff trying to dispense pharmacy items
  const imgPharmacyAccess = await evaluate(`(async()=>{
    try {
      const {api} = await import('/src/services/api/client.ts');
      await api('/pharmacy/queue');
      return { allowed: true };
    } catch(e) {
      return { allowed: false, status: e.status, code: e.code };
    }
  })()`)
  console.log('IMAGING_STAFF NEGATIVE PHARMACY ACCESS:', imgPharmacyAccess)
  await logout()

  // 6. AUDIT CASHIER WORKSPACE
  console.log('\n--- AUDITING CASHIER ROLE ---')
  await login('cashier')
  await nav('/cashier/queue')
  await capture('cashier-queue.png')

  // Negative test: Cashier trying to create clinical encounter
  const cashierEncounterAccess = await evaluate(`(async()=>{
    try {
      const {api} = await import('/src/services/api/client.ts');
      await api('/encounters', { method: 'POST', body: JSON.stringify({ patient_id: '00000000-0000-0000-0000-000000000000', reason_for_visit: 'X' }) });
      return { allowed: true };
    } catch(e) {
      return { allowed: false, status: e.status, code: e.code };
    }
  })()`)
  console.log('CASHIER NEGATIVE ENCOUNTER CREATION:', cashierEncounterAccess)
  await logout()

  // 7. AUDIT PHARMACIST WORKSPACE
  console.log('\n--- AUDITING PHARMACIST ROLE ---')
  await login('pharmacist')
  await nav('/pharmacy/queue')
  await capture('pharmacy-queue.png')

  // Negative test: Pharmacist trying to assign inpatient bed
  const pharmAdmissionAccess = await evaluate(`(async()=>{
    try {
      const {api} = await import('/src/services/api/client.ts');
      await api('/admissions/queue');
      return { allowed: true };
    } catch(e) {
      return { allowed: false, status: e.status, code: e.code };
    }
  })()`)
  console.log('PHARMACIST NEGATIVE ADMISSION QUEUE ACCESS:', pharmAdmissionAccess)
  await logout()

  // 8. AUDIT INPATIENT_STAFF WORKSPACE
  console.log('\n--- AUDITING INPATIENT_STAFF ROLE ---')
  await login('inpatient_staff')
  await nav('/inpatient/admissions')
  await capture('inpatient-admissions.png')

  // Negative test: Inpatient staff trying to pay invoices
  const inpPayAccess = await evaluate(`(async()=>{
    try {
      const {api} = await import('/src/services/api/client.ts');
      await api('/invoices/00000000-0000-0000-0000-000000000000/pay', { method: 'POST', body: JSON.stringify({ amount: 1000, payment_method: 'CASH' }) });
      return { allowed: true };
    } catch(e) {
      return { allowed: false, status: e.status, code: e.code };
    }
  })()`)
  console.log('INPATIENT_STAFF NEGATIVE INVOICE PAY ACCESS:', inpPayAccess)
  await logout()

  // 9. AUDIT PATIENT ROLE & DATA ISOLATION
  console.log('\n--- AUDITING PATIENT ROLE & DATA ISOLATION ---')
  await login('patient1')
  await nav('/patient/today')
  await capture('patient-today.png')
  await nav('/patient/visits')
  await capture('patient-visits.png')
  await nav('/patient/dashboard')
  await capture('patient-dashboard.png')
  await nav('/patient/reports')
  await capture('patient-reports.png')
  await nav('/patient/studies')
  await capture('patient-studies.png')

  // Patient Cross-Access & Data Isolation Tests
  const patientIsolation = await evaluate(`(async()=>{
    const {api} = await import('/src/services/api/client.ts');
    const results = {};
    // 1. Try accessing receptionist patient list
    try {
      await api('/reception/patients?q=demo');
      results.receptionPatients = { allowed: true };
    } catch(e) {
      results.receptionPatients = { allowed: false, status: e.status };
    }
    // 2. Try accessing encounters list endpoint
    try {
      await api('/encounters');
      results.allEncounters = { allowed: true };
    } catch(e) {
      results.allEncounters = { allowed: false, status: e.status };
    }
    // 3. Try accessing admin audit
    try {
      await api('/admin/audit');
      results.adminAudit = { allowed: true };
    } catch(e) {
      results.adminAudit = { allowed: false, status: e.status };
    }
    // 4. Try reading queue of consultation room
    try {
      await api('/queue/rooms/00000000-0000-0000-0000-000000000000');
      results.roomQueue = { allowed: true };
    } catch(e) {
      results.roomQueue = { allowed: false, status: e.status };
    }
    return results;
  })()`)
  console.log('PATIENT DATA ISOLATION RESTRICTIONS:', patientIsolation)
  await logout()

  // 10. AUDIT ADMIN ROLE & AUDIT LOGGING
  console.log('\n--- AUDITING ADMIN ROLE & AUDIT LOGGING ---')
  await login('admin')
  await nav('/admin/dashboard')
  await capture('admin-dashboard.png')
  await nav('/admin/hospital')
  await capture('admin-hospital.png')
  await nav('/admin/users')
  await capture('admin-users.png')
  await nav('/admin/roles')
  await capture('admin-roles.png')
  await nav('/admin/permissions')
  await capture('admin-permissions.png')
  await nav('/admin/audit')
  await capture('admin-audit.png')
  await nav('/admin/ai-jobs')
  await capture('admin-ai-jobs.png')
  await nav('/admin/public-content')
  await capture('admin-public-content.png')

  // Read latest audit events
  const auditData = await evaluate(`(async()=>{
    const {api} = await import('/src/services/api/client.ts');
    return await api('/admin/audit');
  })()`)
  console.log(`Verified Admin Audit Trail: ${auditData.items?.length || 0} events logged.`)
  await writeFile(join(evidenceDir, 'admin-audit-events-sample.json'), JSON.stringify(auditData.items?.slice(0, 15) || [], null, 2))
  await logout()

  const auditSummary = {
    timestamp: new Date().toISOString(),
    rolesAudited: ['RECEPTIONIST', 'DOCTOR', 'LAB_STAFF', 'IMAGING_STAFF', 'CASHIER', 'PHARMACIST', 'INPATIENT_STAFF', 'PATIENT', 'ADMIN', 'STAFF'],
    negativeRbacResults: {
      receptionistToAdmin: recAdminAccess,
      doctorToCatalog: docAdminAccess,
      labStaffToBilling: labBillingAccess,
      imagingStaffToPharmacy: imgPharmacyAccess,
      cashierToEncounter: cashierEncounterAccess,
      pharmacistToAdmissionQueue: pharmAdmissionAccess,
      inpatientStaffToInvoicePay: inpPayAccess,
      patientIsolation: patientIsolation,
    },
    screenshotsCaptured: [
      'public-homepage-1440px.png',
      'viewport-360px.png',
      'viewport-390px.png',
      'viewport-768px.png',
      'viewport-1024px.png',
      'viewport-1920px.png',
      'reception-dashboard.png',
      'reception-patients.png',
      'reception-queue.png',
      'doctor-dashboard.png',
      'doctor-queue.png',
      'doctor-worklist.png',
      'lab-queue.png',
      'imaging-queue.png',
      'imaging-studies.png',
      'cashier-queue.png',
      'pharmacy-queue.png',
      'inpatient-admissions.png',
      'patient-today.png',
      'patient-visits.png',
      'patient-dashboard.png',
      'patient-reports.png',
      'patient-studies.png',
      'admin-dashboard.png',
      'admin-hospital.png',
      'admin-users.png',
      'admin-roles.png',
      'admin-permissions.png',
      'admin-audit.png',
      'admin-ai-jobs.png',
      'admin-public-content.png',
    ],
    browserExceptions: errors,
  }

  await writeFile(join(evidenceDir, 'audit-execution-summary.json'), JSON.stringify(auditSummary, null, 2))
  console.log('\n=== COMPREHENSIVE ROLE AUDIT AUTOMATION COMPLETE ===')
} finally {
  if (ws?.readyState === 1) ws.send(JSON.stringify({ id: ++id, method: 'Browser.close' }))
  await pause(300)
  ws?.close()
  chrome.kill()
}

