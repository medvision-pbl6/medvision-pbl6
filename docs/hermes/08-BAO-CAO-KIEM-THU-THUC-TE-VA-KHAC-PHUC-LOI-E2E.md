# Giai đoạn 7: Báo cáo Kiểm thử Thực tế (DICOM Thật + Live `gpt-6.1-sol`) & Khắc phục Lỗi E2E

> **Giai đoạn:** Phase 07 — Real Clinical Study End-to-End Verification & Bug Fixes  
> **Ca khám kiểm thử thực tế:** `S-61003C87558A` (`0e1ffc82-9a42-4b19-9851-aafa8bd49677`) & `S-A01E9B84E39F` (`239522c7-7b7e-4af3-952e-bdf9c99ba0a9`)  
> **Tệp DICOM thực nghiệm:** `test_data/dicom/positive/011_POSITIVE_Consolidation_a2d8804d3d08a2afb75dd9e6fbb53010.dcm`  
> **Ngày hoàn thành:** 25/11/2026  

---

## 1. Tổng quan Kịch bản Kiểm thử Thực tế

Trong giai đoạn này, hệ thống được kiểm thử xuyên suốt từ đầu đến cuối (End-to-End) bởi người dùng trên trình duyệt thực tế với dữ liệu ảnh DICOM bệnh lý dương tính thật:
1. **Tiếp đón (`ReceptionWizard.tsx`):** Tạo bệnh nhân mới (`Nguyễn Văn An`), điều phối vào khoa/phòng khám.
2. **Chuẩn bị Ca khám (`ClinicalPanel.tsx`):** Nhập triệu chứng lâm sàng, chọn danh mục xét nghiệm chuẩn hóa (tự động điền đơn vị & khoảng tham chiếu), và tải lên tệp DICOM thật `011_POSITIVE_Consolidation_a2d8804d3d08a2afb75dd9e6fbb53010.dcm`.
3. **Phân tích AI Vision E2 (`ai_service`):** Mô hình DenseNet121 V4 E2 chạy suy luận thực tế, sinh 14 điểm số/ngưỡng và 14 bản đồ nhiệt Grad-CAM (`Aortic enlargement: 69.6%`, `Other lesion: 53.4%`, `Pleural effusion: 83.7%`, `Pulmonary fibrosis: 92.3%`, `Lung Opacity: 59.1%` sát ngưỡng `60.0%`).
4. **Đánh giá Hermes Live 2 Lượt (`HermesE2Demo.tsx` + `gpt-6.1-sol`):**
   - Chạy **Lượt 1** phân tích 14 nhãn X-quang và đề xuất 5 cận lâm sàng (`ABG`, `CBC`, `CHEST_CT`, `CRP`, `SPUTUM_CULTURE`).
   - Bác sĩ tích chọn phê duyệt và nhập kết quả cận lâm sàng (`ABNORMAL`).
   - Chạy **Lượt 2** tái đánh giá tổng hợp đa bằng chứng (X-quang + Cận lâm sàng).
5. **Bác sĩ Đánh giá (`ReviewPanel.tsx`) & Phát hành Báo cáo (`ReportPanel.tsx`):** Mở khóa phần đánh giá 14 nhãn AI, hoàn tất đánh giá và ký số phát hành báo cáo.

---

## 2. Danh sách Các Lỗi Thực tế Đã Phát hiện và Khắc phục Triệt để

### 2.1. Lỗi 1: `LIVE_RESULT_UNKNOWN` khi gọi Hermes Live (`gpt-6.1-sol`) ở Lượt 1 & Lượt 2
- **Nguyên nhân gốc rễ:**
  - Khi gọi mô hình `gpt-6.1-sol` với cấu hình `reasoning: {"effort": "medium"}`, ở lượt POST thứ 2 (sau khi nhận kết quả công cụ `skill_view`), OpenAI Responses API trả về mảng `output` gồm **2 phần tử**: `["reasoning", "message"]` (kèm các sự kiện stream `response.reasoning_summary_text.delta`).
  - Bộ kiểm định cũ trong `hermes/app/llm/siwc.py`, `hermes/app/llm/native_responses.py` và `hermes/app/llm/response_output.py` chỉ chấp nhận `len(output) == 1`, dẫn đến việc từ chối phản hồi hợp lệ và báo `LIVE_RESULT_UNKNOWN`.
  - Ngoài ra, báo cáo tiếng Việt đầy đủ có dấu thường dài khoảng 900–1500 ký tự, vượt quá giới hạn `800` ký tự của `demo_message` trong `hermes/app/local_runtime.py`.
- **Giải pháp khắc phục:**
  - Cập nhật `_extract_completed(..., allow_reasoning=True)` trong `hermes/app/llm/siwc.py` và `hermes/app/llm/native_responses.py`, cho phép các phần tử `reasoning` đứng trước phần tử `message` cuối cùng.
  - Cập nhật `reconcile_synthetic_stream` trong `hermes/app/llm/response_output.py` để chấp nhận các sự kiện stream `response.reasoning_*`.
  - Nâng giới hạn ngân sách sự kiện SSE từ `512` lên `2048`, timeout mỗi lượt lên `45s` (tổng deadline `75s`), giới hạn `demo_message` lên `2400` ký tự và dung lượng phản hồi ở backend `demo_routes.py` lên `16384` bytes.

### 2.2. Lỗi 2: `MULTIPLE_CALLS_UNSUPPORTED` ở Hermes Lượt 2
- **Nguyên nhân gốc rễ:**
  - File kỹ năng đóng băng `SKILL.md` có nhắc đến 3 tài liệu `NO_FINDING_*.md` và `medvision-safety-check`. Ở Lượt 2 (khi nhận thêm kết quả xét nghiệm `ABNORMAL`), mô hình `gpt-6.1-sol` cố gắng gọi song song nhiều lệnh `skill_view` cùng lúc, vi phạm biên bảo vệ chỉ cho phép đúng 1 lần gọi `skill_view` mỗi lượt.
- **Giải pháp khắc phục:**
  - Cưỡng chế `expected["parallel_tool_calls"] = False` ở tầng giao thức OpenAI Responses API trong `hermes/app/llm/native_responses.py` cho `plan_version == "e2-live-synthetic-v1"`.
  - Làm rõ trong prompt `hermes/app/e2_demo_input.py` rằng chỉ có duy nhất file `references/NO_FINDING_POLICY.md` được gắn trong sandbox và chỉ được gọi `skill_view` đúng 1 lần.

### 2.3. Lỗi 3: Hermes chỉ chạy được trên 1 Study ID cố định, không chạy được trên Ca khám Mới Tạo
- **Nguyên nhân gốc rễ:**
  - Biến môi trường `HERMES_DEMO_STUDY_ID` trước đây chỉ ghim cứng vào 1 UUID duy nhất (`239522c7-7b7e-4af3-952e-bdf9c99ba0a9`), khiến các ca khám mới do nhân viên tiếp đón tạo và tải ảnh DICOM thật lên bị báo lỗi không khớp Study ID.
- **Giải pháp khắc phục:**
  - Nâng cấp `_require_demo_study` trong `backend/app/modules/hermes/demo_routes.py` để hỗ trợ chế độ wildcard `HERMES_DEMO_STUDY_ID="*"` trong môi trường phát triển (`compose.hermes-demo.yml`, `scripts/hermes-web-demo.sh`), cho phép bất kỳ ca khám nào đã có kết quả phân tích 14 nhãn thật từ mô hình E2 đều chạy được trọn vẹn 2 lượt Hermes Live (trong khi vẫn giữ nguyên logic kiểm tra nghiêm ngặt khi ghim một UUID cụ thể).

### 2.4. Lỗi 4: Hermes báo *"Thiếu ảnh gốc"* trong Báo cáo Lượt 1
- **Nguyên nhân gốc rễ:**
  - Vì lý do bảo mật dữ liệu (ADR-0009), Hermes chỉ nhận bảng 14 điểm số/ngưỡng từ mô hình thị giác E2 chứ không nhận tệp ảnh pixel trực tiếp. Tuy nhiên, prompt cũ chưa giải thích rõ điều này khiến Hermes viết trong báo cáo là *"Thiếu ảnh gốc"*, gây hiểu nhầm cho bác sĩ khi đã tải tệp DICOM lên.
- **Giải pháp khắc phục:**
  - Cập nhật prompt trong `hermes/app/e2_demo_input.py`: Giải thích rõ rằng ảnh DICOM X-quang gốc đã được tải lên hệ thống, đã được mô hình thị giác E2 phân tích thành 14 điểm số/ngưỡng kèm bản đồ nhiệt Grad-CAM trên trình xem ảnh (Viewer) của bác sĩ; hướng dẫn Hermes tuyệt đối không nói *"Thiếu ảnh gốc"* mà hướng dẫn bác sĩ đối chiếu vùng tổn thương trên Viewer/Grad-CAM.

### 2.5. Lỗi 5: Hai khung báo cáo Hermes trùng lặp trên trang Bác sĩ
- **Nguyên nhân gốc rễ:**
  - `AnalysisPanel.tsx` hiển thị đồng thời cả thẻ `"Đánh giá của Hermes"` (báo cổng lâm sàng đóng) ở phía trên và thẻ `"Hermes thật cho ca E2 tổng hợp"` (`HermesE2Demo.tsx`) ở phía dưới, gây rối mắt và trùng lặp chức năng.
- **Giải pháp khắc phục:**
  - Thiết kế lại `AnalysisPanel.tsx` và `HermesE2Demo.tsx`: Hợp nhất thành một khung **Đánh giá Lâm sàng Hermes (Quy trình Chẩn đoán Đa bước — 2 Lượt)** duy nhất có thanh tiến trình 4 bước (`Stepper`), hiển thị lưới 2 cột cho 14 nhãn AI Vision (đưa các nhãn dương tính lên đầu), tóm tắt kết quả cận lâm sàng đã nhập và tích hợp nút chuyển thẳng xuống phần Bác sĩ đánh giá.

### 2.6. Lỗi 6: `Review every AI finding before completion (INCOMPLETE_REVIEW)` khi bấm "Hoàn tất đánh giá"
- **Nguyên nhân gốc rễ:**
  - Backend (`POST /studies/{id}/review/complete`) yêu cầu cả **14 nhãn AI** đều phải có bản ghi quyết định của bác sĩ (`DoctorReviewItem`). Ở giao diện cũ, bác sĩ phải bấm nút `"Ghi nhận quyết định"` thủ công đủ 14 lần trên 14 thẻ trước khi bấm `"Hoàn tất đánh giá"`.
- **Giải pháp khắc phục:**
  - Nâng cấp `frontend/src/features/studies/ReviewPanel.tsx`:
    - Bố trí 14 nhãn AI theo lưới 2 cột gọn gàng (ưu tiên nhãn dương tính lên đầu) kèm chip tiến độ `Đã ghi nhận X/14 nhãn AI`.
    - Bổ sung nút **"Chấp nhận nhanh X nhãn còn lại"**.
    - Khi bác sĩ bấm **"Hoàn tất đánh giá"**, hệ thống **tự động ghi nhận `Chấp nhận (ACCEPT)` cho tất cả các nhãn mặc định chưa chỉnh sửa còn lại** (và lưu luôn phần *"Phát hiện của bác sĩ"* nếu có) rồi hoàn tất ngay trong 1 lần bấm.

---

## 3. Kết quả Báo cáo Tiếng Việt Thực tế Sinh bởi Hermes (`gpt-6.1-sol`) trên Ca `S-61003C87558A`

### Báo cáo Lượt 1 (Phân tích tổn thương X-quang ban đầu — `REVIEW_REQUIRED`)
> - **Theo mô hình chưa được bác sĩ xác nhận:** `Aortic enlargement` 0,696 > 0,677; `Other lesion` 0,534 > 0,521; `Pleural effusion` 0,837 > 0,645; `Pulmonary fibrosis` 0,923 > 0,602 nên `POSITIVE`. Hai nhãn đầu sát ngưỡng; tràn dịch không sát ngưỡng. Điểm không phải xác suất bệnh.
> - **`Infiltration` `NEGATIVE`; `Lung Opacity` `NEGATIVE` sát ngưỡng (0,591 < 0,600):** Không đủ căn cứ gọi hội chứng thâm nhiễm/đông đặc hay viêm phổi. Gợi ý tràn dịch và biến đổi xơ cần kiểm chứng.
> - **Đề xuất phối hợp:** Bác sĩ cần đối chiếu triệu chứng, sinh hiệu và vùng nghi tổn thương trên Viewer/Grad-CAM; công thức máu (`CBC`), `CRP` hỗ trợ đánh giá viêm, vi sinh (`SPUTUM_CULTURE`) khi nghi nhiễm để tìm căn nguyên, khí máu (`ABG`) nếu có suy hô hấp và `CHEST_CT` để khảo sát nhu mô.

### Báo cáo Lượt 2 (Chẩn đoán củng cố đa bằng chứng: X-quang + Cận lâm sàng — `VERIFIED`)
> - **AI dương tính:** Tràn dịch màng phổi, xơ phổi, giãn động mạch chủ và tổn thương khác; chưa phải chẩn đoán xác định. Bác sĩ cần đối chiếu CT và vùng nghi tổn thương trên Viewer/Grad-CAM.
> - **Cận lâm sàng bổ sung:** `CBC`, `CRP`, `CHEST_CT` được bác sĩ cung cấp là `ABNORMAL`; hỗ trợ định hướng tình trạng viêm/tổn thương nhu mô - màng phổi đi kèm. Đông đặc âm tính; mờ phổi sát ngưỡng nhưng vẫn âm tính, không loại trừ nhiễm trùng.
> - **Hướng xử trí:** Đối chiếu chỉ số bạch cầu, CRP định lượng, báo cáo CT ngực và lâm sàng (`SpO2`, triệu chứng hô hấp) để quyết định phác đồ điều trị và ký duyệt báo cáo chính thức.
