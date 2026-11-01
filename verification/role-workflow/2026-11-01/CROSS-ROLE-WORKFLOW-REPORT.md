# BÁO CÁO KIỂM THỬ LIÊN VAI TRÒ XUYÊN SUỐT (CROSS-ROLE WORKFLOW REPORT)
**Document ID:** CRW-2026-11-01  
**Test Framework:** Headless Chromium Browser E2E Automation via CDP (`scripts/verify-hospital-workflow-v2-full.mjs`)  
**Scope:** Toàn bộ 5 kịch bản luồng phối hợp đa vai trò lớn nhất của bệnh viện.

---

## 1. Kịch bản E2E-01: Quy trình Khám Ngoại Trú Toàn Diện (Complete Outpatient Workflow)

Đây là chu trình kiểm thử cốt lõi mô phỏng một bệnh nhân thực tế từ lúc đến sảnh tiếp đón cho đến khi nhận thuốc và ra về.

```mermaid
sequenceDiagram
  autonumber
  actor Rec as Tiếp đón (Receptionist)
  actor Pat as Bệnh nhân (Patient)
  actor Doc as Bác sĩ (Doctor)
  actor Lab as Xét nghiệm (Lab Staff)
  actor Cash as Thu ngân (Cashier)
  actor Pharm as Dược sĩ (Pharmacist)

  Rec->>Rec: Đăng ký bệnh nhân (Họ tên, CCCD che, ngày sinh)
  Rec->>Rec: Tạo lượt khám (Encounter) & Phân luồng Intake
  Pat->>Pat: Quét mã QR xem số thứ tự tại sảnh chờ
  Doc->>Doc: Gọi số, xem bệnh sử & Khám lâm sàng
  Doc->>Lab: Chỉ định Xét nghiệm (CBC, GLU)
  Lab->>Lab: Tiếp nhận mẫu, đo kết quả & Tải tệp PDF
  Lab-->>Doc: Toàn bộ chỉ định VERIFIED -> RESULTS_READY
  Doc->>Doc: Tái khám, Chẩn đoán (ICD-10 J18) & Kê đơn thuốc
  Cash->>Cash: Gọi số quầy thu ngân & Quyết toán 100% viện phí
  Pharm->>Pharm: Chuẩn bị thuốc & Xác nhận cấp từng khoản
  Pharm->>Pat: Bàn giao thuốc -> Encounter COMPLETED
  Pat->>Pat: Mở cổng di động xem đơn thuốc & báo cáo
```

### Bằng chứng thực thi chi tiết từng bước:
1. **Thiết lập danh mục (`CATALOG_SETUP`):** Khởi tạo khoa lâm sàng (`CLINICAL`), khoa xét nghiệm (`DIAGNOSTIC`), phòng khám (`PK`), phòng xét nghiệm (`XN`), dịch vụ xét nghiệm máu giá 125,000 VND $\rightarrow$ **PASS**.
2. **Tiếp nhận ngoại trú (`OUTPATIENT_REGISTRATION`):** Tiếp đón đăng ký bệnh nhân `Bệnh Nhân E2E`, CCCD `CC*`, số BHYT `BH*`, tạo encounter ưu tiên `ROUTINE`, phân luồng vào phòng khám, sinh số vé `PK-21757719-001` $\rightarrow$ **PASS**.
3. **Khám lâm sàng & Chỉ định cận lâm sàng (`CONSULTATION_CDS_ORDER`):** Bác sĩ gọi số vé, bắt đầu khám, lưu triệu chứng ("Ho và sốt 2 ngày, có ran phổi"), chạy CDS hỗ trợ quyết định, chỉ định xét nghiệm `URGENT` sang phòng `XN` $\rightarrow$ **PASS**.
4. **Thực hiện xét nghiệm & Đính kèm tài liệu (`LAB_RESULT_ATTACHMENT`):** Kỹ thuật viên xét nghiệm tiếp nhận chỉ định, đính kèm file kết quả PDF giả lập, nhập trị số `12.5 G/L` (Flag: `HIGH`), xác nhận kết quả $\rightarrow$ **PASS**.
5. **Tái khám, Chẩn đoán & Kê đơn đa thuốc (`RECONSULT_DIAGNOSIS_TREATMENT`):** Bác sĩ nhận kết quả tái khám, kết luận chẩn đoán mã `J18` ("Viêm phổi"), kê đơn 2 loại thuốc (Amoxicillin 21 viên + Paracetamol 6 viên), chuyển trạng thái sang `WAITING_PAYMENT` $\rightarrow$ **PASS**.
6. **Thu ngân quyết toán viện phí (`CASHIER_CALL_START_PAY`):** Thu ngân gọi số, kiểm tra hóa đơn bảng kê chi tiết viện phí, xác nhận thanh toán đủ 100% bằng chuyển khoản $\rightarrow$ **PASS**.
7. **Dược sĩ cấp phát đa thuốc (`MULTI_MED_PHARMACY`):** Dược sĩ nhận đơn đã thanh toán, bắt đầu chuẩn bị (`PREPARING`), xác nhận từng món thuốc (`items/{id}/dispense`), hoàn tất giao thuốc $\rightarrow$ **PASS**.
8. **Hoàn tất chu trình:** Lượt khám đạt trạng thái kết thúc `COMPLETED`. Bệnh nhân đăng nhập cổng di động tra cứu đầy đủ đơn thuốc điện tử.

---

## 2. Kịch bản E2E-02: Nhánh Điều Trị Nội Trú (Inpatient Care Pathway)

Mô phỏng trường hợp bệnh nhân đến khám cấp cứu, bác sĩ quyết định cho nhập viện điều trị nội trú, điều phối giường bệnh và xuất viện.

### Bằng chứng thực thi chi tiết từng bước:
1. **Tiếp nhận cấp cứu:** Bệnh nhân đến khám với mức độ ưu tiên khẩn cấp `EMERGENCY`.
2. **Bác sĩ chỉ định nhập viện (`request_admission`):** Bác sĩ khám và kết luận ca bệnh cần theo dõi chuyên sâu tại Khoa Nội trú (`INPATIENT`), nộp phiếu yêu cầu nhập viện $\rightarrow$ Encounter chuyển trạng thái `ADMISSION_REQUESTED`.
3. **Tiếp nhận & Xếp giường (`assign_bed`):** Nhân viên nội trú tiếp nhận hồ sơ, tra cứu buồng bệnh `NT-A`, xếp bệnh nhân vào giường trống `A1` (`is_occupied=True`) $\rightarrow$ Trạng thái chuyển `ADMITTED`.
4. **Điều chuyển giường điều trị (`transfer_bed`):** Do yêu cầu chăm sóc đặc biệt, nhân viên nội trú chuyển bệnh nhân từ giường `A1` sang giường `A2` $\rightarrow$ Giường `A1` tự động giải phóng (`is_occupied=False`), giường `A2` được đánh dấu chiếm dụng.
5. **Xuất viện & Giải phóng buồng bệnh (`discharge`):** Sau khi hoàn tất điều trị, nhân viên nội trú thực hiện thủ tục xuất viện $\rightarrow$ Giường `A2` được trả về trạng thái trống khả dụng, encounter kết thúc.
6. **Kết quả:** Quy trình nội trú đạt kết quả **PASS** tuyệt đối (`ADMISSION_TRANSFER_DISCHARGE PASS`).

---

## 3. Kịch bản E2E-03: Chẩn Đoán Hình Ảnh AI & Ký Duyệt Báo Cáo Y Khoa

Mô phỏng ca chụp X-quang kỹ thuật số có sự hỗ trợ của mô hình trí tuệ nhân tạo DenseNet121, bản đồ chú ý thị giác Grad-CAM và quy trình đánh giá phim của bác sĩ (Doctor Review & Report Sign-off).

### Nguyên tắc bất biến được kiểm toán (Immutability Principles):
- `AIResult` là tài sản thuật toán độc lập, hoàn toàn bất biến (Immutable), lưu trữ chính xác 14 chỉ dấu lồng ngực kèm trọng số độ tin cậy.
- `DoctorReview` là hồ sơ pháp lý chuyên môn riêng biệt, lưu trữ quyết định của bác sĩ đối với từng phát hiện của AI: `ACCEPT` (Đồng ý), `EDIT` (Chỉnh sửa), `REJECT` (Bác bỏ), `ADD` (Bổ sung tổn thương bỏ sót).
- Báo cáo y khoa (`FinalReport`) chỉ được phát hành ra cổng bệnh nhân (`RELEASED`) sau khi bác sĩ chịu trách nhiệm chuyên môn đã thực hiện ký số xác thực (`reports.sign`).
- Bệnh nhân không bao giờ nhìn thấy các dữ liệu nháp (`DRAFT`), nhật ký Celery nội bộ hoặc các thông số mô hình chưa được kiểm định lâm sàng.
- **Kết quả:** Quy trình AI & Ký duyệt báo cáo đạt kết quả **PASS** (`test_dicom_original_pixels_permissions_and_lock`, `test_heatmap_provenance_hermes_and_access`, `test_release_cannot_skip_doctor_signoff`).

---

## 4. Kịch bản E2E-04: Phân Lập Dữ Liệu Bệnh Nhân (Patient Data Isolation)

Thực hiện kiểm thử chéo giữa hai tài khoản bệnh nhân độc lập `patient1@example.com` và `patient2@example.com`:
- Bệnh nhân 1 tra cứu hồ sơ và lượt khám của mình $\rightarrow$ Trả về đúng thông tin cá nhân.
- Bệnh nhân 1 cố tình gửi request đọc lượt khám của Bệnh nhân 2 qua API ID trực tiếp $\rightarrow$ Backend trả về HTTP 404 (Không tìm thấy) để chống suy diễn ID.
- Bệnh nhân không thể truy cập các báo cáo đang ở trạng thái `DRAFT` của bác sĩ $\rightarrow$ Bị từ chối.
- Bệnh nhân không thể đọc nhật ký kiểm toán toàn viện hay danh sách bệnh nhân của quầy tiếp đón $\rightarrow$ Bị chặn với HTTP 403.
- **Kết quả:** Cơ chế phân lập dữ liệu bệnh nhân đạt kết quả **PASS** (`test_priority_patient_ownership_and_admission_branch`, `test_staff_patient_study_clinical_and_patient_isolation`).

---

## 5. Kịch bản E2E-05: Kiểm Soát Phân Quyền Sai Vai Trò & Sai Phòng (Negative Matrix)

Kiểm thử các hành vi cố tình vi phạm ranh giới quyền hạn:
1. `LAB_STAFF` cố xử lý chỉ định chụp X-quang `IMAGING` $\rightarrow$ Backend ném `403 DIAGNOSTIC_SERVICE_SCOPE_DENIED`.
2. `IMAGING_STAFF` cố nhập kết quả xét nghiệm máu `LAB` $\rightarrow$ Backend ném `403 DIAGNOSTIC_SERVICE_SCOPE_DENIED`.
3. `CASHIER` cố tình tạo lượt khám bệnh nhân $\rightarrow$ Backend ném `403 FORBIDDEN`.
4. `DOCTOR` cố tình sửa bảng giá dịch vụ bệnh viện $\rightarrow$ Backend ném `403 FORBIDDEN`.
5. Thu ngân cố tình thu tiền thiếu so với tổng hóa đơn $\rightarrow$ Backend ném `400 EXACT_AMOUNT_REQUIRED`.
6. Dược sĩ cố tình hoàn tất đơn khi chưa cấp đủ thuốc $\rightarrow$ Backend ném `400 ALL_ITEMS_MUST_BE_DISPENSED`.
- **Kết quả:** Kiểm thử phòng thủ đạt kết quả **PASS** tuyệt đối (`FAILURE_RBAC PASS`).

