# Giai đoạn 4: ADR-0009 — Cách ly Hermes Live Demo (ChatGPT Plus SIWC) khỏi Luồng Lâm sàng

> **Giai đoạn:** Phase 04 — Live SIWC `gpt-6.1-sol` Single-Turn E2 Web Demo  
> **Tài liệu gốc:** `docs/adr/ADR-0009-HERMES-SYNTHETIC-E2-WEB-DEMO.md`  

---

## 1. Bối cảnh & Bài toán

Sau khi tích hợp mô hình thị giác thật **DenseNet121 V4 E2** và đóng cổng Hermes lâm sàng (`HERMES_CLINICAL_PROVIDER_NOT_APPROVED`), nhóm phát triển cần một cơ chế trình diễn **Hermes Agent chạy suy luận trực tiếp (Live Inference)** bằng tài khoản ChatGPT Plus cá nhân (`SIWC`) ngay trên giao diện trang Bác sĩ đối với ca chụp X-quang E2, nhưng phải đảm bảo:
1. Không làm lộ thông tin xác thực OAuth (`SIWC`) sang trình duyệt (Frontend) hoặc container Backend.
2. Không gửi thông tin định danh bệnh nhân (PHI), ảnh DICOM gốc hay ghi chú lâm sàng ra ngoài.
3. Không ghi đè hay trộn lẫn kết quả trình diễn vào bảng `HermesAssessment` lâm sàng hoặc báo cáo phát hành cho bệnh nhân.

---

## 2. Kiến trúc Cầu nối Bảo mật Loopback (`127.0.0.1:18762`)

```mermaid
sequenceDiagram
    actor Doctor as Bác sĩ (Trình duyệt)
    participant Backend as FastAPI Backend (Docker)
    participant Bridge as Hermes Loopback Daemon (Mac 127.0.0.1:18762)
    participant Agent as Pinned Hermes Agent + SIWC Session
    participant LLM as ChatGPT Plus Responses API (gpt-6.1-sol)

    Doctor->>Backend: POST /api/v1/studies/{id}/hermes-demo
    Backend->>Backend: Kiểm tra quyền Bác sĩ & trích xuất đúng 14 điểm/ngưỡng số học E2
    Backend->>Bridge: POST http://host.docker.internal:18762/v1/demo/e2 (Bearer Channel Token)
    Bridge->>Agent: Kiểm tra schema 14 nhãn & phiên SIWC (~/.config/medvision-siwc-p1b)
    Agent->>LLM: POST 1: Gửi 14 quyết định E2 -> Yêu cầu gọi công cụ skill_view
    LLM-->>Agent: response.completed #1: function_call skill_view(NO_FINDING_POLICY.md)
    Agent->>Agent: Thực thi native skill_view trên file đóng băng đã kiểm mã SHA-256
    Agent->>LLM: POST 2: Trả kết quả skill_view -> Yêu cầu xuất Strict JSON tiếng Việt
    LLM-->>Agent: response.completed #2: Strict JSON {finding_summary, workup_suggestion, uncertainty_note}
    Bridge-->>Backend: Trả kết quả đã kiểm chứng (2 POST, 2 completed, 1 tool call)
    Backend-->>Doctor: Hiển thị báo cáo Hermes trên giao diện Bác sĩ
```

---

## 3. Nội dung Nguyên bản `ADR-0009-HERMES-SYNTHETIC-E2-WEB-DEMO.md`

**Status:** Accepted for local school demo only.

The existing doctor Study page needs a visible Hermes Plus demonstration using the generated E2 study. The clinical Hermes route and Case V2 EvidenceSet cannot accept this synthetic demonstration as a trusted assessment.

The backend exposes a separate development-only endpoint, pinned to one generated study ID, and sends only the 14 numeric E2 decisions to a Mac loopback Hermes service. The Hermes service owns the saved SIWC session and runs the existing guarded pinned Agent. The browser and backend never receive OAuth credentials. The returned result remains ephemeral in the doctor's browser and is marked nonclinical. A channel token protects the host bridge; the clinical route, worker, database assessment and provider gates remain unchanged.

This adds no framework or database migration. The opt-in Compose override is never part of the default deployment. A future production Case integration requires its own immutable evidence and provider/data approvals; this demo endpoint is not that integration.
