# MEDVISION AI PLATFORM — ROLE-PERMISSION MATRIX
**Audit Date:** 2026-11-01  
**Scope:** Backend Authorization (`backend/app/modules/auth/seed.py`, `models.py`, `routes.py`, `care_routes.py`) and Frontend Workspaces (`AppRouter.tsx`, `Workspace.tsx`).

---

## 1. Hệ thống Roles thực tế trong Backend & Frontend

Qua rà soát trực tiếp mã nguồn `backend/app/modules/auth/seed.py` và cấu hình hệ thống, MedVision AI Platform vận hành chính xác **10 vai trò (Roles)**:

| Stt | Role Code | Tên hiển thị (Tiếng Việt) | Email kiểm thử phát triển | Workspace Route chính |
|---|---|---|---|---|
| 1 | `PATIENT` | Bệnh nhân | `patient1@example.com`, `patient2@example.com` | `/patient/today`, `/patient/visits`, `/patient/dashboard`, `/patient/reports`, `/patient/studies` |
| 2 | `RECEPTIONIST` | Tiếp đón & Tiếp nhận | `receptionist@example.com` | `/reception/dashboard`, `/reception/patients`, `/reception/queue` |
| 3 | `DOCTOR` | Bác sĩ lâm sàng | `doctor@example.com` | `/doctor/queue`, `/doctor/encounters/:id`, `/doctor/dashboard`, `/doctor/worklist` |
| 4 | `LAB_STAFF` | Kỹ thuật viên Xét nghiệm | `lab_staff@example.com` | `/lab/queue` |
| 5 | `IMAGING_STAFF` | Kỹ thuật viên Chẩn đoán hình ảnh | `imaging_staff@example.com` | `/imaging/queue`, `/staff/studies` |
| 6 | `CASHIER` | Thu ngân viện phí | `cashier@example.com` | `/cashier/queue` |
| 7 | `PHARMACIST` | Dược sĩ cấp thuốc | `pharmacist@example.com` | `/pharmacy/queue` |
| 8 | `INPATIENT_STAFF` | Điều phối Nội trú | `inpatient_staff@example.com` | `/inpatient/admissions` |
| 9 | `ADMIN` | Quản trị hệ thống & Bệnh viện | `admin@example.com` | `/admin/dashboard`, `/admin/hospital`, `/admin/public-content`, `/admin/users`, `/admin/roles`, `/admin/permissions`, `/admin/ai-jobs`, `/admin/audit` |
| 10 | `STAFF` | Nhân viên tổng quát (Backward compat) | `staff@example.com` | `/staff/dashboard`, `/reception/dashboard`, `/staff/patients`, `/staff/studies` |

---

## 2. Bảng Ma Trận Quyền Hạn Thực Tế (RBAC Matrix)

Dữ liệu được trích xuất nguyên mẫu từ `ROLE_GRANTS` trong `backend/app/modules/auth/seed.py`:

| Role thực tế | Workspace | Quyền xem (Read) | Quyền tạo (Create) | Quyền sửa (Update/Write) | Quyền xác nhận / Ký duyệt | Quyền đặc biệt / Phê duyệt |
|---|---|---|---|---|---|---|
| **PATIENT** | `/patient/*` | `studies.read-own`<br>`reports.read-own`<br>`encounters.read-own`<br>`notifications.read-own` | *(Không)* | *(Không)* | *(Không)* | Chỉ xem báo cáo đã `RELEASED`, không xem draft hay internal AI jobs |
| **RECEPTIONIST** | `/reception/*` | `patients.read`<br>`encounters.read`<br>`queues.read` | `patients.write`<br>`encounters.write`<br>`queues.write` | `patients.write`<br>`encounters.write`<br>`queues.write` | Hoàn tất tiếp nhận (`intake`) | Cấp mật khẩu tạm thời cho bệnh nhân (`password-recovery`), tra cứu tóm tắt bệnh nhân có che CCCD/BHYT |
| **DOCTOR** | `/doctor/*` | `patients.read`<br>`encounters.read`<br>`orders.read`<br>`results.read`<br>`queues.read`<br>`studies.read`<br>`images.read`<br>`clinical.read` | `consultations.write`<br>`orders.write`<br>`queues.write`<br>`reviews.write`<br>`reports.write`<br>`jobs.write` | `consultations.write`<br>`orders.write`<br>`queues.write`<br>`reviews.write`<br>`reports.write` | `reports.sign`<br>`reports.release` | Kích hoạt AI Decision Support (DenseNet121 & Hermes), chỉ định nhập viện (`admissions`), chẩn đoán cuối, kê đơn đa thuốc |
| **LAB_STAFF** | `/lab/*` | `patients.read`<br>`encounters.read`<br>`orders.read`<br>`queues.read` | `results.write`<br>`queues.write` | `results.write`<br>`queues.write` | Nhập kết quả XN (`result`), đính kèm tệp PDF/ảnh (`attachments`) | Giới hạn chuyên môn danh mục `LAB` & kiểm tra phân công phòng (`StaffAssignment`) |
| **IMAGING_STAFF** | `/imaging/*`<br>`/staff/studies` | `patients.read`<br>`encounters.read`<br>`orders.read`<br>`queues.read`<br>`studies.read`<br>`images.read` | `results.write`<br>`queues.write`<br>`studies.write`<br>`images.write`<br>`jobs.write` | `results.write`<br>`queues.write`<br>`studies.write`<br>`images.write` | Tạo ca chụp CĐHA (`imaging-study`), tải lên DICOM | Giới hạn chuyên môn danh mục `IMAGING`, kích hoạt Celery AI inference, khóa ảnh gốc DICOM |
| **CASHIER** | `/cashier/*` | `encounters.read`<br>`billing.read`<br>`queues.read` | `billing.write`<br>`queues.write` | `billing.write`<br>`queues.write` | Thu tiền viện phí (`invoices/{id}/pay`) | Khóa hóa đơn (`invoice locking`), bắt buộc thanh toán chính xác 100% tổng tiền chưa thanh toán |
| **PHARMACIST** | `/pharmacy/*` | `encounters.read`<br>`pharmacy.read` | `pharmacy.write` | `pharmacy.write` | Xác nhận cấp từng khoản thuốc (`items/{id}/dispense`) | Cập nhật chuyển trạng thái đơn (`preparing` -> `ready` -> `dispensed`), yêu cầu hoàn tất 100% thuốc |
| **INPATIENT_STAFF**| `/inpatient/*` | `patients.read`<br>`encounters.read`<br>`queues.read`<br>`admissions.read` | `queues.write`<br>`admissions.write` | `queues.write`<br>`admissions.write` | Xếp giường (`assign-bed`), Chuyển giường (`transfer-bed`), Xuất viện (`discharge`) | Kiểm tra tính khả dụng của giường (`is_occupied=False`), cùng chuyên khoa điều trị |
| **ADMIN** | `/admin/*`<br>`/reception/*` | Tất cả (`*.read`, `admin.manage`, `audit.read`, `hospital.admin`) | Tất cả (`*.write`) | Tất cả (`*.write`, `admin.manage`) | Quản trị toàn quyền | Quản lý danh mục bệnh viện (khoa, phòng, giường, dịch vụ), gán nhân sự (`StaffAssignment`), phân quyền User/Role, duyệt bài truyền thông |
| **STAFF** | `/staff/*`<br>`/reception/*` | `patients.read`<br>`encounters.read`<br>`queues.read`<br>`studies.read`<br>`clinical.read`<br>`images.read` | `patients.write`<br>`encounters.write`<br>`queues.write`<br>`studies.write`<br>`clinical.write`<br>`images.write`<br>`jobs.write` | `patients.write`<br>`encounters.write`<br>`queues.write`<br>`studies.write`<br>`clinical.write`<br>`images.write` | Role tương thích ngược | Hỗ trợ tiếp đón và quy trình quản trị ca chụp ban đầu |

---

## 3. Cơ chế Bảo vệ Hai Cấp (Defense in Depth)

1. **Cấp độ Frontend (Route & Navigation Guard - `Workspace.tsx`):**
   - Ánh xạ đường dẫn `pathRoles` kiểm tra mảng vai trò của người dùng đang đăng nhập:
     - `/admin/*` $\rightarrow$ Chỉ `ADMIN`.
     - `/doctor/*` $\rightarrow$ `DOCTOR`, `ADMIN`.
     - `/reception/*` $\rightarrow$ `RECEPTIONIST`, `STAFF`, `ADMIN`.
     - `/lab/*` $\rightarrow$ `LAB_STAFF`, `ADMIN`.
     - `/imaging/*` $\rightarrow$ `IMAGING_STAFF`, `ADMIN`.
     - `/cashier/*` $\rightarrow$ `CASHIER`, `ADMIN`.
     - `/pharmacy/*` $\rightarrow$ `PHARMACIST`, `ADMIN`.
     - `/inpatient/*` $\rightarrow$ `INPATIENT_STAFF`, `ADMIN`.
     - `/patient/*` $\rightarrow$ `PATIENT`, `ADMIN`.
   - Nếu không đủ quyền, `Workspace.tsx` hiển thị cảnh báo đỏ `<Alert severity="error">{t('errors.noAccess')}</Alert>`, ngăn chặn truy cập DOM và handlers.

2. **Cấp độ Backend (FastAPI Dependency & State Machine - `dependencies.py`, `care_routes.py`):**
   - Mỗi endpoint yêu cầu dependency `Depends(require("permission.code"))` hoặc `Depends(require_role("ROLE_CODE"))`.
   - Các hành vi can thiệp dữ liệu nhạy cảm có lớp kiểm tra phạm vi (Scope Validation):
     - `accessible_encounter()`: Bệnh nhân chỉ được đọc encounter có `encounter.patient.user_id == actor.id`. Bệnh nhân khác bị từ chối `404 / 403`.
     - `ensure_diagnostic_item_access()`: Ngăn `LAB_STAFF` can thiệp dịch vụ `IMAGING` và ngược lại (`DIAGNOSTIC_SERVICE_SCOPE_DENIED`, HTTP 403). Kiểm tra `StaffAssignment` nếu nhân viên đã được gán phòng.
     - `ensure_room_access()`: Nhân viên gọi số chỉ được gọi số tại phòng mình được phân công (`ROOM_NOT_ASSIGNED`, HTTP 403).
     - State Machine Enforcer: Ngăn chặn nhảy cóc trạng thái (ví dụ: không thể thanh toán khi chưa khám, không thể cấp thuốc khi chưa thanh toán, không thể ký báo cáo khi chưa có chẩn đoán).

