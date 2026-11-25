/**
 * 100% Pure-UI Playwright End-to-End Bug Hunter & Workflow Verifier
 * ZERO API shortcuts: every action is performed via real Chromium clicks, fills, selects, file uploads, and dialogs.
 */
import { chromium } from 'playwright-core'
import { readdirSync, statSync } from 'node:fs'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { join, resolve } from 'node:path'

const REPO_ROOT = process.env.REPO_ROOT || resolve(process.cwd(), '../..')
const BASE_URL = process.env.BASE_URL || 'http://localhost:5173'
const CHROME_PATH = process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe'
const SHOT_DIR = process.env.SHOT_DIR || resolve(process.cwd(), '.pw-shots')

async function loadSeedPassword() {
  if (process.env.DEV_SEED_PASSWORD) return process.env.DEV_SEED_PASSWORD
  const raw = await readFile(join(REPO_ROOT, '.env'), 'utf8')
  for (const line of raw.split(/\r?\n/)) {
    const t = line.trim()
    if (t.startsWith('DEV_SEED_PASSWORD=')) {
      return t.slice('DEV_SEED_PASSWORD='.length).trim().replace(/^['"]|['"]$/g, '')
    }
  }
  throw new Error('DEV_SEED_PASSWORD not found')
}

async function selectMuiOption(page, labelRegex, optionRegex) {
  const combobox = page.getByLabel(labelRegex).first()
  await combobox.click()
  const listbox = page.getByRole('listbox')
  await listbox.waitFor({ state: 'visible', timeout: 8000 })
  const allOptions = await listbox.getByRole('option').allTextContents()
  const opt = listbox.getByRole('option', { name: optionRegex }).first()
  await opt.click()
  await listbox.waitFor({ state: 'hidden', timeout: 5000 }).catch(() => {})
  return allOptions
}

async function inspectMuiOptions(page, labelRegex, scope = page) {
  const combobox = scope.getByLabel(labelRegex).first()
  await combobox.click()
  const listbox = page.getByRole('listbox')
  await listbox.waitFor({ state: 'visible', timeout: 8000 })
  const options = await listbox.getByRole('option').allTextContents()
  await page.keyboard.press('Escape')
  await listbox.waitFor({ state: 'hidden', timeout: 5000 }).catch(() => {})
  return options
}

async function loginUI(page, identity, password) {
  await page.goto(`${BASE_URL}/login`, { waitUntil: 'networkidle' })
  await page.evaluate(() => localStorage.setItem('medvision.language', 'vi'))
  await page.goto(`${BASE_URL}/login`, { waitUntil: 'networkidle' })
  await page.locator('input[autocomplete="username"]').fill(identity)
  await page.locator('input[type="password"]').fill(password)
  await page.locator('button[type="submit"]').click()
  await page.waitForURL(url => !url.pathname.startsWith('/login'), { timeout: 15000 })
  await page.waitForTimeout(400)
}

async function logoutUI(page) {
  const btn = page.getByRole('button', { name: /Đăng xuất|Sign out/i })
  if (await btn.isVisible().catch(() => false)) {
    await btn.click()
    await page.waitForURL('**/login', { timeout: 10000 })
  } else {
    await page.context().clearCookies()
    await page.goto(`${BASE_URL}/login`, { waitUntil: 'networkidle' })
  }
}

const findings = []
const consoleErrors = []
const httpErrors = []

function recordBug(id, severity, area, detail) {
  console.log(`[BUG FOUND] [${severity}] ${id} (${area}): ${detail}`)
  findings.push({ id, severity, area, detail })
}

await mkdir(SHOT_DIR, { recursive: true })
const PW = await loadSeedPassword()
const suffix = String(Date.now()).slice(-6)
const testPhone = '0968' + suffix
const testCccd = '048096' + suffix
const testPatientName = `Trần Thực Nghiệm UI ${suffix}`

function walkDcm(dir) {
  const out = []
  for (const name of readdirSync(dir)) {
    const full = join(dir, name)
    if (statSync(full).isDirectory()) out.push(...walkDcm(full))
    else if (name.endsWith('.dcm')) out.push(full)
  }
  return out
}
const dcmFiles = walkDcm(join(REPO_ROOT, 'test_data', 'dicom'))

const browser = await chromium.launch({ executablePath: CHROME_PATH, headless: true })

try {
  const context = await browser.newContext({ viewport: { width: 1440, height: 920 } })
  const page = await context.newPage()

  page.on('pageerror', err => consoleErrors.push(err.message))
  page.on('response', resp => {
    if (resp.status() >= 500) {
      httpErrors.push({ status: resp.status(), url: resp.url(), method: resp.request().method() })
      console.log(`[HTTP 500+] ${resp.request().method()} ${resp.url()} -> ${resp.status()}`)
    }
  })
  page.on('dialog', dialog => dialog.accept())

  console.log('[STEP 1] Testing Public Homepage & News Cards via UI...')
  await page.goto(`${BASE_URL}/`, { waitUntil: 'networkidle' })
  await page.evaluate(() => localStorage.setItem('medvision.language', 'vi'))
  await page.reload({ waitUntil: 'networkidle' })

  const newsSection = page.locator('#news')
  const firstNewsLink = newsSection.getByRole('link', { name: /Xem chi tiết/i }).first()
  const firstNewsHref = await firstNewsLink.getAttribute('href')
  await firstNewsLink.click()
  await page.waitForLoadState('networkidle')
  const postBodyText = await page.locator('body').innerText()
  if (/không tồn tại hoặc chưa được phát hành|unavailable or has expired/i.test(postBodyText)) {
    recordBug('BUG-UI-HOME-NEWS-404', 'HIGH', 'PublicHomePage / PublicPostPage', `Featured news ${firstNewsHref} returned 404`)
  }

  console.log('[STEP 2] Testing Cashier login & Homepage "Bàn làm việc" button...')
  await loginUI(page, 'cashier@example.com', PW)
  await page.locator('header a[href="/"]').first().click()
  await page.waitForLoadState('networkidle')
  const workspaceBtn = page.getByRole('link', { name: /Bàn làm việc|Workspace/i }).first()
  if (await workspaceBtn.isVisible().catch(() => false)) {
    await workspaceBtn.click()
    await page.waitForTimeout(500)
    const afterClickText = await page.locator('main').innerText().catch(() => '')
    if (page.url().includes('/staff/dashboard') || /không có quyền|not have access/i.test(afterClickText)) {
      recordBug('BUG-UI-HOME-WORKSPACE-BTN', 'HIGH', 'PublicHomePage.tsx', 'Workspace button redirected Cashier to forbidden route')
    }
  }
  await logoutUI(page)

  console.log('[STEP 3] Testing Receptionist 7-Step Wizard via pure UI...')
  await loginUI(page, 'receptionist@example.com', PW)
  await page.getByRole('button', { name: 'Đây là bệnh nhân mới' }).click()
  await page.getByRole('button', { name: 'Tiếp tục' }).click()
  await page.getByLabel(/Họ và tên/i).fill(testPatientName)
  await page.getByLabel(/Ngày sinh/i).fill('1996-05-15')
  await selectMuiOption(page, /Giới tính/i, /^Nữ$/i)
  await page.getByLabel(/^Điện thoại$/i).fill(testPhone)
  await page.getByLabel(/^CCCD$/i).fill(testCccd)
  await page.getByLabel(/Địa chỉ/i).fill('123 Nguyễn Lương Bằng, Liên Chiểu, Đà Nẵng')
  await page.getByRole('button', { name: 'Tiếp tục' }).click()
  await page.getByLabel(/Mã BHYT/i).fill('DN4480960' + suffix)
  await page.getByRole('button', { name: 'Tiếp tục' }).click()
  await page.getByLabel(/Lý do đến khám/i).fill('Ho đờm kèm đau ngực phải 4 ngày')
  await selectMuiOption(page, /Mức ưu tiên/i, /^Cấp cứu$/i)
  await page.getByRole('button', { name: 'Tiếp tục' }).click()
  await page.getByLabel(/Triệu chứng ban đầu/i).fill('Ho đờm vàng, sốt nhẹ về chiều, tức ngực phải khi hít sâu')
  await page.getByLabel(/Thời gian xuất hiện/i).fill('4 ngày')
  await page.getByRole('button', { name: 'Tiếp tục' }).click()

  const wizardDepts = await inspectMuiOptions(page, /^Khoa$/i)
  if (wizardDepts.some(d => /Xét nghiệm|Chẩn đoán hình ảnh|Thu ngân|Nhà thuốc|Nội trú/i.test(d))) {
    recordBug('BUG-UI-WIZARD-DEPT-FILTER', 'HIGH', 'ReceptionWizard.tsx', `Non-consultation depts exposed: ${wizardDepts.join(', ')}`)
  }
  await selectMuiOption(page, /^Khoa$/i, /Khoa Khám bệnh/i)
  await selectMuiOption(page, /^Phòng$/i, /K01/i)
  await page.getByRole('button', { name: 'Tiếp tục' }).click()
  await page.getByLabel(/Tôi đã đối chiếu thông tin với bệnh nhân/i).check()
  await page.getByRole('button', { name: 'Xác nhận và hoàn tất đầu vào' }).click()
  await page.getByText('Đã hoàn tất tiếp nhận').waitFor({ timeout: 15000 })

  const successBox = await page.locator('main').innerText()
  const newPatientUsername = successBox.match(/Tên đăng nhập:\s*([^\s\n]+)/)?.[1] || ''
  const newPatientTempPass = successBox.match(/Mật khẩu tạm:\s*([^\s\n]+)/)?.[1] || ''

  await page.getByRole('link', { name: /Tra cứu người bệnh|Bệnh nhân/i }).click()
  await page.getByLabel(/Tìm theo mã người bệnh/i).fill(testPatientName)
  await page.getByRole('button', { name: 'Xem thông tin' }).first().click()
  await page.getByText('CCCD (ĐÃ MÃ HÓA)').waitFor({ timeout: 8000 })
  await logoutUI(page)

  console.log('[STEP 4] Testing STAFF read-only lobby guidance UI...')
  await loginUI(page, 'staff@example.com', PW)
  await page.getByText('Bàn Hướng Dẫn & Điều Phối Sảnh').waitFor({ timeout: 10000 })
  await page.getByRole('link', { name: /Xem bảng hàng đợi các phòng/i }).click()
  await selectMuiOption(page, /Chọn phòng làm việc/i, /K01/i)
  await page.getByText(testPatientName).waitFor({ timeout: 10000 })
  const staffQueueBtns = await page.locator('main button').allTextContents()
  if (staffQueueBtns.some(b => /Gọi bệnh nhân|Bắt đầu|Bỏ qua|Chuyển phòng/i.test(b))) {
    recordBug('BUG-UI-STAFF-QUEUE-BTNS', 'CRITICAL', 'HospitalPages.tsx', `STAFF saw queue write buttons: ${staffQueueBtns.join(', ')}`)
  }
  await logoutUI(page)

  console.log('[STEP 5] Doctor calls patient on /doctor/queue, then checking Receptionist /reception/queue...')
  await loginUI(page, 'doctor@example.com', PW)
  await selectMuiOption(page, /Chọn phòng làm việc/i, /K01/i)
  await page.getByRole('button', { name: 'Gọi bệnh nhân tiếp theo' }).click()
  await page.getByRole('button', { name: 'Bắt đầu khám' }).first().waitFor({ timeout: 10000 })
  await page.getByRole('button', { name: 'Chuyển phòng' }).first().click()
  const transferRoomOpts = await inspectMuiOptions(page, /Phòng nhận điều phối/i)
  if (transferRoomOpts.some(r => /XN01|CĐHA01|TN01|NT01|NT-A/i.test(r))) {
    recordBug('BUG-UI-QUEUE-TRANSFER-FILTER', 'MEDIUM', 'HospitalPages.tsx', `Incompatible transfer rooms: ${transferRoomOpts.join(', ')}`)
  }
  await logoutUI(page)

  await loginUI(page, 'receptionist@example.com', PW)
  await page.goto(`${BASE_URL}/reception/queue`, { waitUntil: 'networkidle' })
  await selectMuiOption(page, /Chọn phòng làm việc/i, /K01/i)
  await page.waitForTimeout(600)
  if (await page.getByRole('button', { name: 'Bắt đầu khám' }).first().isVisible().catch(() => false)) {
    recordBug('BUG-UI-RECEPTION-START-EXAM-403', 'HIGH', 'HospitalPages.tsx', 'Receptionist sees forbidden Start Exam button')
  }
  await logoutUI(page)

  console.log('[STEP 6] Doctor starts consultation & fills clinical exam + orders via UI...')
  await loginUI(page, 'doctor@example.com', PW)
  await selectMuiOption(page, /Chọn phòng làm việc/i, /K01/i)
  const targetCard = page.locator('.MuiCard-root').filter({ hasText: testPatientName }).first()
  await targetCard.getByRole('button', { name: 'Bắt đầu khám' }).click()
  await targetCard.getByRole('button', { name: 'Hoàn thành lượt' }).waitFor({ timeout: 10000 })
  await targetCard.getByRole('link', { name: 'Mở hồ sơ khám' }).click()
  await page.waitForURL('**/doctor/encounters/**', { timeout: 10000 })

  await page.getByLabel('Thêm tiền sử bệnh nền').fill('Dị ứng thời tiết lạnh')
  await page.getByRole('button', { name: 'Thêm tiền sử' }).click()
  await page.getByText(/Dị ứng thời tiết lạnh/i).waitFor({ timeout: 8000 })

  await page.getByLabel('Tên thuốc đang dùng').fill('Cetirizine')
  await page.getByLabel('Liều dùng').fill('10mg tối')
  await page.getByRole('button', { name: 'Thêm thuốc' }).first().click()
  await page.getByText(/Cetirizine/i).waitFor({ timeout: 8000 })

  await page.getByLabel('Mạch (l/p)').fill('84')
  await page.getByLabel('Nhiệt độ (°C)').fill('38.2')
  await page.getByLabel('Huyết áp (mmHg)').fill('120/78')
  await page.getByLabel('SpO2 (%)').fill('97')
  await page.getByLabel('Chiều cao (cm)').fill('165')
  await page.getByLabel('Cân nặng (kg)').fill('58')
  await page.getByText(/BMI:\s*21\.3\s*kg\/m²/i).waitFor({ timeout: 5000 })
  await selectMuiOption(page, /Hệ cơ quan/i, /Hô hấp/i)
  await page.getByLabel('Khám thực thể').fill('Rì rào phế nang giảm nhẹ đáy phổi phải, tim đều.')
  await page.getByRole('button', { name: 'Lưu thông tin khám' }).click()
  await page.waitForTimeout(600)

  await page.getByLabel(/GLU · Đường huyết/i).check()
  const labRoomSelects = await inspectMuiOptions(page, /Phòng thực hiện/i)
  if (labRoomSelects.some(r => /CĐHA01/i.test(r))) {
    recordBug('BUG-UI-ORDER-ROOM-MISMATCH', 'MEDIUM', 'DiagnosticOrderBuilder.tsx', `Mismatched rooms: ${labRoomSelects.join(', ')}`)
  }
  await page.getByLabel(/CXR · X-quang ngực thẳng/i).check()

  const admDeptOpts = await inspectMuiOptions(page, /Khoa nội trú tiếp nhận/i)
  if (admDeptOpts.some(d => /Khoa Khám bệnh/i.test(d))) {
    recordBug('BUG-UI-ADMISSION-GENERAL-DEPT', 'MEDIUM', 'DoctorEncounterPage.tsx', 'Admission dropdown offered General Dept')
  }

  await page.getByRole('button', { name: 'Gửi chỉ định đã duyệt' }).click()
  await page.waitForTimeout(800)
  await logoutUI(page)

  console.log('[STEP 7] Lab Staff completes GLU order + PDF upload via UI...')
  await loginUI(page, 'lab_staff@example.com', PW)
  const labCard = page.locator('.MuiCard-root').filter({ hasText: testPatientName }).first()
  await labCard.getByRole('button', { name: 'Bắt đầu thực hiện' }).click()
  await labCard.getByLabel('Giá trị kết quả xét nghiệm').waitFor({ timeout: 10000 })
  const pdfPath = join(SHOT_DIR, 'sample-lab.pdf')
  await writeFile(pdfPath, '%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n')
  const labFileInput = labCard.locator('input[type="file"]').first()
  if ((await labFileInput.count()) > 0) {
    await labFileInput.setInputFiles(pdfPath)
    await labCard.getByRole('button', { name: 'Tải tệp lên hồ sơ' }).click()
    await labCard.getByRole('button', { name: /Tải xuống sample-lab\.pdf/i }).waitFor({ timeout: 10000 })
  }
  await labCard.getByLabel('Giá trị kết quả xét nghiệm').fill('5.6')
  await labCard.getByLabel(/Ghi chú kỹ thuật viên/i).fill('Mẫu huyết tương đạt chuẩn')
  await labCard.getByRole('button', { name: 'Xác nhận kết quả' }).click()
  await labCard.getByText('5.6').waitFor({ timeout: 10000 })
  await page.locator('.MuiChip-root', { hasText: 'Đã hoàn tất' }).first().click()
  await page.locator('.MuiCard-root').filter({ hasText: testPatientName }).first().getByText('5.6').waitFor({ timeout: 8000 })
  await logoutUI(page)

  console.log('[STEP 8] Imaging Staff checks /staff/patients & runs DICOM + AI + Hermes via UI...')
  await loginUI(page, 'imaging_staff@example.com', PW)
  await page.goto(`${BASE_URL}/staff/patients`, { waitUntil: 'networkidle' })
  if (await page.getByRole('button', { name: /Tạo người bệnh|New patient/i }).first().isVisible().catch(() => false)) {
    recordBug('BUG-UI-IMAGING-NEW-PATIENT-403', 'MEDIUM', 'PatientsPage.tsx', 'Imaging Staff saw Create Patient button')
  }
  await page.goto(`${BASE_URL}/imaging/queue`, { waitUntil: 'networkidle' })
  const imgCard = page.locator('.MuiCard-root').filter({ hasText: testPatientName }).first()
  await imgCard.getByRole('button', { name: 'Tạo ca ảnh DICOM' }).click()
  await imgCard.getByRole('link', { name: 'Tải DICOM & Nhập thông tin' }).waitFor({ timeout: 10000 })
  await imgCard.getByRole('link', { name: 'Tải DICOM & Nhập thông tin' }).click()
  await page.waitForURL('**/staff/studies/**/setup', { timeout: 10000 })
  await page.getByRole('button', { name: /Lưu thông tin lâm sàng|Save clinical/i }).click()
  await page.getByRole('button', { name: /Tiếp tục đến DICOM|Continue to DICOM/i }).click()

  const dcmInput = page.locator('input[type="file"][accept*=".dcm"]')
  let uploadedOk = false
  for (const candidateDcm of dcmFiles) {
    await dcmInput.setInputFiles(candidateDcm)
    await page.waitForTimeout(1200)
    const bodyTxt = await page.locator('main').innerText()
    if (!/CONFLICT|unique|violated|thất bại/i.test(bodyTxt) && /384 × 384|Tải lên thành công/i.test(bodyTxt)) {
      uploadedOk = true
      break
    }
  }
  if (!uploadedOk) throw new Error('Could not upload an unused real DICOM file via UI')

  await page.getByRole('button', { name: /Hoàn tất nhập ảnh|Finish/i }).click()
  await page.getByText(/Đã nhập ảnh|completed/i).waitFor({ timeout: 10000 })
  await page.getByRole('link', { name: /Mở chi tiết ca khám|Open study/i }).click()
  await page.waitForURL('**/staff/studies/**', { timeout: 10000 })
  const studyId = page.url().split('/studies/')[1].split('/')[0]

  await page.getByRole('button', { name: /Yêu cầu AI phân tích|Request AI/i }).click()
  await page.getByRole('button', { name: /Yêu cầu Hermes đánh giá|Request Hermes/i }).waitFor({ timeout: 35000 })
  await page.getByRole('button', { name: /Yêu cầu Hermes đánh giá|Request Hermes/i }).click()
  await page.waitForFunction(
    () => /Sẵn sàng|Cần bổ sung|Ready for review|Need more data|Bản nháp:/i.test(document.body.innerText),
    null,
    { timeout: 35000 }
  )
  await page.getByRole('link', { name: /Mở trình xem ảnh|Open viewer/i }).click()
  await page.waitForURL('**/viewer', { timeout: 10000 })
  await page.waitForFunction(() => {
    const btn = Array.from(document.querySelectorAll('button')).find(b => /Đảo màu|Invert/i.test(b.textContent || ''))
    return btn && !btn.disabled
  }, null, { timeout: 15000 })
  await page.getByRole('button', { name: /Đảo màu|Invert/i }).click()
  await page.getByRole('button', { name: /Phóng to|Zoom in/i }).click()
  await logoutUI(page)

  console.log('[STEP 9] Doctor claims review, adds finding, signs & releases report via UI...')
  await loginUI(page, 'doctor@example.com', PW)
  await page.goto(`${BASE_URL}/doctor/studies/${studyId}`, { waitUntil: 'networkidle' })
  await page.getByRole('button', { name: /Nhận ca và bắt đầu đánh giá|Claim/i }).click()
  await page.getByRole('button', { name: /Hoàn tất đánh giá|Complete review/i }).waitFor({ timeout: 10000 })
  const recordActionBtn = page.getByRole('button', { name: /Ghi nhận quyết định|Record action/i }).first()
  if (await recordActionBtn.isVisible().catch(() => false)) {
    await recordActionBtn.click()
    await page.waitForTimeout(400)
  }
  await page.getByRole('button', { name: /Hoàn tất đánh giá|Complete review/i }).click()
  await page.waitForTimeout(800)

  const reportBox = page.getByLabel(/Báo cáo của bác sĩ|Doctor report/i)
  await reportBox.waitFor({ timeout: 10000 })
  await reportBox.fill('KẾT LUẬN X-QUANG NGỰC (PLAYWRIGHT UI): Theo dõi đám mờ nhẹ đáy phổi phải, bóng tim bình thường.')
  await page.getByRole('button', { name: /Lưu nháp|Save draft/i }).click()
  await page.getByText(/Đã lưu nháp báo cáo/i).waitFor({ timeout: 10000 })
  await page.getByRole('button', { name: /Ký duyệt báo cáo|Sign/i }).click()
  await page.getByRole('dialog').getByRole('button', { name: /Xác nhận/i }).click()
  await page.waitForTimeout(800)
  await page.getByRole('button', { name: /Phát hành cho bệnh nhân|Release/i }).click()
  await page.getByRole('dialog').getByRole('button', { name: /Xác nhận/i }).click()
  await page.waitForTimeout(1000)

  console.log('[STEP 10] Doctor recalls patient for reconsultation, diagnoses & prescribes via UI...')
  await page.goto(`${BASE_URL}/doctor/queue`, { waitUntil: 'networkidle' })
  await selectMuiOption(page, /Chọn phòng làm việc/i, /K01/i)
  const reCard = page.locator('.MuiCard-root').filter({ hasText: testPatientName }).first()
  for (let i = 0; i < 8; i++) {
    if (await reCard.getByRole('button', { name: 'Bắt đầu khám' }).isVisible().catch(() => false)) break
    await page.getByRole('button', { name: 'Gọi bệnh nhân tiếp theo' }).click()
    await page.waitForTimeout(500)
  }
  await reCard.getByRole('button', { name: 'Bắt đầu khám' }).click()
  await page.waitForTimeout(500)
  await reCard.getByRole('link', { name: 'Mở hồ sơ khám' }).click()
  await page.waitForURL('**/doctor/encounters/**', { timeout: 10000 })

  const resultsSectionText = await page.locator('#section-results').innerText()
  if (resultsSectionText.includes('Báo cáo v1 ()')) {
    recordBug('BUG-UI-REPORT-BADGE-EMPTY', 'MEDIUM', 'DoctorEncounterPage.tsx', 'Report badge rendered empty parentheses')
  }

  await page.getByLabel(/Mã ICD-10/i).fill('J18.9')
  await page.getByLabel('Chẩn đoán xác định').fill('Viêm phổi thùy dưới phải mức độ nhẹ')
  await page.getByRole('button', { name: 'Xác nhận Chẩn đoán' }).click()
  await page.waitForTimeout(700)

  const rxSection = page.locator('#section-prescription')
  await rxSection.getByLabel('Tên thuốc').first().fill('Amoxicillin/Clavulanate')
  await rxSection.getByLabel('Hàm lượng').first().fill('875/125mg')
  await rxSection.getByLabel('Liều mỗi lần').first().fill('1 viên')
  await rxSection.getByLabel('Số lần mỗi ngày').first().fill('2 lần/ngày')
  await rxSection.getByLabel('Số ngày').first().fill('7 ngày')
  await rxSection.getByLabel('Số lượng').first().fill('14')
  await rxSection.getByLabel('Sinh hoạt và chăm sóc tại nhà').fill('Nghỉ ngơi, uống đủ nước ấm')
  await rxSection.getByRole('button', { name: 'Hoàn tất điều trị ngoại trú và chuyển thanh toán' }).click()
  await page.waitForTimeout(800)
  await logoutUI(page)

  console.log('[STEP 11] Cashier processes invoice payment via UI...')
  await loginUI(page, 'cashier@example.com', PW)
  for (let i = 0; i < 10; i++) {
    const invCard = page.locator('.MuiCard-root').filter({ hasText: testPatientName }).first()
    if (await invCard.getByRole('button', { name: 'Xác nhận thanh toán' }).isVisible().catch(() => false)) break
    if (await invCard.getByRole('button', { name: 'Bắt đầu tiếp nhận thanh toán' }).isVisible().catch(() => false)) {
      await invCard.getByRole('button', { name: 'Bắt đầu tiếp nhận thanh toán' }).click()
      await page.waitForTimeout(500)
      break
    }
    const callBtn = invCard.getByRole('button', { name: 'Gọi bệnh nhân tiếp theo' })
    if (await callBtn.isVisible().catch(() => false)) {
      await callBtn.click()
      await page.waitForTimeout(500)
    }
  }
  const myInvCard = page.locator('.MuiCard-root').filter({ hasText: testPatientName }).first()
  await myInvCard.getByLabel(/Mã giao dịch/i).fill('POS-PW-' + suffix)
  await myInvCard.getByRole('button', { name: 'Xác nhận thanh toán' }).click()
  await page.waitForTimeout(800)
  await logoutUI(page)

  console.log('[STEP 12] Pharmacist prepares & dispenses prescription via UI...')
  await loginUI(page, 'pharmacist@example.com', PW)
  const pharmCard = page.locator('.MuiCard-root').filter({ hasText: testPatientName }).first()
  await pharmCard.getByRole('button', { name: 'Bắt đầu soạn thuốc' }).click()
  await pharmCard.getByRole('button', { name: 'Xác nhận thuốc' }).first().waitFor({ timeout: 10000 })
  await pharmCard.getByRole('button', { name: 'Xác nhận thuốc' }).first().click()
  await page.waitForTimeout(400)
  await pharmCard.getByRole('button', { name: 'Đánh dấu sẵn sàng' }).click()
  await page.waitForTimeout(400)
  await pharmCard.getByRole('button', { name: 'Xác nhận đã cấp thuốc' }).click()
  await page.waitForTimeout(700)
  await logoutUI(page)

  console.log('[STEP 13] New Patient logs in, changes temporary password & expands visit details via UI...')
  await loginUI(page, newPatientUsername, newPatientTempPass)
  await page.waitForURL('**/change-password', { timeout: 10000 })
  const pwInputs = page.locator('input[type="password"]')
  const pwCount = await pwInputs.count()
  const newPass = 'PatientUI-NewPass-2026!'
  await pwInputs.nth(0).fill(newPatientTempPass)
  await pwInputs.nth(1).fill(newPass)
  if (pwCount >= 3) await pwInputs.nth(2).fill(newPass)
  await page.locator('button[type="submit"]').click()
  await page.waitForTimeout(1000)
  if (page.url().includes('/login')) {
    await loginUI(page, newPatientUsername, newPass)
  }
  await page.goto(`${BASE_URL}/patient/visits`, { waitUntil: 'networkidle' })
  await page.getByRole('button', { name: 'Xem chi tiết & Đơn thuốc' }).first().click()
  await page.waitForTimeout(1200)
  if (httpErrors.some(e => e.url.includes('/api/v1/encounters/'))) {
    recordBug('BUG-API-PATIENT-VISIT-500', 'CRITICAL', 'hospital/routes.py', 'GET /encounters/{id} crashed 500')
  }
  await page.goto(`${BASE_URL}/patient/reports`, { waitUntil: 'networkidle' })
  await logoutUI(page)

  console.log('[STEP 14] Testing Inpatient Admission -> Bed Assign -> Transfer -> Discharge via pure UI...')
  await loginUI(page, 'receptionist@example.com', PW)
  await page.getByLabel(/Mã bệnh nhân, họ tên/i).fill(testPatientName)
  await page.getByRole('button', { name: new RegExp(testPatientName, 'i') }).first().click()
  await page.getByRole('button', { name: 'Tiếp tục' }).click()
  await page.getByRole('button', { name: 'Tiếp tục' }).click()
  await page.getByRole('button', { name: 'Tiếp tục' }).click()
  await page.getByLabel(/Lý do đến khám/i).fill('Khó thở tăng cần nhập viện theo dõi')
  await selectMuiOption(page, /Mức ưu tiên/i, /^Cấp cứu$/i)
  await page.getByRole('button', { name: 'Tiếp tục' }).click()
  await page.getByLabel(/Triệu chứng ban đầu/i).fill('Khó thở khi nằm, ho nhiều')
  await page.getByRole('button', { name: 'Tiếp tục' }).click()
  await selectMuiOption(page, /^Khoa$/i, /Khoa Khám bệnh/i)
  await selectMuiOption(page, /^Phòng$/i, /K01/i)
  await page.getByRole('button', { name: 'Tiếp tục' }).click()
  await page.getByLabel(/Tôi đã đối chiếu thông tin với bệnh nhân/i).check()
  await page.getByRole('button', { name: 'Xác nhận và hoàn tất đầu vào' }).click()
  await page.getByText('Đã hoàn tất tiếp nhận').waitFor({ timeout: 15000 })
  await logoutUI(page)

  await loginUI(page, 'doctor@example.com', PW)
  await selectMuiOption(page, /Chọn phòng làm việc/i, /K01/i)
  const admTicketCard = page.locator('.MuiCard-root').filter({ hasText: testPatientName }).first()
  for (let i = 0; i < 8; i++) {
    if (await admTicketCard.getByRole('button', { name: 'Bắt đầu khám' }).isVisible().catch(() => false)) break
    await page.getByRole('button', { name: 'Gọi bệnh nhân tiếp theo' }).click()
    await page.waitForTimeout(500)
  }
  await admTicketCard.getByRole('button', { name: 'Bắt đầu khám' }).click()
  await page.waitForTimeout(500)
  await admTicketCard.getByRole('link', { name: 'Mở hồ sơ khám' }).click()
  await page.waitForURL('**/doctor/encounters/**', { timeout: 10000 })
  await selectMuiOption(page, /Khoa nội trú tiếp nhận/i, /^Khoa Nội trú$/i)
  await page.getByLabel('Lý do nhập viện').fill('Theo dõi suy hô hấp nhẹ tại khoa Nội trú')
  await page.getByRole('button', { name: 'Xác nhận Chuyển Nội Trú' }).click()
  await page.waitForTimeout(800)
  await logoutUI(page)

  await loginUI(page, 'inpatient_staff@example.com', PW)
  const inpCard = page.locator('.MuiCard-root').filter({ hasText: testPatientName }).first()
  await inpCard.getByRole('button', { name: /Giường/i }).first().click()
  await inpCard.getByRole('button', { name: 'Xác nhận xuất viện' }).waitFor({ timeout: 10000 })
  const transferBedBtn = inpCard.getByRole('button', { name: /Giường/i }).first()
  if (await transferBedBtn.isVisible().catch(() => false)) {
    await transferBedBtn.click()
    await page.waitForTimeout(600)
  }
  await inpCard.getByRole('button', { name: 'Xác nhận xuất viện' }).click()
  await page.waitForTimeout(800)
  await logoutUI(page)

  console.log('[STEP 15] Testing Admin Roles, Public Content News Publish & Homepage #news via pure UI...')
  await loginUI(page, 'admin@example.com', PW)
  await page.goto(`${BASE_URL}/admin/roles`, { waitUntil: 'networkidle' })
  await page.getByText('ADMIN').first().waitFor({ timeout: 10000 })

  await page.goto(`${BASE_URL}/admin/public-content`, { waitUntil: 'networkidle' })
  const newsSlug = `ban-tin-pw-${suffix}`
  const newsTitle = `Bản tin kiểm thử Playwright ${suffix}`
  await page.getByLabel(/Đường dẫn \(slug\)/i).fill(newsSlug)
  await page.getByLabel('Tiêu đề (VI)').fill(newsTitle)
  await page.getByLabel('Tóm tắt (VI)').fill('Tóm tắt bản tin xuất bản từ giao diện quản trị.')
  await page.getByLabel('Nội dung (VI)').fill('Nội dung chi tiết bản tin y khoa kiểm thử từ Playwright.')
  await page.getByRole('button', { name: 'Lưu bản nháp' }).click()
  const postCard = page.locator('.MuiCard-root').filter({ hasText: newsTitle }).first()
  await postCard.getByRole('button', { name: 'Xuất bản' }).waitFor({ timeout: 10000 })
  await postCard.getByRole('button', { name: 'Xuất bản' }).click()
  await postCard.getByText('Đã xuất bản').waitFor({ timeout: 10000 })
  await logoutUI(page)

  await page.goto(`${BASE_URL}/`, { waitUntil: 'networkidle' })
  await page.locator('#news').getByText(newsTitle).waitFor({ timeout: 10000 })
  await page.goto(`${BASE_URL}/news/${newsSlug}`, { waitUntil: 'networkidle' })
  await page.getByText('Nội dung chi tiết bản tin y khoa kiểm thử từ Playwright.').waitFor({ timeout: 10000 })

  if (consoleErrors.length > 0 || httpErrors.length > 0 || findings.length > 0) {
    process.exitCode = 1
  } else {
    console.log('[ALL 15 PURE-UI PLAYWRIGHT STAGES PASSED WITH ZERO BUGS, ZERO JS ERRORS, ZERO 500 ERRORS!]')
  }
} finally {
  await browser.close()
}
