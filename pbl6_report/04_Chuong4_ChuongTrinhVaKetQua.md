# 4. CHƯƠNG TRÌNH VÀ KẾT QUẢ

## 4.1. Tổ chức chương trình

Toàn bộ mã nguồn dự án được tổ chức rõ ràng thành hai phân hệ phối hợp qua API và hàng đợi tác vụ bất đồng bộ:

- **Phân hệ Web Platform (`backend/`, `frontend/`, `verification/`):**
  - `backend/app/modules/`: Phân chia thành 10 mô-đun nghiệp vụ độc lập (`auth`, `admin`, `patients`, `hospital`, `imaging`, `studies`, `ai`, `hermes`, `reports`, `audit`), kèm lớp `integrations/hermes/`, hàng đợi `workers/tasks.py` (Celery) và mô hình CSDL `db/models.py` (**65 bảng** PostgreSQL).
  - `backend/tests/`: Bộ kiểm thử đơn vị và tích hợp Pytest (`40` hàm kiểm thử trên `10` tệp).
  - `frontend/src/features/`: Giao diện React 19 phân chia theo không gian vai trò (`auth`, `hospital`, `doctor`, `studies`, `imaging`, `patient`, `admin`, `public`) cùng cấu hình đa ngôn ngữ `i18n/locales/{vi,en}/`.
  - `verification/`: Lưu bộ kịch bản kiểm thử trình duyệt Selenium WebDriver, cấu hình kiểm thử tải Artillery (`01-baseline` → `04-spike`), bộ công cụ tạo sơ đồ và bằng chứng kiểm chứng.
- **Phân hệ Mô hình AI và Dịch vụ suy luận (`AI_model/`, `ai_service/`):**
  - `AI_model/`: Gồm `inference.py` (tiền xử lý DICOM, suy luận DenseNet121/CBAM, trích xuất Grad-CAM và pseudo-bbox), `model_registry.py` (quản lý 6 cấu hình `v1`, `v2`, `v3`, `e0`, `e1`, `e2`), ứng dụng trực quan hóa `app.py`, bộ khung `models/` và cấu hình ngưỡng `thresholds_v4.json`.
  - `ai_service/`: Dịch vụ FastAPI đóng gói mô hình suy luận cho container Docker `medvision-ai-service-1`.
  - `STEP12_threshold_analysis/` và `STEP15D_final_research/`: Lưu toàn bộ kết quả đánh giá định lượng, kiểm tra hiệu chuẩn và kiểm chứng Export Parity cho thế hệ **V4 E2**.

---

## 4.2. Ứng dụng học máy ở trong chương trình

### 4.2.1. Phân tích & xử lý dữ liệu VinDr-CXR / VinBigData và CheXpert
- **Tập VinBigData (`VinDr-CXR`):** Gồm `15.000` ảnh train DICOM (`uint16`, `67.914` annotations từ `17` bác sĩ X-quang, mỗi ảnh `3` bác sĩ đọc độc lập). Trong đó `10.606` ảnh `No finding` (`70,71%`) và `4.394` ảnh `Abnormal` (`29,29%`), phân bố mất cân bằng rất mạnh (ví dụ *Aortic enlargement* `3.067` ảnh `20,45%`, *Cardiomegaly* `2.300` ảnh `15,33%`, nhưng *Atelectasis* chỉ `186` ảnh `1,24%` và *Pneumothorax* chỉ `96` ảnh `0,64%`).
- **Quy tắc đồng thuận (Majority Consensus) & Chia tập:** Nhãn dương tính được xác nhận khi có **ít nhất 2/3 bác sĩ đồng thuận**. Sau khi loại bỏ `42` ảnh *uncertain-only*, còn lại **`14.958` ảnh sạch**, được chia bằng `MultilabelStratifiedShuffleSplit` (không chồng lấp bệnh nhân/ảnh) thành `11.966` ảnh Train (`8.502` Normal, `3.464` Abnormal) và `2.992` ảnh Validation (`2.104` Normal, `888` Abnormal; chứa **`1.762` cặp image–finding dương tính** có khung bao bác sĩ phục vụ đánh giá localization).
- **Tập CheXpert:** Gồm `181.274` ảnh frontal train và `9.736` ảnh validation (overlap = 0) phục vụ giai đoạn *domain pretraining* cho `V3` và `V4`.

### 4.2.2. Cấu hình siêu tham số & Tiến hóa hiệu năng từ V1 đến V4 E2
- **Thiết lập huấn luyện thực tế:** Toàn bộ các thế hệ đều sử dụng kích thước đầu vào $384 \times 384$, nội suy `INTER_AREA`, trình tối ưu `AdamW`, độ chính xác hỗn hợp (`torch.amp`) và cắt chuẩn hóa phân vị `[0.5%, 99.5%]`. Phiên bản `V1` sử dụng `lr = 1e-4`, `weight_decay = 1e-4`, `batch = 32`, `BCEWithLogitsLoss` (`pos_weight` chặn trên `50`), đạt cực đại tại Epoch 8. Phiên bản `V2` bổ sung khối `CBAM` sau backbone (Epoch 7). Phiên bản `V3` áp dụng `differential learning rate` (`backbone = 3e-5`, `classifier = 1e-4`) kèm `Cosine Scheduler` trên nền trọng số CheXpert (Epoch 5) fine-tune bằng Asymmetric Loss ($\gamma_+ = 1, \gamma_- = 4, m = 0.05$) đến Epoch 7. Phiên bản `V4` mở rộng thực nghiệm có kiểm soát `E0` (ASL đối chứng, Epoch 9), `E1` (ASL + Sqrt Weight, Epoch 9) và `E2` (ASL + Effective Number $\beta = 0.99$, Epoch 11 — chọn làm `DEFAULT_MODEL_ID = "e2"`).

| Phiên bản | Kiến trúc & Pipeline | Hàm Loss / Trọng số | Macro PR-AUC | Micro PR-AUC | Macro ROC-AUC | Micro ROC-AUC | Macro F1 | Vai trò |
|---|---|---|---:|---:|---:|---:|---:|---|
| **V1** | `DenseNet121` (ImageNet → VinBig, Ep 8) | `BCEWithLogitsLoss` + `pos_weight` (cap 50) | 53.68% | 64.73% | 95.98% | 97.25% | 55.34% | Baseline chuẩn |
| **V2** | `DenseNet121 + CBAM` (Ep 7) | `BCEWithLogitsLoss` + Attention | 52.07% | 68.00% | 96.03% | 97.28% | 54.07% | Ablation CBAM |
| **V3** | `DenseNet121` (CheXpert Ep 5 → VinBig Ep 7) | Masked ASL → ASL ($\gamma_+=1,\gamma_-=4,m=0.05$) | 57.56% | 79.29% | 96.68% | 97.94% | 57.71% | Nền tảng Transfer |
| **V4 E0** | `DenseNet121` Control (Ep 9) | ASL tiêu chuẩn (khung V4) | 58.91% | **79.34%** | 96.87% | **98.01%** | 59.28% | Đối chứng V4 |
| **V4 E1** | `DenseNet121` Sqrt Weight (Ep 9) | ASL + Trọng số căn bậc hai nghịch đảo | 60.48% | 78.99% | **96.91%** | 97.99% | 60.27% | Cân bằng nhẹ |
| **V4 E2** | `DenseNet121` Effective Number (Ep 11) | **ASL + Effective Number ($\beta=0.99$)** | **60.62%** | 79.11% | 96.87% | 97.89% | **61.30%** | **Model chính** |

- **Kết quả Localization và Export Parity (V4 E2):** Trên `1.762` cặp ảnh–bệnh lý dương tính có bounding box tham chiếu, V4 E2 đạt **`Macro Pointing Accuracy = 58.49%`** (vượt V1 `54.09%`, V2 `53.53%`, V3 `55.44%`), `Micro Pointing = 56.07%`, `Macro IoU Top-10% = 24.23%`. Kiểm tra tính đồng nhất sau đóng gói trên `94` ảnh cho kết quả **`PASS`**, sai lệch xác suất lớn nhất `max_abs_diff = 0.000243` và **`0` lần đảo nhãn quyết định**.

---

## 4.3. Ứng dụng kiểm thử

Hệ thống Web được kiểm định độc lập qua 4 lớp công cụ kết hợp bộ `94` Test Case truy vết theo 28 yêu cầu chức năng (`MedVision_Final_Test_Cases.xlsx`):

1. **Backend Unit/Integration (`Pytest 9.1.1 + Ruff + Mypy`):** Phát hiện và khắc phục triệt để lỗi đồng hồ container lệch nhẹ `401 ImmatureSignatureError` (`leeway = 5s`), bổ sung kiểm tra SĐT chuẩn hóa, validator chặn chuỗi trắng trên `ResultInput` và truy vấn Bulk SQL; kết quả đạt **40/40 PASSED (`77.95s`)**, **Ruff 0 lỗi**, **Mypy 0 lỗi trên 91 tệp**.
2. **Frontend Build (`TypeScript 7.0.2 + Vite 8.1.0`):** Biên dịch sạch `2.526` modules trong `4.47s`, `0` lỗi kiểu.
3. **E2E Trình duyệt (`Selenium WebDriver 4.52 + Chrome CDP`):** Kiểm thử tự động **21 kịch bản** (`SEL-PUB-01` → `SEL-RESP-01`) đi qua đủ **10 vai trò**, kiểm tra đăng nhập SĐT `0988861675`, form Xét nghiệm 2 bước, tải DICOM + AI Vision + Hermes Mock, `DoctorReview` ký duyệt, thu ngân, phát thuốc, cấp/chuyển giường, Anti-IDOR `404` và Responsive CDP trên 4 độ rộng (`1440px`, `768px`, `390px`, `360px`) — kết quả **21/21 PASSED**.
4. **Kiểm thử tải & Rate-Limit (`Artillery 2.0.34`):** Sau tối ưu N+1 SQL ở `/hospital/departments` (giảm độ trễ trung bình từ `331.5ms` xuống `69.6ms`), kịch bản `01-baseline` đạt `0.0%` lỗi (`p95 = 1,107.9ms`), kịch bản `02-load` tăng lượng phản hồi `HTTP 200` lên `9.3 lần` (`210 → 1,956`) và giảm tỷ lệ lỗi từ `70.297%` xuống **`3.976%`**; `Auth Rate-Limit Probe` chặn brute-force chính xác bằng `HTTP 429` từ lần sai thứ 11.

---

## 4.4. Ngôn ngữ cài đặt

| Thành phần | Ngôn ngữ & Nền tảng | Thư viện & Phiên bản xác minh thực tế |
|---|---|---|
| **Frontend Web** | TypeScript `7.0.2`, Vite `8.1.0` | `react@19.3.0`, `@mui/material@9.4.0`, `@cornerstonejs/core@5.8.2`, `@tanstack/react-query@5.102.8`, `react-router-dom@7.18.3`, `zustand@5.0.15`, `i18next@^26.4.2`, `qrcode.react@4.2.0` |
| **Backend Web & Worker** | Python `3.13.15` | `fastapi==0.141.1`, `SQLAlchemy==2.0.52`, `pydantic==2.13.5`, `alembic==1.19.2`, `uvicorn==0.52.4`, `psycopg[binary]==3.3.5`, `celery==5.6.3`, `redis==8.1.0`, `PyJWT==2.14.0`, `argon2-cffi==25.1.0`, `pydicom==3.0.2`, `httpx==0.28.1` |
| **AI Service & Demo** | Python `3.13` / PyTorch | `torch==2.8.0`, `torchvision==0.23.0`, `numpy==2.2.6`, `opencv-python-headless==4.12.0.88`, `Pillow==11.3.0`, `pydicom==3.0.2`, `streamlit>=1.35,<2` |
| **CSDL & Hạ tầng** | Docker Compose (7 services) | PostgreSQL `18.6` (`pgvector 0.8.6`), Redis `8.2.9` |
| **Kiểm thử (QA)** | Python, Node.js, Chrome | `pytest 9.1.1`, `ruff`, `mypy`, `selenium 4.52.0`, `artillery 2.0.34` |

---

## 4.5. Kết quả

### 4.5.1. Giao diện chính của chương trình
Trình bày toàn bộ các giao diện vận hành thực tế đã kiểm thử trên Chrome qua Selenium (Trang chủ, Màn Login trước/sau sửa tương phản & hỗ trợ SĐT, Wizard Tiếp đón 7 bước, Hàng đợi STT trước/sau sửa tràn badge, Bác sĩ khám BMI & CDS, Xét nghiệm 2 bước trước/sau nâng cấp, KTV CĐHA tải DICOM + AI Vision, Bác sĩ thẩm định & ký phát hành, Thu ngân, Kho Dược, Nội trú, Cổng Bệnh nhân và kiểm thử Responsive 390px/360px).

### 4.5.2. Kết quả thực thi của chương trình
Tổng hợp đường cong Loss và Validation Macro PR-AUC qua các thế hệ `V1`–`V4 E2`, bảng hiệu năng chi tiết trên từng bệnh lý trong 14 nhãn của `V4 E2` (với nổi bật *Pleural effusion* AP `92.88%`, *Aortic enlargement* `92.87%`, *Cardiomegaly* `90.86%`, *Pneumothorax* `88.55%`), **hai ca kiểm chứng suy luận thực tế trên ảnh DICOM thật bằng trọng số V4 E2 kèm Grad-CAM và Pseudo-BBox** (*Cardiomegaly* `0.830` POS và *Pleural effusion* `0.973` POS), cùng kết quả cải thiện hiệu năng Artillery trước và sau tối ưu N+1 SQL.

### 4.5.3. Nhận xét đánh giá
- **Ưu điểm:** Liên thông đầy đủ luồng nghiệp vụ bệnh viện 10 vai trò trên kiến trúc Web hiện đại; bảo mật RBAC/Anti-IDOR/Audit Log chặt chẽ; tối ưu N+1 SQL cải thiện tốc độ API rõ rệt; mô hình AI V4 E2 nâng `Macro PR-AUC` từ `53.68%` lên `60.62%` kèm Grad-CAM giải thích minh bạch và bảo toàn nguyên tắc tách biệt `AIResult` vs `DoctorReview`.
- **Hạn chế khách quan:** (1) Về AI: chưa có tập test độc lập hoàn toàn tách khỏi tập validation, chỉ số `Macro ECE = 0.1679` đòi hỏi hiệu chuẩn xác suất thêm trước khi diễn giải lâm sàng trực tiếp, các lớp cực hiếm (`12` mẫu validation) dễ dao động; (2) Về Web/Hạ tầng: cấu hình Docker phát triển chạy đơn tiến trình `uvicorn --reload` nên bão hòa ở ngưỡng tải cao Stress/Spike (`>50–80 VUs/s`), Hermes đang ở chế độ mô phỏng Mock, và chưa tích hợp thực tế thiết bị DICOM cổng `104`, BHYT quốc gia, SMS OTP thật hay biểu đồ sinh hiệu điều dưỡng hàng ngày (`TC-INP-04`).
