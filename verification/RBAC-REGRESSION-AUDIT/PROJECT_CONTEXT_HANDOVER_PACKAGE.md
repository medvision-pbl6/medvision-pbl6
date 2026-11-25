# GÓI TÀI LIỆU CHUYỂN GIAO NGỮ CẢNH DỰ ÁN — ĐỢT CHUẨN HÓA RBAC & KIỂM THỬ HỒI QUY TOÀN HỆ THỐNG
**Mã gói bàn giao:** `verification/RBAC-REGRESSION-AUDIT/PROJECT_CONTEXT_HANDOVER_PACKAGE.md`  
**Dự án:** MedVision AI Platform (`PBL6` — Nền tảng Bệnh viện số & Hỗ trợ Chẩn đoán Hình ảnh X-quang Ngực)  
**Nhánh hiện tại:** `dev` (sau mốc commit `b098158` + thay đổi chuẩn hóa RBAC đang ở working tree)  
**Ngày bàn giao:** `25/11/2026`  
**Trạng thái kiểm định:** **`READY FOR MANUAL UAT`** (`43/43 pytest PASS`, `62/62 RBAC matrix PASS`, `10/10 Role Browser E2E + Flows A–E PASS`, `0` lỗi TypeScript/Ruff/Mypy)

---

## 1. Mục lục & Danh mục đầy đủ gói bàn giao tại `verification/RBAC-REGRESSION-AUDIT/`

Gói bàn giao này hợp nhất toàn bộ báo cáo, ma trận kiểm chứng, kịch bản tự động hóa, bản vá `git diff` và bằng chứng kiểm thử đã khử dữ liệu nhạy cảm:

| STT | Tệp / Thư mục trong gói bàn giao | Vai trò trong gói chuyển giao ngữ cảnh |
|---:|---|---|
| 1 | [`PROJECT_CONTEXT_HANDOVER_PACKAGE.md`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/PROJECT_CONTEXT_HANDOVER_PACKAGE.md) | **Tài liệu trung tâm (tệp này):** Tổng hợp kiến trúc sau chuẩn hóa RBAC, 8 lỗi đã sửa, phân tích Git diff, mã nguồn kiểm thử và giải trình kỹ thuật 5 vấn đề trọng tâm. |
| 2 | [`SYSTEM_REGRESSION_TEST_REPORT.md`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/SYSTEM_REGRESSION_TEST_REPORT.md) | Báo cáo kiểm thử hồi quy toàn hệ thống theo từng giai đoạn (phân tách rõ `PASS` / `FAIL` / `BLOCKED` / `NOT TESTED`). |
| 3 | [`RBAC_SECURITY_AUDIT_REPORT.md`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/RBAC_SECURITY_AUDIT_REPORT.md) | Báo cáo kiểm toán bảo mật chuyên sâu: cơ chế xác thực Argon2id/JWT/Session, ma trận 10 vai trò × 35 quyền, rà soát BFLA/IDOR/Data Redaction/Mass Assignment. |
| 4 | [`RBAC_TEST_MATRIX.csv`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/RBAC_TEST_MATRIX.csv) | Ma trận dữ liệu thực nghiệm `62` dòng (`35` dòng quyền × `10` vai trò = `350` tổ hợp quyền + `27` dòng endpoint chính × `10` vai trò + trạng thái Unauthenticated). |
| 5 | [`MANUAL_UAT_CHECKLIST.md`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/MANUAL_UAT_CHECKLIST.md) | Checklist kiểm thử nghiệm thu thủ công dành cho QA/Product Owner (đầy đủ lệnh chạy Docker & WSL2, 10 tài khoản mẫu không lộ secret, các bước kiểm tra A–D). |
| 6 | [`e2e_browser_audit_results.json`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/e2e_browser_audit_results.json) | Kết quả JSON xuất tự động từ trình duyệt Headless Chrome cho cả 10 vai trò, các URL bị chặn, Luồng A/B/C/D, `runtimeExceptions: []`, `server500Errors: []`. |
| 7 | [`rbac_latest_changes.diff`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/rbac_latest_changes.diff) | Bản `git diff` nguyên bản (`564` dòng trên `10` tệp tracked thuộc `backend/`, `frontend/`, `docs/`) phản ánh chính xác đợt chuẩn hóa RBAC mới nhất so với `HEAD` (`b098158`). |
| 8 | [`backend/tests/test_rbac_security_audit.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/tests/test_rbac_security_audit.py) *(bản lưu kèm tại [`scripts/test_rbac_security_audit.py`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/scripts/test_rbac_security_audit.py))* | Bộ kiểm thử tích hợp Pytest (`540` dòng): kiểm chứng đồng bộ `seed()` idempotent 3 lần, thu hồi quyền tức thì trên JWT đang sống, cắt tỉa dữ liệu nhạy cảm, cô lập hàng đợi & Anti-IDOR `404`. |
| 9 | [`scripts/generate_rbac_matrix.py`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/scripts/generate_rbac_matrix.py) | Script đối chiếu trực tiếp bảng `role_permissions` trong PostgreSQL với `/api/v1/auth/me` và bắn HTTP probe tự động sinh `RBAC_TEST_MATRIX.csv` (đã khử đường dẫn cá nhân & secret). |
| 10 | [`scripts/run_rbac_e2e_audit.mjs`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/scripts/run_rbac_e2e_audit.mjs) & [`scripts/run_live_stack_e2e.py`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/scripts/run_live_stack_e2e.py) | Bộ script điều khiển Headless Chrome DevTools Protocol kiểm thử UI/UX + Route Guards cho 10 vai trò và chạy trọn vẹn các luồng A, B, C, D, E (đã chuẩn hóa biến môi trường, không chứa secret). |
| 11 | [`evidence/SANITIZED_TEST_EVIDENCE.md`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/evidence/SANITIZED_TEST_EVIDENCE.md) & [`screenshots/`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/screenshots) | Nhật ký chạy kiểm thử đã khử thông tin nhạy cảm và `37` ảnh chụp màn hình thực tế từ dữ liệu kiểm thử tổng hợp (0 dữ liệu bệnh nhân thật). |
| 12 | [`ALL_ROUTES_LIVE_RBAC_MATRIX.csv`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/ALL_ROUTES_LIVE_RBAC_MATRIX.csv) | **Ma trận quét toàn bộ 100% OpenAPI Operations (`122` operations × `11` trạng thái xác thực = `1.332` HTTP probes trực tiếp):** `0` lỗi `500`, `0` hổng xác thực Unauthenticated. |
| 13 | [`deep_live_system_audit_results.json`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/deep_live_system_audit_results.json) & [`scripts/deep_live_system_audit.py`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/scripts/deep_live_system_audit.py) | Kết quả & kịch bản kiểm thử chuyên sâu 7 phân hệ trên tiến trình sống (`Celery Beat` thật, phim DICOM 16-bit thực từ `test_data/`, trigger bất biến PostgreSQL trên 6 bảng, chống XSS/spoofing magic bytes và khóa cạnh tranh đồng thời `5x` thanh toán & `5x` xếp giường). |

> **Liên kết với bộ tài liệu kiến trúc trước đó:** Tài liệu bổ sung [`verification/PROJECT-REUNDERSTANDING/11. RBAC-AUDIT-HANDOVER-ADDENDUM.md`](file:///e:/ĐHNAM4HK1/PBL6/verification/PROJECT-REUNDERSTANDING/11. RBAC-AUDIT-HANDOVER-ADDENDUM.md) đã được gắn vào bộ `PROJECT-REUNDERSTANDING` để cập nhật các mô tả cũ về vai trò `STAFF`, `ADMIN`, `CASHIER`, `IMAGING_STAFF`.

---

## 2. Danh sách chi tiết 8 lỗi bảo mật, phân quyền & luồng nghiệp vụ đã phát hiện và sửa

| STT | Mã lỗi | Mức độ | Hiện trạng lỗi trước khi sửa | Tệp & Vị trí sửa chính xác | Bài test khóa hồi quy |
|---:|---|---|---|---|---|
| 1 | `BUG-RBAC-OVERPRIV-001` | **Critical** | `STAFF` giữ `13` quyền (gồm cả ghi bệnh nhân/DICOM); `ADMIN` giữ `24` quyền (can thiệp trực tiếp dữ liệu lâm sàng, bệnh nhân, thu ngân, dược và hiện menu Tiếp đón trên UI); `CASHIER` giữ `queues.read` (xem được lý do khám ở mọi phòng); `GET /encounters/{id}/decision-support` dùng `CurrentActor` thay vì `Doctor`; `GET /patients*` & `GET /encounters/{id}` trả thừa thông tin nhạy cảm cho role phi lâm sàng. | `backend/app/modules/auth/seed.py` (`ROLE_GRANTS`), `backend/app/modules/hospital/care_routes.py` (L148), `backend/app/modules/hospital/routes.py` (L573–609), `backend/app/modules/patients/routes.py` (L38–44, L89–96), `frontend/src/components/layout/Workspace.tsx` (L70–93). *(Riêng phần hạ `STAFF` xuống 3 quyền đã ghi nhận ở commit `b098158`; phần `ADMIN`, `CASHIER`, `IMAGING_STAFF` và API redaction nằm trong diff hiện tại).* | `test_admin.py`, `test_patient_study.py`, `test_rbac_security_audit.py` |
| 2 | `BUG-RBAC-SYNC-001` | **High** | Hàm `seed()` trong `auth/seed.py` chỉ `INSERT` các quyền thiếu vào `role_permissions` mà **không xóa các quyền cũ đã bị thu hồi**. Trên các database đã khởi tạo từ phiên bản trước, chạy lại `seed.py` vẫn để sót nguyên quyền cũ của `ADMIN`, `STAFF`, `CASHIER`. | `backend/app/modules/auth/seed.py` (L10, L69–75): thực thi `delete(RolePermission).where(role_id == role.id, permission_id.not_in(allowed_perm_ids))` cho từng role một cách idempotent, không xóa dữ liệu người dùng hay bệnh án. | `test_seed_idempotency_revokes_stale_permissions_and_live_tokens` |
| 3 | `BUG-API-LEAK-001` | **High** | Endpoint danh sách lượt khám `GET /api/v1/encounters` (`list_encounters`) serialize nguyên bản ghi `Encounter`, làm lộ `physical_examination`, `vital_signs`, `organ_system`, `initial_notes` (và `initial_symptoms` với role không có `encounters.write`) cho `STAFF`, `CASHIER`, `PHARMACIST`, `RECEPTIONIST`. | `backend/app/modules/hospital/routes.py` (L492–501): kiểm tra tập quyền lâm sàng `is_clinical` và cắt bỏ (`pop`) các trường khám bệnh nhạy cảm trước khi trả JSON. | `test_ten_roles_api_security_redaction_and_queue_isolation` (L351–353) |
| 4 | `BUG-API-LEAK-002` | **Medium-High** | Endpoint chi tiết lượt khám `GET /api/v1/encounters/{id}` trả nguyên đối tượng hóa đơn viện phí (`invoice`) cho các vai trò cận lâm sàng/nội trú (`LAB_STAFF`, `IMAGING_STAFF`, `INPATIENT_STAFF`) dù các role này không có `billing.read`. | `backend/app/modules/hospital/routes.py` (L639–641): chỉ trả `invoice` khi người gọi là chủ hồ sơ (`is_patient_owner`), `CASHIER` (`billing.read`), hoặc `DOCTOR` (`consultations.write`). | `test_ten_roles_api_security_redaction_and_queue_isolation` (L471–473) |
| 5 | `BUG-QUEUE-SCOPE-003` | **High** | `ensure_room_service_permission` và `ensure_ticket_service_permission` dùng chung quyền `results.write` cho cả `LAB` và `IMAGING`, dẫn tới `IMAGING_STAFF` gọi số/phục vụ được phòng `LAB` (và ngược lại); phòng `WARD` chưa khai báo trong map khiến `CASHIER` gọi được `call-next` trên phòng `WARD`; `RECEPTIONIST` có hành vi không nhất quán trên `call-next` và hiện nút gọi số thừa trên `/reception/queue`. | `backend/app/modules/hospital/routes.py` (L71–100) & `frontend/src/features/hospital/HospitalPages.tsx` (L185): kiểm tra bắt buộc `"LAB_STAFF" in actor.roles` với `LAB`, `"IMAGING_STAFF" in actor.roles` với `IMAGING`, `"admissions.write"` với `WARD`, `"consultations.write"` với `CONSULTATION`, và chỉ hiện nút gọi số phòng khám khi `doctor && canWriteQueue`. | `test_ten_roles_api_security_redaction_and_queue_isolation` (L415–417) + `RBAC_TEST_MATRIX.csv` (dòng 51–53) |
| 6 | `BUG-QUEUE-XFER-001` | **Medium-High** | `POST /encounters/{id}/intake` và `POST /queue/tickets/{id}/transfer` không kiểm tra tương thích `room_type`, cho phép phân luồng ban đầu vào phòng `WARD`/`BILLING` hoặc chuyển phiếu khám lâm sàng sang phòng `LAB`/`BILLING`. | `backend/app/modules/hospital/routes.py` (L537–538, L789–798): bắt buộc `room.room_type == "CONSULTATION"` khi `intake` và khớp `destination.room_type == expected_room_type` theo `ticket.queue_kind` khi `transfer` (`422 INVALID_DESTINATION_ROOM_TYPE`). | `test_ten_roles_api_security_redaction_and_queue_isolation` (L287–294, L309–316) |
| 7 | `BUG-QUEUE-XFER-ROOMID-002` | **Medium-High** | Khi `transfer_ticket` chuyển phiếu `CONSULTATION`/`RECONSULTATION` từ phòng khám A sang phòng khám B, hệ thống sinh phiếu mới ở phòng B nhưng quên cập nhật `encounter.room_id` (và `diagnostic_order_item.destination_room_id` với phiếu CLS), làm cho sau khi có kết quả cận lâm sàng, phiếu tái khám `RECONSULTATION` bị đẩy nhầm về phòng A cũ. | `backend/app/modules/hospital/routes.py` (L800–806): cập nhật nguyên tử `encounter.room_id = destination.id`, `encounter.department_id = destination.department_id` và `diag_item.destination_room_id = destination.id` trong cùng transaction chuyển phòng. | `test_ten_roles_api_security_redaction_and_queue_isolation` (L317–324, L420–424) |
| 8 | `BUG-RBAC-HIST-001` | **Medium** | `POST /api/v1/patients/{id}/history` và `POST /api/v1/patients/{id}/medications` ban đầu dùng `patients.write` (Lễ tân) / `clinical.write` (KTV CĐHA), cho phép vai trò không phải Bác sĩ tự ý thêm bệnh nền và thuốc mạn tính vào hồ sơ gốc của bệnh nhân; đồng thời `PatientDetailPage.tsx` hiển thị toàn bộ nút tạo Study / sửa BN / thêm tiền sử không phân biệt quyền. | `backend/app/modules/patients/routes.py` (L27, L130, L141) & `frontend/src/features/patients/PatientDetailPage.tsx` (L15–18, L45–95): khóa `ClinicalWriter = require("consultations.write")` (`DOCTOR` duy nhất) và ẩn/hiện từng khối UI theo đúng quyền (`canCreateStudy`, `canWritePatient`, `canWriteClinicalHistory`). | `test_ten_roles_api_security_redaction_and_queue_isolation` (L240–272) + Chrome E2E `flowB-01` |

---

## 3. Tóm tắt Git Diff đợt chuẩn hóa RBAC mới nhất (`rbac_latest_changes.diff`)

Bản vá đầy đủ được lưu tại [`rbac_latest_changes.diff`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/rbac_latest_changes.diff) (so sánh working tree hiện tại với commit `HEAD = b098158`). Thống kê thay đổi trên mã nguồn ứng dụng & tài liệu đặc tả (`10` tệp tracked, `+206 / -72` dòng, cộng thêm `1` tệp test mới `backend/tests/test_rbac_security_audit.py` gồm `540` dòng):

```text
 backend/app/modules/auth/seed.py                   |  18 ++--
 backend/app/modules/hospital/care_routes.py        |   2 +-
 backend/app/modules/hospital/routes.py             | 119 ++++++++++++++++++---
 backend/app/modules/patients/routes.py             |  13 ++-
 backend/tests/test_admin.py                        |  19 ++--
 backend/tests/test_patient_study.py                |  12 +++
 docs/ROLE-PERMISSIONS-V2.md                        |   8 +-
 frontend/src/components/layout/Workspace.tsx       |  21 ++--
 frontend/src/features/hospital/HospitalPages.tsx   |   2 +-
 frontend/src/features/patients/PatientDetailPage.tsx |  64 +++++++----
 10 files changed, 206 insertions(+), 72 deletions(-)
```

*(Lưu ý: Ngoài 10 tệp trên, working tree còn có các tệp báo cáo đồ án `pbl6_report/*` đã đồng bộ bảng 10 vai trò / sơ đồ `06-rbac-architecture.png`, và các tệp cá nhân chưa theo dõi `BaoCao/`, `PBL6_DS de tai Thay Duy.xlsx` được giữ nguyên vẹn không đụng chạm).*

---

## 4. Giải trình kỹ thuật chuyên sâu 5 vấn đề trọng tâm

### 4.1. Câu hỏi 1: `62` dòng kiểm chứng trong `RBAC_TEST_MATRIX.csv` có bao phủ đầy đủ `350` tổ hợp `role-permission` hay không?

**Trả lời chính xác: CÓ ở tầng cấp quyền (`350/350` ô = `100%`), và bao phủ theo mẫu đại diện (`270` phép thử HTTP + bộ Pytest/E2E bổ trợ) ở tầng thực thi Endpoint.**

Cụ thể cấu trúc toán học của [`RBAC_TEST_MATRIX.csv`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/RBAC_TEST_MATRIX.csv) (gồm 1 dòng tiêu đề và **62 dòng dữ liệu**):

1. **Phần 1 — 35 dòng đầu (`Category = PERMISSION_GRANT`, dòng CSV `2` → `36`): Bao phủ ĐẦY ĐỦ 100% = `350/350` tổ hợp `(Role × Permission)`:**
   - Mỗi dòng tương ứng với đúng **1 quyền duy nhất** trong tổng số **35 quyền** của hệ thống (`admin.manage` đến `studies.write`).
   - Mỗi dòng kiểm tra đồng thời trên **cả 10 cột vai trò** (`ADMIN`, `DOCTOR`, `RECEPTIONIST`, `STAFF`, `CASHIER`, `PHARMACIST`, `LAB_STAFF`, `IMAGING_STAFF`, `INPATIENT_STAFF`, `PATIENT`), đối chiếu kép giữa:
     1. Truy vấn SQL trực tiếp bảng `role_permissions` trong PostgreSQL `medvision_uat`, **VÀ**
     2. Phản hồi JSON thực tế từ `GET /api/v1/auth/me` sau khi đăng nhập từng tài khoản vai trò.
   - Phép nhân: **`35` quyền × `10` vai trò = `350` ô kết quả độc lập** (gồm đúng `64` ô `GRANTED (PASS)` và `286` ô `NOT_GRANTED (PASS)`), cộng thêm cột `Unauthenticated = DENIED (401)`. Không một tổ hợp `(role, permission)` nào trong 350 tổ hợp bị bỏ sót.

2. **Phần 2 — 27 dòng tiếp theo (`Category = API_ENDPOINT`, dòng CSV `37` → `63`): Kiểm chứng thực thi HTTP trên `27` Endpoint trọng yếu (`27 × 10 = 270` request có xác thực + `27` request không token = `297` HTTP probes):**
   - Kiểm tra trực tiếp hành vi của FastAPI route dependencies, logic lọc theo phòng (`CONSULTATION`, `LAB`, `BILLING`) và Anti-IDOR (`404`) trên 27 endpoint đại diện cho các phân hệ.
   - **Bổ sung quét toàn diện 100% OpenAPI (`ALL_ROUTES_LIVE_RBAC_MATRIX.csv`):** Để loại bỏ hoàn toàn giới hạn mẫu đại diện của 27 dòng endpoint trên, đợt chạy chuyên sâu đã quét tích Đề-các trực tiếp trên **toàn bộ `122` OpenAPI operations × `11` trạng thái xác thực (`1.332` live HTTP probes)** trong [`ALL_ROUTES_LIVE_RBAC_MATRIX.csv`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/ALL_ROUTES_LIVE_RBAC_MATRIX.csv) (kết quả: `0` lỗi HTTP `500`, `0` lỗi rò rỉ Unauthenticated), đồng thời kiểm chứng luồng trạng thái chuyên sâu qua [`backend/tests/test_rbac_security_audit.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/tests/test_rbac_security_audit.py), [`scripts/deep_live_system_audit.py`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/scripts/deep_live_system_audit.py) và [`scripts/run_rbac_e2e_audit.mjs`](file:///e:/ĐHNAM4HK1/PBL6/verification/RBAC-REGRESSION-AUDIT/scripts/run_rbac_e2e_audit.mjs).

---

### 4.2. Câu hỏi 2: `CASHIER` không có `queues.read` nhưng vẫn thực hiện được nghiệp vụ hàng đợi bằng cơ chế nào?

**Trả lời:** `CASHIER` vận hành hàng đợi quầy Thu ngân nhờ **cơ chế Nhúng Thông tin Vị trí Hàng đợi vào Hóa đơn (Embedded Queue Location Projection)** kết hợp **Quyền Ghi Hàng đợi Có Ràng buộc Loại Phòng (`queues.write` + `billing.write`)**:

1. **Lý do thu hồi `queues.read` khỏi `CASHIER`:**
   - Quyền `queues.read` mở khóa endpoint tổng quát `GET /api/v1/queue/rooms/{room_id}` (`backend/app/modules/hospital/routes.py` L660) và màn hình `/reception/queue`. Endpoint này trả về `reason_for_visit` (lý do khám lâm sàng) của bệnh nhân tại **mọi phòng trong bệnh viện** (`CONSULTATION`, `LAB`, `IMAGING`, ...). Thu hồi `queues.read` giúp `CASHIER` nhận `403 FORBIDDEN` khi cố đọc hàng đợi các phòng chuyên môn.

2. **Cách `CASHIER` nhận dữ liệu hàng đợi quầy thu ngân mà KHÔNG cần `queues.read`:**
   - Trên giao diện [`BillingPage`](file:///e:/ĐHNAM4HK1/PBL6/frontend/src/features/hospital/HospitalPages.tsx#L933-L1066) (`/cashier/queue`), Frontend **chỉ gọi duy nhất** `GET /api/v1/billing/queue` (yêu cầu quyền `billing.read`).
   - Tại Backend ([`care_routes.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/modules/hospital/care_routes.py) `billing_queue`), hàm xử lý tự động truy vấn `QueueTicket` đang hoạt động (`WAITING`, `CALLED`, `IN_SERVICE`) gắn với lượt khám tại phòng `BILLING` và **nhúng trực tiếp đối tượng `location`** vào từng hóa đơn trả về:
     ```json
     "location": {
       "room": "Quầy thu ngân",
       "room_id": "<uuid_phong_billing>",
       "ticket_id": "<uuid_ticket>",
       "ticket_number": "TN01-001",
       "ticket_status": "WAITING"
     }
     ```

3. **Cách `CASHIER` gọi số, bắt đầu phục vụ và hoàn tất phiếu chờ quầy thu ngân:**
   - `CASHIER` vẫn được cấp `queues.write` và `billing.write`.
   - Khi `location.ticket_status === "WAITING"`, nút **"Gọi bệnh nhân tiếp theo"** trên `BillingPage` gửi `POST /api/v1/queue/rooms/{location.room_id}/call-next`. Backend kiểm tra `QueueWriter` (`queues.write`) **kèm** `ensure_room_service_permission(actor, room)`: vì `room.room_type == "BILLING"` khớp với `billing.write` của `CASHIER`, lệnh thành công (`200 OK`). Nếu `CASHIER` đổi `room_id` sang phòng khám/xét nghiệm/nội trú, `ensure_room_service_permission` lập tức chặn bằng `403 SERVICE_ROLE_REQUIRED`.
   - Khi `location.ticket_status === "CALLED"`, nút **"Bắt đầu tiếp nhận thanh toán"** gửi `POST /api/v1/queue/tickets/{location.ticket_id}/start`. Backend kiểm tra `ensure_ticket_service_permission(actor, ticket)`: chỉ cho phép khi `ticket.queue_kind == "BILLING"` (`200 OK`).
   - Khi thu tiền xong qua `POST /api/v1/invoices/{id}/pay` (`billing.write`), Backend tự động đóng phiếu hàng đợi `BILLING` sang `COMPLETED` trong cùng giao dịch cơ sở dữ liệu.

---

### 4.3. Câu hỏi 3: Phạm vi AI / Hermes đã được kiểm thử bằng Mock và phạm vi chưa kiểm thử bằng Real AI

| Phân lớp / Luồng chức năng | Đã kiểm thử trong đợt này (Mock & HTTP Contract) | Chưa kiểm thử trực tiếp trong đợt này (Live Real AI / Hermes) |
|---|---|---|
| **Hàng đợi bền vững & Máy trạng thái Study** | **ĐÃ KIỂM THỬ (`PASS`):** Chạy tiến trình **`celery -A app.workers.tasks.celery_app worker --beat --concurrency=2` thật** trên Redis DB `3`, tạo `AIJob` có `idempotency_key`, khóa dòng `FOR UPDATE SKIP LOCKED`, chuyển trạng thái `INGESTED -> AI_QUEUED -> AI_PROCESSING -> AI_COMPLETED`, tạo `HermesRun` chuyển `NEED_MORE_DATA` / `READY_FOR_REVIEW`. | Chưa đo độ trễ Celery Beat song song với tải suy luận GPU/CPU thực của container `medvision-ai-service` trong Docker. |
| **Xử lý đầu ra AI, Heatmap PNG & Provenance** | **ĐÃ KIỂM THỬ (`PASS`):** Kiểm tra nghiêm ngặt chữ ký PNG RGBA 8-bit, kích thước bản đồ nhiệt khớp ảnh gốc (`half_pixel_full_image`), lưu `ModelVersion`, `ThresholdVersion`, `AIResult`, `AIFinding`, `AILocalization` với `MockAIAdapter` (`is_mock=True`) và giả lập phản hồi `HTTPAIAdapter` (`is_mock=False`) trong `tests/test_real_ai.py`. | **CHƯA KIỂM THỬ LIVE:** Chưa bật container `medvision-ai-service` (`../Medvision_AI`, cổng `:8001`, mô hình **DenseNet121 V4 E2**) để chạy suy luận PyTorch thực tế trên các tệp DICOM 16-bit thực (`test_data/*.dcm`) và đối chiếu `AI_EXPECTED_CHECKPOINT_SHA256` qua mạng thực. |
| **Xử lý lỗi & Khôi phục sự cố HTTP Adapter** | **ĐÃ KIỂM THỬ (`7/7 PASS` trong `test_real_ai.py`):** Phân loại lỗi cho phép thử lại (`ReadTimeout`, `HTTP 500` -> tối đa `AI_MAX_ATTEMPTS=3`) so với lỗi dừng ngay (`HTTP 422`, JSON sai hợp đồng), thu hồi job bị treo quá `AI_JOB_LEASE_SECONDS`. | Chưa kiểm thử chịu tải thực tế (OOM / nghẽn CPU/GPU timeout `>120s`) khi gửi đồng thời nhiều ảnh DICOM dung lượng lớn (`~15–64 MB`) sang `ai-service`. |
| **Dịch vụ suy luận lâm sàng Hermes & CDS** | **ĐÃ KIỂM THỬ (`PASS`):** Kiểm chứng `DevelopmentHermesAdapter` (`is_mock=True`, phân loại bằng chứng `SUPPORTING`/`CONTRADICTING`/`UNSPECIFIED`, trích dẫn `HermesCitation`, yêu cầu bổ sung dữ liệu `MissingDataRequest`) và gợi ý `clinical_decision_support` (`development-mock`). | **CHƯA KIỂM THỬ LIVE:** Dịch vụ Hermes thực tế qua mạng (`HERMES_PROVIDER=http` tới `http://hermes:8002`) chưa được khởi chạy và kiểm thử tích hợp thực tế (do kiến trúc dự án tách Hermes thành dịch vụ ngoài phạm vi Web repo). |
| **Ranh giới quyền hạn & Trách nhiệm pháp lý** | **ĐÃ KIỂM THỬ (`PASS`):** `AIResult` bất biến và tách rời hoàn toàn khỏi `DoctorReview`; `IMAGING_STAFF` chỉ kích hoạt job (`jobs.write`), không được review/ký báo cáo (`403`); `PATIENT` bị chặn tuyệt đối `/ai` & `/hermes` (`403`) và giao diện gắn nhãn `DEVELOPMENT MOCK` rõ ràng cho nhân viên y tế. | Không có khác biệt logic RBAC giữa Mock và Real AI vì tầng kiểm soát quyền nằm hoàn toàn tại FastAPI Web Backend. |

---

### 4.4. Câu hỏi 4: Sự khác biệt giữa môi trường WSL2 kiểm thử và môi trường Docker triển khai chính thức (`compose.yml`)

Do dịch vụ Docker Desktop trên máy chủ Windows đang dừng hoạt động trong phiên kiểm toán, môi trường kiểm thử đã được dựng trên **WSL2 Ubuntu 24.04 + Windows Host**. Bảng dưới đây đối chiếu minh bạch từng thành phần với cấu hình chính thức tại [`compose.yml`](file:///e:/ĐHNAM4HK1/PBL6/compose.yml), [`backend/Dockerfile.dev`](file:///e:/ĐHNAM4HK1/PBL6/backend/Dockerfile.dev) và [`frontend/Dockerfile.dev`](file:///e:/ĐHNAM4HK1/PBL6/frontend/Dockerfile.dev):

| Thành phần | Môi trường WSL2 + Windows đã kiểm thử | Môi trường Docker chính thức (`compose.yml`) | Đánh giá tác động kỹ thuật |
|---|---|---|---|
| **PostgreSQL & `pgvector`** | `PostgreSQL 16.15` + `pgvector 0.6.0` (chạy trực tiếp trên Ubuntu 24.04) | Image `pgvector/pgvector:0.8.6-pg18` (`PostgreSQL 18` + `pgvector 0.8.6`) | Cả 12 bản migration Alembic, trigger bảo vệ bất biến (`0003_immutable_guards`) và khóa giao dịch đều chạy chuẩn SQL; tuy nhiên cần chạy lại migration/smoke test trên PG 18 khi bật Docker. |
| **Redis** | `redis-server` Ubuntu 24.04 (`127.0.0.1:6379`, dùng DB `0` cho Pytest và DB `2` cho E2E) | Image `redis:8.2.9-bookworm` (`redis:6379/0`) | Lua script `EVAL` cho rate-limit đăng nhập/khôi phục mật khẩu hoạt động tương đương 100%. |
| **Python & Thư viện Backend** | `CPython 3.12.3` (`~/.medvision-venv`) với **đúng 100% phiên bản khóa** trong `requirements.txt` (`FastAPI 0.141.1`, `SQLAlchemy 2.0.52`, `psycopg 3.3.5`, ...) | Image `python:3.13.15-slim` (`backend/Dockerfile.dev`) cài `requirements-dev.txt` | Cả hai đều chạy trên nhân Linux (`epoll`) nên tương thích hoàn toàn với `psycopg` async; chênh lệch minor version Python (`3.12.3` so với `3.13.15`). |
| **Tiến trình Background Worker** | Tiến trình **`celery -A app.workers.tasks.celery_app worker --beat --concurrency=2` thật** (chu kỳ Beat `5.0s` qua Redis broker DB `3`, tác vụ `medvision.drain`) | Container `worker` chạy `celery -A app.workers.tasks.celery_app worker --beat --concurrency=2` (chu kỳ Beat `5.0s`) | Tương đương 100% kiến trúc Celery Beat + Redis broker + PostgreSQL `SKIP LOCKED`; chỉ khác lớp đóng gói container Docker. |
| **Frontend Dev Server** | `Node.js v24.15.0` trên Windows chạy `vite --host localhost --port 5173` + build `tsc -b && vite build` | Image `node:24.21.0-bookworm-slim` chạy `npm run dev` | Cùng bộ `node_modules` và mã nguồn Vite/React 19; tương đương về mặt giao diện, CORS (`http://localhost:5173`) và cookie `SameSite=strict`. |
| **Mạng, Lưu trữ & Bảo mật Container** | Mạng loopback/Hyper-V bridge (`localhost:5173` -> `localhost:8000`), lưu file tại `/tmp/medvision-storage-uat` | Mạng nội bộ `medvision_network`, volume `./storage/dev:/data/medvision-storage`, hardening `ai-service` (`read_only: true`, `cap_drop: [ALL]`, `no-new-privileges:true`) | Các chính sách cô lập mạng nội bộ giữa `backend` và `ai-service` cùng quyền ghi filesystem của container cần được xác nhận lại khi bật Docker Desktop. |

---

### 4.5. Câu hỏi 5: Những rủi ro và giới hạn còn tồn tại sau đợt kiểm thử

1. **Rủi ro môi trường container chưa chạy live (`Medium` — Cần thực hiện trước khi triển khai/bảo vệ đồ án):**
   - Do chưa khởi chạy `docker compose --profile real-ai up -d --build` trực tiếp trong đợt kiểm toán này, vẫn tồn tại rủi ro cấu hình môi trường giữa `PostgreSQL 18` (`pgvector 0.8.6`), `Python 3.13.15`, `Celery Beat` và container `medvision-ai-service` (`:8001`). **Khuyến nghị:** Khởi động Docker Desktop và chạy lại `docker compose --profile real-ai up -d` kèm 1 ca chụp DICOM thật từ `test_data/` để xác nhận kết nối mạng nội bộ và suy luận mô hình V4 E2.
2. **Cơ chế `StaffAssignment` mở mặc định khi chưa cấu hình phân công (`Low-Medium` — Lưu ý vận hành):**
   - Trong `ensure_room_access` (`hospital/routes.py` L152–160) và `ensure_diagnostic_item_access` (`care_routes.py` L78–88), nếu một nhân viên (`DOCTOR`, `LAB_STAFF`, `IMAGING_STAFF`, ...) chưa được Admin tạo bất kỳ bản ghi `StaffAssignment` nào (`assignments == 0`), hệ thống cho phép họ phục vụ mọi phòng đúng chuyên khoa để thuận tiện demo/dev; chỉ khi có ít nhất 1 `StaffAssignment` thì hệ thống mới khóa cứng theo phòng được giao. Khi vận hành thực tế tại bệnh viện, Admin cần gán đầy đủ `StaffAssignment` cho từng nhân sự.
3. **Giới hạn độ phủ Cartesian trên toàn bộ biến thể Endpoint phụ (`Low`):**
   - Dù toàn bộ `350` tổ hợp quyền đã được khóa 100% và các luồng chính đã có test âm tính (`403`/`404`), khi đội dự án phát triển thêm endpoint mới trong tương lai cần tuyệt đối tránh chỉ dùng `CurrentActor` mà phải dùng `Depends(require("<permission>"))` kèm kiểm thử hồi quy trong `test_rbac_security_audit.py`.
4. **Hành vi chia sẻ Cookie Refresh Token giữa các Tab cùng trình duyệt (`Low` — Lưu ý trải nghiệm UAT):**
   - Cookie làm mới phiên (`HttpOnly`, đường dẫn `/api/v1/auth`) dùng chung theo miền `localhost`. Nếu người kiểm thử đăng nhập 2 vai trò khác nhau trên 2 tab của cùng một cửa sổ trình duyệt thông thường, tab cũ khi làm mới token sẽ phát hiện `SESSION_ACCOUNT_CHANGED` và buộc đăng nhập lại. Khi test đa vai trò song song cần dùng Cửa sổ ẩn danh (Incognito) hoặc Browser Profile riêng cho mỗi vai trò.
5. **Endpoint kế thừa MVP `POST /api/v1/studies/{study_id}/laboratory` (`Informational`):**
   - Endpoint này vẫn giữ quyền `clinical.write` để phục vụ bước nhập chỉ số xét nghiệm tham khảo trước chụp trên `StudySetupPage` cho ca chụp độc lập (dữ liệu lưu ở bảng riêng `laboratory_results` của Study, hoàn toàn tách biệt với kết quả xét nghiệm y lệnh bệnh viện `diagnostic_results` vốn khóa cứng cho `LAB_STAFF`).
6. **Trạng thái Git Working Tree chưa commit (`Operational`):**
   - Toàn bộ bản vá chuẩn hóa RBAC hiện đang nằm trên working tree của nhánh `dev` (chưa commit theo đúng quy tắc bàn giao). Khi commit cần chỉ định rõ các đường dẫn mã nguồn/kiểm thử (`backend/`, `frontend/`, `docs/`, `pbl6_report/`, `verification/RBAC-REGRESSION-AUDIT/`) để không commit nhầm các tệp nội bộ ngoài dự án (`BaoCao/`, `PBL6_DS de tai Thay Duy.xlsx`, file khóa tạm Word `~$*.docx`).

---

## 5. Hướng dẫn chạy lại nhanh bộ kiểm thử tự động từ gói bàn giao

```bash
# 1. Chạy kiểm tra tĩnh + toàn bộ 43 bài test tích hợp Backend (bao gồm test_rbac_security_audit.py):
cd backend
ruff check app tests
mypy app
pytest -v --tb=short

# 2. Sinh lại ma trận 62 dòng RBAC_TEST_MATRIX.csv trên DB kiểm thử:
PYTHONPATH=. python ../verification/RBAC-REGRESSION-AUDIT/scripts/generate_rbac_matrix.py

# 3. Kiểm tra TypeScript & Production Build Frontend:
cd ../frontend
npm run build
```
