# Giai đoạn 1: Kiến trúc Nền tảng Tách biệt AI & Hermes (ADR-0004 & MVP Wire Contract)

> **Giai đoạn:** Phase 01 — Foundation & MVP Integration  
> **Tài liệu gốc:** `docs/adr/ADR-0004-AI-HERMES-AS-EXTERNAL-SERVICES.md`, `docs/03-ARCHITECTURE.md`, `docs/09-INTEGRATION-CONTRACTS.md`  

---

## 1. Quyết định Kiến trúc ADR-0004: AI and Hermes as External Services

- **Quyết định (Decision):** Tách rời hoàn toàn dịch vụ suy luận hình ảnh (**AI Inference Service**) và động cơ suy luận lâm sàng (**Hermes Reasoning Engine**) khỏi **Core Web Backend (FastAPI)**.
- **Lý do (Reasoning):** Các thành phần xử lý AI và suy luận ngôn ngữ lớn có yêu cầu vận hành, tài nguyên tính toán và chu kỳ mở rộng khác biệt hoàn toàn với hệ thống quản lý bệnh viện. Việc tách rời đảm bảo nền tảng Web luôn ổn định và không bị gián đoạn ngay cả khi dịch vụ AI hoặc Hermes gặp sự cố hay trễ mạng.

```
┌─────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│   React SPA     │────▶│  FastAPI Backend  │────▶│   PostgreSQL     │
│   (Frontend)    │     │  (API Server)     │     │   + pgvector     │
│   Port: 5173    │     │  Port: 8000/8080  │     │   Port: 5432     │
└─────────────────┘     └──────────────────┘     └──────────────────┘
                              │    │    │
                    ┌─────────┘    │    └─────────┐
                    ▼              ▼              ▼
             ┌───────────┐  ┌───────────┐  ┌───────────┐
             │   Redis   │  │ AI Service│  │  Hermes   │
             │  (Cache/  │  │ (External)│  │ (External)│
             │   Broker) │  │ Port:8001 │  │ Port:8002 │
             └───────────┘  └───────────┘  └───────────┘
```

---

## 2. Các Nguyên tắc Ranh giới Cốt lõi (Core Domain Boundaries)

1. **`AI Result` là bất biến (Immutable):** Một khi kết quả từ AI Service được ghi vào cơ sở dữ liệu, không một thành phần nào (kể cả Hermes hay Bác sĩ) được phép ghi đè.
2. **`Hermes Assessment` tách biệt khỏi `AI Result`:** Hermes đọc kết quả AI cùng thông tin lâm sàng để cung cấp lập luận độc lập.
3. **`Doctor Review` tách biệt khỏi `AI Result` và `Hermes Assessment`:** Bác sĩ ghi nhận quyết định (`ACCEPT`, `EDIT`, `REJECT`, `ADD`) thành các bản ghi kiểm toán riêng biệt.
4. **`Final Report` tách biệt khỏi `Hermes Draft`:** Báo cáo phát hành cho bệnh nhân bắt buộc là văn bản đã được bác sĩ xem xét, ký duyệt (`SIGNED`) và phát hành (`RELEASED`).
5. **Chịu lỗi (Graceful Degradation):** Nếu Hermes không khả dụng hoặc chưa được phê duyệt lâm sàng cho ca khám, bác sĩ vẫn có thể xem trực tiếp kết quả AI và thực hiện đánh giá độc lập (`POST /studies/{id}/review-without-hermes`).

---

## 3. Hợp đồng Giao tiếp Hermes MVP (`POST /v1/assess`)

### 3.1. Giao thức Yêu cầu (Request Contract)
- **Endpoint:** `POST {HERMES_SERVICE_BASE_URL}/v1/assess`
- **Header:** `Idempotency-Key: <HermesRun UUID>`
- **Payload JSON:**
  - `study_id`: UUID của ca khám.
  - `clinical`: `{ chief_complaint, history, notes }`.
  - `symptoms[]`: Danh sách triệu chứng lâm sàng đã ghi nhận.
  - `laboratory[]`: Danh sách kết quả xét nghiệm kèm đơn vị và khoảng tham chiếu.
  - `ai_result`: Toàn bộ bản ghi kết quả AI đã lưu trong PostgreSQL (bao gồm `provenance` và danh sách `findings[]`).

### 3.2. Giao thức Phản hồi (Response Contract)
- `service_version`: Phiên bản dịch vụ Hermes.
- `assessment`: Nhận định lâm sàng tổng hợp.
- `draft_report`: Bản nháp báo cáo gợi ý cho bác sĩ.
- `is_mock`: Cờ đánh dấu dữ liệu mô phỏng phát triển (`true` hoặc `false`).
- `evidence[]`: Danh sách bằng chứng kèm trích dẫn `citations[{ title, url }]` và phân loại `category` (`SUPPORTING`, `CONTRADICTING`, `UNSPECIFIED` — bổ sung tại Migration `0004`).
- `missing_data[{ field_name, reason }]`: Các trường dữ liệu còn thiếu (`chief_complaint`, `history`, `notes`), chuyển trạng thái ca khám sang `NEED_MORE_DATA` cho đến khi được bổ sung.
