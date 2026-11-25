# Báo cáo Quy hoạch Hệ thống Agent Skills 2 Phân khu (`skillfe` & `skilltester`)

- **Ngày thực hiện:** 25/11/2026
- **Nhánh thực hiện:** `Hoi_dev_AI` → gộp vào `dev` (`commit b436b4e` / `merge 0f381cc`)
- **Phạm vi tác động:** `./skill/skillfe/`, `./skill/skilltester/`, `.agents/skills/*`, `.gitignore`, `AGENTS.md`
- **Cam kết kiến trúc:** Giữ nguyên 100% mã nguồn nghiệp vụ, phiên bản công cụ đã khóa tại `docs/02-TECH-STACK.md` và ranh giới kiến trúc tại `docs/03-ARCHITECTURE.md`.

---

## 1. Bối cảnh & Mục tiêu Chuẩn hóa

Trước đợt kiểm thử toàn diện hệ thống **MedVision**, dự án mới chỉ lưu trữ 9 bộ kỹ năng giao diện phẳng tại `./skills/`. Để phục vụ quy trình phát triển bệnh viện số chuẩn y khoa — vừa đảm bảo thẩm mỹ/khả năng tiếp cận giao diện (WCAG 2.2 AA), vừa đảm bảo kiểm thử tự động đa tầng (Unit, Async UI, REST Contract, PostgreSQL Concurrency, Bảo mật PII/PHI và E2E Browser) — toàn bộ hệ thống kỹ năng Agent đã được quy hoạch lại thành **2 phân khu chuyên biệt** đặt dưới `./skill/`:

1. **`./skill/skillfe/` (9 bộ kỹ năng):** Chuyên trách Thiết kế Hệ thống Giao diện Y tế, Kiến trúc React 19, Form Nghiệp vụ, Chuẩn Tiếp cận WCAG 2.2 AA, SEO Schema.org và Tối ưu Core Web Vitals.
2. **`./skill/skilltester/` (15 bộ kỹ năng + `references/`):** Chuyên trách Kiểm thử Hướng Dẫn bởi Test (TDD), Gỡ lỗi Hệ thống (`systematic-debugging`), Kiểm thử Hợp đồng API, Toàn vẹn Giao dịch PostgreSQL, Bảo mật Dữ liệu Bệnh nhân (PII/PHI) và Tự động hóa E2E Playwright.

---

## 2. Cấu trúc Thư mục & Danh mục 24 Bộ Kỹ năng Đã Đồng bộ

### 2.1. Phân khu Giao diện & Trải nghiệm Y tế (`./skill/skillfe/`)

| STT | Thư mục Kỹ năng | Thành phần Đi kèm | Vai trò trong Dự án MedVision |
| :---: | :--- | :--- | :--- |
| 1 | `ui-ux-pro-max/` | `SKILL.md`, `scripts/search.py`, `data/`, `references/` | Hệ màu & bố cục chuyên ngành Healthcare/Medical điềm tĩnh, tin cậy. |
| 2 | `impeccable/` | `SKILL.md`, `reference/craft-floor.md`, `operate.md`, `scripts/` | Chuẩn hoàn thiện giao diện cổng công khai (`Persuade`) & bàn làm việc lâm sàng (`Operate`). |
| 3 | `shadcn/` | `SKILL.md`, `rules/forms.md`, `composition.md`, `styling.md` | Quy chuẩn ô nhập SĐT (`type="tel"`), CCCD/BHYT cho phép `paste`, báo lỗi `aria-invalid`. |
| 4 | `migrate-radix-to-base/` | `SKILL.md` | Tài liệu tham chiếu thành phần giao diện nền tảng đi kèm bộ `shadcn`. |
| 5 | `vercel-react-best-practices/` | `SKILL.md`, `rules/` (70+ quy tắc) | Chống request waterfall, tránh barrel imports gây phình bundle, tách lazy-chunk `ViewerPage`. |
| 6 | `web-design-guidelines/` | `SKILL.md`, `references/command.md` | Chuẩn hóa SVG icons, chống tràn chữ tiếng Việt dài, loại bỏ `transition: all`. |
| 7 | `accessibility/` | `SKILL.md`, `references/WCAG.md`, `A11Y-PATTERNS.md` | Đảm bảo tương phản `>= 4.5:1`, vùng chạm `>= 44x44px`, `Skip to main content`, điều hướng phím. |
| 8 | `seo/` | `SKILL.md`, `references/` | Đồ thị Schema.org (`Hospital`, `MedicalClinic`, `Physician`) cho trang công khai & `noindex` nội bộ. |
| 9 | `performance/` | `SKILL.md`, `references/MEASUREMENT.md` | Giữ `CLS < 0.1` bằng khung tải `Skeleton`, tối ưu tải font tiếng Việt & hình ảnh. |
| *(Bổ trợ)* | `agent-browser/` | `SKILL.md`, `references/`, `templates/` | Kịch bản điều khiển trình duyệt kiểm tra trực quan giao diện Desktop & Mobile. |

### 2.2. Phân khu Kiểm thử Toàn diện & Bảo mật (`./skill/skilltester/`)

| STT | Thư mục Kỹ năng | Nguồn Cài đặt Chuẩn | Trọng tâm Kiểm thử trên MedVision |
| :---: | :--- | :--- | :--- |
| 1 | `test-driven-development/` | `obra/superpowers` | Quy trình bắt buộc `Red → Green → Refactor` cho mọi bản vá logic & bảo mật. |
| 2 | `systematic-debugging/` | `obra/superpowers` | Truy tìm nguyên nhân gốc bằng log/code thực tế trước khi sửa lỗi. |
| 3 | `verification-before-completion/` | `obra/superpowers` | Cấm báo cáo hoàn thành khi chưa chạy thực tế lệnh test/lint/typecheck/build xanh. |
| 4 | `constraint-driven-development/` | `addyosmani/agent-skills` | Cấm hạ chuẩn chất lượng (`@ts-ignore`, `eslint-disable`, `# noqa`, `.skip`). |
| 5 | `code-review-and-quality/` | `addyosmani/agent-skills` | Rà soát 5 trục chất lượng trước khi gộp nhánh (`Correctness`, `Security`, `Perf`, `UX`, `Maint`). |
| 6 | `security-and-hardening/` | `addyosmani/agent-skills` | Quét lỗ hổng PII/PHI: chống IDOR, lộ CCCD/BHYT trên URL/log, RBAC, Rate-Limit & Headers. |
| 7 | `api-and-interface-design/` | `addyosmani/agent-skills` | Chuẩn hóa hợp đồng REST `/api/v1/*`, mã trạng thái HTTP, `idempotency_key` & cấu trúc lỗi. |
| 8 | `api-integration-test/` | `blunotech-dev/agents` | Kiểm thử tích hợp API đa vai trò, dữ liệu biên (SĐT, CCCD, BHYT, ngày sinh, tiền tệ). |
| 9 | `db-integration-test/` | `blunotech-dev/agents` | Kiểm thử trên PostgreSQL 18.6 thật: ràng buộc khóa ngoại, Partial Unique Index, Rollback. |
| 10 | `async-component-test/` | `blunotech-dev/agents` | Kiểm thử các trạng thái `Loading` / `Empty` / `Error` / `Retry` & chặn bấm đúp (`isPending`). |
| 11 | `supabase-postgres-best-practices/` | `supabase/agent-skills` | Tối ưu 18 chỉ mục khóa ngoại (FK Indexes), chống truy vấn `N+1`, khóa dòng `FOR UPDATE` chống Deadlock. |
| 12 | `vitest/` | `antfu/skills` | Cấu hình bộ kiểm thử đơn vị Frontend `Vitest` cho logic y tế Việt Nam & `client.ts`. |
| 13 | `playwright-cli/` | `microsoft/playwright-cli` | Công cụ CLI kiểm thử tự động hóa trình duyệt thực tế. |
| 14 | `playwright-best-practices/` | `currents-dev/playwright-best-practices-skill` | Quy tắc viết kịch bản E2E ổn định, không dùng `sleep` cứng, cô lập dữ liệu test. |
| 15 | `webapp-testing/` | `anthropics/skills` | Kiểm toán toàn luồng Web App (Console errors, Network 4xx/5xx, DOM Contrast & Layout). |

*(Kèm thư mục dùng chung `./skill/skilltester/references/` lưu trữ các checklist nền tảng cho nhóm kỹ năng `addyosmani/agent-skills`.)*

---

## 3. Đồng bộ Liên kết IDE & Dọn dẹp Kho lưu trữ

1. **Dọn dẹp thư mục cũ:** Toàn bộ nội dung của `./skills/` cũ đã được chuyển sang `./skill/skillfe/` và xóa bỏ thư mục `./skills/` dư thừa để tránh trùng lặp nguồn chân lý.
2. **Liên kết tự động cho IDE/Agent (`.agents/skills/`):** Duy trì hệ thống Directory Junction trong `.agents/skills/<tên-skill>` trỏ trực tiếp về `./skill/skillfe/*` và `./skill/skilltester/*`, đồng thời giữ `.agents/` và `skills-lock.json` trong `.gitignore` để cây Git luôn gọn sạch.
3. **Cập nhật hiến pháp dự án (`AGENTS.md`):** Giữ nguyên 18 quy tắc cốt lõi của MedVision và bổ sung đầy đủ bản đồ tham chiếu bắt buộc cho cả 2 phân khu `./skill/skillfe/` và `./skill/skilltester/`.
