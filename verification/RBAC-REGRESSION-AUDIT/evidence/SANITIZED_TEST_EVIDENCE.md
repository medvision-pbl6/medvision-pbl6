# BẰNG CHỨNG THỰC THI KIỂM THỬ ĐÃ LOẠI BỎ DỮ LIỆU NHẠY CẢM (SANITIZED TEST EXECUTION EVIDENCE)

- **Ngày ghi nhận:** `25/11/2026`
- **Nguyên tắc lọc dữ liệu nhạy cảm (Sanitization Policy):**
  1. Toàn bộ mật khẩu thực tế trong `.env`, khóa ký `AUTH_SECRET_KEY`, chuỗi JWT `Bearer <token>` và cookie phiên đều đã được loại bỏ hoặc thay thế bằng `<REDACTED>`.
  2. Toàn bộ đường dẫn thư mục hồ sơ cá nhân của máy trạm (`<USER_PROFILE>/...`) và địa chỉ IP nội bộ tạm thời của card ảo WSL2 (`<WSL2_HOST_IP>`) đã được chuẩn hóa.
  3. Toàn bộ dữ liệu bệnh nhân trong kiểm thử là **dữ liệu tổng hợp giả lập (Synthetic Test Data)**: tài khoản miền `@example.com`, mã `DEMO-P001`/`DEMO-P002`, tên giả lập `Nguyễn Kiểm Toán RBAC` / `Trần Kiểm Thử UAT`, số định danh kiểm thử sinh ngẫu nhiên — **tuyệt đối không chứa bệnh án thật (PHI/PII thực tế)**.

---

## 1. Bằng chứng Migration & Đồng bộ PostgreSQL RBAC (Chạy lặp 3 lần Idempotent)

```text
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Running upgrade  -> 0001_enable_pgvector, enable pgvector extension
INFO  [alembic.runtime.migration] Running upgrade 0001_enable_pgvector -> 7254568c7535, domain foundation
INFO  [alembic.runtime.migration] Running upgrade 7254568c7535 -> 0003_immutable_guards, Protect immutable outputs and signed reports.
INFO  [alembic.runtime.migration] Running upgrade 0003_immutable_guards -> 0004_evidence_category, Preserve the evidence category supplied by Hermes.
INFO  [alembic.runtime.migration] Running upgrade 0004_evidence_category -> 0005_real_ai_provenance, Persist real model provenance and per-image threshold decisions.
INFO  [alembic.runtime.migration] Running upgrade 0005_real_ai_provenance -> 0006_hospital_workflow, Add patient encounter hospital workflow.
INFO  [alembic.runtime.migration] Running upgrade 0006_hospital_workflow -> 0007_hospital_catalog, Add clinical system catalog and staff assignments.
INFO  [alembic.runtime.migration] Running upgrade 0007_hospital_catalog -> 0008_workflow_v2, Workflow V2 identity and diagnostic attachments.
INFO  [alembic.runtime.migration] Running upgrade 0008_workflow_v2 -> 0009_clinical_ds, Add immutable clinical decision-support records.
INFO  [alembic.runtime.migration] Running upgrade 0009_clinical_ds -> 0010_workflow_v2, Add operational payment, transfer, and discharge details.
INFO  [alembic.runtime.migration] Running upgrade 0010_workflow_v2 -> 0011_public_content, Add public hospital profile and published content.
INFO  [alembic.runtime.migration] Running upgrade 0011_public_content -> 0012_password_recovery, Add patient portal password recovery requests.

Development accounts seeded (passwords not printed).
Development accounts seeded (passwords not printed).
Development accounts seeded (passwords not printed).
Development hospital catalog seeded.
Development hospital catalog seeded.

[PASS] PostgreSQL medvision_uat verified: alembic=[('0012_password_recovery',)], 10 roles, 35 unique permissions.
[DONE] Wrote 62 matrix rows to verification/RBAC-REGRESSION-AUDIT/RBAC_TEST_MATRIX.csv. Failed rows: 0
```

---

## 2. Bằng chứng Kiểm tra Tĩnh & Bộ Pytest Tích hợp (`43/43 PASSED`)

```text
$ ruff check app tests
All checks passed!

$ mypy app
Success: no issues found in 91 source files

$ pytest -v --tb=short
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: backend
configfile: pyproject.toml
plugins: anyio-4.16.0
collected 43 items

tests/test_admin.py::test_admin_lifecycle_revokes_sessions_and_audit_is_restricted PASSED [  2%]
tests/test_auth.py::test_login_me_logout_revokes_access PASSED           [  4%]
tests/test_auth.py::test_refresh_rotation_and_replay_revoke_family PASSED [  6%]
tests/test_auth.py::test_bad_credentials_and_origin PASSED               [  9%]
tests/test_auth.py::test_validation_does_not_echo_password PASSED        [ 11%]
tests/test_auth.py::test_permission_denial PASSED                        [ 13%]
tests/test_auth.py::test_argon2_hash_and_verify PASSED                   [ 16%]
tests/test_auth.py::test_decode_access_tolerates_minor_clock_skew PASSED [ 18%]
tests/test_config.py::test_cors_origins_from_environment[http://localhost:5173-expected0] PASSED [ 20%]
tests/test_config.py::test_cors_origins_from_environment[http://localhost:5173, http://localhost:5174-expected1] PASSED [ 23%]
tests/test_config.py::test_cors_origins_from_environment[["http://localhost:5173"]-expected2] PASSED [ 25%]
tests/test_config.py::test_cors_origins_from_environment[-expected3] PASSED [ 27%]
tests/test_config.py::test_cors_origins_rejects_non_string_items PASSED  [ 30%]
tests/test_health.py::test_health PASSED                                 [ 32%]
tests/test_hospital_workflow.py::test_outpatient_flow_returns_results_and_completes_pharmacy PASSED [ 34%]
tests/test_hospital_workflow.py::test_priority_patient_ownership_and_admission_branch PASSED [ 37%]
tests/test_hospital_workflow.py::test_reception_can_view_minimum_necessary_patient_summary PASSED [ 39%]
tests/test_hospital_workflow.py::test_role_queue_scoping_bed_double_assign_and_admin_all_roles PASSED [ 41%]
tests/test_hospital_workflow.py::test_phase2_backend_hardening_edge_cases PASSED [ 44%]
tests/test_hospital_workflow.py::test_blank_diagnostic_result_value_is_rejected PASSED [ 46%]
tests/test_imaging.py::test_dicom_original_pixels_permissions_and_lock PASSED [ 48%]
tests/test_imaging.py::test_upload_limits_and_document_access PASSED     [ 51%]
tests/test_integrations.py::test_ai_hermes_missing_data_and_provenance PASSED [ 53%]
tests/test_integrations.py::test_ai_failure_is_bounded_and_worker_imports_standalone PASSED [ 55%]
tests/test_password_recovery.py::test_reception_completes_verified_patient_password_recovery PASSED [ 58%]
tests/test_password_recovery.py::test_patient_list_masks_citizen_identifier PASSED [ 60%]
tests/test_password_recovery.py::test_patient_phone_login_and_recovery_by_phone PASSED [ 62%]
tests/test_patient_study.py::test_imaging_staff_patient_study_clinical_and_patient_isolation PASSED [ 65%]
tests/test_patient_study.py::test_staff_guidance_role_is_read_only PASSED [ 67%]
tests/test_patient_study.py::test_no_arbitrary_study_state_and_birthdate_validation PASSED [ 69%]
tests/test_public_content.py::test_public_profile_and_post_publication_lifecycle PASSED [ 72%]
tests/test_public_content.py::test_expiry_and_plain_text_validation PASSED [ 74%]
tests/test_rbac_security_audit.py::test_seed_idempotency_revokes_stale_permissions_and_live_tokens PASSED [ 76%]
tests/test_rbac_security_audit.py::test_ten_roles_api_security_redaction_and_queue_isolation PASSED [ 79%]
tests/test_real_ai.py::test_real_http_failure_classification[timeout-True] PASSED [ 81%]
tests/test_real_ai.py::test_real_http_failure_classification[500-True] PASSED [ 83%]
tests/test_real_ai.py::test_real_http_failure_classification[422-False] PASSED [ 86%]
tests/test_real_ai.py::test_real_http_failure_classification[invalid-False] PASSED [ 88%]
tests/test_real_ai.py::test_worker_interrupted_claim_recovers_once PASSED [ 90%]
tests/test_real_ai.py::test_heatmap_provenance_hermes_and_access PASSED  [ 93%]
tests/test_real_ai.py::test_admin_reports_independent_providers PASSED   [ 95%]
tests/test_state_machine.py::test_release_cannot_skip_doctor_signoff PASSED [ 97%]
tests/test_state_machine.py::test_terminal_archive PASSED                [100%]

=================== 43 passed, 1 warning in 66.04s (0:01:06) ===================
```

---

## 3. Bằng chứng Typecheck & Production Build Frontend

```text
$ npm.cmd run build
> medvision-frontend@0.1.0 build
> tsc -b && vite build

vite v8.1.0 building client environment for production...
✓ 2526 modules transformed.
dist/index.html                         0.44 kB │ gzip:   0.28 kB
dist/assets/index-BEwaypBU.js       1,171.26 kB │ gzip: 344.13 kB
dist/assets/ViewerPage-CzJfZw3c.js  2,847.07 kB │ gzip: 774.12 kB
✓ built in 1.78s
```

---

## 4. Bằng chứng Thực thi Trình duyệt Headless Chrome E2E (`10` Vai trò & Luồng A–E)

```text
[INFO] WSL2 IP=<WSL2_HOST_IP>, synthetic DICOM base64 len=996
[READY] FastAPI Backend (WSL2): http://<WSL2_HOST_IP>:8000/api/v1/health -> 200
[READY] Vite Frontend (localhost:5173): http://localhost:5173/login -> 200
[BRIDGE] http://localhost:8000 already directly reachable.
[ROLE-UI] Auditing ADMIN...
[ROLE-UI] Auditing STAFF...
[ROLE-UI] Auditing RECEPTIONIST...
[ROLE-UI] Auditing DOCTOR...
[ROLE-UI] Auditing CASHIER...
[ROLE-UI] Auditing PHARMACIST...
[ROLE-UI] Auditing LAB_STAFF...
[ROLE-UI] Auditing IMAGING_STAFF...
[ROLE-UI] Auditing INPATIENT_STAFF...
[ROLE-UI] Auditing PATIENT...
[FLOW-D/A] Setting up E2E hospital catalog & running 14-step Outpatient flow (072809)...
[FLOW-B] Running Imaging + DICOM + Mock AI/Hermes + Doctor Review + Report Sign/Release + Patient Isolation...
[FLOW-C] Running Emergency Queue Priority + Inpatient Bed Lifecycle...
[FLOW-D] Verifying first-login password change redirect, Admin role change session revocation & audit sanitization...
[SUCCESS] ALL 10 ROLES UI + FLOWS A/B/C/D/E PASSED WITH 0 RUNTIME/500 ERRORS!
[CLEANUP] Stopping Vite & WSL2 FastAPI/worker processes...
```

- **Kiểm tra dữ liệu nhạy cảm trên `e2e_browser_audit_results.json` & `37` ảnh chụp màn hình (`screenshots/*.png`):**
  - `e2e_browser_audit_results.json` chỉ lưu trạng thái `PASS`, danh sách route, mã lượt khám/UUID tổng hợp (`E-F11FE0CC1B76`, UUID ca chụp/báo cáo/nhập viện), mã trạng thái HTTP (`401`, `403`, `404`, `409`, `422`, `200`) và kết quả `leakedSensitive: false` trên Audit Log.
  - Không có mật khẩu, không có JWT/cookie, không có số CCCD thật hay dữ liệu người bệnh thật trong toàn bộ tệp JSON, CSV và 37 ảnh chụp màn hình.
