# Giai đoạn 2: Báo cáo Bàn giao Hermes M1–M3 & Case V2 Synthetic Handoff (Contract 1.0)

> **Giai đoạn:** Phase 02 — Hermes M1, M2, M3 Local Handoff & Frozen 17-Skill Catalog  
> **Tài liệu gốc:** `hermes/docs/HERMES_WEB_INTEGRATION_HANDOFF.md`, `hermes/HANDOFF_FILES.txt`  

---

## 1. Mục tiêu và Phạm vi của Giai đoạn M1–M3

Giai đoạn M1–M3 xây dựng gói **`hermes/`** hoàn chỉnh ngay trong kho mã nguồn `medvision-pbl6`, cho phép:
1. **Tự động khởi tạo môi trường chuẩn hóa (`./scripts/bootstrap-hermes-local.sh`):** Tải đúng commit upstream của Hermes Agent vào `.runtime/hermes-agent-upstream` và cài đặt môi trường ảo `.runtime/hermes-venv` từ `uv.lock` kèm thư viện chuẩn hóa JSON `rfc8785` (JCS).
2. **Đóng băng 17 bộ kỹ năng y khoa (`.hermes/skills/` — 81 tệp tin):** Kiểm định toàn vẹn bằng mã băm SHA-256 cố định của catalog trước mỗi lần chạy.
3. **Diễn tập ngoại tuyến toàn bộ luồng Agent (`AIAgent.run_conversation`):** Sử dụng `httpx.MockTransport` để kiểm chứng biên giao thức (`P01`) và cơ chế gọi công cụ `skill_view` nội bộ (`P06`) qua 4 kịch bản mẫu mà không cần mạng Internet hay tài khoản ChatGPT Plus.

---

## 2. Danh mục 17 Kỹ năng Y khoa Đóng băng (`.hermes/skills/`)

Hệ thống đóng băng tổng cộng **81 tệp tin** thuộc 17 kỹ năng chuyên biệt:
1. **3 Kỹ năng Điều phối & Tổng hợp:**
   - `medvision-evidence-fusion`: Hợp nhất bằng chứng hình ảnh & lâm sàng (kèm `NO_FINDING_POLICY.md`, `NO_FINDING_EVIDENCE.md`, `NO_FINDING_REFERENCES.md`).
   - `medvision-safety-check`: Kiểm tra an toàn y khoa trước khi xuất kết luận.
   - `medvision-disease-analysis`: Phân tích chuyên sâu theo từng nhóm bệnh lý (`pneumonia`, `tb_chronic_mycobacterial`, `pleural_disease`, `heart_failure`, `ild_fibrotic`, `pulmonary_malignancy`, `acute_aortic_syndrome`, `cross_disease_arbitration`, `temporal_reasoning`, `doctor_review`, `final_report`).
2. **14 Kỹ năng Tổn thương X-quang Ngực (tương ứng 14 nhãn VinDr-CXR):**
   - `medvision-aortic-enlargement` (Giãn động mạch chủ)
   - `medvision-atelectasis` (Xẹp phổi)
   - `medvision-calcification` (Vôi hóa)
   - `medvision-cardiomegaly` (Bóng tim to)
   - `medvision-consolidation` (Đông đặc phổi)
   - `medvision-ild` (Bệnh phổi mô kẽ)
   - `medvision-infiltration` (Thâm nhiễm phổi)
   - `medvision-lung-opacity` (Mờ phế trường)
   - `medvision-nodule-mass` (Nốt / Khối u phổi)
   - `medvision-other-lesion` (Tổn thương khác)
   - `medvision-pleural-effusion` (Tràn dịch màng phổi)
   - `medvision-pleural-thickening` (Dày màng phổi)
   - `medvision-pneumothorax` (Tràn khí màng phổi)
   - `medvision-pulmonary-fibrosis` (Xơ phổi)

---

## 3. Kết quả Kiểm thử 4 Kịch bản Ngoại tuyến (`handoff-smoke`)

Lệnh thực thi:
```sh
./scripts/hermes-local.sh doctor
./scripts/hermes-local.sh case-v2 handoff-smoke
```

Kết quả trích xuất từ `.runtime/hermes-case-v2/handoff-v1/smoke-summary.json`:

| Kịch bản (`fixture`) | Số chặng (`stages`) | Số lệnh gọi `skill_view` | Số lượt POST giả lập | Trạng thái kết quả |
| :--- | :---: | :---: | :---: | :--- |
| **`zero-positive`** (Không có nhãn dương tính) | 3 | 3 | 6 | `OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED` |
| **`one-positive`** (1 nhãn dương tính: `Cardiomegaly`) | 4 | 4 | 8 | `OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED` |
| **`multi-positive`** (Nhiều nhãn dương tính trên nhiều ảnh) | 7 | 7 | 14 | `OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED` |
| **`unknown-missing`** (Triệu chứng `UNKNOWN`, Xét nghiệm `MISSING`) | 3 | 3 | 6 | `OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED` |
| **`blocked-production`** (`mode: PRODUCTION_TRUSTED`) | 0 | 0 | 0 | `BLOCKED` (`IMMUTABLE_EVIDENCE_REQUIRED`) |

---

## 4. Nội dung Nguyên bản `HERMES_WEB_INTEGRATION_HANDOFF.md`

### Contract and result states

`HandoffRequest` and `HandoffResponse` in `hermes/app/case_v2_handoff.py` are the source of contract **1.0**. They require Case V2 version **2.0** and reject unknown fields, duplicate JSON keys and nonfinite numbers.

| `status` / code | HTTP-like meaning for a caller | Exit |
|---|---|---:|
| `SYNTHETIC_PLAN_READY` / `SYNTHETIC_PLAN` | Valid synthetic image decisions and planned stages; no Agent turn yet | 0 |
| `OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED` / `OFFLINE_SYNTHETIC_REHEARSAL` | Pinned Agent + mock transport completed the selected stages | 0 |
| `BLOCKED` / `IMMUTABLE_EVIDENCE_REQUIRED` | No verified production EvidenceSet supplied | 0 (typed result) |
| `BLOCKED` / `TRUSTED_EVIDENCE_UNVERIFIED` | An ID/digest was claimed but this adapter cannot establish trust | 0 (typed result) |
| `INVALID` / `INVALID_HANDOFF_REQUEST` | Wrong version/mode, malformed schema, missing provenance, mock promotion, duplicate key | 4 |
| `INVALID` / `FROZEN_SKILL_REFERENCE_CHANGED`, `OFFLINE_RUN_REQUIRES_EXACT_BUILTIN_FIXTURE`, or M2 guard code | Fixture or frozen reference fails before accepted demo execution | 4 |
| `INVALID` / `HANDOFF_LOCAL_ERROR` | Local filesystem/interpreter failure | 5 |

### Ownership and hard boundaries

- **Hermes package:** validates the synthetic fixture, selects skills, checks frozen bytes, runs scoped native stages offline, and returns a typed plan/result.
- **Backend teammate:** owns real Case V2 snapshots/EvidenceSets, JCS validation, immutable persistence, role permissions, provider/data-use authorization, doctor review, sign and release.
- **Frontend teammate:** renders the status, demo marker, per-image findings and stage state. It never holds the owner's SIWC credential or decides clinical trust. Keep demo views separate from patient reports.
