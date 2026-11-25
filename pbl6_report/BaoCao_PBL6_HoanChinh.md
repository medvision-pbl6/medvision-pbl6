<!-- TỰ ĐỘNG TỔNG HỢP HỒ SƠ BÁO CÁO PBL6 (Hình: 28, Bảng: 6) -->

---

# TRANG BÌA & MỞ ĐẦU

## TRANG BÌA
- **TRƯỜNG ĐẠI HỌC BÁCH KHOA**
- **KHOA CÔNG NGHỆ THÔNG TIN** *(IT FACULTY)*
- **PBL6: DỰ ÁN CHUYÊN NGÀNH**
- **Tên đề tài:** **NỀN TẢNG BỆNH VIỆN SỐ VÀ HỖ TRỢ CHẨN ĐOÁN HÌNH ẢNH X-QUANG NGỰC (MEDVISION AI PLATFORM)**
- **Người hướng dẫn:** **NINH KHÁNH DUY**
- **Sinh viên thực hiện:**
  - Phan Đình Hồi — LỚP: `23T_Nhat1` — NHÓM: `2`
  - Trần Anh Đức — LỚP: `23T_Nhat1` — NHÓM: `2`
  - Ngô Văn Huy — LỚP: `23T_Nhat1` — NHÓM: `2`
- **Địa điểm & Thời gian:** Đà Nẵng, 11/2026

---

## MỞ ĐẦU

- **Mục đích thực hiện đề tài:** Xây dựng nền tảng bệnh viện số tích hợp trí tuệ nhân tạo **MedVision AI Platform** nhằm khắc phục tình trạng quy trình khám chữa bệnh rời rạc giữa các phòng ban, dữ liệu bệnh nhân phân tán và áp lực quá tải đọc phim X-quang lồng ngực tại cơ sở y tế. Hệ thống chuẩn hóa chuỗi nghiệp vụ khép kín từ Tiếp đón, Khám lâm sàng, Xét nghiệm, Chẩn đoán hình ảnh, Viện phí, Kho dược đến Điều trị nội trú và Cổng Bệnh nhân, đồng thời cung cấp công cụ sàng lọc tự động 14 bất thường X-quang ngực kèm bản đồ nhiệt giải thích Grad-CAM hỗ trợ bác sĩ nhưng vẫn bảo toàn quyền thẩm định lâm sàng độc lập.

- **Mục tiêu đề tài:** (1) Thiết kế và cài đặt ứng dụng Web đa vai trò theo kiến trúc 4 tầng (`React 19.3`, `FastAPI 0.141.1`, `PostgreSQL 18.6`, `Redis 8.2.9` và `Celery`), áp dụng kiểm soát truy cập RBAC cho 10 vai trò / 35 quyền trên 65 bảng dữ liệu, chuẩn hóa nhận ảnh y khoa DICOM, cô lập dữ liệu cá nhân người bệnh (Anti-IDOR 404) và tách biệt hoàn toàn kết quả AI (`ai_results`) khỏi đánh giá ký duyệt của bác sĩ (`doctor_reviews`); (2) Nghiên cứu, tiền xử lý tập dữ liệu VinDr-CXR (`15.000` ảnh DICOM gốc còn `14.958` ảnh sạch) kết hợp pretrain miền X-quang trên CheXpert (`181.274` ảnh frontal), thực nghiệm có kiểm soát qua các thế hệ `V1` (DenseNet121 Baseline), `V2` (+CBAM), `V3` (CheXpert Transfer) đến `V4` (`E0`, `E1`, `E2` Effective-Number Asymmetric Loss) và trực quan hóa bằng Grad-CAM; (3) Kiểm định chất lượng toàn hệ thống qua 4 tầng kiểm thử (`Pytest`, `TypeScript/Vite`, `Selenium WebDriver`, `Artillery`) và các chỉ số học máy đa nhãn chuyên biệt.

- **Phạm vi và đối tượng nghiên cứu:** Đối tượng nghiên cứu là quy trình vận hành bệnh viện 10 vai trò, định dạng ảnh y khoa DICOM, mạng nơ-ron tích chập đa nhãn DenseNet121, cơ chế chú ý CBAM, hàm mất mát Asymmetric Loss kết hợp Effective Number Weighting, thuật toán giải thích Grad-CAM và các kỹ thuật kiểm thử tự động phần mềm hiện đại. Về phạm vi triển khai, phần Web vận hành hoàn chỉnh trên Docker Compose 7 dịch vụ tích hợp dịch vụ AI Vision; lớp hỗ trợ suy luận lâm sàng Hermes giao tiếp qua hợp đồng `HermesAdapter` (`DevelopmentHermesAdapter` ở chế độ mô phỏng `clinic_use_allowed = false`); mô hình AI được huấn luyện, hiệu chuẩn ngưỡng và đánh giá thực nghiệm trên bộ dữ liệu VinDr-CXR và CheXpert ở mức nguyên mẫu nghiên cứu hỗ trợ bác sĩ.

- **Phương pháp nghiên cứu:** Kết hợp đồng thời ba phương pháp: (1) Phân tích và đặc tả hướng đối tượng bằng Use Case (`UC-01` → `UC-20`), Activity Diagram, Sequence Diagram, mô hình dữ liệu ERD 65 bảng và ma trận RBAC; (2) Thực nghiệm đối chứng có kiểm soát (*Controlled Ablation*) trên cùng phân chia VinDr-CXR không chồng lấp (`11.966` train / `2.992` validation) và kiểm tra tính nhất quán đóng gói *Export Parity* (`94` ảnh, `max_abs_diff = 0.000243`, `0` lần đảo nhãn); (3) Kiểm thử dựa trên yêu cầu (*Requirement-Based Testing*) ánh xạ 28 yêu cầu chức năng qua Ma trận truy vết `RTM` tới `94` Test Cases, `40` hàm Pytest, `21` kịch bản Selenium WebDriver và `4` kịch bản tải Artillery.

- **Cấu trúc của đồ án:** Ngoài Trang bìa, Mục lục, Danh mục hình vẽ và Mở đầu, báo cáo gồm 5 phần nội dung chính: **1. Tổng quan đề tài**; **2. Cơ sở lý thuyết**; **3. Thuật toán triển khai**; **4. Chương trình và kết quả**; **5. Kết luận và hướng phát triển**; cùng **Tài liệu tham khảo** và **Phụ lục** mã nguồn trích lọc.


---

# 1. TỔNG QUAN ĐỀ TÀI

## 1.1. Bối cảnh và bài toán nghiệp vụ bệnh viện

Tại nhiều cơ sở khám chữa bệnh tuyến vừa và cơ sở, hoạt động vận hành vẫn đối mặt với ba nhóm vấn đề kỹ thuật và nghiệp vụ cốt lõi:

1. **Quy trình liên phòng ban rời rạc:** Các khâu Tiếp đón, Phòng khám bác sĩ, Xét nghiệm (LAB), Chẩn đoán hình ảnh (CĐHA), Thu ngân, Kho dược và Khu điều trị Nội trú thường thiếu trạng thái đồng bộ tập trung, dễ phát sinh thất lạc y lệnh, sai sót khi đối soát cận lâm sàng hoặc cấp phát thuốc trước khi bệnh nhân hoàn tất thanh toán.
2. **Áp lực quá tải đọc phim X-quang ngực và tính phức tạp của dữ liệu DICOM:** Số lượng ảnh chụp lồng ngực hằng ngày rất lớn khiến bác sĩ dễ mệt mỏi hoặc bỏ sót các tổn thương hiếm gặp (như *Pneumothorax*, *Atelectasis*, *Nodule/Mass*). Bên cạnh đó, dữ liệu ảnh X-quang chuẩn DICOM có thang xám rộng (`10–16 bit`, `uint16`) và khác biệt cực tính hiển thị (`MONOCHROME1` so với `MONOCHROME2`), đòi hỏi quy trình chuẩn hóa chuyên biệt trước khi đưa vào mạng học sâu.
3. **Yêu cầu an toàn dữ liệu y tế và ranh giới trách nhiệm pháp lý:** Hồ sơ bệnh án điện tử phải bảo đảm kiểm soát truy cập theo vai trò, bảo vệ quyền riêng tư tuyệt đối cho bệnh nhân trên cổng tra cứu trực tuyến và giữ tách bạch kết quả dự đoán của AI (`AIResult`) với kết luận ký duyệt chính thức của bác sĩ (`DoctorReview`).

Từ thực tiễn đó, **Nhóm 2 (Lớp 23T_Nhat1)** xây dựng hệ thống **MedVision AI Platform** kết hợp chặt chẽ nền tảng Web bệnh viện số đa vai trò với mô hình học sâu phân loại 14 bất thường X-quang ngực kèm giải thích vùng chú ý Grad-CAM.

## 1.2. Kiến trúc liên thông Web Platform và Mô hình AI

Hệ thống được thiết kế theo mô hình mô-đun tách lớp giữa hạ tầng quản lý bệnh viện số (Web Platform) và phân hệ suy luận học sâu (AI Service):
- **Phân hệ Web Bệnh viện số (`backend/`, `frontend/`):** Quản lý 10 không gian làm việc tương ứng với 10 vai trò nghiệp vụ, điều phối máy trạng thái lượt khám 22 trạng thái, Cổng Bệnh nhân (đăng nhập đa định danh gồm email, username và số điện thoại chuẩn hóa; chống dò ID *Anti-IDOR 404*), trình xem ảnh y khoa DICOM trên trình duyệt bằng Cornerstone3D và hàng đợi tác vụ bất đồng bộ Celery + Redis.
- **Phân hệ Mô hình Trí tuệ Nhân tạo (`AI_model/`, `ai_service/`):** Chuẩn hóa dữ liệu DICOM `uint16` thành tensor `384 × 384`, suy luận đa nhãn 14 bệnh lý bằng mô hình chủ lực **DenseNet121 V4 E2** (tối ưu từ chuỗi thử nghiệm `V1 → V2 → V3 → V4 E0/E1/E2`) và trích xuất bản đồ nhiệt Grad-CAM cùng khung bao vùng chú ý tham khảo (*pseudo-bounding boxes*).
- **Ranh giới dịch vụ hỗ trợ lâm sàng Hermes:** Phần Web giao tiếp với Hermes thông qua lớp giao diện `HermesAdapter`. Tại cấu hình kiểm định hiện tại, hệ thống sử dụng `DevelopmentHermesAdapter` hoạt động ở chế độ mô phỏng (`clinic_use_allowed = false`) và lưu trữ kết quả AI tại bảng `ai_results`, tách biệt hoàn toàn với bảng kết luận chuyên môn `doctor_reviews` do bác sĩ ký phát hành.

## 1.3. Phân tích 10 vai trò hệ thống và ma trận phân quyền

Đối chiếu trực tiếp từ mã nguồn khởi tạo phân quyền `backend/app/modules/auth/seed.py`, hệ thống vận hành chính xác **10 vai trò** với **35 quyền truy cập đơn lẻ (`ROLE_GRANTS`)**:

| Vai trò (Role) | Số quyền | Workspace / Tuyến đường chính | Nhiệm vụ cốt lõi trong luồng bệnh viện |
|---|---:|---|---|
| `PATIENT` | 4 | `/patient/today`, `/patient/visits`, `/patient/studies`, `/patient/reports` | Đăng nhập username/email/SĐT, đổi MK lần đầu, xem STT, lịch sử khám, đơn thuốc, ảnh DICOM và báo cáo đã phát hành (Anti-IDOR 404). |
| `RECEPTIONIST` | 6 | `/reception/dashboard`, `/reception/patients`, `/reception/queue` | Tiếp đón 7 bước, kiểm tra trùng CCCD/SĐT, tra cứu che CCCD, tạo Encounter và phát hành STT. |
| `STAFF` | 3 | `/staff/dashboard`, `/reception/patients`, `/reception/queue` | Nhân viên Hướng dẫn / Điều phối sảnh (Chỉ đọc): xem sơ đồ Khoa/Phòng/Tầng, tra cứu tóm tắt BN che CCCD và xem bảng hàng đợi chỉ dẫn người bệnh; chặn mọi thao tác ghi/CĐHA/quản trị. |
| `DOCTOR` | 16 | `/doctor/queue`, `/doctor/encounters/:id`, `/doctor/studies/:id` | Gọi khám, nhập sinh hiệu & tự tính BMI, chạy CDS gợi ý, chỉ định XN/CĐHA, thẩm định `DoctorReview` độc lập `AIResult`, ký phát hành báo cáo, kê đơn thuốc, chỉ định nhập viện. |
| `LAB_STAFF` | 6 | `/lab/queue` | Tiếp nhận chỉ định XN theo quy trình 2 bước (Lọc hàng đợi → Nhập bảng chỉ số 5 cột có Auto-Flag), đính kèm PDF/ảnh. |
| `IMAGING_STAFF` | 13 | `/imaging/queue`, `/staff/studies/:id/setup` | Nhận y lệnh CĐHA, tạo Study, ghi nhận thông tin lâm sàng trước chụp, tải tệp DICOM `.dcm`, ingest metadata bất biến, kích hoạt AI Vision & Hermes Mock. |
| `CASHIER` | 4 | `/cashier/queue` | Kiểm tra hóa đơn chi tiết (khám + CLS + thuốc), gọi số riêng quầy thu ngân (`BILLING`), thu tiền mặt / VietQR, mở khóa điều kiện cấp phát thuốc. |
| `PHARMACIST` | 3 | `/pharmacy/queue` | Tiếp nhận đơn thuốc đã thanh toán (`PAID`), đối chiếu từng thuốc, chặn xuất nếu chưa `PAID`, xác nhận xuất kho (`DISPENSED`). |
| `INPATIENT_STAFF` | 6 | `/inpatient/admissions` | Tiếp nhận yêu cầu nhập viện, xếp giường trống (`OCCUPIED`), điều chuyển giường, xuất viện và giải phóng giường (`AVAILABLE`). |
| `ADMIN` | 3 | `/admin`, `/admin/users`, `/roles`, `/permissions`, `/hospital`, `/audit`, `/ai-jobs` | Quản trị tài khoản 10 Role, danh mục 35 quyền, cấu hình Tầng/Khoa/Phòng/Giường/Dịch vụ, giám sát AI Jobs & Audit Log bất biến (tách biệt hoàn toàn khỏi thao tác lâm sàng/tài chính). |

## 1.4. Các chức năng trọng tâm đã hoàn thiện trên hệ thống

Hệ thống hiện tại đã đáp ứng đồng bộ cả nghiệp vụ bệnh viện số và khả năng suy luận hỗ trợ chẩn đoán X-quang:
1. **Hạ tầng Web và Cơ sở dữ liệu đồng bộ:** Vận hành trên nền tảng `React 19.3.0 / Vite 8.1.0 / MUI 9.4.0`, `FastAPI 0.141.1 (Python 3.13.15)` và `PostgreSQL 18.6 (pgvector 0.8.6)` với **65 bảng dữ liệu** và máy trạng thái **22 trạng thái lượt khám** hoàn chỉnh.
2. **Quy trình lâm sàng – cận lâm sàng – viện phí – dược – nội trú khép kín:** Đã cài đặt đầy đủ 10 không gian làm việc trên Frontend cùng các quy tắc nghiệp vụ chặt chẽ ở Backend (khóa chỉnh sửa đơn vị/khoảng tham chiếu xét nghiệm, tự tính BMI và gợi ý Auto-Flag `HIGH/LOW`, tách biệt `AIResult` và `DoctorReview`, chặn phát thuốc khi hóa đơn chưa `PAID`).
3. **Chuỗi tối ưu AI X-quang ngực (`V1 → V4 E2`):** Hoàn tất tiền xử lý, huấn luyện đối chứng đến thế hệ **V4 E2** (Epoch 11), đạt `Macro PR-AUC = 60.62%` và `Macro ROC-AUC = 96.87%`, đi kèm trích xuất Grad-CAM thời gian thực cho ca bệnh DICOM chuẩn hóa.
4. **Kiểm định và tối ưu thực chiến sau kiểm thử:** Hoàn tất kiểm chứng tự động bằng Pytest (`40/40 PASS`), Selenium (`21/21 PASS`) và Artillery, giải quyết triệt để 6 lỗi thực tế về đồng hồ JWT, đăng nhập SĐT, hiệu năng N+1 SQL (tăng tốc `/hospital/departments` gấp **4.76 lần**) và cải tiến giao diện Xét nghiệm/Hàng đợi.


---

# 2. CƠ SỞ LÝ THUYẾT

## 2.1. Ý tưởng

Ý tưởng xuyên suốt của MedVision AI Platform là **kết hợp chặt chẽ quy trình quản lý bệnh viện khép kín hướng bệnh nhân (*Patient-Centric Digital Hospital*)** với **hệ thống hỗ trợ phân tích ảnh X-quang ngực bằng học sâu có khả năng giải thích (*Explainable Multi-Label Deep Learning*)**:

1. **Một dòng dữ liệu xuyên suốt nhưng tách lớp an toàn:** Mọi lượt khám được gắn với một `Encounter` trung tâm đi qua chuỗi trạng thái hợp lệ kiểm soát bằng máy trạng thái. Các quyết định nhạy cảm (chẩn đoán lâm sàng, duyệt kết quả AI, xuất thuốc, cấp giường nội trú) đều phải vượt qua kiểm tra điều kiện tiên quyết, kiểm tra quyền RBAC và ghi nhận vào nhật ký kiểm toán bất biến `audit_logs`.
2. **Học sâu chuyên biệt cho X-quang đa nhãn mất cân bằng mạnh:** Trên phim X-quang ngực, một bệnh nhân có thể đồng thời mắc nhiều bất thường (*Multi-label*), trong khi các tổn thương hiếm (như *Atelectasis* hay *Pneumothorax*) chỉ chiếm dưới 1.5% tập dữ liệu. Thay vì huấn luyện trực tiếp từ ImageNet (`V1`) hay gắn thêm khối chú ý CBAM (`V2`), ý tưởng cốt lõi là **chuyển giao tri thức cùng miền X-quang ngực trên bộ CheXpert (`181.274` ảnh frontal)** (`V3`) kết hợp **hàm mất mát bất đối xứng (*Asymmetric Loss*) và trọng số số lượng mẫu hữu hiệu (*Effective Number*, $\beta = 0.99$)** (`V4 E2`) để cải thiện độ chính xác đồng đều trên cả các lớp hiếm.
3. **Minh bạch giữa gợi ý AI và quyết định của Bác sĩ:** Ngoài 14 điểm xác suất và quyết định Positive/Negative theo ngưỡng từng lớp, hệ thống sử dụng `Grad-CAM` chiếu ngược gradient về tầng đặc trưng cuối `features.norm5` để trực quan hóa vùng mô hình chú ý. Kết quả AI được lưu và hiển thị tách biệt hoàn toàn khỏi phiếu `DoctorReview` để bác sĩ toàn quyền thẩm định.

## 2.2. Cơ sở lý thuyết

### 2.2.1. Kiến trúc Web mô-đun 4 tầng và hàng đợi bất đồng bộ
- **Presentation Tier (SPA):** React 19 kết hợp TypeScript và MUI 9 xây dựng giao diện đơn trang phân rẽ theo 10 vai trò; ảnh DICOM 16-bit được dựng trực tiếp trên trình duyệt qua thư viện `@cornerstonejs/core` giúp giữ nguyên chi tiết dải tương phản y khoa mà không cần ép ảnh sang định dạng nén mất dữ liệu.
- **API Gateway & Domain Tier:** FastAPI bất đồng bộ (`async/await` với `SQLAlchemy 2.0 AsyncSession`) phân tách rõ Router, Schema validation (`Pydantic v2`), Repository và State Machine. Các tác vụ tốn thời gian (ingest metadata DICOM, chạy suy luận DenseNet121, gọi Hermes CDS Adapter) được đẩy vào **Celery Worker** qua **Redis Message Broker**, bảo đảm luồng phục vụ HTTP phản hồi nhanh.
- **Data Tier:** PostgreSQL 18.6 tích hợp phần mở rộng `pgvector 0.8.6` quản lý toàn bộ **65 bảng quan hệ** và lưu trữ vector biểu diễn lâm sàng; các thao tác tài chính và cấp giường nội trú dùng giao dịch nguyên tử (`Transaction`) để chống tranh chấp đồng thời.

### 2.2.2. Cơ chế xác thực Argon2, JWT HS256 và phân quyền RBAC
- **Băm mật khẩu và Token phiên làm việc:** Mật khẩu được băm bằng thuật toán **Argon2** (`argon2-cffi`) kháng tấn công phần cứng GPU/ASIC. Xác thực phiên dùng **JWT chuẩn HS256** kết hợp cặp `access_token` ngắn hạn và `refresh_token` xoay vòng gắn theo `session_id`, cấu hình dung sai lệch đồng hồ `leeway = 5 giây` nhằm tránh lỗi giả do dao động xung nhịp container.
- **Kiểm soát RBAC, Anti-IDOR và Rate Limiting:** Mỗi endpoint REST đều khai báo tường minh quyền truy cập thông qua `require(permission)` đối chiếu trên tập 35 quyền. Riêng đối với vai trò `PATIENT`, lớp truy vấn luôn ràng buộc điều kiện sở hữu theo `patient_id` gắn với người dùng hiện tại và trả về `404 Not Found` khi truy cập trái phép (kỹ thuật **Anti-IDOR** chống dò mã hồ sơ). Song song đó, Redis đếm số lần đăng nhập sai theo cặp định danh và IP để kích hoạt giới hạn tốc độ (`HTTP 429 Too Many Requests`) khi vượt quá 10 lần trong 15 phút.

### 2.2.3. Chuẩn ảnh y khoa DICOM và chuẩn hóa phân vị bền vững
Tệp ảnh **DICOM** (`.dcm`) đóng gói cả ma trận điểm ảnh nguyên thủy (độ sâu 10–16 bit `uint16`) và tập thẻ siêu dữ liệu (`PatientID`, `StudyInstanceUID`, `Modality`, `PhotometricInterpretation`). Để mạng nơ-ron học ổn định và miễn nhiễm với các ký tự chì hoặc nhiễu biên có giá trị cường độ cực đại:
1. Nếu `PhotometricInterpretation == "MONOCHROME1"`, đảo ngược cực tính cường độ theo công thức $I' = \max(I) - I$ để thống nhất quy ước vùng mô dày hiển thị sáng như `MONOCHROME2`.
2. Áp dụng **chuẩn hóa phân vị bền vững (*Robust Percentile Normalization*)** cắt giá trị cường độ vào đoạn $[P_{0.5\%}, P_{99.5\%}]$, đưa về $[0, 1]$, nội suy kích thước về $384 \times 384$ bằng thuật toán `INTER_AREA` và chuẩn hóa theo thống kê kỳ vọng, độ lệch chuẩn ImageNet.

### 2.2.4. Mạng nơ-ron DenseNet121, mô-đun CBAM và bài toán đa nhãn
- **DenseNet121:** Trong mỗi Dense Block, tầng thứ $\ell$ nhận đầu vào là phép nối (*concatenation*) bản đồ đặc trưng của toàn bộ các tầng trước đó:
  $$x_\ell = H_\ell([x_0, x_1, \dots, x_{\ell-1}])$$
  Cơ chế này giúp mạng vừa tái sử dụng đặc trưng biên chi tiết (như nốt nhỏ, vôi hóa) vừa bảo toàn đặc trưng cấu trúc tổng thể (bóng tim, quai động mạch chủ, vòm hoành) với kích thước trọng số gọn nhẹ (~80.68 MB). Ở tầng phân loại cuối, mạng xuất 14 giá trị logit độc lập và áp dụng hàm **Sigmoid** cho từng bất thường $c \in \{0, \dots, 13\}$:
  $$p_c = \sigma(z_c) = \frac{1}{1 + e^{-z_c}}$$
- **CBAM (Convolutional Block Attention Module):** Thực nghiệm đối chứng trên phiên bản `V2` ghép hai nhánh *Channel Attention* (AvgPool + MaxPool qua MLP dùng chung) và *Spatial Attention* (tích chập $7 \times 7$) nhằm đánh giá khả năng tái trọng số vùng nổi bật. Tuy nhiên, kết quả kiểm chứng cho thấy CBAM chưa cải thiện ổn định bằng chiến lược chuyển giao tri thức miền X-quang và tối ưu hàm mất mát.

### 2.2.5. Xử lý mất cân bằng dữ liệu: BCE pos_weight, Asymmetric Loss và Effective Number
Trong tập VinDr-CXR, ảnh bình thường (`No finding`) chiếm tới `70.71%` và nhiều nhãn bệnh lý xuất hiện rất ít (chỉ `12` ảnh dương tính trên tập validation cho *Atelectasis* và *Pneumothorax*). Ba giải pháp hàm mất mát được lý thuyết hóa gồm:
1. **`BCEWithLogitsLoss` giới hạn `pos_weight` (V1):** Cân bằng bằng hệ số $w_c = \min(N^-_c / N^+_c, 50)$ nhằm khuếch đại đóng góp gradient của mẫu dương hiếm.
2. **Asymmetric Loss — ASL (V3 & V4):** Giảm gradient lấn át từ hàng nghìn mẫu âm tính dễ đoán bằng cơ chế dịch xác suất (*probability shifting*) $p_{m,c} = \max(p_c - m, 0)$ với hệ số bất đối xứng $\gamma_- > \gamma_+$ ($\gamma_+ = 1, \gamma_- = 4, m = 0.05$).
3. **Effective Number Weighting (V4 E2):** Theo lý thuyết của Cui et al. (2019), khi số mẫu $n_c$ tăng lên, lượng thông tin mới bổ sung bão hòa theo cấp số nhân. Trọng số cân bằng theo số lượng mẫu hữu hiệu với hệ số làm mượt $\beta = 0.99$ được xác định như sau:
   $$E_{n_c} = \frac{1 - \beta^{n_c}}{1 - \beta}, \qquad w_c = \frac{1 - \beta}{1 - \beta^{n_c}}, \quad \beta = 0.99$$

### 2.2.6. Giải thích mô hình bằng Grad-CAM và các chỉ số đánh giá đa nhãn
- **Grad-CAM (*Gradient-weighted Class Activation Mapping*):** Để giải thích lý do mạng gán điểm cao cho lớp $c$, Grad-CAM lấy đạo hàm riêng của logit mục tiêu $y^c$ theo bản đồ đặc trưng kích hoạt cuối $A^k$ (tầng `features.norm5`), tính trọng số trung bình toàn cục trên miền không gian kích thước $Z = H \cdot W$ và tổng hợp qua hàm chỉnh lưu $\text{ReLU}$:
  $$\alpha_k^c = \frac{1}{Z}\sum_{i}\sum_{j} \frac{\partial y^c}{\partial A_{ij}^k}, \qquad L_{\text{Grad-CAM}}^c = \text{ReLU}\left(\sum_{k} \alpha_k^c A^k\right)$$
- **Hệ thống chỉ số đánh giá khoa học:** Trong bối cảnh mất cân bằng nghiêm trọng, báo cáo lấy **Macro PR-AUC (Macro AP)** và **Macro F1** làm thước đo trọng tâm vì đánh giá công bằng cả 14 bệnh lý ($1/14$ mỗi lớp); kết hợp theo dõi **Micro PR-AUC**, **Macro/Micro ROC-AUC**, **Brier Score** và **ECE (10 bins)** để kiểm định độ hiệu chuẩn xác suất; đồng thời đánh giá khả năng tập trung không gian qua **Pointing Accuracy** (điểm nóng cực đại của Grad-CAM rơi vào hộp bao bác sĩ) và **IoU Proxy**. Hai chỉ số định vị này phản ánh mức độ hợp lý của vùng chú ý chứ không thay thế mô hình phát hiện đối tượng (*Object Detection*) chuyên biệt.


---

# 3. THUẬT TOÁN TRIỂN KHAI

## 3.1. Phát biểu bài toán

Hệ thống MedVision AI Platform giải quyết đồng thời hai lớp bài toán liên thông: **Bài toán 1 — Điều phối quy trình bệnh viện số an toàn** và **Bài toán 2 — Phân loại đa nhãn 14 bất thường X-quang ngực kèm giải thích Grad-CAM**.

### 3.1.1. Bài toán 1: Điều phối Lượt khám và Kiểm soát Quyền Bệnh viện số
- **Đầu vào (Input):**
  - Thông tin xác thực người dùng $u = (\text{identity}, \text{password}, \text{role} \in \mathcal{R}, |\mathcal{R}| = 10)$, trong đó $\text{identity}$ có thể là email, tên đăng nhập hoặc số điện thoại đã chuẩn hóa (`0xxx` / `+84xxx`).
  - Hồ sơ tiếp đón bệnh nhân $p = (\text{full\_name}, \text{dob}, \text{citizen\_id}, \text{phone}, \text{bhyt}, \text{priority} \in \{\text{ROUTINE}, \text{URGENT}, \text{EMERGENCY}\})$.
  - Chuỗi thao tác nghiệp vụ hợp lệ theo từng vai trò: nhập sinh hiệu, tạo chỉ định xét nghiệm/CĐHA, ghi nhận kết quả xét nghiệm, tải tệp DICOM, kê đơn thuốc, thu viện phí, cấp/chuyển giường nội trú và bác sĩ thẩm định ký duyệt báo cáo.
- **Đầu ra (Output):**
  - Chuyển đổi trạng thái lượt khám hợp lệ $s_{\text{enc}} \in \mathcal{S}$ trên tập `22` trạng thái của máy trạng thái và phiếu hàng đợi $s_q \in \{\text{WAITING}, \text{CALLED}, \text{IN\_SERVICE}, \text{COMPLETED}, \text{SKIPPED}, \text{TRANSFERRED}\}$.
  - Phản hồi HTTP chuẩn xác (`200/201` khi hợp lệ; `401/403/404` khi vi phạm xác thực, RBAC hoặc Anti-IDOR; `409` khi nhảy cóc trạng thái hoặc gán trùng giường; `422` khi vi phạm kiểm tra hợp lệ dữ liệu; `429` khi vượt ngưỡng brute-force) kèm bản ghi `audit_logs` bất biến.

### 3.1.2. Bài toán 2: Phân loại 14 bất thường X-quang ngực và Sinh bản đồ Grad-CAM
- **Đầu vào (Input):**
  - Một tệp ảnh X-quang lồng ngực đơn khung hình $I_{\text{raw}}$ ở định dạng DICOM (`.dcm`/`.dicom`, grayscale `uint16`, `PhotometricInterpretation` dạng `MONOCHROME1` hoặc `MONOCHROME2`) hoặc tệp ảnh 2D chuẩn hóa đầu vào.
- **Đầu ra (Output):**
  - Tensor chuẩn hóa kích thước $X \in \mathbb{R}^{1 \times 3 \times 384 \times 384}$.
  - Vector xác suất 14 bất thường $\hat{\mathbf{y}} = [\hat{y}_0, \dots, \hat{y}_{13}] \in [0, 1]^{14}$ và vector nhãn quyết định nhị phân $\hat{\mathbf{d}} \in \{0, 1\}^{14}$ tương ứng với 14 bệnh lý: *Aortic enlargement, Atelectasis, Calcification, Cardiomegaly, Consolidation, ILD, Infiltration, Lung Opacity, Nodule/Mass, Other lesion, Pleural effusion, Pleural thickening, Pneumothorax, Pulmonary fibrosis*.
  - Bản đồ nhiệt giải thích chuẩn hóa $M^c \in [0, 1]^{384 \times 384}$ hòa trộn thang màu `COLORMAP_JET` ($0.6 \cdot I_{\text{gray}} + 0.4 \cdot M_{\text{RGB}}^c$) cùng danh sách các vùng bao tham chiếu (*pseudo-bboxes*).

## 3.2. Thuật toán

### 3.2.1. Máy trạng thái Encounter và Hàng đợi phòng khám (`state_machine.py`)
Để triệt tiêu lỗi thao tác sai trình tự (như phát hành báo cáo trước khi bác sĩ ký `DoctorReview`, cấp thuốc khi chưa thu tiền `PAID`, hoặc gán trùng hai bệnh nhân vào cùng một giường), hàm `transition_encounter` áp dụng đồ thị chuyển trạng thái đơn hướng bằng bảng băm tập kề `TRANSITIONS`:
1. Kiểm tra điều kiện $s_{\text{target}} \in \text{TRANSITIONS}[s_{\text{current}}]$. Nếu không hợp lệ, hệ thống hủy bỏ thao tác và trả về `409 Conflict` (`INVALID_ENCOUNTER_TRANSITION`).
2. Khi hợp lệ, cập nhật nguyên tử đồng thời `encounter.status = s_target`, thêm lịch sử chuyển trạng thái `EncounterEvent(from_state, to_state, actor_id, reason)` và ghi nhận `audit_logs` trong cùng giao dịch cơ sở dữ liệu.
3. Phiếu hàng đợi `QueueTicket` cũng tuân theo tập chuyển tiếp chặt chẽ: `WAITING` → `{CALLED, SKIPPED, TRANSFERRED}`; `CALLED` → `{IN_SERVICE, SKIPPED, TRANSFERRED}`; `IN_SERVICE` → `{COMPLETED, TRANSFERRED}`.

### 3.2.2. Thuật toán chuẩn hóa định danh SĐT và dung sai lệch đồng hồ JWT
- **Chuẩn hóa định danh đăng nhập (`auth/repository.py`):** Khi nhận chuỗi `identity`, hàm `by_identity` kiểm tra khớp trực tiếp theo `email` hoặc `username`. Nếu không tìm thấy, thuật toán loại bỏ dấu cách/gạch nối/chấm, chuyển đổi tiền tố `+84` hoặc `84` thành `0`, và lọc trong các tài khoản `PATIENT` đang hoạt động (`is_active = True`). Chỉ khi tập kết quả chứa **duy nhất 1 bản ghi** mới cho phép xác thực, giúp ngăn ngừa xung đột danh tính nếu có số điện thoại trùng trong dữ liệu cũ.
- **Khắc phục lệch đồng hồ JWT (`auth/security.py`):** Để tránh hiện tượng đồng hồ giữa tiến trình ký và kiểm tra token trong môi trường container dao động nhẹ (~0.5–1.3 giây) gây lỗi `ImmatureSignatureError`, hàm `decode_access` cấu hình tham số `leeway=timedelta(seconds=5)` bên cạnh cơ chế kiểm tra chữ ký `HS256` và thời hạn `exp` nghiêm ngặt.

### 3.2.3. Thuật toán gom truy vấn Bulk SQL loại bỏ N+1 Query (`hospital/routes.py`)
Trước tối ưu, endpoint `GET /api/v1/hospital/departments` thực hiện $1$ truy vấn lấy $K$ khoa rồi lặp từng khoa để truy vấn danh sách `Room` ($1 + K$ lượt SQL), làm thời gian đáp ứng tăng vọt lên `331.5 ms` và gây bão hòa CPU khi tải đồng thời. Thuật toán mới thay thế hoàn toàn vòng lặp bằng đúng **2 truy vấn `SELECT` độc lập** lấy toàn bộ `Department` và `Room` đang hoạt động, sau đó gom nhóm trong bộ nhớ bằng `defaultdict(list)` theo `department_id` với độ phức tạp $O(|V| + |E|)$, rút ngắn độ trễ trung bình còn **`69.6 ms`** (**nhanh hơn 4.76 lần**).

### 3.2.4. Pipeline tiền xử lý ảnh DICOM thành Tensor chuẩn hóa (`AI_model/inference.py`)
Quy trình `read_dicom` → `normalize_xray` → `prepare_tensor` duy trì tính nhất quán tuyệt đối giữa dữ liệu huấn luyện ngoại tuyến và suy luận trực tuyến:
1. Đọc luồng byte DICOM qua `pydicom.dcmread`, kiểm tra tính hợp lệ mảng 2 chiều (`ndim == 2`).
2. Nếu thẻ `PhotometricInterpretation == "MONOCHROME1"`, đảo cường độ $I \leftarrow \max(I) - I$.
3. Xác định cặp phân vị $p_{\text{low}} = P_{0.5\%}(I)$ và $p_{\text{high}} = P_{99.5\%}(I)$ (lùi về min/max nếu hai phân vị bằng nhau, ném lỗi an toàn nếu ảnh đồng nhất hoàn toàn).
4. Cắt biên và chuẩn hóa tuyến tính về $[0, 1]$:
   $$I_{\text{norm}} = \frac{\text{clip}(I, p_{\text{low}}, p_{\text{high}}) - p_{\text{low}}}{p_{\text{high}} - p_{\text{low}}}$$
5. Co kích thước về $384 \times 384$ bằng nội suy vùng `cv2.INTER_AREA`, chuyển đổi sang `uint8` $[0, 255]$, nhân bản 3 kênh và chuẩn hóa theo thống kê ImageNet:
   $$X_k = \frac{I_{\text{uint8}} / 255.0 - \mu_k}{\sigma_k}, \quad \mu = [0.485, 0.456, 0.406], \; \sigma = [0.229, 0.224, 0.225]$$

### 3.2.5. Thuật toán huấn luyện & suy luận V4 E2 (Effective Number Asymmetric Loss)
Mô hình **V4 E2** kế thừa trọng số backbone `DenseNet121` từ pha domain pretraining trên **CheXpert** (`181.274` ảnh frontal), thay tầng phân loại thành `Linear(1024 → 14)` và tinh chỉnh trên VinDr-CXR bằng Asymmetric Loss ($\gamma_+ = 1, \gamma_- = 4, m = 0.05$) nhân trọng số Effective Number ($\beta = 0.99$):
$$\mathcal{L}_{\text{ASL}, c}(z_c, y_c) = - y_c (1 - p_c)^{\gamma_+} \log(p_c) - (1 - y_c) (p_{m,c})^{\gamma_-} \log(1 - p_{m,c}), \quad p_{m,c} = \max(p_c - 0.05, 0)$$
$$\mathcal{L}_{\text{V4-E2}} = \frac{1}{14}\sum_{c=0}^{13} w_c^{\text{eff}} \cdot \mathcal{L}_{\text{ASL}, c}(z_c, y_c), \qquad w_c^{\text{eff}} = \frac{1 - 0.99}{1 - 0.99^{n_c}}$$
Khi suy luận, mỗi lớp $c$ được so sánh với ngưỡng quyết định tối ưu riêng $\tau_c$ lưu trong `thresholds_v4.json` (khóa `"E2"`): $\hat{d}_c = \mathbb{I}(p_c \ge \tau_c)$.

### 3.2.6. Thuật toán sinh bản đồ nhiệt Grad-CAM và tách Pseudo-BBox
Trong hàm `generate_gradcam_for_class` (`AI_model/inference.py`):
1. Đăng ký `forward_hook` tại lớp `model.features.norm5` (kích thước feature map $1024 \times 12 \times 12$) và `tensor.register_hook` để thu gradient.
2. Cho `input_tensor` đi qua mạng thu `logits` rồi lan truyền ngược `logits[0, class_index].backward()`.
3. Tính trung bình toàn cục gradient $\alpha_k^c$, tổng hợp qua $\text{ReLU}$, nội suy song tuyến tính (`bilinear`) lên $384 \times 384$ và chuẩn hóa Min-Max về $[0, 1]$ để hòa trộn thang màu `COLORMAP_JET`.
4. Hàm `extract_pseudo_bboxes_from_cam` áp ngưỡng nhị phân $M^c \ge 0.5$ và tách thành phần liên thông 8-hướng (`cv2.connectedComponentsWithStats`), giữ lại các vùng có diện tích $\ge 1\%$ khung hình làm hộp bao tham chiếu trực quan.

### 3.2.7. Hệ thống sơ đồ Phân tích & Thiết kế Hệ thống (PTTK)

Các sơ đồ dưới đây mô tả trực quan hóa toàn bộ kiến trúc đa tầng, tác nhân, quy trình nghiệp vụ và mô hình dữ liệu quan hệ của MedVision AI Platform, bảo đảm khớp hoàn toàn với mã nguồn triển khai thực tế:

- **Kiến trúc 4 tầng và Ranh giới tích hợp:** Minh họa cách tách biệt giữa lớp hiển thị React/Cornerstone3D, API FastAPI, hàng đợi Celery/Redis, CSDL PostgreSQL 65 bảng, AI Vision Service và ranh giới mô phỏng Hermes CDS.
- **Sơ đồ Use Case (`UC-01` → `UC-20`) và Ma trận RBAC:** Biểu diễn 10 tác nhân tương tác với 20 ca sử dụng chính cùng hệ thống bảo vệ 35 quyền.
- **Biểu đồ Hoạt động Ngoại trú & CĐHA/AI/Nội trú:** Trình bày dòng trạng thái thực tế theo `state_machine.py` và nguyên tắc tách biệt `AIResult` vs `DoctorReview`.
- **Biểu đồ Tuần tự (Sequence Diagram):** Thể hiện trình tự gọi REST API `/api/v1/...` và xử lý bất đồng bộ qua Celery.
- **Mô hình Dữ liệu ERD (PostgreSQL 18.6):** Tổ chức 65 bảng theo 6 cụm nghiệp vụ (*Bounded Contexts*) liên kết chặt chẽ qua khóa ngoại.


---

# 4. CHƯƠNG TRÌNH VÀ KẾT QUẢ

## 4.1. Tổ chức chương trình

Toàn bộ mã nguồn dự án được tổ chức rõ ràng thành hai phân hệ phối hợp qua API và hàng đợi tác vụ bất đồng bộ:

- **Phân hệ Web Platform (`backend/`, `frontend/`, `verification/`):**
  - `backend/app/modules/`: Phân chia thành 10 mô-đun nghiệp vụ độc lập (`auth`, `admin`, `patients`, `hospital`, `imaging`, `studies`, `ai`, `hermes`, `reports`, `audit`), kèm lớp `integrations/hermes/`, hàng đợi `workers/tasks.py` (Celery) và mô hình CSDL `db/models.py` (**65 bảng** PostgreSQL).
  - `backend/tests/`: Bộ kiểm thử đơn vị và tích hợp Pytest (`40` hàm kiểm thử trên `10` tệp).
  - `frontend/src/features/`: Giao diện React 19 phân chia theo không gian vai trò (`auth`, `hospital`, `doctor`, `studies`, `imaging`, `patient`, `admin`, `public`) cùng cấu hình đa ngôn ngữ `i18n/locales/{vi,en}/`.
  - `verification/`: Lưu bộ kịch bản kiểm thử trình duyệt Selenium WebDriver, cấu hình kiểm thử tải Artillery (`01-baseline` → `04-spike`), bộ công cụ tạo sơ đồ và bằng chứng kiểm chứng.
- **Phân hệ Mô hình AI và Dịch vụ suy luận (`AI_model/`, `ai_service/`):**
  - `AI_model/`: Gồm `inference.py` (tiền xử lý DICOM, suy luận DenseNet121/CBAM, trích xuất Grad-CAM và pseudo-bbox), `model_registry.py` (quản lý 6 cấu hình `v1`, `v2`, `v3`, `e0`, `e1`, `e2`), ứng dụng trực quan hóa `app.py`, bộ khung `models/` và cấu hình ngưỡng `thresholds_v4.json`.
  - `ai_service/`: Dịch vụ FastAPI đóng gói mô hình suy luận cho container Docker `medvision-ai-service-1`.
  - `STEP12_threshold_analysis/` và `STEP15D_final_research/`: Lưu toàn bộ kết quả đánh giá định lượng, kiểm tra hiệu chuẩn và kiểm chứng Export Parity cho thế hệ **V4 E2**.

---

## 4.2. Ứng dụng học máy ở trong chương trình

### 4.2.1. Phân tích & xử lý dữ liệu VinDr-CXR / VinBigData và CheXpert
- **Tập VinBigData (`VinDr-CXR`):** Gồm `15.000` ảnh train DICOM (`uint16`, `67.914` annotations từ `17` bác sĩ X-quang, mỗi ảnh `3` bác sĩ đọc độc lập). Trong đó `10.606` ảnh `No finding` (`70,71%`) và `4.394` ảnh `Abnormal` (`29,29%`), phân bố mất cân bằng rất mạnh (ví dụ *Aortic enlargement* `3.067` ảnh `20,45%`, *Cardiomegaly* `2.300` ảnh `15,33%`, nhưng *Atelectasis* chỉ `186` ảnh `1,24%` và *Pneumothorax* chỉ `96` ảnh `0,64%`).
- **Quy tắc đồng thuận (Majority Consensus) & Chia tập:** Nhãn dương tính được xác nhận khi có **ít nhất 2/3 bác sĩ đồng thuận**. Sau khi loại bỏ `42` ảnh *uncertain-only*, còn lại **`14.958` ảnh sạch**, được chia bằng `MultilabelStratifiedShuffleSplit` (không chồng lấp bệnh nhân/ảnh) thành `11.966` ảnh Train (`8.502` Normal, `3.464` Abnormal) và `2.992` ảnh Validation (`2.104` Normal, `888` Abnormal; chứa **`1.762` cặp image–finding dương tính** có khung bao bác sĩ phục vụ đánh giá localization).
- **Tập CheXpert:** Gồm `181.274` ảnh frontal train và `9.736` ảnh validation (overlap = 0) phục vụ giai đoạn *domain pretraining* cho `V3` và `V4`.

### 4.2.2. Cấu hình siêu tham số & Tiến hóa hiệu năng từ V1 đến V4 E2
- **Thiết lập huấn luyện thực tế:** Toàn bộ các thế hệ đều sử dụng kích thước đầu vào $384 \times 384$, nội suy `INTER_AREA`, trình tối ưu `AdamW`, độ chính xác hỗn hợp (`torch.amp`) và cắt chuẩn hóa phân vị `[0.5%, 99.5%]`. Phiên bản `V1` sử dụng `lr = 1e-4`, `weight_decay = 1e-4`, `batch = 32`, `BCEWithLogitsLoss` (`pos_weight` chặn trên `50`), đạt cực đại tại Epoch 8. Phiên bản `V2` bổ sung khối `CBAM` sau backbone (Epoch 7). Phiên bản `V3` áp dụng `differential learning rate` (`backbone = 3e-5`, `classifier = 1e-4`) kèm `Cosine Scheduler` trên nền trọng số CheXpert (Epoch 5) fine-tune bằng Asymmetric Loss ($\gamma_+ = 1, \gamma_- = 4, m = 0.05$) đến Epoch 7. Phiên bản `V4` mở rộng thực nghiệm có kiểm soát `E0` (ASL đối chứng, Epoch 9), `E1` (ASL + Sqrt Weight, Epoch 9) và `E2` (ASL + Effective Number $\beta = 0.99$, Epoch 11 — chọn làm `DEFAULT_MODEL_ID = "e2"`).

| Phiên bản | Kiến trúc & Pipeline | Hàm Loss / Trọng số | Macro PR-AUC | Micro PR-AUC | Macro ROC-AUC | Micro ROC-AUC | Macro F1 | Vai trò |
|---|---|---|---:|---:|---:|---:|---:|---|
| **V1** | `DenseNet121` (ImageNet → VinBig, Ep 8) | `BCEWithLogitsLoss` + `pos_weight` (cap 50) | 53.68% | 64.73% | 95.98% | 97.25% | 55.34% | Baseline chuẩn |
| **V2** | `DenseNet121 + CBAM` (Ep 7) | `BCEWithLogitsLoss` + Attention | 52.07% | 68.00% | 96.03% | 97.28% | 54.07% | Ablation CBAM |
| **V3** | `DenseNet121` (CheXpert Ep 5 → VinBig Ep 7) | Masked ASL → ASL ($\gamma_+=1,\gamma_-=4,m=0.05$) | 57.56% | 79.29% | 96.68% | 97.94% | 57.71% | Nền tảng Transfer |
| **V4 E0** | `DenseNet121` Control (Ep 9) | ASL tiêu chuẩn (khung V4) | 58.91% | **79.34%** | 96.87% | **98.01%** | 59.28% | Đối chứng V4 |
| **V4 E1** | `DenseNet121` Sqrt Weight (Ep 9) | ASL + Trọng số căn bậc hai nghịch đảo | 60.48% | 78.99% | **96.91%** | 97.99% | 60.27% | Cân bằng nhẹ |
| **V4 E2** | `DenseNet121` Effective Number (Ep 11) | **ASL + Effective Number ($\beta=0.99$)** | **60.62%** | 79.11% | 96.87% | 97.89% | **61.30%** | **Model chính** |

- **Kết quả Localization và Export Parity (V4 E2):** Trên `1.762` cặp ảnh–bệnh lý dương tính có bounding box tham chiếu, V4 E2 đạt **`Macro Pointing Accuracy = 58.49%`** (vượt V1 `54.09%`, V2 `53.53%`, V3 `55.44%`), `Micro Pointing = 56.07%`, `Macro IoU Top-10% = 24.23%`. Kiểm tra tính đồng nhất sau đóng gói trên `94` ảnh cho kết quả **`PASS`**, sai lệch xác suất lớn nhất `max_abs_diff = 0.000243` và **`0` lần đảo nhãn quyết định**.

---

## 4.3. Ứng dụng kiểm thử

Hệ thống Web được kiểm định độc lập qua 4 lớp công cụ kết hợp bộ `94` Test Case truy vết theo 28 yêu cầu chức năng (`MedVision_Final_Test_Cases.xlsx`):

1. **Backend Unit/Integration (`Pytest 9.1.1 + Ruff + Mypy`):** Phát hiện và khắc phục triệt để lỗi đồng hồ container lệch nhẹ `401 ImmatureSignatureError` (`leeway = 5s`), bổ sung kiểm tra SĐT chuẩn hóa, validator chặn chuỗi trắng trên `ResultInput` và truy vấn Bulk SQL; kết quả đạt **40/40 PASSED (`77.95s`)**, **Ruff 0 lỗi**, **Mypy 0 lỗi trên 91 tệp**.
2. **Frontend Build (`TypeScript 7.0.2 + Vite 8.1.0`):** Biên dịch sạch `2.526` modules trong `4.47s`, `0` lỗi kiểu.
3. **E2E Trình duyệt (`Selenium WebDriver 4.52 + Chrome CDP`):** Kiểm thử tự động **21 kịch bản** (`SEL-PUB-01` → `SEL-RESP-01`) đi qua đủ **10 vai trò**, kiểm tra đăng nhập SĐT `0988861675`, form Xét nghiệm 2 bước, tải DICOM + AI Vision + Hermes Mock, `DoctorReview` ký duyệt, thu ngân, phát thuốc, cấp/chuyển giường, Anti-IDOR `404` và Responsive CDP trên 4 độ rộng (`1440px`, `768px`, `390px`, `360px`) — kết quả **21/21 PASSED**.
4. **Kiểm thử tải & Rate-Limit (`Artillery 2.0.34`):** Sau tối ưu N+1 SQL ở `/hospital/departments` (giảm độ trễ trung bình từ `331.5ms` xuống `69.6ms`), kịch bản `01-baseline` đạt `0.0%` lỗi (`p95 = 1,107.9ms`), kịch bản `02-load` tăng lượng phản hồi `HTTP 200` lên `9.3 lần` (`210 → 1,956`) và giảm tỷ lệ lỗi từ `70.297%` xuống **`3.976%`**; `Auth Rate-Limit Probe` chặn brute-force chính xác bằng `HTTP 429` từ lần sai thứ 11.

---

## 4.4. Ngôn ngữ cài đặt

| Thành phần | Ngôn ngữ & Nền tảng | Thư viện & Phiên bản xác minh thực tế |
|---|---|---|
| **Frontend Web** | TypeScript `7.0.2`, Vite `8.1.0` | `react@19.3.0`, `@mui/material@9.4.0`, `@cornerstonejs/core@5.8.2`, `@tanstack/react-query@5.102.8`, `react-router-dom@7.18.3`, `zustand@5.0.15`, `i18next@^26.4.2`, `qrcode.react@4.2.0` |
| **Backend Web & Worker** | Python `3.13.15` | `fastapi==0.141.1`, `SQLAlchemy==2.0.52`, `pydantic==2.13.5`, `alembic==1.19.2`, `uvicorn==0.52.4`, `psycopg[binary]==3.3.5`, `celery==5.6.3`, `redis==8.1.0`, `PyJWT==2.14.0`, `argon2-cffi==25.1.0`, `pydicom==3.0.2`, `httpx==0.28.1` |
| **AI Service & Demo** | Python `3.13` / PyTorch | `torch==2.8.0`, `torchvision==0.23.0`, `numpy==2.2.6`, `opencv-python-headless==4.12.0.88`, `Pillow==11.3.0`, `pydicom==3.0.2`, `streamlit>=1.35,<2` |
| **CSDL & Hạ tầng** | Docker Compose (7 services) | PostgreSQL `18.6` (`pgvector 0.8.6`), Redis `8.2.9` |
| **Kiểm thử (QA)** | Python, Node.js, Chrome | `pytest 9.1.1`, `ruff`, `mypy`, `selenium 4.52.0`, `artillery 2.0.34` |

---

## 4.5. Kết quả

### 4.5.1. Giao diện chính của chương trình
Trình bày toàn bộ các giao diện vận hành thực tế đã kiểm thử trên Chrome qua Selenium (Trang chủ, Màn Login trước/sau sửa tương phản & hỗ trợ SĐT, Wizard Tiếp đón 7 bước, Hàng đợi STT trước/sau sửa tràn badge, Bác sĩ khám BMI & CDS, Xét nghiệm 2 bước trước/sau nâng cấp, KTV CĐHA tải DICOM + AI Vision, Bác sĩ thẩm định & ký phát hành, Thu ngân, Kho Dược, Nội trú, Cổng Bệnh nhân và kiểm thử Responsive 390px/360px).

### 4.5.2. Kết quả thực thi của chương trình
Tổng hợp đường cong Loss và Validation Macro PR-AUC qua các thế hệ `V1`–`V4 E2`, bảng hiệu năng chi tiết trên từng bệnh lý trong 14 nhãn của `V4 E2` (với nổi bật *Pleural effusion* AP `92.88%`, *Aortic enlargement* `92.87%`, *Cardiomegaly* `90.86%`, *Pneumothorax* `88.55%`), **hai ca kiểm chứng suy luận thực tế trên ảnh DICOM thật bằng trọng số V4 E2 kèm Grad-CAM và Pseudo-BBox** (*Cardiomegaly* `0.830` POS và *Pleural effusion* `0.973` POS), cùng kết quả cải thiện hiệu năng Artillery trước và sau tối ưu N+1 SQL.

### 4.5.3. Nhận xét đánh giá
- **Ưu điểm:** Liên thông đầy đủ luồng nghiệp vụ bệnh viện 10 vai trò trên kiến trúc Web hiện đại; bảo mật RBAC/Anti-IDOR/Audit Log chặt chẽ; tối ưu N+1 SQL cải thiện tốc độ API rõ rệt; mô hình AI V4 E2 nâng `Macro PR-AUC` từ `53.68%` lên `60.62%` kèm Grad-CAM giải thích minh bạch và bảo toàn nguyên tắc tách biệt `AIResult` vs `DoctorReview`.
- **Hạn chế khách quan:** (1) Về AI: chưa có tập test độc lập hoàn toàn tách khỏi tập validation, chỉ số `Macro ECE = 0.1679` đòi hỏi hiệu chuẩn xác suất thêm trước khi diễn giải lâm sàng trực tiếp, các lớp cực hiếm (`12` mẫu validation) dễ dao động; (2) Về Web/Hạ tầng: cấu hình Docker phát triển chạy đơn tiến trình `uvicorn --reload` nên bão hòa ở ngưỡng tải cao Stress/Spike (`>50–80 VUs/s`), Hermes đang ở chế độ mô phỏng Mock, và chưa tích hợp thực tế thiết bị DICOM cổng `104`, BHYT quốc gia, SMS OTP thật hay biểu đồ sinh hiệu điều dưỡng hàng ngày (`TC-INP-04`).


---

# 5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 5.1. Kết luận

Qua quá trình phân tích, thiết kế, xây dựng và kiểm định toàn diện trên cả **Nền tảng Web Bệnh viện số** và **Hệ thống AI phân tích X-quang ngực**, Nhóm 2 (Lớp `23T_Nhat1`) đã hoàn thành vững chắc các mục tiêu trọng tâm:
1. Triển khai hoàn chỉnh hệ thống Web theo kiến trúc 4 tầng với `65` bảng PostgreSQL 18.6, `10` vai trò / `35` quyền RBAC chặt chẽ, bảo vệ dữ liệu bệnh nhân Anti-IDOR `404` và máy trạng thái `22` trạng thái bảo toàn đúng trình tự nghiệp vụ bệnh viện.
2. Hoàn thành chuỗi thực nghiệm có kiểm soát `V1 → V2 → V3 → V4 (E0, E1, E2)` trên tập dữ liệu chuẩn VinDr-CXR (`14.958` ảnh sạch) kết hợp pretrain miền X-quang CheXpert (`181.274` ảnh frontal), đưa chỉ số **`Macro PR-AUC`** từ `53.68%` (V1) lên **`60.62%` (V4 E2)** cùng `Macro ROC-AUC = 96.87%`, tích hợp trực quan hóa Grad-CAM thời gian thực và kiểm chứng `Export Parity` (`94` ảnh, `0` lần đảo nhãn).
3. Kiểm chứng phần mềm đa tầng bằng `Pytest` (`40/40 PASS`), `tsc/Vite` (`2.526` modules sạch lỗi), `Selenium WebDriver` (`21/21 PASS` qua 10 vai trò và 4 kích thước Responsive), `Artillery` (giảm tỷ lệ lỗi Load từ `70.297%` xuống `3.976%`, chặn brute-force `HTTP 429`) và khắc phục triệt để 6 lỗi thực tế có minh chứng trước/sau.

## 5.2. Hướng phát triển

1. **Mở rộng hạ tầng Production đa tiến trình:** Cấu hình `gunicorn/uvicorn --workers 4+` phía sau Nginx và PgBouncer để nhân khả năng chịu tải đồng thời khi lưu lượng truy cập tăng cao.
2. **Kích hoạt Hermes Live & Chứng cứ bất biến:** Kết nối máy chủ Hermes thực tế (`POST /v1/assess`) thông qua lớp `HermesAdapter`, bảo vệ khóa qua Secret Manager và hoàn thiện chế độ xác thực chứng cứ bất biến mà vẫn giữ quyền quyết định cuối cùng cho bác sĩ.
3. **Nâng cấp mô hình AI lên phân giải 512 × 512 & Hiệu chuẩn độc lập:** Thử nghiệm huấn luyện ở độ phân giải cao hơn để nhận diện tốt hơn các tổn thương nhỏ (*Calcification*, *Nodule/Mass*), áp dụng hiệu chuẩn xác suất (*Temperature Scaling* / *Isotonic Calibration*) trên tập tách biệt và đánh giá trên một tập dữ liệu kiểm thử ngoại vi độc lập (*External Validation*).
4. **Hoàn thiện tính năng bệnh viện mở rộng (Giai đoạn 2):** Bổ sung biểu đồ theo dõi sinh hiệu điều dưỡng nội trú hàng ngày (`TC-INP-04`), kết nối máy chủ PACS Orthanc qua chuẩn DICOM `C-STORE / C-MOVE` (cổng `104`), tích hợp cổng thanh toán VietQR Webhook sandbox và SMS OTP có bảo vệ giới hạn tốc độ kép.

---

## TÀI LIỆU THAM KHẢO

[1] H. Q. Nguyen et al., "VinDr-CXR: An open dataset for chest X-ray image analysis," *Scientific Data*, vol. 9, no. 1, p. 429, 2022, doi: 10.1038/s41597-022-01498-w.
[2] G. Huang, Z. Liu, L. Van Der Maaten, and K. Q. Weinberger, "Densely Connected Convolutional Networks," in *Proc. IEEE Conf. Computer Vision and Pattern Recognition (CVPR)*, 2017, pp. 4700–4708.
[3] J. Irvin et al., "CheXpert: A Large Chest Radiograph Dataset with Uncertainty Labels and Expert Comparison," in *Proc. AAAI Conf. Artificial Intelligence*, vol. 33, no. 01, 2019, pp. 590–597.
[4] S. Woo, J. Park, J. Y. Lee, and I. S. Kweon, "CBAM: Convolutional Block Attention Module," in *Proc. European Conf. Computer Vision (ECCV)*, 2018, pp. 3–19.
[5] T. Ridnik et al., "Asymmetric Loss For Multi-Label Classification," in *Proc. IEEE/CVF Int. Conf. Computer Vision (ICCV)*, 2021, pp. 82–91.
[6] Y. Cui, M. Jia, T.-Y. Lin, Y. Song, and S. Belongie, "Class-Balanced Loss Based on Effective Number of Samples," in *Proc. IEEE/CVF Conf. Computer Vision and Pattern Recognition (CVPR)*, 2019, pp. 9268–9277.
[7] R. R. Selvaraju et al., "Grad-CAM: Visual Explanations from Deep Networks via Gradient-Based Localization," in *Proc. IEEE Int. Conf. Computer Vision (ICCV)*, 2017, pp. 618–626.
[8] S. Ramírez, *FastAPI Framework Documentation (v0.141)*, Tiangolo. [Online]. Available: https://fastapi.tiangolo.com/
[9] M. Bayer, *SQLAlchemy 2.0 Documentation — Asynchronous I/O (asyncio)*, SQLAlchemy. [Online]. Available: https://docs.sqlalchemy.org/
[10] Meta Platforms & Open Health Imaging Foundation, *React 19 Documentation* & *Cornerstone3D DICOM Medical Imaging Toolkit*. [Online]. Available: https://react.dev/ and https://www.cornerstonejs.org/
[11] NEMA PS3 / ISO 12052, *Digital Imaging and Communications in Medicine (DICOM) Standard*, National Electrical Manufacturers Association, Rosslyn, VA, USA.

---

## PHỤ LỤC

*(Trích đoạn mã nguồn thực tế từ phân hệ Web Platform và phân hệ AI Model của MedVision AI Platform.)*
- **Phụ lục A:** Máy trạng thái điều phối lượt khám & Hàng đợi (`backend/app/modules/hospital/state_machine.py`)
- **Phụ lục B:** Xác thực JWT chịu lệch đồng hồ 5 giây (`backend/app/modules/auth/security.py`)
- **Phụ lục C:** Tối ưu Bulk SQL `/hospital/departments` & Validator `ResultInput` (`backend/app/modules/hospital/routes.py` & `schemas.py`)
- **Phụ lục D:** Chuẩn hóa ảnh DICOM `MONOCHROME1` & Phân vị `[0.5%, 99.5%]` (`AI_model/inference.py`)
- **Phụ lục E:** Trích xuất bản đồ nhiệt Grad-CAM trên `features.norm5` (`AI_model/inference.py`)
