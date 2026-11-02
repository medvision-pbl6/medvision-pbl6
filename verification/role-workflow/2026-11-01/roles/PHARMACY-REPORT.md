# BÁO CÁO KIỂM THỬ VAI TRÒ: PHARMACIST (DƯỢC SĨ & CẤP PHÁT THUỐC)
**Role Code:** `PHARMACIST`  
**Test Account:** `pharmacist@example.com` (Demo Pharmacist 1)  
**Workspace Routes:** `/pharmacy/queue`  
**Audit Date:** 2026-11-01  
**Verdict:** **PASS (ĐẠT)**

---

## 1. Tổng quan vai trò & Quyền hạn thực tế
Role `PHARMACIST` chịu trách nhiệm chuẩn bị thuốc theo đúng đơn của bác sĩ, kiểm tra đối chiếu từng khoản thuốc trong đơn điện tử, xác nhận cấp phát từng món và bàn giao thuốc kèm lời dặn cho bệnh nhân.
- **Quyền hạn được cấp trong Backend (`seed.py`):**
  - `pharmacy.read`, `pharmacy.write`: Đọc hàng đợi cấp thuốc (`pharmacy_queue`), chuyển trạng thái chuẩn bị (`preparing`), xác nhận từng món thuốc (`items/{id}/dispense`), hoàn tất cấp thuốc (`ready` $\rightarrow$ `dispensed`).
  - `encounters.read`: Xem thông tin hành chính của lượt khám liên quan.
- **Ranh giới an toàn:** Dược sĩ **không được tự ý thay đổi danh mục thuốc trong đơn của bác sĩ**, không có quyền truy cập hồ sơ nhập viện (`admissions`), không có quyền thu ngân hay sửa đổi bảng giá.

---

## 2. Kết quả kiểm thử chức năng (Functional Tests)

| Mã Test | Nội dung kiểm thử | Kết quả thực tế | Trạng thái |
|---|---|---|---|
| **PHA-01** | Xem hàng đợi cấp phát thuốc (`/pharmacy/queue`). | Hiển thị các đơn thuốc đã được thu ngân xác nhận thanh toán (`PAID`), phân loại theo mã lượt khám. | **PASS** |
| **PHA-02** | Bắt đầu chuẩn bị thuốc (`update_dispense(target="preparing")`). | Chuyển trạng thái đơn sang `PREPARING`, khóa đơn để một dược sĩ duy nhất xử lý, tránh nhầm lẫn. | **PASS** |
| **PHA-03** | Xác nhận cấp từng khoản thuốc (`dispense_item`). | Bắt buộc kiểm tra và nhấn xác nhận từng dòng thuốc trong đơn (Amoxicillin, Paracetamol), ghi nhận `is_dispensed=True` và timestamp. | **PASS** |
| **PHA-04** | Chuyển đơn sang sẵn sàng giao (`update_dispense(target="ready")`). | Chỉ cho phép chuyển sang `READY` khi **100% các món thuốc** trong đơn đã được xác nhận cấp phát. | **PASS** |
| **PHA-05** | Hoàn tất giao thuốc cho người bệnh (`update_dispense(target="dispensed")`). | Đánh dấu `DISPENSED`, tự động kích hoạt máy trạng thái hoàn tất toàn bộ chu trình khám ngoại trú (`COMPLETED`). | **PASS** |

---

## 3. Kiểm thử an ninh & Kiểm soát chất lượng cấp phát (Dispensing Safeguards)

Bằng chứng kiểm thử tự động tại `verification/role-workflow/2026-11-01/evidence/audit-execution-summary.json`:
```json
"pharmacistToAdmissionQueue": {
  "allowed": false,
  "status": 403,
  "code": "FORBIDDEN"
}
```
1. **Truy cập hàng đợi nội trú (`/admissions/queue`):** Bị từ chối với HTTP 403 `FORBIDDEN`.
2. **Kiểm tra chống bỏ sót thuốc (Incomplete Dispense Prevention):**
   - Nếu dược sĩ cố tình gọi `target="ready"` hoặc `target="dispensed"` khi còn bất kỳ dòng thuốc nào chưa được bấm `dispense_item`, backend ném ngay lỗi:
     $$\text{DomainError: ALL\_ITEMS\_MUST\_BE\_DISPENSED (HTTP 400)}$$
   - Quy tắc này bảo đảm người bệnh nhận đủ 100% thuốc theo đúng phác đồ điều trị của bác sĩ.
3. **Chống can thiệp đơn thuốc ngoài chỉ định:** Dược sĩ không có API endpoint nào để thêm hoặc bớt dòng thuốc ra khỏi đơn đã ký của bác sĩ.

---

## 4. Đánh giá Giao diện & Trải nghiệm (UI/UX)
- **Hình ảnh bằng chứng:** `evidence/pharmacy-queue.png`
- **Giao diện làm việc:** Bảng đơn thuốc hiển thị danh sách trực quan, có checklist từng loại thuốc (tên hoạt chất, hàm lượng, dạng bào chế, số lượng, hướng dẫn uống).
- **Trạng thái:** Các nút hành động được thiết kế tuần tự (`Bắt đầu chuẩn bị` $\rightarrow$ `Tích chọn từng thuốc` $\rightarrow$ `Sẵn sàng gọi nhận` $\rightarrow$ `Hoàn tất giao thuốc`), ngăn ngừa thao tác nhầm lẫn.

---

## 5. Kết luận & Đề xuất
- **Đánh giá chung:** Role `PHARMACIST` tuân thủ nghiêm ngặt các quy định về an toàn dược bệnh viện, luồng xác nhận đa thuốc hoạt động hoàn hảo trong kịch bản E2E.
- **Khuyến nghị nâng cấp:** Bổ sung tính năng quét mã vạch (Barcode/QR Scan) trên hộp thuốc thực tế để đối chiếu tự động với mã định danh thuốc trong kho trước khi cho phép bấm hoàn tất.

