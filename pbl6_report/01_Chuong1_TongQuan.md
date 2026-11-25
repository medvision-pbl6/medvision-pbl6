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
