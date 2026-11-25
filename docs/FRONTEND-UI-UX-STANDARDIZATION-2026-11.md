# Báo cáo Chuẩn hóa Giao diện & Trải nghiệm Người dùng Frontend (UI/UX, A11y, SEO & Performance)

- **Ngày thực hiện:** 24/11/2026
- **Nhánh làm việc:** `Hoi_dev_AI`
- **Phạm vi tác động:** Chỉ giới hạn trong tầng **Frontend (`frontend/`)**, bộ kỹ năng **`skills/`** và quy tắc **`AGENTS.md`**.
- **Cam kết kiến trúc:** Giữ nguyên 100% Backend (`backend/`), Database/Migrations, Docker (`compose.yml`), hợp đồng API REST, luồng định tuyến nghiệp vụ và phiên bản các thư viện đã khóa tại `docs/02-TECH-STACK.md` (`React 19.3.0`, `@mui/material 9.4.0`, `Vite 8.x`).

---

## 1. Mục tiêu & Quy trình Chuẩn hóa theo Bộ Agent Skills (`./skills/`)

Toàn bộ giao diện cổng thông tin bệnh viện công khai và các bàn làm việc lâm sàng nội bộ của **MedVision** được kiểm toán và nâng cấp đồng bộ dựa trên 9 bộ kỹ năng chuyên sâu tại `./skills/` (đồng bộ cùng `AGENTS.md`):

| Nhóm tiêu chuẩn | Bộ Skill tham chiếu | Trọng tâm áp dụng trên MedVision |
| :--- | :--- | :--- |
| **Design System & Thẩm mỹ Y tế** | `ui-ux-pro-max`, `impeccable` | Bảng màu y tế điềm tĩnh đạt chuẩn tương phản WCAG AA, font tiếng Việt rõ dấu, xóa màu neon/gradient lòe loẹt, xóa viền lệch một cạnh và chữ kicker thừa. |
| **Form Nghiệp vụ & Kiến trúc React** | `shadcn` (`forms`, `composition`), `vercel-react-best-practices` | Chuẩn hóa ô nhập SĐT (`type="tel"`, `inputMode="tel"`), CCCD (`inputMode="numeric"`), không chặn dán (`onPaste`), nhãn `label` tường minh, tách chunk `ViewerPage`. |
| **Quy chuẩn Giao diện Web** | `web-design-guidelines` | Chuyển đổi 100% emoji thô sang SVG vector đồng bộ, thay `transition: all` bằng thuộc tính tường minh, chống tràn chữ tiếng Việt dài và tràn ngang mobile. |
| **Khả năng Tiếp cận (WCAG 2.2 AA)** | `accessibility` | Vùng chạm/bấm tối thiểu `44x44px` hỗ trợ bệnh nhân lớn tuổi, liên kết `Skip to main content`, vòng `:focus-visible`, đúng thứ tự thẻ `<h1>`–`<h6>`, tôn trọng `prefers-reduced-motion`. |
| **SEO Y tế & Quyền riêng tư** | `seo` | Tích hợp Schema.org JSON-LD (`Hospital`, `MedicalClinic`, `Physician`, `NewsArticle`), `canonical`, `robots.txt` và gắn `noindex, nofollow` cho toàn bộ phân hệ nội bộ/bệnh án. |
| **Hiệu năng & Nghiệm thu Trình duyệt** | `performance`, `agent-browser` | Tải font `display=swap`, lazy-load ảnh dưới màn hình đầu, thay spinner rời rạc bằng Skeleton giữ ổn định khung nhìn (`CLS < 0.1`), kiểm thử thực tế trên Chrome Desktop & Mobile `375px`. |

---

## 2. Chi tiết các Hạng mục Nâng cấp Kỹ thuật

### 2.1. Hệ thống Design Tokens, Typography Tiếng Việt & Vùng bấm `44x44px`
- **Tệp thực hiện:** `frontend/index.html`, `frontend/src/i18n/index.ts`, `frontend/src/app/theme/theme.ts`, `frontend/src/components/common/LanguageSwitcher.tsx`
- ** Chuẩn hóa màu sắc WCAG 2.2 Level AA (`>= 4.5:1`):**
  - Xanh y tế chủ đạo (`primary.main`): `#1B6EC2` (đạt tỷ lệ tương phản `5.25:1` với chữ trắng `#FFFFFF`).
  - Navy tiêu đề lâm sàng (`primary.dark`): `#0F3454`; chữ chính `#0F2537`; chữ phụ `#415A72`.
  - Xanh ngọc/lục bảo trạng thái hoàn tất (`success.main`): `#059669` (thay thế mã màu nhạt `#56CFAE` thiếu tương phản trước đây); nền trang dịu mắt `#F2F7FB`.
- **Hệ thống Typography hỗ trợ tiếng Việt:**
  - Tải trước (`preconnect`) và cấu hình `Be Vietnam Pro` kết hợp `Plus Jakarta Sans` (`display=swap`).
  - Cỡ chữ cơ sở `16px` (`1rem`), `line-height >= 1.5`, tiêu đề áp dụng `text-wrap: balance`, số liệu/thời gian/mã định danh áp dụng `font-variant-numeric: tabular-nums`.
  - Tự động đồng bộ thuộc tính `<html lang="vi">` / `<html lang="en">` theo ngôn ngữ người dùng chọn tại `frontend/src/i18n/index.ts`.
- **Chuẩn công thái học `>= 44x44px`:**
  - Nâng chiều cao tối thiểu lên `44px` cho toàn bộ `MuiButton` (bao gồm cả `size="small"`), `MuiIconButton` (`44x44px`), `MuiOutlinedInput` (`>= 44px`, font `1rem` ngăn tự động zoom trên iOS Safari), `MuiTab` (`48px`), `MuiMenuItem` (`44px`), `MuiCheckbox`/`MuiRadio` và nút chuyển đổi ngôn ngữ `LanguageSwitcher`.

### 2.2. Hệ thống Icon SVG Y tế & Chuyển động Tôn trọng Người dùng
- **Tệp thực hiện:** `frontend/src/components/common/MedicalIcons.tsx`, `frontend/src/components/common/LivingMotion.tsx`, `frontend/src/components/common/MedicalCharacters.tsx`
- Bổ sung `BaseIcon` tự động gắn `aria-hidden="true"` và `focusable="false"` khi dùng làm icon trang trí; thêm các icon vector mới: `IconChevronLeft`, `IconChevronRight`, `IconPause`, `IconPlay`, `IconMail`, `IconBell`, `IconBellOff`.
- Xóa bỏ 100% ký tự emoji dùng làm icon giao diện (`💡`, `👨‍⚕️`, `📍`, `📞`, `⏰`, `✉️`, `🔔`, `🔕`) trên cổng công khai và cổng bệnh nhân.
- Áp dụng `useReducedMotion()` và CSS `@media (prefers-reduced-motion: reduce)` để dừng hiệu ứng chuyển động liên tục đối với người dùng nhạy cảm tiền đình; loại bỏ hoàn toàn `transition: all` trên toàn dự án.

### 2.3. Cổng Thông tin Công khai, SEO Schema.org & Bảo vệ Phân hệ Nội bộ
- **Tệp thực hiện:** `frontend/public/robots.txt`, `frontend/src/components/common/SeoHead.tsx`, `frontend/src/features/public/PublicHomePage.tsx`, `frontend/src/features/public/PublicPostPage.tsx`, `frontend/src/features/public/PublicContentAdminPage.tsx`
- **Quản lý thẻ Head & Dữ liệu có cấu trúc (`SeoHead.tsx`):**
  - Quản lý động `<title>`, `<meta name="description">`, OpenGraph, `<link rel="canonical">`, `<meta name="robots">` và `<script id="medvision-jsonld" type="application/ld+json">` mà không cần cài thêm thư viện ngoài.
  - Trang chủ (`/`): xuất bản đồ thị **Schema.org `@graph`** gồm `Hospital`, 5 chuyên khoa `MedicalClinic` và 5 bác sĩ trưởng khoa `Physician`.
  - Trang bài viết (`/news/:slug`): xuất bản **Schema.org `NewsArticle`** kèm thông tin nhà xuất bản `Hospital`, đồng thời bổ sung dữ liệu bài viết mẫu dự phòng để các thẻ tin tức trên trang chủ luôn mở được nội dung hoàn chỉnh ngay cả khi CSDL chưa seed bài viết CMS.
  - Tạo `frontend/public/robots.txt` cho phép lập chỉ mục `/` và `/news/`, đồng thời chặn toàn bộ đường dẫn nội bộ (`/admin/`, `/doctor/`, `/staff/`, `/reception/`, `/lab/`, `/imaging/`, `/cashier/`, `/pharmacy/`, `/inpatient/`, `/patient/`, `/change-password`, `/dev/`, `/api/`).
- **Cải tiến UX/A11y trên `PublicHomePage.tsx`:**
  - Bổ sung liên kết bỏ qua điều hướng (`Skip to main content`), vùng `<main id="main-content">`, bộ nút điều khiển Carousel Trước / Tạm dừng / Tiếp kích thước `44x44px` (tự động tạm dừng khi nhận tiêu điểm bàn phím `onFocusCapture`).
  - Hỗ trợ điều hướng bàn phím (`role="button"`, `tabIndex={0}`, `aria-pressed`, phím `Enter`/`Space`) cho 4 thẻ quy trình khám bệnh.
  - Tối ưu thanh điều hướng di động (`375px`) và 3 thẻ chỉ số Hero (`14 Chỉ dấu lồng ngực`, `4 bước Luồng khám khép kín`, `Grad-CAM`) cân đối, không đè chữ hay tràn ngang.

### 2.4. Trang Đăng nhập, Đổi mật khẩu & Khôi phục Tài khoản Bệnh nhân
- **Tệp thực hiện:** `frontend/src/features/auth/LoginPage.tsx`, `frontend/src/features/auth/ChangePasswordPage.tsx`
- Gắn `SeoHead` chế độ `noindex` (`noindex, nofollow`), liên kết `Skip to main content` và tiêu đề ngữ nghĩa `<h1>`.
- Bảo toàn tuyệt đối bộ chọn kiểm thử tự động (`type="email"`, `autoComplete="username"` trên trường định danh và `type="password"` trên mật khẩu).
- Chuẩn hóa hộp thoại khôi phục mật khẩu bệnh nhân bằng CCCD: bật `inputMode="numeric"`, `spellCheck={false}`, `autoComplete="off"` và cho phép dán (`onPaste`) mã CCCD/mã bệnh nhân thuận tiện.
- Bổ sung `autoComplete="current-password"` và `autoComplete="new-password"` tại `ChangePasswordPage.tsx`.

### 2.5. Bàn làm việc Lâm sàng, Tiếp đón, Bệnh nhân & Hàng đợi
- **Tệp thực hiện:** `frontend/src/components/layout/Workspace.tsx`, `frontend/src/features/hospital/ReceptionWizard.tsx`, `frontend/src/features/hospital/ReceptionPatientLookupPage.tsx`, `frontend/src/features/hospital/HospitalPages.tsx`, `frontend/src/features/hospital/QueueDisplayPage.tsx`, `frontend/src/features/hospital/DoctorEncounterPage.tsx`, `frontend/src/features/hospital/HospitalAdminPage.tsx`, `frontend/src/features/hospital/LabAttachmentUploader.tsx`, `frontend/src/features/patients/PatientsPage.tsx`, `frontend/src/features/patients/PatientDetailPage.tsx`, `frontend/src/features/patients/PatientSummary.tsx`
- **Khung làm việc `Workspace.tsx`:** Thêm `SeoHead (noindex)`, `Skip to main content`, Skeleton tải phiên đăng nhập, thay viền trái đơn lẻ của menu bằng thẻ pill bo tròn tinh tế và gắn `aria-label` đầy đủ cho nút đóng ngăn kéo mobile.
- **Luồng Tiếp đón (`ReceptionWizard.tsx` & `ReceptionPatientLookupPage.tsx`):**
  - Chuẩn hóa lưới nhập hồ sơ bệnh nhân 3 cột co giãn mượt từ mobile đến desktop.
  - Cấu hình `type="tel"`, `inputMode="tel"`, `autoComplete="tel"` cho SĐT bệnh nhân và SĐT liên hệ khẩn cấp; `inputMode="numeric"`, `spellCheck={false}` cho CCCD và mã BHYT.
  - Hiển thị nổi bật hộp thông báo thông tin đăng nhập tạm thời ngay trên màn hình chính sau khi đóng hộp thoại tạo bệnh nhân để nhân viên tiếp đón không bị bỏ sót.
  - Bọc `TableContainer` chống vỡ bố cục bảng tra cứu và bỏ `autoFocus` gây bật bàn phím ảo đột ngột trên thiết bị di động.
- **Khám bệnh, Cận lâm sàng, Thu ngân, Dược & Nội trú (`HospitalPages.tsx`, `DoctorEncounterPage.tsx`, `QueueDisplayPage.tsx`):**
  - Chuẩn hóa thẻ `<h1>` cho toàn bộ 7 phân hệ nghiệp vụ bệnh viện, màn hình gọi số sảnh chờ (`QueueDisplayPage`) và hồ sơ lượt khám bác sĩ (`DoctorEncounterPage` với khung tải Skeleton lâm sàng).

### 2.6. Trình xem ảnh PACS DICOM, Nghiên cứu AI/Hermes, Báo cáo & Quản trị Hệ thống
- **Tệp thực hiện:** `frontend/src/components/common/QueryState.tsx`, `frontend/src/components/common/StatusChip.tsx`, `frontend/src/components/common/DataTable.tsx`, `frontend/src/components/common/ConfirmDialog.tsx`, `frontend/src/pages/StatusPage.tsx`, `frontend/src/features/dashboard/DashboardPage.tsx`, `frontend/src/features/imaging/*`, `frontend/src/features/studies/*`, `frontend/src/features/reports/*`, `frontend/src/features/admin/*`
- **Bộ Component dùng chung:**
  - `PageTitle` xuất thẻ ngữ nghĩa `<Typography variant="h4" component="h1">`, giúp toàn bộ các trang danh sách/chi tiết nghiên cứu, bệnh nhân, báo cáo và quản trị tự động đạt chuẩn phân cấp tiêu đề.
  - `QueryState` hiển thị 3 dải `Skeleton` kèm `role="status"` và `aria-busy="true"` khi đang tải; `Alert` lỗi gắn `role="alert"`.
  - `StatusChip` phân biệt rõ màu sắc ngữ nghĩa cho các trạng thái đang xử lý (`info`), sẵn sàng/chờ duyệt (`primary`), hoàn tất/đã ký (`success`), cần bổ sung dữ liệu/khẩn (`warning`) và lỗi/từ chối (`error`).
- **Trình xem PACS DICOM (`ViewerPage.tsx`, `ViewerOverlays.tsx`, `HeatmapOverlay.tsx`, `DicomPanel.tsx`):**
  - Đóng khung thanh công cụ điều khiển ảnh PACS gọn gàng, hỗ trợ tự xuống dòng (`flexWrap: 'wrap'`) trên màn hình hẹp mà vẫn giữ nguyên nhãn nút phục vụ kiểm thử E2E (`Zoom +`, `Right`, `Reset`, `Invert`, v.v.).
  - Nâng cấp thanh nổi HUD ghi chú bác sĩ và bộ chọn bản đồ nhiệt Grad-CAM với nền kính mờ (`backdropFilter: blur(10px)`), viền tinh tế và giới hạn chiều rộng an toàn trên di động.
- **Hồ sơ Ca chụp, AI/Hermes & Báo cáo (`ClinicalPanel.tsx`, `AnalysisPanel.tsx`, `ReviewPanel.tsx`, `ReportsPanel.tsx`, `ReportDetailPage.tsx`):**
  - Chuyển hàng 4 ô nhập kết quả xét nghiệm trong `ClinicalPanel.tsx` sang CSS Grid đáp ứng (`1 -> 2 -> 4 cột`), triệt tiêu lỗi tràn ngang trên tablet/mobile.
  - Giới hạn độ rộng dòng văn bản báo cáo y khoa ở mức tối ưu đọc hiểu (`72ch`, `line-height: 1.75–1.8`), giữ tách biệt minh bạch giữa kết quả gợi ý AI và quyết định duyệt/ký số của Bác sĩ.

---

## 3. Kết quả Kiểm thử & Nghiệm thu (Verification Summary)

1. **Kiểm tra kiểu tĩnh TypeScript (`npm run typecheck`):**
   - Lệnh: `docker compose exec -T frontend npm run typecheck` (`tsc --noEmit`)
   - Kết quả: **PASS (0 lỗi)**.
2. **Đóng gói Production (`npm run build`):**
   - Lệnh: `docker compose exec -T frontend npm run build` (`tsc -b && vite build`)
   - Kết quả: **PASS** (2527 modules, tách riêng chunk `ViewerPage`, hoàn tất trong `2.44s`).
3. **Rà soát quy tắc tĩnh trên toàn bộ `frontend/src/`:**
   - Khai báo `transition: all`: **0 trường hợp**.
   - Lệnh chặn dán `onPaste`: **0 trường hợp**.
   - Ký tự emoji thô làm icon giao diện: **0 trường hợp**.
4. **Nghiệm thu thực tế trên trình duyệt Chrome (`http://localhost:5173`):**
   - Khung nhìn **Desktop (`1440x900`)** và **Mobile (`375x812`)** trên các luồng `/`, `/news/:slug`, `/login`, `/doctor/queue`, `/doctor/worklist`, `/reception/dashboard`:
     - Tràn khung ngang (`scrollWidth - innerWidth`): **`<= 0px`** trên mọi màn hình.
     - Vùng chạm các nút hiển thị: **100% đạt chiều cao `>= 44px`**.
     - Cấu trúc tiêu đề: **`h1Count = 1`** trên mọi trang kiểm tra.
     - SEO & Bảo mật lập chỉ mục: Trang công khai xuất đầy đủ `@graph` (`Hospital`, `MedicalClinic`, `Physician`) và `NewsArticle` kèm `robots="index, follow"`; các trang đăng nhập và bàn làm việc nội bộ gắn đúng `robots="noindex, nofollow"`.

---

## 4. Danh mục Tệp Thay đổi

- **Tài liệu & Kỹ năng:** `AGENTS.md`, `skills/*`, `docs/README.md`, `docs/FRONTEND-UI-UX-STANDARDIZATION-2026-11.md`
- **Cấu hình gốc & Đa ngôn ngữ:** `frontend/index.html`, `frontend/public/robots.txt`, `frontend/src/i18n/index.ts`, `frontend/src/app/theme/theme.ts`
- **Components dùng chung & Layout:** `frontend/src/components/common/SeoHead.tsx`, `MedicalIcons.tsx`, `LivingMotion.tsx`, `MedicalCharacters.tsx`, `LanguageSwitcher.tsx`, `QueryState.tsx`, `StatusChip.tsx`, `DataTable.tsx`, `ConfirmDialog.tsx`, `frontend/src/components/layout/Workspace.tsx`, `frontend/src/pages/StatusPage.tsx`, `frontend/src/features/dashboard/DashboardPage.tsx`
- **Cổng Công khai & Xác thực:** `frontend/src/features/public/PublicHomePage.tsx`, `PublicPostPage.tsx`, `PublicContentAdminPage.tsx`, `frontend/src/features/auth/LoginPage.tsx`, `ChangePasswordPage.tsx`
- **Nghiệp vụ Bệnh viện & Bệnh nhân:** `frontend/src/features/hospital/ReceptionWizard.tsx`, `ReceptionPatientLookupPage.tsx`, `HospitalPages.tsx`, `QueueDisplayPage.tsx`, `DoctorEncounterPage.tsx`, `HospitalAdminPage.tsx`, `LabAttachmentUploader.tsx`, `frontend/src/features/patients/PatientsPage.tsx`, `PatientDetailPage.tsx`, `PatientSummary.tsx`
- **Chẩn đoán Hình ảnh, Ca chụp, Báo cáo & Quản trị:** `frontend/src/features/imaging/ViewerPage.tsx`, `ViewerOverlays.tsx`, `HeatmapOverlay.tsx`, `DicomPanel.tsx`, `frontend/src/features/studies/ClinicalPanel.tsx`, `StudyDetailPage.tsx`, `StudySetupPage.tsx`, `NewStudyPage.tsx`, `AnalysisPanel.tsx`, `ReviewPanel.tsx`, `ReportsPanel.tsx`, `DocumentsPanel.tsx`, `frontend/src/features/reports/ReportDetailPage.tsx`, `frontend/src/features/admin/AdminDashboard.tsx`, `UsersPage.tsx`, `UserEditor.tsx`, `AccessPages.tsx`, `AIJobsPage.tsx`, `AuditPage.tsx`
