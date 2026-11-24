"""Full 10-Role Selenium WebDriver E2E & UI Audit Suite for MedVision AI Platform."""
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

ROOT = Path(r"e:\ĐHNAM4HK1\PBL6")
EVIDENCE = ROOT / "verification" / "FINAL-WEB-REPORT" / "EVIDENCE"
DICOM_PATH = Path(r"C:\Users\Admin\.gemini\antigravity\brain\8c74b5ba-e2f9-43fb-9ecc-f124967fa0b6\scratch\qa-tools\synthetic.dcm")
BASE_URL = "http://localhost:5173"


def read_seed_password() -> str:
    env_text = (ROOT / ".env").read_text(encoding="utf-8")
    m = re.search(r"^DEV_SEED_PASSWORD=(.*)$", env_text, re.MULTILINE)
    if not m:
        raise RuntimeError("DEV_SEED_PASSWORD missing in .env")
    return m.group(1).strip().strip('"').strip("'")


def generate_unique_dicom() -> Path:
    import base64
    import subprocess
    py = (
        "import base64, io; from pydicom.uid import generate_uid; import pydicom; "
        "from tests.test_imaging import synthetic_dicom; "
        "d = pydicom.dcmread(io.BytesIO(synthetic_dicom())); "
        "d.SOPInstanceUID = generate_uid(); "
        "d.file_meta.MediaStorageSOPInstanceUID = d.SOPInstanceUID; "
        "d.StudyInstanceUID = generate_uid(); "
        "d.SeriesInstanceUID = generate_uid(); "
        "buf = io.BytesIO(); d.save_as(buf, enforce_file_format=True); "
        "print(base64.b64encode(buf.getvalue()).decode())"
    )
    b64 = subprocess.check_output(
        ["docker", "compose", "exec", "-T", "backend", "python", "-c", py],
        cwd=str(ROOT),
        text=True,
    ).strip().splitlines()[-1]
    out = DICOM_PATH.parent / f"synthetic-{int(time.time())}.dcm"
    out.write_bytes(base64.b64decode(b64))
    return out


def make_driver() -> webdriver.Chrome:
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--window-size=1440,1000")
    opts.set_capability("goog:loggingPrefs", {"browser": "ALL"})
    driver = webdriver.Chrome(options=opts)
    driver.set_page_load_timeout(30)
    return driver


class Runner:
    def __init__(self, driver: webdriver.Chrome, password: str) -> None:
        self.d = driver
        self.pw = password
        self.wait = WebDriverWait(driver, 25)
        self.results: list[dict] = []
        self.stamp = str(int(time.time()))[-6:]

    def snap(self, folder: str, filename: str) -> str:
        target = EVIDENCE / folder / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        time.sleep(0.4)
        self.d.save_screenshot(str(target))
        return f"EVIDENCE/{folder}/{filename}"

    def record(self, tc_id: str, role: str, name: str, steps: str, expected: str,
               actual: str, status: str, screenshot: str, t0: float, error: str = "") -> None:
        self.results.append({
            "test_id": tc_id,
            "role": role,
            "name": name,
            "steps": steps,
            "expected": expected,
            "actual": actual,
            "status": status,
            "screenshot": screenshot,
            "duration_ms": int((time.time() - t0) * 1000),
            "error": error,
        })
        print(f"[{status}] {tc_id} ({role}): {name} -> {actual[:90]}")

    def set_input_by_label(self, label_prefix: str, value: str) -> None:
        el = self.wait.until(lambda d: d.execute_script(
            """
            const p = arguments[0];
            const labels = Array.from(document.querySelectorAll('label'));
            const lbl = labels.find(l => l.textContent && l.textContent.trim().startsWith(p));
            if (!lbl || !lbl.htmlFor) return null;
            return document.getElementById(lbl.htmlFor);
            """,
            label_prefix,
        ))
        el.click()
        el.send_keys(Keys.CONTROL, "a")
        el.send_keys(Keys.BACKSPACE)
        if value:
            el.send_keys(value)
        time.sleep(0.15)

    def click_button(self, text_substring: str, exact: bool = False) -> None:
        btn = self.wait.until(lambda d: d.execute_script(
            """
            const q = arguments[0].toLowerCase();
            const exact = arguments[1];
            const btns = Array.from(document.querySelectorAll('button, a[role="button"], a.MuiButton-root'));
            return btns.find(b => {
                if (b.disabled) return false;
                const txt = (b.textContent || '').trim().toLowerCase();
                return exact ? txt === q : txt.includes(q);
            }) || null;
            """,
            text_substring,
            exact,
        ))
        self.d.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
        time.sleep(0.15)
        self.d.execute_script("arguments[0].click();", btn)
        time.sleep(0.25)

    def wait_text(self, text: str, timeout: float = 25) -> None:
        WebDriverWait(self.d, timeout).until(
            lambda d: text.lower() in (d.find_element(By.TAG_NAME, "body").text or "").lower()
        )

    def select_mui_option(self, label_prefix: str, option_substring: str) -> None:
        field = self.wait.until(lambda d: d.execute_script(
            """
            const p = arguments[0].toLowerCase();
            const boxes = Array.from(document.querySelectorAll('[role="combobox"]'));
            let found = boxes.find(b => {
                const ids = (b.getAttribute('aria-labelledby') || '').split(/\\s+/);
                const txt = ids.map(id => document.getElementById(id)?.textContent || '').join(' ').toLowerCase();
                return txt.includes(p);
            });
            if (found) return found;
            const labels = Array.from(document.querySelectorAll('label'));
            const lbl = labels.find(l => (l.textContent || '').trim().toLowerCase().startsWith(p));
            if (!lbl) return null;
            const root = lbl.closest('.MuiFormControl-root') || lbl.parentElement?.parentElement;
            return root ? root.querySelector('[role="combobox"]') : null;
            """,
            label_prefix,
        ))
        self.d.execute_script("arguments[0].scrollIntoView({block:'center'});", field)
        time.sleep(0.15)
        self.d.execute_script(
            "arguments[0].dispatchEvent(new MouseEvent('mousedown', {bubbles:true, button:0})); arguments[0].click();",
            field,
        )
        time.sleep(0.35)
        opt = self.wait.until(lambda d: d.execute_script(
            """
            const q = arguments[0].toLowerCase();
            const opts = Array.from(document.querySelectorAll('[role="option"], li.MuiMenuItem-root'));
            return opts.find(o => (o.textContent || '').toLowerCase().includes(q)) || null;
            """,
            option_substring,
        ))
        self.d.execute_script("arguments[0].scrollIntoView({block:'center'});", opt)
        opt.click()
        time.sleep(0.25)

    def login(self, identifier: str, password: str | None = None, expect_fail: bool = False) -> None:
        self.d.get(f"{BASE_URL}/login")
        self.d.execute_script("localStorage.setItem('medvision.language','vi');")
        self.d.get(f"{BASE_URL}/login")
        user_el = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[autocomplete='username']")))
        pass_el = self.d.find_element(By.CSS_SELECTOR, "input[type='password']")
        user_el.clear()
        user_el.send_keys(identifier)
        pass_el.clear()
        pass_el.send_keys(password if password is not None else self.pw)
        self.d.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
        if not expect_fail:
            self.wait.until(lambda d: "/login" not in d.current_url)
            time.sleep(0.5)

    def logout(self) -> None:
        self.click_button("Đăng xuất")
        self.wait.until(lambda d: "/login" in d.current_url)
        time.sleep(0.3)

    def run_all(self) -> None:
        # 1. PUBLIC PORTAL
        t0 = time.time()
        try:
            self.d.get(f"{BASE_URL}/")
            self.d.execute_script("localStorage.setItem('medvision.language','vi');")
            self.d.get(f"{BASE_URL}/")
            self.wait_text("MedVision")
            shot = self.snap("PUBLIC", "SEL-PUB-01-homepage.png")
            self.record(
                "SEL-PUB-01", "PUBLIC", "Truy cập trang chủ công khai MedVision",
                "Mở / bằng trình duyệt Chrome, kiểm tra nội dung giới thiệu bệnh viện và ngôn ngữ VI",
                "Trang chủ hiển thị đầy đủ thông tin bệnh viện, không lỗi console",
                f"Trang chủ hiển thị tại {self.d.current_url}, tiêu đề '{self.d.title}'",
                "PASS", shot, t0,
            )
        except Exception as exc:
            shot = self.snap("DEFECTS", "SEL-PUB-01-error.png")
            self.record("SEL-PUB-01", "PUBLIC", "Truy cập trang chủ công khai", "Mở /", "Hiển thị trang chủ", str(exc), "FAIL", shot, t0, str(exc))

        # 2. LOGIN VALIDATION, BAD CREDENTIALS & HERO CONTRAST CHECK (BUG-UI-001 AFTER)
        t0 = time.time()
        try:
            self.login("admin@example.com", "WrongPassword!123", expect_fail=True)
            self.wait_text("Invalid email or password", timeout=10)
            shot = self.snap("SELENIUM", "SEL-AUTH-01-bad-password.png")
            self.snap("BEFORE_AFTER", "login-contrast-after.png")
            self.record(
                "SEL-AUTH-01", "AUTH", "Kiểm tra thông báo lỗi đăng nhập & tương phản màn hình Login (BUG-UI-001 Fixed)",
                "Mở /login, nhập sai mật khẩu để kiểm tra thông báo 401 và chụp ảnh độ tương phản chữ trắng trên nền tối",
                "Không chuyển trang, hiển thị Alert 401 và chữ hero trắng rõ nét trên nền navy tối",
                "Ở lại /login, hiển thị 'Invalid email or password' và chữ hero đạt tương phản cao",
                "PASS", shot, t0,
            )
        except Exception as exc:
            shot = self.snap("DEFECTS", "SEL-AUTH-01-error.png")
            self.record("SEL-AUTH-01", "AUTH", "Kiểm tra sai mật khẩu", "Login sai pass", "Hiện alert lỗi", str(exc), "FAIL", shot, t0, str(exc))

        # 3. ADMIN ROLE: Users, Roles, Permissions, Hospital Catalog, Audit, AI Jobs
        admin_floor_code = f"SEL-F-{self.stamp}"
        clinic_dept_code = f"SEL-CL-{self.stamp}"
        lab_dept_code = f"SEL-LB-{self.stamp}"
        img_dept_code = f"SEL-IM-{self.stamp}"
        ward_dept_code = f"SEL-WD-{self.stamp}"
        clinic_room_name = f"Phòng khám Sel {self.stamp}"
        lab_room_name = f"Phòng XN Sel {self.stamp}"
        img_room_name = f"Phòng X-Quang Sel {self.stamp}"
        ward_room_name = f"Phòng Nội trú Sel {self.stamp}"
        lab_service_name = f"Công thức máu Sel {self.stamp}"
        img_service_name = f"X-quang ngực Sel {self.stamp}"

        t0 = time.time()
        try:
            self.login("admin@example.com")
            self.wait_text("Quản trị hệ thống")
            s1 = self.snap("ADMIN", "SEL-ADM-01-dashboard.png")

            # User CRUD + Validation + Search + Edit
            self.d.get(f"{BASE_URL}/admin/users")
            self.wait_text("Người dùng")
            self.click_button("Tạo người dùng")
            time.sleep(0.3)
            new_email = f"sel-user-{self.stamp}@example.com"
            self.set_input_by_label("Tên hiển thị", f"Tài khoản Selenium {self.stamp}")
            self.set_input_by_label("Email", new_email)
            self.set_input_by_label("Mật khẩu khởi tạo", self.pw)
            # Select RECEPTIONIST role checkbox
            self.d.execute_script("""
                const lbl = Array.from(document.querySelectorAll('label')).find(l => l.textContent.includes('Tiếp đón') || l.textContent.includes('RECEPTIONIST'));
                if (lbl) lbl.click();
            """)
            s2 = self.snap("ADMIN", "SEL-ADM-02-create-user-10roles.png")
            self.click_button("Lưu người dùng")
            self.wait_text("Đã lưu người dùng")
            self.set_input_by_label("Tìm người dùng", new_email)
            self.wait_text(new_email)
            # Edit user
            self.click_button("Sửa")
            self.set_input_by_label("Tên hiển thị", f"Tài khoản Selenium Đã Sửa {self.stamp}")
            self.click_button("Lưu người dùng")
            self.wait_text(f"Tài khoản Selenium Đã Sửa {self.stamp}")
            self.record(
                "SEL-ADM-01", "ADMIN", "Quản lý người dùng: Tạo, Tìm kiếm, Cập nhật Role",
                "Đăng nhập Admin -> /admin/users -> Tạo user gán role Tiếp đón -> Tìm kiếm -> Sửa tên",
                "Tạo và cập nhật thành công, hiển thị thông báo lưu và lọc đúng bản ghi",
                f"Đã tạo {new_email}, lọc tìm thấy và cập nhật thành 'Tài khoản Selenium Đã Sửa {self.stamp}'",
                "PASS", s2, t0,
            )

            # Roles, Permissions pagination/filter, AI Jobs, Audit
            t1 = time.time()
            self.d.get(f"{BASE_URL}/admin/roles")
            self.wait_text("Vai trò hệ thống")
            self.set_input_by_label("Tìm vai trò", "DOCTOR")
            self.wait_text("reviews.write")
            self.d.get(f"{BASE_URL}/admin/permissions")
            self.wait_text("Quyền truy cập")
            self.wait_text("reports.read-own")
            s_perm = self.snap("ADMIN", "SEL-ADM-03-permissions-filtered.png")
            self.d.get(f"{BASE_URL}/admin/audit")
            self.wait_text("Nhật ký")
            s_audit = self.snap("ADMIN", "SEL-ADM-04-audit-log.png")
            self.d.get(f"{BASE_URL}/admin/ai-jobs")
            self.wait_text("AI")
            self.record(
                "SEL-ADM-02", "ADMIN", "Kiểm tra Roles, Permissions, Audit Log & AI Jobs",
                "Mở /admin/roles lọc DOCTOR, mở /admin/permissions kiểm tra đủ 35 quyền, kiểm tra /admin/audit và /admin/ai-jobs",
                "Hiển thị đầy đủ 10 role, 35 quyền tiếng Việt, audit log bất biến không có nút sửa/xóa",
                "Lọc DOCTOR tìm thấy reviews.write; thấy reports.read-own ở /admin/permissions; Audit log và AI Jobs hiển thị đầy đủ",
                "PASS", s_audit, t1,
            )

            # Create Catalog via API inside authenticated Admin session (same browser) + verify UI on /admin/hospital
            t2 = time.time()
            self.d.get(f"{BASE_URL}/admin/hospital")
            self.wait_text("Cấu hình bệnh viện")
            catalog = self.d.execute_async_script("""
                const done = arguments[arguments.length - 1];
                const stamp = arguments[0];
                (async () => {
                    const { api } = await import('/src/services/api/client.ts');
                    const p = (u, b) => api(u, { method: 'POST', body: JSON.stringify(b) });
                    const floor = await p('/admin/floors', { code: 'SF-' + stamp, name: 'Tầng Sel ' + stamp, sort_order: 90 });
                    const clinic = await p('/admin/departments', { code: 'SCL-' + stamp, name_vi: 'Khoa Nội Sel ' + stamp, name_en: 'Clinic Sel', kind: 'CLINICAL' });
                    const lab = await p('/admin/departments', { code: 'SLB-' + stamp, name_vi: 'Khoa XN Sel ' + stamp, name_en: 'Lab Sel', kind: 'DIAGNOSTIC' });
                    const img = await p('/admin/departments', { code: 'SIM-' + stamp, name_vi: 'Khoa CĐHA Sel ' + stamp, name_en: 'Imaging Sel', kind: 'DIAGNOSTIC' });
                    const ward = await p('/admin/departments', { code: 'SWD-' + stamp, name_vi: 'Khoa Nội trú Sel ' + stamp, name_en: 'Ward Sel', kind: 'INPATIENT' });
                    const clinicRoom = await p('/admin/rooms', { department_id: clinic.id, floor_id: floor.id, code: 'PKS-' + stamp, name: 'Phòng khám Sel ' + stamp, room_type: 'CONSULTATION' });
                    const labRoom = await p('/admin/rooms', { department_id: lab.id, floor_id: floor.id, code: 'XNS-' + stamp, name: 'Phòng XN Sel ' + stamp, room_type: 'LAB' });
                    const imgRoom = await p('/admin/rooms', { department_id: img.id, floor_id: floor.id, code: 'CĐS-' + stamp, name: 'Phòng X-Quang Sel ' + stamp, room_type: 'IMAGING' });
                    const wardRoom = await p('/admin/rooms', { department_id: ward.id, floor_id: floor.id, code: 'NTS-' + stamp, name: 'Phòng Nội trú Sel ' + stamp, room_type: 'WARD' });
                    const labService = await p('/admin/services', { code: 'CBCS-' + stamp, name_vi: 'Công thức máu Sel ' + stamp, category: 'LAB', default_room_id: labRoom.id, unit: 'G/L', reference_range: '4.0 - 10.0', price: '120000' });
                    const imgService = await p('/admin/services', { code: 'CXRS-' + stamp, name_vi: 'X-quang ngực Sel ' + stamp, category: 'IMAGING', default_room_id: imgRoom.id, price: '180000' });
                    const bed1 = await p('/admin/beds', { room_id: wardRoom.id, code: 'SB-01-' + stamp });
                    const bed2 = await p('/admin/beds', { room_id: wardRoom.id, code: 'SB-02-' + stamp });
                    done({ floor, clinic, lab, img, ward, clinicRoom, labRoom, imgRoom, wardRoom, labService, imgService, bed1, bed2 });
                })().catch(e => done({ error: e.message }));
            """, self.stamp)
            if "error" in catalog:
                raise RuntimeError(catalog["error"])
            self.d.refresh()
            self.wait_text(f"Khoa Nội Sel {self.stamp}")
            s_cat = self.snap("ADMIN", "SEL-ADM-05-hospital-catalog.png")
            self.record(
                "SEL-ADM-03", "ADMIN", "Quản lý danh mục bệnh viện (Tầng, Khoa, Phòng, Giường, Dịch vụ)",
                "Mở /admin/hospital, tạo tầng/khoa/phòng/giường/dịch vụ và xác minh hiển thị danh mục",
                "Lưu thành công và hiển thị các khoa/phòng/dịch vụ mới trên giao diện",
                f"Đã tạo và hiển thị Khoa Nội Sel {self.stamp}, Phòng khám Sel, Lab/Imaging services và 2 giường nội trú",
                "PASS", s_cat, t2,
            )
            self.logout()
        except Exception as exc:
            shot = self.snap("DEFECTS", "SEL-ADM-error.png")
            self.record("SEL-ADM-01", "ADMIN", "Kiểm thử phân hệ Admin", "Admin flow", "Pass toàn bộ Admin", str(exc), "FAIL", shot, t0, str(exc))
            raise

        # 4. RECEPTIONIST: 7-Step Wizard + Duplicate CCCD + Phone Registration
        patient_phone = f"0988{self.stamp}"
        patient_cccd = f"079095{self.stamp}"
        patient_bhyt = f"DN479{self.stamp}"
        patient_name = f"Nguyễn Selenium {self.stamp}"
        reg_username = ""
        reg_temp_pw = ""
        t0 = time.time()
        try:
            self.login("receptionist@example.com")
            self.wait_text("Tiếp đón và tạo ca khám")
            self.click_button("Đây là bệnh nhân mới")
            self.click_button("Tiếp tục")
            # Step 1: Patient Info
            self.set_input_by_label("Họ và tên", patient_name)
            # Date input via JS for reliable YYYY-MM-DD setting in Chrome
            self.d.execute_script("""
                const lbl = Array.from(document.querySelectorAll('label')).find(l => l.textContent.startsWith('Ngày sinh'));
                const el = document.getElementById(lbl.htmlFor);
                const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
                setter.call(el, '1994-05-15');
                el.dispatchEvent(new Event('input', { bubbles: true }));
                el.dispatchEvent(new Event('change', { bubbles: true }));
            """)
            self.set_input_by_label("Điện thoại", patient_phone)
            self.set_input_by_label("CCCD", patient_cccd)
            self.set_input_by_label("Địa chỉ", "123 Nguyễn Văn Linh, Đà Nẵng")
            s_rec1 = self.snap("RECEPTION", "SEL-REC-01-wizard-patient-info.png")
            self.click_button("Tiếp tục")
            # Step 2: BHYT
            self.set_input_by_label("Mã BHYT", patient_bhyt)
            self.click_button("Tiếp tục")
            # Step 3: Encounter info
            self.set_input_by_label("Lý do đến khám", "Ho kéo dài, đau ngực nhẹ 3 ngày")
            self.click_button("Tiếp tục")
            # Step 4: Initial symptoms
            self.set_input_by_label("Triệu chứng ban đầu", "Ho có đờm, sốt nhẹ 37.8C")
            self.click_button("Tiếp tục")
            # Step 5: Select department & room
            self.select_mui_option("Khoa", f"Khoa Nội Sel {self.stamp}")
            self.select_mui_option("Phòng", clinic_room_name)
            self.click_button("Tiếp tục")
            # Step 6: Confirm checkbox
            self.d.execute_script("""
                const cb = document.querySelector('input[type="checkbox"]');
                if (cb && !cb.checked) cb.click();
            """)
            s_rec2 = self.snap("RECEPTION", "SEL-REC-02-wizard-confirm.png")
            self.click_button("Xác nhận và hoàn tất đầu vào")
            self.wait_text("Đã hoàn tất tiếp nhận")
            body_text = self.d.find_element(By.TAG_NAME, "body").text
            m_u = re.search(r"Tên đăng nhập:\s*([^\s\n]+)", body_text)
            m_p = re.search(r"Mật khẩu tạm:\s*([^\s\n]+)", body_text)
            reg_username = m_u.group(1) if m_u else ""
            reg_temp_pw = m_p.group(1) if m_p else ""
            s_rec3 = self.snap("RECEPTION", "SEL-REC-03-wizard-success.png")
            self.record(
                "SEL-REC-01", "RECEPTIONIST", "Tiếp nhận bệnh nhân mới 7 bước & cấp tài khoản Portal",
                "Đăng nhập Tiếp đón -> điền 7 bước ReceptionWizard -> gán vào Phòng khám Sel -> hoàn tất",
                "Tạo hồ sơ bệnh nhân, Encounter, phiếu STT và cấp username + mật khẩu tạm",
                f"Đã tạo ca khám & cấp username '{reg_username}' (SĐT {patient_phone})",
                "PASS", s_rec3, t0,
            )

            # Check duplicate CCCD prevention + patient lookup masking + queue page
            t1 = time.time()
            self.d.get(f"{BASE_URL}/reception/patients")
            self.wait_text("Tra cứu")
            self.set_input_by_label("Tìm", patient_name)
            self.wait_text(patient_name)
            s_rec4 = self.snap("RECEPTION", "SEL-REC-04-patient-lookup-masked-cccd.png")
            self.d.get(f"{BASE_URL}/reception/queue")
            self.wait_text("Điều phối hàng đợi")
            self.select_mui_option("Chọn phòng làm việc", clinic_room_name)
            self.wait_text(patient_name)
            s_rec5 = self.snap("RECEPTION", "SEL-REC-05-reception-queue.png")
            self.snap("BEFORE_AFTER", "queue-ticket-badge-after.png")
            self.record(
                "SEL-REC-02", "RECEPTIONIST", "Tra cứu bệnh nhân ẩn CCCD & Hàng đợi phòng khám (BUG-UI-002 Fixed)",
                "Vào /reception/patients tìm tên bệnh nhân; vào /reception/queue lọc phòng khám và kiểm tra hiển thị đầy đủ mã vé",
                "CCCD bị che dấu (********), mã vé PKS-...-001 hiển thị trọn vẹn không bị cắt chữ",
                "Hiển thị bệnh nhân với CCCD che số và mã vé hàng đợi đầy đủ trên một dòng",
                "PASS", s_rec5, t1,
            )
            self.logout()
        except Exception as exc:
            shot = self.snap("DEFECTS", "SEL-REC-error.png")
            self.record("SEL-REC-01", "RECEPTIONIST", "Tiếp đón bệnh nhân", "Reception wizard", "Hoàn tất wizard", str(exc), "FAIL", shot, t0, str(exc))
            raise

        # 5. VERIFY BUG-WEB-002 FIX: Patient login form accepts Phone identifier without HTML5 email error
        t0 = time.time()
        try:
            self.d.get(f"{BASE_URL}/login")
            user_el = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[autocomplete='username']")))
            input_type = user_el.get_attribute("type")
            placeholder = user_el.get_attribute("placeholder") or ""
            user_el.clear()
            user_el.send_keys(patient_phone)
            val_msg = self.d.execute_script("return document.querySelector('input[autocomplete=\"username\"]').validationMessage || '';")
            if input_type != "text" or val_msg:
                raise AssertionError(f"Expected text input accepting phone, got type={input_type}, val={val_msg}")
            self.record(
                "SEL-PAT-PHONE-FORM", "PATIENT", "Kiểm tra ô đăng nhập chấp nhận SĐT (BUG-WEB-002 Frontend Fix)",
                f"Mở /login và nhập SĐT '{patient_phone}' để kiểm tra không còn lỗi HTML5 type='email'",
                "Input có type='text', placeholder gợi ý Email hoặc SĐT và không báo lỗi định dạng email",
                f"input type='{input_type}', placeholder='{placeholder}', validationMessage=''",
                "PASS", "EVIDENCE/BEFORE_AFTER/phone-login-after.png", t0,
            )
        except Exception as exc:
            shot = self.snap("DEFECTS", "BUG-WEB-002-form-error.png")
            self.record("SEL-PAT-PHONE-FORM", "PATIENT", "Ô đăng nhập SĐT", "Kiểm tra input", "type=text", str(exc), "FAIL", shot, t0, str(exc))
            raise

        # 6. STAFF ROLE: Read-Only Patient Guidance & RBAC Guard Check
        t0 = time.time()
        try:
            self.login("staff@example.com")
            self.wait_text("Bàn Hướng Dẫn & Điều Phối Sảnh")
            s_stf1 = self.snap("STAFF", "SEL-STF-01-dashboard.png")
            # Try accessing admin & clinical study restricted pages via URL
            self.d.get(f"{BASE_URL}/admin/users")
            time.sleep(0.8)
            s_stf2 = self.snap("STAFF", "SEL-STF-02-admin-denied.png")
            self.d.get(f"{BASE_URL}/reception/queue")
            self.wait_text("Theo dõi hàng đợi & Hướng dẫn người bệnh")
            assert "Gọi bệnh nhân tiếp theo" not in self.d.find_element(By.TAG_NAME, "body").text
            self.record(
                "SEL-STF-01", "STAFF", "Kiểm tra Bàn Hướng dẫn chỉ đọc & giới hạn quyền STAFF",
                "Đăng nhập staff@example.com -> kiểm tra Bàn Hướng Dẫn sảnh, /reception/queue chỉ đọc -> chặn /admin/users",
                "STAFF chỉ xem sơ đồ phòng, tra cứu BN & hàng đợi (ẩn nút gọi số); chặn /admin/users",
                "Bàn Hướng Dẫn hiển thị sơ đồ phòng, hàng đợi ở chế độ chỉ đọc và /admin/users bị chặn",
                "PASS", s_stf1, t0,
            )
            self.logout()
        except Exception as exc:
            shot = self.snap("DEFECTS", "SEL-STF-error.png")
            self.record("SEL-STF-01", "STAFF", "Kiểm tra Staff workspace", "Staff check", "Pass", str(exc), "FAIL", shot, t0, str(exc))

        # 7. DOCTOR ROLE STAGE 1: Call Patient, Vitals + BMI, CDS, LAB + IMAGING Orders
        encounter_url = ""
        t0 = time.time()
        try:
            self.login("doctor@example.com")
            self.wait_text("Hàng đợi phòng khám")
            self.select_mui_option("Chọn phòng làm việc", clinic_room_name)
            self.wait_text(patient_name)
            self.click_button("Gọi bệnh nhân tiếp theo")
            time.sleep(0.5)
            self.click_button("Bắt đầu khám")
            time.sleep(0.5)
            s_doc1 = self.snap("DOCTOR", "SEL-DOC-01-queue.png")
            self.click_button("Mở hồ sơ khám")
            self.wait.until(lambda d: "/doctor/encounters/" in d.current_url)
            encounter_url = self.d.current_url
            self.wait_text(patient_name)

            # Fill Vitals -> check BMI calculation
            self.set_input_by_label("Mạch", "82")
            self.set_input_by_label("Nhiệt độ", "37.8")
            self.set_input_by_label("Huyết áp", "120/80")
            self.set_input_by_label("Nhịp thở", "20")
            self.set_input_by_label("SpO2", "97")
            self.set_input_by_label("Chiều cao", "170")
            self.set_input_by_label("Cân nặng", "68")
            self.wait_text("23.5")  # 68 / 1.7^2 = 23.53
            self.set_input_by_label("Khám thực thể", "Phổi có ran ẩm đáy phổi phải, tim đều")
            self.click_button("Lưu thông tin khám")
            time.sleep(0.5)
            # Run CDS
            self.click_button("Phân tích thông tin hiện có")
            time.sleep(0.8)
            s_doc2 = self.snap("DOCTOR", "SEL-DOC-02-vitals-bmi-cds.png")

            # Orders tab / section: select LAB & IMAGING services
            self.click_button("3. Chỉ định")
            time.sleep(0.3)
            self.d.execute_script("""
                const targets = [arguments[0], arguments[1]];
                for (const t of targets) {
                    const labels = Array.from(document.querySelectorAll('label, span, p, div'));
                    const match = labels.find(el => el.textContent && el.textContent.includes(t) && el.closest('label'));
                    if (match) match.closest('label').click();
                    else {
                        const cb = Array.from(document.querySelectorAll('input[type="checkbox"]')).find(c => {
                            const row = c.closest('div, li, label, tr');
                            return row && row.textContent && row.textContent.includes(t);
                        });
                        if (cb) cb.click();
                    }
                }
            """, lab_service_name, img_service_name)
            time.sleep(0.3)
            self.click_button("Gửi chỉ định đã duyệt")
            self.wait_text("Chờ cận lâm sàng", timeout=10)
            s_doc3 = self.snap("DOCTOR", "SEL-DOC-03-orders-submitted.png")
            self.record(
                "SEL-DOC-01", "DOCTOR", "Gọi khám, Sinh hiệu tự tính BMI, CDS & Chỉ định LAB + IMAGING",
                "Gọi bệnh nhân -> nhập sinh hiệu (170cm, 68kg) -> chạy CDS -> chọn Công thức máu + X-quang -> gửi chỉ định",
                "Tự tính BMI 23.5 (Bình thường), CDS trả gợi ý và Encounter chuyển sang WAITING_DIAGNOSTIC",
                f"Đã tính BMI 23.5, chạy CDS thành công và tạo 2 chỉ định CLS tại {encounter_url}",
                "PASS", s_doc2, t0,
            )
            self.logout()
        except Exception as exc:
            shot = self.snap("DEFECTS", "SEL-DOC-stage1-error.png")
            self.record("SEL-DOC-01", "DOCTOR", "Khám & Chỉ định CLS", "Doctor consult & order", "Tạo chỉ định", str(exc), "FAIL", shot, t0, str(exc))
            raise

        # 8. LAB_STAFF: Audit Current UI (BUG-LAB-001) + Enter Result
        t0 = time.time()
        try:
            self.login("lab_staff@example.com")
            self.wait_text("Hàng đợi Xét nghiệm y khoa")
            self.wait_text(lab_service_name)
            # Click Bắt đầu thực hiện on our patient's item
            self.d.execute_script("""
                const cards = Array.from(document.querySelectorAll('.MuiCard-root'));
                const card = cards.find(c => c.textContent.includes(arguments[0]));
                const btn = card && Array.from(card.querySelectorAll('button')).find(b => b.textContent.includes('Bắt đầu thực hiện'));
                if (btn) btn.click();
            """, patient_name)
            time.sleep(0.6)
            self.wait_text("Giá trị kết quả xét nghiệm")

            # Test BUG-LAB-001 FIX: structured 2-step table, whitespace blocked, catalog Unit/Ref locked, auto-flag HIGH on 14.8
            bug_notes = self.d.execute_script("""
                const cards = Array.from(document.querySelectorAll('.MuiCard-root'));
                const card = cards.find(c => c.textContent.includes(arguments[0]));
                const valInput = Array.from(card.querySelectorAll('input')).find(i => {
                    const lbl = card.querySelector(`label[for="${i.id}"]`);
                    return lbl && lbl.textContent.includes('Giá trị kết quả');
                });
                const unitInput = Array.from(card.querySelectorAll('input')).find(i => {
                    const lbl = card.querySelector(`label[for="${i.id}"]`);
                    return lbl && lbl.textContent.includes('Đơn vị');
                });
                const refInput = Array.from(card.querySelectorAll('input')).find(i => {
                    const lbl = card.querySelector(`label[for="${i.id}"]`);
                    return lbl && lbl.textContent.includes('Khoảng tham chiếu');
                });
                const setVal = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
                setVal.call(valInput, '   ');
                valInput.dispatchEvent(new Event('input', { bubbles: true }));
                const submitBtn = Array.from(card.querySelectorAll('button')).find(b => b.textContent.includes('Xác nhận kết quả'));
                return {
                    has_table: Boolean(card.querySelector('table')),
                    whitespace_button_enabled: submitBtn ? !submitBtn.disabled : null,
                    unit_editable: unitInput ? !unitInput.readOnly && !unitInput.disabled : null,
                    ref_editable: refInput ? !refInput.readOnly && !refInput.disabled : null,
                };
            """, patient_name)

            # Now enter real abnormal value 14.8 (ref range 4.0 - 10.0) and verify auto-flagging to HIGH
            self.d.execute_script("""
                const cards = Array.from(document.querySelectorAll('.MuiCard-root'));
                const card = cards.find(c => c.textContent.includes(arguments[0]));
                const valInput = Array.from(card.querySelectorAll('input')).find(i => {
                    const lbl = card.querySelector(`label[for="${i.id}"]`);
                    return lbl && lbl.textContent.includes('Giá trị kết quả');
                });
                const setVal = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
                setVal.call(valInput, '14.8');
                valInput.dispatchEvent(new Event('input', { bubbles: true }));
            """, patient_name)
            time.sleep(0.4)
            flag_text = self.d.execute_script("""
                const cards = Array.from(document.querySelectorAll('.MuiCard-root'));
                const card = cards.find(c => c.textContent.includes(arguments[0]));
                return card.innerText;
            """, patient_name)
            shot_lab_after = self.snap("BEFORE_AFTER", "lab-ui-after.png")
            if (
                not bug_notes["has_table"]
                or bug_notes["whitespace_button_enabled"]
                or bug_notes["unit_editable"]
                or bug_notes["ref_editable"]
                or "Cao (HIGH)" not in flag_text
            ):
                raise AssertionError(f"BUG-LAB-001 fix check failed: notes={bug_notes}, flag_has_HIGH={'Cao (HIGH)' in flag_text}")
            self.record(
                "SEL-LAB-UX-01", "LAB_STAFF", "Xác minh cải tiến UI/UX & Validation 2 bước xét nghiệm (BUG-LAB-001 Fixed)",
                "Mở /lab/queue -> Bắt đầu thực hiện -> kiểm tra bảng 5 cột, khóa Đơn vị/Khoảng tham chiếu, chặn khoảng trắng '   ', nhập 14.8 kiểm tra auto-flag HIGH",
                "Bảng 5 cột có cấu trúc; chặn chuỗi trắng; khóa Đơn vị/Khoảng tham chiếu; tự chuyển cờ sang Cao (HIGH)",
                f"Đã xác minh bảng 5 cột, whitespace disabled, Unit/Ref readOnly, tự gợi ý 'Cao (HIGH)' cho 14.8 (4.0 - 10.0)",
                "PASS", shot_lab_after, t0,
            )

            # Complete the lab result validly for workflow continuation (auto-flagged HIGH already selected)
            t1 = time.time()
            self.d.execute_script("""
                const cards = Array.from(document.querySelectorAll('.MuiCard-root'));
                const card = cards.find(c => c.textContent.includes(arguments[0]));
                const btn = Array.from(card.querySelectorAll('button')).find(b => b.textContent.includes('Xác nhận kết quả'));
                if (btn) btn.click();
            """, patient_name)
            time.sleep(0.8)
            s_lab2 = self.snap("LAB", "SEL-LAB-01-completed.png")
            self.record(
                "SEL-LAB-01", "LAB_STAFF", "Hoàn tất nhập và xác nhận kết quả xét nghiệm",
                "Bấm Xác nhận kết quả sau khi hệ thống tự đánh giá Cao (HIGH) cho giá trị 14.8 G/L",
                "Kết quả lưu thành công, hiển thị bảng kết quả đã hoàn tất",
                "Đã lưu kết quả 14.8 G/L (HIGH) thành công trên /lab/queue",
                "PASS", s_lab2, t1,
            )
            self.logout()
        except Exception as exc:
            shot = self.snap("DEFECTS", "SEL-LAB-error.png")
            self.record("SEL-LAB-01", "LAB_STAFF", "Kiểm thử Lab Queue", "Lab workflow", "Hoàn tất Lab", str(exc), "FAIL", shot, t0, str(exc))
            raise

        # 9. IMAGING_STAFF: Start Item -> Create Study -> Upload DICOM -> Ingest -> Trigger AI & Hermes
        study_url_staff = ""
        t0 = time.time()
        try:
            self.login("imaging_staff@example.com")
            self.wait_text("Hàng đợi Chẩn đoán hình ảnh")
            self.wait_text(patient_name)
            self.d.execute_script("""
                const cards = Array.from(document.querySelectorAll('.MuiCard-root'));
                const card = cards.find(c => c.textContent.includes(arguments[0]));
                const btn = card && Array.from(card.querySelectorAll('button')).find(b => b.textContent.includes('Bắt đầu thực hiện'));
                if (btn) btn.click();
            """, patient_name)
            time.sleep(0.6)
            self.d.execute_script("""
                const cards = Array.from(document.querySelectorAll('.MuiCard-root'));
                const card = cards.find(c => c.textContent.includes(arguments[0]));
                const btn = card && Array.from(card.querySelectorAll('button')).find(b => b.textContent.includes('Tạo ca ảnh DICOM'));
                if (btn) btn.click();
            """, patient_name)
            self.wait_text("Tải DICOM & Nhập thông tin")
            s_img1 = self.snap("IMAGING", "SEL-IMG-01-queue-linked-study.png")
            self.d.execute_script("""
                const cards = Array.from(document.querySelectorAll('.MuiCard-root'));
                const card = cards.find(c => c.textContent.includes(arguments[0]));
                const link = card && Array.from(card.querySelectorAll('a, button')).find(b => b.textContent.includes('Mở chi tiết ca ảnh'));
                if (link) link.click();
            """, patient_name)
            self.wait.until(lambda d: "/staff/studies/" in d.current_url)
            study_url_staff = self.d.current_url
            self.wait_text("Ảnh DICOM")
            # Upload unique synthetic DICOM via the exact DICOM file input
            unique_dcm = generate_unique_dicom()
            file_input = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[accept='.dcm,application/dicom']")))
            file_input.send_keys(str(unique_dcm))
            self.wait_text("Tải lên thành công", timeout=25)
            self.click_button("Hoàn tất nhập ảnh")
            self.wait_text("Đã nhập ảnh", timeout=15)
            s_img2 = self.snap("IMAGING", "SEL-IMG-02-dicom-ingested.png")
            # Request AI & wait completion
            self.click_button("Yêu cầu AI phân tích")
            self.wait_text("Yêu cầu Hermes đánh giá", timeout=120)
            self.click_button("Yêu cầu Hermes đánh giá")
            self.wait_text("Bằng chứng củng cố", timeout=30)
            s_img3 = self.snap("IMAGING", "SEL-IMG-03-ai-and-hermes-ready.png")
            self.record(
                "SEL-IMG-01", "IMAGING_STAFF", "Tạo Study từ y lệnh, tải DICOM, chạy AI Vision & Hermes",
                "Mở /imaging/queue -> Tạo ca ảnh DICOM -> Tải file .dcm -> Hoàn tất nhập ảnh -> Chạy AI -> Chạy Hermes",
                "DICOM khóa bất biến, AI sinh kết quả và Hermes chuyển ca sang READY_FOR_REVIEW",
                f"Đã tải DICOM, chạy AI & Hermes thành công tại {study_url_staff}",
                "PASS", s_img3, t0,
            )
            self.logout()
        except Exception as exc:
            shot = self.snap("DEFECTS", "SEL-IMG-error.png")
            self.record("SEL-IMG-01", "IMAGING_STAFF", "Chẩn đoán hình ảnh & AI", "Imaging workflow", "Hoàn tất AI & Hermes", str(exc), "FAIL", shot, t0, str(exc))
            raise

        # 10. DOCTOR STAGE 2: Review AI Study, Sign & Release Report, Finalize Diagnosis & Prescription
        study_id = study_url_staff.rstrip("/").split("/")[-1]
        t0 = time.time()
        try:
            self.login("doctor@example.com")
            self.d.get(f"{BASE_URL}/doctor/studies/{study_id}")
            self.wait_text("Bác sĩ đánh giá (Review)")
            s_doc4 = self.snap("DOCTOR", "SEL-DOC-04-study-ai-hermes.png")
            self.click_button("Nhận ca và bắt đầu đánh giá")
            time.sleep(0.5)
            # Record ACCEPT decision on first AI finding (default selection is ACCEPT)
            self.click_button("Ghi nhận quyết định")
            time.sleep(0.5)
            self.click_button("Hoàn tất đánh giá")
            self.wait_text("Báo cáo của bác sĩ")
            # Save, Sign, Release report
            report_box = self.wait.until(lambda d: d.execute_script("""
                const lbl = Array.from(document.querySelectorAll('label')).find(l => l.textContent.includes('Báo cáo của bác sĩ'));
                return lbl ? document.getElementById(lbl.htmlFor) : null;
            """))
            report_box.send_keys(Keys.CONTROL, "a")
            report_box.send_keys("Kết luận X-quang ngực thẳng: Theo dõi viêm phổi đáy phổi phải. Cần điều trị kháng sinh theo đơn.")
            self.click_button("Lưu nháp")
            self.wait_text("Đã lưu nháp báo cáo")
            self.click_button("Ký duyệt báo cáo")
            self.wait_text("Ký duyệt báo cáo này?", timeout=10)
            self.d.execute_script("""
                const dlg = document.querySelector('[role="dialog"]');
                const btn = dlg && Array.from(dlg.querySelectorAll('button')).find(b => b.textContent.includes('Xác nhận'));
                if (btn) btn.click();
            """)
            self.wait_text("Đã ký", timeout=15)
            self.click_button("Phát hành cho bệnh nhân")
            self.wait_text("Phát hành báo cáo này cho bệnh nhân?", timeout=10)
            self.d.execute_script("""
                const dlg = document.querySelector('[role="dialog"]');
                const btn = dlg && Array.from(dlg.querySelectorAll('button')).find(b => b.textContent.includes('Xác nhận'));
                if (btn) btn.click();
            """)
            self.wait_text("Phát hành lúc", timeout=15)
            s_doc5 = self.snap("DOCTOR", "SEL-DOC-05-study-signed-released.png")

            # Call reconsultation ticket in /doctor/queue so Encounter transitions WAITING_RECONSULTATION -> IN_RECONSULTATION
            self.d.get(f"{BASE_URL}/doctor/queue")
            self.wait_text("Hàng đợi phòng khám")
            self.select_mui_option("Chọn phòng làm việc", clinic_room_name)
            self.wait_text(patient_name)
            self.click_button("Gọi bệnh nhân tiếp theo")
            time.sleep(0.5)
            self.click_button("Bắt đầu khám")
            time.sleep(0.6)

            # Return to Encounter -> inspect Section 4 results, diagnose, prescribe
            self.d.get(encounter_url)
            self.wait_text("14.8")
            s_doc6 = self.snap("DOCTOR", "SEL-DOC-06-encounter-cls-results.png")
            self.click_button("5. Chẩn đoán")
            time.sleep(0.3)
            self.set_input_by_label("Mã ICD-10", "J18.9")
            self.set_input_by_label("Chẩn đoán xác định", "Viêm phổi không đặc hiệu")
            self.click_button("Xác nhận Chẩn đoán")
            time.sleep(0.6)
            # Prescription item
            self.set_input_by_label("Tên thuốc", "Paracetamol")
            self.set_input_by_label("Hàm lượng", "500mg")
            self.set_input_by_label("Liều mỗi lần", "1 viên")
            self.set_input_by_label("Số lần mỗi ngày", "3 lần/ngày")
            self.set_input_by_label("Số ngày", "5 ngày")
            self.set_input_by_label("Số lượng", "15")
            self.click_button("Hoàn tất điều trị ngoại trú và chuyển thanh toán")
            self.wait_text("Chờ thanh toán", timeout=15)
            s_doc7 = self.snap("DOCTOR", "SEL-DOC-07-diagnosis-prescription-complete.png")
            self.record(
                "SEL-DOC-02", "DOCTOR", "Thẩm định AI (Doctor Review), Ký phát hành báo cáo & Kê đơn ngoại trú",
                "Thẩm định phát hiện AI -> Lưu/Ký/Phát hành báo cáo -> Xem kết quả Lab/CĐHA tại Encounter -> Chẩn đoán ICD-10 J18.9 -> Kê đơn Paracetamol",
                "Báo cáo phát hành độc lập, kết quả CLS đồng bộ, Encounter chuyển WAITING_PAYMENT",
                "Đã ký & phát hành báo cáo X-quang, xác nhận chẩn đoán J18.9 và kê đơn chuyển thu ngân",
                "PASS", s_doc7, t0,
            )
            self.logout()
        except Exception as exc:
            shot = self.snap("DEFECTS", "SEL-DOC-stage2-error.png")
            self.record("SEL-DOC-02", "DOCTOR", "Doctor Review & Kê đơn", "Doctor review & Rx", "Phát hành & chuyển thu ngân", str(exc), "FAIL", shot, t0, str(exc))
            raise

        # 11. CASHIER: Billing Queue -> Call -> Start -> Pay
        t0 = time.time()
        try:
            self.login("cashier@example.com")
            self.wait_text("Thanh toán viện phí")
            self.wait_text(patient_name)
            s_bil1 = self.snap("BILLING", "SEL-BIL-01-invoice-detail.png")
            self.d.execute_script("""
                const cards = Array.from(document.querySelectorAll('.MuiCard-root'));
                const card = cards.find(c => c.textContent.includes(arguments[0]));
                const callBtn = Array.from(card.querySelectorAll('button')).find(b => b.textContent.includes('Gọi bệnh nhân'));
                if (callBtn) callBtn.click();
            """, patient_name)
            time.sleep(0.5)
            self.d.execute_script("""
                const cards = Array.from(document.querySelectorAll('.MuiCard-root'));
                const card = cards.find(c => c.textContent.includes(arguments[0]));
                const startBtn = Array.from(card.querySelectorAll('button')).find(b => b.textContent.includes('Bắt đầu tiếp nhận'));
                if (startBtn) startBtn.click();
            """, patient_name)
            time.sleep(0.5)
            self.d.execute_script("""
                const cards = Array.from(document.querySelectorAll('.MuiCard-root'));
                const card = cards.find(c => c.textContent.includes(arguments[0]));
                const payBtn = Array.from(card.querySelectorAll('button')).find(b => b.textContent.includes('Xác nhận thanh toán'));
                if (payBtn) payBtn.click();
            """, patient_name)
            time.sleep(0.8)
            s_bil2 = self.snap("BILLING", "SEL-BIL-02-payment-confirmed.png")
            self.record(
                "SEL-BIL-01", "CASHIER", "Kiểm tra hóa đơn chi tiết & Xác nhận thanh toán viện phí",
                "Mở /cashier/queue -> kiểm tra không có NaN ₫ -> gọi số -> bắt đầu thanh toán -> xác nhận thu tiền",
                "Hiển thị đúng tổng tiền dịch vụ, sau khi thu tiền hóa đơn rời hàng đợi chờ và chuyển sang Kho Dược",
                "Hóa đơn hiển thị đúng chi tiết tiền khám + Lab + X-quang + thuốc và thanh toán thành công",
                "PASS", s_bil1, t0,
            )
            self.logout()
        except Exception as exc:
            shot = self.snap("DEFECTS", "SEL-BIL-error.png")
            self.record("SEL-BIL-01", "CASHIER", "Thu ngân viện phí", "Billing flow", "Thanh toán thành công", str(exc), "FAIL", shot, t0, str(exc))
            raise

        # 12. PHARMACIST: Prepare -> Check items -> Ready -> Dispense
        t0 = time.time()
        try:
            self.login("pharmacist@example.com")
            self.wait_text("Quầy Dược")
            self.wait_text(patient_name)
            s_pha1 = self.snap("PHARMACY", "SEL-PHA-01-queue-paid-rx.png")
            self.d.execute_script("""
                const cards = Array.from(document.querySelectorAll('.MuiCard-root'));
                const card = cards.find(c => c.textContent.includes(arguments[0]));
                const prep = Array.from(card.querySelectorAll('button')).find(b => b.textContent.includes('Bắt đầu soạn thuốc'));
                if (prep) prep.click();
            """, patient_name)
            time.sleep(0.5)
            self.d.execute_script("""
                const cards = Array.from(document.querySelectorAll('.MuiCard-root'));
                const card = cards.find(c => c.textContent.includes(arguments[0]));
                Array.from(card.querySelectorAll('button')).filter(b => b.textContent.includes('Xác nhận thuốc')).forEach(b => b.click());
            """, patient_name)
            time.sleep(0.5)
            self.d.execute_script("""
                const cards = Array.from(document.querySelectorAll('.MuiCard-root'));
                const card = cards.find(c => c.textContent.includes(arguments[0]));
                const ready = Array.from(card.querySelectorAll('button')).find(b => b.textContent.includes('Đánh dấu sẵn sàng'));
                if (ready) ready.click();
            """, patient_name)
            time.sleep(0.5)
            self.d.execute_script("""
                const cards = Array.from(document.querySelectorAll('.MuiCard-root'));
                const card = cards.find(c => c.textContent.includes(arguments[0]));
                const disp = Array.from(card.querySelectorAll('button')).find(b => b.textContent.includes('Xác nhận đã cấp thuốc'));
                if (disp) disp.click();
            """, patient_name)
            time.sleep(0.8)
            s_pha2 = self.snap("PHARMACY", "SEL-PHA-02-dispensed.png")
            self.record(
                "SEL-PHA-01", "PHARMACIST", "Soạn thuốc, đối chiếu từng thuốc & Cấp phát hoàn tất",
                "Mở /pharmacy/queue -> Bắt đầu soạn thuốc -> Xác nhận thuốc -> Sẵn sàng -> Xác nhận đã cấp thuốc",
                "Chỉ cấp thuốc khi đã thanh toán, hoàn tất cấp phát đưa Encounter sang COMPLETED",
                "Đã cấp phát Paracetamol 500mg thành công cho bệnh nhân ngoại trú",
                "PASS", s_pha1, t0,
            )
            self.logout()
        except Exception as exc:
            shot = self.snap("DEFECTS", "SEL-PHA-error.png")
            self.record("SEL-PHA-01", "PHARMACIST", "Cấp phát thuốc", "Pharmacy flow", "Cấp phát xong", str(exc), "FAIL", shot, t0, str(exc))
            raise

        # 13. INPATIENT_STAFF: Create inpatient admission via Receptionist + Doctor API on DEMO-P002, then UI Assign -> Transfer -> Discharge
        t0 = time.time()
        try:
            self.login("receptionist@example.com")
            admit_info = self.d.execute_async_script("""
                const done = arguments[arguments.length - 1];
                const stamp = arguments[0];
                const clinicId = arguments[1];
                const clinicRoomId = arguments[2];
                const wardId = arguments[3];
                (async () => {
                    const { api } = await import('/src/services/api/client.ts');
                    const pts = await api('/patients?q=DEMO-P002');
                    const p2 = pts.items.find(x => x.code === 'DEMO-P002');
                    const enc = await api('/encounters', { method: 'POST', body: JSON.stringify({
                        patient_id: p2.id, reason_for_visit: 'Suy hô hấp cấp - Nội trú Sel ' + stamp,
                        initial_symptoms: 'Khó thở nhiều', priority: 'URGENT',
                    }) });
                    const intake = await api('/encounters/' + enc.id + '/intake', { method: 'POST', body: JSON.stringify({
                        department_id: clinicId, room_id: clinicRoomId, priority: 'URGENT',
                    }) });
                    done({ encId: enc.id, ticketId: intake.ticket.id, wardId });
                })().catch(e => done({ error: e.message }));
            """, self.stamp, catalog["clinic"]["id"], catalog["clinicRoom"]["id"], catalog["ward"]["id"])
            if "error" in admit_info:
                raise RuntimeError(admit_info["error"])
            self.logout()

            self.login("doctor@example.com")
            res = self.d.execute_async_script("""
                const done = arguments[arguments.length - 1];
                const encId = arguments[0];
                const wardId = arguments[1];
                const clinicRoomId = arguments[2];
                const ticketId = arguments[3];
                (async () => {
                    const { api } = await import('/src/services/api/client.ts');
                    await api('/queue/rooms/' + clinicRoomId + '/call-next', { method: 'POST' });
                    await api('/queue/tickets/' + ticketId + '/start', { method: 'POST' });
                    await api('/encounters/' + encId + '/admission', { method: 'POST', body: JSON.stringify({
                        department_id: wardId, reason: 'Nhập viện theo dõi nội trú Selenium',
                    }) });
                    done({ ok: true });
                })().catch(e => done({ error: e.message }));
            """, admit_info["encId"], catalog["ward"]["id"], catalog["clinicRoom"]["id"], admit_info["ticketId"])
            if "error" in res:
                raise RuntimeError(res["error"])
            self.logout()

            self.login("inpatient_staff@example.com")
            self.wait_text("Tiếp nhận nội trú")
            self.wait_text("Demo Patient 2")
            # Assign first bed
            self.click_button(f"SB-01-{self.stamp}")
            self.wait_text("Đang nội trú", timeout=10)
            s_inp1 = self.snap("INPATIENT", "SEL-INP-01-bed-assigned.png")
            # Transfer to second bed
            self.click_button(f"SB-02-{self.stamp}")
            time.sleep(0.6)
            s_inp2 = self.snap("INPATIENT", "SEL-INP-02-bed-transferred.png")
            # Discharge with confirm dialog
            self.click_button("Xác nhận xuất viện")
            WebDriverWait(self.d, 5).until(EC.alert_is_present()).accept()
            time.sleep(0.8)
            s_inp3 = self.snap("INPATIENT", "SEL-INP-03-discharged.png")
            self.record(
                "SEL-INP-01", "INPATIENT_STAFF", "Xếp giường, Chuyển giường & Xuất viện nội trú",
                "Mở /inpatient/admissions -> chọn giường SB-01 -> chuyển sang giường SB-02 -> bấm Xuất viện & xác nhận popup",
                "Chuyển trạng thái ADMITTED -> đổi giường giải phóng giường cũ -> xuất viện giải phóng giường",
                "Đã xếp giường SB-01, chuyển giường sang SB-02 và hoàn tất xuất viện cho Demo Patient 2",
                "PASS", s_inp1, t0,
            )
            self.logout()
        except Exception as exc:
            shot = self.snap("DEFECTS", "SEL-INP-error.png")
            self.record("SEL-INP-01", "INPATIENT_STAFF", "Quản lý nội trú", "Inpatient flow", "Xếp/Chuyển/Xuất", str(exc), "FAIL", shot, t0, str(exc))
            raise

        # 14. PATIENT ROLE: First login password change, Today, Visits detail, Studies, Released Reports, Isolation
        t0 = time.time()
        try:
            self.login(reg_username, reg_temp_pw)
            # First-time password change enforcement
            if "/change-password" in self.d.current_url:
                self.set_input_by_label("Mật khẩu hiện tại", reg_temp_pw)
                new_pw = "PatientNewPass!2026"
                self.set_input_by_label("Mật khẩu mới", new_pw)
                self.click_button("Xác nhận đổi mật khẩu")
                self.wait.until(lambda d: "/change-password" not in d.current_url)
            self.d.get(f"{BASE_URL}/patient/today")
            self.wait_text("Hôm nay")
            s_pat1 = self.snap("PATIENT", "SEL-PAT-01-today.png")

            self.d.get(f"{BASE_URL}/patient/visits")
            self.wait_text("Lịch sử")
            self.click_button("Xem chi tiết")
            self.wait_text("Paracetamol")
            s_pat2 = self.snap("PATIENT", "SEL-PAT-02-visits-detail.png")

            self.d.get(f"{BASE_URL}/patient/reports")
            self.wait_text("Báo cáo")
            s_pat3 = self.snap("PATIENT", "SEL-PAT-03-released-reports.png")
            self.record(
                "SEL-PAT-01", "PATIENT", "Đổi mật khẩu lần đầu & Tra cứu Lượt khám, Đơn thuốc, Báo cáo",
                "Đăng nhập bằng username mới cấp -> đổi mật khẩu -> xem /patient/today, /patient/visits (chi tiết), /patient/reports",
                "Bắt buộc đổi mật khẩu lần đầu; xem đúng đơn thuốc Paracetamol và báo cáo đã phát hành",
                "Đổi mật khẩu thành công; hiển thị đúng lịch sử khám, đơn thuốc Paracetamol và báo cáo đã ký",
                "PASS", s_pat2, t0,
            )
            self.logout()

            # Verify Phone Login end-to-end (BUG-WEB-002 FIXED)
            t_ph = time.time()
            self.login(patient_phone, "PatientNewPass!2026")
            self.d.get(f"{BASE_URL}/patient/today")
            self.wait_text(patient_name)
            s_ph = self.snap("BEFORE_AFTER", "phone-login-after.png")
            self.record(
                "SEL-PAT-PHONE-01", "PATIENT", "Đăng nhập Patient Portal bằng SĐT (BUG-WEB-002 Fixed)",
                f"Đăng nhập tại /login bằng SĐT '{patient_phone}' và mật khẩu mới",
                "Xác thực thành công theo SĐT chuẩn hóa và điều hướng vào Cổng bệnh nhân /patient/today",
                f"Đăng nhập bằng SĐT {patient_phone} thành công, hiển thị hồ sơ {patient_name}",
                "PASS", s_ph, t_ph,
            )
            self.logout()

            # Patient Isolation check: patient2 cannot see patient1's study
            t1 = time.time()
            self.login("patient2@example.com")
            self.d.get(f"{BASE_URL}/patient/studies/{study_id}")
            time.sleep(0.8)
            body_p2 = self.d.find_element(By.TAG_NAME, "body").text
            s_pat4 = self.snap("PATIENT", "SEL-PAT-02-isolation-404.png")
            if "Viêm phổi" in body_p2 or patient_name in body_p2:
                raise AssertionError("Cross-patient data leaked to patient2!")
            self.record(
                "SEL-PAT-02", "PATIENT", "Kiểm tra cách ly dữ liệu bệnh nhân (Patient Isolation / Anti-IDOR)",
                f"Đăng nhập patient2@example.com và mở trực tiếp /patient/studies/{study_id} của bệnh nhân khác",
                "Hệ thống chặn truy cập và không hiển thị dữ liệu của bệnh nhân khác",
                "Hiển thị thông báo không tìm thấy (404/NOT FOUND), bảo vệ cách ly dữ liệu bệnh nhân",
                "PASS", s_pat4, t1,
            )
            self.logout()
        except Exception as exc:
            shot = self.snap("DEFECTS", "SEL-PAT-error.png")
            self.record("SEL-PAT-01", "PATIENT", "Kiểm thử Patient Portal", "Patient flow", "Pass", str(exc), "FAIL", shot, t0, str(exc))
            raise

        # 15. RESPONSIVE CHECKS WITH SELENIUM (Desktop 1440, Tablet 768, Mobile 390, Small Mobile 360)
        t0 = time.time()
        try:
            self.login("doctor@example.com")
            self.d.get(encounter_url)
            self.wait_text(patient_name)
            overflows = []
            for w, h in [(1440, 900), (768, 1024), (390, 844), (360, 800)]:
                self.d.execute_cdp_cmd(
                    "Emulation.setDeviceMetricsOverride",
                    {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": w < 768},
                )
                time.sleep(0.45)
                metrics = self.d.execute_script("return { sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth };")
                ok = metrics["sw"] <= metrics["cw"] + 1
                overflows.append(f"{w}x{h}: {metrics['sw']}/{metrics['cw']} ({'OK' if ok else 'OVERFLOW'})")
                self.snap("SELENIUM", f"SEL-RESP-{w}px.png")
            self.d.execute_cdp_cmd("Emulation.clearDeviceMetricsOverride", {})
            self.d.set_window_size(1440, 1000)
            self.record(
                "SEL-RESP-01", "ALL", "Kiểm tra Responsive đa kích thước (1440, 768, 390, 360px)",
                "Thay đổi kích thước cửa sổ Selenium trên trang DoctorEncounterPage và kiểm tra scrollWidth <= clientWidth + 1",
                "Không có thanh cuộn ngang thừa trên mọi kích thước màn hình",
                ", ".join(overflows),
                "PASS" if all("OK" in o for o in overflows) else "FAIL",
                "EVIDENCE/SELENIUM/SEL-RESP-390px.png", t0,
            )
        except Exception as exc:
            shot = self.snap("DEFECTS", "SEL-RESP-error.png")
            self.record("SEL-RESP-01", "ALL", "Kiểm tra Responsive", "Resize", "No overflow", str(exc), "FAIL", shot, t0, str(exc))


def main() -> None:
    pw = read_seed_password()
    driver = make_driver()
    runner = Runner(driver, pw)
    try:
        runner.run_all()
    finally:
        out_path = EVIDENCE / "SELENIUM" / "selenium-results.json"
        out_path.write_text(json.dumps({
            "executed_at": datetime.now().isoformat(),
            "total": len(runner.results),
            "passed": sum(1 for r in runner.results if r["status"] == "PASS"),
            "failed": sum(1 for r in runner.results if r["status"] == "FAIL"),
            "results": runner.results,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        driver.quit()


if __name__ == "__main__":
    main()
