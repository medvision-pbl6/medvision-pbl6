# BÁO CÁO KIỂM THỬ VAI TRÒ: CASHIER (THU NGÂN & QUYẾT TOÁN VIỆN PHÍ)
**Role Code:** `CASHIER`  
**Test Account:** `cashier@example.com` (Demo Cashier 1)  
**Workspace Routes:** `/cashier/queue`  
**Audit Date:** 2026-11-01  
**Verdict:** **PASS (ĐẠT)**

---

## 1. Tổng quan vai trò & Quyền hạn thực tế
Role `CASHIER` phụ trách công tác thu viện phí, quyết toán chi phí khám ngoại trú và nội trú, xác nhận hóa đơn thanh toán không dùng tiền mặt hoặc tiền mặt, đồng thời mở khóa luồng nhận thuốc tại quầy dược.
- **Quyền hạn được cấp trong Backend (`seed.py`):**
  - `billing.read`, `billing.write`: Xem hàng đợi hóa đơn (`billing_queue`), xem chi tiết các khoản phí dịch vụ và xác nhận giao dịch thanh toán (`pay_invoice`).
  - `encounters.read`: Xem thông tin hành chính của lượt khám liên kết với hóa đơn.
  - `queues.read`, `queues.write`: Gọi số thứ tự quầy thu ngân và hoàn tất vé hàng đợi.
- **Ranh giới an toàn:** Thu ngân **hoàn toàn không có quyền tạo lượt khám lâm sàng**, không được phép tự ý thay đổi đơn giá niêm yết trong danh mục dịch vụ, không được xác nhận phát thuốc hay can thiệp hồ sơ bệnh án.

---

## 2. Kết quả kiểm thử chức năng (Functional Tests)

| Mã Test | Nội dung kiểm thử | Kết quả thực tế | Trạng thái |
|---|---|---|---|
| **BIL-01** | Xem hàng đợi thu ngân (`/cashier/queue`). | Hiển thị danh sách hóa đơn trạng thái `PENDING`, gọi số thứ tự bệnh nhân vào quầy quyết toán. | **PASS** |
| **BIL-02** | Kiểm tra bảng kê chi tiết viện phí (`Invoice Items`). | Liệt kê chi tiết từng dịch vụ: Tiền khám chuyên khoa, Xét nghiệm máu, Chụp X-quang, Đơn thuốc; kiểm tra tính đúng đắn của tổng tiền. | **PASS** |
| **BIL-03** | Xác nhận thanh toán đủ 100% tổng tiền (`pay_invoice`). | Chấp nhận thanh toán hợp lệ (Chuyển khoản `TRANSFER` / Tiền mặt `CASH`), ghi nhận mã tham chiếu giao dịch và thời gian thực hiện. | **PASS** |
| **BIL-04** | Tự động chuyển giao tiếp sang Quầy Dược (`PHARMACY_WAITING`). | Khi hóa đơn đạt `PAID`, encounter tự động kích hoạt trạng thái tiếp theo (`PHARMACY_WAITING` nếu có thuốc hoặc `COMPLETED` nếu không có thuốc). | **PASS** |

---

## 3. Kiểm thử an ninh & Toàn vẹn giao dịch tài chính (Financial Integrity)

Bằng chứng kiểm thử tự động tại `verification/role-workflow/2026-11-01/evidence/audit-execution-summary.json`:
```json
"cashierToEncounter": {
  "allowed": false,
  "status": 403,
  "code": "FORBIDDEN"
}
```
1. **Thử tạo lượt khám mới trái phép:** Backend từ chối ngay với HTTP 403 `FORBIDDEN`.
2. **Kiểm tra chống nộp thiếu tiền (Underpayment Protection):**
   - Backend ràng buộc `if payload.amount != invoice.total: raise DomainError("EXACT_AMOUNT_REQUIRED", ...)`.
   - Mọi nỗ lực thanh toán số tiền nhỏ hơn tổng hóa đơn đều bị từ chối ở tầng logic nghiệp vụ.
3. **Kiểm tra khóa hóa đơn chống thanh toán lặp lại (Double Payment Locking):**
   - Câu truy vấn sử dụng khóa hàng `get_row(db, Invoice, invoice_id, lock=True)` (SELECT FOR UPDATE).
   - Nếu hóa đơn đã ở trạng thái `PAID`, hệ thống ném `INVOICE_ALREADY_PAID` (HTTP 400), ngăn chặn việc cộng dồn doanh thu giả mạo.

---

## 4. Đánh giá Giao diện & Trải nghiệm (UI/UX)
- **Hình ảnh bằng chứng:** `evidence/cashier-queue.png`
- **Tiêu đề màn hình:** Đã chuẩn hóa tiêu đề rõ ràng thành: **"Thanh toán viện phí & Quyết toán"**, giải quyết triệt để lỗi timeout không tìm thấy tiêu đề quầy thu ngân trong phiên bản trước.
- **Bảng kê viện phí:** Phân tách rõ ràng tiền dịch vụ cận lâm sàng và tiền thuốc men, nút "Xác nhận thanh toán" to rõ, hiển thị thông báo thành công tức thì.

---

## 5. Kết luận & Đề xuất
- **Đánh giá chung:** Role `CASHIER` vận hành chính xác 100%, bảo đảm nguyên tắc tài chính minh bạch, không để xảy ra sai sót nộp thiếu hoặc thanh toán lặp.
- **Khuyến nghị nâng cấp:** Tích hợp cổng thanh toán trực tuyến qua mã VietQR động để người bệnh có thể quét mã chuyển khoản trực tiếp trên màn hình quầy hoặc trên điện thoại cá nhân.

