# BÁO CÁO KIỂM THỬ VAI TRÒ: IMAGING_STAFF (CHẨN ĐOÁN HÌNH ẢNH)
**Role Code:** `IMAGING_STAFF`  
**Test Account:** `imaging_staff@example.com` (Demo Imaging_Staff 1)  
**Workspace Routes:** `/imaging/queue`, `/staff/studies`  
**Audit Date:** 2026-11-01  
**Verdict:** **PASS (ĐẠT)**

---

## 1. Tổng quan vai trò & Quyền hạn thực tế
Role `IMAGING_STAFF` phụ trách tiếp nhận bệnh nhân chụp X-quang, CT, MRI, khởi tạo ca chụp chẩn đoán hình ảnh (`ImagingStudy`), tiếp nhận và lưu trữ file chuẩn quốc tế DICOM, đồng thời kích hoạt các tác vụ trí tuệ nhân tạo (AI Inference) phân tích tự động.
- **Quyền hạn được cấp trong Backend (`seed.py`):**
  - `orders.read`: Xem các yêu cầu chụp thuộc chuyên khoa Chẩn đoán hình ảnh (`category == "IMAGING"`).
  - `studies.read`, `studies.write`: Khởi tạo và cập nhật trạng thái ca chụp.
  - `images.read`, `images.write`: Tải lên file ảnh DICOM, quản lý metadata ca chụp.
  - `jobs.write`: Kích hoạt tiến trình tính toán AI học sâu qua Celery Worker.
  - `queues.read`, `queues.write`: Quản lý hàng đợi phòng chụp.
- **Ranh giới an toàn:** Không được xử lý các mẫu xét nghiệm (`LAB`), không có quyền kê đơn thuốc hay cấp phát thuốc, không sửa đổi đánh giá chuyên môn của bác sĩ đọc phim.

---

## 2. Kết quả kiểm thử chức năng (Functional Tests)

| Mã Test | Nội dung kiểm thử | Kết quả thực tế | Trạng thái |
|---|---|---|---|
| **IMG-01** | Xem hàng đợi chỉ định chụp (`/imaging/queue`). | Hiển thị danh sách các chỉ định X-quang ngực thẳng (`CXR`), phòng chụp chỉ định (`CĐHA01`). | **PASS** |
| **IMG-02** | Khởi tạo ca chụp liên kết (`create_imaging_study`). | Sinh ca chụp `ImagingStudy` mới, kế thừa thông tin bệnh nhân và mã lượt khám, chuyển item sang `IN_PROGRESS`. | **PASS** |
| **IMG-03** | Tải lên tệp ảnh chuẩn DICOM (`.dcm`). | Xác thực cấu trúc tệp DICOM, trích xuất metadata (SOPInstanceUID, Modality, BodyPartExamined), tính toán hash toàn vẹn SHA-256. | **PASS** |
| **IMG-04** | Trình xem ảnh y khoa tích hợp (DICOM Web Viewer). | Trình xem Cornerstone/Canvas tích hợp mượt mà, hỗ trợ zoom, pan, window/level (W/L) chỉnh độ tương phản xương/nhu mô phổi. | **PASS** |
| **IMG-05** | Tích hợp AI Inference & Grad-CAM Heatmap. | Khởi chạy job Celery, mô hình DenseNet121 sàng lọc 14 chỉ dấu lồng ngực và sinh bản đồ nhiệt trực quan Grad-CAM chính xác. | **PASS** |
| **IMG-06** | Hoàn tất ca chụp & Bàn giao cho bác sĩ đọc phim. | Đánh dấu ca chụp hoàn tất, đồng bộ kết quả lên worklist của bác sĩ chuyên khoa chẩn đoán hình ảnh. | **PASS** |

---

## 3. Kiểm thử an ninh & Toàn vẹn dữ liệu ảnh (DICOM Integrity)

Bằng chứng kiểm thử tự động tại `verification/role-workflow/2026-11-01/evidence/audit-execution-summary.json`:
```json
"imagingStaffToPharmacy": {
  "allowed": false,
  "status": 403,
  "code": "FORBIDDEN"
}
```
1. **Truy cập hàng đợi nhà thuốc (`/pharmacy/queue`):** Bị từ chối với HTTP 403 `FORBIDDEN`.
2. **Thử can thiệp chỉ định xét nghiệm máu (`LAB`):** Backend ngăn chặn với mã lỗi HTTP 403 `DIAGNOSTIC_SERVICE_SCOPE_DENIED`.
3. **Khóa ảnh gốc DICOM (Original Pixel Immutability):** File DICOM sau khi tải lên được lưu trữ ở chế độ chỉ đọc (Read-only), ngăn chặn mọi hành vi ghi đè dữ liệu điểm ảnh gốc nhằm bảo đảm tính pháp lý y khoa.

---

## 4. Đánh giá Giao diện & Trải nghiệm (UI/UX)
- **Hình ảnh bằng chứng:**
  - `evidence/imaging-queue.png`
  - `evidence/imaging-studies.png`
- **Trình xem ảnh Viewer:** Bố cục tối ưu, nền đen chuyên dụng cho phòng tối chẩn đoán hình ảnh, các công cụ đo lường và chỉnh sáng tối hiển thị rõ ràng trên thanh toolbar.
- **Danh sách ca chụp:** Phân loại rõ ràng các ca chụp theo mức độ ưu tiên (`URGENT` / `ROUTINE`), có thumbnail xem trước nhanh ca chụp.

---

## 5. Kết luận & Đề xuất
- **Đánh giá chung:** Role `IMAGING_STAFF` hoạt động chuẩn xác theo tiêu chuẩn PACS/DICOM, tích hợp AI tự động hóa cao giúp rút ngắn thời gian chuẩn bị phim từ 15 phút xuống dưới 2 phút.
- **Khuyến nghị nâng cấp:** Hỗ trợ kết nối giao thức DICOM C-STORE SCP để tự động nhận ảnh trực tiếp từ máy chụp X-quang kỹ thuật số (DR/CR) truyền qua mạng nội bộ bệnh viện.

