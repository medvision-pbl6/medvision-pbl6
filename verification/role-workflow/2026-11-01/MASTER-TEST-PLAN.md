# MEDVISION AI PLATFORM — MASTER TEST PLAN
**Document ID:** MTP-2026-11-01  
**Target Environment:** Isolated Docker Test Environment (`medvision_postgres`, `medvision_redis`, `medvision_backend`, `medvision_frontend`, `medvision-worker-1`).  
**Audit Standard:** Healthcare Role-Based Testing & End-to-End Hospital Workflow Integrity.

---

## 1. Mục tiêu và Phạm vi Kiểm thử

1. Xác minh độc lập năng lực vận hành thực tế của MedVision AI Platform theo quy trình bệnh viện thông minh (Hospital Workflow V2).
2. Kiểm tra tính toàn vẹn và an toàn của cơ chế kiểm soát truy cập theo vai trò (RBAC) trên cả giao diện Web React và API Backend FastAPI.
3. Bảo đảm sự phân lập dữ liệu bệnh nhân (Patient Data Isolation), không để rò rỉ dữ liệu lâm sàng giữa các tài khoản người bệnh.
4. Đánh giá tính chính xác của máy trạng thái lượt khám (`EncounterStateMachine`) và nhật ký kiểm toán hệ thống (`AuditLog`).
5. Thẩm định trải nghiệm giao diện người dùng (UI/UX) theo tiêu chuẩn bệnh viện hiện đại (Premium Hospital Light Theme) trên 6 dải màn hình thiết bị.

---

## 2. Chiến lược & Nguyên tắc An toàn Dữ liệu

> [!IMPORTANT]
> **Data Safety Standard:** Toàn bộ quá trình kiểm thử chỉ sử dụng dữ liệu giả lập (Synthetic Test Data) với tiền tố định danh rõ ràng (`PK-*`, `E2E-*`, `SV-*`, `CL-*`, `CC*`, `BH*`). Tuyệt đối không xóa volumes hệ thống (`docker compose down -v`) hoặc thay đổi cấu hình bảo mật môi trường production.

- **Môi trường:** `APP_ENV=development`, `INTEGRATION_MODE=mock`.
- **Phương pháp kiểm thử:** 
  - Backend API & Unit/Integration Suite (`pytest`).
  - Browser CDP Automation (`scripts/verify-hospital-workflow-v2-full.mjs`, `scripts/audit-role-workflows-evidence.mjs`).
  - Phân tích mã nguồn và kiểm toán cấu hình bảo mật.

---

## 3. Danh mục Test Cases Chi tiết theo Từng Role

### 3.1. Role PATIENT (Cổng thông tin bệnh nhân)
| Mã Test | Tên Test Case | Điều kiện tiên quyết | Dữ liệu kiểm thử | Hành động & Kết quả mong đợi | Phương pháp | Mức độ |
|---|---|---|---|---|---|---|
| **PAT-01** | Xác thực & Quản lý phiên | Tài khoản bệnh nhân tồn tại | `patient1@example.com` | Đăng nhập thành công vào `/patient/today`, kiểm tra đăng xuất thu hồi phiên, làm mới phiên an toàn. | Browser CDP / API | P1 |
| **PAT-02** | Dashboard & Trạng thái khám | Có lượt khám đang diễn ra | Encounter synthetic | Hiển thị số thứ tự, phòng khám chỉ định, chỉ dẫn bước tiếp theo. | Browser CDP | P1 |
| **PAT-03** | Lịch sử lượt khám (`/patient/visits`) | Tài khoản có lịch sử khám | Lượt khám quá khứ | Hiển thị đầy đủ thông tin lượt khám của chính mình, không lộ dữ liệu người khác. | Browser CDP / API | P1 |
| **PAT-04** | Kết quả chẩn đoán công bố | Ca chụp đã có kết quả | Study DICOM | Chỉ xem được kết quả khi bác sĩ đã ký và phát hành (`RELEASED`). Không xem nội bộ `DRAFT`. | API / Browser | P0 |
| **PAT-05** | Báo cáo y khoa (`/patient/reports`) | Báo cáo lâm sàng | Report ID | Xem báo cáo `RELEASED`. Từ chối truy cập báo cáo của bệnh nhân khác (HTTP 404/403). | API / Browser | P0 |
| **PAT-06** | Hàng đợi & Chỉ dẫn phòng khám | Lượt khám đã intake | Queue Ticket | Số thứ tự đồng bộ với màn hình sảnh đón tiếp. | Browser CDP | P2 |
| **PAT-07** | Đăng nhập bằng mã QR | Cổng kết nối LAN/Public | Token QR | Mã QR chứa địa chỉ kết nối hợp lệ, LocalOnly chặn localhost sai trên mobile. | Browser CDP | P1 |

### 3.2. Role RECEPTIONIST (Tiếp đón & Phân luồng)
| Mã Test | Tên Test Case | Điều kiện tiên quyết | Dữ liệu kiểm thử | Hành động & Kết quả mong đợi | Phương pháp | Mức độ |
|---|---|---|---|---|---|---|
| **REC-01** | Tìm kiếm bệnh nhân | Đăng nhập `receptionist` | Tên/SĐT/Mã | Tìm thấy hồ sơ bệnh nhân, hiển thị tối thiểu thông tin cần thiết. | Browser CDP | P1 |
| **REC-02** | Đăng ký bệnh nhân mới | Quyền `patients.write` | Họ tên, ngày sinh, CCCD | Tạo hồ sơ bệnh nhân mới thành công, kiểm tra format CCCD/BHYT. | API / Browser | P1 |
| **REC-03** | Che giấu định danh (Masking) | Đăng nhập `receptionist` | Hồ sơ bệnh nhân | CCCD/BHYT hiển thị dạng che `048092******` trên giao diện tiếp đón. | Browser CDP | P0 |
| **REC-04** | Cấp tài khoản & Mật khẩu tạm | Bệnh nhân chưa có tài khoản | Tài khoản mới tạo | Trả về mật khẩu tạm an toàn, cờ `must_change_password=True`. | API / Browser | P1 |
| **REC-05** | Tạo lượt khám (`Encounter`) | Bệnh nhân đã đăng ký | Lý do khám, diện ưu tiên | Tạo encounter trạng thái `REGISTERED`, ghi nhận sự kiện vào `EncounterEvent`. | API / Browser | P1 |
| **REC-06** | Phân luồng tiếp nhận (`Intake`) | Encounter `REGISTERED` | Khoa, Phòng khám | Chuyển trạng thái sang `ROUTED` $\rightarrow$ `WAITING_CONSULTATION`, sinh số thứ tự. | API / Browser | P1 |
| **REC-07** | Quản lý hàng đợi phòng khám | Phòng khám có bệnh nhân | Queue ticket | Điều phối hàng đợi, gọi số, hiển thị đúng phòng khám. | Browser CDP | P2 |
| **REC-08** | Khôi phục mật khẩu bệnh nhân | Yêu cầu khôi phục | `password-recovery` | Tiếp đón xác minh và cấp lại mật khẩu tạm, thu hồi toàn bộ session cũ. | API / Browser | P1 |
| **REC-09** | Tóm tắt y tế tối thiểu | Quyền `encounters.read` | Patient ID | Chỉ hiển thị thông tin tiếp nhận cần thiết, không tự ý xem đơn thuốc cũ của khoa khác. | API / Browser | P0 |

### 3.3. Role DOCTOR (Bác sĩ chuyên khoa)
| Mã Test | Tên Test Case | Điều kiện tiên quyết | Dữ liệu kiểm thử | Hành động & Kết quả mong đợi | Phương pháp | Mức độ |
|---|---|---|---|---|---|---|
| **DOC-01** | Doctor Queue & Gọi bệnh nhân | Đăng nhập `doctor` | Hàng đợi phòng khám | Gọi bệnh nhân vào khám, chuyển vé sang `CALLED` và `IN_PROGRESS`. | Browser CDP | P1 |
| **DOC-02** | Xem bệnh sử lâm sàng | Bệnh nhân vào phòng | EMR Patient Context | Hiển thị bệnh sử, dị ứng, các lượt khám trước với định dạng chẩn đoán an toàn. | Browser CDP | P1 |
| **DOC-03** | Khám bệnh & Ghi nhận triệu chứng | Đang khám | Sinh hiệu, triệu chứng | Lưu thông tin khám lâm sàng, chuyển encounter sang `IN_CONSULTATION`. | Browser CDP | P1 |
| **DOC-04** | Chỉ định cận lâm sàng (`Orders`) | Quyền `orders.write` | Dịch vụ XN, CĐHA | Tạo chỉ định, phân luồng đến đúng phòng xét nghiệm / X-quang, trạng thái `ORDERS_PENDING`. | Browser CDP / API | P1 |
| **DOC-05** | Hội chẩn lại & Xem kết quả | Kết quả XN/CĐHA đã sẵn sàng | `RESULTS_READY` | Mở xem kết quả cận lâm sàng, đối chiếu trị số tham chiếu và ảnh chụp. | Browser CDP | P1 |
| **DOC-06** | Kết luận chẩn đoán (`Diagnosis`) | Khám hoàn tất | Mã ICD-10, Tên bệnh | Ghi nhận chẩn đoán chính thức (`is_final=True`), chuyển trạng thái `DIAGNOSED`. | Browser CDP / API | P1 |
| **DOC-07** | Phác đồ điều trị & Đơn thuốc | Quyền kê đơn | Danh mục thuốc, liều dùng | Kê đơn nhiều loại thuốc (`prescriptions[]`), tính toán số lượng, chuyển `WAITING_PAYMENT`. | Browser CDP / API | P1 |
| **DOC-08** | Quyết định nhập viện (`Admission`) | Ca bệnh cần theo dõi | Khoa nội trú, lý do | Bác sĩ gửi yêu cầu nhập viện, chuyển sang nhánh `ADMISSION_REQUESTED`. | Browser CDP / API | P1 |
| **DOC-09** | Hỗ trợ quyết định lâm sàng (CDS) | Encounter đang khám | DenseNet121 / Hermes | Trích xuất gợi ý cảnh báo AI, thể hiện rõ disclaimer y khoa, không thay thế chẩn đoán bác sĩ. | Browser CDP / API | P1 |
| **DOC-10** | Đánh giá phim AI (Doctor Review) | Ca chụp X-quang | AI Finding | Bác sĩ thực hiện `ACCEPT`, `EDIT`, `REJECT` hoặc `ADD` mà không làm thay đổi bản ghi AI gốc. | API / Browser | P0 |
| **DOC-11** | Ký duyệt & Phát hành báo cáo | Báo cáo hoàn thiện | Digital Signature | Ký duyệt báo cáo (`SIGNED`), phát hành ra cổng bệnh nhân (`RELEASED`). | API / Browser | P0 |

### 3.4. Role LAB_STAFF (Xét nghiệm y khoa)
| Mã Test | Tên Test Case | Điều kiện tiên quyết | Dữ liệu kiểm thử | Hành động & Kết quả mong đợi | Phương pháp | Mức độ |
|---|---|---|---|---|---|---|
| **LAB-01** | Hàng đợi chỉ định xét nghiệm | Đăng nhập `lab_staff` | Chỉ định category `LAB` | Hiển thị danh sách mẫu cần phân tích, sắp xếp theo mức độ ưu tiên (`URGENT`/`ROUTINE`). | Browser CDP | P1 |
| **LAB-02** | Bắt đầu tiếp nhận mẫu | Có chỉ định chờ | Order Item ID | Chuyển trạng thái item sang `IN_PROGRESS`, cập nhật encounter. | Browser CDP / API | P1 |
| **LAB-03** | Nhập kết quả xét nghiệm | Mẫu đang xử lý | Trị số, đơn vị, khoảng tham chiếu | Lưu kết quả (`value`, `flag`, `reference_range`), trạng thái chuyển `VERIFIED`. | Browser CDP / API | P1 |
| **LAB-04** | Đính kèm tệp kết quả | File PDF/ảnh xét nghiệm | Tệp đính kèm | Tải lên tài liệu lâm sàng (`ClinicalDocument`), kiểm tra hash SHA-256. | API / Browser | P1 |
| **LAB-05** | Hoàn tất chỉ định & Chuyển giao | Mọi item đã có kết quả | Order ID | Khi toàn bộ order items đạt `VERIFIED`, encounter tự động chuyển sang `RESULTS_READY`. | API / Browser | P1 |

### 3.5. Role IMAGING_STAFF (Chẩn đoán hình ảnh)
| Mã Test | Tên Test Case | Điều kiện tiên quyết | Dữ liệu kiểm thử | Hành động & Kết quả mong đợi | Phương pháp | Mức độ |
|---|---|---|---|---|---|---|
| **IMG-01** | Hàng đợi chụp X-quang | Đăng nhập `imaging_staff` | Chỉ định category `IMAGING` | Hiển thị danh sách ca chụp, phòng chụp được phân công (`CĐHA01`). | Browser CDP | P1 |
| **IMG-02** | Tạo ca chụp (`ImagingStudy`) | Item X-quang chờ | Order Item ID | Khởi tạo Study liên kết trực tiếp với Encounter và bệnh nhân. | Browser CDP / API | P1 |
| **IMG-03** | Tải lên ảnh chuẩn DICOM | File DICOM hợp lệ | `.dcm` format | Tải lên an toàn, trích xuất metadata (Modality, PatientID, StudyUID), khóa ảnh gốc. | API / Browser | P1 |
| **IMG-04** | Trình xem ảnh DICOM Viewer | Study có ảnh DICOM | WebGL / Canvas Viewer | Hỗ trợ phóng to, thu nhỏ, xoay, điều chỉnh tương phản Window/Level mượt mà. | Browser CDP | P2 |
| **IMG-05** | Tích hợp AI Inference | Ảnh X-quang ngực thẳng | Celery Worker / DenseNet121 | Gửi tác vụ AI, lưu trữ `AIResult` bất biến kèm bản đồ nhiệt Grad-CAM. | Backend Worker | P1 |
| **IMG-06** | Hoàn tất & Chuyển kết quả | Ca chụp hoàn tất | Study ID | Đánh dấu hoàn tất kỹ thuật, chuyển bác sĩ đọc phim và đánh giá review. | API / Browser | P1 |

### 3.6. Role CASHIER (Thu ngân viện phí)
| Mã Test | Tên Test Case | Điều kiện tiên quyết | Dữ liệu kiểm thử | Hành động & Kết quả mong đợi | Phương pháp | Mức độ |
|---|---|---|---|---|---|---|
| **BIL-01** | Hàng đợi thu ngân | Đăng nhập `cashier` | Hóa đơn `PENDING` | Xem danh sách bệnh nhân chờ quyết toán viện phí, gọi số quầy thu ngân. | Browser CDP | P1 |
| **BIL-02** | Kiểm tra chi tiết hóa đơn | Có hóa đơn | Invoice ID | Hiển thị chi tiết từng khoản: tiền khám, xét nghiệm, chẩn đoán hình ảnh, tiền thuốc. | Browser CDP | P1 |
| **BIL-03** | Xác nhận thanh toán đủ | Hóa đơn pending | Số tiền chính xác | Thu tiền thành công, trạng thái hóa đơn đổi sang `PAID`, encounter chuyển tiếp nhà thuốc. | Browser CDP / API | P1 |
| **BIL-04** | Khóa hóa đơn & Chống nộp thiếu | Hóa đơn đã thanh toán / Số tiền thiếu | Số tiền sai lệch | Từ chối thanh toán thiếu tiền (Underpayment) hoặc thanh toán lặp lại (Double pay). | API / Unit test | P0 |

### 3.7. Role PHARMACIST (Dược sĩ cấp thuốc)
| Mã Test | Tên Test Case | Điều kiện tiên quyết | Dữ liệu kiểm thử | Hành động & Kết quả mong đợi | Phương pháp | Mức độ |
|---|---|---|---|---|---|---|
| **PHA-01** | Hàng đợi cấp phát thuốc | Hóa đơn đã `PAID` | Đơn thuốc chờ cấp | Hiển thị danh sách đơn thuốc đã quyết toán tiền, thông tin người bệnh. | Browser CDP | P1 |
| **PHA-02** | Chuẩn bị thuốc (`Preparing`) | Đơn thuốc mới | Dispense ID | Chuyển trạng thái đơn sang chuẩn bị, kiểm tra tồn kho. | Browser CDP / API | P1 |
| **PHA-03** | Xác nhận cấp từng loại thuốc | Đang chuẩn bị | Từng dòng thuốc | Bắt buộc nhân viên xác nhận từng món thuốc (`items/{id}/dispense`), ghi nhận người thực hiện. | Browser CDP / API | P0 |
| **PHA-04** | Đơn thuốc sẵn sàng (`Ready`) | 100% thuốc đã xác nhận | Dispense ID | Chuyển trạng thái sang `READY` để gọi bệnh nhân nhận thuốc tại quầy. | Browser CDP / API | P1 |
| **PHA-05** | Hoàn tất cấp thuốc (`Dispensed`) | Bệnh nhân nhận thuốc | Dispense ID | Chuyển trạng thái sang `DISPENSED`, encounter hoàn tất chu trình ngoại trú (`COMPLETED`). | Browser CDP / API | P1 |

### 3.8. Role INPATIENT_STAFF (Quản lý nội trú)
| Mã Test | Tên Test Case | Điều kiện tiên quyết | Dữ liệu kiểm thử | Hành động & Kết quả mong đợi | Phương pháp | Mức độ |
|---|---|---|---|---|---|---|
| **INP-01** | Hàng đợi yêu cầu nhập viện | Bác sĩ chỉ định nhập viện | Admission ID | Tiếp nhận hồ sơ yêu cầu nhập viện, hiển thị chuyên khoa và lý do điều trị. | Browser CDP | P1 |
| **INP-02** | Xếp giường bệnh nhân | Giường còn trống | Bed ID | Xếp bệnh nhân vào giường khả dụng (`assign-bed`), đánh dấu giường có người nằm (`is_occupied=True`). | Browser CDP / API | P1 |
| **INP-03** | Chuyển giường nội bộ | Bệnh nhân đang nằm giường A | Bed ID mới (B) | Chuyển sang giường mới (`transfer-bed`), tự động giải phóng giường A và chiếm dụng giường B. | Browser CDP / API | P1 |
| **INP-04** | Xuất viện & Trả giường | Điều trị hoàn tất | Admission ID | Thực hiện xuất viện (`discharge`), giải phóng giường về trạng thái trống, hoàn tất encounter. | Browser CDP / API | P1 |

### 3.9. Role ADMIN (Quản trị hệ thống)
| Mã Test | Tên Test Case | Điều kiện tiên quyết | Dữ liệu kiểm thử | Hành động & Kết quả mong đợi | Phương pháp | Mức độ |
|---|---|---|---|---|---|---|
| **ADM-01** | Quản lý người dùng (`Users`) | Đăng nhập `admin` | User synthetic | Tạo mới, kích hoạt, vô hiệu hóa tài khoản và gán vai trò an toàn. | Browser CDP / API | P1 |
| **ADM-02** | Quản trị vai trò & quyền hạn | Quyền `admin.manage` | Role / Permission | Kiểm tra ma trận phân quyền, không để sót lỗ hổng leo thang đặc quyền. | Browser CDP | P0 |
| **ADM-03** | Quản lý danh mục bệnh viện | Quyền `hospital.admin` | Khoa, Phòng, Dịch vụ, Giường | Cấu hình kích hoạt/vô hiệu hóa các đơn vị khám chữa bệnh. | Browser CDP / API | P1 |
| **ADM-04** | Phân công nhân sự (`StaffAssignment`) | Quyền `hospital.admin` | User ID, Room ID | Gán nhân viên vào phòng chuyên môn tương ứng. | Browser CDP / API | P1 |
| **ADM-05** | Quản trị bài viết công khai | Quyền `hospital.admin` | Public post | Soạn thảo, xuất bản, lưu trữ và kiểm tra chống tấn công XSS. | Browser CDP / API | P2 |
| **ADM-06** | Nhật ký kiểm toán (`AuditLog`) | Quyền `audit.read` | Lịch sử thao tác | Truy vết đầy đủ mọi hành động thay đổi trạng thái, che giấu dữ liệu nhạy cảm. | Browser CDP / API | P0 |
| **ADM-07** | Giám sát tiến trình AI | Quyền `admin.manage` | AI Jobs | Theo dõi trạng thái tác vụ phân tích hình ảnh của Celery/Worker. | Browser CDP | P2 |

