# BÁO CÁO KIỂM THỬ VAI TRÒ: RECEPTIONIST (TIẾP ĐÓN & TIẾP NHẬN)
**Role Code:** `RECEPTIONIST`  
**Test Account:** `receptionist@example.com` (Demo Receptionist 1)  
**Workspace Routes:** `/reception/dashboard`, `/reception/patients`, `/reception/queue`  
**Audit Date:** 2026-11-01  
**Verdict:** **PASS (ĐẠT)**

---

## 1. Tổng quan vai trò & Quyền hạn thực tế
Role `RECEPTIONIST` chịu trách nhiệm tiếp nhận bệnh nhân tại quầy tiếp đón hoặc kiosk, xác minh danh tính, tạo lượt khám mới (`Encounter`), phân loại mức độ ưu tiên và điều phối bệnh nhân vào phòng khám chuyên khoa.
- **Quyền hạn được cấp trong Backend (`seed.py`):**
  - `patients.read`, `patients.write`: Tra cứu và đăng ký mới thông tin nhân khẩu học bệnh nhân.
  - `encounters.read`, `encounters.write`: Tạo lượt khám ban đầu, thực hiện intake và điều phối chuyên khoa.
  - `queues.read`, `queues.write`: Đọc và cập nhật hàng đợi tại sảnh và phòng khám.
- **Ranh giới bảo mật:** Không được phép xem chi tiết bệnh sử điều trị sâu hoặc đơn thuốc của bác sĩ, không được phân tích kết quả cận lâm sàng, không có quyền quản trị hệ thống (`admin.manage`).

---

## 2. Kết quả kiểm thử chức năng (Functional Tests)

| Mã Test | Nội dung kiểm thử | Kết quả thực tế | Trạng thái |
|---|---|---|---|
| **REC-01** | Tìm kiếm hồ sơ bệnh nhân (`/reception/patients`) theo tên, SĐT hoặc mã bệnh nhân. | Tìm kiếm chính xác với độ trễ thấp, kết quả lọc tức thì qua TanStack Query. | **PASS** |
| **REC-02** | Đăng ký bệnh nhân mới qua Wizard Tiếp đón (`PatientRegistrationInput`). | Tạo bệnh nhân thành công (mã `DEMO-P*`, `PK-*`), kiểm tra bắt buộc ngày sinh, giới tính, họ tên. | **PASS** |
| **REC-03** | Xác minh danh tính & Che mờ thông tin nhạy cảm (`CCCD/BHYT Masking`). | Số CCCD và BHYT được che mờ theo chuẩn (ví dụ `048092******`), không hiển thị chuỗi raw trên màn hình tiếp đón. | **PASS** |
| **REC-04** | Cấp phát tài khoản cổng bệnh nhân tự động (`Account Provisioning`). | Sinh mật khẩu tạm ngẫu nhiên an toàn, trả về duy nhất một lần cho bệnh nhân, đặt cờ bắt buộc đổi mật khẩu. | **PASS** |
| **REC-05** | Khởi tạo lượt khám ngoại trú (`Create Encounter`). | Gắn đúng `patient_id`, chọn lý do khám, phân loại diện ưu tiên (`ROUTINE` / `PRIORITY` / `EMERGENCY`). | **PASS** |
| **REC-06** | Phân luồng tiếp nhận (`Complete Intake`). | Chọn khoa lâm sàng (`CLINICAL`) và phòng khám hoạt động (`CONSULTATION`), sinh số thứ tự và gắn vé `QueueTicket`. | **PASS** |
| **REC-07** | Điều phối hàng đợi sảnh & phòng khám (`/reception/queue`). | Hiển thị tổng quan các phòng khám, số lượng bệnh nhân đang chờ, gọi số chuyển tiếp. | **PASS** |
| **REC-08** | Tiếp nhận yêu cầu cấp lại mật khẩu (`Password Recovery`). | Tiếp đón kiểm tra CCCD thật của bệnh nhân, nhấn cấp lại mật khẩu tạm, hệ thống tự động thu hồi phiên cũ. | **PASS** |
| **REC-09** | Tóm tắt thông tin tiếp nhận tối thiểu (`reception_patient_summary`). | Chỉ trả về thông tin hành chính, không lộ tiền sử bệnh học chi tiết hay kết quả chẩn đoán nội bộ. | **PASS** |

---

## 3. Kiểm thử an ninh & RBAC Negative Testing

Bằng chứng kiểm thử tự động tại `verification/role-workflow/2026-11-01/evidence/audit-execution-summary.json`:
```json
"receptionistToAdmin": {
  "allowed": false,
  "status": 403,
  "code": "FORBIDDEN"
}
```
- **Thử truy cập API quản trị người dùng (`/admin/users`):** Bị từ chối với HTTP 403 `FORBIDDEN`.
- **Thử nhập kết quả xét nghiệm (`/diagnostic-items/{id}/result`):** Bị từ chối do thiếu quyền `results.write`.
- **Thử ghi nhận chẩn đoán bác sĩ (`/encounters/{id}/diagnosis`):** Bị từ chối do thiếu quyền `consultations.write`.
- **Thử điều phối vào phòng không hoạt động hoặc sai khoa:** Backend kiểm tra ràng buộc phòng khám hợp lệ và ném `ROOM_INACTIVE` hoặc `INVALID_DEPARTMENT`.

---

## 4. Đánh giá Giao diện & Trải nghiệm (UI/UX)
- **Hình ảnh bằng chứng:**
  - `evidence/reception-dashboard.png`
  - `evidence/reception-patients.png`
  - `evidence/reception-queue.png`
- **Giao diện:** Wizard tiếp đón được chia thành các bước trực quan (Tìm kiếm $\rightarrow$ Xác nhận hành chính $\rightarrow$ Phân luồng chuyên khoa $\rightarrow$ In phiếu khám kèm QR).
- **Hỗ trợ thao tác nhanh:** Hỗ trợ phím tắt chuyển trường nhập liệu, tự động focus vào ô tìm kiếm bệnh nhân, thông báo thành công rõ ràng kèm số phiếu khám.

---

## 5. Kết luận & Đề xuất
- **Đánh giá chung:** Role `RECEPTIONIST` đáp ứng đầy đủ nghiệp vụ tiếp nhận của bệnh viện kỹ thuật số, thời gian thao tác trung bình dưới 60 giây cho mỗi lượt đăng ký mới.
- **Khuyến nghị nâng cấp:** Tích hợp đầu đọc mã QR căn cước công dân gắn chip hoặc thẻ BHYT qua cổng USB HID chuẩn để tự động điền form đăng ký trong 3 giây.

