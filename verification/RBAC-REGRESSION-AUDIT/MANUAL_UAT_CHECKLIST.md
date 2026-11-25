# CHECKLIST KIỂM THỬ NGHIỆM THU THỦ CÔNG (MANUAL UAT CHECKLIST)

Tài liệu này hướng dẫn kiểm thử thủ công toàn diện hệ thống **MedVision AI Platform** sau khi chuẩn hóa phân quyền **10 vai trò / 35 quyền**. Mọi bước dưới đây đã được chạy kiểm thử tự động thành công trước khi bàn giao.

---

## 1. Khởi động hệ thống & URL truy cập

### Cách 1: Chạy bằng Docker Compose chuẩn của dự án (Khuyến nghị khi bật Docker Desktop)
```powershell
# 1. Đảm bảo file .env đã cấu hình APP_ENV=development, CORS_ORIGINS=http://localhost:5173
#    và DEV_SEED_PASSWORD tối thiểu 12 ký tự (xem mẫu trong .env.example)
docker compose up -d --build

# 2. Chạy migration & đồng bộ RBAC 10 vai trò + danh mục bệnh viện mẫu (idempotent)
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.modules.auth.seed
docker compose exec backend python -m app.modules.hospital.seed
```

### Cách 2: Chạy trực tiếp với WSL2 PostgreSQL + Redis + Vite (Khi không bật Docker Desktop)
```powershell
# 1. Trong WSL2 Ubuntu (PostgreSQL 16 + pgvector & Redis đang chạy tại 127.0.0.1:5432 / 6379):
wsl -d Ubuntu -- bash -lc '
  export PATH="$HOME/.medvision-venv/bin:$PATH"
  export APP_ENV=development
  export DATABASE_URL="postgresql+psycopg://medvision:medvision@127.0.0.1:5432/medvision_uat"
  export REDIS_URL="redis://127.0.0.1:6379/0"
  export CORS_ORIGINS="http://localhost:5173"
  export AUTH_SECRET_KEY="<CHUOI_BI_MAT_TOI_THIEU_32_KY_TU>"
  export DEV_SEED_PASSWORD="<MAT_KHAU_SEED_DEV_TRONG_ENV>"
  export INTEGRATION_MODE=mock
  export STORAGE_ROOT=/tmp/medvision-storage-uat
  cd "/mnt/e/ĐHNAM4HK1/PBL6/backend"
  alembic upgrade head
  python -m app.modules.auth.seed
  python -m app.modules.hospital.seed
  uvicorn app.main:app --host 0.0.0.0 --port 8000
'

# 2. Mở thêm 1 terminal Windows chạy Frontend:
cd e:\ĐHNAM4HK1\PBL6\frontend
npm.cmd run dev -- --host localhost --port 5173
```

### Danh sách URL kiểm thử
- **Trang chủ công khai:** http://localhost:5173/
- **Đăng nhập hệ thống:** http://localhost:5173/login
- **Màn hình gọi số công khai (TV phòng khám):** `http://localhost:5173/queue-display/<room_id>`
- **Healthcheck Backend API:** http://localhost:8000/api/v1/health
- **Tài liệu OpenAPI (môi trường dev):** http://localhost:8000/docs

---

## 2. Danh sách 10 tài khoản kiểm thử mẫu (Development Seed Accounts)

> **Lưu ý bảo mật:** Mật khẩu dùng chung cho các tài khoản seed môi trường dev chính là giá trị biến `DEV_SEED_PASSWORD` bạn cấu hình trong file `.env` cục bộ (không lưu mật khẩu thật trong tài liệu). Khi kiểm thử nhiều vai trò cùng lúc, hãy mở **cửa sổ ẩn danh (Incognito)** hoặc **Profile trình duyệt riêng** cho từng vai trò, hoặc nhấn **Đăng xuất** trước khi đổi tài khoản.

| Thứ tự test | Vai trò (`Role`) | Tài khoản đăng nhập (`Email`) | Số quyền | Trang mặc định sau đăng nhập |
|---:|---|---|---:|---|
| 1 | `ADMIN` | `admin@example.com` | `3` | `/admin/dashboard` |
| 2 | `STAFF` | `staff@example.com` | `3` | `/staff/dashboard` |
| 3 | `RECEPTIONIST` | `receptionist@example.com` | `6` | `/reception/dashboard` |
| 4 | `DOCTOR` | `doctor@example.com` | `16` | `/doctor/dashboard` |
| 5 | `LAB_STAFF` | `lab_staff@example.com` | `6` | `/lab/queue` |
| 6 | `IMAGING_STAFF` | `imaging_staff@example.com` | `13` | `/imaging/queue` |
| 7 | `CASHIER` | `cashier@example.com` | `4` | `/cashier/queue` |
| 8 | `PHARMACIST` | `pharmacist@example.com` | `3` | `/pharmacy/queue` |
| 9 | `INPATIENT_STAFF` | `inpatient_staff@example.com` | `6` | `/inpatient/admissions` |
| 10 | `PATIENT` (BN 1 & BN 2) | `patient1@example.com` / `patient2@example.com` | `4` | `/patient/today` |

---

## 3. Checklist kiểm tra trọng tâm các thay đổi RBAC vừa siết chặt

### 3.1. Vai trò `STAFF` — Nhân viên Hướng dẫn / Điều phối sảnh (3 quyền chỉ đọc)
- [ ] Đăng nhập `staff@example.com` -> vào `/staff/dashboard` bình thường, không lỗi 500/403.
- [ ] Kiểm tra thanh menu bên trái (Sidebar) **chỉ có đúng 3 mục**: `Tổng quan`, `Tra cứu người bệnh`, `Hàng đợi khám`.
- [ ] Mở `/reception/patients`: tìm kiếm được bệnh nhân để hướng dẫn nhưng **số CCCD/BHYT bị che (`********...`)** và **không có nút/biểu mẫu đăng ký bệnh nhân mới**.
- [ ] Mở `/reception/queue`: tiêu đề hiển thị **"Theo dõi hàng đợi & Hướng dẫn người bệnh"** (chế độ chỉ đọc), xem được danh sách chờ từng phòng nhưng **không có nút "Gọi bệnh nhân tiếp theo"**, không có nút chuyển phòng/bỏ qua.
- [ ] Thử gõ trực tiếp URL bị cấm: `/reception/dashboard`, `/staff/studies`, `/staff/patients`, `/doctor/queue`, `/admin/users` -> Hệ thống chặn và hiện cảnh báo đỏ không có quyền truy cập.

### 3.2. Vai trò `ADMIN` — Quản trị hệ thống tách biệt hoàn toàn khỏi Lâm sàng & Tài chính (3 quyền)
- [ ] Đăng nhập `admin@example.com` -> Sidebar có đúng 8 mục quản trị (`/admin/dashboard`, `/admin/hospital`, `/admin/public-content`, `/admin/users`, `/admin/roles`, `/admin/permissions`, `/admin/ai-jobs`, `/admin/audit`).
- [ ] Mở `/admin/roles` và `/admin/permissions`: xác nhận hiển thị đúng **10 vai trò** và **35 quyền** (`ADMIN=3`, `STAFF=3`, `CASHIER=4`, `IMAGING_STAFF=13`, `DOCTOR=16`...).
- [ ] Mở `/admin/hospital`: tạo thử Tầng / Khoa / Phòng / Dịch vụ hoạt động bình thường.
- [ ] Mở `/admin/audit`: xem được nhật ký hệ thống, xác nhận không lộ mật khẩu hay số CCCD thô.
- [ ] Thử gõ trực tiếp URL lâm sàng/tài chính: `/reception/patients`, `/doctor/queue`, `/cashier/queue`, `/pharmacy/queue`, `/staff/studies` -> Bị chặn hoàn toàn (kể cả gọi API `/api/v1/patients` hoặc `/api/v1/billing/queue` trong DevTools cũng trả `403`).

### 3.3. Vai trò `CASHIER` — Thu ngân cô lập hàng đợi phòng khám (4 quyền)
- [ ] Đăng nhập `cashier@example.com` -> Sidebar **chỉ có 1 mục** `/cashier/queue` (`Thanh toán viện phí`).
- [ ] Trên `/cashier/queue`, hóa đơn chờ thu vẫn hiển thị đầy đủ mã lượt khám, chi tiết dịch vụ và số phiếu tại quầy thu ngân (không cần quyền `queues.read` toàn viện).
- [ ] Thử gõ trực tiếp URL `/reception/queue`, `/reception/patients`, `/doctor/queue`, `/pharmacy/queue` -> Bị chặn hoàn toàn.
- [ ] Kiểm tra trên giao diện/Network tab: phản hồi chi tiết lượt khám của Thu ngân **không chứa chẩn đoán bệnh (`diagnoses`), đơn thuốc (`prescription_items`) hay kết quả xét nghiệm**.

### 3.4. Vai trò `IMAGING_STAFF` vs `DOCTOR` — Phân tách Lâm sàng trước chụp và Bệnh án gốc
- [ ] Đăng nhập `imaging_staff@example.com` -> Sidebar có 2 mục: `/imaging/queue` và `/staff/studies`.
- [ ] Tạo mới ca chụp tại `/staff/studies/new` hoặc từ `/imaging/queue`, nhập thông tin lâm sàng trước chụp (`chief_complaint`, `notes`), tải tệp `.dcm`, nhấn **Finish ingestion**, yêu cầu **AI analysis** và **Hermes assessment** -> Thành công.
- [ ] Mở trang thông tin bệnh nhân `/staff/patients/<patient_id>` bằng `IMAGING_STAFF`: xác nhận **không hiển thị biểu mẫu thêm Tiền sử bệnh (`MedicalHistory`) hoặc Thuốc đang dùng (`Medication`)** (chức năng này thuộc độc quyền `DOCTOR`).
- [ ] Xác nhận trên trang chi tiết Study (`/staff/studies/<study_id>`), `IMAGING_STAFF` **không có nút Claim review, không có khung soạn/ký/phát hành báo cáo kết quả**.

---

## 4. Checklist Luồng Nghiệp vụ End-to-End (E2E Hospital Workflows)

### Luồng A — Khám bệnh Ngoại trú khép kín (Tiếp đón -> Bác sĩ -> XN -> Tái khám -> Thu ngân -> Dược -> Bệnh nhân)
- [ ] **Bước 1 (`RECEPTIONIST`):** Vào `/reception/dashboard`, đăng ký bệnh nhân mới (lưu lại `username` và `temporary_password` vừa cấp), tạo lượt khám và phân vào Phòng khám 01 (`K01`).
- [ ] **Bước 2 (`STAFF`):** Vào `/reception/queue`, chọn Phòng khám 01, xác nhận thấy số thứ tự của bệnh nhân ở chế độ chỉ đọc.
- [ ] **Bước 3 (`DOCTOR`):** Vào `/doctor/queue`, chọn Phòng khám 01 -> nhấn **Gọi bệnh nhân tiếp theo** -> **Bắt đầu khám** -> Mở hồ sơ khám, nhập sinh hiệu (chiều cao/cân nặng tự tính BMI), khám lâm sàng, chạy gợi ý **Decision Support**, chỉ định 1 dịch vụ Xét nghiệm (`GLU` hoặc `CBC`) -> Hoàn tất lượt gọi đầu.
- [ ] **Bước 4 (`LAB_STAFF`):** Vào `/lab/queue`, bắt đầu thực hiện mẫu xét nghiệm, tải lên 1 file PDF đính kèm, nhập kết quả số và xác nhận hoàn thành.
- [ ] **Bước 5 (`DOCTOR`):** Quay lại `/doctor/queue`, gọi bệnh nhân tái khám (`RECONSULTATION`) -> Bắt đầu tái khám -> Xem kết quả xét nghiệm + PDF -> Nhập chẩn đoán ICD-10 chính thức và kê đơn thuốc (2 thuốc) -> Lưu phác đồ (hệ thống tự sinh hóa đơn `PENDING` và phiếu chờ quầy thu ngân).
- [ ] **Bước 6 (`CASHIER`):** Vào `/cashier/queue`, nhấn **Gọi bệnh nhân tiếp theo** -> **Bắt đầu tiếp nhận thanh toán** -> Chọn phương thức thanh toán và nhấn **Xác nhận thanh toán** (thử thanh toán lại lần 2 qua API phải bị chặn `422`).
- [ ] **Bước 7 (`PHARMACIST`):** Vào `/pharmacy/queue`, kiểm tra đơn thuốc vừa thanh toán xuất hiện -> Nhấn **Chuẩn bị thuốc** -> Tick cấp phát từng thuốc -> **Sẵn sàng giao** -> **Xác nhận đã phát thuốc**.
- [ ] **Bước 8 (`PATIENT` mới tạo):** Đăng nhập bằng `username` (hoặc SĐT) + `temporary_password` -> Hệ thống tự động chuyển hướng bắt buộc sang `/change-password` -> Đổi mật khẩu mới -> Xem lại lịch sử lượt khám và đơn thuốc tại `/patient/visits`.

### Luồng B — Chẩn đoán hình ảnh DICOM + AI/Hermes + Bác sĩ thẩm định & Phát hành báo cáo + Anti-IDOR
- [ ] **Bước 1 (`IMAGING_STAFF`):** Tạo Study cho `DEMO-P001` (`patient1`), tải tệp DICOM `.dcm`, mở trình xem ảnh `/staff/studies/<id>/viewer` kiểm tra Zoom / Pan / Rotate / Invert hoạt động mượt.
- [ ] **Bước 2 (`IMAGING_STAFF`):** Nhấn hoàn tất Ingest, kích hoạt phân tích AI và đánh giá Hermes -> Đợi trạng thái chuyển sang `READY_FOR_REVIEW` (Lưu ý: nếu chạy `INTEGRATION_MODE=mock`, giao diện gắn nhãn rõ `DEVELOPMENT MOCK`).
- [ ] **Bước 3 (`DOCTOR`):** Mở `/doctor/worklist` -> vào Study -> Nhấn **Claim and start review** -> Mở Viewer bật lớp phủ AI (`AI overlay`) và thêm chú thích bác sĩ trực tiếp lên ảnh -> Đồng thuận/chỉnh sửa phát hiện AI + thêm nhận định độc lập của bác sĩ -> **Complete review** -> Soạn và lưu **Báo cáo nháp (`DRAFT`)**.
- [ ] **Bước 4 (`PATIENT 1` kiểm tra trước phát hành):** Đăng nhập `patient1@example.com` vào `/patient/reports` và `/patient/studies/<id>` -> Xác nhận **chưa nhìn thấy báo cáo nháp** và **không nhìn thấy dữ liệu AI/Hermes nội bộ**.
- [ ] **Bước 5 (`DOCTOR` ký & phát hành):** Quay lại `doctor@example.com`, nhấn **Sign saved report** -> **Release to patient** (trạng thái chuyển sang `RELEASED`).
- [ ] **Bước 6 (`PATIENT 1` & `PATIENT 2` kiểm tra Anti-IDOR):**
  - `patient1@example.com` mở `/patient/studies/<id>` -> Đọc được nội dung báo cáo chính thức đã phát hành.
  - `patient2@example.com` dán trực tiếp URL `/patient/studies/<id>` -> Bị chặn hoàn toàn (`404 Study not found`).

### Luồng C — Cấp cứu ưu tiên hàng đợi & Điều trị Nội trú
- [ ] Tạo 1 ca khám `ROUTINE` và 1 ca khám `EMERGENCY` vào cùng phòng khám -> Bác sĩ nhấn **Gọi bệnh nhân tiếp theo** -> Xác nhận ca `EMERGENCY` được gọi lên trước.
- [ ] Bác sĩ lập chỉ định **Nhập viện nội trú** -> Đăng nhập `inpatient_staff@example.com` vào `/inpatient/admissions` -> Gán giường trống (`OCCUPIED`) -> Chuyển sang giường khác (giường cũ tự về `AVAILABLE`) -> Xuất viện (`DISCHARGED`).

### Luồng D — Thu hồi phiên tức thì khi Admin đổi quyền hoặc khóa tài khoản
- [ ] Đăng nhập `admin@example.com` vào `/admin/users`, tạo 1 tài khoản thử nghiệm gán quyền `STAFF`.
- [ ] Mở cửa sổ ẩn danh đăng nhập tài khoản thử nghiệm đó -> Quay lại tab `ADMIN` đổi vai trò tài khoản đó từ `STAFF` sang `CASHIER` (hoặc bỏ chọn `Active`) -> Nhấn F5 trên cửa sổ ẩn danh của tài khoản thử nghiệm -> Xác nhận phiên cũ bị thu hồi ngay lập tức và yêu cầu đăng nhập lại.
