"""Capture crisp viewport-centered screenshot of LAB Step 2 5-column structured table & auto-flag."""
import json
import re
import time
import urllib.request
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

ROOT = Path(r"e:\ĐHNAM4HK1\PBL6")
OUT_PNG = ROOT / "verification" / "FINAL-WEB-REPORT" / "EVIDENCE" / "BEFORE_AFTER" / "lab-ui-after.png"
BASE_URL = "http://localhost:5173"
API_URL = "http://localhost:8000/api/v1"


def read_pw() -> str:
    m = re.search(r"^DEV_SEED_PASSWORD=(.*)$", (ROOT / ".env").read_text(encoding="utf-8"), re.M)
    return m.group(1).strip().strip('"').strip("'")


def api_req(path: str, token: str, payload: dict | None = None, method: str = "GET"):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        f"{API_URL}{path}",
        data=data,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "Origin": BASE_URL},
        method=method,
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    pw = read_pw()
    doc_tok = json.loads(urllib.request.urlopen(urllib.request.Request(
        f"{API_URL}/auth/login",
        data=json.dumps({"email": "doctor@example.com", "password": pw}).encode(),
        headers={"Content-Type": "application/json", "Origin": BASE_URL},
    )).read())["access_token"]
    lab_tok = json.loads(urllib.request.urlopen(urllib.request.Request(
        f"{API_URL}/auth/login",
        data=json.dumps({"email": "lab_staff@example.com", "password": pw}).encode(),
        headers={"Content-Type": "application/json", "Origin": BASE_URL},
    )).read())["access_token"]

    # Ensure we have an IN_PROGRESS LAB item (or filter COMPLETED? Better IN_PROGRESS so Step 2 form + auto-flag shows!)
    items = api_req("/diagnostic-orders/queue?category=LAB", lab_tok)
    in_prog = [i for i in items if i["status"] == "IN_PROGRESS"]
    if in_prog:
        item = in_prog[0]
    else:
        waiting = [i for i in items if i["status"] == "WAITING"]
        if not waiting:
            raise RuntimeError("No WAITING or IN_PROGRESS LAB item available")
        item = waiting[0]
        api_req(f"/diagnostic-items/{item['id']}/start", lab_tok, {}, "POST")

    target_patient = item["patient_name"]
    target_service = item["service"]["name_vi"]
    has_ref = bool((item["service"].get("reference_range") or "").strip())

    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--window-size=1440,1000")
    d = webdriver.Chrome(options=opts)
    wait = WebDriverWait(d, 20)
    try:
        d.get(f"{BASE_URL}/login")
        d.execute_script("localStorage.setItem('medvision.language','vi');")
        d.get(f"{BASE_URL}/login")
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[autocomplete='username']"))).send_keys("lab_staff@example.com")
        d.find_element(By.CSS_SELECTOR, "input[type='password']").send_keys(pw)
        d.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
        wait.until(lambda x: "/lab/" in x.current_url)
        wait.until(lambda x: target_service in x.find_element(By.TAG_NAME, "body").text)

        # Click Step 1 status filter chip "Đang nhập KQ" so active Step 2 table is right below Step 1!
        d.execute_script("""
            const chips = Array.from(document.querySelectorAll('.MuiChip-root'));
            const ch = chips.find(c => c.textContent && c.textContent.includes('Đang nhập KQ'));
            if (ch) ch.click();
        """)
        time.sleep(0.4)

        # Enter ref_range (if empty) + 14.8 into structured table row for target_patient so auto-flag turns Cao (HIGH)
        d.execute_script("""
            const cards = Array.from(document.querySelectorAll('.MuiCard-root'));
            const card = cards.find(c => c.textContent.includes(arguments[0]) && c.querySelector('table'));
            if (!card) throw new Error('Card with table not found for ' + arguments[0]);
            card.scrollIntoView({ block: 'center' });
            const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
            const refInput = Array.from(card.querySelectorAll('input')).find(i => {
                const lbl = card.querySelector(`label[for="${i.id}"]`);
                return lbl && lbl.textContent.includes('Khoảng tham chiếu');
            });
            if (refInput && !refInput.disabled && !refInput.value) {
                setter.call(refInput, '4.0 - 10.0');
                refInput.dispatchEvent(new Event('input', { bubbles: true }));
            }
            const valInput = Array.from(card.querySelectorAll('input')).find(i => {
                const lbl = card.querySelector(`label[for="${i.id}"]`);
                return lbl && lbl.textContent.includes('Giá trị kết quả');
            });
            setter.call(valInput, '14.8');
            valInput.dispatchEvent(new Event('input', { bubbles: true }));
        """, target_patient)
        time.sleep(0.5)
        d.execute_script("window.scrollTo(0, 0);")
        time.sleep(0.3)
        d.save_screenshot(str(OUT_PNG))
        print("Saved focused Step 1 + Step 2 LAB UI AFTER screenshot:", OUT_PNG)
    finally:
        d.quit()


if __name__ == "__main__":
    main()
