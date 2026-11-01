# BÁO CÁO KIỂM THỬ VAI TRÒ: INPATIENT_STAFF (QUẢN LÝ NỘI TRÚ)
**Role Code:** `INPATIENT_STAFF`  
**Test Account:** `inpatient_staff@example.com` (Demo Inpatient_Staff 1)  
**Workspace Routes:** `/inpatient/admissions`  
**Audit Date:** 2026-11-01  
**Verdict:** **PASS (ĐẠT)**

---

## 1. Tổng quan vai trò & Quyền hạn thực tế
Role `INPATIENT_STAFF` phụ trách quản lý phân khu nội trú, tiếp nhận các yêu cầu nhập viện từ phòng khám chuyên khoa, kiểm tra tình trạng giường trống, thực hiện xếp giường cho bệnh nhân (`assign-bed`), điều phối chuyển giường (`transfer-bed`) và giải phóng giường khi bệnh nhân xuất viện (`discharge`).
- **Quyền hạn được cấp trong Backend (`seed.py`):**
  - `admissions.read`, `admissions.write`: Xem hàng đợi nhập viện (`admissions_queue`), xếp giường, chuyển giường và xuất viện.
  - `patients.read`, `encounters.read`: Xem hồ sơ bệnh nhân nội trú.
  - `queues.read`, `queues.write`: Quản lý luồng hàng đợi nội trú.
- **Ranh giới an toàn:** Nhân viên nội trú **không được tự ý đưa ra quyết định nhập viện** (chỉ bác sĩ mới có quyền `request_admission`), không có quyền thu viện phí hay kê đơn thuốc.

---

## 2. Kết quả kiểm thử chức năng (Functional Tests)

| Mã Test | Nội dung kiểm thử | Kết quả thực tế | Trạng thái |
|---|---|---|---|
| **INP-01** | Xem hàng đợi yêu cầu nhập viện (`/inpatient/admissions`). | Hiển thị các ca bệnh có quyết định nhập viện từ bác sĩ (`ADMISSION_REQUESTED`), khoa điều trị chỉ định. | **PASS** |
| **INP-02** | Xếp giường cho bệnh nhân (`assign_bed`). | Lựa chọn giường còn trống (`is_occupied=False`), xác nhận phân giường, chuyển trạng thái nhập viện sang `ADMITTED`. | **PASS** |
| **INP-03** | Chuyển giường điều trị (`transfer_bed`). | Chuyển bệnh nhân sang giường mới (ví dụ từ giường `A-01` sang `A-02`), tự động giải phóng giường cũ và đánh dấu chiếm dụng giường mới. | **PASS** |
| **INP-04** | Hoàn tất xuất viện & Giải phóng giường (`discharge`). | Bác sĩ/nhân viên xác nhận hoàn tất điều trị, hệ thống cập nhật trạng thái `DISCHARGED`, giải phóng giường về trạng thái trống khả dụng. | **PASS** |

---

## 3. Kiểm thử an ninh & Toàn vẹn quản lý giường bệnh (Bed Allocation Safeguards)

Bằng chứng kiểm thử tự động tại `verification/role-workflow/2026-11-01/evidence/audit-execution-summary.json`:
```json
"inpatientStaffToInvoicePay": {
  "allowed": false,
  "status": 403,
  "code": "FORBIDDEN"
}
```
1. **Truy cập thanh toán hóa đơn (`/invoices/{id}/pay`):** Bị từ chối với HTTP 403 `FORBIDDEN`.
2. **Kiểm tra chống xếp trùng giường (Double Bed Allocation Prevention):**
   - Backend sử dụng khóa hàng `get_row(db, Bed, payload.bed_id, lock=True)` (SELECT FOR UPDATE).
   - Kiểm tra `if bed.is_occupied: raise DomainError("BED_OCCUPIED", "Bed is currently occupied", 400)`.
   - Ngăn chặn hoàn toàn tình huống hai bệnh nhân bị xếp vào cùng một giường đang sử dụng.
3. **Kiểm tra đúng chuyên khoa buồng bệnh (Department Ward Validation):**
   - Giường được xếp bắt buộc phải thuộc phòng nằm trong khoa chỉ định nhập viện (`room.department_id == admission.department_id`).

---

## 4. Đánh giá Giao diện & Trải nghiệm (UI/UX)
- **Hình ảnh bằng chứng:** `evidence/inpatient-admissions.png`
- **Giao diện làm việc:** Màn hình quản lý nội trú hiển thị danh sách buồng bệnh, sơ đồ trực quan các giường (giường xanh: trống, giường đỏ: đang có bệnh nhân).
- **Thao tác:** Nút "Xếp giường" và "Chuyển giường" có dialog xác nhận hiển thị rõ tên buồng, tầng và số giường, ngăn ngừa thao tác nhầm lẫn.

---

## 5. Kết luận & Đề xuất
- **Đánh giá chung:** Role `INPATIENT_STAFF` hoàn thành xuất sắc các nghiệp vụ điều phối buồng bệnh, cơ chế khóa hàng chống xung đột giường chạy chính xác 100%.
- **Khuyến nghị nâng cấp:** Bổ sung giao diện bản đồ phòng bệnh (Interactive Ward Map) dạng lưới hình học để điều dưỡng trưởng nhìn thấy toàn cảnh tải buồng bệnh theo tầng.

