// Check the already-created synthetic E2 study in the real doctor/patient UI.
import { spawn } from 'node:child_process'
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const pause = ms => new Promise(resolve => setTimeout(resolve, ms))
const runHermes = process.argv.includes('--run-hermes')
if (runHermes && process.env.MEDVISION_HERMES_RUN_AUTHORIZED !== 'RUN') {
  throw new Error('Explicit RUN authorization required for live Hermes')
}
async function until(fn, label, timeout = 45000) {
  const deadline = Date.now() + timeout
  while (Date.now() < deadline) {
    try { const value = await fn(); if (value) return value } catch { /* wait for React */ }
    await pause(250)
  }
  throw new Error(`${label} timed out`)
}

const env = await readFile('.env', 'utf8')
if (!/^APP_ENV=development\s*$/m.test(env) || !/^AI_PROVIDER=http\s*$/m.test(env) ||
    !/^HERMES_PROVIDER=mock\s*$/m.test(env)) throw new Error('Expected local E2 development configuration')
const password = env.match(/^DEV_SEED_PASSWORD=(.*)$/m)?.[1]?.trim().replace(/^["']|["']$/g, '')
if (!password) throw new Error('Missing development seed password')
const evidence = JSON.parse(await readFile('.runtime/e2-web-workflow/api.json', 'utf8'))
if (evidence.status !== 'E2_WEB_WORKFLOW_PASS' || evidence.hermes_mode !== 'clinical_gate_blocked' ||
    evidence.hermes_assessments !== 0 || !/^[a-f0-9-]{36}$/.test(evidence.study_id)) {
  throw new Error('Completed synthetic API evidence required')
}
const chromePath = process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
const profile = await mkdtemp(join(tmpdir(), 'medvision-e2-browser-'))
const chrome = spawn(chromePath, [
  '--headless=new', '--no-first-run', '--no-default-browser-check',
  '--disable-background-networking', '--disable-default-apps',
  '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank',
], { stdio: 'ignore' })
let ws, serial = 0
const pending = new Map()
const browserErrors = []

try {
  const port = await until(async () => {
    const text = await readFile(join(profile, 'DevToolsActivePort'), 'utf8')
    return Number(text.split('\n')[0]) || false
  }, 'Chrome debugger')
  const pages = await (await fetch(`http://127.0.0.1:${port}/json`)).json()
  ws = new WebSocket(pages.find(page => page.type === 'page').webSocketDebuggerUrl)
  await new Promise((resolve, reject) => { ws.onopen = resolve; ws.onerror = reject })
  ws.onmessage = event => {
    const message = JSON.parse(event.data)
    if (message.id && pending.has(message.id)) {
      const callback = pending.get(message.id)
      pending.delete(message.id)
      message.error ? callback.reject(new Error(message.error.message)) : callback.resolve(message.result)
    }
    if (message.method === 'Runtime.exceptionThrown') browserErrors.push(message.params.exceptionDetails.text)
  }
  function send(method, params = {}) {
    return new Promise((resolve, reject) => {
      const id = ++serial
      pending.set(id, { resolve, reject })
      setTimeout(() => {
        if (pending.delete(id)) reject(new Error(`${method} timed out`))
      }, 20000).unref()
      ws.send(JSON.stringify({ id, method, params }))
    })
  }
  async function evaluate(expression) {
    const response = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
    if (response.exceptionDetails) throw new Error(response.exceptionDetails.text)
    return response.result.value
  }
  async function navigate(path) {
    await send('Page.navigate', { url: `http://localhost:5173${path}` })
    await until(() => evaluate('document.readyState === "complete"'), `navigation ${path}`)
  }
  async function login(role) {
    await navigate('/login')
    await until(() => evaluate('Boolean(document.querySelector("input[autocomplete=username]"))'), 'login form')
    const input = `(() => {
      const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
      for (const [element, value] of [
        [document.querySelector('input[autocomplete=username]'), ${JSON.stringify(role + '@example.com')}],
        [document.querySelector('input[type=password]'), ${JSON.stringify(password)}]
      ]) { setter.call(element, value); element.dispatchEvent(new Event('input', { bubbles: true })); }
      document.querySelector('button[type=submit]').click();
    })()`
    await evaluate(input)
    await until(() => evaluate('location.pathname !== "/login"'), `${role} login`)
  }
  async function logout() {
    await evaluate('(async () => { const { signOut } = await import("/src/services/api/client.ts"); await signOut() })()')
  }
  async function screenshot(name) {
    const data = await send('Page.captureScreenshot', { format: 'png' })
    await writeFile(`.runtime/e2-web-workflow/${name}.png`, Buffer.from(data.data, 'base64'))
  }

  await send('Page.enable')
  await send('Runtime.enable')
  await send('Page.addScriptToEvaluateOnNewDocument', {
    source: "localStorage.setItem('medvision.language', 'en')",
  })
  await send('Emulation.setDeviceMetricsOverride', {
    width: 1365, height: 1000, deviceScaleFactor: 1, mobile: false,
  })

  await login('staff')
  await navigate(`/staff/studies/${evidence.study_id}`)
  await until(() => evaluate(`document.body.innerText.includes(${JSON.stringify(evidence.model_version)})`), 'staff E2 result')
  console.log('STAFF_E2_PAGE_PASS')
  await logout()

  await login('doctor')
  await navigate(`/doctor/studies/${evidence.study_id}`)
  await until(() => evaluate(`document.body.innerText.includes(${JSON.stringify(evidence.checkpoint_sha256)})`), 'doctor E2 provenance')
  await until(() => evaluate('document.body.innerText.includes("Live Hermes for synthetic E2 study")'), 'doctor Hermes E2 demo card')
  const detail = await evaluate(`(() => {
    const text = document.body.innerText;
    return { model: text.includes(${JSON.stringify(evidence.model_version)}),
      realAI: text.includes('Real AI'),
      noHermes: text.includes('No Hermes assessment available.'),
      mockHermes: text.includes('DEVELOPMENT MOCK'),
      scoreDisclaimer: text.includes('Model score for a radiographic finding'),
      hermesDemo: text.includes('Live Hermes for synthetic E2 study'),
      findingChips: (text.match(/AI ·/g) || []).length };
  })()`)
  if (!detail.model || !detail.realAI || !detail.noHermes || detail.mockHermes ||
      !detail.scoreDisclaimer || !detail.hermesDemo || detail.findingChips < 14) {
    throw new Error('Doctor detail does not distinguish real E2 from the blocked Hermes assessment')
  }
  await screenshot('doctor-detail')
  const demoHeadingFound = await evaluate(`(() => {
    const title = Array.from(document.querySelectorAll('h6'))
      .find(element => element.textContent?.includes('Live Hermes for synthetic E2 study'));
    if (title) window.scrollTo({ top: window.scrollY + title.getBoundingClientRect().top - 120, behavior: 'instant' });
    return Boolean(title);
  })()`)
  if (!demoHeadingFound) throw new Error('Hermes demo heading missing')
  await pause(400)
  await screenshot('doctor-hermes-demo')
  console.log('DOCTOR_E2_DETAIL_PASS')
  if (runHermes) {
    const clicked = await evaluate(`(() => {
      const button = Array.from(document.querySelectorAll('button'))
        .find(element => element.textContent?.includes('Run live Hermes for demo study'));
      if (!button || button.disabled) return false;
      window.confirm = () => true;
      button.click();
      return true;
    })()`)
    if (!clicked) throw new Error('Hermes demo button was unavailable')
    await until(() => evaluate(`(() => {
      const text = document.body.innerText;
      return text.includes('Hermes Agent completed with a native skill_view call') ||
        text.includes('Hermes stopped safely:') || text.includes('Hermes demo unavailable:');
    })()`), 'Hermes live result', 120000)
    const live = await evaluate(`(() => {
      const text = document.body.innerText;
      const verified = text.includes('Hermes Agent completed with a native skill_view call');
      const blocked = text.match(/Hermes stopped safely: ([A-Z0-9_]+)/)?.[1] || null;
      const requests = Number(text.match(/(\\d+) Responses requests/)?.[1] || 0);
      const reads = Number(text.match(/(\\d+) native skill reads/)?.[1] || 0);
      return { verified, blocked, requests, reads,
        transportError: !verified && !blocked && text.includes('Hermes demo unavailable:') };
    })()`)
    await screenshot('doctor-hermes-live')
    console.log('HERMES_E2_LIVE_BROWSER_RESULT', JSON.stringify(live))
    if (!live.verified || live.requests !== 2 || live.reads !== 1) {
      throw new Error('Hermes live round trip was not verified in doctor UI')
    }
  }

  await navigate(`/doctor/studies/${evidence.study_id}/viewer`)
  await until(() => evaluate('Boolean(document.querySelector("canvas"))'), 'DICOM canvas', 60000)
  await until(() => evaluate('Array.from(document.querySelectorAll("label")).some(x => x.textContent.includes("AI / Grad-CAM"))'), 'AI overlay control', 60000)
  await evaluate('Array.from(document.querySelectorAll("label")).find(x => x.textContent.includes("AI / Grad-CAM")).click()')
  try {
    await until(() => evaluate(`document.querySelectorAll('svg[aria-label="Grad-CAM heatmap"] image').length > 0`), 'E2 Grad-CAM rendered', 45000)
  } catch (error) {
    const diagnostic = await evaluate(`(() => ({
      canvas: document.querySelectorAll('canvas').length,
      overlayChecked: Array.from(document.querySelectorAll('label')).find(x => x.textContent.includes('AI / Grad-CAM'))?.querySelector('input')?.checked,
      heatmapSvg: document.querySelectorAll('svg[aria-label="Grad-CAM heatmap"]').length,
      heatmapImage: document.querySelectorAll('svg[aria-label="Grad-CAM heatmap"] image').length,
      heatmapChoice: document.body.innerText.includes('Weak localization'),
      bodyTail: document.body.innerText.slice(-700)
    }))()`)
    console.error('VIEWER_DIAGNOSTIC', JSON.stringify({ ...diagnostic, browserExceptions: browserErrors.length }))
    await screenshot('doctor-viewer-failed')
    throw error
  }
  const viewer = await evaluate(`(async () => {
    const image = document.querySelector('svg[aria-label="Grad-CAM heatmap"] image');
    const bitmap = await createImageBitmap(await (await fetch(image.getAttribute('href'))).blob());
    const canvas = document.createElement('canvas');
    canvas.width = 1; canvas.height = 1;
    const context = canvas.getContext('2d');
    context.drawImage(bitmap, 191, 191, 1, 1, 0, 0, 1, 1);
    const alpha = context.getImageData(0, 0, 1, 1).data[3];
    bitmap.close();
    return { visible: Boolean(image), studyImage: image?.getAttribute('data-instance-id') || '',
      mapWidth: Number(image?.getAttribute('width')), mapHeight: Number(image?.getAttribute('height')),
      alpha };
  })()`)
  if (!viewer.visible || viewer.mapWidth !== 384 || viewer.mapHeight !== 384 || viewer.alpha !== 128) {
    throw new Error('E2 Grad-CAM geometry unavailable in viewer')
  }
  await screenshot('doctor-viewer')
  console.log('DOCTOR_E2_VIEWER_PASS')
  await logout()

  await login('patient1')
  await navigate(`/patient/studies/${evidence.study_id}`)
  await until(() => evaluate('document.body.innerText.includes("SYNTHETIC E2 WEB TEST")'), 'released patient report')
  const patient = await evaluate(`(() => {
    const text = document.body.innerText;
    return { syntheticReport: text.includes('NOT FOR CLINICAL USE'),
      aiInternalsHidden: !text.includes(${JSON.stringify(evidence.checkpoint_sha256)}) &&
        !text.includes('Grad-CAM heatmap') && !text.includes('Real AI') };
  })()`)
  if (!patient.syntheticReport || !patient.aiInternalsHidden) throw new Error('Patient UI exposure mismatch')
  await screenshot('patient-report')
  console.log('PATIENT_RELEASED_REPORT_PASS')
  if (browserErrors.length) throw new Error(`Browser exceptions: ${browserErrors.length}`)

  const result = {
    status: 'E2_WEB_BROWSER_PASS', study_id: evidence.study_id, study_code: evidence.study_code,
    staff_result: true, doctor_detail: detail, doctor_viewer: {
      visible: viewer.visible, map_width: viewer.mapWidth, map_height: viewer.mapHeight,
      overlay_alpha: viewer.alpha,
    }, patient_report: patient, browser_exceptions: 0,
  }
  await writeFile('.runtime/e2-web-workflow/browser.json', JSON.stringify(result, null, 2) + '\n')
  console.log(JSON.stringify(result))
} catch (error) {
  console.error('BROWSER_CHECK_FAIL', error instanceof Error ? error.message : String(error))
  throw error
} finally {
  ws?.close()
  chrome.kill()
  await pause(500)
  await rm(profile, { recursive: true, force: true }).catch(() => {})
}
