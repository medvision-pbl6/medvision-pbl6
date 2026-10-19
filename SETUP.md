# MedVision — Hướng dẫn cài đặt và chạy hệ thống (Local Setup)

Dự án MedVision Web đã hoàn thành giai đoạn MVP. Vui lòng đọc kỹ `AGENTS.md`, `README.md`, `docs/02-TECH-STACK.md` và `docs/03-ARCHITECTURE.md` trước khi chỉnh sửa code. Vui lòng giữ nguyên các phiên bản framework đã được phê duyệt.

## 1. Yêu cầu hệ thống (Prerequisites)

- **Docker Desktop** với Linux containers trên Windows/macOS, hoặc Docker Engine trên Linux.
- **Git** (để clone và quản lý mã nguồn). Không cần cài đặt Python/NodeJS trực tiếp trên máy host vì mọi thứ đã chạy trong Docker. (Lưu ý: script test tự động bằng Chrome sẽ cần Node24 và trình duyệt Chrome).
- Các port cần để trống trên máy: `8000` (Backend), `5173` (Frontend), và `5050` (pgAdmin tùy chọn). PostgreSQL và Redis chỉ hoạt động trong mạng Docker, không publish trực tiếp ra máy host.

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
- Mặc định .env.example dùng `INTEGRATION_MODE=mock` và provider trống nên AI/Hermes đều giả lập. AI_PROVIDER/HERMES_PROVIDER có giá trị sẽ ghi đè riêng chế độ đó (xem mục 9). Hệ thống trả về kết quả giả lập và tự động gắn nhãn cảnh báo "Mock" rõ ràng để phân biệt với dữ liệu lâm sàng thực tế.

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

## 9. Chạy AI thật, giữ Hermes mock

Service AI nằm ở repo riêng ../Medvision_AI, commit nguồn 760e49d26dd3df5ff71c20fa26168114024a995a. Thư mục ai_service mới đang là thay đổi chưa commit trong repo AI; cần nhận cả thư mục này từ bản bàn giao, không chỉ clone commit upstream. Không chép checkpoint hoặc dependency ML vào repo Web.

Trong .env riêng (không commit), đặt:

```dotenv
AI_REPOSITORY_PATH=../Medvision_AI
AI_PROVIDER=http
HERMES_PROVIDER=mock
AI_SERVICE_BASE_URL=http://ai-service:8001
AI_EXPECTED_CHECKPOINT_SHA256=515c268fc1472dfa58d66beb8275c15d11ab793af8b4d8ecc4cc0d76b43e46e9
AI_DEVICE=cpu
AI_CPU_THREADS=2
AI_READ_TIMEOUT_SECONDS=120
AI_JOB_LEASE_SECONDS=180
AI_MAX_ATTEMPTS=3
```

Tạo AI_SERVICE_TOKEN ngẫu nhiên riêng và lưu vào .env. Compose truyền cùng token cho backend, worker và AI service; không đưa token vào browser hoặc tài liệu. Ví dụ tạo bằng Python secrets.token_hex(32), không commit giá trị sinh ra.

```powershell
docker compose --profile real-ai build ai-service
docker compose --profile real-ai up -d
docker compose ps
docker compose exec -T ai-service python -c "import urllib.request; print(urllib.request.urlopen('http://localhost:8001/ready').read().decode())"
```

Port 8001 chỉ dùng trong mạng Docker, không publish lên host. Canonical prediction: POST /v1/analyze; /v1/predict là alias tương thích cùng handler. /model-info và prediction cần Bearer token. Liveness /health khác với readiness /ready.

AI nhận DICOM DX/CR, một frame, MONOCHROME1/2, ViewPosition PA hoặc AP, tối đa 4 ảnh/64 MiB mỗi study. DICOM không phù hợp có thể vẫn mở được bằng viewer nhưng AI job sẽ thất bại rõ ràng. Ảnh gốc không bị xóa. Tất cả 14 Grad-CAM được giữ; đây là định vị tương đối, không phải segmentation/bounding box.

Nếu quay lại mock: đặt AI_PROVIDER=mock, HERMES_PROVIDER=mock rồi docker compose up -d backend worker. Nếu để provider trống, hệ thống kế thừa INTEGRATION_MODE. Khi bật lại chế độ thật sau docker compose down, dùng --profile real-ai; không dùng down -v.

### CUDA và kiểm chứng

Không cần cài CUDA toolkit ngẫu nhiên lên Windows. Docker Desktop phải hỗ trợ --gpus all; image PyTorch cung cấp CUDA runtime. Từ thư mục Web:

```powershell
docker build -f ../Medvision_AI/ai_service/Dockerfile --build-arg TORCH_INDEX_URL=https://download.pytorch.org/whl/cu128 -t medvision-ai-service:cuda ../Medvision_AI
```

Bản CPU và CUDA dùng cùng torch 2.8.0 / torchvision 0.23.0, OpenCV headless khai báo trong requirements.txt. Chưa bật FP16. Cách chạy benchmark/test tái lập nằm ở ../Medvision_AI/ai_service/README.md và docs/AI-INFERENCE-BENCHMARK.md. Cấu hình Compose mặc định vẫn CPU; không tự đổi inference device sau benchmark.

Browser E2E: node scripts/verify-real-ai-e2e.mjs (Chrome, Docker đang chạy, tài khoản seed development và ảnh tổng hợp /tmp/medvision-synthetic.dcm trong backend). Script tạo study thử mới, tạm dừng AI để kiểm tra viewer rồi khôi phục service; không dùng trên dữ liệu thật. Bằng chứng JSON không chứa password, token hoặc pixel DICOM.

## 10. Hospital workflow development seed

After Alembic upgrade and the existing auth seed, create the development hospital catalog:

    docker compose exec -T backend alembic upgrade head
    docker compose exec -T backend python -m app.modules.auth.seed
    docker compose exec -T backend python -m app.modules.hospital.seed

The seed commands require APP_ENV=development and are idempotent. The auth seed creates receptionist@example.com, lab_staff@example.com, imaging_staff@example.com, cashier@example.com, pharmacist@example.com and inpatient_staff@example.com in addition to the legacy accounts. They use the private DEV_SEED_PASSWORD in .env; the password is never printed.

Useful workspaces: /reception/dashboard, /doctor/queue, /lab/queue, /imaging/queue, /cashier/queue, /pharmacy/queue, /inpatient/admissions, /patient/today and /admin/hospital.

Run hospital regression checks with:

    docker compose exec -T backend pytest -q
    docker compose exec -T backend ruff check app tests alembic
    docker compose exec -T backend mypy app
    docker compose exec -T frontend npm run typecheck
    docker compose exec -T frontend npm run build

Patient queue guidance uses authenticated polling. The patient explicitly enables the one-time browser queue sound. Government BHYT lookup is not configured; development uses the documented manual insurance adapter.
## Patient usernames in Workflow V2

Reception now creates a readable username automatically for every new patient, for example `nguyenvana.4827`. The random temporary password is returned only in the registration completion screen and must be changed before business APIs are available. Existing email accounts can continue signing in; the login field accepts either username or email. Medical code, CCCD, phone, and BHYT identifiers are never used as passwords.
## Hospital Workflow V2 browser verification

After seeding and starting Compose, verify the operational pages and mobile public display, then run the isolated full workflow:

```powershell
node scripts/verify-hospital-workflow-v2.mjs
node scripts/verify-hospital-workflow-v2-full.mjs
```

The expected migration is `0010_workflow_v2 (head)`. The full script creates uniquely coded development-only catalog and encounter records; use it only with `APP_ENV=development`. It covers reception, priority consultation, CDS mock, diagnostic order/result/attachment, reconsultation, diagnosis, multiple medicines, cashier call/start/payment, pharmacy, admission/bed transfer/discharge, and RBAC denial. Manual steps and expected results are in `docs/HOSPITAL-WORKFLOW-V2-MANUAL-TEST.md`.
## Chia sẻ dự án cho thiết bị khác trong mạng LAN

Frontend và backend có thể được chia sẻ cho điện thoại hoặc máy tính cùng Wi-Fi/LAN bằng công cụ tự phát hiện IPv4:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\share-lan.ps1
```

Công cụ chỉ khởi động lại backend, worker và frontend với CORS/API URL phù hợp rồi in địa chỉ dạng `http://192.168.x.x:5173`. Dữ liệu PostgreSQL, Redis và file upload không bị xóa. PostgreSQL và Redis chỉ ở trong mạng Docker; pgAdmin đang chạy sẽ được dừng trong lúc chia sẻ. Chỉ Web 5173 và API 8000 được công khai trên LAN.

Swagger, ReDoc và OpenAPI schema sẽ tự tắt trong LAN mode và được bật lại khi chạy `-LocalOnly`.

Khi chạy LAN, Homepage tự hiển thị QR dẫn đến đúng URL `/login` của địa chỉ LAN. Khi chạy localhost, QR không hiển thị để tránh điện thoại quét phải `localhost`. Xem [LAN QR patient login](docs/LAN-QR-PATIENT-LOGIN.md) để biết giới hạn bảo mật và quy trình kiểm thử điện thoại thật.

Nếu Windows Firewall chặn thiết bị khác và đây là mạng tin cậy, đặt Windows network profile thành **Private**, mở PowerShell bằng **Run as administrator** rồi chạy:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\share-lan.ps1 -OpenFirewall
```

Có thể chọn IP thủ công khi máy có nhiều card mạng:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\share-lan.ps1 -IpAddress 192.168.1.20
```

Trở về cấu hình localhost:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\share-lan.ps1 -LocalOnly
```

Các thiết bị phải ở cùng mạng. Công cụ này không công khai dự án ra Internet. Khi kiểm thử nhiều role, dùng profile trình duyệt hoặc cửa sổ ẩn danh riêng vì các tab cùng profile dùng chung refresh cookie.

## Public website dependency and content setup

Backend requirements có `rfc8785==0.1.4`, đúng pin trong Hermes M1–M3 handoff. Dependency
này phục vụ canonical JSON cho contract tích hợp đã tồn tại; không chứa hoặc triển khai
Hermes internals. Sau khi đăng nhập Admin, cấu hình trang công khai tại
`http://localhost:5173/admin/public-content`; hướng dẫn chi tiết nằm trong
`docs/PUBLIC-CONTENT-MANAGEMENT.md`.
