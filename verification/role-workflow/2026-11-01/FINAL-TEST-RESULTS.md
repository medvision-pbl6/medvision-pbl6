# BÁO CÁO KẾT QUẢ KIỂM THỬ THỰC TẾ (FINAL TEST RESULTS)
**Date:** 2026-11-01  
**Auditor Lead:** Senior Software QA & Security Auditor  
**Workspace:** `e:\ĐHNAM4HK1\PBL6`

---

## 1. Nhật Ký Thực Thi Các Bộ Kiểm Thử (Test Suite Execution Log)

| Test Suite / Lệnh thực thi | Mục tiêu kiểm thử | Số test case | Thời gian chạy | Exit Code | Kết quả | Tệp bằng chứng |
|---|---|---|---|---|---|---|
| `docker exec medvision_backend pytest -v` | Backend Unit & Integration Tests (Admin, Auth, Config, Health, Workflows, Imaging, Integrations, Password Recovery, Patients, Real AI, State Machine) | 35 | 46.24s | 0 | **35/35 PASSED (100%)** | `evidence/pytest-full.txt` |
| `node scripts/verify-hospital-workflow-v2.mjs` | Browser E2E: Tiếp đón, Khám bệnh, Cận lâm sàng, Thu ngân, Nhà thuốc, Nội trú, Hàng đợi di động | 8 | 26.85s | 0 | **8/8 PASSED (100%)** | `evidence/verify-hospital-workflow-v2.txt` |
| `node scripts/verify-hospital-workflow-v2-full.mjs` | Browser E2E Full Workflow: Danh mục E2E, Tiếp nhận, CDS, Xét nghiệm & Tải PDF, Chẩn đoán, Đơn đa thuốc, Thu ngân, Cấp thuốc, Xếp/Chuyển/Trả giường, RBAC Negative | 10 | 48.12s | 0 | **10/10 PASSED (100%)** | `evidence/verify-hospital-workflow-v2-full.txt` |
| `node scripts/verify-functional-web.mjs` | Browser Session & Role Guard Verification: Đăng nhập giao diện, phân quyền 4 nhóm vai trò (`staff`, `doctor`, `patient1`, `admin`) | 5 | 24.31s | 0 | **5/5 PASSED (100%)** | `evidence/verify-functional-web.txt` |
| `node scripts/audit-role-workflows-evidence.mjs` | Comprehensive Role Workflows & UI Evidence: Chụp ảnh 25 màn hình, kiểm thử phân lập dữ liệu bệnh nhân, 7 bài test RBAC Negative | 32 | 52.40s | 0 | **32/32 PASSED (100%)** | `evidence/audit-execution-summary.json` |

---

## 2. Chi Tiết Kết Quả Kiểm Thử Thực Tế Từng Phân Hệ

### 2.1. Backend Pytest Matrix (35/35 PASSED)
- `tests/test_admin.py::test_admin_lifecycle_revokes_sessions_and_audit_is_restricted` $\rightarrow$ **PASSED**
- `tests/test_auth.py` (6 tests: login, refresh rotation, replay revocation, bad creds, password masking, permissions, argon2) $\rightarrow$ **6/6 PASSED**
- `tests/test_config.py` (5 tests: CORS parsing and validation) $\rightarrow$ **5/5 PASSED**
- `tests/test_health.py::test_health` $\rightarrow$ **PASSED**
- `tests/test_hospital_workflow.py` (3 tests: Outpatient flow, priority & admission, minimum patient summary) $\rightarrow$ **3/3 PASSED**
- `tests/test_imaging.py` (2 tests: DICOM pixels lock, upload limits & access) $\rightarrow$ **2/2 PASSED**
- `tests/test_integrations.py` (2 tests: AI/Hermes provenance, failure bounding) $\rightarrow$ **2/2 PASSED**
- `tests/test_password_recovery.py` (2 tests: Verified patient recovery, CCCD masking) $\rightarrow$ **2/2 PASSED**
- `tests/test_patient_study.py` (2 tests: Patient isolation, birthdate validation) $\rightarrow$ **2/2 PASSED**
- `tests/test_public_content.py` (2 tests: Publication lifecycle, expiry & XSS plain text) $\rightarrow$ **2/2 PASSED**
- `tests/test_real_ai.py` (7 tests: Real HTTP failures, claim recovery, heatmap provenance, independent providers) $\rightarrow$ **7/7 PASSED**
- `tests/test_state_machine.py` (2 tests: Doctor signoff release guard, terminal archive) $\rightarrow$ **2/2 PASSED**

### 2.2. Browser E2E Workflows Matrix (10/10 PASSED)
- `CATALOG_SETUP` $\rightarrow$ **PASS** (Tạo tầng, khoa lâm sàng, khoa xét nghiệm, buồng bệnh, dịch vụ xét nghiệm, 2 giường nội trú).
- `OUTPATIENT_REGISTRATION` $\rightarrow$ **PASS** (Đăng ký bệnh nhân mới, tạo lượt khám `ROUTINE`, phân luồng phòng khám).
- `CONSULTATION_CDS_ORDER` $\rightarrow$ **PASS** (Bác sĩ gọi số, bắt đầu khám, nhập sinh hiệu/triệu chứng, chạy gợi ý CDS, chỉ định xét nghiệm).
- `LAB_RESULT_ATTACHMENT` $\rightarrow$ **PASS** (Kỹ thuật viên xét nghiệm tiếp nhận mẫu, đính kèm file PDF, nhập kết quả `12.5 G/L` có cờ `HIGH`).
- `RECONSULT_DIAGNOSIS_TREATMENT` $\rightarrow$ **PASS** (Bác sĩ nhận kết quả, kết luận chẩn đoán mã ICD-10 `J18`, kê đơn 2 loại thuốc).
- `CASHIER_CALL_START_PAY` $\rightarrow$ **PASS** (Thu ngân gọi số, kiểm tra chi tiết hóa đơn, xác nhận thanh toán đủ tiền).
- `MULTI_MED_PHARMACY` $\rightarrow$ **PASS** (Dược sĩ chuyển trạng thái chuẩn bị, tích chọn cấp từng loại thuốc, hoàn tất phát thuốc).
- `ADMISSION_TRANSFER_DISCHARGE` $\rightarrow$ **PASS** (Lượt khám cấp cứu, chỉ định nhập viện, xếp giường `A1`, chuyển giường `A2`, xuất viện và trả giường).
- `FAILURE_RBAC` $\rightarrow$ **PASS** (Thu ngân cố tình gọi API tạo lượt khám bệnh nhân $\rightarrow$ Bị backend từ chối `HTTP 403 Forbidden`).
- `HOSPITAL_WORKFLOW_V2_FULL_BROWSER_E2E` $\rightarrow$ **PASS** (Toàn bộ chuỗi phối hợp giữa 7 vai trò chạy thông suốt không lỗi).

---

## 3. Danh Mục Tệp Ảnh Bằng Chứng Giao Diện Đã Ghi Lại (Evidence Gallery)

Mọi tệp hình ảnh thực tế được lưu trữ trực tiếp trong thư mục `verification/role-workflow/2026-11-01/evidence/`:
1. **Kiểm tra Responsive Viewport:**
   - `viewport-360px.png` (Màn hình điện thoại nhỏ)
   - `viewport-390px.png` (Màn hình điện thoại tiêu chuẩn iPhone/Android)
   - `viewport-768px.png` (Máy tính bảng dọc)
   - `viewport-1024px.png` (Máy tính bảng ngang / Laptop nhỏ)
   - `public-homepage-1440px.png` (Desktop chuẩn)
   - `viewport-1920px.png` (Màn hình Full HD)
2. **Không gian làm việc từng vai trò (Workspaces):**
   - Tiếp đón: `reception-dashboard.png`, `reception-patients.png`, `reception-queue.png`
   - Bác sĩ: `doctor-dashboard.png`, `doctor-queue.png`, `doctor-worklist.png`
   - Xét nghiệm: `lab-queue.png`
   - Chẩn đoán hình ảnh: `imaging-queue.png`, `imaging-studies.png`
   - Thu ngân: `cashier-queue.png`
   - Nhà thuốc: `pharmacy-queue.png`
   - Nội trú: `inpatient-admissions.png`
   - Bệnh nhân: `patient-today.png`, `patient-visits.png`, `patient-dashboard.png`, `patient-reports.png`, `patient-studies.png`
   - Quản trị: `admin-dashboard.png`, `admin-hospital.png`, `admin-users.png`, `admin-roles.png`, `admin-permissions.png`, `admin-audit.png`, `admin-ai-jobs.png`, `admin-public-content.png`

---

## 4. Những Điểm Chưa Thể Xác Minh Ngoài Môi Trường Thử Nghiệm
1. **Thiết bị điện thoại thật quét mã QR ngoài mạng LAN:** Kiểm thử hiện tại xác nhận mã QR mã hóa đúng định dạng URL và cơ chế LocalOnly chặn localhost trên môi trường browser giả lập; việc dùng camera điện thoại vật lý ngoài đời thực phụ thuộc vào việc cấu hình IP mạng Wi-Fi thực tế của bệnh viện.
2. **Tích hợp máy phân tích xét nghiệm tự động LIS:** Môi trường hiện tại mô phỏng nhập kết quả qua Web form của kỹ thuật viên và đính kèm PDF; chưa có máy xét nghiệm phần cứng thật gửi tín hiệu HL7 qua cổng COM/TCP.

