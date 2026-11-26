# Báo cáo Tổng quan: Toàn bộ Quá trình Phát triển và Kết quả của Phân hệ Hermes Agent

> **Dự án:** MedVision Hospital AI Platform (`medvision-pbl6`)  
> **Phân hệ:** Hermes Clinical Reasoning & Multi-Turn Diagnostic Workup Agent  
> **Nhánh phát triển:** `Huy_hermes`  
> **Ngày tổng hợp:** 26/11/2026  

---

## 1. Tóm tắt Điều hành (Executive Summary)

**Hermes** là phân hệ suy luận lâm sàng (Clinical Reasoning & Decision Support Agent) trong nền tảng **MedVision AI Platform**, hoạt động độc lập bên cạnh dịch vụ thị giác máy tính **AI Vision (DenseNet121 V4 E2 – 14 bệnh lý X-quang ngực)**.

Từ đầu dự án đến nay, phân hệ Hermes đã trải qua **7 giai đoạn phát triển liên tục**, đi từ một kiến trúc dịch vụ tách biệt (Phase 01), qua bộ khung 17 kỹ năng y khoa đóng băng (`frozen skills`) và kiểm thử ngoại tuyến M1–M3 (Phase 02), thiết lập cổng an toàn lâm sàng khi nối với mô hình DenseNet121 thật (Phase 03), tích hợp suy luận trực tiếp (Live Inference) qua phiên ChatGPT Plus `gpt-6.1-sol` có kiểm soát biên chặt chẽ (Phase 04), đến việc hoàn thiện **Vòng lặp Chẩn đoán & Chỉ định Cận lâm sàng Đa bước (2-Turn Diagnostic Workup Loop)** bằng tiếng Việt trên giao diện Bác sĩ (Phase 05–07).

---

## 2. Sơ đồ Tiến trình Phát triển Hermes (Timeline 7 Giai đoạn)

```mermaid
flowchart TD
    P1["Giai đoạn 1 (09/2026): Kiến trúc Nền tảng & Hợp đồng MVP\n• ADR-0004: Tách biệt AI Vision & Hermes khỏi Web Backend\n• Hợp đồng POST /v1/assess & Phân loại bằng chứng (Migration 0004)"]
    P2["Giai đoạn 2 (10/2026): Hermes M1–M3 & Case V2 Synthetic Handoff\n• Đóng băng 17 bộ kỹ năng y khoa (81 file, SHA-256 catalog)\n• Biên bảo vệ P01/P06, native skill_view & JCS rfc8785\n• Vượt qua 4 kịch bản kiểm thử ngoại tuyến (M3_HANDOFF_SMOKE_COMPLETED)"]
    P3["Giai đoạn 3 (02–10/11/2026): Nối AI Vision E2 Thật & Cổng An toàn Lâm sàng\n• Tích hợp DenseNet121 V4 E2 (14 nhãn + Grad-CAM)\n• Chặn gọi Hermes tự động trên dữ liệu thật (HERMES_CLINICAL_PROVIDER_NOT_APPROVED)\n• Cho phép bác sĩ đánh giá độc lập (Review Without Hermes)"]
    P4["Giai đoạn 4 (10/11/2026): ADR-0009 — Hermes Live Lượt đơn trên Ca E2 Tổng hợp\n• Kết nối ChatGPT Plus (gpt-6.1-sol) qua phiên SIWC trên Mac Loopback (127.0.0.1:18762)\n• Bảo mật bằng Channel Token (0600), không lộ OAuth sang Backend/Frontend\n• Kiểm soát đúng 2 POST Responses API + 1 lệnh gọi native skill_view"]
    P5["Giai đoạn 5 (16/11/2026): Thiết kế & Triển khai Vòng lặp Chẩn đoán 2 Lượt (ADR-0010)\n• Migration 0013: Bảng hermes_demo_workups & hermes_demo_requests\n• Lượt 1: Đọc 14 nhãn E2 + cảnh báo vùng sát ngưỡng (±0.05) + đề xuất 5 cận lâm sàng\n• Bác sĩ duyệt chỉ định (CBC, CRP, ABG, Cấy đờm, CT ngực) & nhập kết quả\n• Lượt 2: Tái đánh giá đa bằng chứng (X-quang + Cận lâm sàng) kèm khóa SHA-256 digest"]
    P6["Giai đoạn 6 (16/11/2026): ADR-0011 — Handoff Chỉ định Hermes vào Luồng Bệnh viện\n• Migration 0014: Bảng hermes_clinical_workups nối với Encounter & ServiceCatalog\n• Tự động tạo DiagnosticOrder, DiagnosticOrderItem & QueueTicket cho phòng LAB / IMAGING\n• Xác nhận kết quả đa khoa (RESULTS_VERIFIED_APP) & giữ cổng an toàn BLOCKED_PROVIDER"]
    P7["Giai đoạn 7 (24–25/11/2026): Hoàn thiện Luồng Ca Khám Thực tế (E2E Live Hardening)\n• Sửa lỗi reasoning output (gpt-6.1-sol) & khoá parallel_tool_calls=False ở Lượt 2\n• Mở rộng HERMES_DEMO_STUDY_ID='*' cho mọi ca chụp DICOM thực tế trong môi trường dev\n• Hợp nhất giao diện Bác sĩ 4 bước, sửa thông báo 'Thiếu ảnh gốc' & tự động duyệt nhanh 14 nhãn AI"]

    P1 --> P2 --> P3 --> P4 --> P5 --> P6 --> P7
```

---

## 3. Chi tiết Quá trình Phát triển theo Từng Giai đoạn

### 3.1. Giai đoạn 1: Kiến trúc Nền tảng & Hợp đồng Tích hợp MVP (`09/2026`)
- **Quyết định kiến trúc ([ADR-0004](01-ADR-0004-KIEN-TRUC-TACH-BIET-AI-VA-HERMES.md)):**
  - Tách rời hoàn toàn **AI Service** (thị giác máy tính) và **Hermes Service** (suy luận lâm sàng) khỏi Web Backend.
  - Thiết lập 4 nguyên tắc bất biến trong `docs/03-ARCHITECTURE.md`:
    1. `AI Result` là bất biến (immutable).
    2. `Hermes Assessment` tách biệt khỏi `AI Result` (Hermes không bao giờ ghi đè kết quả của mô hình thị giác).
    3. `Doctor Review` tách biệt khỏi cả `AI Result` và `Hermes Assessment`.
    4. `Final Report` là văn bản do bác sĩ ký duyệt và phát hành, tách biệt khỏi bản nháp của Hermes.
- **Hợp đồng Wire Contract (`POST /v1/assess`) & Migration `0004`:**
  - Nhận đầu vào gồm `study_id`, `clinical`, `symptoms`, `laboratory`, và `ai_result`.
  - Trả về `assessment`, `draft_report`, `evidence[]` (phân loại `SUPPORTING`, `CONTRADICTING`, `UNSPECIFIED` theo Migration `0004`), và `missing_data[]` (kích hoạt trạng thái `NEED_MORE_DATA` trong State Machine của ca khám).

### 3.2. Giai đoạn 2: Hermes M1–M3 & Case V2 Synthetic Handoff (`10/2026`)
- **Mục tiêu:** Xây dựng gói `hermes/` độc lập trong repo có khả năng tải chính xác mã nguồn Hermes Agent đã ghim (pinned upstream commit) vào `.runtime/`, kiểm tra tính toàn vẹn của bộ kỹ năng y khoa và chạy thử nghiệm ngoại tuyến mà không cần tài khoản ChatGPT Plus.
- **Kết quả đạt được ([Báo cáo M1–M3](02-HERMES-M1-M3-CASE-V2-SYNTHETIC-HANDOFF.md)):**
  - **Đóng băng 17 Kỹ năng Y khoa (81 tệp tin trong `.hermes/skills/`):** Bao gồm `medvision-evidence-fusion`, `medvision-safety-check`, `medvision-disease-analysis` và 14 kỹ năng tương ứng với 14 nhãn tổn thương X-quang ngực, được bảo vệ bằng mã băm SHA-256 cố định.
  - **Biên bảo vệ Native Runtime (`P01` & `P06`):** Giám sát chính xác payload gửi qua đường truyền (`native_responses.py`, `native_boundary.py`) và chỉ cho phép thực thi công cụ `skill_view` nội bộ trên các tệp kỹ năng đã đóng băng.
  - **4 Kịch bản Kiểm thử Ngoại tuyến (`handoff-smoke`):**
    1. `zero-positive`: 3 chặng (`stages`), 3 lần gọi `skill_view`, 6 lượt POST giả lập → `OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED`.
    2. `one-positive`: 4 chặng (`medvision-evidence-fusion → medvision-cardiomegaly → medvision-safety-check → medvision-disease-analysis`), 4 lần gọi `skill_view`, 8 lượt POST → `OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED`.
    3. `multi-positive`: 7 chặng, 7 lần gọi `skill_view`, 14 lượt POST → `OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED`.
    4. `unknown-missing`: Giữ nguyên trạng thái `UNKNOWN` của triệu chứng và `MISSING` của xét nghiệm mà không tự suy diễn thành âm tính hay dương tính → `OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED`.

### 3.3. Giai đoạn 3: Tích hợp AI Vision E2 Thật & Cổng An toàn Lâm sàng (`11/2026`)
- **Mục tiêu:** Khi hệ thống chuyển sang chạy mô hình thị giác thật **DenseNet121 V4 E2** (`v4-e2-beta099-best-epoch-11`, 14 nhãn + 14 bản đồ nhiệt Grad-CAM `384x384`), đảm bảo bộ giả lập Hermes (`mock`) không bao giờ sinh ra báo cáo giả trên kết quả AI thật.
- **Kết quả đạt được ([Báo cáo Real Hermes Integration](03-REAL-AI-E2-VA-HERMES-CLINICAL-GATE.md)):**
  - Khi `AIResult.is_mock == false`, mọi yêu cầu gọi Hermes thông thường (`POST /studies/{id}/hermes-runs`) hoặc tác vụ Celery cũ đều bị chặn an toàn với mã HTTP 409 `HERMES_CLINICAL_PROVIDER_NOT_APPROVED`.
  - Bác sĩ được cung cấp luồng **"Đánh giá không cần Hermes"** (`POST /studies/{id}/review-without-hermes`) để chuyển thẳng sang bước `READY_FOR_REVIEW` và ký báo cáo độc lập.

### 3.4. Giai đoạn 4: ADR-0009 — Hermes Live Lượt đơn trên Ca E2 Tổng hợp (`10/11/2026`)
- **Mục tiêu:** Trình diễn khả năng suy luận thực tế của Hermes Agent sử dụng mô hình **`gpt-6.1-sol`** (qua phiên đăng nhập ChatGPT Plus SIWC của chủ máy) ngay trên giao diện Web của Bác sĩ mà vẫn cách ly tuyệt đối khỏi dữ liệu bệnh nhân thật.
- **Kết quả đạt được ([ADR-0009](04-ADR-0009-HERMES-LIVE-SINGLE-TURN-E2-DEMO.md)):**
  - Xây dựng dịch vụ Loopback chạy trên máy chủ Mac tại `127.0.0.1:18762` (`./scripts/hermes-web-demo.sh start`), giao tiếp với container `backend` qua `host.docker.internal` và bảo vệ bằng khóa ngẫu nhiên `.runtime/hermes-demo-channel-token` (quyền `0600`).
  - Chỉ gửi 14 điểm số/ngưỡng số học của mô hình E2 sang Hermes (không gửi tên bệnh nhân, mã BHYT/CCCD, file DICOM hay ghi chú lâm sàng).
  - Mỗi lượt gọi bắt buộc vượt qua bộ kiểm định nghiêm ngặt: đúng **2 Responses API POST**, **2 sự kiện `response.completed`**, **1 lệnh gọi công cụ `skill_view`** tới `NO_FINDING_POLICY.md`, và trả về **Strict JSON** hợp lệ.

### 3.5. Giai đoạn 5: Thiết kế & Triển khai Vòng lặp Chẩn đoán Đa bước 2 Lượt (`16/11/2026`)
- **Mục tiêu:** Nâng cấp Hermes từ đánh giá 1 lượt thành **Vòng lặp Chẩn đoán & Chỉ định Cận lâm sàng 2 Lượt (2-Turn Diagnostic Workup Loop)** bằng tiếng Việt tự nhiên, phản ánh đúng quy trình y khoa khi hình ảnh X-quang có nhãn sát ngưỡng quyết định.
- **Kết quả đạt được ([Kế hoạch Thiết kế](05-KE-HOACH-THIET-KE-VONG-LAP-CHAN-DOAN-2-LUOT.md) & [ADR-0010](06-ADR-0010-HERMES-E2-TWO-TURN-WORKUP-WEB-DEMO.md)):**
  - **Migration `0013_hermes_demo_workup`:** Bổ sung 2 bảng chuyên biệt `hermes_demo_workups` và `hermes_demo_requests`.
  - **Lượt 1 (Phân tích X-quang ban đầu):** Hermes đọc 14 quyết định của mô hình E2, gọi `skill_view` đọc `NO_FINDING_POLICY.md`, và xuất báo cáo tiếng Việt 3 ý (các nhãn dương tính/sát ngưỡng, nhận định hội chứng hình ảnh, và đề xuất hướng xét nghiệm).
  - **Kích hoạt Gợi ý Cận lâm sàng:** Quy tắc xác định các nhãn có khoảng cách tới ngưỡng $\le 0.05$ hoặc nhãn dương tính không đặc hiệu để gợi ý 5 dịch vụ cận lâm sàng:
    - `CBC` (Công thức máu)
    - `CRP` (Định lượng Protein phản ứng C)
    - `SPUTUM_CULTURE` (Nuôi cấy đờm)
    - `ABG` (Khí máu động mạch)
    - `CHEST_CT` (Chụp cắt lớp vi tính ngực)
  - **Bác sĩ Phê duyệt & Nhập Kết quả Tổng hợp:** Bác sĩ tích chọn các xét nghiệm cần làm, phê duyệt và ghi nhận kết quả (`NORMAL`, `ABNORMAL`, `INCONCLUSIVE`).
  - **Lượt 2 (Tái đánh giá Đa bằng chứng):** Backend kiểm tra khóa băm SHA-256 (`e2_input_sha256`) của 14 nhãn E2 khớp tuyệt đối với Lượt 1, gửi kết quả cận lâm sàng sang Hermes Lượt 2, và hiển thị **Báo cáo Lượt 2: Chẩn đoán củng cố đa bằng chứng (X-quang + Cận lâm sàng)**.

### 3.6. Giai đoạn 6: ADR-0011 — Handoff Chỉ định Hermes vào Luồng Bệnh viện (`16/11/2026`)
- **Mục tiêu:** Kết nối đề xuất cận lâm sàng của Hermes (`workup_tests`) vào luồng nghiệp vụ bệnh viện đa khoa (**Encounter → DiagnosticOrder → LAB / IMAGING Queue → Result Verification**).
- **Kết quả đạt được ([ADR-0011 & Báo cáo Handoff](07-ADR-0011-HERMES-CLINICAL-WORKUP-HOSPITAL-HANDOFF.md)):**
  - **Migration `0014_hermes_clinical_workup`:** Tạo bảng `hermes_clinical_workups` gắn với `Encounter`, `Study`, `HermesAssessment` và `DiagnosticOrder`.
  - Khi bác sĩ phê duyệt đề xuất tại `POST /api/v1/studies/{study_id}/hermes-workup/approve`, hệ thống đối chiếu `ServiceCatalog`, kiểm tra khoa/phòng đích hợp lệ và tạo `DiagnosticOrder`, `DiagnosticOrderItem` cùng `QueueTicket` trong một giao dịch duy nhất.
  - Nhân viên xét nghiệm (`LAB_STAFF`) chỉ thấy chỉ định `LAB`; nhân viên CĐHA (`IMAGING_STAFF`) chỉ thấy chỉ định `IMAGING`.
  - Khi tất cả mục chỉ định đã có kết quả được xác nhận (`verified_by`/`verified_at`), trạng thái chuyển sang `RESULTS_VERIFIED_APP` và ghi nhận ý định tái đánh giá `BLOCKED_PROVIDER` (đảm bảo an toàn tuyệt đối khi cổng lâm sàng chưa mở).

### 3.7. Giai đoạn 7: Kiểm thử Ca Khám Thực tế (DICOM Thật) & Hoàn thiện E2E (`24–25/11/2026`)
- **Mục tiêu:** Chạy thông suốt toàn bộ quy trình từ Tiếp đón bệnh nhân mới → Nhập triệu chứng & Xét nghiệm → Tải ảnh DICOM `.dcm` thật → Chạy AI Vision E2 thật → Chạy Hermes Live 2 lượt với `gpt-6.1-sol` → Bác sĩ Review 14 nhãn AI → Ký số & Phát hành báo cáo.
- **Các vấn đề thực tế đã phát hiện và khắc phục triệt để ([Báo cáo Khắc phục Lỗi E2E](08-BAO-CAO-KIEM-THU-THUC-TE-VA-KHAC-PHUC-LOI-E2E.md)):**
  1. **Khắc phục lỗi `LIVE_RESULT_UNKNOWN` ở Lượt 1 & Lượt 2:** Cho phép sự kiện `response.reasoning_*` và khối `["reasoning", "message"]` của mô hình `gpt-6.1-sol` khi bật `reasoning: {"effort": "medium"}`; nâng ngân sách sự kiện SSE lên `2048` và giới hạn thông điệp tiếng Việt lên `2400` ký tự.
  2. **Khắc phục lỗi `MULTIPLE_CALLS_UNSUPPORTED` ở Lượt 2:** Thiết lập `parallel_tool_calls: False` ở tầng giao thức OpenAI Responses API (`native_responses.py`) để ngăn mô hình gọi song song nhiều lệnh `skill_view` trong một lượt.
  3. **Mở rộng chạy Hermes Live cho mọi ca khám E2 thật trong môi trường phát triển:** Hỗ trợ cấu hình `HERMES_DEMO_STUDY_ID="*"` trong `compose.hermes-demo.yml` và `backend/app/modules/hermes/demo_routes.py`.
  4. **Khắc phục nhận định *"Thiếu ảnh gốc"* của Hermes:** Cập nhật ngữ cảnh prompt trong `hermes/app/e2_demo_input.py` để Hermes hiểu ảnh DICOM gốc đã được E2 phân tích và đang hiển thị kèm Grad-CAM trên trình xem ảnh của bác sĩ.
  5. **Thiết kế lại giao diện Bác sĩ (`AnalysisPanel.tsx`, `HermesE2Demo.tsx`, `ReviewPanel.tsx`):**
     - Hợp nhất 2 khung báo cáo Hermes trùng lặp thành 1 khung quy trình 4 bước (`Stepper`) trực quan.
     - Sửa lỗi `INCOMPLETE_REVIEW` khi bác sĩ bấm **"Hoàn tất đánh giá"**: Tự động ghi nhận `Chấp nhận (ACCEPT)` cho các nhãn mặc định còn lại trong 14 nhãn AI chỉ với 1 cú nhấp chuột.

---

## 4. Tổng hợp Kết quả Kiểm thử & Xác minh (Verification Matrix)

| Hạng mục kiểm thử | Lệnh / Công cụ kiểm tra | Kết quả | Mã trạng thái / Bằng chứng |
| :--- | :--- | :---: | :--- |
| **1. Hermes M1–M3 Offline Smoke (4 kịch bản)** | `./scripts/hermes-local.sh case-v2 handoff-smoke` | **PASS (4/4)** | `M3_HANDOFF_SMOKE_COMPLETED` (`OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED`) |
| **2. Hermes Unit & Live Runtime Guard Suite** | `.runtime/hermes-venv/bin/python -m unittest hermes.tests.test_web_demo hermes.tests.test_live_synthetic_runtime -q` | **PASS (15/15)** | 15 unit tests passed, 0 errors |
| **3. Backend Hermes E2 Demo & Reset Tests** | `docker compose exec -T backend pytest tests/test_hermes_e2_demo.py -q` | **PASS (5/5)** | 5 passed (bao gồm cả wildcard `*` và pinned UUID) |
| **4. Backend Clinical Workup Handoff Tests** | `docker compose exec -T backend pytest tests/test_hermes_clinical_workup_handoff.py tests/test_hospital_workflow.py -q` | **PASS** | Kiểm tra trọn vẹn LAB/IMAGING queue routing & RBAC |
| **5. Hermes Live `gpt-6.1-sol` Lượt 1 & Lượt 2** | Kiểm thử trực tiếp qua `http://127.0.0.1:18762/v1/demo/e2` và giao diện Bác sĩ (`S-61003C87558A`) | **PASS** | `STATUS: VERIFIED`, `CODE: LIVE_SYNTHETIC_HERMES_TOOL_ROUND_TRIP_VERIFIED` |
| **6. Frontend TypeScript Typecheck** | `docker exec medvision_frontend npm run typecheck` | **PASS** | `tsc --noEmit` (Exit code 0) |

---

## 5. Danh mục Tài liệu trong Thư mục Báo cáo Hermes

Toàn bộ các báo cáo chi tiết theo từng giai đoạn đã được tập hợp và đánh số thứ tự trong thư mục này:

1. [00-TONG-QUAN-TIEN-TRINH-VA-KET-QUA-HERMES.md](00-TONG-QUAN-TIEN-TRINH-VA-KET-QUA-HERMES.md) — Báo cáo tổng hợp toàn bộ tiến trình 7 giai đoạn và kết quả đạt được.
2. [01-ADR-0004-KIEN-TRUC-TACH-BIET-AI-VA-HERMES.md](01-ADR-0004-KIEN-TRUC-TACH-BIET-AI-VA-HERMES.md) — Kiến trúc nền tảng tách biệt AI/Hermes và hợp đồng giao tiếp MVP (`/v1/assess`).
3. [02-HERMES-M1-M3-CASE-V2-SYNTHETIC-HANDOFF.md](02-HERMES-M1-M3-CASE-V2-SYNTHETIC-HANDOFF.md) — Báo cáo bàn giao Hermes M1–M3, bộ 17 kỹ năng đóng băng và kết quả chạy thử ngoại tuyến.
4. [03-REAL-AI-E2-VA-HERMES-CLINICAL-GATE.md](03-REAL-AI-E2-VA-HERMES-CLINICAL-GATE.md) — Báo cáo tích hợp mô hình DenseNet121 E2 thật và cơ chế cổng chặn an toàn lâm sàng của Hermes.
5. [04-ADR-0009-HERMES-LIVE-SINGLE-TURN-E2-DEMO.md](04-ADR-0009-HERMES-LIVE-SINGLE-TURN-E2-DEMO.md) — Quyết định kiến trúc ADR-0009: Cách ly Hermes Live Demo (ChatGPT Plus SIWC) khỏi luồng lâm sàng.
6. [05-KE-HOACH-THIET-KE-VONG-LAP-CHAN-DOAN-2-LUOT.md](05-KE-HOACH-THIET-KE-VONG-LAP-CHAN-DOAN-2-LUOT.md) — Báo cáo thiết kế & kế hoạch chi tiết Vòng lặp Chỉ định Cận lâm sàng & Tái đánh giá Đa bước.
7. [06-ADR-0010-HERMES-E2-TWO-TURN-WORKUP-WEB-DEMO.md](06-ADR-0010-HERMES-E2-TWO-TURN-WORKUP-WEB-DEMO.md) — Báo cáo ADR-0010 & Hướng dẫn vận hành Vòng lặp Hermes 2 lượt trên giao diện Bác sĩ.
8. [07-ADR-0011-HERMES-CLINICAL-WORKUP-HOSPITAL-HANDOFF.md](07-ADR-0011-HERMES-CLINICAL-WORKUP-HOSPITAL-HANDOFF.md) — Báo cáo ADR-0011 & Handoff kết nối chỉ định cận lâm sàng của Hermes vào hàng đợi LAB/IMAGING bệnh viện.
9. [08-BAO-CAO-KIEM-THU-THUC-TE-VA-KHAC-PHUC-LOI-E2E.md](08-BAO-CAO-KIEM-THU-THUC-TE-VA-KHAC-PHUC-LOI-E2E.md) — Báo cáo thực nghiệm ca khám DICOM thật, phân tích nguyên nhân và giải pháp khắc phục các lỗi E2E.
10. [09-CHUNG-CU-KIEM-THU-JSON-VA-ARTIFACTS.md](09-CHUNG-CU-KIEM-THU-JSON-VA-ARTIFACTS.md) — Tập hợp các bằng chứng kiểm thử máy đọc (JSON receipts, smoke summary, E2 workflow logs).
