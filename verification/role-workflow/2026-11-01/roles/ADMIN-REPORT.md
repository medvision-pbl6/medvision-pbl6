# BÁO CÁO KIỂM THỬ VAI TRÒ: ADMIN (QUẢN TRỊ HỆ THỐNG & BỆNH VIỆN)
**Role Code:** `ADMIN`  
**Test Account:** `admin@example.com` (Demo Admin 1)  
**Workspace Routes:** `/admin/dashboard`, `/admin/hospital`, `/admin/public-content`, `/admin/users`, `/admin/roles`, `/admin/permissions`, `/admin/ai-jobs`, `/admin/audit`  
**Audit Date:** 2026-11-01  
**Verdict:** **PASS (ĐẠT)**

---

## 1. Tổng quan vai trò & Quyền hạn thực tế
Role `ADMIN` là vai trò quản trị tối cao trong MedVision AI Platform, có quyền quản lý toàn bộ cấu trúc tổ chức bệnh viện (khoa, phòng, giường, bảng giá dịch vụ), quản trị người dùng, phân quyền truy cập RBAC, giám sát tiến trình AI và theo dõi vết kiểm toán toàn viện (`AuditLog`).
- **Quyền hạn được cấp trong Backend (`seed.py`):**
  - Sở hữu trọn vẹn bộ quyền: `admin.manage`, `audit.read`, `hospital.admin`, cùng toàn bộ quyền `*.read` và `*.write` của tất cả các phân hệ lâm sàng và hỗ trợ.
- **Ranh giới an toàn:** Dù có quyền lực tối cao, Admin **vẫn phải tuân thủ tính bất biến của kết quả AI** (`AIResult`), không được xóa hoặc chỉnh sửa giả mạo nhật ký kiểm toán (`AuditLog` chỉ hỗ trợ truy vấn đọc, không có endpoint xóa hay sửa).

---

## 2. Kết quả kiểm thử chức năng (Functional Tests)

| Mã Test | Nội dung kiểm thử | Kết quả thực tế | Trạng thái |
|---|---|---|---|
| **ADM-01** | Quản lý người dùng (`/admin/users`). | Tạo tài khoản nhân viên mới, gán vai trò (`UserRole`), kích hoạt hoặc vô hiệu hóa tài khoản (`is_active=False`). | **PASS** |
| **ADM-02** | Quản lý vai trò & Quyền hạn (`/admin/roles`, `/admin/permissions`). | Tra cứu cây quyền hạn chi tiết, kiểm tra ánh xạ quyền vào từng vai trò, không có quyền mồ côi. | **PASS** |
| **ADM-03** | Quản trị danh mục bệnh viện (`/admin/hospital`). | Tạo khoa khám bệnh (`Department`), phòng chức năng (`Room`), giường bệnh (`Bed`), danh mục dịch vụ cận lâm sàng (`ServiceCatalog`). | **PASS** |
| **ADM-04** | Phân công nhân sự theo phòng khám (`StaffAssignment`). | Gán bác sĩ vào phòng khám (`CONSULTATION`), kỹ thuật viên vào phòng xét nghiệm (`LAB`) hoặc X-quang (`IMAGING`). | **PASS** |
| **ADM-05** | Quản trị bài viết & tin tức y tế công khai (`/admin/public-content`). | Soạn thảo bài viết, tải ảnh, xuất bản ra trang chủ (`/news/:slug`), kiểm tra chống mã độc Cross-Site Scripting (XSS). | **PASS** |
| **ADM-06** | Giám sát nhật ký kiểm toán hệ thống (`/admin/audit`). | Truy vấn danh sách sự kiện kiểm toán, lọc theo diễn viên (`actor`), hành động (`action`), tài nguyên (`resource`). | **PASS** |
| **ADM-07** | Theo dõi hàng đợi tác vụ AI (`/admin/ai-jobs`). | Xem trạng thái tiến trình xử lý ảnh X-quang ngực của Celery Worker, thời gian xử lý và tỷ lệ thành công. | **PASS** |

---

## 3. Kiểm thử an ninh & Toàn vẹn kiểm toán (Audit Trail Integrity)

Bằng chứng kiểm thử tự động tại `verification/role-workflow/2026-11-01/evidence/admin-audit-events-sample.json`:
- Hệ thống ghi nhận đầy đủ **100% các sự kiện chuyển trạng thái y tế quan trọng**:
  - `ENCOUNTER_CREATED`, `INTAKE_COMPLETED`, `CONSULTATION_SAVED`
  - `DIAGNOSTIC_ORDER_CREATED`, `DIAGNOSTIC_STARTED`, `DIAGNOSTIC_RESULT_SAVED`
  - `DIAGNOSIS_FINALIZED`, `TREATMENT_PLANNED`, `INVOICE_PAID`
  - `DISPENSE_PREPARED`, `ITEM_DISPENSED`, `DISPENSE_COMPLETED`
  - `ADMISSION_REQUESTED`, `BED_ASSIGNED`, `BED_TRANSFERRED`, `PATIENT_DISCHARGED`
- **Bảo vệ dữ liệu nhạy cảm trong Audit:** Không ghi nhận mật khẩu thô (plaintext password) hay access tokens trong payload kiểm toán (`tests/test_admin.py` và `tests/test_auth.py` đạt 100% PASS).
- **Thu hồi phiên làm việc tức thì (Session Revocation):** Khi Admin vô hiệu hóa tài khoản người dùng (`is_active=False`), hệ thống tự động thu hồi ngay lập tức toàn bộ refresh token family của người dùng đó.

---

## 4. Đánh giá Giao diện & Trải nghiệm (UI/UX)
- **Hình ảnh bằng chứng:**
  - `evidence/admin-dashboard.png`
  - `evidence/admin-hospital.png`
  - `evidence/admin-users.png`
  - `evidence/admin-roles.png`
  - `evidence/admin-permissions.png`
  - `evidence/admin-audit.png`
  - `evidence/admin-ai-jobs.png`
  - `evidence/admin-public-content.png`
- **Bố cục:** Bảng điều khiển quản trị được thiết kế theo dạng Bento Dashboard hiện đại, các chỉ số số lượng phòng, giường bệnh, ca chụp hiển thị trực quan dạng thẻ KPI.
- **Bộ lọc mạnh mẽ:** Trang Audit và Users hỗ trợ tìm kiếm tức thì theo từ khóa, phân trang mượt mà qua TanStack Query.

---

## 5. Kết luận & Đề xuất
- **Đánh giá chung:** Role `ADMIN` cung cấp khả năng kiểm soát toàn diện và sâu sát mọi mặt vận hành của bệnh viện số, bảo đảm tính minh bạch và an toàn dữ liệu y tế tối đa.
- **Khuyến nghị nâng cấp:** Bổ sung tính năng xuất báo cáo kiểm toán ra file Excel/PDF có chữ ký số quản trị để phục vụ công tác thanh tra y tế định kỳ.

