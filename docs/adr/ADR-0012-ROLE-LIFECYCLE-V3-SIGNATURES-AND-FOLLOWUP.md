# ADR-0012 — Vòng đời Role V3: Chữ ký Họ tên, Quyền chạy AI riêng cho Bác sĩ & Đối chiếu Tái khám Song song

**Status:** Accepted and implemented (2026-11-26).

## Context
Trong vòng đời khám chữa bệnh chuẩn của bệnh viện số MedVision:
1. Nhân viên phòng Chụp X-quang (`IMAGING_STAFF`) chỉ có trách nhiệm nhận phiếu chỉ định, chụp, tải ảnh DICOM `.dcm` và ký gửi kết quả kỹ thuật về phòng khám; việc kích hoạt mô hình **AI Vision E2 (DenseNet121 + 14 Grad-CAM)** và **Hermes Agent** thuộc thẩm quyền chuyên môn của **Bác sĩ (`DOCTOR`)**.
2. Mọi điểm bàn giao (tiếp đón, bác sĩ nhận ca, bác sĩ chỉ định, nhận ca chụp/xét nghiệm, ký trả kết quả, ký báo cáo, thu ngân, cấp thuốc, tiếp nhận nội trú) cần lưu trữ bất biến **Họ tên người thực hiện/ký xác nhận** kèm dấu thời gian thay vì chỉ lưu `UUID`.
3. Khi bệnh nhân tái khám nhiều lần, Bác sĩ cần xem và đối chiếu song song 2 bản (lần khám trước tùy chọn $N-1, N-2\dots$ và lần khám hiện tại $N$) bao gồm lâm sàng, xét nghiệm, X-quang/AI/Hermes, chẩn đoán và đơn thuốc cũ.

## Decision
1. **Phân quyền chạy AI (`jobs.write`):** Thu hồi `jobs.write` khỏi `IMAGING_STAFF` trong `backend/app/modules/auth/seed.py`; chỉ vai trò `DOCTOR` có quyền kích hoạt phân tích AI Vision E2 và suy luận Hermes.
2. **Migration `0018_role_lifecycle_v3_sigs`:** Bổ sung các cột bản chụp họ tên chữ ký (`registered_by_name`, `attending_doctor_name`, `claimed_at`, `ordered_by_name`, `received_by`, `received_by_name`, `received_at`, `verified_by_name`, `entered_by_name`, `performed_by`, `performed_by_name`, `performed_at`, `cashier_name`, `pharmacist_name`, `requested_by_name`, `admitted_by`, `admitted_by_name`, `admitted_at`) và thông tin lưu trú nội trú (`guardian_name`, `guardian_phone`, `care_level`, `expected_days`, `admission_notes`).
3. **Kế thừa lâm sàng & Đối chiếu Tái khám:** Khi `IMAGING_STAFF` khởi tạo `Study` từ chỉ định `DiagnosticOrderItem`, backend tự động kế thừa lý do khám, triệu chứng, khám thực thể và sinh hiệu từ `Encounter`. API `GET /api/v1/encounters/{id}` trả về lịch sử chi tiết các lần khám trước (bao gồm kết quả xét nghiệm, X-quang/AI dương tính, Hermes và báo cáo cũ) để hiển thị giao diện đối chiếu 2 cột song song trong `DoctorPatientContext.tsx`.

## Consequences
- Không ghi đè migration cũ, giữ nguyên tách biệt bất biến giữa `AIResult`, `HermesAssessment`/`Workup`, `DoctorReview` và `ReportVersion`.
- Các kiểm thử tích hợp hiện có vẫn tương thích hoàn toàn vì mọi cột chữ ký mới đều có giá trị mặc định an toàn.
