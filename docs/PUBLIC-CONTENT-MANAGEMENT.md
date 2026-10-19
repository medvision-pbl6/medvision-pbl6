# Public Content Management

## Phạm vi

Module `public_content` quản lý duy nhất dữ liệu website công khai. Module không đọc hoặc
ghi Patient, Encounter, Study, AIResult, EvidenceSet, Doctor Review hay Report. Public API
không trả `created_by`, `updated_by` hoặc dữ liệu tài khoản nội bộ.

## Luồng sử dụng

1. Chạy `docker compose up -d --build`; backend tự chạy Alembic đến
   `0011_public_content`.
2. Seed tài khoản development theo hướng dẫn trong `SETUP.md`, rồi đăng nhập bằng Admin.
3. Mở `/admin/public-content`.
4. Lưu tên, giới thiệu, liên hệ và giờ làm việc của bệnh viện. Không nhập dữ liệu giả như
   thông tin của một cơ sở thật.
5. Tạo tin hoặc thông báo. Bản ghi mới luôn là `DRAFT`.
6. Kiểm tra nội dung rồi chọn **Xuất bản**. Trang `/` đọc nội dung mới khi mở lại trang,
   khi tab được focus hoặc sau khi cache một phút hết hạn.
7. Chọn **Gỡ xuất bản** để đưa về draft, hoặc **Lưu trữ** để ngừng sử dụng.

Thông báo bắt buộc có ngày hết hiệu lực. Tin đã hết hạn bị public API loại bỏ ngay cả khi
trạng thái trong Admin vẫn là `PUBLISHED`.

## API

Public, không yêu cầu session:

- `GET /api/v1/public/content`
- `GET /api/v1/public/posts/{slug}`

Admin, yêu cầu permission `hospital.admin`:

- `GET|PUT /api/v1/admin/public-content/profile`
- `GET|POST /api/v1/admin/public-content/posts`
- `PUT /api/v1/admin/public-content/posts/{id}`
- `POST /api/v1/admin/public-content/posts/{id}/publish`
- `POST /api/v1/admin/public-content/posts/{id}/unpublish`
- `POST /api/v1/admin/public-content/posts/{id}/archive`

Nội dung là plain text; backend từ chối ký tự markup `<` và `>`. Frontend render bằng
React text nodes, không dùng `dangerouslySetInnerHTML`.

## Kiểm thử

```powershell
docker compose exec -T backend pytest -q tests/test_public_content.py
docker compose exec -T backend ruff check .
docker compose exec -T backend mypy app
cd frontend
npm.cmd run typecheck
npm.cmd run build
```

Manual visual pass cần kiểm tra `/` tại 1440, 1024, 768, 390 và 360 px; mở/đóng menu
mobile; chuyển VI/EN; kiểm tra draft không xuất hiện, publish xuất hiện, unpublish biến mất,
thông báo hết hạn bị ẩn, và trang vẫn có hướng dẫn/đăng nhập khi public API lỗi.
