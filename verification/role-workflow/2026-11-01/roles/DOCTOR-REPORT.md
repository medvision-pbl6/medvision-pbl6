# BÁO CÁO KIỂM THỬ VAI TRÒ: DOCTOR (BÁC SĨ LÂM SÀNG)
**Role Code:** `DOCTOR`  
**Test Account:** `doctor@example.com` (Demo Doctor 1)  
**Workspace Routes:** `/doctor/queue`, `/doctor/encounters/:id`, `/doctor/dashboard`, `/doctor/worklist`  
**Audit Date:** 2026-11-01  
**Verdict:** **PASS (ĐẠT)**

---

## 1. Tổng quan vai trò & Quyền hạn thực tế
Role `DOCTOR` là trái tim chuyên môn của hệ thống MedVision AI Platform, phụ trách khám bệnh, khai thác bệnh sử lâm sàng, chỉ định xét nghiệm/chẩn đoán hình ảnh, tham vấn hệ thống AI Decision Support (CDS), đánh giá phim X-quang (Doctor Review), đưa ra chẩn đoán xác định và phác đồ điều trị kê đơn thuốc.
- **Quyền hạn được cấp trong Backend (`seed.py`):**
  - `patients.read`, `encounters.read`: Xem hồ sơ lâm sàng của bệnh nhân trong phạm vi lượt khám.
  - `consultations.write`: Khởi tạo và ghi nhận kết quả khám lâm sàng, sinh hiệu, triệu chứng.
  - `orders.read`, `orders.write`: Tạo phiếu chỉ định cận lâm sàng (`DiagnosticOrder`).
  - `results.read`: Xem kết quả xét nghiệm và hình ảnh chẩn đoán từ khoa Cận lâm sàng.
  - `reviews.write`: Đánh giá phát hiện AI (`DoctorReview`), ghi nhận phát hiện lâm sàng bổ sung.
  - `reports.write`, `reports.sign`, `reports.release`: Soạn thảo, ký số và phát hành báo cáo y khoa chính thức.
  - `queues.read`, `queues.write`: Gọi số khám tại phòng được phân công.
- **Ranh giới an toàn:** Không được phép sửa trực tiếp kết quả gốc của mô hình AI (`AIResult` là bất biến), không có quyền thay đổi danh mục bảng giá hay tài khoản hệ thống của Admin.

---

## 2. Kết quả kiểm thử chức năng (Functional Tests)

| Mã Test | Nội dung kiểm thử | Kết quả thực tế | Trạng thái |
|---|---|---|---|
| **DOC-01** | Gọi bệnh nhân vào khám (`/doctor/queue` $\rightarrow$ `call-next`). | Gọi số chính xác, cập nhật trạng thái vé sang `IN_PROGRESS`, bệnh nhân nhận thông báo. | **PASS** |
| **DOC-02** | Xem ngữ cảnh lâm sàng bệnh nhân (`Patient Clinical Context`). | Hiển thị tiền sử bệnh học, các lượt khám trước với format chẩn đoán an toàn (`formatDiagnosis`), không crash React 19. | **PASS** |
| **DOC-03** | Khám lâm sàng & Ghi nhận sinh hiệu (`save_consultation`). | Lưu mạch, nhiệt độ, huyết áp, triệu chứng khởi phát; chuyển encounter sang `IN_CONSULTATION`. | **PASS** |
| **DOC-04** | Tạo chỉ định cận lâm sàng (`Diagnostic Ordering`). | Chọn dịch vụ Xét nghiệm (`CBC`, `GLU`) và X-quang (`CXR`), điều phối đúng phòng kỹ thuật cao (`XN01`, `CĐHA01`). | **PASS** |
| **DOC-05** | Tái khám & Đối chiếu kết quả (`Reconsultation`). | Nhận kết quả từ khoa Xét nghiệm/X-quang, mở xem ảnh và các chỉ số cờ cảnh báo (`HIGH`/`NORMAL`). | **PASS** |
| **DOC-06** | Kết luận chẩn đoán bệnh (`Diagnosis`). | Nhập mã ICD-10 (ví dụ `J18` - Viêm phổi), tên bệnh, đánh dấu chẩn đoán chính thức (`is_final=True`). | **PASS** |
| **DOC-07** | Kê đơn đa thuốc & Phác đồ điều trị (`Treatment / Prescription`). | Kê nhiều dòng thuốc (Amoxicillin, Paracetamol), liều dùng, số lượng, hướng dẫn uống; sinh hóa đơn viện phí. | **PASS** |
| **DOC-08** | Chỉ định nhập viện nội trú (`Admission Request`). | Đưa ra yêu cầu nhập viện, chọn khoa nội trú cần chuyển đến, chuyển trạng thái `ADMISSION_REQUESTED`. | **PASS** |
| **DOC-09** | Tham vấn AI Decision Support & Hermes. | Hiển thị kết quả sàng lọc 14 chỉ dấu lồng ngực từ DenseNet121 và bản đồ nhiệt Grad-CAM, kèm cảnh báo trách nhiệm y khoa. | **PASS** |
| **DOC-10** | Đánh giá phát hiện AI (Doctor Review). | Thực hiện các thao tác `ACCEPT`, `EDIT`, `REJECT`, `ADD` trên từng phát hiện; bảo toàn nguyên vẹn bản ghi AI gốc. | **PASS** |
| **DOC-11** | Ký duyệt và phát hành báo cáo y khoa. | Tạo bản nháp, ký số (`SIGNED`), phát hành (`RELEASED`) để bệnh nhân có thể xem trên cổng di động. | **PASS** |

---

## 3. Kiểm thử an ninh & Bất biến dữ liệu (Data Immutability)

Bằng chứng kiểm thử tự động tại `verification/role-workflow/2026-11-01/evidence/audit-execution-summary.json`:
```json
"doctorToCatalog": {
  "allowed": false,
  "status": 403,
  "code": "FORBIDDEN"
}
```
1. **Thử thêm hoặc sửa danh mục phòng ban của Admin:** Bị từ chối HTTP 403 `FORBIDDEN`.
2. **Tính bất biến của kết quả AI (`AIResult Immutability`):** Bác sĩ chỉ tạo bản ghi `DoctorReview` riêng biệt, không có bất kỳ endpoint nào cho phép can thiệp ghi đè `AIResult` hay trọng số mô hình trong cơ sở dữ liệu.
3. **Bảo vệ báo cáo sau khi ký (`Signed Report Protection`):** Khi báo cáo đã đạt trạng thái `SIGNED`, hệ thống cấm sửa đổi nội dung trực tiếp (phải tạo phiên bản sửa đổi - amendment có ghi log).

---

## 4. Đánh giá Giao diện & Trải nghiệm (UI/UX)
- **Hình ảnh bằng chứng:**
  - `evidence/doctor-dashboard.png`
  - `evidence/doctor-queue.png`
  - `evidence/doctor-worklist.png`
- **Cải tiến luồng màn hình khám bệnh:**
  - `DoctorEncounterPage.tsx` tích hợp dải ruy-băng điều hướng dính trên đầu trang (`sticky quick-navigation tabs ribbon`) với 5 chặng: *Thông tin tiếp nhận $\rightarrow$ Khám lâm sàng $\rightarrow$ Chỉ định cận lâm sàng $\rightarrow$ Chẩn đoán & Điều trị $\rightarrow$ Chuyển viện/Nhập viện*.
  - Mọi card nội dung đều được giữ nguyên vẹn trong DOM (`scrollMarginTop: 130px`), khắc phục triệt để lỗi unmount form khi chuyển tab làm mất nút lưu thông tin khám.
  - Sử dụng helper an toàn `formatDiagnosis()` tránh lỗi render Object trong React 19 khi xem tiền sử khám của bệnh nhân cũ.

---

## 5. Kết luận & Đề xuất
- **Đánh giá chung:** Role `DOCTOR` hoàn thiện 100% quy trình thăm khám, tích hợp trí tuệ nhân tạo đúng chuẩn mực y khoa (AI đóng vai trò trợ lý hỗ trợ quyết định, bác sĩ là người quyết định và chịu trách nhiệm cuối cùng).
- **Khuyến nghị nâng cấp:** Bổ sung tính năng tự động cảnh báo tương tác thuốc (Drug-to-Drug Interaction Checking) tức thì khi bác sĩ kê đơn 2 loại thuốc có tương tác bất lợi.

