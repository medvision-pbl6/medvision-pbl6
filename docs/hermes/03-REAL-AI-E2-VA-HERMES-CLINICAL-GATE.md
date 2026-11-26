# Giai đoạn 3: Tích hợp AI Vision E2 Thật & Cổng An toàn Lâm sàng của Hermes

> **Giai đoạn:** Phase 03 — Real AI Integration (`DenseNet121 V4 E2`) & Hermes Clinical Gate  
> **Tài liệu gốc:** `docs/REAL-HERMES-INTEGRATION.md`, `docs/REAL-AI-INTEGRATION.md`  

---

## 1. Bối cảnh Kỹ thuật

Khi dự án tích hợp mô hình thị giác máy tính thực tế **DenseNet121 V4 E2** (`v4-e2-beta099-best-epoch-11`, dự đoán 14 bệnh lý lồng ngực kèm 14 bản đồ nhiệt Grad-CAM `384x384` với `AI_PROVIDER=http`), hệ thống cần đảm bảo ranh giới an toàn y khoa rõ ràng:
- Không được phép dùng bộ sinh văn bản giả lập (`HERMES_PROVIDER=mock`) để tạo ra báo cáo lâm sàng giả trên kết quả phân tích ảnh X-quang thật (`AIResult.is_mock = false`).
- Đồng thời không được phép tự động gửi dữ liệu bệnh nhân thật sang dịch vụ LLM bên ngoài khi chưa có phê duyệt nhà cung cấp lâm sàng.

---

## 2. Cơ chế Hoạt động của Hermes Clinical Gate

1. **Chặn gọi Hermes giả lập trên kết quả AI thật:**
   - Khi một ca khám có kết quả AI mới nhất là kết quả thật (`is_mock=false`), bất kỳ yêu cầu nào gọi `POST /api/v1/studies/{id}/hermes-runs` đều nhận phản hồi HTTP `409 Conflict` với mã lỗi:
     `HERMES_CLINICAL_PROVIDER_NOT_APPROVED`
   - Hệ thống không tạo bản ghi `HermesRun` hay `HermesAssessment` giả cho ca khám đó.
   - Nếu có tác vụ Celery cũ đang xếp hàng liên kết với một `AIResult` thật, worker cũng sẽ chặn lại với cùng mã lỗi trước khi đóng gói hay gửi dữ liệu lâm sàng đi.
2. **Chuyển tiếp mượt mà sang Bác sĩ Đánh giá Độc lập:**
   - Ca khám giữ trạng thái `AI_COMPLETED`.
   - Giao diện Bác sĩ hiển thị thông báo rõ ràng về cổng an toàn lâm sàng của Hermes và cung cấp nút **"Đánh giá không cần Hermes"** (`POST /api/v1/studies/{id}/review-without-hermes`) để bác sĩ chuyển trạng thái ca sang `READY_FOR_REVIEW`, trực tiếp duyệt 14 nhãn AI và ký phát hành báo cáo.
3. **Giữ tương thích ngược cho các ca Mock phát triển:**
   - Đối với các ca khám phát triển dùng `AI_PROVIDER=mock` (`is_mock=true`), worker vẫn nạp `AIResult` từ PostgreSQL và gọi bộ giả lập Hermes có gắn nhãn cảnh báo `is_mock=true` rõ ràng trên giao diện.

---

## 3. Nội dung Nguyên bản `docs/REAL-HERMES-INTEGRATION.md`

The local configuration uses `AI_PROVIDER=http` and `HERMES_PROVIDER=mock`. E2 inference is real; Hermes clinical reasoning is not enabled. The development Hermes adapter remains available only for mock AI studies. A study whose latest AIResult has `is_mock=false` receives HTTP 409 `HERMES_CLINICAL_PROVIDER_NOT_APPROVED` when someone requests a Hermes run. No HermesRun or assessment is created by that request. The worker also fails any older queued run linked to a real AIResult with the same code before it builds or sends clinical payload. The study returns to `AI_COMPLETED`, where a doctor can choose independent review.

For development studies with mock AI, the worker loads HermesRun.ai_result_id from PostgreSQL, serializes that AIResult with its provenance and findings, and adds clinical information, symptoms, laboratory values and study ID. It does not call the mock AI adapter to construct Hermes input. Tests cover that development path separately. Existing mock assessments remain marked `is_mock=true`; the change does not rewrite history.

HermesAssessment, DoctorReview and signed ReportVersion remain separate records. Hermes cannot rewrite AIResult. The doctor UI shows the clinical gate for a real AIResult and hides the request button; existing mock assessments keep their visible development warning. Patients receive only the approved, released report.

The HTTP adapter and its `POST /v1/assess` wire contract are placeholders for a separately authorized service; no such clinical Hermes service is wired into Compose. The M1 SIWC Agent turn was proven only on a personal synthetic fixture. M2/M3 stage planning is offline with mock evidence; production EvidenceSet binding and the frozen skill contract conversion are still blocked. Enabling real clinical Hermes needs a verified immutable Case V2 EvidenceSet, a compatible 17-skill execution contract, full P01/P06 binding, approved clinical/data policy, an authorized provider and a service that returns validated non-mock results. Changing `HERMES_PROVIDER` alone cannot satisfy these requirements.
