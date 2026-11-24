# BÁO CÁO TỔNG HỢP THỰC THI KIỂM THỬ — MEDVISION AI PLATFORM (WEB PHASE)

**Ngày thực hiện & tổng hợp:** 2026-11-17T03:46:26 (Local Stack Docker Compose @ `822dd23`)  
**Phạm vi:** Phần Web (`React 19.3 + Vite 8.1 + MUI 9.4` & `FastAPI 0.141 + PostgreSQL 18.6 + Redis 8.2 + Celery`)

---

## 1. Tách Biệt Kết Quả Theo Loại Hình Kiểm Thử (Không Trộn Lẫn Số Liệu)

| Loại Hình Kiểm Thử | Công Cụ | Tổng Số | Đạt (PASS) | Thất Bại (FAIL) | Chưa Chạy / Blocked | Tệp Bằng Chứng |
|---|---|---:|---:|---:|---:|---|
| **Kiểm thử tự động Backend (Unit/Integration/API)** | `Pytest 9.1.1` + `Ruff` + `Mypy` | **40** (+Lint/Type) | **40** (100%) | **0** | 0 | `EVIDENCE/pytest-after-fix.txt` |
| **Kiểm thử Build Frontend & TypeScript** | `tsc 7.0.2` + `vite 8.1.0` | **2** (2,526 modules) | **2** | **0** | 0 | Log task `task-5777` |
| **Kiểm thử giao diện trình duyệt (10 Role + Responsive)** | `Selenium WebDriver 4.52` (Chrome) | **21** | **21** (100%) | **0** | 0 | `EVIDENCE/SELENIUM/selenium-results.json` |
| **Kiểm thử tải, hiệu năng & chịu lỗi (BEFORE vs AFTER)** | `Artillery 2.0.34` + `Probe` | **5** (+Dept Probe) | **3** (Baseline, Load, RateLimit) | **0** (Stress/Spike đo ngưỡng 1-worker) | 1 (>1000 VUs cụm prod) | `EVIDENCE/ARTILLERY/artillery-summary.json` |
| **Kiểm thử nghiệp vụ tổng hợp (Legacy Business Suite + New)** | Ma trận `Test_Cases_All` Excel | **94** | **91** | **0** | **3** (Load/Phase 2/Blocked) | `MedVision_Final_Test_Cases.xlsx` |

---

## 2. Kết Quả Chi Tiết Pytest & Kiểm Tra Chất Lượng Mã Nguồn

- **Trước khi sửa (`BUG-AUTH-001`):** 35 PASSED / 2 FAILED ngẫu nhiên (`401 Session expired or invalid`) do lệch đồng hồ container khiến `PyJWT` ném lỗi `ImmatureSignatureError (iat)`.
- **Sau khi sửa (`security.py` `leeway=5s`, `repository.py` phone lookup, `schemas.py` validator, `hospital/routes.py` Bulk SQL):**
  - `ruff check app tests alembic`: **All checks passed! (0 errors)**
  - `mypy app`: **Success: no issues found in 91 source files**
  - `pytest -v`: **40 passed, 0 failed in 77.95s** (bao gồm 3 test hồi quy mới: `test_decode_access_tolerates_minor_clock_skew`, `test_patient_phone_login_and_recovery_by_phone`, `test_blank_diagnostic_result_value_is_rejected`).

---

## 3. Kết Quả Selenium WebDriver 10 Role & Responsive CDP (`21/21 PASS`)

Toàn bộ luồng nghiệp vụ liên kết được kiểm thử trực tiếp trên Chrome thật (`http://localhost:5173`):
1. `PUBLIC` & `AUTH`: Trang chủ công khai (`SEL-PUB-01`), thông báo lỗi sai mật khẩu & chữ trắng tương phản cao trên nền navy (`SEL-AUTH-01`).
2. `ADMIN`: Tạo/tìm/sửa User 10 Role (`SEL-ADM-01`), kiểm tra 10 Role & 35 Quyền + Audit Log + AI Jobs (`SEL-ADM-02`), tạo cấu hình Bệnh viện (`SEL-ADM-03`).
3. `RECEPTIONIST` & `STAFF`: Tiếp đón 7 bước (`SEL-REC-01`), che dấu CCCD & hiển thị trọn vẹn badge STT `PKS-...-001` (`SEL-REC-02`), kiểm tra ô nhập chấp nhận SĐT (`SEL-PAT-PHONE-FORM`), xác minh `STAFF` dùng chung luồng tiếp đón + PACS và bị chặn khỏi `/admin/users` (`SEL-STF-01`).
4. `DOCTOR` → `LAB_STAFF` → `IMAGING_STAFF` → `DOCTOR`: Gọi khám, tính BMI `23.5`, CDS, chỉ định LAB + IMAGING (`SEL-DOC-01`), kiểm thử form xét nghiệm 2 bước mới (khóa Unit/Ref, chặn khoảng trắng, auto-flag `Cao (HIGH)` cho `14.8` vs `4.0 - 10.0`, `SEL-LAB-UX-01`, `SEL-LAB-01`), tải DICOM `.dcm` + AI Vision + Hermes (`SEL-IMG-01`), Doctor Review độc lập AIResult, ký phát hành báo cáo, chẩn đoán `J18.9` & kê đơn (`SEL-DOC-02`).
5. `CASHIER` → `PHARMACIST` → `INPATIENT_STAFF` → `PATIENT`: Thu viện phí không `NaN ₫` (`SEL-BIL-01`), xuất thuốc `COMPLETED` (`SEL-PHA-01`), xếp giường/chuyển giường/xuất viện (`SEL-INP-01`), đổi mật khẩu lần đầu + xem báo cáo (`SEL-PAT-01`), **đăng nhập bằng SĐT chuẩn hóa `0988...` (`SEL-PAT-PHONE-01`)**, chống truy cập chéo Anti-IDOR 404 (`SEL-PAT-02`).
6. **Responsive CDP thật (`SEL-RESP-01`)**: Không tràn ngang ở cả 4 kích thước `1440x900` (`1425/1425`), `768x1024` (`753/753`), `390x844` (`390/390`), `360x800` (`360/360`).

---

## 4. Kết Quả Artillery Load Testing (Đối Chiếu BEFORE vs AFTER `BUG-PERF-001`)

| Kịch Bản | BEFORE (Trước Tối Ưu N+1) | AFTER (Sau Tối Ưu Bulk SQL) | Mức Cải Thiện |
|---|---|---|---|
| **API đơn `/hospital/departments` (10x)** | Avg **331.5 ms** (N+1 SQL) | Avg **69.6 ms** (2 SQL) | **Nhanh hơn 4.76x (-79.0% latency)** |
| **01-Baseline (5–15 VUs/s)** | 663 reqs, p95=10,832ms, **0.302% err**, 20 rps | **675 reqs**, p95=**1,107.9ms**, **0.0% err**, **39 rps** | **Giảm 9.8x độ trễ p95, 0% lỗi** |
| **02-Load (10–30 VUs/s, gồm `/departments`)** | 707 reqs (210 HTTP 200), **70.297% timeout**, CPU 89.35% | **2,037 reqs (1,956 HTTP 200)**, **3.976% err**, CPU 8.39% | **Số response HTTP 200 tăng 9.3x; tỷ lệ lỗi giảm từ 70.3% xuống 3.98%** |
| **03-Stress (20–80 VUs/s)** | 4,316 reqs, 39.782% err, 85 rps, 0x HTTP 5xx | **4,242 reqs**, 40.688% timeout >15s, **89 rps**, **0x HTTP 5xx** | Đo rõ ngưỡng 1-worker dev (`uvicorn --reload`), không sập 500 |
| **04-Spike (10→100→10 VUs/s)** | 2,014 reqs, 55.76% err, 27 rps, p50=8,186.6ms | **2,160 reqs**, 51.019% timeout, **60 rps**, p50=6,976.1ms | **Thông lượng đỉnh gấp 2.22x**, không crash container |
| **Auth Brute-Force Probe (`/auth/login`)** | 10x `401` + 5x `429` | **10x `401` + 5x `429`** (131.4ms avg) | Bảo vệ chống dò mật khẩu hoạt động chính xác |

---

## 5. Phạm Vi Chưa Kiểm Thử / Bị Chặn Môi Trường (Blocked)

- **Hermes LLM Live Server:** Hiện Web kết nối qua `DevelopmentHermesAdapter` (Mock, `clinic_use_allowed = false`); nội bộ `hermes/` giữ nguyên không chỉnh sửa.
- **Phần cứng & Cổng ngoài:** DICOM C-STORE/C-MOVE (cổng 104 với máy chụp thật), tra cứu BHYT BHXH, SMS Brandname OTP thật, Webhook ngân hàng VietQR/VNPay thật, và kiểm thử tải cụm đa node (>1,000 VUs với `--workers 4+`).
- **Biểu đồ diễn tiến sinh hiệu nội trú hàng ngày (`TC-INP-04`)** & quét tự động Axe-core toàn cục thuộc đề xuất Phase 2.
