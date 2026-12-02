import i18n from '../i18n'

const VI_ERROR_MESSAGES: Record<string, string> = {
  // Authentication & Session
  INVALID_CREDENTIALS: 'Thông tin đăng nhập hoặc mật khẩu không chính xác. Vui lòng kiểm tra lại.',
  FORBIDDEN: 'Bạn không có quyền thực hiện thao tác này.',
  UNAUTHORIZED: 'Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.',
  NOT_FOUND: 'Không tìm thấy dữ liệu yêu cầu.',

  // Patient & Reception
  DUPLICATE_CITIZEN_ID: 'Số CCCD/CMND này đã tồn tại trong hệ thống bệnh nhân.',
  DUPLICATE_INSURANCE_NUMBER: 'Số thẻ BHYT này đã được đăng ký cho bệnh nhân khác.',
  INVALID_PORTAL_EMAIL: 'Email cổng bệnh nhân không hợp lệ hoặc đã được sử dụng.',
  PATIENT_ROLE_MISSING: 'Hệ thống chưa khởi tạo vai trò Bệnh nhân. Vui lòng liên hệ Quản trị viên.',
  INACTIVE_PATIENT: 'Hồ sơ bệnh nhân này hiện đang bị tạm khóa.',
  ACTIVE_ENCOUNTER_EXISTS:
    'Bệnh nhân hiện vẫn còn một ca khám chưa hoàn tất. Vui lòng kiểm tra danh sách ca khám bên dưới trước khi tạo ca mới.',
  INVALID_INSURANCE: 'Thẻ BHYT được chọn không thuộc về bệnh nhân này.',
  INVALID_DESTINATION: 'Phòng được chọn hiện không hoạt động hoặc không thuộc khoa đã chọn.',
  INVALID_DESTINATION_ROOM_TYPE: 'Tiếp nhận ngoại trú ban đầu phải điều hướng vào Phòng khám (CONSULTATION).',
  INVALID_DATE_RANGE: 'Ngày kết thúc không được nhỏ hơn ngày bắt đầu.',
  RECOVERY_REQUEST_EXPIRED: 'Yêu cầu cấp lại mật khẩu này đã hết hiệu lực hoặc đã được xử lý.',
  IDENTITY_VERIFICATION_FAILED: 'Số CCCD hoặc ngày sinh xác minh không khớp với hồ sơ bệnh nhân.',
  USERNAME_GENERATION_FAILED: 'Không thể tạo tên đăng nhập tự động cho bệnh nhân. Vui lòng thử lại.',

  // Queue & Room Access
  SERVICE_ROLE_REQUIRED: 'Vai trò tài khoản hiện tại của bạn không có quyền vận hành hàng đợi phòng này.',
  ROOM_NOT_ASSIGNED: 'Bạn chưa được phân công phụ trách phòng này. Vui lòng chọn đúng phòng được phân công.',
  QUEUE_EMPTY: 'Hiện không còn bệnh nhân nào đang chờ trong hàng đợi của phòng này.',
  INVALID_QUEUE_TRANSITION: 'Trạng thái số thứ tự hiện tại không cho phép thực hiện thao tác này.',
  INVALID_ENCOUNTER_TRANSITION: 'Trạng thái ca khám hiện tại không cho phép chuyển sang bước này.',

  // Clinical Consultation & Diagnostics
  CONSULTATION_NOT_ACTIVE: 'Vui lòng bắt đầu phiên khám (hoặc gọi bệnh nhân vào phòng) trước khi thực hiện thao tác này.',
  DIAGNOSTIC_SERVICE_SCOPE_DENIED: 'Vai trò của bạn không có quyền xử lý nhóm dịch vụ cận lâm sàng này.',
  SERVICE_INACTIVE: 'Dịch vụ cận lâm sàng này hiện đang tạm ngưng hoạt động.',
  INVALID_DIAGNOSTIC_SERVICE: 'Dịch vụ được chọn không thuộc danh mục cận lâm sàng hợp lệ.',
  ORDER_DESTINATION_REQUIRED: 'Dịch vụ cận lâm sàng chưa được cấu hình phòng thực hiện mặc định.',
  RESULT_NOT_VERIFIED: 'Tài liệu đính kèm chỉ khả dụng sau khi kỹ thuật viên đã duyệt kết quả.',
  ROOM_DEPARTMENT_MISMATCH: 'Phòng được chọn không thuộc khoa đã chọn.',

  // Billing
  INVALID_PAYMENT: 'Số tiền thanh toán phải khớp với tổng số tiền cần thu của hóa đơn đang chờ.',
  PAYMENT_NOT_STARTED: 'Vui lòng bấm "Bắt đầu tiếp nhận thanh toán" cho bệnh nhân trước khi xác nhận thu tiền.',

  // Pharmacy
  PRESCRIPTION_ITEM_MISMATCH: 'Thuốc được chọn không thuộc phiếu cấp phát này.',
  PHARMACY_NOT_ACTIVE: 'Vui lòng bấm "Bắt đầu soạn thuốc" trước khi xác nhận từng loại thuốc.',
  INVALID_PHARMACY_TRANSITION: 'Trạng thái phiếu dược hiện tại không cho phép chuyển bước này.',
  MEDICATIONS_NOT_CONFIRMED: 'Vui lòng xác nhận đủ tất cả các thuốc trong đơn trước khi hoàn tất cấp phát.',

  // Inpatient Admission
  INVALID_ADMISSION_STATE: 'Không thể yêu cầu nhập viện từ trạng thái ca khám hiện tại.',
  ADMISSION_ALREADY_ASSIGNED: 'Hồ sơ nhập viện này đã được xếp giường hoặc không ở trạng thái chờ xếp giường.',
  ADMISSION_NOT_ACTIVE: 'Hồ sơ nội trú hiện không ở trạng thái đang điều trị.',
  BED_UNAVAILABLE: 'Giường bệnh bạn chọn hiện không còn trống. Vui lòng tải lại và chọn giường khác.',
  BED_DEPARTMENT_MISMATCH: 'Giường bệnh được chọn không thuộc khoa nhập viện của bệnh nhân.',
}

export function localizeApiErrorMessage(code: string, fallbackMessage: string): string {
  const lang = i18n?.language || 'vi'
  if (lang.startsWith('vi') && code && VI_ERROR_MESSAGES[code]) {
    return VI_ERROR_MESSAGES[code]
  }
  return fallbackMessage || (lang.startsWith('vi') ? 'Yêu cầu thất bại. Vui lòng thử lại.' : 'Request failed')
}
