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

## Frontend Hospital Web — Quy trình sử dụng Agent Skills bắt buộc (`./skills/`)

Khi thiết kế, lập trình, tối ưu hoặc nghiệm thu bất kỳ tính năng Frontend nào cho hệ thống Web Bệnh viện MedVision, Agent **bắt buộc** tuân thủ quy trình 4 bước và tra cứu trực tiếp bộ skill tại `./skills/`:

### 1. Thư mục Skill gốc (`./skills/`)
- Luôn tra cứu tài liệu kỹ thuật, rules, scripts và references tại **`./skills/<tên-skill>/SKILL.md`** (đã được đồng bộ đầy đủ từ `.agents/skills/`):
  - `./skills/ui-ux-pro-max/SKILL.md` (kèm `scripts/search.py`, `data/`, `references/`)
  - `./skills/impeccable/SKILL.md` (kèm `reference/craft-floor.md`, `reference/new-work.md`, `reference/operate.md`, `scripts/`)
  - `./skills/shadcn/SKILL.md` (cài đặt từ `shadcn/ui`, kèm `rules/forms.md`, `rules/composition.md`, `rules/styling.md`; đi kèm `./skills/migrate-radix-to-base/SKILL.md`)
  - `./skills/vercel-react-best-practices/SKILL.md` (kèm 70 rules tối ưu React tại `rules/`)
  - `./skills/web-design-guidelines/SKILL.md` (kèm `references/command.md`)
  - `./skills/accessibility/SKILL.md` (kèm `references/`)
  - `./skills/seo/SKILL.md` (kèm `references/`)
  - `./skills/performance/SKILL.md` (kèm `references/MEASUREMENT.md`)
  - `./skills/agent-browser/SKILL.md`

### 2. Design & UI System (`ui-ux-pro-max` + `impeccable`)
- Trước khi thiết kế trang mới hoặc cải tiến giao diện, **bắt buộc** tham chiếu `./skills/ui-ux-pro-max/SKILL.md` (nhánh **Healthcare / Medical** — có thể tra cứu nhanh bằng `python ./skills/ui-ux-pro-max/scripts/search.py "<query>" --domain <domain>`) kết hợp với `./skills/impeccable/SKILL.md` (xác định đúng Mode `Persuade` cho trang cổng thông tin công khai hoặc `Operate` cho bàn làm việc lâm sàng, và đọc `./skills/impeccable/reference/craft-floor.md` trước khi sửa UI).
- **Tiêu chuẩn thẩm mỹ & công thái học Y tế:**
  - Ưu tiên giao diện y tế sạch sẽ, điềm tĩnh, chuyên nghiệp và đáng tin cậy.
  - **Tuyệt đối không** dùng màu neon chói gắt hoặc gradient lòe loẹt; đảm bảo độ tương phản chữ tối thiểu `4.5:1`.
  - Sử dụng hệ thống font chữ hỗ trợ **tiếng Việt rõ dấu**, phân cấp thị giác mạch lạc (`base >= 16px`, `line-height >= 1.5`).
  - Vùng chạm/bấm (`touch target`) của các nút, ô chọn, lịch hẹn phải đạt tối thiểu **`44x44px`** (khoảng cách giữa các nút liền kề `>= 8px`) để hỗ trợ tốt cho bệnh nhân lớn tuổi hoặc người bệnh thao tác trên điện thoại.

### 3. Code Component & Form nghiệp vụ (`shadcn/ui` + `vercel-react-best-practices`)
- Áp dụng `./skills/shadcn/SKILL.md` (`rules/forms.md`, `rules/composition.md`) và `./skills/vercel-react-best-practices/SKILL.md` khi xây dựng các luồng nghiệp vụ trọng tâm như **Đặt lịch khám, Tìm bác sĩ, Tra cứu kết quả xét nghiệm / chẩn đoán hình ảnh, Tiếp đón bệnh nhân**:
  - **Form thân thiện bệnh nhân:** Sử dụng đúng `type="tel"` (`inputMode="tel"`, `autoComplete="tel"`) cho ô nhập Số điện thoại; **cho phép paste (`onPaste` không bị chặn)** đối với mã BHYT, số CCCD, mã bệnh nhân hoặc mã tra cứu hồ sơ; luôn có `label` hiển thị rõ ràng (không chỉ dùng `placeholder`), thông báo lỗi đặt sát trường nhập kèm `aria-invalid`.
  - **Hiệu năng React:** Tránh request waterfall (`async-parallel`), không dùng barrel imports gây phình bundle (`bundle-barrel-imports`), tách lazy-load các phân hệ nặng (như DICOM Viewer) và tối ưu re-render (`rerender-*`).
  - *Lưu ý tuân thủ Rule 5 & Rule 7:* Áp dụng tư duy tổ chức component, semantic tokens và quy chuẩn form của `shadcn` hài hòa trên nền UI stack đã khóa tại `docs/02-TECH-STACK.md` (`React 19.3.0` + `@mui/material 9.4.0`); không tự ý cài thêm thư viện UI trùng chức năng vào `frontend/package.json` khi chưa có yêu cầu cập nhật ADR.

### 4. QA & Nghiệm thu giao diện (`web-design-guidelines` + `accessibility` + `seo` + `performance` + `agent-browser`)
- Trước khi hoàn thành và bàn giao bất kỳ cụm UI nào, phải thực hiện nghiệm thu qua 5 chốt kiểm tra:
  1. **Web Design Guidelines (`./skills/web-design-guidelines/SKILL.md`):** Đối chiếu toàn bộ quy tắc trong `./skills/web-design-guidelines/references/command.md` (trạng thái hover/focus/disabled, ngăn tràn chữ tiếng Việt dài, giữ ổn định khung nhìn).
  2. **Accessibility (`./skills/accessibility/SKILL.md`):** Đạt chuẩn **WCAG 2.2 Level AA** — điều hướng đầy đủ bằng bàn phím, giữ focus ring rõ nét, gán `aria-label` cho mọi nút chỉ có icon, đầy đủ `alt` cho hình ảnh và đúng thứ tự thẻ tiêu đề `h1`–`h6`.
  3. **SEO Y tế (`./skills/seo/SKILL.md`):** Trên các trang công khai của bệnh viện, chuẩn hóa thẻ meta/canonical và tích hợp dữ liệu có cấu trúc **Schema.org (JSON-LD)** cho các thực thể `Hospital`, `Physician`, `MedicalClinic`; đồng thời đảm bảo các phân hệ nội bộ/bệnh án riêng tư không bị lập chỉ mục công khai.
  4. **Performance (`./skills/performance/SKILL.md`):** Giữ chỉ số Core Web Vitals tối ưu (đặc biệt hạn chế xê dịch bố cục `CLS < 0.1`, tối ưu ảnh/font và thời gian phản hồi tương tác).
  5. **Kiểm thử thực tế trên trình duyệt (`./skills/agent-browser/SKILL.md`):** Khi dev server đang chạy (`http://localhost:5173`), sử dụng `agent-browser` mở trình duyệt kiểm tra thực tế toàn bộ luồng thao tác người dùng (nhập form, chuyển trang, responsive mobile/desktop) trước khi kết thúc công việc.
