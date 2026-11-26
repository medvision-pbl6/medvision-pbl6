# Báo cáo Thiết kế & Kế hoạch Chi tiết: Vòng lặp Chỉ định Cận lâm sàng & Tái đánh giá Đa bước (Multi-turn Diagnostic Workup Loop)

> **Dự án:** MedVision Hospital AI Platform  
> **Phân hệ:** Hermes Clinical Reasoning Agent & Doctor Review Workspace  
> **Phiên bản tài liệu:** v1.0  
> **Ngày lập:** 16/11/2026  

---

## 1. Đặt vấn đề & Bối cảnh Lâm sàng

Trong quy trình chẩn đoán y khoa thực tế, một phim chụp X-quang ngực thẳng (CXR) hiếm khi đủ để đưa ra chẩn đoán xác định cho mọi bệnh lý:
- Các tổn thương dạng **thâm nhiễm (Infiltration)** hoặc **mờ phế trường (Lung Opacity)** có hình ảnh hình thái học rất giống nhau giữa: *Viêm phổi do vi khuẩn*, *Viêm phổi do virus*, *Lao phổi*, và *Phù phổi cấp*.
- Khi xác suất mô hình nằm ở vùng tranh chấp mấp mé ngưỡng quyết định (*near-threshold uncertainty*), việc vội vàng kết luận bệnh sẽ dẫn đến nguy cơ sai sót y khoa nghiêm trọng (*overdiagnosis* hoặc *underdiagnosis*).

Theo nguyên tắc thực hành lâm sàng, khi dữ liệu hình ảnh học chưa đủ độ tin cậy để khẳng định bệnh lý, bác sĩ sẽ thực hiện **Diagnostic Workup** (Chỉ định xét nghiệm cận lâm sàng bổ sung như Công thức máu, CRP, Cấy đờm, Khí máu động mạch, hoặc chụp CT) để thu thập thêm bằng chứng trước khi chẩn đoán xác định.

> [!IMPORTANT]
> **Mục tiêu của chức năng mới:**  
> Nâng cấp Hermes từ một Agent đánh giá đơn lượt (Single-turn) thành một **Interactive Clinical Decision Support Agent (Đa lượt)**:
> 1. Nhận biết khi nào bằng chứng hình ảnh là **chưa đủ để kết luận dứt điểm**.
> 2. Đưa ra **khuyến nghị danh mục cận lâm sàng bổ sung** có định hướng rõ ràng.
> 3. Hỗ trợ **bác sĩ phê duyệt chỉ định** trực tiếp trên hệ thống.
> 4. Tiếp nhận kết quả xét nghiệm bổ sung để **tái đánh giá Vòng 2**, đưa ra kết luận chẩn đoán tổng hợp hoàn chỉnh.

---

## 2. Rà soát Hiện trạng Kiến trúc MedVision

Qua kiểm tra mã nguồn hiện tại của dự án, MedVision **đã có sẵn nền móng kiến trúc** cho tính năng này:

1. **State Machine (`backend/app/modules/studies/state_machine.py`):**
   ```python
   TRANSITIONS = {
       "AI_COMPLETED": {"HERMES_PROCESSING", "READY_FOR_REVIEW"},
       "HERMES_PROCESSING": {"NEED_MORE_DATA", "READY_FOR_REVIEW", "AI_COMPLETED"},
       "NEED_MORE_DATA": {"HERMES_PROCESSING"},
       "READY_FOR_REVIEW": {"DOCTOR_REVIEWING"},
   }
   ```
2. **Database Model (`backend/app/modules/hermes/models.py`):**
   ```python
   class MissingDataRequest(Base):
       __tablename__ = "missing_data_requests"
       assessment_id: Mapped[UUID] = mapped_column(...)
       field_name: Mapped[str] = mapped_column(String(100))
       reason: Mapped[str] = mapped_column(Text, default="")
       is_resolved: Mapped[bool] = mapped_column(Boolean, default=False)
   ```
3. **Cơ chế gọi Hermes thực tế:**
   - Đã tích hợp thành công tài khoản ChatGPT Plus qua cơ chế OAuth Token (`SIWC`), chạy an toàn qua loopback daemon bảo mật (`port 18762`), có mã hóa và lưu vết bằng chứng (*AttemptLedger*).

---

## 3. Kiến trúc Giải pháp Toàn diện (Solution Architecture)

```mermaid
sequenceDiagram
    autonumber
    actor BS as Bác sĩ phụ trách
    participant UI as MedVision Frontend
    participant API as FastAPI Backend
    participant DB as PostgreSQL
    participant AI as AI Vision (DenseNet121)
    participant Hermes as Hermes Agent (ChatGPT Plus)

    Note over BS,AI: VÒNG 1: Sàng lọc X-quang & Phát hiện Nghi ngờ
    BS->>UI: Mở ca chụp X-quang mới
    UI->>API: Lấy kết quả AI Vision
    API->>AI: Trích xuất 14 nhãn & Grad-CAM
    AI-->>API: Infiltration: 0.72 (Dương tính), Effusion: 0.48 (Sát ngưỡng 0.50)
    API->>Hermes: Khởi chạy Hermes Vòng 1 (E2 Findings)
    Hermes-->>API: Trạng thái: CHƯA ĐỦ BẰNG CHỨNG (REVIEW_REQUIRED)<br/>Đề xuất: CBC (Bạch cầu), CRP (Định lượng viêm), ABG, CT ngực
    API->>DB: Lưu HermesDemoWorkup & HermesDemoRequest
    API-->>UI: Hiển thị Báo cáo Lượt 1 & Thẻ Khuyến nghị Xét nghiệm cho Bác sĩ

    Note over BS,UI: GIAI ĐOẠN DUYỆT CHỈ ĐỊNH & THU THẬP KẾT QUẢ
    BS->>UI: Tích chọn phê duyệt: [x] Công thức máu (CBC), [x] CRP
    UI->>API: POST /studies/{id}/hermes-demo/workup/approve (Duyệt chỉ định)
    BS->>UI: Ghi nhận kết quả xét nghiệm (NORMAL / ABNORMAL / INCONCLUSIVE)
    UI->>API: POST /studies/{id}/hermes-demo/workup/results (Lưu kết quả Lab)

    Note over BS,Hermes: VÒNG 2: Tái Đánh giá Đa Bằng chứng (Re-assessment)
    BS->>UI: Bấm "Chạy Hermes Lượt 2 (Tái đánh giá đa bằng chứng)"
    UI->>API: POST /studies/{id}/hermes-demo/workup/reassess
    API->>Hermes: Gửi Prompt Vòng 2: (14 nhãn CXR + Digest Vòng 1 + Kết quả Lab đã duyệt)
    Hermes-->>API: Trạng thái: XÁC ĐỊNH (VERIFIED)<br/>Kết luận: Báo cáo Lượt 2 tổng hợp X-quang + Cận lâm sàng
    API->>DB: Lưu second_message & Chuyển trạng thái Workup sang 'REASSESSED'
    API-->>UI: Hiển thị Báo cáo Lượt 2 & Nút mở khóa Bác sĩ Đánh giá (Review)
```

---

## 4. Kế hoạch Triển khai theo 4 Giai đoạn (Roadmap)

| Giai đoạn | Nội dung công việc cụ thể | Kết quả đầu ra (Deliverables) |
| :--- | :--- | :--- |
| **Giai đoạn 1: Backend & Database Migration** | 1. Viết migration `0013_hermes_demo_workup` tạo bảng `hermes_demo_workups` và `hermes_demo_requests`.<br/>2. Xây dựng API endpoints cho Lượt 1, Duyệt chỉ định, Nhập kết quả và Lượt 2. | • Migration Alembic `0013`.<br/>• Bộ API RESTful `/hermes-demo/workup/*`.<br/>• Unit tests backend đạt 100%. |
| **Giai đoạn 2: Hermes Multi-turn Intelligence** | 1. Xây dựng Prompt Vòng 1 & Vòng 2 tiếng Việt (`hermes/app/e2_demo_input.py`).<br/>2. Tích hợp evidence fusion giữa 14 nhãn X-quang và kết quả cận lâm sàng kèm kiểm tra SHA-256 digest. | • Schema kiểm định nghiêm ngặt cho 2 lượt.<br/>• Đối chiếu `NO_FINDING_POLICY.md` qua `skill_view`. |
| **Giai đoạn 3: Frontend Doctor Workspace** | 1. Component `HermesE2Demo.tsx`: Quy trình 4 bước trực quan trên trang Bác sĩ.<br/>2. Kết nối liền mạch sang phần Bác sĩ đánh giá (`ReviewPanel.tsx`) và Ký số báo cáo (`ReportPanel.tsx`). | • Giao diện Bác sĩ hoàn thiện bằng tiếng Việt.<br/>• Trải nghiệm tương tác mượt mà với React Query. |
| **Giai đoạn 4: Kiểm thử E2E & Kịch bản Báo cáo** | 1. Kiểm thử toàn bộ vòng lặp trên cả ca tổng hợp và ca chụp DICOM thật.<br/>2. Viết tài liệu quyết định kiến trúc `ADR-0010` và `ADR-0011`. | • Báo cáo ADR-0010 & ADR-0011.<br/>• Hệ thống chạy thông suốt 2 lượt trên mô hình `gpt-6.1-sol`. |
