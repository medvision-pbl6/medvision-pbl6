import { spawn, execFileSync } from 'node:child_process'
import { mkdir, mkdtemp, readFile, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const pause = ms => new Promise(resolve => setTimeout(resolve, ms))
async function until(fn, label, timeout = 35000) {
  const end = Date.now() + timeout
  while (Date.now() < end) {
    try {
      const value = await fn()
      if (value) return value
    } catch {}
    await pause(300)
  }
  throw new Error(label + ' timed out')
}

const env = await readFile('.env', 'utf8')
const password = env.match(/^DEV_SEED_PASSWORD=(.*)$/m)?.[1]?.trim().replace(/^["']|["']$/g, '')
if (!password) throw new Error('DEV_SEED_PASSWORD missing')

const evidenceDir = 'verification/final-system-completion/EVIDENCE'
await mkdir(evidenceDir, { recursive: true })

const makeDicom = () => execFileSync(
  'docker',
  ['compose', 'exec', '-T', 'backend', 'python', '-c', 'import base64; from tests.test_imaging import synthetic_dicom; print(base64.b64encode(synthetic_dicom()).decode())'],
  { encoding: 'utf8', windowsHide: true }
).trim()
const rawDicom1 = makeDicom()
const rawDicom2 = makeDicom()

const profile = await mkdtemp(join(tmpdir(), 'medvision-final-completion-'))
const chrome = spawn(
  process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe',
  ['--headless=new', '--no-first-run', '--no-default-browser-check', '--remote-debugging-port=9259', '--user-data-dir=' + profile, 'about:blank'],
  { windowsHide: true, stdio: 'ignore' }
)

let ws
let id = 0
const calls = new Map()
const errors = []
const report = {
  executed_at: new Date().toISOString(),
  roles_tested: [],
  hermes_verification: {},
  responsive_viewports: [],
  screenshots: [],
}

try {
  const pages = await until(async () => await (await fetch('http://127.0.0.1:9259/json')).json(), 'Chrome CDP')
  ws = new WebSocket(pages.find(page => page.type === 'page').webSocketDebuggerUrl)
  await new Promise(resolve => { ws.onopen = resolve })
  ws.onmessage = event => {
    const message = JSON.parse(event.data)
    if (message.id) {
      const pending = calls.get(message.id)
      if (pending) {
        calls.delete(message.id)
        message.error ? pending.reject(message.error) : pending.resolve(message.result)
      }
    }
    if (message.method === 'Runtime.exceptionThrown') errors.push(message.params.exceptionDetails)
  }

  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const callId = ++id
    calls.set(callId, { resolve, reject })
    setTimeout(() => { if (calls.delete(callId)) reject(new Error(method + ' timed out')) }, 20000).unref()
    ws.send(JSON.stringify({ id: callId, method, params }))
  })
  const evaluate = async expression => {
    const result = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text)
    return result.result.value
  }
  const navigate = async path => { await send('Page.navigate', { url: 'http://localhost:5173' + path }); await pause(800) }
  const body = () => evaluate('document.body.innerText')
  const waitText = text => until(async () => (await body()).includes(text), text)
  const setInput = async (selector, value) => evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});const set=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set;set.call(e,${JSON.stringify(value)});e.dispatchEvent(new Event('input',{bubbles:true}))})()`)
  const login = async role => {
    await navigate('/login')
    await until(() => evaluate('Boolean(document.querySelector("input[autocomplete=username]"))'), 'login form')
    await setInput('input[autocomplete=username]', role + '@example.com')
    await setInput('input[type=password]', password)
    await evaluate('document.querySelector("button[type=submit]").click()')
    await until(() => evaluate('!location.pathname.includes("/login")'), 'login ' + role)
  }
  const logout = async () => {
    await evaluate(`Array.from(document.querySelectorAll('button')).find(b=>b.textContent.includes('Đăng xuất')||b.textContent.includes('Sign out'))?.click()`)
    await until(() => evaluate('location.pathname==="/login"'), 'logout')
  }
  const api = code => evaluate(`(async()=>{const {api}=await import('/src/services/api/client.ts');return await (${code})()})()`)
  const snap = async name => {
    await pause(300)
    const shot = await send('Page.captureScreenshot', { format: 'png' })
    const path = `${evidenceDir}/${name}.png`
    await writeFile(path, Buffer.from(shot.data, 'base64'))
    report.screenshots.push(path)
    return path
  }

  await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false })
  await send('Page.enable'); await send('Runtime.enable')
  await navigate('/login'); await evaluate('localStorage.setItem("medvision.language","vi");location.reload()'); await pause(600)
  await snap('00-login-light-healthcare')

  const suffix = Date.now().toString().slice(-7)

  // 1. ADMIN WORKSPACE & CATALOG SETUP
  await login('admin')
  await navigate('/admin/dashboard'); await waitText('Quản trị hệ thống')
  await snap('01-admin-dashboard')
  await navigate('/admin/users'); await waitText('Người dùng')
  await evaluate(`Array.from(document.querySelectorAll('button')).find(b=>b.textContent.includes('Tạo người dùng')||b.textContent.includes('Create user'))?.click()`)
  await until(async () => { const b = await body(); return b.includes('Tiếp đón') || b.includes('RECEPTIONIST') || b.includes('Receptionist') }, '10 roles in UserEditor')
  await snap('02-admin-user-editor-10-roles')
  await navigate('/admin/roles'); await waitText('Vai trò hệ thống (Roles)')
  await snap('03-admin-roles-vi')
  await navigate('/admin/permissions'); await waitText('Quyền truy cập (Permissions)'); await waitText('reports.read-own')
  await snap('04-admin-permissions-vi')
  await navigate('/admin/hospital'); await waitText('Cấu hình bệnh viện')
  await snap('05-admin-hospital-catalog')

  const catalog = await api(`async()=>{
    const p=(u,b)=>api(u,{method:'POST',body:JSON.stringify(b)});
    const floor=await p('/admin/floors',{code:'FC-${suffix}',name:'Tầng Final ${suffix}',sort_order:88});
    const clinic=await p('/admin/departments',{code:'FCCL-${suffix}',name_vi:'Khoa Nội Final',name_en:'Final Clinic',kind:'CLINICAL'});
    const lab=await p('/admin/departments',{code:'FCLB-${suffix}',name_vi:'Khoa XN Final',name_en:'Final Lab',kind:'DIAGNOSTIC'});
    const img=await p('/admin/departments',{code:'FCIM-${suffix}',name_vi:'Khoa CĐHA Final',name_en:'Final Imaging',kind:'DIAGNOSTIC'});
    const ward=await p('/admin/departments',{code:'FCWD-${suffix}',name_vi:'Khoa Nội trú Final',name_en:'Final Ward',kind:'INPATIENT'});
    const clinicRoom=await p('/admin/rooms',{department_id:clinic.id,floor_id:floor.id,code:'PKF-${suffix}',name:'Phòng khám Final',room_type:'CONSULTATION'});
    const labRoom=await p('/admin/rooms',{department_id:lab.id,floor_id:floor.id,code:'XNF-${suffix}',name:'Phòng XN Final',room_type:'LAB'});
    const imgRoom=await p('/admin/rooms',{department_id:img.id,floor_id:floor.id,code:'CDHAF-${suffix}',name:'Phòng X-Quang Final',room_type:'IMAGING'});
    const wardRoom=await p('/admin/rooms',{department_id:ward.id,floor_id:floor.id,code:'NTF-${suffix}',name:'Phòng Nội trú Final',room_type:'WARD'});
    const labService=await p('/admin/services',{code:'CBCF-${suffix}',name_vi:'Tổng phân tích tế bào máu Final',category:'LAB',default_room_id:labRoom.id,unit:'G/L',reference_range:'4.0 - 10.0',price:'120000'});
    const imgService=await p('/admin/services',{code:'CXRF-${suffix}',name_vi:'Chụp X-quang ngực thẳng Final',category:'IMAGING',default_room_id:imgRoom.id,price:'180000'});
    const bed1=await p('/admin/beds',{room_id:wardRoom.id,code:'BF-01'});
    const bed2=await p('/admin/beds',{room_id:wardRoom.id,code:'BF-02'});
    return {floor,clinic,lab,img,ward,clinicRoom,labRoom,imgRoom,wardRoom,labService,imgService,bed1,bed2};
  }`)
  report.roles_tested.push('ADMIN')
  await logout()

  // 2. RECEPTIONIST WORKSPACE
  await login('receptionist')
  await navigate('/reception/dashboard'); await waitText('Tiếp đón và tạo ca khám')
  await snap('06-reception-wizard')
  const regData = await api(`async()=>{
    const p=(u,b)=>api(u,{method:'POST',body:JSON.stringify(b)});
    const reg=await p('/reception/patients',{full_name:'Bệnh Nhân Hoàn Thiện ${suffix}',date_of_birth:'1985-06-15',sex:'MALE',phone:'091${suffix}',citizen_id:'CCCD${suffix}',insurance_number:'BHYT${suffix}'});
    const encounter=await p('/encounters',{patient_id:reg.patient.id,reason_for_visit:'Khó thở, ho sốt 3 ngày',initial_symptoms:'Ho đờm, sốt 38.5C',priority:'URGENT'});
    const intake=await p('/encounters/'+encounter.id+'/intake',{department_id:${JSON.stringify(catalog.clinic.id)},room_id:${JSON.stringify(catalog.clinicRoom.id)},priority:'URGENT'});
    return {reg,encounter,ticket:intake.ticket};
  }`)
  report.roles_tested.push('RECEPTIONIST')
  await logout()

  // 3. STAFF WORKSPACE — ALSO VERIFY HERMES NEED_MORE_DATA -> CLINICAL RESUBMIT -> READY_FOR_REVIEW
  await login('staff')
  await navigate('/staff/dashboard'); await waitText('Bảng điều khiển Nhân viên')
  await snap('07-staff-dashboard')
  const staffHermesStudy = await api(`async()=>{
    const p=(u,b)=>api(u,{method:'POST',body:b===undefined?undefined:JSON.stringify(b)});
    const s=await p('/studies',{patient_id:${JSON.stringify(regData.reg.patient.id)},description:'Hermes MissingData Verification'});
    const bytes=Uint8Array.from(atob(${JSON.stringify(rawDicom1)}),c=>c.charCodeAt(0));
    await api('/studies/'+s.id+'/dicom',{method:'POST',headers:{'Content-Type':'application/dicom'},body:new Blob([bytes])});
    await p('/studies/'+s.id+'/ingest');
    await p('/studies/'+s.id+'/ai-jobs',{idempotency_key:'hermes-staff-ai-${suffix}'});
    return s;
  }`)
  await until(async () => (await api(`async()=>(await api('/studies/${staffHermesStudy.id}')).status`)) === 'AI_COMPLETED', 'Staff study AI_COMPLETED')
  await api(`async()=>api('/studies/${staffHermesStudy.id}/hermes-runs',{method:'POST'})`)
  await until(async () => (await api(`async()=>(await api('/studies/${staffHermesStudy.id}')).status`)) === 'NEED_MORE_DATA', 'Staff study Hermes NEED_MORE_DATA')
  const hermesNeedMore = await api(`async()=>api('/studies/${staffHermesStudy.id}/hermes')`)
  await api(`async()=>{
    await api('/studies/${staffHermesStudy.id}/clinical',{method:'PUT',body:JSON.stringify({chief_complaint:'Ho sốt 3 ngày bổ sung cho Hermes',history:'Không tiền sử dị ứng',notes:'Đã bổ sung dữ liệu thiếu'})});
    await api('/studies/${staffHermesStudy.id}/hermes-runs',{method:'POST'});
  }`)
  await until(async () => (await api(`async()=>(await api('/studies/${staffHermesStudy.id}')).status`)) === 'READY_FOR_REVIEW', 'Staff study Hermes READY_FOR_REVIEW')
  const hermesResolved = await api(`async()=>api('/studies/${staffHermesStudy.id}/hermes')`)
  report.roles_tested.push('STAFF')
  await logout()

  // 4. DOCTOR WORKSPACE — CONSULTATION, VITALS + BMI, CDS, LAB & IMAGING ORDERS
  await login('doctor')
  await navigate('/doctor/queue'); await waitText('Hàng đợi phòng khám')
  await snap('08-doctor-queue')
  const consultOrder = await api(`async()=>{
    const p=(u,b)=>api(u,{method:'POST',body:b===undefined?undefined:JSON.stringify(b)});
    const ticket=await p('/queue/rooms/${catalog.clinicRoom.id}/call-next');
    await p('/queue/tickets/'+ticket.id+'/start');
    await api('/encounters/${regData.encounter.id}/consultation',{method:'PUT',body:JSON.stringify({
      initial_symptoms:'Ho đờm, sốt 38.5C, đau ngực nhẹ',
      symptom_duration:'3 ngày',
      physical_examination:'Rì rào phế nang giảm đáy phổi phải',
      vital_signs:'Mạch: 92 l/p | Nhiệt độ: 38.5 °C | HA: 125/80 mmHg | Nhịp thở: 20 l/p | SpO2: 96 % | Cao: 170 cm | Nặng: 68 kg | BMI: 23.5 kg/m² (Thừa cân)',
      initial_notes:'Nghi ngờ viêm phổi thùy dưới phải',
      organ_system:'RESPIRATORY'
    })});
    const cds=await p('/encounters/${regData.encounter.id}/decision-support');
    const order=await p('/encounters/${regData.encounter.id}/orders',{
      reason:'Đánh giá nhiễm trùng và tổn thương nhu mô phổi',
      items:[
        {service_id:${JSON.stringify(catalog.labService.id)},priority:'URGENT',notes:'Kiểm tra bạch cầu',destination_room_id:${JSON.stringify(catalog.labRoom.id)}},
        {service_id:${JSON.stringify(catalog.imgService.id)},priority:'URGENT',notes:'X-quang ngực thẳng PA',destination_room_id:${JSON.stringify(catalog.imgRoom.id)}}
      ]
    });
    await p('/queue/tickets/'+ticket.id+'/complete');
    return {cds,items:order.items};
  }`)
  await navigate('/doctor/encounters/' + regData.encounter.id)
  await waitText('Nhập nhanh sinh hiệu & Tự động tính BMI')
  await snap('09-doctor-encounter-vitals-bmi-cds')
  await logout()

  // 5. LAB_STAFF WORKSPACE — RICH RESULT ENTRY + PDF ATTACHMENT
  const labItem = consultOrder.items.find(i => i.service_id === catalog.labService.id)
  const imgItem = consultOrder.items.find(i => i.service_id === catalog.imgService.id)
  await login('lab_staff')
  await navigate('/lab/queue'); await waitText('Hàng đợi xét nghiệm')
  await snap('10-lab-queue-rich-inputs')
  await api(`async()=>{
    const p=(u,b)=>api(u,{method:'POST',body:b===undefined?undefined:JSON.stringify(b)});
    await p('/diagnostic-items/${labItem.id}/start');
    await api('/diagnostic-items/${labItem.id}/attachments?title=ket-qua-huyet-hoc.pdf',{method:'POST',headers:{'Content-Type':'application/pdf'},body:new Blob(['%PDF-1.4 LAB'])});
    return p('/diagnostic-items/${labItem.id}/result',{value:'14.8',unit:'G/L',reference_range:'4.0 - 10.0',flag:'HIGH',notes:'Bạch cầu tăng cao gợi ý nhiễm khuẩn cấp'});
  }`)
  report.roles_tested.push('LAB_STAFF')
  await logout()

  // 6. IMAGING_STAFF WORKSPACE — CREATE STUDY, UPLOAD DICOM, AI JOB, HERMES NEED_MORE_DATA -> READY_FOR_REVIEW
  await login('imaging_staff')
  await navigate('/imaging/queue'); await waitText('Hàng đợi chẩn đoán hình ảnh')
  const createdStudy = await api(`async()=>{
    const p=(u,b)=>api(u,{method:'POST',body:b===undefined?undefined:JSON.stringify(b)});
    await p('/diagnostic-items/${imgItem.id}/start');
    return await p('/diagnostic-items/${imgItem.id}/imaging-study');
  }`)
  await navigate('/imaging/queue'); await waitText(createdStudy.code)
  await snap('11-imaging-queue-linked-study')

  // Upload DICOM, ingest, run AI job, and run Hermes (which transitions directly to READY_FOR_REVIEW thanks to auto-populated ClinicalInformation from Encounter!)
  await api(`async()=>{
    const bytes=Uint8Array.from(atob(${JSON.stringify(rawDicom2)}),c=>c.charCodeAt(0));
    await api('/studies/${createdStudy.id}/dicom',{method:'POST',headers:{'Content-Type':'application/dicom'},body:new Blob([bytes])});
    await api('/studies/${createdStudy.id}/ingest',{method:'POST'});
    await api('/studies/${createdStudy.id}/ai-jobs',{method:'POST',body:JSON.stringify({idempotency_key:'final-ai-${suffix}-0001'})});
  }`)
  await until(async () => {
    const st = await api(`async()=>(await api('/studies/${createdStudy.id}')).status`)
    return st === 'AI_COMPLETED'
  }, 'AI_COMPLETED on imaging study')

  await api(`async()=>api('/studies/${createdStudy.id}/hermes-runs',{method:'POST'})`)
  await until(async () => {
    const st = await api(`async()=>(await api('/studies/${createdStudy.id}')).status`)
    return st === 'READY_FOR_REVIEW'
  }, 'Hermes READY_FOR_REVIEW on imaging study')
  const hermesReady = await api(`async()=>api('/studies/${createdStudy.id}/hermes')`)
  report.hermes_verification = {
    encounter_linked_study_id: createdStudy.id,
    encounter_linked_study_code: createdStudy.code,
    encounter_study_hermes_status: 'READY_FOR_REVIEW',
    standalone_study_id: staffHermesStudy.id,
    first_run_missing_data: hermesNeedMore.assessments[0]?.missing_data || [],
    second_run_resolved: hermesResolved.assessments[1]?.missing_data || hermesResolved.assessments[0]?.missing_data || [],
    encounter_cds: consultOrder.cds,
  }
  report.roles_tested.push('IMAGING_STAFF')
  await logout()

  // 7. DOCTOR — REVIEW STUDY, SIGN & RELEASE REPORT (WHICH AUTO-VERIFIES IMAGING ORDER ITEM!), THEN DIAGNOSE & PRESCRIBE
  await login('doctor')
  await navigate('/doctor/studies/' + createdStudy.id)
  await until(async () => { const b = await body(); return b.includes('MÔ PHỎNG') || b.includes('DEVELOPMENT MOCK') || b.includes('Hermes') }, 'Doctor study AI/Hermes panel')
  await snap('12-doctor-study-ai-hermes-panel')

  await api(`async()=>{
    const p=(u,b)=>api(u,{method:'POST',body:b===undefined?undefined:JSON.stringify(b)});
    await p('/studies/${createdStudy.id}/review/start');
    const ai=await api('/studies/${createdStudy.id}/ai');
    const findingId=ai.results[0].findings[0].id;
    await p('/studies/${createdStudy.id}/review/items',{original_finding_id:findingId,action:'ACCEPT'});
    await p('/studies/${createdStudy.id}/review/complete');
    const draft=await p('/studies/${createdStudy.id}/reports',{content:'Kết luận X-quang ngực: Hình ảnh đám mờ đáy phổi phải phù hợp viêm phổi thùy dưới phải.'});
    await p('/reports/'+draft.id+'/sign',{confirmed:true,revision:draft.revision});
    await p('/reports/'+draft.id+'/release',{confirmed:true,revision:draft.revision});
  }`)

  // Reconsult encounter (now in WAITING_RECONSULTATION because both LAB and IMAGING items are VERIFIED!)
  const treatment = await api(`async()=>{
    const p=(u,b)=>api(u,{method:'POST',body:b===undefined?undefined:JSON.stringify(b)});
    const ticket=await p('/queue/rooms/${catalog.clinicRoom.id}/call-next');
    await p('/queue/tickets/'+ticket.id+'/start');
    await p('/encounters/${regData.encounter.id}/diagnosis',{code:'J18.9',name:'Viêm phổi thùy dưới phải',notes:'Đã đối chiếu công thức máu và X-quang ngực'});
    return await p('/encounters/${regData.encounter.id}/treatment',{
      prescriptions:[
        {medication:'Augmentin 1g',dose:'1 viên',frequency:'2 lần/ngày',duration:'7 ngày',quantity:14,strength:'1000mg',form:'Viên nén',route:'Uống',instructions:'Uống sau ăn',notes:''},
        {medication:'Paracetamol 500mg',dose:'1 viên',frequency:'Khi sốt > 38.5C',duration:'3 ngày',quantity:9,strength:'500mg',form:'Viên nén',route:'Uống',instructions:'Cách nhau ít nhất 6 giờ',notes:''}
      ],
      activity_advice:'Nghỉ ngơi, giữ ấm ngực',
      diet_advice:'Uống nhiều nước ấm, ăn thức ăn mềm dễ tiêu',
      follow_up:'Tái khám sau 7 ngày',
      warning_signs:'Khó thở tăng, sốt cao không hạ, tím môi',
      notes:'Đã giải thích phác đồ điều trị'
    });
  }`)
  await navigate('/doctor/encounters/' + regData.encounter.id)
  await waitText('14.8 G/L')
  await waitText(createdStudy.code)
  await snap('13-doctor-encounter-results-and-linked-study')
  report.roles_tested.push('DOCTOR')
  await logout()

  // 8. CASHIER WORKSPACE — VERIFY NO NaN ₫ AND COMPLETE PAYMENT
  await login('cashier')
  await navigate('/cashier/queue'); await waitText('Thanh toán viện phí')
  const cashierText = await body()
  if (cashierText.includes('NaN')) throw new Error('Billing page rendered NaN!')
  await snap('14-cashier-billing-no-nan')
  await api(`async()=>{
    const p=(u,b)=>api(u,{method:'POST',body:b===undefined?undefined:JSON.stringify(b)});
    const rows=await api('/billing/queue');
    const invoice=rows.find(r=>r.id===${JSON.stringify(treatment.invoice.id)});
    if(invoice.location){
      let active=invoice.location;
      for(let i=0;i<30&&active.ticket_status==='WAITING';i++){
        const called=await p('/queue/rooms/'+active.room_id+'/call-next');
        if(called.id===active.ticket_id){active={...active,ticket_status:'CALLED'};break;}
        await p('/queue/tickets/'+called.id+'/skip');
      }
      if(active.ticket_status==='CALLED') await p('/queue/tickets/'+active.ticket_id+'/start');
    }
    return await p('/invoices/'+invoice.id+'/pay',{amount:invoice.total,payment_method:'TRANSFER',reference:'TX-${suffix}',note:'Thanh toán đủ qua QR'});
  }`)
  report.roles_tested.push('CASHIER')
  await logout()

  // 9. PHARMACIST WORKSPACE — CONFIRM LINE ITEMS & DISPENSE
  await login('pharmacist')
  await navigate('/pharmacy/queue'); await waitText('Cấp phát thuốc')
  await snap('15-pharmacist-queue')
  await api(`async()=>{
    const p=u=>api(u,{method:'POST'});
    const rows=await api('/pharmacy/queue');
    const row=rows.find(r=>r.encounter_code===${JSON.stringify(regData.encounter.code)});
    await p('/pharmacy/'+row.id+'/preparing');
    for(const item of row.items) await p('/pharmacy/'+row.id+'/items/'+item.id+'/dispense');
    await p('/pharmacy/'+row.id+'/ready');
    return await p('/pharmacy/'+row.id+'/dispensed');
  }`)
  report.roles_tested.push('PHARMACIST')
  await logout()

  // 10. INPATIENT_STAFF WORKSPACE — ADMISSION, BED ASSIGN, TRANSFER, DISCHARGE
  await login('receptionist')
  const admitEnc = await api(`async()=>{
    const p=(u,b)=>api(u,{method:'POST',body:JSON.stringify(b)});
    const e=await p('/encounters',{patient_id:${JSON.stringify(regData.reg.patient.id)},reason_for_visit:'Tái nhập viện theo dõi nội trú',priority:'EMERGENCY'});
    await p('/encounters/'+e.id+'/intake',{department_id:${JSON.stringify(catalog.clinic.id)},room_id:${JSON.stringify(catalog.clinicRoom.id)},priority:'EMERGENCY'});
    return e;
  }`)
  await logout()

  await login('doctor')
  const admission = await api(`async()=>{
    const p=(u,b)=>api(u,{method:'POST',body:b?JSON.stringify(b):undefined});
    const t=await p('/queue/rooms/${catalog.clinicRoom.id}/call-next');
    await p('/queue/tickets/'+t.id+'/start');
    return await p('/encounters/${admitEnc.id}/admission',{department_id:${JSON.stringify(catalog.ward.id)},reason:'Theo dõi hô hấp nội trú'});
  }`)
  await logout()

  await login('inpatient_staff')
  await navigate('/inpatient/admissions'); await waitText('Tiếp nhận nội trú')
  await snap('16-inpatient-admissions-queue')
  await api(`async()=>{
    const p=(u,b)=>api(u,{method:'POST',body:b?JSON.stringify(b):undefined});
    await p('/admissions/${admission.id}/assign-bed',{bed_id:${JSON.stringify(catalog.bed1.id)}});
    await p('/admissions/${admission.id}/transfer-bed',{bed_id:${JSON.stringify(catalog.bed2.id)}});
    return await p('/admissions/${admission.id}/discharge');
  }`)
  report.roles_tested.push('INPATIENT_STAFF')
  await logout()

  // 11. PATIENT WORKSPACE — TODAY, EXPANDED VISITS, STUDIES, RELEASED REPORTS
  await login('patient1')
  await navigate('/patient/today'); await waitText('Hôm nay tôi cần làm gì?')
  await snap('17-patient-today')
  await navigate('/patient/visits'); await waitText('Lịch sử khám')
  await evaluate(`Array.from(document.querySelectorAll('button')).find(b=>b.textContent.includes('Xem chi tiết'))?.click()`)
  await pause(800)
  await snap('18-patient-visits-expanded-detail')
  await navigate('/patient/reports'); await waitText('Kết quả đã phát hành')
  await snap('19-patient-released-reports')
  report.roles_tested.push('PATIENT')
  await logout()

  // 12. RESPONSIVE VIEWPORT VERIFICATION ACROSS 360px, 390px, 768px, 1024px, 1440px, 1920px
  const viewports = [
    [360, 800, true],
    [390, 844, true],
    [768, 1024, false],
    [1024, 768, false],
    [1440, 900, false],
    [1920, 1080, false],
  ]
  await login('doctor')
  await navigate('/doctor/encounters/' + regData.encounter.id)
  await waitText('Khám lâm sàng')
  for (const [width, height, mobile] of viewports) {
    await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile })
    await pause(500)
    const metrics = await evaluate(`({
      width: ${width},
      height: ${height},
      scrollWidth: document.documentElement.scrollWidth,
      clientWidth: document.documentElement.clientWidth,
      noHorizontalOverflow: document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1
    })`)
    if (!metrics.noHorizontalOverflow) {
      throw new Error(`Horizontal overflow at ${width}px: scrollWidth=${metrics.scrollWidth} > clientWidth=${metrics.clientWidth}`)
    }
    report.responsive_viewports.push(metrics)
    if (width === 390 || width === 768 || width === 1920) {
      await snap(`20-responsive-doctor-${width}px`)
    }
  }
  await logout()

  if (errors.length) throw new Error('Browser runtime exceptions: ' + JSON.stringify(errors))

  await writeFile('verification/final-system-completion/EVIDENCE/verification-summary.json', JSON.stringify(report, null, 2))
  console.log('FINAL_SYSTEM_COMPLETION_BROWSER_E2E PASS')
  console.log(JSON.stringify({
    roles_tested: report.roles_tested,
    hermes_runs: report.hermes_verification.runs_count,
    responsive_viewports: report.responsive_viewports.map(v => `${v.width}px:OK`),
    screenshots_count: report.screenshots.length,
  }))
} finally {
  if (ws?.readyState === 1) ws.send(JSON.stringify({ id: ++id, method: 'Browser.close' }))
  await pause(400)
  ws?.close()
  chrome.kill()
}

