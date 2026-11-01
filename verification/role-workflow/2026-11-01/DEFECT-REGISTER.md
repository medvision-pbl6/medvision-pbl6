# SỔ ĐĂNG KÝ VÀ THEO DÕI LỖI (DEFECT REGISTER)
**Audit Date:** 2026-11-01  
**Auditors:** Healthcare QA & Architecture Team

---

## 1. Bảng Tổng Hợp Khuyết Tật & Rủi Ro Phát Hiện (Defect Matrix)

| ID | Mức độ | Vai trò ảnh hưởng | Tuyến đường / API | Mô tả khuyết tật / Rủi ro | Nguyên nhân gốc rễ (Root Cause) | Bằng chứng kiểm thử | Đề xuất giải pháp khắc phục |
|---|---|---|---|---|---|---|---|
| **DEF-01** | **P2** | `ALL_STAFF` / `TEST_RUNNER` | `scripts/verify-patient-browser.mjs`<br>`scripts/verify-admin-browser.mjs` | Các script kiểm thử browser cũ bị timeout khi tìm nút "Sign out" | UI mặc định sử dụng Tiếng Việt ("Đăng xuất"), script cũ hardcode text tiếng Anh "Sign out" | `Error: button Sign out timed out` trong `verify-patient-browser.txt` | Cập nhật bộ chọn đa ngữ: `b.textContent.includes('Đăng xuất') \|\| b.textContent.includes('Sign out')` |
| **DEF-02** | **P2** | `PATIENT` | `/patient/today`<br>`/queue-display/:roomId` | Chưa có cơ chế thông báo đẩy (Web Push) thời gian thực khi số thứ tự được gọi | Hiện tại frontend polling TanStack Query định kỳ, chưa tích hợp WebSocket/SSE cho client bệnh nhân di động | Bệnh nhân phải chủ động nhìn màn hình hoặc đợi polling refresh | Triển khai kênh thông báo Server-Sent Events (SSE) hoặc WebSocket cho màn hình xếp hàng |
| **DEF-03** | **P3** | `RECEPTIONIST` | `/reception/dashboard` | Nhập liệu thủ công CCCD/BHYT có thể phát sinh sai sót nếu bệnh nhân đọc miệng | Chưa có thư viện chuẩn hóa và tích hợp trực tiếp máy quét mã QR/CCCD gắn chip tại bàn tiếp đón | Bác sĩ/tiếp đón phải gõ từng ký tự số CCCD | Bổ sung module tiếp nhận quét mã QR CCCD gắn chip (tiêu chuẩn Bộ Công an) tự động parse JSON |
| **DEF-04** | **P3** | `DOCTOR` | `/doctor/encounters/:id` | Bác sĩ kê đơn chưa có cảnh báo tức thì về tương tác thuốc bất lợi (Drug Interaction Alert) | Hệ thống hiện tại có CDS AI gợi ý chẩn đoán nhưng chưa nạp cơ sở dữ liệu dược thư quốc gia về tương tác thuốc | Bác sĩ phải tự tra cứu tương tác thuốc ngoại kiểm | Tích hợp từ điển tương tác thuốc nguồn mở hoặc dược thư quốc gia cảnh báo trực tiếp trong builder đơn thuốc |
| **DEF-05** | **P3** | `CASHIER` | `/cashier/queue` | Chưa hỗ trợ sinh mã VietQR động trực tiếp trên màn hình quầy để bệnh nhân quét trả tiền | Hiện tại thu ngân chọn phương thức "Chuyển khoản" và nhập mã tham chiếu thủ công | Thu ngân phải kiểm tra biến động số dư tài khoản ngân hàng riêng | Tích hợp thư viện sinh chuỗi VietQR chuẩn NAPAS 247 kèm mã đơn hàng và số tiền chính xác |
| **DEF-06** | **P3** | `INPATIENT_STAFF` | `/inpatient/admissions` | Sơ đồ buồng bệnh hiển thị danh sách phẳng, chưa có bản đồ phân tầng đồ họa (Interactive Floor Plan) | Giao diện hiện tại render thẻ giường bệnh theo danh sách phòng của khoa | Khó hình dung vị trí không gian của các buồng bệnh ở cuối hành lang | Nâng cấp giao diện hiển thị dạng sơ đồ mặt bằng trực quan (Grid Layout) theo tầng của tòa nhà bệnh viện |

---

## 2. Thống Kê Phân Loại Theo Mức Độ Nghiêm Trọng

- **P0 (Lỗi nghiêm trọng an ninh / Dữ liệu lâm sàng):** **0 lỗi**.
  *(Các rào cản phân quyền, bất biến AI, khóa hóa đơn, phân lập bệnh nhân đều hoạt động hoàn hảo).*
- **P1 (Lỗi chức năng chính / Gián đoạn luồng bệnh viện):** **0 lỗi**.
  *(Toàn bộ 100% kịch bản E2E Outpatient, Inpatient, Diagnostics, Billing, Pharmacy đều PASS).*
- **P2 (Khuyết tật phụ / Script tự động hóa / Trải nghiệm):** **2 lỗi** (DEF-01, DEF-02).
- **P3 (Cải tiến nghiệp vụ / Tối ưu hóa tính năng nâng cao):** **4 lỗi** (DEF-03, DEF-04, DEF-05, DEF-06).

