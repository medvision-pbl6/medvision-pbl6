# BÁO CÁO KIỂM TOÁN AN NINH & PHÂN QUYỀN RBAC (SECURITY & RBAC AUDIT REPORT)
**Document ID:** SEC-2026-11-01  
**Scope:** Toàn bộ cơ chế xác thực, phân quyền vai trò (Role-Based Access Control), bảo vệ định danh bệnh nhân và tính toàn vẹn vết kiểm toán.

---

## 1. Xác thực & Quản lý Phiên làm việc (Authentication & Session Management)

### Kết quả kiểm định thực tế:
1. **Thuật toán băm mật khẩu:** Sử dụng chuẩn mã hóa hiện đại Argon2id (`test_argon2_hash_and_verify` PASSED), kháng cự hiệu quả các cuộc tấn công vét cạn (brute-force) và GPU cracking.
2. **Cơ chế xoay vòng Refresh Token (Token Family Rotation):**
   - Mỗi lần refresh token thành công, refresh token cũ bị hủy và thay thế bằng refresh token mới.
   - Nếu phát hiện refresh token cũ bị dùng lại (Replay Attack), hệ thống tự động phát hiện vi phạm và **thu hồi toàn bộ gia đình token (Token Family)** của người dùng đó (`test_refresh_rotation_and_replay_revoke_family` PASSED).
3. **Chống rò rỉ mật khẩu trong phản hồi xác thực:**
   - Khi form đăng ký hoặc đăng nhập bị lỗi validation, backend không bao giờ phản hồi lại chuỗi mật khẩu trong payload lỗi (`test_validation_does_not_echo_password` PASSED).
4. **Bắt buộc đổi mật khẩu lần đầu (`must_change_password`):**
   - Khi tài khoản cổng bệnh nhân mới được cấp phát hoặc vừa được reset mật khẩu tạm thời, cờ `must_change_password=True` được kích hoạt. Người dùng bị cưỡng chế chuyển hướng đến `/change-password`, không thể truy cập bất kỳ dữ liệu lâm sàng nào trước khi thiết lập mật khẩu cá nhân mới.

---

## 2. Bảo vệ Định danh Bệnh nhân & Che mờ Dữ liệu Nhạy cảm (Identity Protection & Data Masking)

Theo tiêu chuẩn bảo mật dữ liệu y tế (HIPAA & ISO 27799):
1. **Che mờ số Căn cước công dân (CCCD):**
   - Trên các giao diện tiếp đón công cộng và danh sách bệnh nhân ngoại trú, số CCCD luôn được trả về dạng đã che giấu (ví dụ: `048092******` hoặc `****5678`).
   - Chuỗi định danh gốc chỉ được lưu trữ an toàn trong cơ sở dữ liệu đã mã hóa và chỉ được đối chiếu khi thực hiện thủ tục xác minh pháp lý trực tiếp (`test_patient_list_masks_citizen_identifier` PASSED).
2. **Che mờ số Thẻ Bảo hiểm Y tế (BHYT):**
   - Số thẻ BHYT tuân thủ nguyên tắc hiển thị tối thiểu cần thiết (`minimum necessary disclosure`), ngăn ngừa nguy cơ nhân viên quầy vô tình làm lộ số định danh bảo hiểm cho những người xung quanh.
3. **Cơ chế khôi phục mật khẩu có kiểm toán (`Verified Password Recovery`):**
   - Nhân viên tiếp đón chỉ có thể thực hiện khôi phục mật khẩu khi có sự hiện diện trực tiếp của bệnh nhân và đối chiếu giấy tờ tùy thân hợp lệ. Mọi lần reset mật khẩu đều được gắn cờ sự kiện kiểm toán đặc biệt (`PASSWORD_RECOVERY_ISSUED`).

---

## 3. Phòng vệ Phân quyền theo Chiều ngang & Chiều dọc (Horizontal & Vertical Privilege Separation)

### 3.1. Phân quyền theo chiều dọc (Vertical RBAC - Role Boundaries)
| Vai trò người dùng | Nỗ lực truy cập trái phép | Kết quả kiểm toán thực tế |
|---|---|---|
| `PATIENT` | Gọi API tạo lượt khám `/encounters` | **Bị chặn: HTTP 403 FORBIDDEN** |
| `PATIENT` | Gọi API danh sách người dùng `/admin/users` | **Bị chặn: HTTP 403 FORBIDDEN** |
| `PATIENT` | Gọi API nhật ký kiểm toán `/admin/audit` | **Bị chặn: HTTP 403 FORBIDDEN** |
| `RECEPTIONIST` | Gọi API quản trị hệ thống `/admin/users` | **Bị chặn: HTTP 403 FORBIDDEN** |
| `RECEPTIONIST` | Gọi API lưu chẩn đoán `/encounters/{id}/diagnosis` | **Bị chặn: HTTP 403 FORBIDDEN** |
| `DOCTOR` | Gọi API cấu hình danh mục bệnh viện `/admin/departments` | **Bị chặn: HTTP 403 FORBIDDEN** |
| `LAB_STAFF` | Gọi API thu ngân `/billing/queue` | **Bị chặn: HTTP 403 FORBIDDEN** |
| `IMAGING_STAFF` | Gọi API cấp phát thuốc `/pharmacy/queue` | **Bị chặn: HTTP 403 FORBIDDEN** |
| `CASHIER` | Gọi API tạo lượt khám `/encounters` | **Bị chặn: HTTP 403 FORBIDDEN** |
| `INPATIENT_STAFF` | Gọi API thanh toán hóa đơn `/invoices/{id}/pay` | **Bị chặn: HTTP 403 FORBIDDEN** |

### 3.2. Phân quyền theo chiều ngang (Horizontal RBAC - Data Isolation)
- **Bệnh nhân A truy cập dữ liệu Bệnh nhân B:**
  - Endpoint `/encounters/{id}` và `/patient/today` sử dụng truy vấn:
    `where(Patient.user_id == actor.id)`
  - Khi một bệnh nhân cố gắng dò quét ID của bệnh nhân khác qua URL hoặc curl, hệ thống không trả về 403 (nhằm tránh xác nhận sự tồn tại của ID đó) mà trả về **HTTP 404 (Not Found)**.
  - Ngăn ngừa hoàn toàn lỗ hổng IDOR (Insecure Direct Object References).

---

## 4. Kiểm soát Phạm vi Phòng & Chuyên khoa Cận lâm sàng (Room Scope & Service Scope)

1. **Phòng chống can thiệp chéo giữa Xét nghiệm và CĐHA:**
   - Trong `care_routes.py`, hàm `ensure_diagnostic_item_access()` đối chiếu danh mục dịch vụ (`LAB` hoặc `IMAGING`) với vai trò của nhân viên đang thao tác.
   - Nếu nhân viên Khoa Xét nghiệm cố tình nhận ca chụp X-quang, hoặc nhân viên Khoa CĐHA cố tình nhập kết quả xét nghiệm sinh hóa, backend ném ngay lỗi `DIAGNOSTIC_SERVICE_SCOPE_DENIED (HTTP 403)`.
2. **Kiểm tra phân công phòng làm việc (`StaffAssignment`):**
   - Nếu nhân viên đã được gán vào một phòng cụ thể (ví dụ Kỹ thuật viên Nguyễn Văn A được gán phòng `XN01`), nhân viên này không thể thực hiện thao tác gọi số hay nhập kết quả của phòng `XN02` (`ROOM_NOT_ASSIGNED, HTTP 403`).

---

## 5. Tính Toàn vẹn Nhật ký Kiểm toán (Audit Log Integrity)

1. **Mô hình kiểm toán bất biến (Append-only Audit Log):**
   - Bảng `audit_logs` trong cơ sở dữ liệu PostgreSQL chỉ có quyền `INSERT` và `SELECT`.
   - Không có API endpoint nào hỗ trợ cập nhật (`UPDATE`) hoặc xóa (`DELETE`) các bản ghi kiểm toán.
2. **Truy vết đầy đủ thông tin bối cảnh:**
   - Mỗi bản ghi lưu trữ: `actor_id`, `actor_email`, `action`, `resource_type`, `resource_id`, `client_ip`, `user_agent`, `status_code`, `created_at`.
3. **Kiểm tra rà soát dữ liệu trong phiên test:**
   - Trong quá trình kiểm thử tự động, 50 sự kiện kiểm toán đã được ghi nhận liên tục và kiểm tra mẫu tại `admin-audit-events-sample.json`, không phát hiện bất kỳ trường hợp mất dấu vết giao dịch nào.

