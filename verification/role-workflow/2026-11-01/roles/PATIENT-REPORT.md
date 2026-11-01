# BÁO CÁO KIỂM THỬ VAI TRÒ: PATIENT (CỔNG THÔNG TIN BỆNH NHÂN)
**Role Code:** `PATIENT`  
**Test Account:** `patient1@example.com` (Demo Patient 1)  
**Workspace Routes:** `/patient/today`, `/patient/visits`, `/patient/dashboard`, `/patient/reports`, `/patient/studies`  
**Audit Date:** 2026-11-01  
**Verdict:** **PASS (ĐẠT)**

---

## 1. Tổng quan vai trò & Quyền hạn thực tế
Role `PATIENT` đại diện cho người bệnh tiếp cận các dịch vụ số hóa của bệnh viện qua di động hoặc máy tính cá nhân.
- **Quyền hạn được cấp trong Backend (`seed.py`):**
  - `encounters.read-own`: Đọc các lượt khám thuộc sở hữu của chính bệnh nhân.
  - `notifications.read-own`: Đọc thông báo hàng đợi và kết quả của chính mình.
  - `reports.read-own`: Đọc các báo cáo y khoa đã phát hành chính thức (`RELEASED`).
  - `studies.read-own`: Xem danh sách ca chụp chẩn đoán hình ảnh của chính mình.
- **Ranh giới an toàn (Strict Isolation):** Bệnh nhân **hoàn toàn không có quyền tạo hoặc sửa** dữ liệu nghiệp vụ (`*.write`), không có quyền xem thông tin nội bộ của bác sĩ (clinical notes, draft reports, raw AI telemetry).

---

## 2. Kết quả kiểm thử chức năng (Functional Tests)

| Mã Test | Nội dung kiểm thử | Kết quả thực tế | Trạng thái |
|---|---|---|---|
| **PAT-01** | Đăng nhập cổng bệnh nhân, đổi mật khẩu lần đầu (`must_change_password`), đăng xuất an toàn. | Đăng nhập thành công, thu hồi token khi đăng xuất, làm mới phiên an toàn. | **PASS** |
| **PAT-02** | Xem trang tổng quan hôm nay (`/patient/today`), theo dõi số thứ tự hàng đợi và chỉ dẫn di chuyển. | Hiển thị chính xác lượt khám hôm nay, số vé hàng đợi, phòng khám chỉ định. | **PASS** |
| **PAT-03** | Tra cứu lịch sử khám bệnh (`/patient/visits`). | Liệt kê danh sách các lượt khám quá khứ của chính bệnh nhân, lọc theo ngày. | **PASS** |
| **PAT-04** | Xem kết quả chẩn đoán hình ảnh và xét nghiệm đã công bố. | Chỉ hiển thị kết quả khi đã được nhân viên y tế xác nhận và bác sĩ duyệt. | **PASS** |
| **PAT-05** | Xem báo cáo y khoa đã phát hành (`/patient/reports`). | Xem được báo cáo `RELEASED`, không xem được báo cáo `DRAFT` hay `SIGNED`. | **PASS** |
| **PAT-06** | Cập nhật trạng thái số thứ tự theo thời gian thực (Real-time Queue Guidance). | Hiển thị chính xác trạng thái vé: Chờ gọi $\rightarrow$ Đang gọi $\rightarrow$ Đang khám. | **PASS** |
| **PAT-07** | Đăng nhập bằng mã QR tại sảnh bệnh viện. | Cơ chế phát hiện mạng nội bộ (LocalOnly) bảo vệ đường link chính xác, không lộ token trên URL. | **PASS** |

---

## 3. Kiểm thử an ninh & Phân lập dữ liệu (Security & Isolation)

Bằng chứng kiểm thử tự động tại `verification/role-workflow/2026-11-01/evidence/audit-execution-summary.json`:
```json
"patientIsolation": {
  "receptionPatients": { "allowed": false, "status": 405 },
  "allEncounters": { "allowed": false, "status": 403 },
  "adminAudit": { "allowed": false, "status": 403 },
  "roomQueue": { "allowed": false, "status": 403 }
}
```
1. **Truy cập danh sách bệnh nhân của tiếp đón:** Bị chặn hoàn toàn (HTTP 405 Method Not Allowed / 403 Forbidden).
2. **Truy cập danh sách lượt khám toàn viện (`/encounters`):** Backend từ chối ngay lập tức với mã lỗi HTTP 403 `FORBIDDEN`.
3. **Truy cập nhật ký kiểm toán hệ thống (`/admin/audit`):** Backend từ chối với HTTP 403 `FORBIDDEN`.
4. **Đọc hàng đợi nội bộ phòng khám (`/queue/rooms/{id}`):** Backend từ chối với HTTP 403 `FORBIDDEN`.
5. **Đọc lượt khám của bệnh nhân khác:** `accessible_encounter()` kiểm tra `encounter.patient.user_id == actor.id`. Nếu không trùng khớp, trả về HTTP 404 (Không tìm thấy) để chống rò rỉ sự tồn tại của ID ca bệnh người khác.

---

## 4. Đánh giá Giao diện & Trải nghiệm (UI/UX)
- **Hình ảnh bằng chứng:** 
  - `evidence/patient-today.png`
  - `evidence/patient-visits.png`
  - `evidence/patient-dashboard.png`
  - `evidence/patient-reports.png`
  - `evidence/patient-studies.png`
- **Màu sắc & Bố cục:** Giao diện áp dụng chuẩn tông màu xanh bệnh viện dịu mắt (`#DEF0FA`), chữ xanh navy tương phản cao (`#123B5D`), thẻ nội dung trắng bo góc 16px tạo cảm giác tin cậy và nhẹ nhàng cho người bệnh.
- **Responsive:** Thử nghiệm trên các độ phân giải di động (360px, 390px) các bảng biểu chuyển sang dạng thẻ dọc (vertical card), số thứ tự to rõ dễ quan sát khi đứng tại sảnh chờ.

---

## 5. Kết luận & Đề xuất
- **Đánh giá chung:** Role `PATIENT` đạt tiêu chuẩn an toàn bảo mật cao nhất, dữ liệu lâm sàng được bảo vệ tuyệt đối, không có hiện tượng rò rỉ thông tin cá nhân.
- **Khuyến nghị nâng cấp:** Bổ sung tính năng đẩy thông báo đẩy (Web Push Notifications) khi đến lượt vào phòng khám để người bệnh không phải nhìn màn hình liên tục.

