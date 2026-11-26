# BÁO CÁO CHUYÊN ĐỀ BẢO VỆ ĐỒ ÁN PBL6
## Phân hệ Suy luận Lâm sàng Đa bước & Hỗ trợ Ra Quyết định Y khoa Hermes Agent (`Hermes Clinical Reasoning & Multi-Turn Diagnostic Workup`)

> **Tên đề tài dự án:** Hệ thống Bệnh viện Số Tích hợp Trí tuệ Nhân tạo Phân tích Hình ảnh X-quang Ngực và Trợ lý Suy luận Lâm sàng Đa bước (**MedVision AI Platform**)  
> **Phân hệ bảo vệ:** **Hermes Agent** — Kiến trúc Suy luận Lâm sàng Có Kiểm soát Biên, Đóng băng Kỹ năng Y khoa & Vòng lặp Chỉ định Cận lâm sàng 2 Lượt  
> **Mô hình phối hợp:** Thị giác máy tính `DenseNet121 V4 E2` (14 nhãn VinDr-CXR + Grad-CAM) $\times$ Động cơ suy luận `Hermes Agent` (`gpt-6.1-sol`)  
> **Nhánh mã nguồn:** `Huy_hermes`  
> **Ngày hoàn thành:** 26/11/2026  

---

## MỤC LỤC

1. [Đặt vấn đề & Lý do Thiết kế Phân hệ Hermes](#1-đặt-vấn-đề--lý-do-thiết-kế-phân-hệ-hermes)
2. [5 Đóng góp Kỹ thuật Cốt lõi của Phân hệ Hermes](#2-5-đóng-góp-kỹ-thuật-cốt-lõi-của-phân-hệ-hermes)
3. [Kiến trúc Hệ thống & Cơ chế Phòng thủ Đa tầng (Defense-in-Depth)](#3-kiến-trúc-hệ-thống--cơ-chế-phòng-thủ-đa-tầng-defense-in-depth)
4. [Hệ thống 17 Kỹ năng Y khoa Đóng băng (Frozen Medical Skills Catalog)](#4-hệ-thống-17-kỹ-năng-y-khoa-đóng-băng-frozen-medical-skills-catalog)
5. [Thuật toán & Luồng Nghiệp vụ Vòng lặp Chẩn đoán Đa bước (2-Turn Workup Loop)](#5-thuật-toán--luồng-nghiệp-vụ-vòng-lặp-chẩn-đoán-đa-bước-2-turn-workup-loop)
6. [Tích hợp Chỉ định Cận lâm sàng vào Hàng đợi Bệnh viện (Clinical Workup Handoff)](#6-tích-hợp-chỉ-định-cận-lâm-sàng-vào-hàng-đợi-bệnh-viện-clinical-workup-handoff)
7. [Kết quả Thực nghiệm & Kiểm chứng Kỹ thuật](#7-kết-quả-thực-nghiệm--kiểm-chứng-kỹ-thuật)
8. [Kịch bản Thuyết trình & Demo Trực tiếp trước Hội đồng (5 Phút)](#8-kịch-bản-thuyết-trình--demo-trực-tiếp-trước-hội-đồng-5-phút)
9. [Bộ Câu hỏi & Trả lời Phản biện Dự kiến trước Hội đồng (Q&A Bảo vệ Đồ án)](#9-bộ-câu-hỏi--trả-lời-phản-biện-dự-kiến-trước-hội-đồng-qa-bảo-vệ-đồ-án)

---

## 1. Đặt vấn đề & Lý do Thiết kế Phân hệ Hermes

### 1.1. Hạn chế của các hệ thống AI Chẩn đoán Hình ảnh truyền thống
Hầu hết các đề tài ứng dụng AI trong chẩn đoán X-quang ngực hiện nay chỉ dừng lại ở một mô hình thị giác máy tính (như CNN/DenseNet/ResNet) nhận đầu vào là ảnh DICOM và xuất ra danh sách điểm số của 14 nhãn tổn thương kèm bản đồ nhiệt Grad-CAM. Khi áp dụng vào quy trình bệnh viện thực tế, cách tiếp cận đơn lẻ này bộc lộ **3 khoảng trống lớn**:

1. **Hình ảnh X-quang đơn thuần không đồng nhất với chẩn đoán bệnh lý xác định:**
   - Một tổn thương dạng *Mờ phế trường (`Lung Opacity`)* hoặc *Thâm nhiễm (`Infiltration`)* hay *Tràn dịch màng phổi (`Pleural effusion`)* trên phim X-quang có thể xuất phát từ nhiều nguyên nhân khác nhau: viêm phổi vi khuẩn cấp tính, lao phổi, suy tim sung huyết, hoặc bệnh lý ác tính.
2. **Vùng bất định sát ngưỡng quyết định (*Near-Threshold Uncertainty*):**
   - Điểm đầu ra sigmoid $p_i \in [0, 1]$ của mạng DenseNet121 là điểm phân loại chưa hiệu chuẩn xác suất bệnh thực tế (*uncalibrated model score*). Khi điểm số nằm sát ngưỡng quyết định $\tau_i$ (ví dụ `Lung Opacity = 0.591` so với ngưỡng $\tau = 0.600$, hoặc `Aortic enlargement = 0.696` so với ngưỡng $\tau = 0.677$), nếu chỉ nhìn kết quả nhị phân `POSITIVE`/`NEGATIVE` sẽ dễ dẫn đến bỏ sót tổn thương hoặc chẩn đoán quá mức.
3. **Rủi ro "Ảo giác Y khoa" (*Hallucination*) và Rò rỉ Dữ liệu Bệnh nhân (*PHI Leakage*) khi dùng LLM tự do:**
   - Nếu nối trực tiếp một mô hình ngôn ngữ lớn (LLM) thông thường vào bệnh án mà không có ranh giới kiểm soát, LLM có thể tự suy diễn bệnh nhân "bình thường" khi không thấy nhãn `No finding`, tự bịa ra chỉ định xét nghiệm ngoài danh mục, hoặc làm lộ thông tin định danh người bệnh (họ tên, CCCD, BHYT) ra máy chủ bên ngoài.

### 1.2. Mục tiêu của Phân hệ Hermes trong MedVision
Phân hệ **Hermes Agent** được nghiên cứu và xây dựng nhằm giải quyết triệt để 3 bài toán trên:
- Đóng vai trò **Trợ lý Hỗ trợ Quyết định Lâm sàng Đa bước (Multi-Turn Clinical Decision Support Agent)** hoạt động sau bước phân tích ảnh của mô hình **DenseNet121 V4 E2**.
- Ép buộc mô hình ngôn ngữ phải đọc **Tài liệu Chính sách Y khoa Đóng băng (`Frozen Medical Skill Policy`)** thông qua công cụ nội bộ `skill_view` trước khi được phép phát biểu nhận định.
- Thiết lập **Vòng lặp Chẩn đoán 2 Lượt (2-Turn Diagnostic Workup Loop)**:
  - **Lượt 1:** Phân tích 14 nhãn/ngưỡng X-quang, phát hiện các nhãn sát ngưỡng và **gợi ý danh mục cận lâm sàng bổ sung** (`CBC`, `CRP`, `SPUTUM_CULTURE`, `ABG`, `CHEST_CT`) để bác sĩ xem xét phê duyệt.
  - **Lượt 2:** Sau khi bác sĩ phê duyệt và có kết quả cận lâm sàng, Hermes thực hiện **Tái đánh giá Đa bằng chứng (Evidence Fusion: X-quang + Cận lâm sàng)** để cung cấp nhận định củng cố cho bác sĩ trước khi bác sĩ duyệt 14 nhãn AI và ký số phát hành báo cáo.

---

## 2. 5 Đóng góp Kỹ thuật Cốt lõi của Phân hệ Hermes

Khi trình bày trước Hội đồng, phân hệ Hermes có **5 điểm nhấn kỹ thuật nổi bật** thể hiện chiều sâu công nghệ:

| STT | Đóng góp kỹ thuật | Ý nghĩa & Giá trị thực tiễn |
| :---: | :--- | :--- |
| **1** | **Kiến trúc Bất biến 4 Thực thể & Tách biệt Dịch vụ (`ADR-0004`)** | Tách biệt hoàn toàn `AIResult` (thị giác), `HermesAssessment` / `HermesDemoWorkup` (suy luận), `DoctorReview` (quyết định của bác sĩ) và `ReportVersion` (báo cáo phát hành). Hermes không bao giờ có quyền sửa điểm của AI Vision hay tự phát hành báo cáo cho bệnh nhân. |
| **2** | **Đóng băng 17 Kỹ năng Y khoa (`81 tệp tin`) kiểm định bằng SHA-256** | Toàn bộ 17 bộ quy tắc y khoa trong `.hermes/skills/` được kiểm tra mã băm SHA-256 trước mỗi lượt chạy. Nếu bất kỳ byte nào trong tài liệu quy tắc bị sửa đổi trái phép, Hermes từ chối chạy ngay lập tức (`FROZEN_SKILL_REFERENCE_CHANGED`). |
| **3** | **Kiểm soát Biên Giao thức `P01`/`P06` & Cưỡng chế Công cụ `skill_view`** | Mỗi lượt suy luận của Hermes trên mô hình `gpt-6.1-sol` bị khóa cứng ở tầng giao thức: bắt buộc đúng **2 lượt Responses API POST**, `parallel_tool_calls: false`, bắt buộc gọi đúng **1 lệnh `skill_view`** để đọc `NO_FINDING_POLICY.md` trong sandbox, và chỉ chấp nhận đầu ra **Strict JSON**. |
| **4** | **Cầu nối Loopback Bảo mật & Chính sách Không Gửi PHI (`ADR-0009`)** | Phiên xác thực OAuth (`SIWC`) được giữ độc quyền trên tiến trình Loopback `127.0.0.1:18762` của máy chủ, giao tiếp với Docker Backend bằng khóa ngẫu nhiên `0600`. Chỉ 14 cặp điểm/ngưỡng số học và mã kết quả xét nghiệm được gửi đi — tuyệt đối không gửi tên bệnh nhân, CCCD/BHYT hay ảnh DICOM. |
| **5** | **Vòng lặp Chẩn đoán & Cận lâm sàng 2 Lượt có Khóa Toàn vẹn SHA-256 (`ADR-0010` & `ADR-0011`)** | Tự động phát hiện vùng bất định sát ngưỡng ($\pm 0.05$), gợi ý 5 cận lâm sàng có kiểm soát, khóa mã băm `e2_input_sha256` giữa Lượt 1 và Lượt 2 để đảm bảo dữ liệu X-quang gốc không bị tráo đổi giữa hai vòng suy luận. |

---

## 3. Kiến trúc Hệ thống & Cơ chế Phòng thủ Đa tầng (Defense-in-Depth)

### 3.1. Sơ đồ Kiến trúc Tổng thể của Phân hệ Hermes

```mermaid
flowchart TB
    subgraph Browser["1. Trình duyệt Bác sĩ (React 19 / TypeScript / MUI)"]
        UI_Viewer["Cornerstone DICOM Viewer\n+ 14 Lớp phủ Grad-CAM (384x384)"]
        UI_Hermes["HermesE2Demo (Stepper 4 bước)\nLượt 1 -> Duyệt Cận lâm sàng -> Nhập Kết quả -> Lượt 2"]
        UI_Review["ReviewPanel (Duyệt 14 nhãn AI)\n& ReportPanel (Ký duyệt & Phát hành)"]
    end

    subgraph Docker["2. Hệ thống Backend & Database (Docker Compose)"]
        API["FastAPI Backend (:8080)\n• /studies/{id}/hermes-demo/*\n• /studies/{id}/hermes-workup/*"]
        DB[("PostgreSQL 18 + pgvector\n• ai_results / ai_findings\n• hermes_demo_workups / requests\n• hermes_clinical_workups\n• doctor_reviews / reports")]
        AISvc["AI Service (:8001)\nDenseNet121 V4 E2\n(14 classes + Grad-CAM)"]
    end

    subgraph HostBridge["3. Cầu nối Bảo mật trên Máy chủ (127.0.0.1:18762)"]
        Daemon["Hermes Web Demo Loopback Daemon\n• Kiểm tra Bearer Channel Token (0600)\n• Xác thực Schema & Tính e2_input_sha256"]
        Guard["Pinned Hermes Agent + P01/P06 Boundary\n• Kiểm tra SHA-256 của 81 file Kỹ năng\n• Sandbox chỉ gắn NO_FINDING_POLICY.md\n• Kiểm soát đúng 2 POST + 1 skill_view"]
        Ledger["AttemptLedger & SIWC Session\n• Lưu biên lai wire receipt\n• Quản lý OAuth Token an toàn"]
    end

    subgraph ExternalLLM["4. Dịch vụ Mô hình Ngôn ngữ Lớn"]
        ResponsesAPI["OpenAI Responses API\nModel: gpt-6.1-sol\n(store: false, stream: true,\nparallel_tool_calls: false)"]
    end

    UI_Viewer --> API
    UI_Hermes --> API
    UI_Review --> API
    API --> DB
    API --> AISvc
    API -- "HTTP qua host.docker.internal:18762\n(Chỉ gửi 14 điểm số E2 + Mã Lab)" --> Daemon
    Daemon --> Guard
    Guard --> Ledger
    Ledger -- "POST #1 (14 điểm E2) -> function_call skill_view\nPOST #2 (tool_output) -> Strict JSON Tiếng Việt" --> ResponsesAPI
```

### 3.2. Phân tích 4 Lớp Phòng thủ Bảo mật & An toàn Y khoa

1. **Lớp 1 — Cách ly Thông tin Định danh Bệnh nhân (Zero-PHI Wire Policy):**
   - Trước khi gửi yêu cầu từ FastAPI Backend sang Hermes Daemon, hàm `_build_demo_payload()` trong [demo_routes.py](file:///Users/ngovanhuy/PBL6/medvision-pbl6/backend/app/modules/hermes/demo_routes.py) chỉ trích xuất đúng 14 bản ghi số học:
     `{ class_index, class_name, probability, threshold, positive }`.
   - Toàn bộ thông tin cá nhân (`Patient.full_name`, `dob`, `cccd`, `bhyt`), tệp nhị phân DICOM và ghi chú tự do đều bị giữ lại trong PostgreSQL nội bộ, không bao giờ đi qua biên mạng sang LLM.
2. **Lớp 2 — Bảo vệ Thông tin Xác thực (`SIWC Session Isolation`):**
   - Phiên đăng nhập `SIWC` nằm ngoài Docker container. Container Backend chỉ được cấp một khóa phiên tạm thời `.runtime/hermes-demo-channel-token` (quyền `0600`, sinh mới mỗi lần khởi động) để gọi tới `127.0.0.1:18762`. Frontend hoàn toàn không biết đến khóa này.
3. **Lớp 3 — Kiểm soát Biên Thực thi Agent (`P01` Wire Observation & `P06` Native Tool Boundary):**
   - Trong [native_responses.py](file:///Users/ngovanhuy/PBL6/medvision-pbl6/hermes/app/llm/native_responses.py) và [local_runtime.py](file:///Users/ngovanhuy/PBL6/medvision-pbl6/hermes/app/local_runtime.py), mỗi lượt gọi Hermes được giám sát bằng sổ cái `AttemptLedger`:
     - Chỉ cho phép tối đa **2 yêu cầu HTTP POST** tuần tự cho mỗi lượt.
     - Yêu cầu POST #1 bắt buộc mô hình phải phát sinh lệnh gọi công cụ `skill_view` tới đúng tệp `references/NO_FINDING_POLICY.md` của kỹ năng `medvision-evidence-fusion`.
     - Yêu cầu POST #2 đính kèm nội dung chính sách đã đọc và bắt buộc mô hình trả về chuỗi JSON tuân thủ schema nghiêm ngặt (`finding_summary`, `workup_suggestion`, `uncertainty_note`), không chấp nhận văn bản tự do ngoài cấu trúc.
4. **Lớp 4 — Cổng Chặn Lâm sàng Tự động (`Clinical Provider Gate`):**
   - Theo [REAL-HERMES-INTEGRATION.md](file:///Users/ngovanhuy/PBL6/medvision-pbl6/docs/REAL-HERMES-INTEGRATION.md), luồng worker chạy ngầm mặc định luôn chặn việc gọi Hermes không kiểm soát trên dữ liệu thật với mã `HERMES_CLINICAL_PROVIDER_NOT_APPROVED`. Mọi lượt chạy Hermes trên giao diện Bác sĩ đều phải do bác sĩ chủ động bấm nút kích hoạt và xác nhận.

---

## 4. Hệ thống 17 Kỹ năng Y khoa Đóng băng (Frozen Medical Skills Catalog)

Để ngăn chặn hiện tượng LLM suy diễn sai kiến thức y khoa, phân hệ Hermes đóng băng **17 bộ kỹ năng chuyên biệt (81 tệp Markdown)** tại thư mục [.hermes/skills/](file:///Users/ngovanhuy/PBL6/medvision-pbl6/.hermes/skills):

### 4.1. Cấu trúc Phân tầng 17 Kỹ năng
- **Nhóm 1 — Kỹ năng Hợp nhất Bằng chứng (`medvision-evidence-fusion`):**
  - Chứa tệp chính sách cốt lõi `NO_FINDING_POLICY.md`: Quy định mô hình thị giác E2 chỉ dự đoán 14 nhãn tổn thương (không có nhãn thứ 15 là `No finding`). Do đó, việc cả 14 nhãn đều `NEGATIVE` chỉ có nghĩa là không có nhãn nào vượt ngưỡng mô hình, **tuyệt đối không được suy diễn là "Phổi hoàn toàn bình thường"** nếu chưa đối chiếu lâm sàng.
- **Nhóm 2 — 14 Kỹ năng Bệnh lý Hình ảnh X-quang Ngực:**
  - Tương ứng 1-1 với 14 nhãn chuẩn VinDr-CXR của mô hình DenseNet121 E2 (`Aortic enlargement`, `Atelectasis`, `Calcification`, `Cardiomegaly`, `Consolidation`, `ILD`, `Infiltration`, `Lung Opacity`, `Nodule/Mass`, `Other lesion`, `Pleural effusion`, `Pleural thickening`, `Pneumothorax`, `Pulmonary fibrosis`).
- **Nhóm 3 — Kỹ năng Kiểm tra An toàn & Phân tích Bệnh học (`medvision-safety-check` & `medvision-disease-analysis`):**
  - Bao gồm các quy tắc phân biệt chẩn đoán cho 11 hội chứng lâm sàng lớn: Viêm phổi (`pneumonia`), Lao phổi (`tb_chronic_mycobacterial`), Bệnh lý màng phổi (`pleural_disease`), Suy tim (`heart_failure`), Xơ phổi mô kẽ (`ild_fibrotic`), U phổi ác tính (`pulmonary_malignancy`), Hội chứng động mạch chủ cấp (`acute_aortic_syndrome`), Phân xử đa bệnh lý (`cross_disease_arbitration`), Diễn tiến thời gian (`temporal_reasoning`), Duyệt bác sĩ (`doctor_review`), và Sinh báo cáo (`final_report`).

### 4.2. Kết quả Diễn tập Ngoại tuyến M1–M3 (`handoff-smoke`)
Trước khi nối với mô hình trực tuyến, toàn bộ 17 kỹ năng đã được kiểm chứng qua bộ 4 kịch bản ngoại tuyến chuẩn hóa JCS (`rfc8785`) bằng lệnh `./scripts/hermes-local.sh case-v2 handoff-smoke`:
- **`zero-positive`**: Kích hoạt 3 chặng (`evidence-fusion → safety-check → disease-analysis`), 3 lệnh `skill_view`, 6 lượt POST → `OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED`.
- **`one-positive`** (`Cardiomegaly` dương tính): Kích hoạt 4 chặng (`evidence-fusion → cardiomegaly → safety-check → disease-analysis`), 4 lệnh `skill_view`, 8 lượt POST → `OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED`.
- **`multi-positive`**: Kích hoạt 7 chặng, khử trùng lặp kỹ năng khi có nhiều ảnh, 7 lệnh `skill_view`, 14 lượt POST → `OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED`.
- **`unknown-missing`**: Giữ nguyên trạng thái `UNKNOWN` của triệu chứng và `MISSING` của xét nghiệm, chứng minh Agent không tự suy diễn dữ liệu thiếu thành âm tính → `OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED`.

---

## 5. Thuật toán & Luồng Nghiệp vụ Vòng lặp Chẩn đoán Đa bước (2-Turn Workup Loop)

### 5.1. Quy tắc Phát hiện Bất định & Kích hoạt Đề xuất Cận lâm sàng
Sau khi mô hình thị giác **DenseNet121 V4 E2** trả về 14 cặp điểm số $p_i$ và ngưỡng quyết định $\tau_i$ ($i \in \{0, \dots, 13\}$), module [workup_demo.py](file:///Users/ngovanhuy/PBL6/medvision-pbl6/hermes/app/workup_demo.py) đánh giá điều kiện kích hoạt vòng lặp cận lâm sàng theo 2 tiêu chí:

1. **Tiêu chí Sát ngưỡng (*Near-Threshold Margin*):**
   $$\left|p_i - \tau_i\right| \le 0.05$$
   Ví dụ trên ca thực nghiệm `S-61003C87558A`:
   - `Lung Opacity`: $p = 0.591$, $\tau = 0.600 \Rightarrow |0.591 - 0.600| = 0.009 \le 0.05$ (**Sát ngưỡng âm tính**).
   - `Aortic enlargement`: $p = 0.696$, $\tau = 0.677 \Rightarrow |0.696 - 0.677| = 0.019 \le 0.05$ (**Sát ngưỡng dương tính**).
   - `Other lesion`: $p = 0.534$, $\tau = 0.521 \Rightarrow |0.534 - 0.521| = 0.013 \le 0.05$ (**Sát ngưỡng dương tính**).
2. **Tiêu chí Nhãn Hình ảnh Không Đặc hiệu Dương tính (*Nonspecific Positive Finding*):**
   - Khi có ít nhất một nhãn dương tính cần đối chiếu cận lâm sàng để xác định nguyên nhân (như `Infiltration`, `Lung Opacity`, `Consolidation`, `Pleural effusion`, `Pulmonary fibrosis`, `Other lesion`, v.v.).

Khi thỏa mãn điều kiện kích hoạt, hệ thống sinh danh mục **5 dịch vụ cận lâm sàng ứng viên** trong bảng `hermes_demo_requests`:

| Mã dịch vụ | Tên cận lâm sàng | Phân loại | Mục đích hỗ trợ chẩn đoán |
| :--- | :--- | :---: | :--- |
| **`CBC`** | Công thức máu toàn phần | `LAB` | Đánh giá số lượng bạch cầu (`WBC`) và tỷ lệ `Neutrophil` xác định đáp ứng nhiễm trùng cấp. |
| **`CRP`** | Định lượng Protein phản ứng C | `LAB` | Đo mức độ hoạt động viêm hệ thống của tổn thương nhu mô / màng phổi. |
| **`SPUTUM_CULTURE`** | Nuôi cấy đờm tìm vi sinh | `LAB` | Xác định căn nguyên vi khuẩn hoặc loại trừ bội nhiễm đường hô hấp dưới. |
| **`ABG`** | Khí máu động mạch | `LAB` | Đánh giá trao đổi khí ($PaO_2$, $PaCO_2$, pH) và phát hiện sớm suy hô hấp. |
| **`CHEST_CT`** | Chụp cắt lớp vi tính ngực (CT ngực) | `IMAGING` | Khảo sát chi tiết cấu trúc nhu mô phổi, trung thất và khoang màng phổi bằng HRCT. |

### 5.2. Cơ chế Khóa Toàn vẹn Dữ liệu Giữa 2 Lượt (`e2_input_sha256`)
Để đảm bảo tính nhất quán khoa học giữa Lượt 1 và Lượt 2:
- Ở **Lượt 1**, hệ thống tính mã băm chuẩn hóa SHA-256 trên toàn bộ 14 quyết định của mô hình E2 (`e2_input_sha256`) và lưu vào bảng `hermes_demo_workups`.
- Trước khi cho phép chạy **Lượt 2**, Backend tính lại mã băm từ `AIResult` hiện tại của ca khám và đối chiếu với `workup.e2_input_sha256`.
- Nếu dữ liệu AI gốc bị thay đổi hoặc chưa đủ kết quả cho các xét nghiệm đã được bác sĩ phê duyệt (`APPROVED`), yêu cầu Lượt 2 bị từ chối ngay lập tức (`HTTP 409`).
- Khi hợp lệ, payload Lượt 2 gửi tới Hermes bao gồm:
  1. Toàn bộ 14 nhãn/ngưỡng E2 ban đầu.
  2. Mã băm `prior_e2_input_sha256` đã khóa từ Lượt 1.
  3. Danh sách kết quả cận lâm sàng đã được bác sĩ xác nhận (`NORMAL` / `ABNORMAL` / `INCONCLUSIVE`).

---

## 6. Tích hợp Chỉ định Cận lâm sàng vào Hàng đợi Bệnh viện (Clinical Workup Handoff)

Bên cạnh giao diện trình diễn 2 lượt trực tiếp cho bác sĩ (`ADR-0010`), phân hệ Hermes còn được thiết kế sẵn luồng tích hợp sâu vào hệ thống quản lý bệnh viện đa khoa (**Encounter-Centered Hospital Workflow**) theo quyết định kiến trúc **`ADR-0011`** (Migration `0014_hermes_clinical_workup`):

1. **Bác sĩ phê duyệt đề xuất (`POST /api/v1/studies/{study_id}/hermes-workup/approve`):**
   - Bác sĩ chọn tập con các mã dịch vụ từ đề xuất của Hermes (`CBC`, `CRP`, `SPUTUM_CULTURE`, `ABG`, `CHEST_CT`).
2. **Đối chiếu Danh mục Dịch vụ (`ServiceCatalog`) & Phân luồng Tự động:**
   - Hệ thống kiểm tra từng mã trong bảng `service_catalog` của bệnh viện:
     - Các mã `CBC`, `CRP`, `SPUTUM_CULTURE`, `ABG` thuộc nhóm `LAB` $\rightarrow$ Tự động tạo `DiagnosticOrderItem` và `QueueTicket` đẩy về phòng **Xét nghiệm (`LAB_STAFF`)**.
     - Mã `CHEST_CT` thuộc nhóm `IMAGING` $\rightarrow$ Tự động tạo `DiagnosticOrderItem` và `QueueTicket` đẩy về phòng **Chẩn đoán hình ảnh (`IMAGING_STAFF`)**.
   - Kiểm soát truy cập theo vai trò (RBAC) ở tầng Backend đảm bảo nhân viên xét nghiệm không thể xem hoặc nhập kết quả cho mục chẩn đoán hình ảnh và ngược lại.
3. **Đồng bộ Trạng thái Hoàn tất Đa khoa (`RESULTS_VERIFIED_APP`):**
   - Khi tất cả các mục chỉ định trong phiếu đã được kỹ thuật viên chuyên trách nhập kết quả và xác nhận (`verified_by` / `verified_at`), hệ thống tự động chuyển trạng thái Workup sang `RESULTS_VERIFIED_APP`.

---

## 7. Kết quả Thực nghiệm & Kiểm chứng Kỹ thuật

### 7.1. Thực nghiệm trên Ca Khám DICOM Dương tính Thực tế (`S-61003C87558A`)
- **Tệp DICOM đầu vào:** `test_data/dicom/positive/011_POSITIVE_Consolidation_a2d8804d3d08a2afb75dd9e6fbb53010.dcm`.
- **Kết quả phân tích từ mô hình thị giác DenseNet121 V4 E2:**
  - **4 nhãn Dương tính (`POSITIVE`):**
    - `Pulmonary fibrosis` (Xơ phổi): **92.3%** (Ngưỡng: 60.2%)
    - `Pleural effusion` (Tràn dịch màng phổi): **83.7%** (Ngưỡng: 64.5%)
    - `Aortic enlargement` (Giãn động mạch chủ): **69.6%** (Ngưỡng: 67.7% — *Sát ngưỡng*)
    - `Other lesion` (Tổn thương khác): **53.4%** (Ngưỡng: 52.1% — *Sát ngưỡng*)
  - **Nhãn Âm tính Sát ngưỡng (`NEGATIVE` near-threshold):**
    - `Lung Opacity` (Mờ phế trường): **59.1%** (Ngưỡng: 60.0% — *Cách ngưỡng chỉ 0.9%*)

- **Kết quả Suy luận Hermes Lượt 1 (`gpt-6.1-sol` — Trạng thái `REVIEW_REQUIRED`):**
  > - *Theo mô hình chưa được bác sĩ xác nhận:* `Aortic enlargement` 0,696 > 0,677; `Other lesion` 0,534 > 0,521; `Pleural effusion` 0,837 > 0,645; `Pulmonary fibrosis` 0,923 > 0,602 nên `POSITIVE`. Hai nhãn đầu sát ngưỡng; tràn dịch không sát ngưỡng. Điểm không phải xác suất bệnh.
  > - `Infiltration` `NEGATIVE`; `Lung Opacity` `NEGATIVE` sát ngưỡng (0,591 < 0,600); không đủ căn cứ gọi hội chứng thâm nhiễm/đông đặc hay viêm phổi. Gợi ý tràn dịch và biến đổi xơ cần kiểm chứng.
  > - Bác sĩ cần đối chiếu triệu chứng, sinh hiệu và vùng nghi tổn thương trên Viewer/Grad-CAM; công thức máu (`CBC`), `CRP` hỗ trợ đánh giá viêm, vi sinh khi nghi nhiễm để tìm căn nguyên. Thiếu nhãn `No finding`, không suy diễn bình thường.

- **Kết quả Suy luận Hermes Lượt 2 sau khi bổ sung Cận lâm sàng (`CBC: ABNORMAL`, `CRP: ABNORMAL`, `CHEST_CT: ABNORMAL` — Trạng thái `VERIFIED`):**
  > - *AI dương tính:* tràn dịch màng phổi, xơ phổi, giãn động mạch chủ và tổn thương khác; chưa phải chẩn đoán xác định. Bác sĩ cần đối chiếu CT và vùng nghi tổn thương trên Viewer/Grad-CAM.
  > - `CBC`, `CRP`, `CT` được bác sĩ cung cấp là `ABNORMAL`; hỗ trợ củng cố đánh giá tổn thương viêm/màng phổi - nhu mô phối hợp. Đông đặc âm tính; mờ phổi sát ngưỡng nhưng vẫn âm tính, không loại trừ nhiễm trùng.
  > - Cần đối chiếu triệu chứng, `SpO2`, công thức bạch cầu, `CRP` định lượng và báo cáo CT ngực để quyết định điều trị; cân nhắc siêu âm/chọc dò màng phổi theo lâm sàng.

### 7.2. Bảng Tổng hợp Kết quả Kiểm thử Tự động

| Bộ kiểm thử | Phạm vi kiểm tra | Số lượng Test | Kết quả |
| :--- | :--- | :---: | :---: |
| **`hermes.tests.test_web_demo` & `test_live_synthetic_runtime`** | Kiểm tra biên giao thức `P01`/`P06`, xử lý khối `reasoning` của `gpt-6.1-sol`, khóa `parallel_tool_calls: false`, kiểm tra mã băm `e2_input_sha256` Lượt 1 & Lượt 2. | **22 tests** | **100% PASS (OK)** |
| **`hermes-local.sh case-v2 handoff-smoke`** | Diễn tập ngoại tuyến 4 kịch bản Case V2 (`zero-positive`, `one-positive`, `multi-positive`, `unknown-missing`) + chặn `blocked-production`. | **5 scenarios** | **100% PASS (`M3_HANDOFF_SMOKE_COMPLETED`)** |
| **`backend/tests/test_hermes_e2_demo.py`** | Kiểm tra toàn bộ API `/hermes-demo/workup/*`, phê duyệt chỉ định, nhập kết quả, chạy Lượt 2, đặt lại phiên (`reset`) và chế độ wildcard `*`. | **5 tests** | **100% PASS** |
| **`backend/tests/test_hermes_clinical_workup_handoff.py`** | Kiểm tra luồng tạo `DiagnosticOrder`, phân luồng hàng đợi `LAB_STAFF` / `IMAGING_STAFF`, kiểm tra quyền RBAC và trạng thái `RESULTS_VERIFIED_APP`. | **Full suite** | **100% PASS** |
| **`frontend npm run typecheck`** | Kiểm tra kiểu dữ liệu TypeScript cho `HermesE2Demo.tsx`, `AnalysisPanel.tsx`, `ReviewPanel.tsx`, `ClinicalPanel.tsx`. | **Full SPA** | **100% PASS (`tsc --noEmit`)** |

---

## 8. Kịch bản Thuyết trình & Demo Trực tiếp trước Hội đồng (5 Phút)

Bạn có thể sử dụng kịch bản 5 bước sau để trình diễn trực tiếp trên trình duyệt trước Hội đồng chấm đồ án:

1. **Bước 1 — Giới thiệu Bài toán & Kết quả Thị giác E2 (1 phút):**
   - Mở trang Bác sĩ tại ca khám đã chụp DICOM thật (`S-61003C87558A`).
   - Mở **Trình xem ảnh (Viewer)** để Hội đồng quan sát ảnh X-quang gốc cùng lớp phủ bản đồ nhiệt **Grad-CAM** trên 14 nhãn của mô hình `DenseNet121 V4 E2`.
   - Chỉ rõ trên bảng 14 nhãn: có 4 nhãn vượt ngưỡng dương tính (`Xơ phổi 92.3%`, `Tràn dịch màng phổi 83.7%`, `Giãn ĐMC 69.6%`, `Tổn thương khác 53.4%`) và nhãn `Mờ phế trường (59.1%)` nằm sát ngưỡng `60.0%`.
2. **Bước 2 — Kích hoạt Hermes Lượt 1: Phân tích X-quang & Đề xuất Cận lâm sàng (1 phút 15 giây):**
   - Tại khung **Đánh giá Lâm sàng Hermes (Quy trình Chẩn đoán Đa bước — 2 Lượt)**, bấm nút **"Chạy Hermes Lượt 1 (Phân tích X-quang ban đầu)"**.
   - Giải thích cho Hội đồng: Lúc này Backend chỉ gửi đúng 14 cặp điểm số/ngưỡng qua cầu nối Loopback `127.0.0.1:18762` tới Hermes Agent (`gpt-6.1-sol`). Agent bắt buộc gọi công cụ `skill_view` đọc chính sách `NO_FINDING_POLICY.md` trước khi trả về **Báo cáo Lượt 1** bằng tiếng Việt và tự động gợi ý 5 dịch vụ cận lâm sàng (`ABG`, `CBC`, `CHEST_CT`, `CRP`, `SPUTUM_CULTURE`).
3. **Bước 3 — Bác sĩ Phê duyệt Chỉ định & Ghi nhận Kết quả Cận lâm sàng (1 phút):**
   - Tích chọn các cận lâm sàng cần thiết (ví dụ: `CBC — Công thức máu`, `CRP`, `CHEST_CT — CT ngực`) và nhấn **"Xác nhận phê duyệt chỉ định"**.
   - Chọn kết quả tổng hợp (`Bất thường (ABNORMAL)`) cho từng xét nghiệm đã duyệt.
4. **Bước 4 — Kích hoạt Hermes Lượt 2: Tái đánh giá Đa bằng chứng (1 phút):**
   - Nhấn nút **"Chạy Hermes Lượt 2 (Tái đánh giá đa bằng chứng)"**.
   - Chỉ cho Hội đồng thấy: Hệ thống kiểm tra khóa băm SHA-256 của 14 nhãn X-quang khớp với Lượt 1, hợp nhất bằng chứng X-quang + Cận lâm sàng và hiển thị **Báo cáo Lượt 2** màu xanh lá ngay bên dưới Báo cáo Lượt 1.
5. **Bước 5 — Bác sĩ Duyệt 14 Nhãn AI & Ký số Phát hành Báo cáo (45 giây):**
   - Nhấn nút **"Mở khóa Bác sĩ đánh giá (Review) & Ký báo cáo"**.
   - Tại khung **Bác sĩ đánh giá (Review)** bên dưới, nhấn **"Hoàn tất đánh giá"** (hệ thống tự động ghi nhận quyết định cho toàn bộ 14 nhãn AI chỉ trong 1 lần bấm), sau đó nhập kết luận vào khung **Báo cáo / Kết quả**, bấm **"Lưu nháp"** $\rightarrow$ **"Ký duyệt báo cáo"** $\rightarrow$ **"Phát hành cho bệnh nhân"**.

---

## 9. Bộ Câu hỏi & Trả lời Phản biện Dự kiến trước Hội đồng (Q&A Bảo vệ Đồ án)

### Câu hỏi 1: Tại sao nhóm không dùng một mô hình LLM thông thường gọi thẳng từ Backend, mà phải xây dựng kiến trúc Hermes Agent có `skill_view` và đóng băng 17 bộ kỹ năng?
- **Trả lời:**
  > Thưa Hội đồng, trong y tế, nếu gọi LLM tự do chỉ bằng prompt thông thường thì mô hình rất dễ mắc lỗi **"ảo giác y khoa" (hallucination)** — ví dụ khi thấy 14 nhãn bệnh lý đều âm tính (`NEGATIVE`), LLM thông thường sẽ tự kết luận "phổi bệnh nhân hoàn toàn bình thường", trong khi mô hình DenseNet121 chỉ được huấn luyện trên 14 nhãn tổn thương và không có nhãn `No finding`.
  > Do đó, nhóm em đóng băng 17 bộ kỹ năng y khoa (81 tệp tin kiểm định bằng mã băm SHA-256) và kiểm soát ở tầng giao thức (`P01`/`P06`): bắt buộc Hermes phải gọi công cụ nội bộ `skill_view` để đọc tài liệu chính sách `NO_FINDING_POLICY.md` trong mỗi lượt suy luận rồi mới được trả về JSON theo cấu trúc nghiêm ngặt. Nếu mô hình không gọi `skill_view` hoặc tệp kỹ năng bị thay đổi dù chỉ 1 byte, hệ thống sẽ chặn kết quả ngay lập tức.

### Câu hỏi 2: Làm thế nào hệ thống đảm bảo quyền riêng tư của bệnh nhân (PHI) khi kết nối với mô hình `gpt-6.1-sol` bên ngoài?
- **Trả lời:**
  > Thưa Hội đồng, nhóm em áp dụng chính sách **Zero-PHI Wire Policy** (Không truyền thông tin định danh người bệnh qua biên mạng). Trước khi gửi sang Hermes, Backend lọc bỏ hoàn toàn tên tuổi, ngày sinh, số CCCD/BHYT, ghi chú bệnh sử tự do và cả tệp ảnh DICOM gốc. Dữ liệu duy nhất đi sang Hermes chỉ là mảng 14 cặp số học `(class_id, class_name, probability, threshold, positive)` ở Lượt 1 và các mã phân loại xét nghiệm (`CBC: ABNORMAL`) ở Lượt 2. Nhờ vậy, dịch vụ LLM bên ngoài hoàn toàn không thể định danh được ca khám thuộc về bệnh nhân nào.

### Câu hỏi 3: Tại sao phải thiết kế quy trình Hermes thành 2 lượt (Multi-turn Workup Loop) mà không gộp chung vào 1 lượt duy nhất?
- **Trả lời:**
  > Thưa Hội đồng, quy trình 2 lượt mô phỏng đúng thực tế khám chữa bệnh tại bệnh viện:
  > - Khi bệnh nhân vừa chụp X-quang xong (**Lượt 1**), bác sĩ thường chỉ mới có kết quả hình ảnh. Nếu trên phim có các tổn thương không đặc hiệu hoặc có điểm số nằm sát ngưỡng quyết định ($\pm 0.05$), hình ảnh X-quang chưa đủ để khẳng định nguyên nhân (ví dụ phân biệt viêm phổi vi khuẩn với tổn thương không nhiễm trùng).
  > - Khi đó, Hermes Lượt 1 đóng vai trò gợi ý các xét nghiệm cận lâm sàng cần làm thêm (`CBC`, `CRP`, `ABG`, `Cấy đờm`, `CT ngực`).
  > - Quyền quyết định chỉ định thuộc về **Bác sĩ**. Sau khi bác sĩ phê duyệt chỉ định và có kết quả cận lâm sàng, **Lượt 2** mới được kích hoạt để hợp nhất đa bằng chứng (X-quang + Xét nghiệm), giúp kết luận có căn cứ vững chắc và đúng quy trình y khoa.

### Câu hỏi 4: Điểm số `probability` của mô hình DenseNet121 E2 (ví dụ `0.837`) có phải là xác suất bệnh nhân mắc bệnh `83.7%` hay không? Hermes xử lý điểm số này như thế nào?
- **Trả lời:**
  > Thưa Hội đồng, điểm số đầu ra của hàm kích hoạt sigmoid trong DenseNet121 là **điểm phân loại chưa hiệu chuẩn (uncalibrated model score)**, không phải xác suất hiện mắc bệnh thực tế trong quần thể lâm sàng (vì chưa qua bước hiệu chuẩn Platt scaling hay Isotonic regression trên tỷ lệ lưu hành bệnh tại bệnh viện).
  > Chính vì vậy, trong cả tài liệu kỹ năng đóng băng lẫn báo cáo tiếng Việt của Hermes, hệ thống luôn đối chiếu điểm số $p_i$ với ngưỡng tối ưu theo từng lớp $\tau_i$ (per-class threshold) và nhắc nhở bác sĩ rõ ràng: *"Điểm không phải xác suất bệnh; là kết quả sàng lọc của mô hình cần bác sĩ đối chiếu trên Viewer/Grad-CAM"*.

### Câu hỏi 5: Nếu giữa Lượt 1 và Lượt 2 có ai đó thay đổi kết quả AI của ca khám thì sao?
- **Trả lời:**
  > Thưa Hội đồng, thứ nhất là bảng `ai_results` được thiết kế bất biến (immutable). Thứ hai, ngay tại thời điểm hoàn tất Lượt 1, hệ thống tính mã băm mật mã **SHA-256 (`e2_input_sha256`)** trên toàn bộ 14 nhãn/ngưỡng E2 và lưu vào bản ghi `HermesDemoWorkup`. Khi bác sĩ bấm chạy Lượt 2, Backend tính lại mã băm của `AIResult` hiện tại và so sánh với `e2_input_sha256` của Lượt 1. Nếu phát hiện bất kỳ sự sai khác nào, Lượt 2 sẽ bị chặn ngay với lỗi `HTTP 409 Conflict`.

### Câu hỏi 6: Trong quá trình tích hợp thực tế với mô hình `gpt-6.1-sol`, nhóm đã gặp những thách thức kỹ thuật gì và giải quyết ra sao?
- **Trả lời:**
  > Thưa Hội đồng, nhóm đã giải quyết hai bài toán kỹ thuật rất đặc trưng của giao thức OpenAI Responses API thế hệ mới trên `gpt-6.1-sol`:
  > 1. **Xử lý luồng suy luận nội tâm (`Reasoning Stream Items`):** Khi bật chế độ suy luận `reasoning: {"effort": "medium"}`, ở lượt POST thứ 2, mô hình trả về mảng `output` gồm 2 phần tử `["reasoning", "message"]` kèm các sự kiện SSE `response.reasoning_summary_text.delta`. Nhóm đã nâng cấp bộ đối soát `reconcile_synthetic_stream` và `_extract_completed(allow_reasoning=True)` để xác thực toàn vẹn cả chuỗi sự kiện suy luận trước khi trích xuất thông điệp JSON cuối cùng.
  > 2. **Chặn gọi công cụ song song (`Parallel Tool Calls`):** Ở Lượt 2, khi nhận nhiều kết quả xét nghiệm bất thường, mô hình có xu hướng gọi song song nhiều lệnh `skill_view` tới các tài liệu tham chiếu khác nhau. Nhóm đã khóa `parallel_tool_calls: False` ngay ở tầng giao thức Responses API để đảm bảo tính tất định: mỗi lượt suy luận chỉ thực thi đúng 1 lệnh `skill_view` duy nhất trong sandbox.

### Câu hỏi 7: Kết quả của Hermes có thể tự động trở thành báo cáo trả cho bệnh nhân không?
- **Trả lời:**
  > Thưa Hội đồng, **tuyệt đối không**. Theo nguyên tắc kiến trúc của MedVision, kết quả của Hermes chỉ hiển thị trong không gian làm việc của Bác sĩ (`Doctor Workspace`). Để phát hành báo cáo cho bệnh nhân xem trên Cổng bệnh nhân (`Patient Portal`), bác sĩ bắt buộc phải thực hiện bước **Bác sĩ đánh giá (`DoctorReview`)** trên toàn bộ 14 nhãn AI, soạn thảo/chỉnh sửa nội dung trong khung **Báo cáo (`ReportVersion`)**, bấm **Ký duyệt (`SIGN`)** và **Phát hành (`RELEASE`)**. Bệnh nhân chỉ nhìn thấy báo cáo đã được bác sĩ ký và phát hành, hoàn toàn không nhìn thấy điểm số thô của AI hay bản nháp của Hermes.
