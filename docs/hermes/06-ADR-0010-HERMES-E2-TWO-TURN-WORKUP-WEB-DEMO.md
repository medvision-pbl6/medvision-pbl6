# Giai đoạn 5: ADR-0010 & Hướng dẫn Vận hành Vòng lặp Hermes 2 Lượt trên Giao diện Bác sĩ

> **Giai đoạn:** Phase 05 — Two-Turn Vietnamese Diagnostic Workup Loop (`ADR-0010`)  
> **Tài liệu gốc:** `docs/adr/ADR-0010-HERMES-SYNTHETIC-WORKUP-LOOP.md`, `docs/HERMES-E2-SYNTHETIC-WEB-DEMO.md`  

---

## 1. Quyết định Kiến trúc ADR-0010: Vòng tái đánh giá Hermes cho ca E2

**Status:** Accepted for local school demo. Extends ADR-0009.

- **Vấn đề:** Bản demo 1 lượt ở ADR-0009 mới chỉ hiển thị nhận định ban đầu của Hermes từ 14 điểm số X-quang, chưa thể hiện được quyết định chỉ định cận lâm sàng bổ sung của bác sĩ và lượt tái đánh giá thứ hai của Hermes.
- **Giải pháp:**
  - Bổ sung bảng `HermesDemoWorkup` (`hermes_demo_workups`) và `HermesDemoRequest` (`hermes_demo_requests`) qua Migration `0013_hermes_demo_workup`.
  - **Lượt 1:** Hermes nhận 14 điểm số/ngưỡng E2, gọi công cụ `skill_view` đọc `NO_FINDING_POLICY.md` và trả về nhận định ban đầu bằng tiếng Việt. Một quy tắc xác định các nhãn có điểm số nằm trong khoảng $\pm 0.05$ quanh ngưỡng quyết định hoặc nhãn dương tính không đặc hiệu để gợi ý 5 dịch vụ cận lâm sàng (`CBC`, `CRP`, `SPUTUM_CULTURE`, `ABG`, `CHEST_CT`).
  - **Bác sĩ Phê duyệt & Ghi nhận Kết quả:** Bác sĩ chọn danh mục xét nghiệm cần thực hiện, bấm phê duyệt, sau đó ghi nhận kết quả phân loại (`NORMAL`, `ABNORMAL`, `INCONCLUSIVE`) cho từng xét nghiệm.
  - **Lượt 2:** Khi đủ kết quả, bác sĩ kích hoạt Hermes Lượt 2. Backend kiểm tra mã băm `e2_input_sha256` của 14 nhãn E2 khớp tuyệt đối với Lượt 1, gửi danh sách kết quả cận lâm sàng đã duyệt sang Hermes, và lưu báo cáo tổng hợp Lượt 2 bên dưới báo cáo Lượt 1.

---

## 2. Chi tiết Các API Endpoints của Vòng lặp 2 Lượt

| Phương thức | Đường dẫn API | Mô tả chức năng |
| :--- | :--- | :--- |
| `GET` | `/api/v1/studies/{study_id}/hermes-demo/workup` | Lấy trạng thái phiên đánh giá Hermes 2 lượt, báo cáo Lượt 1, danh sách xét nghiệm đề xuất và báo cáo Lượt 2. |
| `POST` | `/api/v1/studies/{study_id}/hermes-demo` | Khởi chạy Hermes Lượt 1 (Phân tích tổn thương X-quang ban đầu). |
| `POST` | `/api/v1/studies/{study_id}/hermes-demo/workup/approve` | Bác sĩ phê duyệt danh sách mã cận lâm sàng đã chọn (`{ "codes": ["CBC", "CRP"] }`). |
| `POST` | `/api/v1/studies/{study_id}/hermes-demo/workup/results` | Ghi nhận kết quả cho từng mã cận lâm sàng (`{ "code": "CBC", "result": "ABNORMAL" }`). |
| `POST` | `/api/v1/studies/{study_id}/hermes-demo/workup/reassess` | Khởi chạy Hermes Lượt 2 (Chẩn đoán củng cố đa bằng chứng: X-quang + Cận lâm sàng). |
| `POST` | `/api/v1/studies/{study_id}/hermes-demo/workup/reset` | Đặt lại phiên đánh giá 2 lượt về trạng thái ban đầu để trình diễn lại trên cùng ca khám. |

---

## 3. Nội dung Hướng dẫn Vận hành (`docs/HERMES-E2-SYNTHETIC-WEB-DEMO.md`)

### Khởi động dịch vụ

```sh
./scripts/hermes-web-demo.sh start
./scripts/hermes-web-demo.sh status
```

`start` tạo một channel token ngẫu nhiên trong `.runtime/hermes-demo-channel-token` (`0600`), tái tạo backend bằng `compose.hermes-demo.yml` và giữ Hermes HTTP chạy trên `127.0.0.1:18762`. Container gọi host qua `host.docker.internal`. Endpoint của Hermes chỉ có `/health` và `/v1/demo/e2`, đều yêu cầu token.

### Vòng cận lâm sàng 2 lượt

1. **Lượt 1:** Đọc 14 quyết định E2, gọi native `skill_view`, rồi trả strict JSON tiếng Việt. Backend chỉ lưu kết quả nếu có hai `response.completed`, hai wire receipts và một native tool call.
2. **Đề xuất cận lâm sàng:** Kiểm điểm E2 cách ngưỡng quyết định tối đa `0.05` hoặc lớp ảnh không đặc hiệu dương tính, hiển thị danh mục `CBC`, `CRP`, `SPUTUM_CULTURE`, `ABG`, `CHEST_CT` để bác sĩ tích chọn.
3. **Phê duyệt & Nhập kết quả:** Bác sĩ chọn ít nhất một mục, phê duyệt (`APPROVED`/`DECLINED`), sau đó chọn nhãn kết quả `NORMAL` (Bình thường), `ABNORMAL` (Bất thường) hoặc `INCONCLUSIVE` (Chưa rõ ràng).
4. **Lượt 2:** Khi đủ nhãn, bác sĩ bấm chạy Lượt 2. Backend kiểm tra E2 đầu vào vẫn khớp digest của Lượt 1 và gửi mã/nhãn tổng hợp cùng digest trước đó tới Hermes để nhận báo cáo chẩn đoán củng cố đa bằng chứng.

### Lệnh kiểm thử tự động (không tốn lượt gọi LLM)

```sh
.runtime/hermes-venv/bin/python -m unittest hermes.tests.test_web_demo hermes.tests.test_live_synthetic_runtime -q
docker compose exec -T backend pytest tests/test_hermes_e2_demo.py -q
docker compose exec -T frontend npm run typecheck
```
