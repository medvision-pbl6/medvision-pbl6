# Giai đoạn 6: ADR-0011 — Handoff Chỉ định Cận lâm sàng của Hermes vào Luồng Bệnh viện

> **Giai đoạn:** Phase 06 — Hermes Clinical Workup Hospital Workflow Handoff (`ADR-0011`)  
> **Tài liệu gốc:** `docs/adr/ADR-0011-HERMES-CLINICAL-WORKUP-HANDOFF.md`, `docs/HERMES-CLINICAL-WORKUP-HANDOFF.md`  

---

## 1. Mục tiêu & Quyết định Kiến trúc ADR-0011

Bên cạnh luồng trình diễn trực tiếp E2 trên trang Bác sĩ (`ADR-0010`), dự án đã xây dựng sẵn kiến trúc kết nối chuẩn hóa giữa **đề xuất cận lâm sàng của Hermes** và **phân hệ Quản lý Bệnh viện (`app.modules.hospital`)** qua Migration `0014_hermes_clinical_workup` và `ADR-0011`:

```mermaid
flowchart LR
    H["HermesResponse.workup_tests\n(Tối đa 5 mã: CBC, CRP,\nSPUTUM_CULTURE, ABG, CHEST_CT)"]
    P["HermesClinicalWorkup\n(Trạng thái: PROPOSED)"]
    D["Bác sĩ Phê duyệt\nPOST /studies/{id}/hermes-workup/approve"]
    C["Kiểm tra ServiceCatalog\n& Khoa/Phòng đích"]
    O["Tạo DiagnosticOrder,\nDiagnosticOrderItem & QueueTicket"]
    L["Hàng đợi LAB_STAFF\n(CBC, CRP, SPUTUM_CULTURE, ABG)"]
    I["Hàng đợi IMAGING_STAFF\n(CHEST_CT)"]
    V["Xác nhận đủ kết quả:\nRESULTS_VERIFIED_APP\n(Intent: BLOCKED_PROVIDER)"]

    H --> P --> D --> C --> O
    O --> L --> V
    O --> I --> V
```

---

## 2. Quy trình Nghiệp vụ 4 Bước Đã Nối

1. **Đề xuất có cấu trúc (`HermesResponse.workup_tests`):**
   - Hợp đồng Hermes chấp nhận tối đa 5 mã dịch vụ duy nhất:
     - Nhóm Xét nghiệm (`LAB`): `CBC`, `CRP`, `SPUTUM_CULTURE`, `ABG`
     - Nhóm Chẩn đoán hình ảnh (`IMAGING`): `CHEST_CT`
   - Dữ liệu `mock` không được phép tạo đề xuất lâm sàng.
2. **Bác sĩ Xem & Phê duyệt Chỉ định:**
   - Bác sĩ truy cập `GET /api/v1/studies/{study_id}/hermes-workup`, chọn các mã xét nghiệm cần thiết từ đề xuất đã lưu và gọi:
     `POST /api/v1/studies/{study_id}/hermes-workup/approve` với `{ "assessment_id": "<UUID>", "service_codes": ["CBC", "CHEST_CT"] }`.
   - Backend kiểm tra chặt chẽ: `HermesAssessment` phải là bản mới nhất, không phải `mock`, ca khám gắn với `Encounter` đang hoạt động, và từng mã dịch vụ phải tồn tại trong `ServiceCatalog` với đúng phân loại (`LAB` hoặc `IMAGING`) cùng phòng/khoa đích hợp lệ.
3. **Phân luồng Hàng đợi Tự động (`LAB_STAFF` & `IMAGING_STAFF`):**
   - Một giao dịch cơ sở dữ liệu duy nhất tạo `DiagnosticOrder`, từng `DiagnosticOrderItem` và `QueueTicket` theo đúng quy tắc của bệnh viện.
   - Nhân viên xét nghiệm (`LAB_STAFF`) chỉ nhìn thấy và xử lý các mục `LAB`; kỹ thuật viên chẩn đoán hình ảnh (`IMAGING_STAFF`) chỉ nhìn thấy và xử lý các mục `IMAGING`.
4. **Xác nhận Kết quả Đa khoa (`RESULTS_VERIFIED_APP`):**
   - Khi **tất cả** các mục chỉ định đã được nhân viên chuyên trách nhập kết quả (`DiagnosticResult`) và xác nhận (`verified_by` / `verified_at`), bản ghi `HermesClinicalWorkup` tự động chuyển sang trạng thái `RESULTS_VERIFIED_APP` và ghi nhận ý định tái đánh giá `BLOCKED_PROVIDER` (chờ mở cổng nhà cung cấp lâm sàng).

---

## 3. Kiểm thử Tích hợp Ngoại tuyến

```sh
docker compose exec -T backend pytest tests/test_hermes_clinical_workup_handoff.py tests/test_hospital_workflow.py -q
```

Bộ kiểm thử tự động tạo Encounter, danh mục dịch vụ và đề xuất trong cơ sở dữ liệu kiểm thử độc lập, xác minh toàn bộ luồng từ lúc bác sĩ phê duyệt, phân tách 2 hàng đợi `LAB` / `IMAGING`, chặn sai quyền truy cập (RBAC), đến khi hoàn tất kết quả và chuyển sang `RESULTS_VERIFIED_APP`.
