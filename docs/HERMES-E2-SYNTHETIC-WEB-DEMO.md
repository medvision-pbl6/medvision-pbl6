# Hermes live trong trang bác sĩ của ca E2 tổng hợp

Phạm vi: **một ca được tạo bởi `backend/scripts/verify_e2_web_workflow.py`**, tài khoản SIWC Plus cá nhân của owner trên Mac, và tối đa hai lượt Hermes Agent riêng biệt sau thao tác xác nhận của bác sĩ. Mỗi lượt có tối đa hai Responses POST. Thông điệp và lựa chọn demo được ghi trong hai bảng riêng `hermes_demo_workups` / `hermes_demo_requests`, không ghi vào `HermesAssessment`, Case V2, báo cáo ký hay cổng bệnh nhân.

## Khởi động

Yêu cầu `./scripts/hermes-local.sh doctor` đạt `READY_OFFLINE`, dịch vụ E2/backend/frontend hoạt động, và phiên SIWC đã lưu trả `CONNECTED` hoặc `REFRESH_DUE` khi `./scripts/hermes-local.sh auth status` chạy trên máy owner. `REFRESH_DUE` sẽ thử refresh trước inference; nếu cần đăng nhập lại, dùng luồng `auth connect --storage-file` có consent riêng. Script web demo không tự mở OAuth.

File `.runtime/e2-web-workflow/api.json` phải là chứng cứ của một lần `docker compose exec -T backend python -m scripts.verify_e2_web_workflow` đã hoàn tất, có `E2_WEB_WORKFLOW_PASS`, 14 findings/heatmaps, `hermes_mode=clinical_gate_blocked` và study ID của ca tổng hợp. Có thể tạo file bằng cách lưu **dòng JSON cuối** của lệnh trên vào đường dẫn đó; không đưa `.env` hay token vào file.

```sh
./scripts/hermes-web-demo.sh start
./scripts/hermes-web-demo.sh status
```

`start` tạo một channel token ngẫu nhiên trong `.runtime/hermes-demo-channel-token` (0600), chỉ tái tạo backend bằng `compose.hermes-demo.yml` và giữ Hermes HTTP chạy **chỉ trên 127.0.0.1:18762** trong Terminal đó. Giữ Terminal mở khi trình diễn; nếu dịch vụ đã chạy, lệnh sử dụng lại. Container gọi host qua `host.docker.internal`. Token chỉ ở Hermes host process và backend; không đi tới frontend. Endpoint của Hermes chỉ có `/health` và `/v1/demo/e2`, đều yêu cầu token. Không có file server. `HERMES_PROVIDER=mock` trong workflow chính vẫn giữ nguyên.

Mở URL `http://localhost:5173/doctor/studies/<study_id>` từ output của `start`, đăng nhập vai trò bác sĩ. Dưới phần đánh giá Hermes thông thường có thẻ **Hermes thật cho ca E2 tổng hợp**. Bấm nút và xác nhận trong trình duyệt để gửi một lượt; mỗi lượt tối đa hai POST, không retry, `store:false`, `stream:true`, model `gpt-6.1-sol`. Nếu phiên SIWC hết hạn và không thể refresh, UI báo mã chặn; không tự mở trình duyệt OAuth.

## Vòng cận lâm sàng demo

1. Lượt Hermes thứ nhất đọc 14 quyết định E2, gọi native `skill_view`, rồi trả strict JSON. Backend chỉ lưu kết quả nếu có hai `response.completed`, hai wire receipts và một native tool call. Doctor page hiện thông điệp lượt 1 và cờ uncertainty.
2. Quy tắc demo kiểm điểm E2 cách ngưỡng quyết định tối đa 0,05 hoặc lớp ảnh không đặc hiệu dương tính. Nếu có trigger, hệ thống hiển thị **ví dụ** CBC, CRP, cấy đờm, khí máu, CT ngực. Đây là danh mục để bác sĩ chọn trong demo, không phải chỉ định y khoa. Nếu không có trigger, không có bước chỉ định.
3. Bác sĩ chọn ít nhất một mục và xác nhận. Hệ thống lưu `APPROVED`/`DECLINED`, sau đó bác sĩ nhập một **nhãn kết quả tổng hợp** `NORMAL`, `ABNORMAL` hoặc `INCONCLUSIVE` cho mỗi mục được chọn. Không nhập giá trị xét nghiệm thật hoặc dữ liệu bệnh nhân.
4. Khi đủ nhãn, bác sĩ xác nhận lượt 2. Backend khóa bản ghi, kiểm E2 đầu vào vẫn khớp digest của lượt 1 và gửi chỉ mã/nhãn tổng hợp cùng digest trước đó tới Hermes. Nếu Hermes vượt đủ guard, thông điệp lượt 2 được lưu và hiện bên dưới lượt 1. Nếu bị chặn, trạng thái vẫn `RESULTS_READY`; UI hiện mã lỗi, không tự thử lại.

API cho ca demo: `GET /api/v1/studies/{id}/hermes-demo/workup`, `POST .../workup/approve` với `{ "codes": ["CBC"] }`, `POST .../workup/results` với `{ "code": "CBC", "result": "INCONCLUSIVE" }`, và `POST .../workup/reassess` với `{ "idempotency_key": "<UUID>" }`. Các route yêu cầu vai trò bác sĩ và chỉ bật cho study ID tổng hợp đã pin. Migration `0013_hermes_demo_workup` thêm hai bảng demo; chạy Alembic theo quy trình triển khai trước khi dùng UI mới.

## Dữ liệu, chứng cứ và giới hạn

Backend chỉ bật endpoint cho **study ID chính xác** trong chứng cứ demo, description `SYNTHETIC E2 WEB TEST`, bệnh nhân seed `DEMO-P001`, E2 checkpoint/version đã pin và 14 findings theo canonical order. Chỉ `class_id`, tên lớp canonical, điểm, ngưỡng và quyết định E2 được gửi tới Hermes. Không gửi tên/ID bệnh nhân, DICOM, ảnh, ghi chú hay dữ liệu lâm sàng. Hermes kiểm schema lần nữa, đối chiếu frozen `medvision-evidence-fusion/SKILL.md` và `NO_FINDING_POLICY.md`, gọi native `skill_view` qua full pinned Agent và kiểm hai serialized Responses request, hai terminal `response.completed`, một native dispatch, strict final JSON. UI chỉ hiện message sau khi các bộ đếm và guard cùng đạt.

Đây là **một stage evidence-fusion cho ca học tập ở mỗi lượt**, chưa phải 17-skill clinical Case V2 pipeline. E2 scores là điểm mô hình, không phải xác suất bệnh; các nhãn xét nghiệm là dữ liệu tổng hợp, không có đơn xét nghiệm bệnh viện được tạo. Hermes được nhắc không đưa ra chẩn đoán xác định. Hermes có thể trả lời không đạt schema hoặc không gọi tool, khi đó lượt dừng an toàn. Plus có hạn mức. Hai clinical provider gates, doctor review/sign/release và quyền dùng dữ liệu bệnh nhân không thay đổi. Không dùng đường demo cho ca thật.

Lệnh kiểm không gửi LLM:

```sh
.runtime/hermes-venv/bin/python -m unittest hermes.tests.test_web_demo hermes.tests.test_live_synthetic_runtime -q
docker compose exec -T backend pytest tests/test_hermes_e2_demo.py -q
docker compose exec -T frontend npm run typecheck
```
