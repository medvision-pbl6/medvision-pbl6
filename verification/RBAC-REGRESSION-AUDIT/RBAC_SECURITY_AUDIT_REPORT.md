# BÁO CÁO KIỂM TOÁN BẢO MẬT & PHÂN QUYỀN RBAC (RBAC SECURITY AUDIT REPORT)

- **Dự án:** MedVision AI Platform — Nền tảng Bệnh viện số & Hỗ trợ Chẩn đoán Hình ảnh X-quang Ngực (`PBL6`)
- **Nhánh kiểm toán:** `dev` (sau commit mốc `b098158` + bản vá chuẩn hóa RBAC & bảo mật API)
- **Ngày thực hiện:** `25/11/2026`
- **Cơ sở dữ liệu kiểm chứng:** PostgreSQL `16.15` + `pgvector 0.6.0` (`medvision_uat` & `medvision_test_*`), Alembic head `0012_password_recovery`, Redis `7.x`

---

## 1. Tổng quan kiến trúc xác thực & phân quyền thực tế

1. **Xác thực (Authentication):**
   - Mật khẩu băm bằng **Argon2id** (`argon2-cffi`), kiểm tra hằng thời gian với `DUMMY_HASH` khi tài khoản không tồn tại để chống dò tài khoản qua timing attack (`backend/app/modules/auth/routes.py`).
   - Hỗ trợ đăng nhập đa định danh: `email`, `username` (ví dụ `tranvana.1234`), hoặc **số điện thoại chuẩn hóa** (`09...` / `+849...`).
   - Access Token chuẩn **JWT HS256** (`ACCESS_TOKEN_MINUTES=15`, dung sai đồng hồ `leeway=5s`), đi kèm Refresh Token lưu dạng băm SHA-256 trong bảng `auth_sessions` với cơ chế **Refresh Token Rotation + Family Replay Detection** (phát hiện dùng lại refresh token cũ sẽ thu hồi toàn bộ chuỗi phiên `family_id`).
   - Tài khoản bệnh nhân mới tạo tại quầy Tiếp đón có `must_change_password = true`; dependency `password_ready` chặn toàn bộ API nghiệp vụ (`403 PASSWORD_CHANGE_REQUIRED`) cho đến khi hoàn tất `POST /api/v1/auth/change-password`.

2. **Phân quyền động không lưu cứng trong JWT (Zero Stale-Grant JWT):**
   - JWT chỉ chứa `sub` (`user_id`) và `sid` (`session_id`), **không nhúng danh sách quyền tĩnh vào payload JWT**.
   - Ở mọi request, `current_actor` (`backend/app/modules/auth/dependencies.py` L32–42) kiểm tra trực tiếp `User.is_active`, `AuthSession.revoked_at IS NULL`, `AuthSession.expires_at > utcnow()`, sau đó truy vấn `grants(db, user_id)` từ `user_roles -> role_permissions -> permissions`.
   - Hệ quả bảo mật:
     - Thu hồi quyền trong bảng `role_permissions` (qua `seed.py`) có hiệu lực **ngay tức thì** trên cả các Access Token đã cấp trước đó.
     - Cập nhật vai trò hoặc khóa tài khoản qua `PATCH /api/v1/admin/users/{id}` thu hồi ngay toàn bộ `AuthSession` đang mở (`401 UNAUTHENTICATED`).

---

## 2. Đối chiếu Ma trận 10 Vai trò × 35 Quyền độc nhất (Đã xác minh trên DB thực tế)

Kết quả truy vấn trực tiếp bảng `roles`, `permissions`, `role_permissions` trên PostgreSQL `medvision_uat` sau khi chạy `python -m app.modules.auth.seed` **3 lần liên tiếp** khớp **100%** với đặc tả:

- **Tổng số vai trò (`roles`):** `10`
- **Tổng số quyền đơn lẻ (`permissions`):** `35`
- **Tổng số liên kết `role_permissions`:** `64` (0 bản ghi trùng lặp, 0 quyền cũ còn sót)

| STT | Vai trò (`Role`) | Số quyền | Danh sách quyền thực tế (`Permission Codes`) | Phạm vi cô lập cốt lõi |
|---:|---|---:|---|---|
| 1 | `ADMIN` | **3** | `admin.manage`, `audit.read`, `hospital.admin` | Chỉ quản trị tài khoản/RBAC, danh mục bệnh viện, nội dung công khai, giám sát AI Jobs & Audit Log. Chặn tuyệt đối dữ liệu lâm sàng, danh sách bệnh nhân và thu ngân/dược. |
| 2 | `DOCTOR` | **16** | `clinical.read`, `consultations.write`, `encounters.read`, `images.read`, `jobs.write`, `orders.read`, `orders.write`, `patients.read`, `queues.read`, `queues.write`, `reports.release`, `reports.sign`, `reports.write`, `results.read`, `reviews.write`, `studies.read` | Khám lâm sàng, tiền sử/thuốc nền bệnh nhân, CDS, chỉ định CLS, đọc DICOM/AI, lập `DoctorReview` độc lập `AIResult`, ký & phát hành báo cáo, kê đơn, nhập viện. Không được thu tiền, xuất thuốc hay sửa danh mục hệ thống. |
| 3 | `RECEPTIONIST` | **6** | `encounters.read`, `encounters.write`, `patients.read`, `patients.write`, `queues.read`, `queues.write` | Tiếp đón, đăng ký BN, tạo lượt khám & phân buồng (`intake`), điều phối chuyển/bỏ qua phiếu chờ (`transfer`/`skip`), khôi phục mật khẩu BN tại quầy. Không gọi số thay phòng chuyên môn, không xem bệnh án chi tiết/đơn thuốc/hóa đơn. |
| 4 | `STAFF` | **3** | `encounters.read`, `patients.read`, `queues.read` | Nhân viên Hướng dẫn / Điều phối sảnh **chỉ đọc**: xem sơ đồ khoa/phòng, tra cứu BN (che số CCCD/BHYT), xem bảng hàng đợi để chỉ đường. Không có bất kỳ quyền ghi hay quyền CĐHA nào. |
| 5 | `CASHIER` | **4** | `billing.read`, `billing.write`, `encounters.read`, `queues.write` | Xem hàng đợi hóa đơn (`/billing/queue` kèm thông tin vị trí quầy thu ngân), gọi số & bắt đầu phục vụ **riêng phòng `BILLING`**, thu tiền hóa đơn. Đã thu hồi `queues.read` tổng quát và chặn toàn bộ chẩn đoán/đơn thuốc/kết quả XN. |
| 6 | `PHARMACIST` | **3** | `encounters.read`, `pharmacy.read`, `pharmacy.write` | Xem hàng đợi đơn thuốc đã `PAID`, chuẩn bị & cấp phát thuốc. Chặn hóa đơn tài chính, chẩn đoán ICD, kết quả xét nghiệm và thông tin định danh nhạy cảm. |
| 7 | `LAB_STAFF` | **6** | `encounters.read`, `orders.read`, `patients.read`, `queues.read`, `queues.write`, `results.write` | Chỉ xử lý y lệnh `LAB` và hàng đợi phòng `LAB` (có kiểm tra phân công phòng `StaffAssignment`), tải tệp PDF/ảnh kết quả XN. Chặn `IMAGING`, DICOM, thu ngân, dược. |
| 8 | `IMAGING_STAFF` | **13** | `clinical.read`, `clinical.write`, `encounters.read`, `images.read`, `images.write`, `jobs.write`, `orders.read`, `patients.read`, `queues.read`, `queues.write`, `results.write`, `studies.read`, `studies.write` | Xử lý y lệnh `IMAGING` & phòng `IMAGING`, tạo Study, ghi nhận thông tin lâm sàng trước chụp (`PUT /studies/{id}/clinical`), tải DICOM, ingest, kích hoạt AI & Hermes. Chặn sửa tiền sử bệnh án gốc của BN, chặn `DoctorReview` và ký/phát hành báo cáo. |
| 9 | `INPATIENT_STAFF` | **6** | `admissions.read`, `admissions.write`, `encounters.read`, `patients.read`, `queues.read`, `queues.write` | Quản lý nhập viện, gán giường, chuyển giường, xuất viện và hàng đợi buồng nội trú (`WARD`). Chặn kê đơn, chẩn đoán, hóa đơn tài chính và xuất thuốc. |
| 10 | `PATIENT` | **4** | `encounters.read-own`, `notifications.read-own`, `reports.read-own`, `studies.read-own` | Chỉ xem lượt khám, thông báo, ca chụp và **báo cáo đã phát hành (`RELEASED`)** của chính mình. Chặn hoàn toàn kết quả AI thô, đánh giá Hermes nội bộ, báo cáo `DRAFT`/`SIGNED` chưa phát hành và hồ sơ bệnh nhân khác (`404` Anti-IDOR). |

---

## 3. Các lỗ hổng bảo mật & phân quyền đã phát hiện và khắc phục triệt để

Trong quá trình kiểm toán mã nguồn, cơ sở dữ liệu và chạy kiểm thử tích hợp/E2E, **8 vấn đề bảo mật & phân quyền** đã được phát hiện, sửa triệt để và viết test hồi quy khóa chặt:

| Mã lỗi | Mức độ | Mô tả lỗ hổng trước khi sửa | Giải pháp khắc phục & File cập nhật | Trạng thái |
|---|---|---|---|---|
| `BUG-RBAC-OVERPRIV-001` | **Critical** | `ADMIN` (24 quyền) và `STAFF` (13 quyền) bị cấp dư quyền lâm sàng/CĐHA; `CASHIER` dư `queues.read`; `GET /encounters/{id}/decision-support` thiếu guard bác sĩ; `GET /patients*` & `GET /encounters/{id}` lộ PII/lâm sàng cho role phi lâm sàng. | Thu gọn `ROLE_GRANTS` (`ADMIN=3`, `STAFF=3`, `CASHIER=4`, `IMAGING_STAFF=13`), khóa chặt route guards ở `Workspace.tsx`, `hospital/routes.py`, `care_routes.py`, `patients/routes.py`. | **FIXED & VERIFIED** |
| `BUG-RBAC-SYNC-001` | **High** | `auth/seed.py` chỉ thêm mới `RolePermission` mà không xóa các quyền cũ đã bị thu hồi khi chạy lại trên DB hiện hữu (gây tồn đọng quyền cũ ở môi trường nâng cấp). | Bổ sung `delete(RolePermission).where(role_id == role.id, permission_id.not_in(allowed_perm_ids))` đảm bảo đồng bộ idempotent 100% mà không xóa dữ liệu người dùng/bệnh án. | **FIXED & VERIFIED** |
| `BUG-API-LEAK-001` | **High** | `GET /api/v1/encounters` (danh sách lượt khám) trả nguyên vẹn `physical_examination`, `vital_signs`, `organ_system`, `initial_notes` cho `STAFF`, `CASHIER`, `PHARMACIST`, `RECEPTIONIST`. | Cắt bỏ (`pop`) các trường khám lâm sàng khỏi `list_encounters` đối với mọi vai trò phi lâm sàng (`backend/app/modules/hospital/routes.py` L492–501). | **FIXED & VERIFIED** |
| `BUG-API-LEAK-002` | **Medium-High** | `GET /api/v1/encounters/{id}` trả chi tiết hóa đơn tài chính (`invoice`) cho các vai trò cận lâm sàng/nội trú (`LAB_STAFF`, `IMAGING_STAFF`, `INPATIENT_STAFF`) dù không có `billing.read`. | Chỉ trả `invoice` khi người gọi là chủ hồ sơ (`is_patient_owner`), `CASHIER` (`billing.read`), hoặc `DOCTOR` (`consultations.write`) (`hospital/routes.py` L639–641). | **FIXED & VERIFIED** |
| `BUG-QUEUE-SCOPE-003` | **High** | `ensure_room_service_permission` và `ensure_ticket_service_permission` dùng chung `results.write` cho cả `LAB` và `IMAGING`, cho phép `IMAGING_STAFF` gọi số phòng `LAB` (và ngược lại), cho phép `CASHIER` gọi số phòng `WARD`, và không đồng nhất hành vi `call-next` của `RECEPTIONIST`. | Bắt buộc kiểm tra đúng vai trò chuyên môn (`LAB_STAFF` cho `LAB`, `IMAGING_STAFF` cho `IMAGING`, `admissions.write` cho `WARD`, `DOCTOR` cho `CONSULTATION`) và ẩn nút gọi số phòng khám trên màn hình điều phối chung (`HospitalPages.tsx` L185). | **FIXED & VERIFIED** |
| `BUG-QUEUE-XFER-001` | **Medium-High** | `POST /encounters/{id}/intake` và `POST /queue/tickets/{id}/transfer` chưa kiểm tra tương thích `room_type`, cho phép điều chuyển nhầm phiếu khám sang phòng `BILLING`/`WARD`. | Bắt buộc `room.room_type == "CONSULTATION"` khi `intake` và khớp `destination.room_type` với `ticket.queue_kind` khi `transfer` (`422 INVALID_DESTINATION_ROOM_TYPE`). | **FIXED & VERIFIED** |
| `BUG-QUEUE-XFER-ROOMID-002` | **Medium-High** | Khi `transfer_ticket` chuyển phiếu khám từ phòng K01 sang K02, `encounter.room_id` vẫn giữ phòng cũ K01 khiến phiếu tái khám (`RECONSULTATION`) sau cận lâm sàng bị trả nhầm về phòng cũ. | Cập nhật đồng bộ `encounter.room_id`, `encounter.department_id` (và `diag_item.destination_room_id` nếu là phiếu CLS) ngay trong giao dịch `transfer_ticket` (`hospital/routes.py` L802–808). | **FIXED & VERIFIED** |
| `BUG-RBAC-HIST-001` | **Medium** | `POST /patients/{id}/history` và `/medications` dùng `clinical.write` (quyền ghi chú trước chụp Study của `IMAGING_STAFF`), cho phép KTV CĐHA ghi thêm tiền sử bệnh án gốc của bệnh nhân. | Chuyển `ClinicalWriter` tại `patients/routes.py` L27 và `PatientDetailPage.tsx` L17 sang `consultations.write` (chỉ `DOCTOR` mới được cập nhật tiền sử/thuốc nền bệnh nhân). | **FIXED & VERIFIED** |

---

## 4. Kết quả kiểm tra chuyên sâu theo danh mục bảo mật OWASP / Y tế

1. **Broken Function Level Authorization (BFLA):** **PASS** — Đã kiểm chứng tự động qua `62` dòng ma trận (`RBAC_TEST_MATRIX.csv`) và `test_rbac_security_audit.py`. Mọi truy cập trái vai trò đều bị chặn với `403 FORBIDDEN` (hoặc `404` đối với endpoint ẩn sự tồn tại bản ghi).
2. **Broken Object Level Authorization / IDOR:** **PASS** — `patient1` và `patient2` hoàn toàn cô lập; truy cập chéo `/encounters/{other_id}`, `/studies/{other_id}?own=true`, `/studies/{other_id}/reports`, `/reports/released/{other_id}` đều trả `404 NOT_FOUND` (không tiết lộ ID có tồn tại hay không).
3. **Excessive Data Exposure (Rò rỉ JSON API):** **PASS** —
   - Số CCCD và BHYT trên danh sách bệnh nhân và hồ sơ tóm tắt luôn bị loại bỏ trường gốc (`citizen_id`, `insurance_number`) và chỉ hiển thị dạng che (`********9988`).
   - `CASHIER` chỉ thấy `invoice` và thông tin hành chính cơ bản; `diagnoses`, `prescription_items`, `diagnostic_items[*].result`, `medical_history` đều rỗng.
   - `PHARMACIST` chỉ thấy `prescription` và `prescription_items`; `invoice`, `diagnoses`, `diagnostic_items[*].result` đều ẩn.
   - `PATIENT` tuyệt đối không đọc được `/studies/{id}/ai`, `/studies/{id}/hermes` (`403`), không thấy `events` nội bộ hay báo cáo `DRAFT`/`SIGNED` chưa `RELEASED`.
4. **Mass Assignment & Input Validation:** **PASS** — Các schema đầu vào nhạy cảm (`UserInput`, `UserUpdate`, `PatientInput`, `PatientUpdate`, `StudyInput`, ...) cấu hình `ConfigDict(extra="forbid")`, chặn tiêm trường lạ như `role`, `permissions`, `status`, `is_superuser` (`422 VALIDATION_ERROR`).
5. **CSRF Origin Check & Rate Limiting:** **PASS** — Các endpoint xác thực (`login`, `refresh`, `logout`, `change-password`, `password-recovery-requests`) kiểm tra chặt header `Origin` khớp `CORS_ORIGINS` (`403 Request origin is not allowed` khi sai nguồn) và giới hạn tốc độ qua Redis Lua script (`429 RATE_LIMITED`).
6. **Ranh giới Pháp lý AI (`AIResult` vs `DoctorReview`) & Audit Log:** **PASS** —
   - Kết quả AI lưu bất biến tại `ai_results` (kèm cờ `is_mock` và provenance); bác sĩ thẩm định độc lập tại `doctor_reviews` và tự soạn/ký/phát hành `reports` (được bảo vệ bởi trigger PostgreSQL chống sửa đổi sau khi ký ở migration `0003_immutable_guards`).
   - Nhật ký `/api/v1/admin/audit` không chứa mật khẩu, token, số CCCD thô hay nội dung chẩn đoán lâm sàng nhạy cảm.

---

## 5. Lưu ý kiến trúc nhỏ đã ghi nhận (Low / Informational — Không rủi ro leo thang đặc quyền)

- **Endpoint kế thừa MVP `POST /api/v1/studies/{study_id}/laboratory` (`backend/app/modules/laboratory/routes.py`):** Sử dụng quyền `clinical.write` để phục vụ bước nhập thông tin xét nghiệm tham khảo trước chụp trên màn hình `StudySetupPage` cho các ca chụp độc lập (standalone Study). Đối với quy trình y lệnh xét nghiệm bệnh viện chính thức (`/api/v1/diagnostic-items/{id}/result`), hệ thống bắt buộc kiểm tra nghiêm ngặt `"LAB_STAFF" in actor.roles` và phân công phòng `StaffAssignment`. Hành vi này là chủ đích thiết kế và không cho phép `IMAGING_STAFF` xác nhận y lệnh xét nghiệm của khoa Xét nghiệm.
