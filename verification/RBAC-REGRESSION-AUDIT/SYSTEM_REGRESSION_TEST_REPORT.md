# BÁO CÁO KIỂM THỬ HỒI QUY TOÀN HỆ THỐNG SAU CHUẨN HÓA RBAC (SYSTEM REGRESSION TEST REPORT)

- **Hệ thống:** MedVision AI Platform — Nền tảng Bệnh viện số & Hỗ trợ Chẩn đoán Hình ảnh X-quang Ngực (`PBL6`)
- **Nhánh làm việc:** `dev` (sau mốc commit `b098158` + bản vá kiểm toán bảo mật & RBAC)
- **Thời điểm hoàn tất kiểm chứng:** `25/11/2026`
- **Kết luận bàn giao:** **`READY FOR MANUAL UAT`**

---

## 1. Môi trường kiểm thử thực tế đã vận hành

| Thành phần | Phiên bản / Cấu hình thực tế | Trạng thái | Ghi chú trung thực về môi trường |
|---|---|---|---|
| **PostgreSQL + pgvector** | `PostgreSQL 16.15` + `pgvector 0.6.0` (WSL2 Ubuntu 24.04) | **PASS** | Docker Desktop daemon trên host Windows đang tắt (`com.docker.service Stopped`), nên hệ thống chạy trực tiếp trên PostgreSQL 16 + `pgvector` thực tế trong WSL2 với DB kiểm thử độc lập `medvision_uat` và `medvision_test_<hex>`, không chạm vào dữ liệu ngoài dự án. |
| **Alembic Migrations** | Head `0012_password_recovery` (đầy đủ 12 bản migration `0001` -> `0012`) | **PASS** | Chạy mới hoàn toàn từ đầu trên cả `medvision_uat` và các DB kiểm thử tạm thời của `pytest`. |
| **Redis Broker / Rate-Limit** | `redis-server` trên WSL2 (`:6379`) | **PASS** | Kiểm chứng trực tiếp Lua rate-limiting (`429 RATE_LIMITED` khi vượt ngưỡng đăng nhập/khôi phục mật khẩu). |
| **Backend Runtime** | `CPython 3.12.3`, `FastAPI 0.141.1`, `SQLAlchemy 2.0.52`, `Pydantic 2.13.5` | **PASS** | Giữ nguyên 100% phiên bản khóa trong `backend/requirements.txt`. |
| **Background Worker (AI / Hermes)** | `celery -A app.workers.tasks.celery_app worker --beat --concurrency=2` (chu kỳ `5.0s` trên Redis DB `3`) + `INTEGRATION_MODE=mock` | **PASS** | Chạy thật tiến trình Celery Worker + Beat với các tệp DICOM 16-bit thực trong `test_data/dicom/` (`384x384`, `148 KB`); đối với HTTP failure/retry/provenance của Real AI Service đã kiểm chứng qua `7/7` bài test trong `tests/test_real_ai.py`. *(Ghi chú: tại repo song song `../Medvision_AI`, thư mục `ai_service/app/__init__.py` hiện đang rỗng `0` byte nên chưa bật HTTP AI container `:8001`).* |
| **Frontend Runtime & Build** | `React 19.3`, `TypeScript`, `Vite 8.1.0`, `MUI` (`http://localhost:5173`) | **PASS** | `tsc -b && vite build` biên dịch thành công `2.526` modules trong `1.78s`, `0` lỗi TypeScript. |
| **Trình duyệt E2E** | Google Chrome Headless (`--headless=new` qua Chrome DevTools Protocol) | **PASS** | Chạy thật trên `http://localhost:5173` kết nối trực tiếp tới `http://localhost:8000`, chụp `37` ảnh màn hình bằng chứng. |

---

## 2. Tổng hợp kết quả kiểm thử theo từng giai đoạn (Phân biệt rõ `PASS` / `FAIL` / `BLOCKED` / `NOT TESTED`)

| Giai đoạn | Hạng mục kiểm tra | Công cụ / Bằng chứng | Kết quả | Chi tiết |
|---|---|---|---|---|
| **Giai đoạn 1** | Rà soát mã nguồn, cấu hình, route guards, RBAC | Kiểm toán tĩnh toàn bộ Backend & Frontend | **PASS** | Không còn role lạ hay permission mồ côi; phát hiện và sửa 8 lỗi phân quyền/rò rỉ dữ liệu/điều chuyển hàng đợi. |
| **Giai đoạn 2** | Đồng bộ RBAC trên PostgreSQL thực tế & chạy `seed.py` 3 lần | `medvision_uat` + `test_rbac_security_audit.py` | **PASS** | Đúng `10` roles, `35` permissions, `64` liên kết `role_permissions`; chạy 3 lần không trùng lặp; thu hồi quyền cũ có hiệu lực tức thì trên cả JWT đã cấp trước đó. |
| **Giai đoạn 3 & 4** | Kiểm thử ma trận 10 vai trò × 35 quyền + Toàn bộ 122 OpenAPI Operations | `RBAC_TEST_MATRIX.csv` (`62/62` dòng) + `ALL_ROUTES_LIVE_RBAC_MATRIX.csv` (`122/122` ops, `1.332` HTTP probes) | **PASS** | 100% đúng đặc tả `ADMIN=3, DOCTOR=16, RECEPTIONIST=6, STAFF=3, CASHIER=4, PHARMACIST=3, LAB_STAFF=6, IMAGING_STAFF=13, INPATIENT_STAFF=6, PATIENT=4`; `0` lỗi HTTP `500` và `0` hổng xác thực trên toàn bộ 122 route. |
| **Giai đoạn 5** | Kiểm thử bảo mật: 401, 403, Anti-IDOR 404, 422, 429, Redaction, Trigger SQL & Race Lock | `test_rbac_security_audit.py` + `deep_live_system_audit.py` + Chrome E2E | **PASS** | Che số CCCD/BHYT; cắt bỏ trường lâm sàng & hóa đơn theo đúng role; chặn giả mạo EXE thành PDF (`422 INVALID_DOCUMENT`); khóa phòng `403 ROOM_NOT_ASSIGNED`; trigger bất biến PostgreSQL chặn xóa/sửa trên cả 6 bảng; khóa cạnh tranh đồng thời `5x` thanh toán (`[200, 422, 422, 422, 422]`) & `5x` xếp giường (`[200, 409, 409, 409, 409]`). |
| **Giai đoạn 6** | Kiểm thử giao diện thực tế cả 10 vai trò & chặn URL trực tiếp | `e2e_browser_audit_results.json` + `screenshots/` | **PASS** | Đúng menu Sidebar cho cả 10 role; gõ trực tiếp URL trái quyền đều bị chặn bởi `<Alert severity="error">`; responsive `1440px` & `390px` hiển thị tốt; F5 giữ phiên ổn định. |
| **Giai đoạn 7 — Luồng A** | Quy trình khám ngoại trú khép kín 14 bước | Chrome E2E (`FlowA_Outpatient`, mã `E-F11FE0CC1B76`) | **PASS** | Tiếp đón -> Sảnh chỉ đọc -> Bác sĩ khám/CDS/chỉ định/tiền sử -> Xét nghiệm PDF -> Tái khám/ICD-10/Đơn thuốc -> Thu ngân gọi số & thu tiền -> Dược cấp phát -> Bệnh nhân tra cứu. |
| **Giai đoạn 7 — Luồng B** | CĐHA + DICOM Viewer + Mock AI/Hermes + Review/Sign/Release | Chrome E2E (`FlowB_Imaging_AI_Report`) | **PASS** | KTV tạo Study, nhập lâm sàng trước chụp, tải DICOM, kiểm chứng Invert trên Viewer, chạy Mock AI & Hermes; Bác sĩ thẩm định độc lập, lưu nháp (BN chưa thấy), ký & phát hành (BN1 thấy, BN2 nhận `404`). |
| **Giai đoạn 7 — Luồng C** | Ưu tiên Cấp cứu (`EMERGENCY`) & Điều trị Nội trú | Chrome E2E (`FlowC_Inpatient`) | **PASS** | Ca `EMERGENCY` tự động vượt trước `ROUTINE`; Bác sĩ lập lệnh nhập viện; Nội trú gán giường -> chuyển giường -> xuất viện hoàn chỉnh. |
| **Giai đoạn 7 — Luồng D** | Quản trị hệ thống, đổi MK lần đầu & thu hồi phiên | Chrome E2E (`FlowD_Admin_Security`) | **PASS** | Tạo danh mục Tầng/Khoa/Phòng/Giường/Dịch vụ; BN mới bắt buộc chuyển tới `/change-password`; đổi role/vô hiệu hóa tài khoản thu hồi ngay token cũ (`401`); Audit Log sạch PII. |
| **Giai đoạn 7 — Luồng E** | Xử lý lỗi, F5 reload, Console/Network runtime check | Chrome DevTools Runtime & Network Monitor | **PASS** | `runtimeExceptions = 0`, `server500Errors = 0`. |
| **Giai đoạn 8** | Kiểm thử kỹ thuật tự động Backend & Frontend | `ruff`, `mypy`, `pytest`, `tsc -b && vite build` | **PASS** | `ruff`: 0 lỗi; `mypy`: 0 lỗi / 91 files; `pytest`: **`43/43 PASSED`** (`66.04s`); Frontend build: **`PASS`** (`1.78s`). |
| **Giai đoạn 10** | Đồng bộ tài liệu & báo cáo tổng hợp Word/Markdown | `ROLE-PERMISSIONS-V2.md`, `06-rbac-architecture.png`, `BaoCao_PBL6_*.docx` | **PASS** | Tất cả bảng số quyền, tuyến đường và biểu đồ kiến trúc RBAC khớp 100% với mã nguồn hiện tại. |
| **Phụ thuộc ngoài phạm vi** | Chạy container Docker Desktop & suy luận GPU Real AI trực tiếp trong phiên E2E | Docker daemon tắt; E2E dùng `INTEGRATION_MODE=mock` | **NOT TESTED (Live Container) / PASS (Contract Tests)** | Docker Desktop daemon trên máy Windows đang tắt nên chạy trực tiếp qua WSL2 PostgreSQL 16 + Redis + CPython 3.12; adapter HTTP tới Real AI đã được kiểm chứng bằng `7/7` bài test trong `tests/test_real_ai.py`. |

---

## 3. Danh sách các tệp đã chỉnh sửa & bổ sung trong đợt kiểm toán

1. [`backend/app/modules/auth/seed.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/modules/auth/seed.py): Chuẩn hóa `ROLE_GRANTS` (10 vai trò / 35 quyền) và bổ sung cơ chế thu hồi quyền dư thừa idempotent trong `role_permissions` (`BUG-RBAC-SYNC-001`).
2. [`backend/app/modules/hospital/routes.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/modules/hospital/routes.py):
   - Khóa chặt quyền gọi số/phục vụ phòng theo đúng chuyên môn `LAB_STAFF` vs `IMAGING_STAFF` vs `WARD` vs `DOCTOR` (`BUG-QUEUE-SCOPE-003`).
   - Bắt buộc kiểm tra `room_type` khi `intake` và `transfer_ticket`, đồng thời cập nhật đồng bộ `encounter.room_id` / `diag_item.destination_room_id` khi chuyển phòng (`BUG-QUEUE-XFER-001`, `BUG-QUEUE-XFER-ROOMID-002`).
   - Ẩn các trường khám lâm sàng trên `GET /encounters` đối với role phi lâm sàng (`BUG-API-LEAK-001`) và ẩn `invoice` trên `GET /encounters/{id}` đối với các role không có quyền viện phí/bác sĩ/chủ hồ sơ (`BUG-API-LEAK-002`).
3. [`backend/app/modules/hospital/care_routes.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/modules/hospital/care_routes.py): Khóa chặt endpoint hỗ trợ quyết định lâm sàng (`decision-support`) và phạm vi xử lý CLS.
4. [`backend/app/modules/patients/routes.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/modules/patients/routes.py) & [`frontend/src/features/patients/PatientDetailPage.tsx`](file:///e:/ĐHNAM4HK1/PBL6/frontend/src/features/patients/PatientDetailPage.tsx): Giới hạn ghi tiền sử y khoa & thuốc đang dùng của bệnh nhân (`ClinicalWriter`) độc quyền cho `DOCTOR` (`consultations.write`) (`BUG-RBAC-HIST-001`).
5. [`frontend/src/components/layout/Workspace.tsx`](file:///e:/ĐHNAM4HK1/PBL6/frontend/src/components/layout/Workspace.tsx) & [`frontend/src/features/hospital/HospitalPages.tsx`](file:///e:/ĐHNAM4HK1/PBL6/frontend/src/features/hospital/HospitalPages.tsx): Đồng bộ Sidebar 10 vai trò, chặn route trực tiếp trái quyền và ẩn nút gọi số phòng khám trên màn hình điều phối chung.
6. [`backend/tests/test_rbac_security_audit.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/tests/test_rbac_security_audit.py), [`backend/tests/test_admin.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/tests/test_admin.py), [`backend/tests/test_patient_study.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/tests/test_patient_study.py): Bổ sung bộ kiểm thử hồi quy RBAC, đồng bộ DB, cắt tỉa dữ liệu nhạy cảm và cô lập hàng đợi.
7. [`docs/ROLE-PERMISSIONS-V2.md`](file:///e:/ĐHNAM4HK1/PBL6/docs/ROLE-PERMISSIONS-V2.md), [`pbl6_report/01_Chuong1_TongQuan.md`](file:///e:/ĐHNAM4HK1/PBL6/pbl6_report/01_Chuong1_TongQuan.md), [`pbl6_report/BaoCao_PBL6_HoanChinh.md`](file:///e:/ĐHNAM4HK1/PBL6/pbl6_report/BaoCao_PBL6_HoanChinh.md): Đồng bộ mô tả quyền và đường dẫn thực tế.

---

## 4. Đánh giá tiêu chí bàn giao (Handover Gate Verification)

- [x] Database kiểm thử thực tế (`medvision_uat`) đã đồng bộ RBAC mới (10 roles, 35 permissions, 0 quyền dư thừa).
- [x] Không còn lỗi `Critical` hoặc `High` đã biết; không có rò rỉ dữ liệu hay leo thang đặc quyền.
- [x] Toàn bộ 10 vai trò và các luồng cốt lõi của bệnh viện (Luồng A, B, C, D, E) đều đã chạy thật trên trình duyệt và đạt `PASS`.
- [x] Frontend build (`tsc -b && vite build`) và Backend (`ruff`, `mypy`, `43/43 pytest`) đều đạt `PASS`.
- [x] Tài liệu phân quyền, báo cáo và bộ 4 tài liệu bàn giao kiểm toán đã đồng bộ đầy đủ.

**KẾT LUẬN CUỐI CÙNG: `READY FOR MANUAL UAT`**
