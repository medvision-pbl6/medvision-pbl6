# LỘ TRÌNH KHẮC PHỤC & NÂNG CẤP ĐỀ XUẤT (RECOMMENDED REPAIR & ENHANCEMENT ROADMAP)
**Document ID:** RRM-2026-11-01  
**Target:** MedVision AI Platform Post-Audit Hardening

---

## 1. Nguyên Tắc Thứ Tự Ưu Tiên (Priority Hierarchy)

Thứ tự ưu tiên được thiết lập nghiêm ngặt theo các tiêu chuẩn kỹ thuật phần mềm y tế:
1. **An ninh, Bảo mật định danh & Phân lập dữ liệu bệnh nhân (Security & Patient Isolation).**
2. **Quyền hạn vai trò & Phân vùng phòng làm việc (Role Permissions & Room Assignments).**
3. **Tiếp nhận & Quản lý vòng đời lượt khám (Reception & Encounter Lifecycle).**
4. **Không gian làm việc lâm sàng của Bác sĩ (Doctor Clinical Workspace).**
5. **Cận lâm sàng Xét nghiệm & Chẩn đoán hình ảnh (LAB & Imaging Workflows).**
6. **Hỗ trợ AI, Đánh giá phim & Báo cáo y khoa (AI, Doctor Review & Report Sign-off).**
7. **Viện phí & Quyết toán thu ngân (Billing & Cashier).**
8. **Dược phẩm & Quầy cấp thuốc (Pharmacy & Medication Dispensing).**
9. **Điều phối buồng bệnh nội trú (Inpatient Care Pathway).**
10. **Cổng thông tin người bệnh & Trải nghiệm di động (Patient Portal & Mobile UX).**
11. **Quản trị hệ thống & Kiểm toán (Admin & Audit Trails).**
12. **Giao diện người dùng & Đa kích thước màn hình (UI/UX & Responsive).**
13. **Hiệu năng & Khả năng tiếp cận (Performance & Accessibility).**

---

## 2. Lộ Trình Triển Khai Chi Tiết Theo Giai Đoạn (Phased Roadmap)

### Giai đoạn 1: Khắc phục Script Kiểm thử & Đồng bộ Đa ngữ (Ưu tiên P2 - Tuần 1)
- **Mục tiêu:** Cập nhật toàn bộ các script kiểm thử trình duyệt cũ (`scripts/verify-patient-browser.mjs`, `verify-admin-browser.mjs`, `verify-doctor-browser.mjs`) sang cơ chế bắt bộ chọn linh hoạt đa ngôn ngữ (`Đăng xuất` / `Sign out`, `Email` / `Tài khoản hoặc email`), bảo đảm 100% các script cũ đều PASS song song với các test suite V2 mới.
- **Công việc cụ thể:**
  - Chuẩn hóa hàm `clickLogout(page)` chung trong thư mục `scripts/common.mjs`.
  - Thiết lập cookie mặc định `i18nextLng=vi` thống nhất trong các profile headless browser.

### Giai đoạn 2: Tối ưu Trải nghiệm Thời Gian Thực & Hàng Đợi (Ưu tiên P2 - Tuần 2)
- **Mục tiêu:** Giảm độ trễ cập nhật hàng đợi tại sảnh và cổng bệnh nhân.
- **Công việc cụ thể:**
  - Bổ sung kênh Server-Sent Events (SSE) hoặc WebSocket nhẹ tại endpoint `/api/v1/queue/stream/{roomId}` để thông báo đẩy tức thì khi bác sĩ gọi số tiếp theo (`call-next`).
  - Tích hợp âm thanh chuông báo (Chime Sound) trên trang hiển thị công cộng `/queue-display/:roomId`.

### Giai đoạn 3: Tích hợp Thiết bị Ngoại vi & Thanh Toán Nhanh (Ưu tiên P3 - Tuần 3-4)
- **Mục tiêu:** Nâng cao tốc độ phục vụ tại Quầy Tiếp đón và Quầy Thu ngân.
- **Công việc cụ thể:**
  - **Quầy tiếp đón:** Bổ sung module tiếp nhận mã QR Căn cước công dân gắn chip để tự động điền form đăng ký trong 3 giây.
  - **Quầy thu ngân:** Bổ sung component sinh mã VietQR động theo chuẩn NAPAS 247 có nhúng sẵn số tiền và mã hóa đơn để bệnh nhân quét trả viện phí tức thì.
  - **Quầy dược:** Bổ sung chức năng quét mã vạch Barcode thuốc trước khi bấm nút xác nhận cấp phát.

### Giai đoạn 4: Mở rộng Tri thức Dược & Cảnh báo Tương tác Thuốc (Ưu tiên P3 - Tháng tiếp theo)
- **Mục tiêu:** Nâng cao an toàn điều trị trong khâu kê đơn thuốc của bác sĩ.
- **Công việc cụ thể:**
  - Tích hợp cơ sở dữ liệu Dược thư Quốc gia Việt Nam hoặc thư viện tương tác thuốc nguồn mở vào `DoctorEncounterPage.tsx`.
  - Hiển thị popover cảnh báo mức độ tương tác (Nghiêm trọng / Trung bình / Nhẹ) khi bác sĩ chọn kết hợp hai hoạt chất có nguy cơ chống chỉ định.

