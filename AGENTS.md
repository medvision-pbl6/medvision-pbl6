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
