# Báo cáo Kiểm thử Toàn diện Hệ thống & Kiểm toán Bảo mật Y tế (Tháng 11/2026)

- **Ngày thực hiện:** 25/11/2026
- **Vai trò thực hiện:** QA Architect & Healthcare Security Auditor
- **Môi trường kiểm định:** Docker Compose trên WSL2 Linux (`PostgreSQL 18.6 + pgvector 0.8.6`, `Redis 8.2.9`, `FastAPI 0.141.1 / Python 3.13.15`, `React 19.3.0 / @mui/material 9.4.0 / Vite 8.1.0`, `Google Chrome Headless CDP` tại `1440x900` & `375x812`)
- **Tài liệu đối chiếu gốc:** `TEST_REPORT.md` (tại thư mục gốc dự án) và `docs/POST-AUDIT-TDD-REMEDIATION-2026-11.md`

---

## 1. Phạm vi & Quy trình 6 Bước Kiểm thử Hệ thống

Đợt kiểm toán được thực hiện xuyên suốt từ giao diện trình duyệt xuống tầng REST API, Celery Worker, Redis và cơ sở dữ liệu PostgreSQL 18.6 theo đúng 6 bước chuẩn của phân khu `./skill/skilltester/` và `./skill/skillfe/`:

1. **Bước 1 — Khám phá Kiến trúc & Luồng Nghiệp vụ Cốt lõi:** Rà soát 14 module Backend, 45+ bảng PostgreSQL và đối chiếu 4 luồng trọng tâm (Tiếp đón/Đặt lịch khám, Chuyên khoa/Bác sĩ, Kết quả Xét nghiệm & Chẩn đoán Hình ảnh DICOM, Xác thực & Khôi phục CCCD).
2. **Bước 2 — Kiểm thử Hợp đồng FE ↔ BE & Dữ liệu Biên Y tế Việt Nam:** Đối chiếu kiểu dữ liệu Request/Response, trạng thái bất đồng bộ (`Loading`, `Empty`, `Error`, `Retry`, chống bấm đúp) và kiểm tra biên cho SĐT Việt Nam, CCCD 9/12 số, mã BHYT 10/15 ký tự, ngày sinh theo múi giờ `Asia/Ho_Chi_Minh` và đơn giá dịch vụ `Numeric(14,2)`.
3. **Bước 3 — Kiểm thử Toàn vẹn Database, Giao dịch & Chống Đua tranh (`Concurrency`):** Phân tích chỉ mục khóa ngoại, truy vấn `N+1`, khóa dòng `SELECT ... FOR UPDATE`, thứ tự khóa chống Deadlock `40P01`, cấu hình Connection Pool và kiểm chứng đồng thời đa luồng trên PostgreSQL 18.6 cô lập.
4. **Bước 4 — Kiểm toán Bảo mật Dữ liệu Bệnh nhân (PII/PHI) & RBAC:** Kiểm tra kiểm soát truy cập theo vai trò (`Least Privilege`), chống truy cập chéo hồ sơ (`IDOR`), rò rỉ CCCD/BHYT trên URL/log, thu hồi phiên khi đổi mật khẩu, chống vét cạn Rate-Limit theo IP và bộ HTTP Security Headers.
5. **Bước 5 — Thực thi Tự động hóa & Trình duyệt Thực tế:** Chạy toàn bộ công cụ kiểm tra tĩnh/động (`ruff`, `mypy`, `pytest`, `eslint`, `tsc`, `npm audit`, `vite build`) kết hợp kịch bản Headless Chrome CDP đo trực tiếp Console, Network, WCAG 2.2 AA Contrast và vùng chạm `44x44px` trên Desktop (`1440x900`) & Mobile (`375x812`).
6. **Bước 6 — Phân loại Mức độ Rủi ro & Lập Kế hoạch Khắc phục 3 Đợt:** Tổng hợp 30 phát hiện có dẫn chứng `file:line` và log thực nghiệm `PROOF_*` rõ ràng.

---

## 2. Thống kê Tổng hợp 30 Phát hiện Trước & Sau Khắc phục

| Nhóm Mức độ | Số lượng | Tóm tắt Nhóm Vấn đề Phát hiện | Trạng thái Sau Đợt Sửa TDD |
| :--- | :---: | :--- | :---: |
| 🔴 **Critical / Blocker** (`CRIT-01..07`) | **7** | Lộ báo cáo CĐHA bản nháp chưa phát hành sang cổng `PATIENT`; 6 vai trò phi lâm sàng đọc bệnh án nhạy cảm & CCCD thô; `PATCH /patients/{id}` xóa trắng CCCD/BHYT; chỉ định chụp `EMERGENCY` sập `409`; tạo trùng 2 bệnh nhân cùng CCCD/BHYT khi gửi đồng thời; lỗi Poison-Pill treo vĩnh viễn hàng đợi Hermes; giữ khóa `FOR UPDATE` suốt lúc gọi AI/upload & nguy cơ Deadlock. | ✅ **`7/7 FIXED & VERIFIED`** |
| 🟠 **High** (`HIGH-01..12`) | **12** | Chưa có đặc tả đặt lịch hẹn trực tuyến & check-in 3 bước rời rạc; `LAB_STAFF` bị `403` khi đọc tệp XN vừa tải lên; đổi mật khẩu không thu hồi phiên cũ; lộ `/decision-support`; đẩy CCCD/BHYT lên URL `GET ?q=...` & thiếu bộ lọc PII log; thiếu validate SĐT/CCCD/BHYT/ngày sinh VN & tràn số `Numeric(14,2)`; lách Rate-Limit theo IP; phân quyền hàng đợi & ghi đè bác sĩ; thiếu 18 FK Index & truy vấn `N+1`; thiếu `eslint`/`vitest` & 2 lỗ hổng `npm audit`. | ✅ **`12/12 FIXED & VERIFIED`** |
| 🟡 **Medium / Low** (`MED-01..08`, `LOW-01..04`) | **11** | Thiếu HTTP Security Headers & lộ chuỗi lỗi nội bộ tại `/ready`; thiếu `AbortSignal.timeout`; thiếu `<QueryState>` & khóa `disabled={isPending}`; xung đột `409` khi phát hành báo cáo sau xác nhận KTV; 18+ nhãn màu phụ trang chủ `< 4.5:1`; chưa nối chuyên khoa động từ API; lệch liên kết ca chụp & `idempotency_key`; lỗi `404 /favicon` & `401 /auth/refresh` thừa; hiển thị giới tính/UUID ký & thiếu `Dockerfile` non-root. | ✅ **`11/11 FIXED & VERIFIED`** |
| **TỔNG CỘNG** | **30** | Toàn bộ 30 phát hiện đã được viết bài test tái hiện lỗi và khắc phục dứt điểm. | ✅ **`30/30 FIXED & VERIFIED`** |

---

## 3. Tóm tắt Danh mục 30 Mã Phát hiện Trọng tâm

### 3.1. Nhóm 🔴 Critical (`CRIT-01` → `CRIT-07`)
- **`CRIT-01`:** `GET /api/v1/encounters/{id}` trả nguyên văn `ReportVersion` bản nháp chưa phát hành (`released_at IS NULL`) và ghi chú khám nội bộ cho tài khoản `PATIENT`.
- **`CRIT-02`:** Các vai trò phi lâm sàng (`CASHIER`, `PHARMACIST`, `RECEPTIONIST`) đọc được chẩn đoán ICD-10 nhạy cảm, kết quả xét nghiệm, ca chụp và số CCCD/BHYT chưa che mà không ghi `AuditLog`.
- **`CRIT-03`:** Hộp thoại sửa bệnh nhân kết hợp `payload.model_dump()` (thiếu `exclude_unset=True`) ghi đè xóa sạch `citizen_id`, `insurance_number` và liên hệ khẩn cấp về chuỗi rỗng.
- **`CRIT-04`:** Ràng buộc `ck_studies_study_priority` chỉ cho phép `('ROUTINE','URGENT')`, làm sập `409 CONFLICT` khi tạo ca chụp DICOM từ y lệnh cấp cứu `'EMERGENCY'`.
- **`CRIT-05`:** Thiếu Partial Unique Index cho `citizen_id` và `insurance_number` trên bảng `patients`, dẫn tới tạo trùng hồ sơ khi hai yêu cầu đến đồng thời (`TOCTOU`).
- **`CRIT-06`:** Khi bác sĩ chọn `review-without-hermes`, bản ghi `HermesRun` đang `QUEUED` không được hủy sang `SKIPPED`, khiến Worker ném `DomainError` lặp vô tận mỗi 5 giây và làm kẹt toàn bộ hàng đợi Hermes.
- **`CRIT-07`:** Worker và luồng tải tệp giữ giao dịch khóa dòng trong lúc chờ I/O đĩa/mạng; khóa nhiều `Room`/`Bed` chưa sắp xếp thứ tự UUID dễ gây Deadlock; `create_async_engine` chưa cấu hình `pool_pre_ping` và timeout.

### 3.2. Nhóm 🟠 High (`HIGH-01` → `HIGH-12`)
- **`HIGH-01` & `HIGH-08`:** Tiếp đón tại quầy gọi rời rạc 3 API không nguyên tử dễ làm kẹt lượt khám ở `REGISTERED`; hệ thống cần tài liệu kiến trúc chuẩn cho phân hệ Đặt lịch trực tuyến (`docs/ONLINE-APPOINTMENT-DESIGN.md`).
- **`HIGH-02`:** KTV Xét nghiệm tải tệp kết quả lên nhưng bị `403` khi xem danh sách; thiếu giao diện tải tệp cho Bác sĩ và Bệnh nhân (khi kết quả đã xác nhận).
- **`HIGH-03`:** `POST /auth/change-password` không thu hồi các `AuthSession` đang mở ở thiết bị/tab khác và điều hướng cứng sai vai trò.
- **`HIGH-04`:** `GET /encounters/{id}/decision-support` thiếu kiểm tra quyền `consultations.write` của Bác sĩ.
- **`HIGH-05`:** Tra cứu bệnh nhân đẩy trực tiếp CCCD/BHYT lên URL `GET /patients?q=...`, trả `insurance_number` thô và chưa kích hoạt bộ lọc che PII trong log hệ thống.
- **`HIGH-06` & `HIGH-07`:** Thiếu kiểm tra định dạng SĐT Việt Nam, CCCD `9|12` số, mã BHYT `10|15` ký tự, ngày sinh hợp lệ theo giờ Việt Nam, hạn thẻ BHYT (`valid_to >= valid_from`) và cận trên `Numeric(14,2)`.
- **`HIGH-09`:** Rate-limit chưa chặn tấn công rải tài khoản (Credential Spray) theo IP, chưa khóa yêu cầu khôi phục mật khẩu khi nhập sai CCCD quá số lần quy định và chưa dùng Redis Connection Pool.
- **`HIGH-10`:** Các thao tác `complete`/`skip`/`transfer` phiếu hàng đợi thiếu kiểm tra quyền dịch vụ; thiếu kiểm tra bác sĩ phụ trách chính và chưa tự động đóng phiếu `IN_SERVICE` khi kết thúc khám.
- **`HIGH-11`:** Thiếu 18 chỉ mục khóa ngoại (FK Indexes), thiếu partial/functional index đường nóng và tồn tại truy vấn `N+1` trên hàng đợi thu ngân, nhà thuốc, nội trú và quản trị người dùng.
- **`HIGH-12`:** Thiếu cấu hình `ESLint` làm gãy `npm run lint`, chưa có bộ kiểm thử đơn vị `Vitest` và tồn tại 2 cảnh báo lỗ hổng phụ thuộc bắc cầu trong `npm audit --omit=dev`.

### 3.3. Nhóm 🟡 Medium & Low (`MED-01` → `MED-08`, `LOW-01` → `LOW-04`)
- **`MED-01`:** Phản hồi HTTP thiếu bộ Security Headers (`CSP`, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, `HSTS`) và `/api/v1/ready` trả trực tiếp thông điệp ngoại lệ nội bộ khi lỗi `503`.
- **`MED-02` & `MED-03`:** `fetch` trong `client.ts` thiếu `AbortSignal.timeout`; nhiều màn hình phân hệ bệnh viện thiếu `<QueryState>` (báo nhầm "không có lịch khám" khi đứt mạng) và thiếu khóa `disabled={isPending}`.
- **`MED-04`:** Phát hành báo cáo X-quang sau khi KTV đã xác nhận kết quả gây xung đột chuyển trạng thái `409`.
- **`MED-05` & `MED-06`:** Nhãn màu phụ trên trang chủ có độ tương phản `< 4.5:1`; danh sách chuyên khoa trên cổng công khai chưa đồng bộ động từ API và nội dung giới thiệu cần khớp phạm vi quyền xem báo cáo đã phát hành của bệnh nhân.
- **`MED-07` & `MED-08`:** Ghép ca chụp theo tên dịch vụ thay vì `diagnostic_order_item_id`; sinh mới `idempotency_key` mỗi lần bấm lại và thiếu trigger bất biến trên bảng CDS.
- **`LOW-01` → `LOW-04`:** Thiếu `favicon.svg` (`404`), gọi thừa `POST /auth/refresh` (`401`) với khách chưa đăng nhập, hiển thị mã giới tính/UUID bác sĩ ký chưa thân thiện, điều hướng sai nút "Bàn làm việc" cho 4 vai trò hỗ trợ và thiếu `Dockerfile` non-root + khóa `DOCS_ENABLED` ở môi trường production.

> Toàn bộ dẫn chứng chi tiết, kịch bản tái hiện và đối chiếu mã nguồn từng mục được lưu trữ đầy đủ tại `TEST_REPORT.md` và báo cáo khắc phục `docs/POST-AUDIT-TDD-REMEDIATION-2026-11.md`.
