# Hermes → chỉ định cận lâm sàng: trạng thái kỹ thuật

Đây là **handoff có gate**, chưa phải triển khai lâm sàng. [ADR-0011](adr/ADR-0011-HERMES-CLINICAL-WORKUP-HANDOFF.md) ghi quyết định. Bản demo E2 Plus riêng ở [HERMES-E2-SYNTHETIC-WEB-DEMO.md](HERMES-E2-SYNTHETIC-WEB-DEMO.md) không tự tạo `DiagnosticOrder`.

## Luồng đã nối

1. Contract Hermes có `workup_tests` tối đa 5 mã duy nhất: `CBC`, `CRP`, `SPUTUM_CULTURE`, `ABG` → `LAB`; `CHEST_CT` → `IMAGING`. Mock không được đề xuất. Worker chỉ lưu proposal cho AIResult thật gắn với Encounter; **worker hiện vẫn chặn AIResult thật trước khi gọi Hermes**.
   Gate `HERMES_CLINICAL_WORKUP_ORDERS_ENABLED=false` mặc định còn chặn route tạo order; không bật chỉ để trình diễn khi chưa có policy và nguồn proposal được duyệt.
2. Bác sĩ xem `GET /api/v1/studies/{study_id}/hermes-workup`, chọn các mã từ proposal đã lưu và gọi `POST /api/v1/studies/{study_id}/hermes-workup/approve` với `{ "assessment_id": "<UUID>", "service_codes": ["CBC", "CHEST_CT"] }`. Backend yêu cầu assessment mới nhất, nguồn không mock, Encounter đang khám, và mỗi mã có dịch vụ **đang hoạt động**, đúng category, phòng/khoa đích hợp lệ. Nếu thiếu CRP/cấy đờm/ABG/CT trong `ServiceCatalog`, API trả `HERMES_WORKUP_SERVICE_UNCONFIGURED`; hệ thống không tự tạo dịch vụ hay giá.
3. Một giao dịch tạo `DiagnosticOrder`, từng `DiagnosticOrderItem` và `QueueTicket` bằng cùng quy tắc của nút chỉ định thủ công. `LAB_STAFF` chỉ thấy mục LAB, `IMAGING_STAFF` chỉ thấy mục IMAGING. Khoa nhập kết quả bằng API hiện có; vai trò và phòng được kiểm trước khi ghi.
4. Khi **tất cả** mục đã chọn có `DiagnosticResult` và `verified_by/verified_at`, workup chuyển `RESULTS_VERIFIED_APP`, ghi intent `BLOCKED_PROVIDER`. Đây là xác nhận bằng tài khoản nhân viên trong ứng dụng, **không phải chữ ký số PKI**. Chưa gửi giá trị, báo cáo, ảnh hoặc PHI sang Hermes.

## Gate còn đóng

`POST /studies/{id}/hermes-runs` và worker tiếp tục từ chối AIResult thật với `HERMES_CLINICAL_PROVIDER_NOT_APPROVED`. Vì vậy hiện **không có Hermes Lượt 2 tự động** và không có báo cáo chẩn đoán xác định do Agent tạo. Để mở sau này phải có provider/data approval, chính sách PHI, Case V2 EvidenceSet bất biến, mapping kết quả xét nghiệm/CT sang context đã kiểm, chính sách lâm sàng và bác sĩ duyệt báo cáo. SIWC Plus cá nhân dùng cho synthetic demo không tự cấp các quyền đó.

Kiểm tra offline không dùng LLM/OAuth:

```sh
docker compose exec -T backend pytest tests/test_hermes_clinical_workup_handoff.py tests/test_hospital_workflow.py -q
docker compose exec -T frontend npm run typecheck
```

Test tích hợp tạo proposal/Encounter/dịch vụ **tổng hợp trong database dùng một lần**, kiểm doctor approval, hai hàng đợi, từ chối sai vai trò, đủ kết quả và intent bị chặn; database tự xóa sau test.
