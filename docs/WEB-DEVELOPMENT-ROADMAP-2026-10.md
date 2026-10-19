# MedVision Web development roadmap — 2026-10

## Tiến độ 2026-10-19

Slice Public Homepage và Dynamic Public Content đã được triển khai:

- `/` là trang thông tin bệnh viện responsive, có fallback rõ khi chưa cấu hình dữ liệu;
- thông tin bệnh viện, chuyên khoa đang hoạt động, tin tức và thông báo lấy từ backend;
- Admin quản lý tại `/admin/public-content`, hỗ trợ draft, publish, unpublish và archive;
- thông báo bắt buộc có thời hạn; nội dung hết hạn không xuất hiện ở public API;
- public projection không trả actor ID hoặc dữ liệu lâm sàng;
- backend chỉ nhận plain text và React không dùng HTML injection;
- migration `0011_public_content` cùng test RBAC/lifecycle/XSS đã được thêm mới.

Kết quả: 32 pytest, Ruff, mypy, frontend typecheck/build PASS. Browser automation chưa
chụp được các viewport do Windows helper không khởi tạo; cần chạy manual visual pass theo
[Public content management](PUBLIC-CONTENT-MANAGEMENT.md) trước khi coi phần visual QA
đã hoàn tất.

## Mục tiêu rà soát

Tài liệu này đối chiếu source hiện tại tại `bda35c1`, Hospital Workflow V2 và
Hermes M1–M3 handoff. Mục tiêu là chọn phần Web/Backend có giá trị tiếp theo mà
không thay đổi kiến trúc, không sửa 17 frozen Hermes skills và không biến dữ
liệu demo thành dữ liệu lâm sàng.

## Những phần đã có

- Workflow theo `Patient -> Encounter` từ tiếp nhận, hàng đợi, khám, cận lâm
  sàng, tái khám, chẩn đoán, điều trị, thanh toán, cấp thuốc và nhập viện.
- DICOM viewer, DenseNet121 cho X-quang ngực, Grad-CAM, Doctor Review và báo cáo
  ký/phát hành vẫn tách biệt.
- Phân quyền cho các role vận hành, patient guidance, public queue, audit và
  thông báo polling.
- Hermes Study workflow cũ có `HermesRun`/`HermesAssessment`, nhưng provider đang
  là development mock hoặc HTTP provider gate chưa được duyệt.
- Hermes M1–M3 đã cung cấp contract 1.0, hai JSON Schema và bốn fixture synthetic.

## Khoảng trống ưu tiên

### P0 — Hermes M1–M3 synthetic demo trên Web

Đây là phần mới đã có contract nhưng chưa được nối vào Web.

1. Thêm backend module demo-only, chỉ hoạt động trong `APP_ENV=development`.
2. Backend nhận fixture `zero-positive`, `one-positive`, `multi-positive` hoặc
   `unknown-missing`, gọi adapter local M3 với timeout và giới hạn output.
3. Không nhận Patient/Encounter/Study ID thật và không đọc PHI.
4. Không ghi response vào `AIResult`, `EvidenceSet`, `HermesRun`, Doctor Review
   hoặc Report của luồng lâm sàng.
5. Trả response đúng contract 1.0 và phân biệt rõ:
   `SYNTHETIC_PLAN_READY`, `OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED`, `BLOCKED`,
   `INVALID` và lỗi runtime.
6. Sinh TypeScript types/validator từ hai JSON Schema đã bàn giao; không tạo một
   schema song song bằng tay.
7. Thêm trang dành cho Admin/Developer để chọn fixture và hiển thị:
   - watermark `SYNTHETIC — DEMO ONLY — NOT FOR CLINICAL USE`;
   - selected/excluded skills;
   - tiến độ từng stage;
   - finding của từng ảnh và image/result provenance;
   - section availability `PRESENT`, `UNKNOWN`, `MISSING`;
   - canonical status, blockers, hashes và bộ đếm mock transport.
8. `BLOCKED` là một kết quả nghiệp vụ hợp lệ, không được hiển thị như inference
   thành công. `INVALID` và runtime error có thông báo riêng, chỉ retry thủ công.

Điều kiện bắt đầu: bootstrap phải đạt `READY_OFFLINE` và smoke phải đạt
`M3_HANDOFF_SMOKE_COMPLETED` cho cả bốn fixture. Hiện việc này bị chặn vì lock
pin Python 3.11.15 trong khi registry của `uv 0.9.30` chỉ cung cấp 3.11.14 trên
Windows/Linux.

### P1 — Chỉnh sửa và ngoại lệ trong vận hành

Happy path đã có, nhưng các tình huống thực tế sau chưa có API/UI hoàn chỉnh:

- hủy encounter hoặc diagnostic order có lý do và audit;
- sửa/hủy hóa đơn trước thanh toán, void/refund sau thanh toán theo quyền;
- thuốc hết hàng, cấp thiếu, thay thế thuốc có xác nhận bác sĩ/dược sĩ;
- phiên bản hóa chẩn đoán, đơn thuốc và hướng dẫn chăm sóc thay vì chỉ tạo bản
  tiếp theo không có màn hình so sánh;
- từ chối nhập viện, hủy yêu cầu giường và xử lý bệnh nhân rời viện trước khi
  hoàn tất;
- cảnh báo dị ứng và tương tác ở mức dữ liệu được cấu hình, không tự tạo tư vấn
  y khoa từ AI.

Các transition phải do backend kiểm soát, yêu cầu lý do, ghi audit và có test
cho thao tác lặp, sai role và trạng thái không hợp lệ.

### P1 — Danh mục thuốc và tồn kho tối thiểu

Prescription hiện cho phép nhập nhiều dòng nhưng vẫn là text tự do. Có thể thêm:

- medication catalog: mã, tên, hàm lượng, dạng bào chế, đường dùng, trạng thái;
- tìm kiếm/chọn thuốc nhưng bác sĩ phải tự xác nhận mọi dòng;
- tồn kho theo kho/quầy, lô và hạn dùng ở mức quản lý vận hành;
- pharmacy reservation sau thanh toán và trạng thái thiếu thuốc;
- không để hệ thống hoặc Hermes tự áp dụng thuốc.

Đây là một module nghiệp vụ mới nên cần migration mới và giữ boundary riêng,
không nhét logic tồn kho vào `hospital/care_routes.py`.

### P1 — Hoàn thiện UI và i18n

- Nhiều màn hình Hospital còn hard-code tiếng Việt, nên nút đổi VI/EN chưa dịch
  toàn bộ nội dung.
- Admin vẫn hiển thị raw enum như room type và service category.
- Navigation mobile đang dùng danh sách nút ngang; cần drawer/menu rõ ràng cho
  màn hình nhỏ.
- Doctor Encounter vẫn là một trang dài. Nên chia thành các section/tab với
  progress header và giữ draft khi chuyển section.
- Chuẩn hóa error code backend thành thông báo VI/EN thay vì hiển thị trực tiếp
  `Error.message`.
- Kiểm tra bàn phím, focus, zoom 200%, kích thước control và empty/loading state
  cho mọi role.

### P2 — Hiệu năng và khả năng vận hành

- Tách lazy chunk cho các workspace role và phần DICOM/AI để giảm main bundle.
- Thêm bộ lọc, phân trang và export đã loại PHI cho audit/job dashboard.
- Hiển thị correlation/request ID cho lỗi tích hợp để hỗ trợ tra log.
- Thêm dashboard cho queue wait time, số lượt quá hạn và provider health; không
  dùng Redis làm nguồn dữ liệu nghiệp vụ.
- Chuyển polling sang cơ chế đẩy chỉ khi có yêu cầu tải thực tế; backend vẫn là
  nguồn sự thật.

### P2 — Tích hợp ngoài hệ thống

Các phần sau chỉ triển khai khi có nhà cung cấp và quyền sử dụng rõ ràng:

- tra cứu BHYT từ CCCD;
- lịch hẹn và nhắc lịch;
- cổng thanh toán;
- SMS/email/Zalo notification;
- hệ thống kho hoặc HIS/LIS/PACS bên ngoài.

Không mô phỏng các tích hợp này như dịch vụ thật trong giao diện production.

## Thứ tự triển khai đề xuất

1. Bên Hermes sửa bootstrap reproducible và bàn giao smoke PASS.
2. Implement Hermes demo backend boundary và contract tests.
3. Sinh frontend types, tạo trang Hermes Synthetic Demo và test bốn fixture.
4. Hoàn thiện i18n/error mapping/Doctor Encounter navigation.
5. Thiết kế ADR/domain cho medication catalog và pharmacy exceptions.
6. Bổ sung cancellation/payment correction theo từng vertical slice.
7. Tối ưu bundle và bổ sung observability.

## Acceptance cho slice tiếp theo

Slice Hermes demo chỉ hoàn thành khi:

- bốn fixture hiển thị đúng stages và provenance;
- watermark luôn xuất hiện và `clinical_use_allowed` luôn là `false`;
- `BLOCKED`, `INVALID` và runtime error có UI riêng;
- không có bản ghi clinical/immutable nào được tạo từ mock;
- provider gates hiện tại vẫn đóng;
- pytest, Ruff, mypy, frontend typecheck/build và browser test đều PASS.

