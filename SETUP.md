# MedVision — Hướng dẫn cài đặt và chạy hệ thống (Local Setup)

Dự án MedVision Web đã hoàn thành giai đoạn MVP. Vui lòng đọc kỹ `AGENTS.md`, `README.md`, `docs/02-TECH-STACK.md` và `docs/03-ARCHITECTURE.md` trước khi chỉnh sửa code. Vui lòng giữ nguyên các phiên bản framework đã được phê duyệt.

## 1. Yêu cầu hệ thống (Prerequisites)

- **Docker Desktop** với Linux containers trên Windows/macOS, hoặc Docker Engine trên Linux.
- **Git** (để clone và quản lý mã nguồn). Không cần cài đặt Python/NodeJS trực tiếp trên máy host vì mọi thứ đã chạy trong Docker. (Lưu ý: script test tự động bằng Chrome sẽ cần Node24 và trình duyệt Chrome).
- Các port (cổng) cần được để trống trên máy: `5432` (Postgres), `6379` (Redis), `8000` (Backend), `5173` (Frontend), và `5050` (pgAdmin - tùy chọn).

## 2. Cấu hình môi trường (Configure)

Từ thư mục gốc chứa file `compose.yml`, hãy copy file `.env.example` thành `.env` (chỉ làm nếu file `.env` chưa tồn tại):

**Trên Windows (PowerShell):**
```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

**Trên Linux/macOS:**
```bash
test -f .env || cp .env.example .env
```

**Cập nhật các biến môi trường trong file `.env`:**
- Thay đổi các giá trị `CHANGE_ME...` thành mật khẩu của riêng bạn: `POSTGRES_PASSWORD`, `PGADMIN_DEFAULT_PASSWORD`, `AUTH_SECRET_KEY` (chuỗi ngẫu nhiên ít nhất 32 ký tự), và `DEV_SEED_PASSWORD` (ít nhất 12 ký tự).
- Lưu ý: File `.env` chứa mật khẩu nhạy cảm, tuyệt đối **không được commit lên Git**.

*Cách tạo `AUTH_SECRET_KEY` ngẫu nhiên an toàn bằng PowerShell:*
```powershell
$secretBytes = New-Object byte[] 48
$rng = [Security.Cryptography.RandomNumberGenerator]::Create()
$rng.GetBytes($secretBytes)
[Convert]::ToBase64String($secretBytes)
$rng.Dispose()
```

## 3. Cách chạy hệ thống (Build and Start)

Chạy các lệnh dưới đây theo thứ tự (chỉ chạy lệnh tiếp theo khi lệnh trước đã thành công):

```bash
docker version
docker compose version
docker compose config --quiet
docker compose build
docker compose up -d
docker compose exec -T backend python -m app.modules.auth.seed
docker compose ps
```

**Giải thích:**
- Lệnh `up -d` sẽ khởi chạy toàn bộ Database (Postgres), Redis, Backend, Frontend, và Worker ở chế độ ngầm (background). Backend sẽ tự động chạy các file migrate database (Alembic) để khởi tạo cấu trúc bảng.
- Lệnh `python -m app.modules.auth.seed` dùng để tạo các tài khoản mẫu (demo) để bạn test thử. Mật khẩu cho các tài khoản này chính là giá trị `DEV_SEED_PASSWORD` bạn đặt trong file `.env`.

**Các đường dẫn truy cập sau khi khởi động:**
- **Đăng nhập (Frontend):** http://localhost:5173/login
- **Trạng thái hệ thống:** http://localhost:5173/dev/status
- **API Health/Ready:** http://localhost:8000/api/v1/health và /api/v1/ready
- **Tài liệu API (Swagger):** http://localhost:8000/docs
- **Quản lý Database (pgAdmin - Tùy chọn):** Chạy lệnh `docker compose --profile tools up -d pgadmin`, truy cập http://localhost:5050 (đăng nhập bằng `admin@example.com` và mật khẩu `PGADMIN_DEFAULT_PASSWORD` trong `.env`).

**Các tài khoản đăng nhập mẫu (Demo Logins):**
Tất cả dùng chung mật khẩu mà bạn đã cấu hình trong `DEV_SEED_PASSWORD`:
- `staff@example.com` (Nhân viên - Dùng để thêm bệnh nhân, ảnh DICOM)
- `doctor@example.com` (Bác sĩ - Dùng để đánh giá bệnh và viết báo cáo)
- `patient1@example.com`, `patient2@example.com` (Bệnh nhân)
- `admin@example.com` (Quản trị viên)

## 4. Kịch bản chạy thử (End-to-end Demo)

1. **Staff (Nhân viên):** Đăng nhập -> Chọn/Tạo bệnh nhân (Patient) -> Tạo ca chụp (Study) -> Nhập dữ liệu lâm sàng/xét nghiệm.
2. Bên trong ca chụp, tải lên file ảnh DICOM gốc -> Bấm *Finish ingestion* -> Bấm *Request AI analysis* (Gửi yêu cầu cho AI phân tích).
3. Sau khi AI trả kết quả, bấm *Request Hermes assessment*. Nếu Hermes yêu cầu thêm thông tin, hãy điền vào các trường lâm sàng tương ứng rồi gửi lại. Trạng thái ca chụp sẽ chuyển sang **READY FOR REVIEW**.
4. **Doctor (Bác sĩ):** Đăng xuất tài khoản Staff, đăng nhập bằng tài khoản Doctor. Vào mục *Worklist*, chọn ca chụp vừa tạo. Mở ảnh gốc bằng *DICOM Viewer*, bạn có thể bật tắt các hộp khoanh vùng của AI (màu xanh cyan) và tự vẽ ghi chú của bác sĩ (màu cam). Tiến hành đánh giá các phát hiện của AI (ACCEPT/EDIT/REJECT/ADD).
5. Bác sĩ viết Báo cáo (Report), **Lưu bản nháp (Save)**, **Ký duyệt (Sign)**, và **Phát hành (Release)** cho bệnh nhân.
6. **Patient (Bệnh nhân):** Đăng xuất và đăng nhập bằng tài khoản Bệnh nhân để xem các báo cáo đã được phát hành chính thức. Các dữ liệu đánh giá nội bộ của AI/Hermes sẽ được hệ thống ẩn đi hoàn toàn để bảo mật.
7. **Admin (Quản trị viên):** Quản lý tài khoản, phân quyền, xem log hệ thống (Audit) và lịch sử trạng thái các luồng AI/Hermes.

## 5. Xử lý Ảnh và Tài liệu (Images and documents)

- Các file ảnh gốc tải lên được lưu trữ tại thư mục `./storage/dev` trên máy bạn. Tên file được hệ thống tự động đổi thành mã UUID để bảo mật danh tính bệnh nhân.
- Dung lượng tải lên tối đa (MAX_UPLOAD_BYTES) mặc định là 64 MiB cho một ảnh.
- Trình xem ảnh DICOM hỗ trợ thu phóng (zoom), di chuyển (pan), chỉnh độ tương phản (window center/width), đảo màu (invert/reset), và vẽ các hộp đánh dấu. (Lưu ý: Trình xem ảnh này chỉ phục vụ cho quá trình phát triển, chưa được cấp phép là thiết bị y tế chuẩn chẩn đoán).

## 6. Worker và Tích hợp bên thứ 3 (AI / Hermes)

- Hệ thống xử lý các luồng dữ liệu nặng (như gửi ảnh cho AI) ở chạy nền (background) thông qua Celery và Redis.
- Dữ liệu hàng đợi (queue) được lưu bền vững vào PostgreSQL để tránh việc bị mất/rớt tác vụ nếu server bị sập đột ngột.
- Hiện tại ở môi trường máy cá nhân (`INTEGRATION_MODE=mock`), AI và Hermes đang chạy dưới chế độ Giả lập (Mock). Hệ thống trả về kết quả giả lập và tự động gắn nhãn cảnh báo "Mock" rõ ràng để phân biệt với dữ liệu lâm sàng thực tế.

## 7. Kiểm tra tự động (Verification)

Nếu bạn là lập trình viên và muốn chạy kiểm tra lại mã nguồn:

```bash
docker compose exec -T backend pytest
docker compose exec -T backend ruff check .
docker compose exec -T backend mypy app
docker compose exec -T frontend npm run build
docker compose exec -T frontend npm run typecheck
docker compose exec -T frontend npm audit --omit=dev
docker compose exec -T backend alembic current
```

## 8. Tắt và Khởi động lại (Persistence & Troubleshooting)

Khi không dùng nữa, bạn có thể tắt hệ thống bằng lệnh:
```bash
docker compose down
```
Bật lại bằng:
```bash
docker compose up -d
```
*(Dữ liệu trong Database và file tải lên của bạn sẽ KHÔNG bị mất sau khi chạy các lệnh trên).*

Tuyệt đối **không** dùng lệnh `docker compose down -v` nếu bạn không muốn xóa sạch toàn bộ dữ liệu.

Nếu bạn gặp lỗi liên quan đến "Docker Linux named pipe" trên Windows, hãy chắc chắn Docker Desktop đã chạy và chuyển sang trạng thái xanh hoàn toàn (Engine running) trước khi gõ lệnh `compose up`.
