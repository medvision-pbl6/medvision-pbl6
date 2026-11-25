# Báo cáo Kiểm thử Chuyên sâu Vòng 2 (Deep Adversarial, Concurrency Torture & Multi-Role Live E2E)

- **Ngày thực hiện:** 25/11/2026
- **Nhánh cơ sở:** `dev` (hậu tích hợp 3 Đợt vá lỗi Vòng 1 + PR #8 `Huy_hermes` tại commit `0f381cc`)
- **Phạm vi:** Kiểm toán vùng giao thoa PR #8 (`Huy_hermes`), Tấn công phân quyền ma trận vai trò (RBAC/IDOR Red-Team & Fuzzing), Tra tấn đồng thời trên PostgreSQL 18.6 thật, Kiểm thử trình duyệt Chrome thực tế liên hoàn 7 vai trò (34 màn hình Desktop & Mobile) theo chuẩn WCAG 2.2 Level AA, và tự động khắc phục theo chu trình TDD nghiêm ngặt (`Red -> Green -> Refactor`).

---

## 1. Tổng quan Kết quả Định lượng Vòng 2

| Hạng mục Kiểm chứng | Công cụ / Môi trường thực thi | Kết quả Thực nghiệm |
| --- | --- | --- |
| **Backend Static Lint** | `ruff check .` (`ruff 0.16.6`) | **0 lỗi** (`All checks passed!`) |
| **Backend Type Check** | `mypy app` (`mypy 2.3.1`, 96 tệp nguồn) | **0 lỗi** (`Success: no issues found in 96 source files`) |
| **Backend Integration, Adversarial & Concurrency** | `pytest -v` trên PostgreSQL 18.6 thật + Redis 8.2.9 | **71/71 PASSED** (63 bài cũ giữ nguyên + 8 bài Red-Team/Torture mới) |
| **Database Schema & ForeignKey Index Parity** | Đối chiếu `Base.metadata` ↔ `information_schema` & `pg_index` (49 bảng) | **0 cột lệch kiểu/độ dài/nullability (`orm_drifts = []`), 0 FK thiếu index (`unindexed_fks = []`)** |
| **Alembic Migration Lifecycle** | `0016` -> `0017_round2_fk_indexes` -> `downgrade -1` -> `upgrade head` | **100% thành công hai chiều** |
| **Frontend Lint & TypeScript** | `npm run lint` (`ESLint`) & `npm run typecheck` (`tsc 7.0.2`) | **0 lỗi, 0 cảnh báo** |
| **Frontend Unit, i18n & WCAG Palette** | `npm test` (`Vitest 5.1.1`) | **10/10 PASSED** |
| **Frontend Production Build & Security Audit** | `npm run build` (`Vite 8.1.0`) & `npm audit --omit=dev` | **Build sạch (`3.22s`), `0 vulnerabilities`** |
| **Live Browser Multi-Role E2E & WCAG 2.2 AA** | Chrome CDP thật (7 vai trò × Desktop `1440x900` & Mobile `375x812` = **34 màn hình**) | **0 `console.error`, 0 `pageerror`, 0 HTTP `4xx`/`5xx`, 0 lỗi mạng, 0 lỗi tương phản `< 4.5:1`, 0 `overflowX`, 0 input/button thiếu nhãn** |

---

## 2. Kết quả Hạng mục 1: Kiểm toán Chuyên sâu Vùng Giao thoa PR #8 (`Huy_hermes`)

Đã rà soát từng dòng mã của toàn bộ tệp thuộc PR #8 và vùng giao thoa hậu merge:
- **Backend & Worker:** `backend/app/modules/hermes/demo_routes.py`, `workup_routes.py`, `workup_handoff.py`, `hermes/models.py`, `hermes/routes.py`, `ai_results/models.py`, `hospital/care_routes.py`, `hospital/routes.py`, `workers/tasks.py`, migrations `0013`–`0017`.
- **Frontend & Đa ngôn ngữ:** `HermesE2Demo.tsx`, `HermesClinicalWorkup.tsx`, `AnalysisPanel.tsx`, `StudyDetailPage.tsx`, `StudySetupPage.tsx`, `vi/study.json`, `en/study.json`, `vi/common.json`, `en/common.json`.

### Đánh giá Bảo mật Kiến trúc của PR #8
1. **Cô lập môi trường & Xác thực:** Toàn bộ 7 endpoint trong `demo_routes.py` và 2 endpoint trong `workup_routes.py` đều bắt buộc xác thực JWT kèm kiểm tra vai trò `"DOCTOR" in actor.roles` (`ANONYMOUS` nhận `401`, mọi vai trò khác gồm `PATIENT`, `RECEPTIONIST`, `CASHIER`, `PHARMACIST`, `LAB_STAFF`, `IMAGING_STAFF`, `STAFF`, `ADMIN` đều bị chặn `403`). Khi `APP_ENV != "development"`, demo tổng hợp bị khóa hoàn toàn.
2. **Chống SSRF & Lộ PHI ra kênh ngoài:** Hàm `_base_url()` khóa cứng giao thức `http`, cổng `18762`, chỉ chấp nhận `127.0.0.1` hoặc `host.docker.internal`, từ chối mọi thông tin xác thực nhúng (`username`/`password`), đường dẫn phụ hoặc query string (`503 HERMES_DEMO_ENDPOINT_INVALID`). Payload gửi đi chỉ chứa 14 điểm số `CANONICAL_CLASSES`, tuyệt đối không chứa tên bệnh nhân, mã ca, ảnh DICOM hay ghi chú lâm sàng.
3. **Tương thích Immutability Trigger & Worker:** `tasks.py` (`process_ai`, `process_hermes`) nhả khóa giao dịch PostgreSQL trước khi gọi HTTP sang AI/Hermes và kiểm tra lại trạng thái `Study` dưới `SELECT ... FOR UPDATE` trước khi ghi kết quả; không xung đột với trigger bất biến `medvision_deny_mutation()`.

*(Các điểm lệch ngầm phát hiện tại vùng giao thoa đã được tái hiện bằng test đỏ và khắc phục triệt để tại Mục 6 bên dưới.)*

---

## 3. Kết quả Hạng mục 2: Ma trận Phân quyền RBAC, IDOR Red-Team & Fuzzing (`test_round2_adversarial_rbac_idor.py`)

Bộ kiểm thử tự động `backend/tests/test_round2_adversarial_rbac_idor.py` đóng vai đầy đủ **11 thực thể** (`ANONYMOUS`, `PATIENT_A`, `PATIENT_B`, `RECEPTIONIST`, `CASHIER`, `PHARMACIST`, `LAB_STAFF`, `IMAGING_STAFF`, `DOCTOR_ROOM_1`, `DOCTOR_ROOM_2`, `ADMIN`):

1. **Horizontal IDOR (Ngang cấp):**
   - `PATIENT_A` cố truy cập hồ sơ lượt khám (`/encounters/{id}`), tệp PDF xét nghiệm (`/diagnostic-items/{id}/attachments`, `/diagnostic-attachments/{id}/file`), ca chụp & ảnh gốc DICOM (`/studies/{id}`, `/imaging/instances/{id}/file`), báo cáo X-quang (`/studies/{id}/reports`, `/reports/released/{id}`) và thông báo (`/notifications/{id}/read`) của `PATIENT_B` -> **100% bị chặn `403`/`404`**, không rò rỉ sự tồn tại tài nguyên.
   - `DOCTOR_ROOM_1` (được phân công `Phòng khám 1`) cố đọc hàng đợi, gọi số, bắt đầu khám của `Phòng khám 2` hoặc ghi đè phiếu khám, chỉ định CLS, chẩn đoán, ký/phát hành báo cáo X-quang đang do `DOCTOR_ROOM_2` phụ trách -> **100% bị chặn `403` (`ROOM_NOT_ASSIGNED` / `ENCOUNTER_DOCTOR_MISMATCH` / `NOT_ASSIGNED`)**.
2. **Vertical Privilege Escalation (Leo thang đặc quyền dọc):**
   - `RECEPTIONIST`, `LAB_STAFF`, `IMAGING_STAFF` gọi `GET /api/v1/patients/{id}` chỉ nhận định danh đã che (`citizen_id_masked`, `insurance_number_masked`) và mảng rỗng cho `medical_history` / `medications`; `CASHIER`, `PHARMACIST`, `PATIENT` bị chặn `403`.
   - Mọi vai trò phi bác sĩ gọi các API lâm sàng (`PUT /consultation`, `GET/POST /decision-support`, `POST /orders`, `POST /diagnosis`, `POST /treatment`, `POST /review/*`, `POST /reports/*`) đều bị từ chối `403`.
   - Cách ly chéo kỹ thuật viên: `IMAGING_STAFF` không thể nhập kết quả `LAB` hay xem hàng đợi `LAB` (`403`); `LAB_STAFF` không thể tạo ca DICOM `IMAGING` hay xem hàng đợi `IMAGING` (`403`).
3. **Session Replay, Unicode Tiếng Việt, SQLi/XSS & Numeric Overflow Fuzzing:**
   - Phát lại (replay) `medvision_refresh` token cũ sau khi đã xoay vòng lập tức trả `401` **và thu hồi toàn bộ họ phiên (`family_id`)**; đổi mật khẩu thu hồi ngay lập tức phiên ở trình duyệt khác (`401`).
   - Chuỗi tên tiếng Việt phức tạp kèm payload SQLi/XSS (`"Nguyễn Thị Huyền Trân — Đặng Phúc <script>alert(1)</script> '; DROP TABLE patients;--"`), truy vấn tìm kiếm SQLi, chuỗi vượt ngưỡng `> 10.000` ký tự, ngày sinh `< 1900` hoặc tương lai, số tiền âm và số tiền tràn `Numeric(14,2)` (`99999999999999999.99`) đều được xử lý an toàn (`200`/`201` JSON kèm `X-Content-Type-Options: nosniff` + `CSP: default-src 'none'`, hoặc chặn `422 VALIDATION_ERROR`, **0 lỗi `500`**).

---

## 4. Kết quả Hạng mục 3: Tra tấn Đồng thời (Concurrency Torture) & Toàn vẹn Schema (`test_round2_concurrency_torture_and_schema.py`)

Thực thi trực tiếp bằng `asyncio.gather` + `httpx.ASGITransport` mở các kết nối `AsyncSession` độc lập đồng thời vào PostgreSQL 18.6 thật:

1. **10 luồng đồng thời tạo bệnh nhân trùng CCCD & trùng BHYT khác hoa/thường (`dn4...` vs `DN4...`):**
   - Cả hai kịch bản đều trả về chính xác **1 mã `201 Created` và 9 mã `409 Conflict` (`0` lỗi `500`)** nhờ Partial Unique Index `uq_patients_active_citizen_id` và Functional Partial Unique Index `uq_patients_active_insurance_number` trên `upper(btrim(insurance_number))`.
2. **10 luồng đồng thời gọi `POST /api/v1/reception/check-in` cho cùng 1 `patient_id` vào cùng chuyên khoa:**
   - Nhờ khóa hàng `SELECT ... FOR UPDATE` trên `Patient` kết hợp kiểm tra `Encounter` đang hoạt động, kết quả đạt chính xác **1 mã `201 Created`, 9 mã `409 ACTIVE_ENCOUNTER_EXISTS`, 0 lỗi `500`**, và truy vấn kiểm chứng trực tiếp trong DB xác nhận `COUNT(*) = 1` lượt khám đang mở.
3. **Đua song song Bác sĩ ↔ Worker ↔ Kỹ thuật viên ↔ Nội trú (Deadlock Freedom):**
   - `DOCTOR` gọi `POST /studies/{id}/review-without-hermes` cùng lúc `process_hermes(db)` quét hàng đợi -> **0 deadlock, 0 ngoại lệ**, trạng thái `Study` và `HermesRun` nhất quán.
   - `DOCTOR` gọi `POST /reports/{v}/release` (cho chỉ định X-quang `EMERGENCY`) đúng thời điểm `LAB_STAFF` gọi `POST /diagnostic-items/{id}/result` trên cùng 1 `Encounter` -> cả hai trả **`[200, 200]`**, `Encounter` tự động chuyển sang `WAITING_RECONSULTATION` với đúng **1 phiếu hàng đợi `RECONSULTATION`**.
   - 2 `INPATIENT_STAFF` cùng xếp 1 `Bed` cho 2 bệnh nhân nội trú và chuyển giường đồng thời -> trả chính xác **`[200, 409]`**, **0 lỗi Deadlock (`40P01`)**, trạng thái giường trong DB bảo toàn bất biến (`["AVAILABLE", "OCCUPIED", "OCCUPIED"]`).
   - Xác minh bằng truy vấn `FOR UPDATE SKIP LOCKED` từ phiên độc lập chứng minh `demo_routes.run_demo` và `reassess_workup` **đã nhả hoàn toàn khóa dòng `Study` và `HermesDemoWorkup`** trong suốt thời gian chờ HTTP bên ngoài.

---

## 5. Kết quả Hạng mục 4: Kiểm thử Trình duyệt Chrome Thực tế Đa Vai trò & WCAG 2.2 AA (34 Màn hình)

Đã điều khiển trình duyệt **Google Chrome thật** qua giao thức DevTools chạy xuyên suốt **1 ca bệnh liên hoàn qua 7 vai trò** trên cả hai độ phân giải **Desktop (`1440x900`)** và **Mobile (`375x812`)**:

1. **Giai đoạn 1 — Cổng Công khai (`/`) & Trang Đăng nhập (`/login`):** Xác nhận danh sách chuyên khoa động hiển thị từ API, phím `Tab` kích hoạt liên kết bỏ qua điều hướng (`Skip to main content`), hộp thoại *Quên mật khẩu* giữ tiêu điểm bàn phím, cho phép dán (`paste`) số CCCD và đóng sạch bằng phím `Escape`.
2. **Giai đoạn 2 — `RECEPTIONIST` (`/reception/dashboard`):** Thực hiện trọn vẹn quy trình 7 bước tiếp đón bệnh nhân mới; xác minh ô SĐT dùng `type="tel"` (`inputMode="tel"`), ô CCCD và BHYT không chặn sự kiện `paste`, nút hoàn tất khóa chống bấm đúp (`disabled`) ngay khi gửi, và trích xuất tài khoản + mật khẩu tạm một lần từ giao diện.
3. **Giai đoạn 3 — `DOCTOR` (`/doctor/queue` -> `/doctor/encounters/:id`):** Chọn phòng khám, gọi số, bắt đầu khám, nhập khám thực thể + sinh hiệu (tự động tính và hiển thị chỉ số `BMI`), đặt đồng thời chỉ định Xét nghiệm máu (`LAB`) và X-quang ngực thẳng với mức ưu tiên **`EMERGENCY` (`Cấp cứu`)**.
4. **Giai đoạn 4 — `LAB_STAFF` (`/lab/queue`) & `IMAGING_STAFF` (`/imaging/queue` -> `/staff/studies/:id/setup` -> `/staff/studies/:id`):**
   - Kỹ thuật viên xét nghiệm bắt đầu thực hiện, tải tệp PDF kết quả thật lên hồ sơ, nhập chỉ số `13.8 G/L` và xác nhận hoàn tất.
   - Kỹ thuật viên CĐHA tạo ca ảnh DICOM, mở màn hình chuẩn bị ca (`/staff/studies/:id/setup`), tải tệp DICOM `DX`/`PA` chuẩn Part 10, hoàn tất nhập ảnh (`INGESTED`), mở chi tiết ca ảnh và kích hoạt phân tích AI (Worker xử lý hoàn tất bất đồng bộ).
5. **Giai đoạn 5 — `DOCTOR` (`/doctor/studies/:id` -> `/doctor/queue` -> `/doctor/encounters/:id`):** Mở ca ảnh X-quang (nhãn ưu tiên hiển thị đúng tiếng Việt **`Cấp cứu`**, bảng `AnalysisPanel` không phát sinh lỗi `404`), chọn đánh giá độc lập không cần Hermes, nhận ca, ghi nhận quyết định cho từng phát hiện AI, hoàn tất review, soạn báo cáo, ký số và **phát hành báo cáo cho bệnh nhân**; sau đó gọi lại bệnh nhân vào lượt tái khám (`RECONSULTATION`), chốt chẩn đoán ICD-10 (`J20.9`) và kê đơn thuốc ngoại trú chuyển thanh toán.
6. **Giai đoạn 6 — `CASHIER` (`/cashier/queue`) & `PHARMACIST` (`/pharmacy/queue`):** Thu ngân gọi phiếu, bắt đầu thu và xác nhận thanh toán hóa đơn; Dược sĩ bắt đầu soạn thuốc, kiểm nhận thuốc, đánh dấu sẵn sàng và xác nhận cấp phát thuốc hoàn tất lượt khám (`COMPLETED`) — không gặp bất kỳ lỗi giao diện nào với DTO tối thiểu hóa PHI.
7. **Giai đoạn 7 — `PATIENT` mới tạo (`/login` -> `/change-password` -> `/patient/today` -> `/patient/visits` -> `/patient/reports/:id`):** Đăng nhập bằng tài khoản mới cấp, bị chuyển hướng bắt buộc sang `/change-password`, đổi sang mật khẩu cá nhân an toàn, vào `/patient/today` và mở rộng lịch sử khám tại `/patient/visits` xem đầy đủ: chẩn đoán ICD-10, kết quả xét nghiệm `13.8` kèm nút tải PDF, đơn thuốc, trạng thái hóa đơn đã thanh toán, **nội dung báo cáo X-quang đã phát hành** và trang xem chi tiết báo cáo độc lập (`/patient/reports/:id`).

---

## 6. Danh mục 11 Phát hiện Vòng 2 Đã Khắc phục Triệt để (TDD Red -> Green -> Refactor)

| Mã phát hiện | Phân hệ | Mô tả Nguyên nhân gốc | Giải pháp Khắc phục Tận gốc |
| --- | --- | --- | --- |
| **`R2-BUG-01`** | Backend / Concurrency | `POST /api/v1/reception/check-in` chỉ kiểm tra `Encounter.status == "REGISTERED"`, cho phép 10 request đồng thời tạo 10 `Encounter` `WAITING_CONSULTATION` trùng lặp cho cùng bệnh nhân trong cùng chuyên khoa. | Sau khi khóa `Patient` (`FOR UPDATE`), truy vấn `Encounter` chưa `COMPLETED` của bệnh nhân tại khoa đích dưới `with_for_update()` và chặn `409 ACTIVE_ENCOUNTER_EXISTS` (vẫn cho phép tiếp tục định tuyến nếu bản nháp đang ở `REGISTERED`). |
| **`R2-BUG-02`** | Database / Performance | Thiếu 9 B-tree index trên các cột khóa ngoại của bảng Hermes (PR #8) và `ai_findings.instance_id`. | Tạo migration hai chiều `0017_round2_hermes_and_finding_fk_indexes.py` và đồng bộ `index=True` trong `ai_results/models.py` & `hermes/models.py` -> đưa `unindexed_fks` trên toàn bộ 49 bảng về `0`. |
| **`R2-BUG-03`** | Backend / DB Lock | `demo_routes.run_demo` và `reassess_workup` giữ khóa `FOR UPDATE` trên `Study` / `HermesDemoWorkup` xuyên suốt cuộc gọi HTTP `_send_demo` (timeout 100s), xung đột với `idle_in_transaction_session_timeout = 60s`. | Đóng giao dịch đọc (`await db.rollback()` trên `AsyncSession`) trước khi gọi `_send_demo`, sau đó mới khóa `FOR UPDATE`, kiểm tra lại trạng thái và bắt `IntegrityError` (`409`) khi ghi kết quả. |
| **`R2-BUG-04`** | Backend & FE Hermes UI | `GET /studies/{id}/hermes-demo` trả `404` cho `DOCTOR` trên mọi ca khám thường; `AnalysisPanel` render component chỉ dành cho `DOCTOR` khi đăng nhập `ADMIN`; `HermesE2Demo` tạo mới `idempotency_key` mỗi lần retry và thu nhỏ vùng chạm `<Checkbox>` (`p: 0.5`). | `GET /hermes-demo` trả `200 {"available": false, "clinical_use_allowed": false}` cho `DOCTOR` trên ca không phải demo (vẫn giữ `401`/`403` RBAC và `404` nếu ca không tồn tại); truyền `isDoctor` vào `AnalysisPanel`; cố định `idempotency_key` trong `useState` và đảm bảo vùng chạm `>= 44x44px` + `slotProps.input['aria-label']`. |
| **`R2-BUG-05`** | Backend / RBAC & PHI | `GET /api/v1/patients/{id}` kiểm tra quyền `patients.write`, vô tình cho phép `RECEPTIONIST` đọc `medical_history`, `medications` và số CCCD/BHYT nguyên bản. | Thu hẹp điều kiện đọc dữ liệu lâm sàng tại `patients/routes.py` chỉ còn `consultations.write` hoặc `clinical.read`; `RECEPTIONIST` chỉ nhận định danh đã che và mảng lịch sử/thuốc rỗng. |
| **`R2-BUG-06`** | Frontend / i18n | Thiếu khóa dịch thuật VI/EN cho `SKIPPED`, `EMERGENCY`, mã lỗi `HERMES_CLINICAL_PROVIDER_NOT_APPROVED`, `HERMES_UNAVAILABLE_OR_INVALID_OUTPUT`, `timelineReasons` và `study.new.emergency`. | Bổ sung đầy đủ khóa song ngữ trong `vi/common.json`, `en/common.json`, `vi/study.json`, `en/study.json` kèm kiểm thử tự động trong Vitest. |
| **`R2-BUG-07`** | Frontend / RBAC UX | `StudySetupPage.tsx` luôn mount `<ClinicalPanel>` ở bước 0 ngay cả với `IMAGING_STAFF` (không có quyền `clinical.read`), gây 2 lỗi `403` ngầm khi kỹ thuật viên tải ảnh DICOM. | Kiểm tra `me.permissions.includes('clinical.read')` trong `StudySetupPage.tsx`; với `IMAGING_STAFF`, chuyển thẳng tới `<DicomPanel>` không gọi API lâm sàng trái quyền. |
| **`R2-BUG-08`** | Frontend / Patient Portal | `PatientVisitsPage` tại `HospitalPages.tsx` chưa hiển thị mục báo cáo X-quang đã phát hành (`detail.data.studies[].report_version`) dù API Backend đã trả về an toàn. | Bổ sung khối *Báo cáo Chẩn đoán hình ảnh đã phát hành* kèm liên kết xem chi tiết `/patient/reports/:id` ngay trong chi tiết lần khám của bệnh nhân. |
| **`R2-BUG-09`** | Frontend / WCAG 2.2 AA | Token màu `success.main` (`#059669`) trên nền chữ trắng `#FFFFFF` chỉ đạt độ tương phản `3.77:1 < 4.5:1` trên các `<Chip color="success">`. | Chuẩn hóa `emerald` / `success.main` trong `theme.ts` sang `#047857` (`dark: '#065F46'`), nâng tỷ lệ tương phản lên **`5.48:1`** (vượt chuẩn WCAG 2.2 AA `>= 4.5:1`) và khóa bằng bài test Vitest. |
| **`R2-BUG-10`** | Frontend / DOM Semantics | `<Chip>` (`<div>`) đặt bên trong `<Typography variant="body2">` (`<p>`) tại `DoctorEncounterPage.tsx` gây lỗi cấu trúc HTML trên Console. | Chuyển sang `<Typography variant="body2" component="div">`, triệt tiêu hoàn toàn cảnh báo DOM nesting. |
| **`R2-BUG-11`** | Frontend / Async UX & Logout | Các `<TextField select>` phụ thuộc dữ liệu bất đồng bộ thiếu `<MenuItem>` mặc định lúc đang tải gây lỗi Console của MUI; nút *Đăng xuất* chưa hủy các truy vấn polling trước khi xóa phiên. | Bổ sung `<MenuItem>` mặc định an toàn tại `HospitalPages.tsx`, `ReceptionWizard.tsx`, `DoctorEncounterPage.tsx` và gọi `await cache.cancelQueries()` trước `signOut()` trong `Workspace.tsx`. |

---

## 7. Danh sách Tệp Thay đổi trong Vòng 2

- **Database Migration & Models:**
  - `backend/alembic/versions/0017_round2_hermes_and_finding_fk_indexes.py` *(mới)*
  - `backend/app/modules/ai_results/models.py`
  - `backend/app/modules/hermes/models.py`
- **Backend Application & Security:**
  - `backend/app/core/errors.py`
  - `backend/app/modules/hermes/demo_routes.py`
  - `backend/app/modules/hospital/routes.py`
  - `backend/app/modules/patients/routes.py`
- **Backend Automated Test Suites (Round 2):**
  - `backend/tests/test_round2_adversarial_rbac_idor.py` *(mới)*
  - `backend/tests/test_round2_concurrency_torture_and_schema.py` *(mới)*
- **Frontend UI, Accessibility, i18n & Unit Tests:**
  - `frontend/src/app/theme/theme.ts`
  - `frontend/src/components/layout/Workspace.tsx`
  - `frontend/src/features/hospital/DoctorEncounterPage.tsx`
  - `frontend/src/features/hospital/HospitalPages.tsx`
  - `frontend/src/features/hospital/ReceptionWizard.tsx`
  - `frontend/src/features/hospital/types.ts`
  - `frontend/src/features/studies/AnalysisPanel.tsx`
  - `frontend/src/features/studies/HermesClinicalWorkup.tsx`
  - `frontend/src/features/studies/HermesE2Demo.tsx`
  - `frontend/src/features/studies/StudyDetailPage.tsx`
  - `frontend/src/features/studies/StudySetupPage.tsx`
  - `frontend/src/i18n/locales/vi/common.json`
  - `frontend/src/i18n/locales/en/common.json`
  - `frontend/src/i18n/locales/vi/study.json`
  - `frontend/src/i18n/locales/en/study.json`
  - `frontend/src/utils/__tests__/vnMedicalValidation.test.ts`
