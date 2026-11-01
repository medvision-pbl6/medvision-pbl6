# BÁO CÁO TỔNG QUAN HỆ THỐNG MEDVISION AI PLATFORM
**Hệ thống Bệnh viện Số & Nền tảng Hỗ trợ Chẩn đoán Hình ảnh Y khoa Thông minh**
*Tài liệu chuẩn bị bảo vệ đề tài tốt nghiệp / Chuyên đề Kỹ thuật Phần mềm & Trí tuệ Nhân tạo*

---

## 1. THÔNG TIN CHUNG DỰ ÁN

- **Tên dự án:** MedVision AI Platform (Hospital Information System & Smart Medical Vision Diagnosis Platform).
- **Mô hình kiến trúc nghiệp vụ:** Patient $\rightarrow$ Encounter $\rightarrow$ Care Workflow (Hospital Workflow V2).
- **Mục tiêu cốt lõi:**
  1. Số hóa toàn diện quy trình vận hành bệnh viện thông minh, khép kín từ tiếp đón, khám lâm sàng, cận lâm sàng, chẩn đoán hình ảnh, viện phí, phát thuốc đến quản lý điều trị nội trú.
  2. Tích hợp mô hình Trí tuệ Nhân tạo (Deep Learning) hỗ trợ phát hiện 14 chỉ dấu bệnh lý lồng ngực trên ảnh X-quang kỹ thuật số (DICOM) kèm bản đồ nhiệt trực quan hóa chú ý (Grad-CAM Heatmap).
  3. Đảm bảo an toàn y tế và đạo đức AI (Clinical Safety & AI Ethics): Phân định độc lập tuyệt đối giữa **Kết quả AI sơ bộ (AI Preliminary Inference)** và **Đánh giá Bác sĩ chuyên khoa (Doctor Official Review)**. Bác sĩ luôn là người phê duyệt và ký số báo cáo cuối cùng.
  4. Kiểm soát phân quyền truy cập dựa trên vai trò nghiêm ngặt (Fine-grained RBAC) và ghi vết toàn bộ hoạt động lâm sàng qua nhật ký kiểm toán bất biến (Immutable Audit Logging).

---

## 2. KIẾN TRÚC CÔNG NGHỆ (TECH STACK)

| Phân tầng hệ thống | Công nghệ sử dụng | Phiên bản khóa / Quy chuẩn | Vai trò & Trách nhiệm |
|---|---|---|---|
| **Frontend Web** | React, TypeScript, Vite, Tailwind CSS, TanStack Query, Radix UI, Lucide Icons | React 18, TS 5+, Tailwind v3/v4 | Giao diện Single Page Application (SPA), đa phân hệ workspace, tối ưu responsive đa thiết bị, đạt chuẩn tương phản tiếp cận WCAG AAA (9.92:1 trên #DEF0FA và 11.60:1 trên #FFFFFF) |
| **Backend API** | Python, FastAPI, Pydantic V2, SQLAlchemy 2.0 Async | Python 3.11+, FastAPI 0.115+ | Cung cấp RESTful API hiệu năng cao, xác thực JWT, thực thi RBAC đa tầng, kiểm soát logic chuyển trạng thái State Machine |
| **Hàng đợi & Tác vụ ngầm** | Celery, Redis Broker | Celery 5.3+, Redis 7.0+ Alpine | Xử lý bất đồng bộ các tác vụ nặng: Phân tích AI, xử lý ảnh DICOM, tạo báo cáo PDF, ghi log kiểm toán |
| **Cơ sở dữ liệu** | PostgreSQL | PostgreSQL 16.0+ | Lưu trữ dữ liệu quan hệ, ràng buộc toàn vẹn khóa ngoại, chỉ mục tìm kiếm tối ưu, hỗ trợ kiểu dữ liệu JSONB linh hoạt |
| **AI Computer Vision** | PyTorch, Torchvision, DenseNet121 | PyTorch 2.2+, Torchvision 0.17+ | Chạy mô hình mạng nơ-ron tích chập sâu (DenseNet121/TorchXRayVision) huấn luyện trên CheXNet/VinDr-CXR dự đoán 14 chỉ dấu lồng ngực, trích xuất Grad-CAM |
| **AI Clinical Reasoning**| Hermes Microservice | FastAPI, Python 3.11+ | Đưa ra nhận định lý luận y khoa bổ trợ, đối chiếu bằng chứng lâm sàng và chỉ định xét nghiệm bổ sung |
| **Chuẩn Kết Nối Y Tế** | DICOM (.dcm), HL7 / FHIR (Định hướng) | DICOM Standard, FHIR R4 Ready | Hỗ trợ đọc Metadata DICOM y khoa đầy đủ; cấu trúc CSDL sẵn sàng mở rộng liên thông HL7 FHIR |
| **Đóng gói & Vận hành** | Docker, Docker Compose | Docker Engine 24+, Compose v2 | Đóng gói môi trường đồng nhất 6 container độc lập: Frontend, Backend API, PostgreSQL, Redis, Celery Worker, PgAdmin |

---

## 3. PHÂN HỆ VAI TRÒ & NGHIỆP VỤ HỆ THỐNG (ACTORS & ROLES)

Hệ thống thiết kế chuẩn theo quy trình vận hành bệnh viện hiện đại với **10 Vai trò (Roles)** trong cấu hình RBAC backend và **9 Workspace chuyên trách** trên Frontend:

```
[Bệnh nhân (PATIENT)]
       │ (Đăng ký / Lấy STT)
       ▼
[Tiếp đón (RECEPTIONIST)] ──(Khởi tạo Encounter)──► [Phân luồng Phòng khám]
                                                           │
       ┌───────────────────────────────────────────────────┼──────────────────────────────────────────────────┐
       ▼                                                   ▼                                                  ▼
[Bác sĩ Lâm sàng (DOCTOR)]                    [Xét nghiệm (LAB_STAFF)]                          [Chẩn đoán Hình ảnh (IMAGING_STAFF)]
   - Khám & Ghi nhận sinh hiệu                   - Lấy mẫu & Nhận chỉ định                         - Tiếp nhận lượt chụp X-quang DICOM
   - Chỉ định Cận lâm sàng                       - Phân tích & Nhập chỉ số                         - Kích hoạt Hermes AI Engine
   - Xem kết quả Lab & AI                        - Ký xác nhận kết quả                             - Trích xuất bản đồ Grad-CAM
   - Hội chẩn & Kê đơn thuốc                                                                       - Chuyển Bác sĩ thẩm định
       │                                                                                                  │
       ├──────────────────────────────────────────────────────────────────────────────────────────────────┘
       │ (Kết luận điều trị)
       ▼
       ├───────────────────────────────────────────┬───────────────────────────────────────────┐
       ▼                                           ▼                                           ▼
[Ngoại trú: Kê đơn & Viện phí]        [Nội trú: Chỉ định Nhập viện]                  [Quản trị & Giám sát (ADMIN)]
   - [Thu ngân (CASHIER)]                - [Điều dưỡng / Nội trú (INPATIENT_STAFF)]     - Quản lý người dùng, phân quyền RBAC
     Xuất hóa đơn, thu tiền viện phí        Tiếp nhận khoa nội trú, cấp giường           - Giám sát tiến trình AI Inference
   - [Dược sĩ (PHARMACIST)]                 Theo dõi điều trị, chuyển buồng              - Tra cứu nhật ký kiểm toán (Audit Log)
     Kiểm tra đơn, phát thuốc xuất kho      Quyết toán và hoàn tất hồ sơ xuất viện       - Cấu hình danh mục bệnh viện & nội dung
```

### Chi tiết 10 Vai trò và Workspaces:
1. **PATIENT (Bệnh nhân):** Sử dụng Cổng bệnh nhân cá nhân (Patient Portal `/portal`) tra cứu số thứ tự khám, lịch hẹn, lịch sử khám bệnh, xem ảnh chụp X-quang và đơn thuốc điện tử.
2. **RECEPTIONIST (Nhân viên Tiếp đón):** Đăng ký thông tin bệnh nhân, tra cứu mã định danh y tế (Patient ID), tạo lượt khám (Encounter), phân buồng khám chuyên khoa và in phiếu tiếp đón tại `/reception`.
3. **DOCTOR (Bác sĩ Chuyên khoa / Lâm sàng):** Quản lý danh sách hàng đợi khám bệnh tại `/doctor`, khám và nhập sinh hiệu, tạo chỉ định xét nghiệm và chụp chiếu, đánh giá kết quả AI (Doctor Review), hội chẩn, kê đơn thuốc và kết luận điều trị.
4. **LAB_STAFF (Kỹ thuật viên Xét nghiệm):** Tiếp nhận chỉ định xét nghiệm từ bác sĩ tại `/lab`, cập nhật trạng thái lấy mẫu, nhập chỉ số phân tích sinh hóa/huyết học và trả kết quả về hồ sơ bệnh án.
5. **IMAGING_STAFF (Kỹ thuật viên Chẩn đoán Hình ảnh):** Tiếp nhận chỉ định chụp chiếu tại `/imaging`, tải lên tệp ảnh X-quang chuẩn DICOM, kích hoạt tiến trình AI phân tích tự động, kiểm tra bản đồ nhiệt Grad-CAM và chuyển bác sĩ thẩm định.
6. **CASHIER (Thu ngân / Kế toán Viện phí):** Tiếp nhận danh mục chi phí khám, xét nghiệm, chẩn đoán hình ảnh và tiền thuốc tại `/cashier/queue`; xuất phiếu thu và thu ngân sách ngoại trú/nội trú.
7. **PHARMACIST (Dược sĩ Bệnh viện):** Tiếp nhận đơn thuốc đã kê từ bác sĩ lâm sàng tại `/pharmacy`, kiểm tra tương tác thuốc, kiểm tra trạng thái thanh toán và thực hiện xuất kho, cấp phát thuốc cho người bệnh.
8. **INPATIENT_STAFF (Điều dưỡng / Quản lý Nội trú):** Tiếp nhận bệnh nhân có chỉ định nhập viện tại `/inpatient`, quản lý sơ đồ buồng giường theo từng khoa phòng, theo dõi diễn tiến điều trị hàng ngày và hoàn tất thủ tục xuất viện.
9. **ADMIN (Quản trị viên Hệ thống):** Toàn quyền cấu hình danh mục khoa phòng/giường bệnh, quản trị tài khoản nhân viên, cấu hình gán quyền RBAC, theo dõi trạng thái hàng đợi AI Inference và thanh tra nhật ký Audit Log tại `/admin`.
10. **STAFF (Cán bộ nhân viên chung - Backward-Compatibility Role):** Đóng vai trò tương thích ngược trong hệ thống, kế thừa quyền tiếp đón và điều phối nghiệp vụ, chia sẻ workspace Tiếp đón (`/reception/*`) và các route quản lý ảnh cũ (`/staff/*`).

---

## 4. TÓM TẮT KẾT QUẢ KIỂM THỬ CHÍNH THỨC (VERIFIED METRICS)

- **Số Test Case nghiệp vụ thiết kế:** **64 Test Cases** (PAT: 6, REC: 6, DOC: 8, LAB: 5, IMG: 6, BIL: 5, PHA: 5, INP: 6, ADM: 8, STF: 3, CROSS-ROLE: 6).
- **Số hàm / bước kiểm thử tự động (Automated Test Steps):** **65 steps** (35 Pytest Backend + 23 Playwright E2E + 7 Negative RBAC API checks).
- **Số lượt kiểm tra xác thực (Test Assertions):** **90+ assertions** (100% Pass).
- **Tình trạng an toàn thông tin:** **0 Lỗi nghiêm trọng P0 / P1**. Toàn bộ cơ chế xác thực JWT, cô lập dữ liệu bệnh nhân (Patient Data Isolation) và quyền ghi nhật ký kiểm toán hoạt động chính xác.
- **Lỗi mức độ P2 (Localization mismatch):** **ĐÃ KHẮC PHỤC HOÀN TOÀN (RESOLVED)**.
- **Bằng chứng kiểm thử lưu trữ:** **25 ảnh chụp màn hình độ nét cao** trên các thiết bị chuẩn (Mobile 360/390px, Tablet 768/1024px, Desktop 1440/1920px), toàn bộ log kiểm thử thực tế và tệp tổng kết cấu trúc JSON.

---

## 5. HỒ SƠ TÀI LIỆU KÈM THEO

Thư mục `docs/PROJECT-PRESENTATION/` bao gồm đầy đủ bộ hồ sơ:
1. `FINAL-VALIDATION-REPORT.md`: Báo cáo kiểm định tính nhất quán và toàn vẹn của hồ sơ dự án.
2. `MedVision_Project_Overview.md`: Báo cáo tổng quan dự án (tài liệu này).
3. `MedVision_PTTK.docx` & `MedVision_PTTK.pdf`: Tài liệu Phân tích và Thiết kế Hệ thống Toàn diện (Chương 1 đến Chương 10 kèm sơ đồ Use Case, Activity, Sequence, Component, ERD).
4. `MedVision_Test_Case.docx` & `MedVision_Test_Case.pdf`: Tài liệu Đặc tả và Danh mục Bộ Test Case Thực tế (Chi tiết 64 test cases, ma trận RTM, phản biện audit).
5. `MedVision_Test_Cases.xlsx`: Bảng tính Excel hoàn chỉnh với 21 Sheets chuẩn hóa định dạng, màu sắc phân loại và liên kết truy vết nghiệp vụ.
