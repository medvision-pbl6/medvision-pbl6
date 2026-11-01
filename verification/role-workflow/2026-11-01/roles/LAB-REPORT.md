# BÁO CÁO KIỂM THỬ VAI TRÒ: LAB_STAFF (XÉT NGHIỆM Y KHOA)
**Role Code:** `LAB_STAFF`  
**Test Account:** `lab_staff@example.com` (Demo Lab_Staff 1)  
**Workspace Routes:** `/lab/queue`  
**Audit Date:** 2026-11-01  
**Verdict:** **PASS (ĐẠT)**

---

## 1. Tổng quan vai trò & Quyền hạn thực tế
Role `LAB_STAFF` đảm nhận công tác phân tích các mẫu bệnh phẩm (huyết học, sinh hóa, nước tiểu), nhập kết quả định lượng/định tính, đối chiếu khoảng tham chiếu sinh học và tải lên các phiếu xét nghiệm đính kèm.
- **Quyền hạn được cấp trong Backend (`seed.py`):**
  - `orders.read`: Đọc danh sách chỉ định cận lâm sàng trong danh mục Xét nghiệm (`category == "LAB"`).
  - `results.write`: Bắt đầu thực hiện mẫu (`start`), nhập kết quả phân tích (`result`), tải lên tệp đính kèm (`attachments`).
  - `queues.read`, `queues.write`: Quản lý danh sách hàng đợi phòng xét nghiệm.
- **Ranh giới an toàn (Scope Restriction):** Kỹ thuật viên xét nghiệm **chỉ được phép xử lý các dịch vụ thuộc nhóm `LAB`**, không có quyền thực hiện chỉ định X-quang/CĐHA (`IMAGING`), không có quyền thu ngân hay cấp phát thuốc.

---

## 2. Kết quả kiểm thử chức năng (Functional Tests)

| Mã Test | Nội dung kiểm thử | Kết quả thực tế | Trạng thái |
|---|---|---|---|
| **LAB-01** | Xem hàng đợi chỉ định xét nghiệm (`/lab/queue`). | Hiển thị chính xác các chỉ định nhóm `LAB` (ví dụ `CBC` - Công thức máu, `GLU` - Đường huyết), sắp xếp theo thứ tự ưu tiên. | **PASS** |
| **LAB-02** | Tiếp nhận mẫu & Bắt đầu phân tích (`start_diagnostic`). | Chuyển trạng thái chỉ định sang `IN_PROGRESS`, cập nhật trạng thái chung của lượt khám. | **PASS** |
| **LAB-03** | Nhập kết quả xét nghiệm (`complete_result`). | Lưu trị số đo (ví dụ `12.5 G/L`), khoảng tham chiếu (`4-10`), cờ cảnh báo (`HIGH` / `LOW` / `NORMAL`) và ghi chú kỹ thuật. | **PASS** |
| **LAB-04** | Đính kèm tệp tài liệu kết quả (`upload_diagnostic_attachment`). | Hỗ trợ tải lên file tài liệu lâm sàng (`ClinicalDocument`), lưu trữ an toàn, tự động tính toán mã băm SHA-256. | **PASS** |
| **LAB-05** | Tự động chuyển giao kết quả về phòng khám bác sĩ. | Khi toàn bộ các mục xét nghiệm trong phiếu đạt `VERIFIED`, encounter tự động kích hoạt chuyển trạng thái sang `RESULTS_READY` và tạo vé tái khám cho bác sĩ. | **PASS** |

---

## 3. Kiểm thử an ninh & Phân lập chuyên môn (Cross-Access Prevention)

Bằng chứng kiểm thử tự động tại `verification/role-workflow/2026-11-01/evidence/audit-execution-summary.json`:
```json
"labStaffToBilling": {
  "allowed": false,
  "status": 403,
  "code": "FORBIDDEN"
}
```
1. **Truy cập hàng đợi thu ngân (`/billing/queue`):** Bị chặn với HTTP 403 `FORBIDDEN`.
2. **Thử can thiệp chỉ định X-quang (`IMAGING`):** Hàm `ensure_diagnostic_item_access()` kiểm tra `required_role = "IMAGING_STAFF"`. Nếu `LAB_STAFF` cố tình gửi request, backend ném ngay ngoại lệ:
   $$\text{DomainError: DIAGNOSTIC\_SERVICE\_SCOPE\_DENIED (HTTP 403)}$$
3. **Kiểm tra phân công phòng (`StaffAssignment`):** Kỹ thuật viên chỉ có thể cập nhật kết quả tại phòng lấy mẫu/phân tích được phân công.

---

## 4. Đánh giá Giao diện & Trải nghiệm (UI/UX)
- **Hình ảnh bằng chứng:** `evidence/lab-queue.png`
- **Giao diện làm việc:** Bảng hàng đợi xét nghiệm có màu sắc phân loại cờ rõ ràng: cờ đỏ cho trị số bất thường nguy cấp (`HIGH`/`LOW`), cờ xanh cho trị số bình thường (`NORMAL`).
- **Thao tác:** Nút "Bắt đầu thực hiện" và "Nhập kết quả" bố trí trực tiếp trên từng dòng, kèm popup nhập liệu nhanh có kiểm tra định dạng số.

---

## 5. Kết luận & Đề xuất
- **Đánh giá chung:** Role `LAB_STAFF` vận hành trơn tru, logic liên kết tự động hóa cao giúp bác sĩ nhận kết quả xét nghiệm ngay lập tức mà không cần nhân viên vận chuyển giấy tờ.
- **Khuyến nghị nâng cấp:** Hỗ trợ kết nối chuẩn giao thức LIS (Laboratory Information System) qua cổng HL7/ASTM để tự động lấy kết quả trực tiếp từ máy phân tích sinh hóa/huyết học tự động.

