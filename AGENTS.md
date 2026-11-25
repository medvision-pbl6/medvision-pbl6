# MedVision Agent Rules

1. Read README.md.
2. Read docs/README.md.
3. Read docs/02-TECH-STACK.md.
4. Read docs/03-ARCHITECTURE.md.
5. Không đổi locked versions.
6. Không đổi architecture khi chưa được yêu cầu.
7. Không thêm framework trùng chức năng.
8. Không overwrite migration cũ.
9. Không commit secret.
10. Không implement AI/Hermes internals trong Web repo.
11. AI Result và Doctor Review là concepts riêng.
12. Nếu thay architecture: phải thêm/update ADR.
13. Nếu thêm dependency: phải document lý do.
14. Nếu thay environment variable: phải update .env.example và docs.
15. Nếu thay API convention: phải update docs.
16. Nếu thêm module: phải giữ feature/module boundaries.
17. Trước khi hoàn thành task: chạy tests/typecheck/build liên quan.
18. Không xóa functionality cũ chỉ để làm task mới chạy.

---

## Hệ thống Agent Skills 2 Phân khu Bắt buộc (`./skill/skillfe` & `./skill/skilltester`)

Khi thiết kế, lập trình, tối ưu, kiểm thử hoặc nghiệm thu bất kỳ tính năng nào của hệ thống Web Bệnh viện **MedVision**, Agent **bắt buộc** tra cứu tài liệu kỹ thuật tại `./skill/` và tuân thủ quy trình phối hợp 2 phân khu dưới đây:

### 1. Bản đồ Thư mục Skill (`./skill/`)
- **Phân khu Giao diện & Trải nghiệm Y tế (`./skill/skillfe/`):**
  - `./skill/skillfe/ui-ux-pro-max/SKILL.md` (kèm `scripts/search.py`, `data/`, `references/`)
  - `./skill/skillfe/impeccable/SKILL.md` (kèm `reference/craft-floor.md`, `reference/new-work.md`, `reference/operate.md`, `scripts/`)
  - `./skill/skillfe/shadcn/SKILL.md` (kèm `rules/forms.md`, `rules/composition.md`, `rules/styling.md`; đi kèm `./skill/skillfe/migrate-radix-to-base/SKILL.md`)
  - `./skill/skillfe/vercel-react-best-practices/SKILL.md` (70+ quy tắc tối ưu React tại `rules/`)
  - `./skill/skillfe/web-design-guidelines/SKILL.md` (kèm `references/command.md`)
  - `./skill/skillfe/accessibility/SKILL.md` (chuẩn WCAG 2.2 tại `references/`)
  - `./skill/skillfe/seo/SKILL.md` (chiến lược SEO & Schema.org tại `references/`)
  - `./skill/skillfe/performance/SKILL.md` (Core Web Vitals tại `references/MEASUREMENT.md`)
  - `./skill/skillfe/agent-browser/SKILL.md` (tự động hóa trình duyệt kiểm thử UI)
- **Phân khu Kiểm thử Full-Stack, Luồng dữ liệu & Bảo mật (`./skill/skilltester/`):**
  - `./skill/skilltester/vitest/SKILL.md`
  - `./skill/skilltester/test-driven-development/SKILL.md`
  - `./skill/skilltester/async-component-test/SKILL.md`
  - `./skill/skilltester/api-and-interface-design/SKILL.md`
  - `./skill/skilltester/api-integration-test/SKILL.md`
  - `./skill/skilltester/db-integration-test/SKILL.md`
  - `./skill/skilltester/supabase-postgres-best-practices/SKILL.md`
  - `./skill/skilltester/security-and-hardening/SKILL.md`
  - `./skill/skilltester/code-review-and-quality/SKILL.md`
  - `./skill/skilltester/constraint-driven-development/SKILL.md`
  - `./skill/skilltester/playwright-cli/SKILL.md`
  - `./skill/skilltester/playwright-best-practices/SKILL.md`
  - `./skill/skilltester/webapp-testing/SKILL.md`
  - `./skill/skilltester/systematic-debugging/SKILL.md`
  - `./skill/skilltester/verification-before-completion/SKILL.md`
  - *(Kèm tài liệu tham chiếu dùng chung tại `./skill/skilltester/references/`)*
- **Đồng bộ IDE / Agent:** Thư mục ẩn `.agents/skills/<tên-skill>` duy trì hệ thống liên kết trực tiếp (Directory Junction / Symlink) trỏ về `./skill/skillfe/*` và `./skill/skilltester/*`.

---

### 2. Quy tắc Xây dựng Frontend (`./skill/skillfe/`)
- **Design & UI System (`ui-ux-pro-max` + `impeccable`):**
  - Luôn tham chiếu nhánh **Healthcare / Medical** của `./skill/skillfe/ui-ux-pro-max/SKILL.md` kết hợp `./skill/skillfe/impeccable/SKILL.md` (`reference/craft-floor.md`, chọn đúng Mode `Persuade` cho cổng thông tin công khai hoặc `Operate` cho bàn làm việc lâm sàng).
  - Giao diện y tế sạch sẽ, điềm tĩnh, đáng tin cậy; **tuyệt đối không** dùng màu neon chói gắt hoặc gradient lòe loẹt; độ tương phản chữ đạt tối thiểu `4.5:1`.
  - Hệ thống font hỗ trợ **tiếng Việt rõ dấu** (`base >= 16px`, `line-height >= 1.5`), vùng chạm/bấm đạt tối thiểu **`44x44px`** (khoảng cách giữa các nút liền kề `>= 8px`) hỗ trợ tốt bệnh nhân lớn tuổi.
- **Code Component & Form nghiệp vụ (`shadcn` + `vercel-react-best-practices`):**
  - Sử dụng đúng `type="tel"` (`inputMode="tel"`, `autoComplete="tel"`) cho ô nhập Số điện thoại; **cho phép paste (`onPaste` không bị chặn)** đối với mã BHYT, số CCCD, mã bệnh nhân hoặc mã tra cứu hồ sơ; luôn có `label` hiển thị rõ ràng và thông báo lỗi sát trường nhập kèm `aria-invalid`.
  - Tối ưu hiệu năng React: tránh request waterfall (`async-parallel`), không dùng barrel imports gây phình bundle (`bundle-barrel-imports`), tách lazy-load các phân hệ nặng (DICOM Viewer) trên nền stack đã khóa tại `docs/02-TECH-STACK.md` (`React 19.3.0` + `@mui/material 9.4.0`).
- **Audit Giao diện (`web-design-guidelines` + `accessibility` + `seo` + `performance` + `agent-browser`):**
  - Đối chiếu `./skill/skillfe/web-design-guidelines/SKILL.md`, đảm bảo chuẩn **WCAG 2.2 Level AA** (`accessibility`), chuẩn hóa thẻ meta/canonical + **Schema.org JSON-LD** (`Hospital`, `Physician`, `MedicalClinic`) trên trang công khai đồng thời chặn lập chỉ mục (`noindex`) cho phân hệ bệnh án nội bộ (`seo`), giữ `CLS < 0.1` (`performance`) và kiểm tra luồng thực tế bằng `agent-browser`.

---

### 3. Quy tắc Kiểm thử Toàn diện Dự án (`./skill/skilltester/`)
- **Unit & Async UI Flow (`vitest` + `test-driven-development` + `async-component-test`):**
  - Áp dụng chu trình TDD và kiểm thử bất đồng bộ cho toàn bộ logic validate đầu vào (SĐT, CCCD, mã BHYT), tính lịch khám/hàng đợi và đầy đủ các trạng thái giao diện `Loading` / `Empty` / `Error` / `Retry` khi Frontend gọi API.
- **Backend, API Contract & Data Flow (`api-and-interface-design` + `api-integration-test`):**
  - Kiểm thử chặt chẽ hợp đồng đầu vào/đầu ra REST API, phân quyền xác thực Auth/RBAC theo từng vai trò y tế, kiểm tra dữ liệu biên (boundary validation), tính lũy đẳng (`idempotency`) và cấu trúc mã lỗi trả về cho Frontend.
- **Database & Transaction Integrity (`db-integration-test` + `supabase-postgres-best-practices`):**
  - Kiểm thử trực tiếp trên cơ sở dữ liệu kiểm thử PostgreSQL thật (không lạm dụng mock): xác minh ràng buộc khóa ngoại, chỉ mục, chống đặt trùng lịch khám / cấp trùng số thứ tự (`race condition`), và đảm bảo giao dịch (`transaction`) `rollback` sạch sẽ khi phát sinh lỗi giữa chừng.
- **Bảo mật Y tế — PII/PHI & Đa trục Chất lượng (`security-and-hardening` + `code-review-and-quality`):**
  - Quét bảo mật bắt buộc cho mọi luồng chạm tới hồ sơ bệnh nhân, mã BHYT/CCCD, tệp ảnh DICOM và kết quả xét nghiệm: chống truy cập chéo trái phép (`IDOR`), chống lộ dữ liệu nhạy cảm trên URL/log/error body, chống `SQLi`/`XSS`/`SSRF`, và rà soát 5 trục chất lượng trước khi gộp nhánh.
- **E2E, Gỡ lỗi Hệ thống & Nghiệm thu bắt buộc (`playwright-cli` + `playwright-best-practices` + `webapp-testing` + `systematic-debugging` + `constraint-driven-development` + `verification-before-completion`):**
  - Sử dụng bộ công cụ Playwright kiểm thử đầu-cuối (E2E) xuyên suốt từ trình duyệt xuống Backend và Database.
  - Khi xuất hiện lỗi luồng dữ liệu hoặc test đỏ, **bắt buộc** dùng `systematic-debugging` truy tìm nguyên nhân gốc trước khi sửa.
  - Tuyệt đối tuân thủ `constraint-driven-development` và `verification-before-completion`: **không bao giờ hạ tiêu chuẩn chất lượng** (không tự ý thêm `@ts-ignore`, `eslint-disable`, `# noqa`, không `.skip` hay xóa assertion của test) và **không bao giờ báo cáo hoàn thành** khi chưa chạy lệnh test/typecheck/build thực tế trả về kết quả xanh.
