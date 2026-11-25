# Báo cáo Khắc phục Toàn diện 30 Lỗi Kiểm thử theo TDD, Đồng bộ PR #8 (`Huy_hermes`) & Nghiệm thu Hệ thống

- **Ngày hoàn thành:** 25/11/2026
- **Nhánh thực hiện:** `Hoi_dev_AI` (`f837cd7`) → gộp vào `dev` (`0f381cc`)
- **Database Schema Head:** `0016_wave2_indexes` (chuỗi tuyến tính: `0012_password_recovery → 0013_hermes_demo_workup → 0014_hermes_clinical_workup → 0015_wave1_critical → 0016_wave2_indexes`)
- **Phương pháp kỹ thuật:** Áp dụng nghiêm ngặt chu trình **TDD (`Red → Green → Refactor`)**, bảo toàn 100% bài kiểm thử hiện có cùng toàn bộ luồng Hermes PR #8 từ `origin/dev`, không hạ tiêu chuẩn kiểm tra tĩnh và không thay đổi các phiên bản thư viện đã khóa tại `docs/02-TECH-STACK.md`.

---

## 1. Chi tiết Giải pháp Kỹ thuật qua 3 Đợt (Waves)

### 1.1. Đợt 1 — Xử lý Dứt điểm 7 Lỗi 🔴 Critical & Toàn vẹn CSDL (`CRIT-01..07`, `MED-08`)

1. **Bảo mật Bệnh án (PHI) & Phân tách DTO theo Vai trò (`CRIT-01`, `CRIT-02`):**
   - Tại `backend/app/modules/hospital/routes.py`, tách biệt dữ liệu trả về của `GET /api/v1/encounters/{id}` theo ngữ cảnh quyền hạn:
     - Tài khoản `PATIENT` chỉ nhận báo cáo chẩn đoán hình ảnh đã phát hành chính thức (`released_at IS NOT NULL`) và không nhận ghi chú khám nội bộ (`initial_notes`, `physical_examination`).
     - Các vai trò phi lâm sàng (`CASHIER`, `PHARMACIST`, `RECEPTIONIST`) bị chặn hoàn toàn khỏi chẩn đoán ICD-10, tiền sử bệnh, danh sách ca chụp/xét nghiệm chi tiết và số CCCD/BHYT gốc (chỉ nhận định danh đã che `mask_identifier`).
     - Ghi nhận đầy đủ nhật ký kiểm toán `AuditLog` (`encounter.view`, `patient.view`) khi truy xuất chi tiết hồ sơ lâm sàng.
2. **Bảo toàn Định danh Khi Cập nhật Hồ sơ Bệnh nhân (`CRIT-03`):**
   - Chuyển toàn bộ trường trong `PatientUpdate` (`backend/app/modules/patients/schemas.py`) sang kiểu tùy chọn `None` mặc định và dùng `payload.model_dump(exclude_unset=True)` tại `PATCH /api/v1/patients/{id}`, kết hợp mở rộng đầy đủ trường chỉnh sửa trên `frontend/src/features/patients/PatientDetailPage.tsx`.
3. **Migration `0015_wave1_critical` & Trigger Bất biến (`CRIT-04`, `CRIT-05`, `MED-08`):**
   - Tệp `backend/alembic/versions/0015_wave1_critical_schema_and_indexes.py` thực hiện tuần tự an toàn:
     1. Chuyển `patients.citizen_id` và `patients.insurance_number` sang `nullable=True`, chuẩn hóa mọi chuỗi rỗng `""` về `NULL` và khử trùng lặp cũ trước khi đánh chỉ mục.
     2. Tạo Partial Unique Index `uq_patients_active_citizen_id` và `uq_patients_active_insurance_number` (`UPPER(insurance_number)`) chặn tuyệt đối lỗi tạo trùng hồ sơ đồng thời (`TOCTOU`).
     3. Mở rộng ràng buộc `ck_studies_study_priority` thành `priority IN ('ROUTINE','URGENT','EMERGENCY')`.
     4. Gắn trigger `medvision_deny_mutation()` bảo vệ tính bất biến cho `clinical_decision_runs` và `differential_suggestions`.
4. **Triệt tiêu Poison-Pill Hàng đợi Hermes & Khóa Giao dịch An toàn (`CRIT-06`, `CRIT-07`):**
   - Khi bác sĩ gọi `POST /api/v1/studies/{id}/review-without-hermes` (`backend/app/modules/hermes/routes.py`), tự động chuyển các `HermesRun` đang `QUEUED` sang `SKIPPED`; đồng thời `process_hermes` (`backend/app/workers/tasks.py`) kiểm tra trạng thái ca chụp trước và sau khi gọi HTTP.
   - Giải phóng giao dịch khóa dòng `FOR UPDATE` trước khi đọc đĩa / gọi HTTP sang AI Service hoặc Hermes và trước khi stream tệp DICOM / tài liệu xét nghiệm lên kho lưu trữ (`imaging/routes.py`, `laboratory/documents.py`).
   - Sắp xếp tăng dần danh sách UUID của `Room` (khi kê chỉ định đa dịch vụ) và `Bed` (khi chuyển giường nội trú) trước khi `with_for_update()` để loại bỏ nguy cơ Deadlock chéo.
   - Cấu hình `pool_pre_ping=True`, `pool_size=10`, `max_overflow=20`, `pool_timeout=30`, `pool_recycle=1800` kèm `lock_timeout=10000`, `statement_timeout=60000`, `idle_in_transaction_session_timeout=60000` tại `backend/app/db/session.py`.

---

### 1.2. Đợt 2 — Xử lý 12 Lỗi 🟠 High: Check-in Nguyên tử, RBAC, Validation VN, 18 FK Indexes & QA Tools (`HIGH-01..12`)

1. **Giao dịch Tiếp đón Nguyên tử & Thiết kế Đặt lịch Trực tuyến (`HIGH-01`, `HIGH-08`):**
   - Bổ sung API một chạm `POST /api/v1/reception/check-in` (`backend/app/modules/hospital/routes.py`) thực hiện trọn gói *Đăng ký bệnh nhân + Tạo lượt khám + Phân phòng & Cấp số thứ tự* trong một giao dịch duy nhất (tự động `rollback` sạch sẽ nếu phòng khám không hợp lệ), tích hợp trực tiếp vào `ReceptionWizard.tsx`.
   - Biên soạn tài liệu thiết kế kiến trúc độc lập `docs/ONLINE-APPOINTMENT-DESIGN.md` định nghĩa lược đồ đặt lịch trực tuyến chống đặt trùng khung giờ bác sĩ.
2. **Phân quyền Tệp Xét nghiệm, Thu hồi Phiên & Che PII trên Log/API (`HIGH-02..05`, `HIGH-09..10`):**
   - Cho phép `LAB_STAFF` (theo phòng phụ trách), `DOCTOR` và chính chủ `PATIENT` (sau khi kết quả đạt `VERIFIED`) xem/tải tệp xét nghiệm đính kèm kèm ghi nhận `AuditLog`, chống truy cập chéo (`IDOR`) và bổ sung nút tải tệp trên `DoctorEncounterPage.tsx` & `HospitalPages.tsx`.
   - Thu hồi tức thì toàn bộ `AuthSession` khác của người dùng ngay khi đổi mật khẩu thành công (`POST /api/v1/auth/change-password`) và điều hướng về đúng phân hệ theo vai trò tại `ChangePasswordPage.tsx`.
   - Khóa quyền `Doctor` (`consultations.write`) cho `GET /encounters/{id}/decision-support`.
   - Kích hoạt `setup_logging()` kèm bộ lọc `PiiRedactingFilter` (`backend/app/core/logging.py`) tự động che Bearer token, CCCD 9–12 số và mã BHYT trong log; bổ sung `POST /api/v1/patients/lookup` truyền từ khóa qua JSON body và che cả `citizen_id_masked` lẫn `insurance_number_masked`.
   - Xây dựng `backend/app/core/rate_limit.py` dùng Redis Connection Pool theo vòng lặp sự kiện, chống tấn công Spray theo IP trên `/auth/login` và giới hạn tối đa 5 lần nhập sai CCCD khi lễ tân xác minh khôi phục mật khẩu (`failed_attempts`).
   - Áp dụng `ensure_ticket_service_permission` cho mọi thao tác `complete`/`skip`/`transfer` phiếu hàng đợi, kiểm tra `ensure_assigned_doctor` khi ghi bệnh án và tự động đóng phiếu `IN_SERVICE` khi bác sĩ kết thúc khám.
3. **Boundary Validation Y tế Việt Nam & Migration `0016_wave2_indexes` (`HIGH-06`, `HIGH-07`, `HIGH-11`):**
   - Đồng bộ bộ kiểm tra biên tại `backend/app/core/validation.py` và `frontend/src/utils/vnMedicalValidation.ts`: SĐT Việt Nam (`0[1-9]\d{8,9}` / `+84`), CCCD/CMND (`9` hoặc `12` chữ số), mã BHYT (`15` ký tự hoặc `10` chữ số BHXH), ngày sinh từ `01/01/1900` đến ngày hiện tại theo múi giờ `Asia/Ho_Chi_Minh`, `insurance_valid_to >= insurance_valid_from`, và giới hạn tiền tệ `MAX_MONETARY_AMOUNT = 999999999999.99`.
   - Tạo `backend/alembic/versions/0016_wave2_fk_and_hotpath_indexes.py` bổ sung đủ 18 chỉ mục khóa ngoại, các partial index đường nóng (`ix_ai_jobs_claimable`, `ix_hermes_runs_claimable`, `ix_queue_tickets_room_active`, `uq_staff_assignments_dept_null_room`) và functional index `LOWER(email)` / `LOWER(username)`; đồng thời viết lại các truy vấn hàng đợi thu ngân, nhà thuốc, nội trú và danh sách quản trị người dùng theo cơ chế gom lô (`WHERE ... IN (...)`) triệt tiêu lỗi `N+1`.
4. **Chuẩn hóa Công cụ Kiểm tra Tĩnh & Kiểm thử Đơn vị Frontend (`HIGH-12`):**
   - Thiết lập `frontend/eslint.config.js` (`ESLint 10.15.0` + `@babel/eslint-parser` tương thích hoàn toàn với `TypeScript 7.0.2`), `frontend/vitest.config.ts` và vá lỗ hổng phụ thuộc bắc cầu bằng `overrides` có phạm vi hẹp (tài liệu hóa tại `docs/02-TECH-STACK.md` và `docs/adr/ADR-0007-TRANSITIVE-SECURITY-PATCHES.md`).

---

### 1.3. Đợt 3 — Xử lý 11 Lỗi 🟡 Medium & Low: Security Headers, Async UX, WCAG 2.2 AA & Hardening (`MED-01..07`, `LOW-01..04`)

1. **HTTP Security Headers, Readiness & Container Non-Root (`MED-01`, `MED-04`, `LOW-04`):**
   - Bổ sung middleware gắn `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy` và `Strict-Transport-Security` (khi bật `COOKIE_SECURE`) tại `backend/app/core/errors.py`.
   - Làm sạch phản hồi `503` của `GET /api/v1/ready` (`backend/app/api/v1/health.py`), chỉ ghi chi tiết ngoại lệ nội bộ ở log máy chủ.
   - Khóa bản ghi `DiagnosticOrderItem` khi phát hành báo cáo (`reports/routes.py`) và kiểm tra trạng thái lượt khám trước khi chuyển sang `WAITING_RECONSULTATION` (`MED-04`).
   - Bắt buộc `DOCS_ENABLED=False` khi `APP_ENV != "development"` (`config.py`), bổ sung `backend/Dockerfile` (`USER medvision`), `frontend/Dockerfile` (`USER node`) và `security_opt: [no-new-privileges:true]` trong `compose.yml`.
2. **Timeout Mạng, Trạng thái `QueryState`, Tương phản WCAG 2.2 AA & Hiển thị (`MED-02..03`, `MED-05..07`, `LOW-01..03`):**
   - Gắn `AbortSignal.timeout` (`30s` mặc định / `180s` cho tải tệp nhị phân) và cờ phiên `medvision.has-session` trong `frontend/src/services/api/client.ts` để khách chưa đăng nhập truy cập `/` không phát sinh request lỗi `POST /api/v1/auth/refresh` (`401`); bổ sung `frontend/public/favicon.svg` xóa lỗi `404`.
   - Tích hợp `<QueryState>` và khóa nút bấm `disabled={mutation.isPending}` xuyên suốt `HospitalPages.tsx`, `DoctorEncounterPage.tsx`, `HospitalAdminPage.tsx` và `PublicContentAdminPage.tsx`.
   - Điều chỉnh toàn bộ bảng màu chữ/nhãn phụ và nền dự phòng ảnh trên `PublicHomePage.tsx` đạt tỷ lệ tương phản `>= 4.5:1` (`lowContrastCount = 0` trên cả Desktop & Mobile), hiển thị động chuyên khoa từ API `GET /public/content`, đồng bộ điều hướng vai trò bằng `defaultRouteForRoles` và hiển thị đầy đủ họ tên bác sĩ ký báo cáo (`signed_by_name`).

---

## 2. Xử lý Giao thoa với `origin/dev` (`PR #8 - Huy_hermes`) & Lịch sử Git

Khi đồng bộ với `origin/dev` (`fc88f98`), nhánh `Huy_hermes` vừa gộp PR #8 bổ sung tính năng **Hermes E2 Synthetic Web Demo** và **Hermes Clinical Workup Handoff** (kèm 2 bản migration `0013_hermes_demo_workup` và `0014_hermes_clinical_workup`). Quá trình tích hợp được thực hiện theo nguyên tắc **ưu tiên bảo toàn tuyệt đối phần việc của Huy**:

- Giữ nguyên toàn bộ `HermesE2Demo.tsx`, `HermesClinicalWorkup.tsx`, `demo_routes.py`, `workup_routes.py`, `workup_handoff.py`, cổng chặn `HERMES_CLINICAL_PROVIDER_NOT_APPROVED` và hàm `place_diagnostic_order`.
- Đánh lại số thứ tự 2 bản migration của đợt khắc phục thành `0015_wave1_critical` và `0016_wave2_indexes` nối tiếp ngay sau `0014_hermes_clinical_workup` để duy trì duy nhất 1 `head` tuyến tính trong Alembic.

### Bảng Các Commit Đã Đẩy Lên `origin/Hoi_dev_AI` và Merge Sang `origin/dev`

| Mã Commit | Nhánh | Thông điệp Commit |
| :--- | :---: | :--- |
| `a985954` | `Hoi_dev_AI` | `chore(merge): merge origin/dev (Hermes E2 & clinical workup PR #8) into Hoi_dev_AI` |
| `b436b4e` | `Hoi_dev_AI` | `chore(skills): reorganize agent skills into skillfe & skilltester zones and update AGENTS.md` |
| `575a00d` | `Hoi_dev_AI` | `fix(db-migrations): add migrations 0015 & 0016 for partial unique IDs, 18 FK indexes, and pool timeouts` |
| `385c325` | `Hoi_dev_AI` | `fix(security-backend): enforce session revocation, VN medical validation, PII redaction, IP rate limits, and security headers` |
| `012567d` | `Hoi_dev_AI` | `fix(workflow-workers): add role-scoped encounter DTOs, atomic reception check-in, N+1 batching, and non-blocking workers` |
| `942e086` | `Hoi_dev_AI` | `fix(frontend-qa): configure ESLint 10 & Vitest, enforce VN boundary validation, QueryState UX, and WCAG 2.2 AA contrast` |
| `f837cd7` | `Hoi_dev_AI` | `test(system-qa): add Wave 1-3 TDD integration suites, appointment design spec, and verified TEST_REPORT.md` |
| **`0f381cc`** | **`dev`** | `Merge branch 'Hoi_dev_AI' into dev: khắc phục toàn diện 30 lỗi kiểm thử hệ thống (Bảo mật PHI/RBAC, Migrations 0015-0016, VN Boundary Validation, UI/UX WCAG AA) & đồng bộ Hermes PR #8` |

---

## 3. Bằng chứng Nghiệm thu Toàn Hệ thống (Final QA Gate)

| Hạng mục Nghiệm thu | Lệnh Kiểm chứng Thực tế | Kết quả Đạt được |
| :--- | :--- | :--- |
| **Alembic Linear Head** | `docker compose exec -T backend alembic upgrade head && alembic heads` | ✅ **`0016_wave2_indexes (head)`** (duy nhất 1 head, không phân nhánh) |
| **Backend Static Lint** | `docker compose exec -T backend ruff check .` | ✅ **`All checks passed!`** (`0` lỗi) |
| **Backend Typecheck** | `docker compose exec -T backend mypy app` | ✅ **`Success: no issues found in 96 source files`** (`0` lỗi) |
| **Backend Integration Tests** | `docker compose exec -T backend pytest -v` | ✅ **`63 passed`** (`37` bài gốc + `7` bài Hermes PR #8 của Huy + `19` bài TDD Đợt 1–3) |
| **Frontend Dependency Audit** | `docker compose exec -T frontend npm audit --omit=dev` | ✅ **`found 0 vulnerabilities`** |
| **Frontend Lint & Typecheck** | `docker compose exec -T frontend sh -c "npm run lint && npm run typecheck"` | ✅ **`0` lỗi** (`ESLint 10.15.0` + `TypeScript 7.0.2`) |
| **Frontend Unit & Async Tests** | `docker compose exec -T frontend npm test` | ✅ **`8 passed (8)`** (`src/utils/__tests__/vnMedicalValidation.test.ts`) |
| **Frontend Production Build** | `docker compose exec -T frontend npm run build` | ✅ **Build thành công `2530 modules`** (tách riêng chunk `ViewerPage`) |
| **Headless Chrome E2E & WCAG AA** | `node playwright-browser-audit.mjs` (`1440x900` & `375x812`) | ✅ **`0` Console Errors · `0` HTTP 4xx/5xx · `0` Lỗi Contrast WCAG 2.2 AA · `0` Lỗi Touch Target (`< 44x44px`)** |
