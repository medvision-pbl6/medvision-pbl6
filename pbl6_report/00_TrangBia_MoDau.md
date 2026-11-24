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
