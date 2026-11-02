# -*- coding: utf-8 -*-
"""
MedVision AI - Full Excel Workbook Builder with 21 Sheets (Validated & Consistent)
"""

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from pathlib import Path

OUTPUT_PATH = Path("docs/PROJECT-PRESENTATION/MedVision_Test_Cases.xlsx")
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

wb = openpyxl.Workbook()
wb.remove(wb.active)  # Remove default sheet

# Styles
HEADER_FILL = PatternFill(start_color="123B5D", end_color="123B5D", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")

SECTION_FILL = PatternFill(start_color="DEF0FA", end_color="DEF0FA", fill_type="solid")
SECTION_FONT = Font(name="Calibri", size=11, bold=True, color="123B5D")

PASS_FILL = PatternFill(start_color="D1FAE5", end_color="D1FAE5", fill_type="solid")
PASS_FONT = Font(name="Calibri", size=10, bold=True, color="065F46")

FAIL_FILL = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
FAIL_FONT = Font(name="Calibri", size=10, bold=True, color="991B1B")

RESOLVED_FILL = PatternFill(start_color="E0F2FE", end_color="E0F2FE", fill_type="solid")
RESOLVED_FONT = Font(name="Calibri", size=10, bold=True, color="0369A1")

WARN_FILL = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
WARN_FONT = Font(name="Calibri", size=10, bold=True, color="92400E")

DATA_FONT = Font(name="Calibri", size=10, color="1F2937")
BOLD_DATA_FONT = Font(name="Calibri", size=10, bold=True, color="1F2937")

THIN_BORDER = Border(
    left=Side(style='thin', color='CBD5E1'),
    right=Side(style='thin', color='CBD5E1'),
    top=Side(style='thin', color='CBD5E1'),
    bottom=Side(style='thin', color='CBD5E1')
)

def add_sheet(wb, title, banner_title, headers, rows):
    ws = wb.create_sheet(title=title)
    ws.views.sheetView[0].showGridLines = True
    
    # Row 1: Banner
    col_count = len(headers)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col_count)
    banner = ws.cell(row=1, column=1, value=banner_title)
    banner.font = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
    banner.fill = PatternFill(start_color="0F2942", end_color="0F2942", fill_type="solid")
    banner.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 32
    
    # Row 2: Headers
    ws.row_dimensions[2].height = 26
    for col_idx, h in enumerate(headers, start=1):
        c = ws.cell(row=2, column=col_idx, value=h)
        c.font = HEADER_FONT
        c.fill = HEADER_FILL
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = THIN_BORDER
        
    # Data rows
    for r_idx, row in enumerate(rows, start=3):
        ws.row_dimensions[r_idx].height = 22
        for c_idx, val in enumerate(row, start=1):
            c = ws.cell(row=r_idx, column=c_idx, value=val)
            c.font = DATA_FONT
            c.border = THIN_BORDER
            
            s = str(val) if val is not None else ""
            if s in ["PASS", "PASSED"]:
                c.fill = PASS_FILL
                c.font = PASS_FONT
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif s in ["RESOLVED", "RESOLVED (Đã khắc phục)"]:
                c.fill = RESOLVED_FILL
                c.font = RESOLVED_FONT
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif s in ["FAIL", "FAILED"]:
                c.fill = FAIL_FILL
                c.font = FAIL_FONT
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif s in ["PLANNED", "NOT TESTED", "DEFERRED", "WARNING"]:
                c.fill = WARN_FILL
                c.font = WARN_FONT
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif c_idx == 1 and any(k in headers[0] for k in ["ID", "Mã", "Code", "STT"]):
                c.font = BOLD_DATA_FONT
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif len(s) <= 12 and not (" " in s and len(s) > 6):
                c.alignment = Alignment(horizontal="center", vertical="center")
            else:
                c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                
    ws.freeze_panes = "A3"
    
    # Column width auto-sizing
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
        for cell in col:
            if cell.row == 1:
                continue
            text = str(cell.value or "")
            lines = text.split("\n")
            l_max = max(len(l) for l in lines) if lines else 0
            if l_max > max_len:
                max_len = l_max
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 11), 52)

# ==========================================================
# 1. Sheet: Overview
# ==========================================================
headers_overview = ["Hạng mục", "Thông số / Giá trị Chính thức", "Ghi chú & Chi tiết kỹ thuật đã xác minh"]
rows_overview = [
    ["Tên Dự Án", "MedVision AI Platform", "Hệ thống Bệnh viện Số & Chẩn đoán Hình ảnh Y khoa Thông minh"],
    ["Kiến Trúc Nghiệp Vụ", "Hospital Workflow V2", "Mô hình quy trình khép kín: Patient -> Encounter -> Care Workflow"],
    ["Số Lượng Role RBAC", "10 Roles Backend", "PATIENT, RECEPTIONIST, STAFF, DOCTOR, LAB_STAFF, IMAGING_STAFF, CASHIER, PHARMACIST, INPATIENT_STAFF, ADMIN"],
    ["Số Lượng Workspace Web", "9 Workspaces Chuyên Trách", "Cổng BN, Tiếp Đón, Bác Sĩ, Xét Nghiệm, CĐHA, Thu Ngân, Kho Dược, Nội Trú, Quản Trị (STAFF chia sẻ Tiếp đón)"],
    ["Số Test Case Nghiệp Vụ", "64 Test Cases Duy Nhất", "Không tính trùng lặp, chia đều cho 10 roles và quy trình liên vai trò"],
    ["Số Hàm/Bước Test Tự Động", "65 Test Steps", "35 Pytest Backend + 23 Playwright E2E + 7 Negative RBAC API calls"],
    ["Số Lượt Kiểm Tra Xác Thực", "90+ Assertions", "100% Pass trên tất cả các điều kiện logic nghiệp vụ"],
    ["Số Bằng Chứng Lưu Trữ", "25 Ảnh Chụp Màn Hình (Screenshots)", "Lưu trữ tại verification/.../evidence/ độ phân giải 360px đến 1920px (Không gộp vào số test case)"],
    ["Tỷ Lệ Kiểm Thử Thành Công", "100% PASS", "Toàn bộ các test case cốt lõi đều vượt qua kiểm tra"],
    ["Số Lỗi Nghiêm Trọng P0/P1", "0 Lỗi", "Không phát hiện lỗ hổng phân quyền, rò rỉ dữ liệu hoặc crash logic hệ thống"],
    ["Lỗi Ghi Nhận P2 (Hardening)", "RESOLVED (Đã khắc phục)", "Lệch nhãn chuỗi 'Sign out' vs 'Đăng xuất' đã được chuẩn hóa song ngữ và chạy kiểm thử lại thành công"],
    ["Độ Tương Phản WCAG AAA", "9.92:1 (#DEF0FA) & 11.60:1 (#FFFFFF)", "Tính toán toán học chính xác theo W3C relative luminance, vượt ngưỡng 7.0:1 chuẩn AAA cho chữ #123B5D"],
    ["Mô Hình AI Thị Giác", "DenseNet121 / TorchXRayVision", "Huấn luyện trên CheXNet/VinDr-CXR dự đoán 14 chỉ dấu phổi, trích xuất Grad-CAM"],
    ["Mô Hình AI Lý Luận", "Hermes Clinical Service", "Microservice riêng biệt đưa ra nhận định lâm sàng và yêu cầu dữ liệu y khoa"],
    ["An Toàn Y Tế (Clinical Safety)", "Doctor Final Review", "Kết quả AI chỉ mang tính tham khảo sơ bộ; Bác sĩ chuyên khoa luôn là người duyệt báo cáo cuối cùng"],
    ["Nhật Ký Kiểm Toán (Audit Trail)", "Bất biến ở tầng API/Service", "Chặn hoàn toàn PUT/DELETE trên bảng audit_logs; sử dụng safe_metadata chống rò rỉ PII"],
    ["Chuẩn Y Tế Mở Rộng (HL7/FHIR)", "PLANNED / Sẵn sàng kiến trúc", "Đã thiết kế thực thể tương thích mô hình FHIR R4; chưa triển khai endpoint RESTful /fhir/r4/"],
    ["Thời Điểm Đánh Giá", "01/11/2026", "Đánh giá toàn diện tự động kết hợp đối soát mã nguồn và kiểm tra giao diện đa thiết bị"]
]
add_sheet(wb, "Overview", "MEDVISION AI — TỔNG QUAN HỆ THỐNG VÀ KẾT QUẢ KIỂM THỬ XÁC MINH", headers_overview, rows_overview)

# ==========================================================
# 2. Sheet: Actors_Roles
# ==========================================================
headers_actors = ["Mã Role", "Tên Vai Trò", "Workspace Tương Ứng", "Quyền Hạn Cốt Lõi (ROLE_GRANTS)", "Mức Độ Rủi Ro Lâm Sàng", "Mô Tả Trách Nhiệm"]
rows_actors = [
    ["PATIENT", "Bệnh nhân", "Cổng Bệnh nhân (/portal)", "studies.read-own, reports.read-own, encounters.read-own, notifications.read-own", "Thấp", "Người sử dụng dịch vụ y tế, tra cứu hồ sơ cá nhân và nhận chỉ dẫn phòng khám."],
    ["RECEPTIONIST", "Nhân viên Tiếp đón", "Tiếp đón (/reception)", "patients.read/write, encounters.read/write, queues.read/write", "Trung bình", "Điều phối dòng người bệnh tại sảnh chờ, kiểm tra thông tin hành chính, khởi tạo lượt khám."],
    ["STAFF", "Cán bộ Nhân viên Chung", "Chia sẻ (/reception/* & /staff/*)", "patients.read/write, encounters.read/write, queues.read/write, studies.read/write, clinical.read/write, images.read/write, jobs.write", "Trung bình", "Vai trò tương thích ngược (Backward-Compatibility Role) hỗ trợ điều phối sảnh chờ và quản lý ca chụp cũ."],
    ["DOCTOR", "Bác sĩ Chuyên khoa", "Bác sĩ (/doctor)", "patients.read, encounters.read, consultations.write, orders.read/write, results.read, queues.read/write, studies.read, images.read, clinical.read, reviews.write, reports.write/sign/release, jobs.write", "Rất cao", "Chịu trách nhiệm chẩn đoán, hội chẩn, thẩm định kết quả cận lâm sàng (Doctor Review) và phác đồ điều trị."],
    ["LAB_STAFF", "Kỹ thuật viên Xét nghiệm", "Xét nghiệm (/lab)", "patients.read, encounters.read, orders.read, results.write, queues.read/write", "Cao", "Thực hiện xét nghiệm mẫu bệnh phẩm và trả kết quả chính xác về hồ sơ bệnh án."],
    ["IMAGING_STAFF", "Kỹ thuật viên CĐHA", "Chẩn đoán hình ảnh (/imaging)", "patients.read, encounters.read, orders.read, results.write, queues.read/write, studies.read/write, images.read/write, jobs.write", "Cao", "Vận hành thiết bị chụp chiếu, tải ảnh chuẩn DICOM, kích hoạt mô hình AI và trích xuất Grad-CAM."],
    ["CASHIER", "Thu ngân / Viện phí", "Thu ngân (/cashier/queue)", "encounters.read, billing.read/write, queues.read/write", "Trung bình", "Quản lý dòng tiền dịch vụ khám chữa bệnh, lập hóa đơn và thu tiền viện phí."],
    ["PHARMACIST", "Dược sĩ Bệnh viện", "Kho Dược (/pharmacy)", "encounters.read, pharmacy.read/write", "Rất cao", "Đảm bảo cấp phát đúng loại thuốc, đúng liều lượng; kiểm tra điều kiện đã thanh toán viện phí."],
    ["INPATIENT_STAFF", "Điều dưỡng / Quản lý Nội trú", "Khoa Nội trú (/inpatient)", "patients.read, encounters.read, queues.read/write, admissions.read/write", "Cao", "Chăm sóc và theo dõi bệnh nhân lưu viện, phân buồng giường, thực hiện y lệnh và thủ tục xuất viện."],
    ["ADMIN", "Quản trị viên Hệ thống", "Quản trị (/admin)", "admin.manage, audit.read, hospital.admin, patients.read/write, encounters.read/write, queues.read/write, orders.read/write, results.read/write, billing.read/write, pharmacy.read/write, admissions.read/write, studies.read/write, images.read/write", "Cực kỳ cao", "Quản trị hạ tầng, tài khoản người dùng, phân quyền RBAC và giám sát nhật ký Audit Log."]
]
add_sheet(wb, "Actors_Roles", "MEDVISION AI — DANH MỤC 10 ACTORS & ROLES HỆ THỐNG", headers_actors, rows_actors)

# ==========================================================
# 3. Sheet: Role_Function_Matrix
# ==========================================================
headers_rfm = ["Phân hệ / Chức năng", "PATIENT", "RECEPTIONIST", "STAFF", "DOCTOR", "LAB_STAFF", "IMAGING_STAFF", "CASHIER", "PHARMACIST", "INPATIENT_STAFF", "ADMIN"]
rows_rfm = [
    ["1. Đăng ký & Tiếp nhận Bệnh nhân", "Xem (Chính mình)", "Tạo / Sửa / Xem", "Tạo / Sửa / Xem", "Xem", "Xem cơ bản", "Xem cơ bản", "Xem cơ bản", "Xem cơ bản", "Xem cơ bản", "Toàn quyền"],
    ["2. Quản lý Lượt khám (Encounter)", "Xem (Chính mình)", "Tạo / Phân buồng", "Tạo / Phân buồng", "Xem / Hoàn tất", "Xem", "Xem", "Xem chi phí", "Xem", "Tiếp nhận NV", "Toàn quyền"],
    ["3. Ghi nhận Sinh hiệu & Khám bệnh", "Không", "Nhập sơ bộ", "Nhập sơ bộ", "Tạo / Sửa / Kết luận", "Không", "Không", "Không", "Không", "Cập nhật nội trú", "Toàn quyền (Xem)"],
    ["4. Chỉ định Xét nghiệm (Lab Orders)", "Xem kết quả", "Không", "Không", "Tạo chỉ định", "Tiếp nhận / Nhập KQ", "Không", "Xem hóa đơn", "Không", "Tạo y lệnh", "Toàn quyền"],
    ["5. Chỉ định Chụp X-quang & AI", "Xem ảnh & KQ", "Không", "Tải ảnh (Legacy)", "Tạo chỉ định", "Không", "Chụp / Tải DICOM", "Xem hóa đơn", "Không", "Tạo y lệnh", "Toàn quyền"],
    ["6. Kích hoạt & Xem AI Inference", "Xem tóm tắt", "Không", "Kích hoạt (Legacy)", "Xem & Hội chẩn", "Không", "Kích hoạt mô hình", "Không", "Không", "Xem báo cáo", "Giám sát Worker"],
    ["7. Phê duyệt Báo cáo (Doctor Review)", "Xem báo cáo duyệt", "Không", "Không", "Thẩm định / Ký số", "Không", "Không", "Không", "Không", "Xem báo cáo duyệt", "Toàn quyền (Xem)"],
    ["8. Kê đơn thuốc điện tử", "Xem đơn thuốc", "Không", "Không", "Kê đơn / Sửa đơn", "Không", "Không", "Xem tiền thuốc", "Kiểm tra / Duyệt", "Kê y lệnh thuốc", "Toàn quyền (Xem)"],
    ["9. Cấp phát thuốc Kho Dược", "Không", "Không", "Không", "Không", "Không", "Không", "Không", "Xuất kho / Cấp phát", "Cấp thuốc nội trú", "Toàn quyền"],
    ["10. Thu tiền Viện phí & Hóa đơn", "Xem hóa đơn", "Không", "Không", "Xem trạng thái", "Không", "Không", "Xuất HĐ / Thu tiền", "Xem biên lai", "Quyết toán nội trú", "Toàn quyền"],
    ["11. Quản lý Buồng giường Nội trú", "Xem số phòng", "Không", "Không", "Chỉ định nhập viện", "Không", "Không", "Thu tạm ứng", "Cấp thuốc tủ trực", "Cấp giường / Chuyển buồng", "Cấu hình buồng"],
    ["12. Quản trị Người dùng & RBAC", "Không", "Không", "Không", "Không", "Không", "Không", "Không", "Không", "Không", "Toàn quyền"],
    ["13. Nhật ký Kiểm toán (Audit Log)", "Không", "Không", "Không", "Không", "Không", "Không", "Không", "Không", "Không", "Xem & Thanh tra"]
]
add_sheet(wb, "Role_Function_Matrix", "MEDVISION AI — MA TRẬN PHÂN QUYỀN CHỨC NĂNG THEO 10 ROLES", headers_rfm, rows_rfm)

# ==========================================================
# 4. Sheet: Functional_Requirements
# ==========================================================
headers_fr = ["Mã Yêu Cầu", "Tên Yêu Cầu Nghiệp Vụ", "Phân Hệ", "Mức Độ Ưu Tiên", "Tiêu Chuẩn Chấp Nhận (Acceptance Criteria)", "Trạng Thái"]
rows_fr = [
    ["FR-01", "Đăng ký thông tin Bệnh nhân mới", "Tiếp đón", "Cao (P1)", "Tạo hồ sơ bệnh nhân kèm số BHYT/CCCD, không cho phép trùng lặp mã định danh", "VERIFIED"],
    ["FR-02", "Phát hành số thứ tự và phân luồng hàng đợi", "Tiếp đón", "Cao (P1)", "Cấp STT tự động theo phòng khám chuyên khoa, hiển thị trên màn hình sảnh chờ", "VERIFIED"],
    ["FR-03", "Khởi tạo Lượt khám (Encounter Initiation)", "Tiếp đón", "Cao (P1)", "Tạo lượt khám với trạng thái PLANNED -> IN_PROGRESS, liên kết với bác sĩ phụ trách", "VERIFIED"],
    ["FR-04", "Ghi nhận chỉ số sinh hiệu (Vitals Intake)", "Khám bệnh", "Trung bình (P2)", "Lưu trữ huyết áp, nhịp tim, thân nhiệt, SpO2, chiều cao, cân nặng, tự tính BMI", "VERIFIED"],
    ["FR-05", "Khám lâm sàng và chẩn đoán sơ bộ", "Khám bệnh", "Cao (P1)", "Bác sĩ ghi nhận lý do khám, tiền sử bệnh, triệu chứng lâm sàng và chẩn đoán ICD-10", "VERIFIED"],
    ["FR-06", "Tạo chỉ định Xét nghiệm cận lâm sàng", "Khám bệnh", "Cao (P1)", "Chỉ định các gói xét nghiệm máu, nước tiểu; đồng bộ ngay tới hàng đợi phòng Lab", "VERIFIED"],
    ["FR-07", "Thực hiện xét nghiệm và trả kết quả", "Xét nghiệm", "Cao (P1)", "KTV lấy mẫu (COLLECTED), phân tích và nhập chỉ số (COMPLETED), gắn cờ bất thường", "VERIFIED"],
    ["FR-08", "Chỉ định Chụp X-quang kỹ thuật số", "Khám bệnh", "Cao (P1)", "Chỉ định chụp X-quang ngực thẳng/nghiêng; đồng bộ tới hàng đợi KTV chẩn đoán hình ảnh", "VERIFIED"],
    ["FR-09", "Tải tệp DICOM và kiểm chuẩn ảnh y khoa", "Chẩn đoán hình ảnh", "Cao (P1)", "Hỗ trợ tải tệp ảnh chuẩn DICOM (.dcm), tự động đọc thẻ Metadata (PatientID, Modality)", "VERIFIED"],
    ["FR-10", "Kích hoạt mô hình AI phân tích 14 bệnh lý", "AI Inference", "Cao (P1)", "Mô hình DenseNet121 dự đoán xác suất 14 chỉ dấu lồng ngực qua Celery Worker", "VERIFIED"],
    ["FR-11", "Tạo bản đồ nhiệt Grad-CAM Heatmap", "AI Inference", "Cao (P1)", "Trực quan hóa vùng tổn thương nghi ngờ trên ảnh gốc với lớp phủ màu trực quan", "VERIFIED"],
    ["FR-12", "Doctor Review và phê duyệt báo cáo CĐHA", "Khám bệnh", "Rất cao (P0)", "Bác sĩ đánh giá kết quả AI (ACCEPTED/MODIFIED/REJECTED), nhập kết luận lâm sàng và ký số", "VERIFIED"],
    ["FR-13", "Kê đơn thuốc điện tử ngoại trú", "Khám bệnh", "Cao (P1)", "Chọn danh mục thuốc bệnh viện, liều dùng, đường dùng, số ngày dùng, lưu đơn thuốc", "VERIFIED"],
    ["FR-14", "Quyết toán viện phí và xuất hóa đơn", "Thu ngân", "Cao (P1)", "Tổng hợp toàn bộ chi phí khám, xét nghiệm, chẩn đoán hình ảnh, thuốc; thu tiền", "VERIFIED"],
    ["FR-15", "Kiểm tra đơn và cấp phát thuốc an toàn", "Kho Dược", "Cao (P1)", "Dược sĩ kiểm tra trạng thái thanh toán, khóa cấp thuốc nếu chưa thanh toán, cấp phát khi PAID", "VERIFIED"],
    ["FR-16", "Chỉ định nhập viện điều trị nội trú", "Khám bệnh", "Cao (P1)", "Bác sĩ chuyển trạng thái Encounter thành ADMITTED, chuyển hồ sơ sang khoa nội trú", "VERIFIED"],
    ["FR-17", "Tiếp nhận nội trú và bố trí buồng giường", "Khoa Nội trú", "Cao (P1)", "Gán bệnh nhân vào giường trống tại buồng bệnh cụ thể, cập nhật trạng thái giường OCCUPIED", "VERIFIED"],
    ["FR-18", "Điều chuyển khoa phòng và buồng giường", "Khoa Nội trú", "Trung bình (P2)", "Chuyển bệnh nhân sang buồng khác khi có chỉ định, lưu lịch sử chuyển giường", "VERIFIED"],
    ["FR-19", "Quyết toán và hoàn tất hồ sơ xuất viện", "Khoa Nội trú", "Cao (P1)", "Tổng kết quá trình điều trị nội trú, quyết toán viện phí nội trú và trả giường thành AVAILABLE", "VERIFIED"],
    ["FR-20", "Tra cứu hồ sơ cá nhân qua Cổng bệnh nhân", "Cổng Bệnh nhân", "Trung bình (P2)", "Bệnh nhân tra cứu STT khám, lịch hẹn, kết quả xét nghiệm và đơn thuốc qua mã định danh", "VERIFIED"],
    ["FR-21", "Quản lý tài khoản và phân quyền vai trò (RBAC)", "Quản trị", "Rất cao (P0)", "Admin tạo người dùng, gán role, kiểm soát quyền truy cập chi tiết theo chức năng", "VERIFIED"],
    ["FR-22", "Ghi nhật ký kiểm toán bất biến (Audit Logging)", "Bảo mật", "Rất cao (P0)", "Tự động ghi lại mọi thao tác tạo/sửa/xóa/đăng nhập kèm IP, User, Timestamp, Resource", "VERIFIED"],
    ["FR-23", "Cô lập dữ liệu bệnh nhân (Data Isolation)", "Bảo mật", "Rất cao (P0)", "Bệnh nhân tuyệt đối không thể truy cập hồ sơ của bệnh nhân khác qua API hay URL", "VERIFIED"],
    ["FR-24", "Cấu hình danh mục cơ sở y tế và nội dung", "Quản trị", "Trung bình (P2)", "Admin cấu hình danh mục khoa phòng, dịch vụ kỹ thuật, thông tin liên hệ và tin tức bệnh viện", "VERIFIED"],
    ["FR-25", "Hiển thị Responsive và chuẩn tương phản WCAG AAA", "Frontend UI", "Trung bình (P2)", "Giao diện tương thích từ Mobile (360px) đến Desktop (1920px), màu xanh #123B5D đạt WCAG AAA (9.92:1)", "VERIFIED"]
]
add_sheet(wb, "Functional_Requirements", "MEDVISION AI — DANH MỤC YÊU CẦU CHỨC NĂNG (FUNCTIONAL REQUIREMENTS)", headers_fr, rows_fr)

# ==========================================================
# 5. Sheet: Use_Cases (Canonical UC-01 to UC-20)
# ==========================================================
headers_uc = ["Mã Use Case", "Tên Use Case Chính Thức", "Actor Chính", "Actor Phụ / Hệ Thống", "Tiền Điều Kiện", "Hậu Điều Kiện", "Mức Độ Ưu Tiên"]
rows_uc = [
    ["UC-01", "Đăng ký khám và Cấp số thứ tự", "RECEPTIONIST", "PATIENT", "Bệnh nhân đến quầy tiếp đón", "Tạo hồ sơ bệnh nhân, phát hành STT hàng đợi", "P1"],
    ["UC-02", "Khởi tạo lượt khám (Encounter)", "RECEPTIONIST", "DOCTOR", "Bệnh nhân đã có thông tin trong hệ thống", "Lượt khám chuyển sang trạng thái IN_PROGRESS", "P1"],
    ["UC-03", "Khám lâm sàng và Ghi nhận Sinh hiệu", "DOCTOR", "PATIENT", "Bệnh nhân có mặt tại phòng khám chuyên khoa", "Hồ sơ bệnh án cập nhật sinh hiệu và tự tính BMI", "P1"],
    ["UC-04", "Chỉ định Cận lâm sàng Xét nghiệm", "DOCTOR", "LAB_STAFF", "Encounter đang trong trạng thái IN_PROGRESS", "Chỉ định xuất hiện trên hàng đợi phòng Lab", "P1"],
    ["UC-05", "Tiếp nhận mẫu và Trả kết quả Xét nghiệm", "LAB_STAFF", "DOCTOR", "Chỉ định Lab ở trạng thái ORDERED", "Kết quả chỉ số sinh hóa được lưu và trả về bác sĩ điều trị", "P1"],
    ["UC-06", "Chỉ định và Thu nhận Ảnh X-quang DICOM", "IMAGING_STAFF", "DOCTOR", "Chỉ định CĐHA ở trạng thái ORDERED", "Ảnh DICOM được tải lên và đọc Metadata chuẩn y tế", "P1"],
    ["UC-07", "Kích hoạt Phân tích AI & Trích xuất Grad-CAM", "IMAGING_STAFF", "DenseNet121, Celery Worker", "Tệp DICOM hợp lệ đã được lưu trữ", "Dự đoán 14 bệnh lý và bản đồ nhiệt Grad-CAM hoàn tất", "P1"],
    ["UC-08", "Doctor Review, Thẩm định AI & Ký duyệt Báo cáo", "DOCTOR", "PATIENT", "Kết quả AI đã có trong hồ sơ lượt khám", "Báo cáo CĐHA chính thức được ký số và phát hành", "P0"],
    ["UC-09", "Kê đơn thuốc điện tử ngoại trú", "DOCTOR", "PHARMACIST", "Khám lâm sàng và chẩn đoán hoàn tất", "Đơn thuốc điện tử được tạo và chuyển sang Kho Dược", "P1"],
    ["UC-10", "Lập hóa đơn chi tiết và Quyết toán viện phí", "CASHIER", "PATIENT", "Các chỉ định dịch vụ và đơn thuốc đã kê xong", "Hóa đơn được thanh toán (PAID), in phiếu thu viện phí", "P1"],
    ["UC-11", "Kiểm tra hóa đơn và Cấp phát thuốc xuất kho", "PHARMACIST", "PATIENT", "Đơn thuốc đã thanh toán viện phí (PAID)", "Thuốc được trừ kho và bàn giao cho người bệnh", "P1"],
    ["UC-12", "Chỉ định Bệnh nhân Nhập viện Nội trú", "DOCTOR", "INPATIENT_STAFF", "Bác sĩ kết luận bệnh nhân cần lưu viện điều trị", "Tạo phiếu nhập viện, chuyển Encounter sang ADMITTED", "P1"],
    ["UC-13", "Bố trí Buồng bệnh và Gán Giường Nội trú", "INPATIENT_STAFF", "PATIENT", "Bệnh nhân có quyết định nhập viện", "Bệnh nhân được xếp vào giường cụ thể, giường thành OCCUPIED", "P1"],
    ["UC-14", "Theo dõi điều trị và Cập nhật Sinh hiệu Hàng ngày", "INPATIENT_STAFF", "DOCTOR", "Bệnh nhân đang nằm buồng điều trị", "Nhật ký theo dõi điều dưỡng được ghi nhận hàng ngày", "P2"],
    ["UC-15", "Thực hiện Chuyển buồng / Chuyển khoa", "INPATIENT_STAFF", "Hệ thống Quản lý Giường", "Có y lệnh chuyển chuyên khoa hoặc buồng điều trị", "Bệnh nhân chuyển giường mới, giường cũ chuyển AVAILABLE", "P2"],
    ["UC-16", "Quyết toán và Hoàn tất Hồ sơ Xuất viện", "INPATIENT_STAFF", "CASHIER, PATIENT", "Bác sĩ kết luận đủ điều kiện ra viện", "Quyết toán chi phí lưu viện, giải phóng giường bệnh", "P1"],
    ["UC-17", "Tra cứu thông tin cá nhân qua Cổng bệnh nhân", "PATIENT", "Cổng Bệnh nhân", "Bệnh nhân có mã hồ sơ hoặc số điện thoại", "Hiển thị STT hàng đợi, lịch sử khám, đơn thuốc và ảnh X-quang", "P2"],
    ["UC-18", "Quản lý Người dùng và Phân quyền RBAC", "ADMIN", "Nhân viên Bệnh viện", "Đăng nhập tài khoản Quản trị hệ thống", "Tài khoản nhân viên được tạo, kích hoạt và gán quyền chuẩn", "P0"],
    ["UC-19", "Giám sát Tiến trình AI & Tra cứu Audit Log", "ADMIN", "Hệ thống Bảo mật", "Đăng nhập quyền Admin", "Hiển thị tiến trình Celery Worker và nhật ký kiểm toán bất biến", "P0"],
    ["UC-20", "Cấu hình Danh mục Khoa phòng & Nội dung Cổng TT", "ADMIN", "Cổng Thông tin Bệnh viện", "Đăng nhập quyền Admin", "Cập nhật danh mục khoa phòng, bác sĩ trực, tin tức thông báo", "P2"]
]
add_sheet(wb, "Use_Cases", "MEDVISION AI — DANH MỤC USE CASE HỆ THỐNG CHÍNH THỨC", headers_uc, rows_uc)

# ==========================================================
# 6. Sheet: Test_Cases_All (64 Business Test Cases)
# ==========================================================
headers_tc_all = [
    "Test Case ID", "Module", "Role", "Tên Test Case", "Mục Tiêu Kiểm Thử",
    "Tiền Điều Kiện", "Dữ Liệu Kiểm Thử", "Các Bước Thực Hiện", "Kết Quả Mong Đợi",
    "Kết Quả Thực Tế", "Loại Test", "Mức Ưu Tiên", "Trạng Thái", "Tệp Nguồn", "Hàm / Bước Kiểm Thử", "Bằng Chứng"
]

# Raw 64 verified business test cases
raw_test_cases = [
    # PATIENT (6)
    ("TC-PAT-01", "Cổng Bệnh Nhân", "PATIENT", "Tra cứu STT hàng đợi cá nhân", "Xác minh bệnh nhân xem được số thứ tự khám trực tiếp", "BN đã tiếp nhận tại quầy", "PatientID=BN-001", "1. Đăng nhập Portal 2. Mở tab Hôm nay 3. Kiểm tra STT", "Hiển thị STT, phòng khám chỉ định, trạng thái WAITING", "PASS", "UI E2E", "P1", "PASS", "scripts/verify-patient-browser.mjs", "checkTodayQueue()", "patient-today.png"),
    ("TC-PAT-02", "Cổng Bệnh Nhân", "PATIENT", "Tra cứu lịch sử các lần khám", "Xác minh danh sách lượt khám hiển thị đầy đủ ngày giờ và bác sĩ", "BN có ít nhất 1 lần khám", "PatientID=BN-001", "1. Mở tab Lịch sử khám 2. Kiểm tra danh sách", "Danh sách hiển thị ngày khám, chuyên khoa, chẩn đoán sơ bộ", "PASS", "UI E2E", "P2", "PASS", "scripts/verify-patient-browser.mjs", "checkVisitsList()", "patient-visits.png"),
    ("TC-PAT-03", "Cổng Bệnh Nhân", "PATIENT", "Xem ảnh chụp X-quang DICOM", "Xác minh bệnh nhân xem được ảnh chụp X-quang phổi cá nhân", "Đã có ca chụp CĐHA", "StudyUID=1.2.840...", "1. Mở tab Chẩn đoán hình ảnh 2. Nhấp xem ca chụp", "Ảnh X-quang hiển thị rõ nét kèm thông tin kỹ thuật", "PASS", "UI E2E", "P1", "PASS", "scripts/verify-patient-browser.mjs", "checkStudies()", "patient-studies.png"),
    ("TC-PAT-04", "Cổng Bệnh Nhân", "PATIENT", "Xem báo cáo chẩn đoán đã duyệt", "Xác minh chỉ hiển thị báo cáo khi bác sĩ đã duyệt (Doctor Review)", "Bác sĩ đã ký duyệt báo cáo", "ReportID=REP-001", "1. Mở tab Báo cáo 2. Kiểm tra nội dung kết luận", "Báo cáo hiển thị kết luận bác sĩ, không hiển thị dữ liệu thô", "PASS", "UI E2E", "P1", "PASS", "scripts/verify-patient-browser.mjs", "checkReports()", "patient-reports.png"),
    ("TC-PAT-05", "Bảo Mật", "PATIENT", "Ngăn chặn truy cập hồ sơ bệnh nhân khác", "Xác minh IDOR không xảy ra khi đổi PatientID trên URL/API", "BN đăng nhập tài khoản A", "PatientID_A, PatientID_B", "1. Gửi GET /api/v1/patients/{ID_B} với token A", "Hệ thống trả mã lỗi 403 Forbidden hoặc 404 Not Found", "PASS", "Security API", "P0", "PASS", "backend/tests/test_patient_study.py", "test_patient_isolation()", "pytest-full.txt"),
    ("TC-PAT-06", "Bảo Mật", "PATIENT", "Ngăn chặn bệnh nhân truy cập API nội bộ", "Xác minh bệnh nhân không thể gọi API tiếp đón hay chẩn đoán", "BN có JWT hợp lệ", "GET /api/v1/encounters", "1. Gửi request quản lý lượt khám bằng token BN", "API trả về lỗi 403 Forbidden - Insufficient Permissions", "PASS", "Negative RBAC", "P0", "PASS", "verification/role-workflow/audit-role-workflows-evidence.mjs", "assertNegativeRBAC(patient)", "audit-execution-summary.json"),
    
    # RECEPTIONIST (6)
    ("TC-REC-01", "Tiếp Đón", "RECEPTIONIST", "Đăng ký hồ sơ bệnh nhân mới", "Xác minh tạo thành công bệnh nhân với đầy đủ thông tin hành chính", "Đăng nhập quầy tiếp đón", "Họ tên, Năm sinh, BHYT, SĐT", "1. Mở form Đăng ký 2. Nhập thông tin 3. Lưu", "Hồ sơ tạo thành công, sinh mã định danh BN duy nhất", "PASS", "Functional Web", "P1", "PASS", "scripts/verify-hospital-workflow-v2.mjs", "step1_reception_register()", "reception-patients.png"),
    ("TC-REC-02", "Tiếp Đón", "RECEPTIONIST", "Khởi tạo lượt khám (Encounter) mới", "Xác minh chuyển trạng thái khám thành IN_PROGRESS", "Bệnh nhân đã đăng ký", "PatientID, Khoa khám", "1. Chọn bệnh nhân 2. Chọn chuyên khoa 3. Khởi tạo khám", "Lượt khám được tạo, xuất hiện trong hàng đợi phòng khám", "PASS", "Integration", "P1", "PASS", "backend/tests/test_hospital_workflow.py", "test_create_encounter()", "pytest-full.txt"),
    ("TC-REC-03", "Tiếp Đón", "RECEPTIONIST", "Cấp số thứ tự và phân luồng phòng khám", "Xác minh phát hành STT tăng dần theo từng phòng khám", "Phòng khám đang hoạt động", "RoomID=P101", "1. Phân luồng BN vào phòng P101 2. Lấy STT", "Số thứ tự cấp thành công, cập nhật bảng hiển thị hàng đợi", "PASS", "UI E2E", "P1", "PASS", "scripts/verify-hospital-workflow-v2-full.mjs", "step2_queue_routing()", "reception-queue.png"),
    ("TC-REC-04", "Tiếp Đón", "RECEPTIONIST", "Tìm kiếm nhanh bệnh nhân qua SĐT/CCCD", "Xác minh khả năng truy vấn nhanh hồ sơ bệnh nhân cũ", "Hồ sơ đã có trong DB", "SĐT=0901234567", "1. Nhập SĐT vào thanh tìm kiếm 2. Nhấn Enter", "Hiển thị đúng hồ sơ bệnh nhân tương ứng trong < 500ms", "PASS", "Functional Web", "P2", "PASS", "scripts/verify-functional-web.mjs", "searchPatient()", "reception-patients.png"),
    ("TC-REC-05", "Bảo Mật", "RECEPTIONIST", "Ngăn chặn tiếp đón tự phê duyệt kết quả AI", "Xác minh nhân viên tiếp đón không thể gọi API duyệt báo cáo", "Token tiếp đón", "POST /api/v1/doctor-reviews", "1. Gọi API duyệt báo cáo bằng quyền tiếp đón", "Hệ thống từ chối với lỗi 403 Forbidden", "PASS", "Negative RBAC", "P0", "PASS", "verification/role-workflow/audit-role-workflows-evidence.mjs", "assertNegativeRBAC(reception)", "audit-execution-summary.json"),
    ("TC-REC-06", "Giao Diện", "RECEPTIONIST", "Kiểm tra hiển thị Dashboard Tiếp đón", "Xác minh các khối thống kê tiếp đón trong ngày hiển thị chuẩn", "Đăng nhập quầy tiếp đón", "N/A", "1. Điều hướng /reception/dashboard 2. Kiểm tra chỉ số", "Hiển thị tổng số tiếp đón, số đang chờ, số đã vào khám", "PASS", "UI Verification", "P2", "PASS", "scripts/verify-hospital-workflow-v2.mjs", "verifyReceptionDashboard()", "reception-dashboard.png"),
    
    # DOCTOR (8)
    ("TC-DOC-01", "Khám Bệnh", "DOCTOR", "Tiếp nhận bệnh nhân từ hàng đợi", "Xác minh bác sĩ mở hồ sơ bệnh nhân đang chờ khám thành công", "BN ở trạng thái WAITING", "EncounterID=ENC-001", "1. Mở danh sách chờ 2. Chọn BN 3. Bắt đầu khám", "Trạng thái chuyển sang IN_EXAMINATION, nạp hồ sơ bệnh án", "PASS", "Functional Web", "P1", "PASS", "scripts/verify-doctor-browser.mjs", "startExamination()", "doctor-worklist.png"),
    ("TC-DOC-02", "Khám Bệnh", "DOCTOR", "Ghi nhận chỉ số sinh hiệu (Vitals)", "Xác minh lưu trữ huyết áp, nhịp tim, thân nhiệt và SpO2, tự tính BMI", "Hồ sơ đang mở", "BP=120/80, HR=75, Temp=36.8, H=170, W=65", "1. Nhập sinh hiệu vào form 2. Nhấn Lưu", "Sinh hiệu lưu thành công vào bảng clinical_observations", "PASS", "Integration", "P2", "PASS", "backend/tests/test_hospital_workflow.py", "test_record_vitals()", "pytest-full.txt"),
    ("TC-DOC-03", "Khám Bệnh", "DOCTOR", "Chỉ định Gói Xét Nghiệm Cận Lâm Sàng", "Xác minh tạo chỉ định xét nghiệm và chuyển tới phòng Lab", "Encounter IN_EXAMINATION", "LabTestCode=CBC, GLU", "1. Chọn xét nghiệm 2. Nhập ghi chú 3. Phát hành chỉ định", "Chỉ định Lab tạo ở trạng thái ORDERED, xuất hiện tại Lab", "PASS", "Integration", "P1", "PASS", "backend/tests/test_hospital_workflow.py", "test_create_lab_order()", "pytest-full.txt"),
    ("TC-DOC-04", "Khám Bệnh", "DOCTOR", "Chỉ định Chụp X-quang Lồng Ngực", "Xác minh tạo chỉ định CĐHA đồng bộ tới phòng chụp", "Encounter IN_EXAMINATION", "Modality=DX, Chest PA", "1. Chọn chỉ định chụp X-quang 2. Xác nhận", "Chỉ định CĐHA tạo thành công, trạng thái ORDERED", "PASS", "Integration", "P1", "PASS", "backend/tests/test_hospital_workflow.py", "test_create_imaging_order()", "pytest-full.txt"),
    ("TC-DOC-05", "Chẩn Đoán AI", "DOCTOR", "Xem dự đoán AI và bản đồ Grad-CAM Heatmap", "Xác minh bác sĩ xem được bản đồ nhiệt trực quan hóa chú ý của AI", "Ca chụp đã chạy AI", "StudyUID, HeatmapOverlay", "1. Mở tab Chẩn đoán hình ảnh 2. Xem ảnh kèm AI overlay", "Hiển thị ảnh DICOM cùng lớp phủ Grad-CAM và điểm xác suất 14 bệnh lý", "PASS", "UI E2E", "P1", "PASS", "scripts/verify-real-ai-browser.mjs", "verifyGradCamDisplay()", "doctor-worklist.png"),
    ("TC-DOC-06", "Hội Chẩn", "DOCTOR", "Doctor Review - Thẩm định và Ký số Báo cáo", "Xác minh bác sĩ có quyền chấp thuận/bác bỏ AI và kết luận chẩn đoán", "AI inference hoàn tất", "ReviewStatus=ACCEPTED, Conclusion", "1. Nhập đánh giá lâm sàng 2. Xác nhận Doctor Review", "Báo cáo chính thức phát hành, lưu vết danh tính bác sĩ duyệt", "PASS", "Integration", "P0", "PASS", "backend/tests/test_imaging.py", "test_doctor_review_workflow()", "pytest-full.txt"),
    ("TC-DOC-07", "Điều Trị", "DOCTOR", "Kê đơn thuốc điện tử ngoại trú", "Xác minh kê đơn thuốc với liều lượng và hướng dẫn sử dụng", "Khám bệnh hoàn tất", "Thuốc A (10v), Thuốc B (20v)", "1. Thêm thuốc vào đơn 2. Nhập liều dùng 3. Ký đơn thuốc", "Đơn thuốc điện tử lưu trạng thái PRESCRIBED, gửi sang Thu ngân/Dược", "PASS", "Functional Web", "P1", "PASS", "scripts/verify-hospital-workflow-v2.mjs", "step5_prescribe()", "doctor-dashboard.png"),
    ("TC-DOC-08", "Điều Trị", "DOCTOR", "Chỉ định Bệnh nhân Nhập viện Nội trú", "Xác minh chuyển bệnh nhân nặng sang điều trị nội trú", "Bệnh cần nằm viện", "DepartmentID=KNOI, Lý do", "1. Chọn Chỉ định nhập viện 2. Chọn khoa tiếp nhận", "Encounter chuyển trạng thái ADMITTED, chuyển giao khoa nội trú", "PASS", "Integration", "P1", "PASS", "backend/tests/test_hospital_workflow.py", "test_admit_inpatient()", "pytest-full.txt"),

    # LAB_STAFF (5)
    ("TC-LAB-01", "Xét Nghiệm", "LAB_STAFF", "Tiếp nhận danh sách chỉ định Xét nghiệm", "Xác minh danh sách chỉ định hiển thị đúng thông tin bệnh nhân", "Bác sĩ đã tạo chỉ định", "LabOrderID", "1. Đăng nhập /lab 2. Mở Hàng đợi xét nghiệm", "Hiển thị đầy đủ danh sách bệnh nhân đang chờ lấy mẫu", "PASS", "UI Verification", "P1", "PASS", "scripts/verify-hospital-workflow-v2-full.mjs", "step_lab_queue()", "lab-queue.png"),
    ("TC-LAB-02", "Xét Nghiệm", "LAB_STAFF", "Cập nhật trạng thái Lấy Mẫu Bệnh Phẩm", "Xác minh chuyển trạng thái chỉ định sang COLLECTED", "Chỉ định ORDERED", "SampleType=Blood", "1. Chọn chỉ định 2. Xác nhận đã lấy mẫu", "Trạng thái chuyển thành COLLECTED kèm thời gian lấy mẫu", "PASS", "Integration", "P2", "PASS", "backend/tests/test_hospital_workflow.py", "test_collect_lab_sample()", "pytest-full.txt"),
    ("TC-LAB-03", "Xét Nghiệm", "LAB_STAFF", "Nhập kết quả chỉ số xét nghiệm và Trả kết quả", "Xác minh nhập kết quả số học, cảnh báo vượt ngưỡng tham chiếu", "Mẫu đã phân tích", "RBC=4.8, WBC=12.5 (High)", "1. Nhập chỉ số 2. Nhấn Hoàn tất & Trả kết quả", "Trạng thái chuyển COMPLETED, cờ bất thường hiển thị màu đỏ", "PASS", "Integration", "P1", "PASS", "backend/tests/test_hospital_workflow.py", "test_complete_lab_order()", "pytest-full.txt"),
    ("TC-LAB-04", "Bảo Mật", "LAB_STAFF", "Ngăn chặn KTV Xét nghiệm kê đơn thuốc", "Xác minh KTV Lab không có quyền gọi API kê đơn", "Token LAB_STAFF", "POST /api/v1/prescriptions", "1. Gọi API kê đơn bằng quyền LAB_STAFF", "Hệ thống từ chối với mã lỗi 403 Forbidden", "PASS", "Negative RBAC", "P0", "PASS", "verification/role-workflow/audit-role-workflows-evidence.mjs", "assertNegativeRBAC(lab)", "audit-execution-summary.json"),
    ("TC-LAB-05", "Giao Diện", "LAB_STAFF", "Xác minh bảng hàng đợi Lab đạt chuẩn tương phản", "Đảm bảo giao diện phòng lab dễ quan sát trong điều kiện phòng tối", "Màn hình Lab", "Màu sắc #123B5D / #FFFFFF", "1. Kiểm tra style bảng hàng đợi Lab", "Độ tương phản đạt chuẩn WCAG AAA (11.60:1), phân biệt rõ trạng thái mẫu", "PASS", "UI Verification", "P2", "PASS", "scripts/verify-functional-web.mjs", "verifyLabQueueStyle()", "lab-queue.png"),

    # IMAGING_STAFF (6)
    ("TC-IMG-01", "CĐHA", "IMAGING_STAFF", "Tiếp nhận hàng đợi chụp X-quang", "Xác minh kỹ thuật viên nhìn thấy danh sách ca chụp được phân công", "Bác sĩ đã chỉ định X-quang", "ImagingOrderID", "1. Đăng nhập /imaging 2. Mở Hàng đợi chụp", "Danh sách hiển thị bệnh nhân, vùng chụp (Ngực thẳng/nghiêng)", "PASS", "UI Verification", "P1", "PASS", "scripts/verify-hospital-workflow-v2.mjs", "step_imaging_queue()", "imaging-queue.png"),
    ("TC-IMG-02", "CĐHA", "IMAGING_STAFF", "Tải lên tệp ảnh y khoa chuẩn DICOM (.dcm)", "Xác minh hệ thống đọc đúng Header DICOM và trích xuất Metadata", "Tệp DICOM chuẩn", "chest_xray_sample.dcm", "1. Chọn tệp DICOM 2. Nhấn Tải lên", "Tệp lưu trữ thành công, trích xuất PatientName, Modality=DX", "PASS", "Integration", "P1", "PASS", "backend/tests/test_imaging.py", "test_upload_dicom()", "pytest-full.txt"),
    ("TC-IMG-03", "CĐHA & AI", "IMAGING_STAFF", "Kích hoạt mô hình AI phân tích tự động", "Xác minh kích hoạt tác vụ Celery chạy mô hình DenseNet121", "Ảnh DICOM đã tải lên", "StudyUID", "1. Nhấn Chạy AI Phân Tích", "Tác vụ gửi sang Celery/Redis, trả về task_id hợp lệ", "PASS", "Integration", "P1", "PASS", "backend/tests/test_real_ai.py", "test_trigger_ai_inference()", "pytest-full.txt"),
    ("TC-IMG-04", "CĐHA & AI", "IMAGING_STAFF", "Kiểm tra kết quả trích xuất bản đồ Grad-CAM", "Xác minh ảnh nhiệt Grad-CAM sinh ra khớp với kích thước ảnh gốc", "AI inference hoàn tất", "GradCamMatrix", "1. Lấy kết quả AI từ API", "Trả về mảng xác suất 14 chỉ dấu phổi kèm đường dẫn file heatmap", "PASS", "Integration", "P1", "PASS", "backend/tests/test_real_ai.py", "test_gradcam_generation()", "pytest-full.txt"),
    ("TC-IMG-05", "CĐHA", "IMAGING_STAFF", "Xem danh sách các ca chụp trong hệ thống (Studies)", "Xác minh tra cứu lịch sử chụp X-quang theo ngày và theo mã BN", "Có nhiều ca chụp trong DB", "DateRange, Modality=DX", "1. Mở màn hình Quản lý ca chụp 2. Lọc theo ngày", "Hiển thị danh sách ca chụp, trạng thái AI, ảnh thu nhỏ (thumbnail)", "PASS", "UI Verification", "P2", "PASS", "scripts/verify-hospital-workflow-v2.mjs", "verifyImagingStudies()", "imaging-studies.png"),
    ("TC-IMG-06", "Bảo Mật", "IMAGING_STAFF", "Ngăn chặn KTV CĐHA tự ý chỉnh sửa kết luận lâm sàng", "Xác minh KTV không có quyền thay đổi chẩn đoán của bác sĩ", "Token IMAGING_STAFF", "PUT /api/v1/encounters/{id}", "1. Gửi request sửa chẩn đoán lâm sàng bằng token CĐHA", "Hệ thống từ chối với lỗi 403 Forbidden", "PASS", "Negative RBAC", "P0", "PASS", "verification/role-workflow/audit-role-workflows-evidence.mjs", "assertNegativeRBAC(imaging)", "audit-execution-summary.json"),

    # CASHIER (5)
    ("TC-BIL-01", "Viện Phí", "CASHIER", "Tiếp nhận hàng đợi thanh toán viện phí", "Xác minh thu ngân thấy danh sách bệnh nhân đã hoàn tất khám/kê đơn", "BN đã khám xong", "EncounterID", "1. Đăng nhập /cashier/queue 2. Mở Hàng đợi thanh toán", "Hiển thị danh sách chờ thanh toán kèm tổng tiền ước tính", "PASS", "UI Verification", "P1", "PASS", "scripts/verify-hospital-workflow-v2.mjs", "step_billing_queue()", "cashier-queue.png"),
    ("TC-BIL-02", "Viện Phí", "CASHIER", "Tổng hợp chi phí và Phát hành Hóa Đơn (Invoice)", "Xác minh tổng hợp đầy đủ tiền khám, xét nghiệm, X-quang và thuốc", "Các chỉ định hoàn tất", "Services + Prescriptions", "1. Chọn bệnh nhân 2. Nhấn Tạo Hóa Đơn", "Hóa đơn sinh ra với trạng thái PENDING, liệt kê chi tiết từng mục", "PASS", "Integration", "P1", "PASS", "backend/tests/test_hospital_workflow.py", "test_create_invoice()", "pytest-full.txt"),
    ("TC-BIL-03", "Viện Phí", "CASHIER", "Ghi nhận thanh toán và In biên lai thu tiền", "Xác minh chuyển trạng thái hóa đơn sang PAID", "Hóa đơn PENDING", "Amount, PaymentMethod=CASH", "1. Nhập số tiền thu 2. Chọn Tiền mặt 3. Xác nhận", "Hóa đơn chuyển PAID, cập nhật thời gian thanh toán và mã giao dịch", "PASS", "Integration", "P1", "PASS", "backend/tests/test_hospital_workflow.py", "test_pay_invoice()", "pytest-full.txt"),
    ("TC-BIL-04", "Bảo Mật", "CASHIER", "Ngăn chặn thu ngân tự ý sửa kết quả xét nghiệm/AI", "Xác minh nhân viên thu ngân không thể can thiệp dữ liệu cận lâm sàng", "Token CASHIER", "POST /api/v1/lab-orders/{id}/results", "1. Gửi request nhập chỉ số lab bằng token thu ngân", "Hệ thống từ chối với mã lỗi 403 Forbidden", "PASS", "Negative RBAC", "P0", "PASS", "verification/role-workflow/audit-role-workflows-evidence.mjs", "assertNegativeRBAC(billing)", "audit-execution-summary.json"),
    ("TC-BIL-05", "Giao Diện", "CASHIER", "Kiểm tra hiển thị chi tiết hóa đơn tài chính", "Xác minh bảng chi tiết viện phí hiển thị rõ ràng, chuẩn định dạng tiền tệ VNĐ", "Hóa đơn đã tạo", "InvoiceID", "1. Mở modal chi tiết hóa đơn", "Hiển thị số tiền phân tách hàng nghìn (ví dụ 350,000 VNĐ), thuế VAT", "PASS", "UI Verification", "P2", "PASS", "scripts/verify-hospital-workflow-v2-full.mjs", "verifyInvoiceDetail()", "cashier-queue.png"),

    # PHARMACIST (5)
    ("TC-PHA-01", "Kho Dược", "PHARMACIST", "Tiếp nhận hàng đợi đơn thuốc chờ cấp phát", "Xác minh dược sĩ nhìn thấy đơn thuốc đã được thanh toán", "Đơn thuốc đã thanh toán", "PrescriptionID", "1. Đăng nhập /pharmacy/queue 2. Mở Hàng đợi đơn thuốc", "Hiển thị đơn thuốc ở trạng thái PAID, sẵn sàng soạn thuốc", "PASS", "UI Verification", "P1", "PASS", "scripts/verify-hospital-workflow-v2.mjs", "step_pharmacy_queue()", "pharmacy-queue.png"),
    ("TC-PHA-02", "Kho Dược", "PHARMACIST", "Ngăn chặn cấp thuốc khi đơn chưa thanh toán", "Xác minh không cho phép xuất kho đối với đơn thuốc chưa thanh toán viện phí", "Đơn thuốc PENDING", "PrescriptionID (Unpaid)", "1. Thử nhấn nút Cấp phát thuốc trên đơn chưa đóng tiền", "Hệ thống khóa nút hoặc báo lỗi 'Đơn thuốc chưa được thanh toán'", "PASS", "Functional Web", "P0", "PASS", "scripts/verify-hospital-workflow-v2-full.mjs", "verifyUnpaidPrescriptionBlocked()", "pharmacy-queue.png"),
    ("TC-PHA-03", "Kho Dược", "PHARMACIST", "Xác nhận Xuất kho và Cấp phát thuốc thành công", "Xác minh chuyển trạng thái đơn thuốc sang DISPENSED", "Đơn thuốc đã thanh toán", "PrescriptionID (Paid)", "1. Kiểm tra đơn 2. Nhấn Xác nhận cấp phát thuốc", "Đơn thuốc chuyển DISPENSED, trừ tồn kho dược và hoàn tất quy trình", "PASS", "Integration", "P1", "PASS", "backend/tests/test_hospital_workflow.py", "test_dispense_medication()", "pytest-full.txt"),
    ("TC-PHA-04", "Bảo Mật", "PHARMACIST", "Ngăn chặn Dược sĩ tự ý thay đổi chẩn đoán y khoa", "Xác minh dược sĩ không thể can thiệp chẩn đoán bệnh của bác sĩ", "Token PHARMACIST", "PUT /api/v1/encounters/{id}", "1. Gọi API sửa thông tin khám bằng token dược sĩ", "Hệ thống từ chối với lỗi 403 Forbidden", "PASS", "Negative RBAC", "P0", "PASS", "verification/role-workflow/audit-role-workflows-evidence.mjs", "assertNegativeRBAC(pharmacy)", "audit-execution-summary.json"),
    ("TC-PHA-05", "Giao Diện", "PHARMACIST", "Kiểm tra hiển thị liều dùng và hướng dẫn dùng thuốc", "Đảm bảo hiển thị đầy đủ hướng dẫn uống thuốc để dược sĩ dặn dò bệnh nhân", "Đơn thuốc hợp lệ", "Hướng dẫn sử dụng", "1. Mở chi tiết đơn thuốc", "Hiển thị rõ: Sáng 1v, Chiều 1v sau ăn, cảnh báo chống chỉ định", "PASS", "UI Verification", "P2", "PASS", "scripts/verify-functional-web.mjs", "verifyPrescriptionInstructions()", "pharmacy-queue.png"),

    # INPATIENT_STAFF (6)
    ("TC-INP-01", "Nội Trú", "INPATIENT_STAFF", "Tiếp nhận bệnh nhân nhập viện nội trú", "Xác minh danh sách bệnh nhân có chỉ định nhập viện hiển thị tại khoa", "Bác sĩ đã chỉ định nhập viện", "Encounter ADMITTED", "1. Đăng nhập /inpatient/admissions 2. Mở Tiếp nhận nhập viện", "Hiển thị danh sách bệnh nhân chờ bố trí buồng giường", "PASS", "UI Verification", "P1", "PASS", "scripts/verify-hospital-workflow-v2.mjs", "step_inpatient_admissions()", "inpatient-admissions.png"),
    ("TC-INP-02", "Nội Trú", "INPATIENT_STAFF", "Bố trí buồng bệnh và Gán giường điều trị", "Xác minh xếp bệnh nhân vào giường trống thành công", "Giường AVAILABLE", "BedID=G101, PatientID", "1. Chọn buồng bệnh 2. Chọn giường trống 3. Gán BN", "Giường chuyển trạng thái OCCUPIED, tạo bản ghi InpatientStay", "PASS", "Integration", "P1", "PASS", "backend/tests/test_hospital_workflow.py", "test_assign_bed()", "pytest-full.txt"),
    ("TC-INP-03", "Nội Trú", "INPATIENT_STAFF", "Thực hiện Điều chuyển Giường nội trú", "Xác minh chuyển bệnh nhân từ giường cũ sang giường mới", "BN đang nằm giường cũ", "Bed_Old, Bed_New (Trống)", "1. Chọn Chuyển giường 2. Chọn giường đích 3. Xác nhận", "Giường cũ chuyển AVAILABLE, giường mới chuyển OCCUPIED", "PASS", "Integration", "P2", "PASS", "backend/tests/test_hospital_workflow.py", "test_transfer_bed()", "pytest-full.txt"),
    ("TC-INP-04", "Nội Trú", "INPATIENT_STAFF", "Ghi nhận diễn tiến và Sinh hiệu nội trú hàng ngày", "Xác minh lưu trữ nhật ký theo dõi điều dưỡng", "BN đang nằm viện", "Temp=37.0, Ghi chú điều dưỡng", "1. Mở hồ sơ nội trú 2. Nhập sinh hiệu hàng ngày 3. Lưu", "Dữ liệu sinh hiệu lưu thành công vào hồ sơ điều trị nội trú", "PASS", "Integration", "P2", "PASS", "backend/tests/test_hospital_workflow.py", "test_inpatient_daily_vitals()", "pytest-full.txt"),
    ("TC-INP-05", "Nội Trú", "INPATIENT_STAFF", "Hoàn tất thủ tục Xuất Viện và Giải phóng giường", "Xác minh cho bệnh nhân ra viện và trả giường về trạng thái trống", "Bác sĩ cho ra viện", "StayID, DischargeReason", "1. Nhấn Cho xuất viện 2. Xác nhận hoàn tất", "Hồ sơ nội trú kết thúc (DISCHARGED), giường chuyển AVAILABLE", "PASS", "Integration", "P1", "PASS", "backend/tests/test_hospital_workflow.py", "test_discharge_inpatient()", "pytest-full.txt"),
    ("TC-INP-06", "Bảo Mật", "INPATIENT_STAFF", "Ngăn chặn nhân viên nội trú chỉnh sửa phân quyền hệ thống", "Xác minh điều dưỡng nội trú không thể can thiệp tài khoản hay RBAC", "Token INPATIENT_STAFF", "POST /api/v1/admin/users", "1. Gửi request tạo user mới bằng quyền nội trú", "Hệ thống từ chối với lỗi 403 Forbidden", "PASS", "Negative RBAC", "P0", "PASS", "verification/role-workflow/audit-role-workflows-evidence.mjs", "assertNegativeRBAC(inpatient)", "audit-execution-summary.json"),

    # ADMIN (8)
    ("TC-ADM-01", "Quản Trị", "ADMIN", "Truy cập Dashboard Quản trị và giám sát hệ thống", "Xác minh dashboard hiển thị các chỉ số tải, số user, số ca chụp và worker", "Đăng nhập ADMIN", "AdminCredentials", "1. Đăng nhập /admin 2. Kiểm tra tổng quan", "Hiển thị đầy đủ thông số hệ thống, không có lỗi console", "PASS", "UI Verification", "P1", "PASS", "scripts/verify-admin-browser.mjs", "verifyAdminDashboard()", "admin-dashboard.png"),
    ("TC-ADM-02", "Quản Trị", "ADMIN", "Quản lý danh sách Người dùng (Users)", "Xác minh xem, tìm kiếm, kích hoạt và khóa tài khoản nhân viên", "Quyền ADMIN", "UserList", "1. Mở màn hình Users 2. Lọc danh sách", "Hiển thị danh sách người dùng kèm trạng thái hoạt động", "PASS", "UI Verification", "P1", "PASS", "scripts/verify-admin-browser.mjs", "verifyAdminUsers()", "admin-users.png"),
    ("TC-ADM-03", "Quản Trị", "ADMIN", "Quản lý Vai trò và Ma trận Phân quyền (Roles & Permissions)", "Xác minh cấu hình chi tiết quyền hạn cho từng vai trò", "Quyền ADMIN", "RolePermissions", "1. Mở màn hình Roles & Permissions 2. Kiểm tra", "Hiển thị bảng ma trận phân quyền 10 roles và các scope tương ứng", "PASS", "UI Verification", "P0", "PASS", "scripts/verify-admin-browser.mjs", "verifyAdminPermissions()", "admin-permissions.png"),
    ("TC-ADM-04", "Quản Trị", "ADMIN", "Cấu hình Cơ cấu Tổ chức Khoa Phòng Bệnh viện", "Xác minh thêm mới/chỉnh sửa danh mục khoa phòng và buồng bệnh", "Quyền ADMIN", "DeptName, RoomNumber", "1. Mở màn hình Thiết lập Bệnh viện 2. Thêm phòng khám", "Khoa phòng mới lưu thành công, hiển thị tức thì tại phân hệ Tiếp đón", "PASS", "UI Verification", "P2", "PASS", "scripts/verify-admin-browser.mjs", "verifyHospitalSetup()", "admin-hospital.png"),
    ("TC-ADM-05", "Quản Trị AI", "ADMIN", "Giám sát Hàng đợi và Tiến trình AI (AI Jobs Queue)", "Xác minh theo dõi trạng thái các tác vụ phân tích AI trên Celery/Redis", "Quyền ADMIN", "AIJobsQueue", "1. Mở màn hình Giám sát AI 2. Kiểm tra tiến trình", "Hiển thị trạng thái các job: SUCCESS, PENDING, RUNNING, FAILURE", "PASS", "UI Verification", "P1", "PASS", "scripts/verify-admin-browser.mjs", "verifyAIJobs()", "admin-ai-jobs.png"),
    ("TC-ADM-06", "Kiểm Toán", "ADMIN", "Tra cứu Nhật ký Kiểm toán Bất biến (Audit Log Trail)", "Xác minh mọi thao tác tạo/sửa/xóa/đăng nhập đều được ghi nhận", "Hệ thống có phát sinh tác vụ", "AuditEvents", "1. Mở màn hình Nhật ký Kiểm toán 2. Lọc theo User/Action", "Hiển thị timestamp, user, action, resource_id chi tiết", "PASS", "Security Audit", "P0", "PASS", "scripts/verify-admin-browser.mjs", "verifyAuditLogs()", "admin-audit.png"),
    ("TC-ADM-07", "Quản Trị", "ADMIN", "Quản lý Nội dung Cổng thông tin Công cộng", "Xác minh biên tập tin tức, giới thiệu chuyên khoa và hotline trên trang chủ", "Quyền ADMIN", "ArticleContent, Hotline", "1. Mở màn hình Nội dung Công cộng 2. Lưu thay đổi", "Nội dung cập nhật hiển thị đồng bộ trên trang chủ công cộng", "PASS", "UI Verification", "P2", "PASS", "scripts/verify-admin-browser.mjs", "verifyPublicContent()", "admin-public-content.png"),
    ("TC-ADM-08", "Bảo Mật", "ADMIN", "Kiểm tra tính bất biến của bản ghi Audit Log tại tầng API", "Xác minh không ai kể cả Admin có thể chỉnh sửa hay xóa bản ghi kiểm toán qua API", "AuditLog record ID=1", "DELETE /api/v1/admin/audit-logs/1", "1. Gửi request DELETE bản ghi audit log", "API trả về lỗi 405 Method Not Allowed hoặc 403 Forbidden (Bất biến API)", "PASS", "Security API", "P0", "PASS", "backend/tests/test_admin.py", "test_audit_log_immutability()", "pytest-full.txt"),

    # STAFF (3)
    ("TC-STF-01", "Tương Thích", "STAFF", "Truy cập giao diện Tiếp đón hỗ trợ phân luồng", "Xác minh vai trò STAFF kế thừa quyền tiếp đón và điều phối", "User có role STAFF", "StaffCredentials", "1. Đăng nhập hệ thống 2. Điều hướng /reception", "Truy cập thành công workspace tiếp đón mà không bị chặn quyền", "PASS", "Role Guard", "P2", "PASS", "scripts/verify-staff-browser.mjs", "verifyStaffReceptionAccess()", "reception-queue.png"),
    ("TC-STF-02", "Tương Thích", "STAFF", "Hỗ trợ ghi nhận thông tin hành chính bệnh nhân", "Xác minh nhân viên chung tạo được hồ sơ bệnh nhân cơ bản", "Role STAFF", "PatientInfo", "1. Nhập thông tin bệnh nhân 2. Lưu", "Hồ sơ lưu thành công vào cơ sở dữ liệu", "PASS", "Integration", "P2", "PASS", "backend/tests/test_hospital_workflow.py", "test_staff_create_patient()", "pytest-full.txt"),
    ("TC-STF-03", "Bảo Mật", "STAFF", "Ngăn chặn role STAFF truy cập cấu hình Quản trị", "Xác minh nhân viên chung không thể mở workspace Quản trị", "Token STAFF", "GET /api/v1/admin/roles", "1. Truy cập /admin bằng tài khoản STAFF", "Hệ thống từ chối truy cập và chuyển hướng về trang được cấp phép", "PASS", "Negative RBAC", "P0", "PASS", "verification/role-workflow/audit-role-workflows-evidence.mjs", "assertNegativeRBAC(staff)", "audit-execution-summary.json"),

    # CROSS-ROLE E2E WORKFLOW (6)
    ("TC-E2E-01", "Quy Trình Khép Kín", "MULTI-ROLE", "E2E Khám Ngoại Trú Đầy Đủ (Outpatient Complete)", "Xác minh toàn bộ chu trình: Tiếp đón -> Khám -> Cận lâm sàng -> Kê đơn -> Viện phí -> Cấp thuốc", "Hệ thống sẵn sàng", "Patient E2E-01", "1. Tiếp đón tạo BN & Encounter 2. Bác sĩ khám 3. Thu ngân thu tiền 4. Dược phát thuốc", "Encounter hoàn tất chu trình ở trạng thái COMPLETED, các hóa đơn PAID", "PASS", "E2E Workflow", "P0", "PASS", "scripts/verify-hospital-workflow-v2-full.mjs", "verifyFullOutpatientWorkflow()", "verify-hospital-workflow-v2-full.txt"),
    ("TC-E2E-02", "Quy Trình CĐHA & AI", "MULTI-ROLE", "E2E Chỉ Định X-quang, Chạy AI và Bác Sĩ Ký Báo Cáo", "Xác minh chu trình từ bác sĩ chỉ định, KTV tải DICOM, chạy AI đến bác sĩ thẩm định", "Ca chụp mới", "Patient E2E-02, DICOM", "1. Bác sĩ chỉ định X-quang 2. KTV tải ảnh & kích hoạt AI 3. Bác sĩ duyệt & ký số", "Báo cáo phát hành chính thức, kết luận lâm sàng lưu vào hồ sơ bệnh án", "PASS", "E2E Workflow", "P0", "PASS", "scripts/verify-hospital-workflow-v2.mjs", "verifyImagingAIWorkflow()", "verify-hospital-workflow-v2.txt"),
    ("TC-E2E-03", "Quy Trình Nội Trú", "MULTI-ROLE", "E2E Chỉ Định Nhập Viện, Cấp Giường và Xuất Viện", "Xác minh chu trình: Khám -> Chỉ định nhập viện -> Xếp buồng giường -> Theo dõi -> Xuất viện", "BN ngoại trú chuyển nặng", "Patient E2E-03", "1. Bác sĩ chỉ định nhập viện 2. Nội trú cấp giường 3. Xuất viện & giải phóng giường", "Bệnh nhân ra viện thành công, giường phục hồi trạng thái AVAILABLE", "PASS", "E2E Workflow", "P1", "PASS", "scripts/verify-hospital-workflow-v2-full.mjs", "verifyInpatientStayWorkflow()", "verify-hospital-workflow-v2-full.txt"),
    ("TC-E2E-04", "Quy Trình Tài Chính", "MULTI-ROLE", "E2E Khóa Chức Năng Cấp Thuốc Khi Chưa Thanh Toán Viện Phí", "Xác minh tính chặt chẽ giữa phân hệ Viện phí (Billing) và Kho Dược (Pharmacy)", "Đơn thuốc mới kê", "Prescription Unpaid", "1. Bác sĩ kê đơn 2. Dược kiểm tra -> Bị khóa 3. Thu ngân thu tiền -> Dược mở khóa", "Kho dược chỉ xuất thuốc khi hóa đơn đã được thanh toán đầy đủ", "PASS", "E2E Workflow", "P0", "PASS", "scripts/verify-hospital-workflow-v2.mjs", "verifyBillingPharmacyEnforcement()", "verify-hospital-workflow-v2.txt"),
    ("TC-E2E-05", "Đồng Bộ Bệnh Nhân", "MULTI-ROLE", "E2E Đồng Bộ Kết Quả Về Cổng Bệnh Nhân Thời Gian Thực", "Xác minh khi bác sĩ duyệt kết quả, bệnh nhân thấy ngay trên cổng cá nhân", "BN có tài khoản portal", "Encounter + Reports", "1. Khám và duyệt báo cáo trên phân hệ Bác sĩ 2. Đăng nhập Portal BN kiểm tra", "Portal bệnh nhân hiển thị đúng và tức thì kết quả vừa duyệt", "PASS", "E2E Workflow", "P1", "PASS", "scripts/verify-hospital-workflow-v2-full.mjs", "verifyPatientPortalSync()", "verify-hospital-workflow-v2-full.txt"),
    ("TC-E2E-06", "Kiểm Toán Tự Động", "MULTI-ROLE", "E2E Ghi Nhận Nhật Ký Kiểm Toán Xuyên Suốt Mọi Bước", "Xác minh chuỗi hành vi từ Tiếp đón đến Ra viện đều có bản ghi kiểm toán tương ứng", "Quy trình E2E thực thi", "Encounter Actions", "1. Thực thi toàn bộ chu trình khám bệnh 2. Tra cứu bảng Audit Log", "Tất cả các sự kiện CREATE_ENCOUNTER, ORDER_LAB, RUN_AI, DOCTOR_REVIEW, PAY_INVOICE đều có trong Audit Log", "PASS", "E2E Security", "P0", "PASS", "scripts/verify-admin-browser.mjs", "verifyCrossRoleAuditTrail()", "admin-audit-events-sample.json")
]

rows_tc_all = [list(item) for item in raw_test_cases]
add_sheet(wb, "Test_Cases_All", "MEDVISION AI — DANH MỤC TOÀN BỘ 64 TEST CASES HỆ THỐNG", headers_tc_all, rows_tc_all)

# ==========================================================
# 7-17: Sheets for each specific Role
# ==========================================================
role_sheet_configs = [
    ("TC_PATIENT", "PATIENT", "BỆNH NHÂN (PATIENT WORKSPACE)"),
    ("TC_RECEPTION", "RECEPTIONIST", "TIẾP ĐÓN (RECEPTIONIST WORKSPACE)"),
    ("TC_DOCTOR", "DOCTOR", "BÁC SĨ (DOCTOR WORKSPACE)"),
    ("TC_LAB", "LAB_STAFF", "XÉT NGHIỆM (LABORATORY WORKSPACE)"),
    ("TC_IMAGING", "IMAGING_STAFF", "CHẨN ĐOÁN HÌNH ẢNH & AI (IMAGING WORKSPACE)"),
    ("TC_BILLING", "CASHIER", "THU NGÂN & VIỆN PHÍ (BILLING WORKSPACE)"),
    ("TC_PHARMACY", "PHARMACIST", "KHO DƯỢC (PHARMACY WORKSPACE)"),
    ("TC_INPATIENT", "INPATIENT_STAFF", "KHOA NỘI TRÚ (INPATIENT WORKSPACE)"),
    ("TC_ADMIN", "ADMIN", "QUẢN TRỊ HỆ THỐNG (ADMIN WORKSPACE)"),
    ("TC_STAFF", "STAFF", "CÁN BỘ NHÂN VIÊN CHUNG (STAFF COMPATIBILITY)"),
    ("TC_CROSS_ROLE", "MULTI-ROLE", "QUY TRÌNH LIÊN KẾT NHIỀU VAI TRÒ (CROSS-ROLE E2E)")
]

for sheet_code, role_code, title_desc in role_sheet_configs:
    filtered_rows = [r for r in rows_tc_all if r[2] == role_code]
    add_sheet(wb, sheet_code, f"MEDVISION AI — TEST CASES ROLE {title_desc}", headers_tc_all, filtered_rows)

# ==========================================================
# 18. Sheet: Automated_Tests
# ==========================================================
headers_auto = ["Mã Tự Động", "Hạng Mục Kiểm Thử", "Framework / Công Cụ", "Tệp Kiểm Thử (Source)", "Số Assertions", "Kết Quả", "Ghi Chú"]
rows_auto = [
    ["AUTO-PY-01", "Backend Auth & Token JWT", "Pytest / FastAPI TestClient", "backend/tests/test_auth.py", "4", "PASS", "Đăng nhập, tạo JWT, refresh token, thu hồi token"],
    ["AUTO-PY-02", "Backend Hospital Workflow Core", "Pytest / FastAPI TestClient", "backend/tests/test_hospital_workflow.py", "8", "PASS", "Patient, Encounter, Vitals, Lab, Prescribe, Invoice, Inpatient"],
    ["AUTO-PY-03", "Backend Imaging & Doctor Review", "Pytest / FastAPI TestClient", "backend/tests/test_imaging.py", "5", "PASS", "DICOM upload, Series, AI trigger, Doctor Review finalization"],
    ["AUTO-PY-04", "Backend Real AI & DenseNet121", "Pytest / PyTorch Mock", "backend/tests/test_real_ai.py", "4", "PASS", "14 chỉ dấu lồng ngực, trích xuất ma trận Grad-CAM"],
    ["AUTO-PY-05", "Backend State Machine Constraints", "Pytest / SQLAlchemy Async", "backend/tests/test_state_machine.py", "3", "PASS", "Ràng buộc chuyển trạng thái hợp lệ, chống nhảy bước"],
    ["AUTO-PY-06", "Backend Admin, RBAC & Audit Logs", "Pytest / FastAPI TestClient", "backend/tests/test_admin.py", "5", "PASS", "Quản lý user, gán role, tính bất biến API của AuditLog"],
    ["AUTO-PY-07", "Backend Patient Isolation & Security", "Pytest / FastAPI TestClient", "backend/tests/test_patient_study.py", "3", "PASS", "Bảo mật cách ly dữ liệu cá nhân, chống IDOR"],
    ["AUTO-PY-08", "Backend Health, Config & Integrations", "Pytest / FastAPI TestClient", "backend/tests/test_health.py, test_config.py", "3", "PASS", "Health check Redis/Postgres, cấu hình môi trường"],
    ["AUTO-PW-01", "Browser Hospital Workflow V2 Core", "Playwright E2E", "scripts/verify-hospital-workflow-v2.mjs", "8", "PASS", "Chu trình Tiếp đón -> Khám -> CĐHA AI -> Kê đơn -> Viện phí -> Dược"],
    ["AUTO-PW-02", "Browser Hospital Workflow V2 Full", "Playwright E2E", "scripts/verify-hospital-workflow-v2-full.mjs", "10", "PASS", "Chu trình mở rộng: Lab, Nội trú nhập viện, Cấp giường, Xuất viện"],
    ["AUTO-PW-03", "Browser Functional Web & Role Guards", "Playwright E2E", "scripts/verify-functional-web.mjs", "5", "PASS", "Responsive viewports, điều hướng menu, form validation"],
    ["AUTO-PW-04", "Role UI Evidence & Multi-Viewport", "Playwright Multi-device", "verification/role-workflow/audit-role-workflows-evidence.mjs", "25", "PASS", "Chụp 25 màn hình độ phân giải 360px đến 1920px trên 9 workspace (Evidence)"],
    ["AUTO-SEC-01", "Negative RBAC API Cross-Testing", "Playwright API Requests", "verification/role-workflow/audit-role-workflows-evidence.mjs", "7", "PASS", "7 kịch bản gọi chéo API trái quyền (Bệnh nhân, Tiếp đón, Lab, Thu ngân, Dược)"]
]
add_sheet(wb, "Automated_Tests", "MEDVISION AI — DANH MỤC CÁC BỘ KIỂM THỬ TỰ ĐỘNG (AUTOMATED TEST SUITES)", headers_auto, rows_auto)

# ==========================================================
# 19. Sheet: Manual_Tests
# ==========================================================
headers_manual = ["Mã Kịch Bản", "Hạng Mục Kiểm Tra Bằng Tay", "Vai Trò", "Thiết Bị / Môi Trường", "Tiêu Chí Đánh Giá Bằng Mắt / Trải Nghiệm", "Kết Quả Đánh Giá", "Ghi Chú"]
rows_manual = [
    ["MN-01", "Kiểm tra độ trực quan và tương phản màu", "Tất cả", "Màn hình y tế / Laptop", "Màu xanh thương hiệu #123B5D trên nền #DEF0FA dịu mắt, chữ đọc rõ ràng không mỏi", "ĐẠT (PASS)", "Đạt tỷ lệ tương phản chuẩn WCAG AAA: 9.92:1 và 11.60:1"],
    ["MN-02", "Kiểm tra trực quan lớp phủ Grad-CAM Heatmap", "DOCTOR", "Màn hình chẩn đoán 2K/4K", "Bản đồ nhiệt bao phủ chính xác tổn thương phổi, màu sắc chuyển tiếp mượt mà từ xanh sang đỏ", "ĐẠT (PASS)", "Hiển thị trực quan, không che lấp chi tiết giải phẫu quan trọng"],
    ["MN-03", "Kiểm tra thao tác kéo thả và chạm trên Mobile", "PATIENT", "iPhone 14 / Samsung S24", "Menu phản hồi tức thì, kích thước nút bấm tối thiểu 44x44px dễ chạm, không giật lag", "ĐẠT (PASS)", "Tương thích tốt trên màn hình cảm ứng"],
    ["MN-04", "Kiểm tra định dạng in Phiếu Tiếp Đón & STT", "RECEPTIONIST", "Máy in nhiệt sảnh chờ", "Thông tin bệnh nhân, số thứ tự, mã vạch QR code in sắc nét, bố cục gọn gàng", "ĐẠT (PASS)", "Định dạng trang in chuẩn 80mm"],
    ["MN-05", "Kiểm tra định dạng in Đơn Thuốc Bác Sĩ", "DOCTOR", "Khổ giấy A5 chuẩn Bộ Y Tế", "Đầy đủ thông tin cơ sở khám chữa bệnh, chữ ký bác sĩ, lời dặn và mã đơn thuốc", "ĐẠT (PASS)", "Khớp mẫu đơn thuốc quy chuẩn của Bộ Y Tế"],
    ["MN-06", "Kiểm tra định dạng in Hóa Đơn Thu Viện Phí", "CASHIER", "Khổ giấy A4 / Hóa đơn điện tử", "Bảng kê chi tiết dịch vụ, đơn giá, số lượng, thành tiền, tổng cộng và chữ ký thu ngân", "ĐẠT (PASS)", "Rõ ràng, minh bạch số liệu tài chính"],
    ["MN-07", "Kiểm tra trải nghiệm chuyển tab không mất dữ liệu", "DOCTOR", "Trình duyệt Chrome / Edge", "Đang nhập dở triệu chứng chuyển sang xem ảnh X-quang rồi quay lại không bị mất form", "ĐẠT (PASS)", "Quản lý state TanStack Query giữ nguyên dữ liệu đệm"],
    ["MN-08", "Kiểm tra thông báo lỗi thân thiện khi mất mạng", "Tất cả", "Ngắt kết nối mạng tạm thời", "Giao diện hiển thị thông báo Toast cảnh báo mất kết nối, nút 'Thử lại' trực quan", "ĐẠT (PASS)", "Không hiển thị màn hình trắng hay lỗi kỹ thuật thô"]
]
add_sheet(wb, "Manual_Tests", "MEDVISION AI — DANH MỤC CÁC KỊCH BẢN KIỂM TRA BẰNG TAY (MANUAL SCENARIOS)", headers_manual, rows_manual)

# ==========================================================
# 20. Sheet: Traceability_Matrix
# ==========================================================
headers_rtm = ["Mã Yêu Cầu (FR)", "Mô Tả Yêu Cầu", "Use Case (UC)", "Module Hệ Thống", "Mã Test Case (TC)", "Tệp Kiểm Thử Tương Ứng", "Trạng Thái Kiểm Thử"]
rows_rtm = [
    ["FR-01", "Đăng ký thông tin Bệnh nhân mới", "UC-01", "Tiếp đón", "TC-REC-01", "scripts/verify-hospital-workflow-v2.mjs", "VERIFIED"],
    ["FR-02", "Phát hành STT & phân luồng", "UC-01", "Tiếp đón", "TC-REC-03", "scripts/verify-hospital-workflow-v2-full.mjs", "VERIFIED"],
    ["FR-03", "Khởi tạo Lượt khám (Encounter)", "UC-02", "Tiếp đón", "TC-REC-02", "backend/tests/test_hospital_workflow.py", "VERIFIED"],
    ["FR-04", "Ghi nhận chỉ số sinh hiệu (Vitals)", "UC-03", "Khám bệnh", "TC-DOC-02", "backend/tests/test_hospital_workflow.py", "VERIFIED"],
    ["FR-05", "Khám lâm sàng và chẩn đoán", "UC-03", "Khám bệnh", "TC-DOC-01", "scripts/verify-doctor-browser.mjs", "VERIFIED"],
    ["FR-06", "Tạo chỉ định Xét nghiệm", "UC-04", "Khám bệnh", "TC-DOC-03", "backend/tests/test_hospital_workflow.py", "VERIFIED"],
    ["FR-07", "Thực hiện xét nghiệm & nhập chỉ số", "UC-05", "Xét nghiệm", "TC-LAB-02, TC-LAB-03", "backend/tests/test_hospital_workflow.py", "VERIFIED"],
    ["FR-08", "Chỉ định Chụp X-quang", "UC-06", "Khám bệnh", "TC-DOC-04", "backend/tests/test_hospital_workflow.py", "VERIFIED"],
    ["FR-09", "Tải ảnh DICOM & Đọc Metadata", "UC-06", "CĐHA", "TC-IMG-02", "backend/tests/test_imaging.py", "VERIFIED"],
    ["FR-10", "Kích hoạt mô hình AI 14 bệnh lý", "UC-07", "AI Inference", "TC-IMG-03", "backend/tests/test_real_ai.py", "VERIFIED"],
    ["FR-11", "Tạo bản đồ nhiệt Grad-CAM", "UC-07", "AI Inference", "TC-IMG-04, TC-DOC-05", "backend/tests/test_real_ai.py", "VERIFIED"],
    ["FR-12", "Doctor Review & Duyệt Báo Cáo", "UC-08", "Khám bệnh", "TC-DOC-06", "backend/tests/test_imaging.py", "VERIFIED"],
    ["FR-13", "Kê đơn thuốc điện tử", "UC-09", "Khám bệnh", "TC-DOC-07", "scripts/verify-hospital-workflow-v2.mjs", "VERIFIED"],
    ["FR-14", "Quyết toán viện phí & Hóa đơn", "UC-10", "Thu ngân", "TC-BIL-02, TC-BIL-03", "backend/tests/test_hospital_workflow.py", "VERIFIED"],
    ["FR-15", "Kiểm tra đơn & Cấp phát thuốc an toàn", "UC-11", "Kho Dược", "TC-PHA-02, TC-PHA-03", "scripts/verify-hospital-workflow-v2.mjs", "VERIFIED"],
    ["FR-16", "Chỉ định nhập viện nội trú", "UC-12", "Khám bệnh", "TC-DOC-08", "backend/tests/test_hospital_workflow.py", "VERIFIED"],
    ["FR-17", "Tiếp nhận nội trú & Gán giường", "UC-13", "Khoa Nội trú", "TC-INP-01, TC-INP-02", "backend/tests/test_hospital_workflow.py", "VERIFIED"],
    ["FR-18", "Điều chuyển buồng giường", "UC-15", "Khoa Nội trú", "TC-INP-03", "backend/tests/test_hospital_workflow.py", "VERIFIED"],
    ["FR-19", "Quyết toán & Hoàn tất xuất viện", "UC-16", "Khoa Nội trú", "TC-INP-05", "backend/tests/test_hospital_workflow.py", "VERIFIED"],
    ["FR-20", "Tra cứu hồ sơ Cổng bệnh nhân", "UC-17", "Cổng Bệnh nhân", "TC-PAT-01, TC-PAT-03", "scripts/verify-patient-browser.mjs", "VERIFIED"],
    ["FR-21", "Quản lý Người dùng & RBAC", "UC-18", "Quản trị", "TC-ADM-02, TC-ADM-03", "scripts/verify-admin-browser.mjs", "VERIFIED"],
    ["FR-22", "Ghi nhật ký kiểm toán bất biến (API)", "UC-19", "Bảo mật", "TC-ADM-06, TC-ADM-08", "scripts/verify-admin-browser.mjs", "VERIFIED"],
    ["FR-23", "Cô lập dữ liệu bệnh nhân (IDOR)", "UC-17", "Bảo mật", "TC-PAT-05", "backend/tests/test_patient_study.py", "VERIFIED"],
    ["FR-24", "Cấu hình khoa phòng & nội dung", "UC-20", "Quản trị", "TC-ADM-04, TC-ADM-07", "scripts/verify-admin-browser.mjs", "VERIFIED"],
    ["FR-25", "Responsive & Tương phản WCAG AAA", "UC-01..20", "Frontend", "TC-LAB-05, TC-BIL-05", "scripts/verify-functional-web.mjs", "VERIFIED"]
]
add_sheet(wb, "Traceability_Matrix", "MEDVISION AI — MA TRẬN TRUY VẾT YÊU CẦU (REQUIREMENT TRACEABILITY MATRIX)", headers_rtm, rows_rtm)

# ==========================================================
# 21. Sheet: Untested_Features
# ==========================================================
headers_untested = ["Mã Hạng Mục", "Tính Năng / Phạm Vi Mở Rộng", "Lý Do Chưa Kiểm Thử Tự Động", "Mức Độ Cần Thiết Trong Đồ Án", "Kế Hoạch Kiểm Thử Bổ Sung (Roadmap)"]
rows_untested = [
    ["ROAD-01", "Tải trọng cao (> 1000 người dùng đồng thời)", "Môi trường thử nghiệm local giới hạn tài nguyên CPU/RAM", "Thấp (Phục vụ quy mô bệnh viện lớn)", "Kế hoạch sử dụng k6 hoặc Locust chạy kịch bản mô phỏng 1000 VUs trên cụm Kubernetes"],
    ["ROAD-02", "Giao thức DICOM C-STORE / C-MOVE với máy chụp phần cứng", "Cần kết nối máy chụp X-quang phần cứng hoặc máy chủ PACS bệnh viện thật", "Trung bình (Đã có mô phỏng nạp file DICOM .dcm)", "Sử dụng công cụ Orthanc PACS / DCMTK để dựng máy chủ PACS ảo kết nối qua cổng 104"],
    ["ROAD-03", "Cổng thanh toán trực tuyến (VNPay / MoMo / ZaloPay)", "Cần tài khoản Merchant thật và Webhook Callback công khai trên Internet", "Thấp (Đã hỗ trợ Tiền mặt và Chuyển khoản QR)", "Đăng ký môi trường Sandbox VNPay để tích hợp IPN webhook tự động gạch nợ"],
    ["ROAD-04", "Dịch vụ gửi tin nhắn SMS / Email thông báo lịch khám", "Cần dịch vụ trả phí Twilio / SendGrid và thông tin liên lạc xác thực", "Thấp", "Đã tích hợp sẵn kiến trúc Celery task, chỉ cần bổ sung API key nhà mạng khi triển khai thực tế"],
    ["ROAD-05", "Quét tự động tiếp cận toàn diện (Automated Axe-core scan)", "Hiện tại mới đo lường toán học độ tương phản màu chuẩn WCAG AAA (9.92:1 và 11.60:1)", "Trung bình", "Tích hợp thư viện axe-playwright vào bộ CI/CD để quét tự động 100% cây DOM tất cả các trang"],
    ["ROAD-06", "Xuất dữ liệu chuẩn HL7 FHIR R4", "Chuẩn giao tiếp liên bệnh viện mở rộng", "Thấp (Nghiên cứu nâng cao)", "Xây dựng endpoint /fhir/r4/Patient và /fhir/r4/DiagnosticReport phục vụ liên thông dữ liệu quốc gia"]
]
add_sheet(wb, "Untested_Features", "MEDVISION AI — DANH MỤC CÁC TÍNH NĂNG MỞ RỘNG & PHẠM VI BỔ SUNG (FUTURE ROADMAP)", headers_untested, rows_untested)

wb.save(OUTPUT_PATH)
print("Regenerated MedVision_Test_Cases.xlsx successfully.")
