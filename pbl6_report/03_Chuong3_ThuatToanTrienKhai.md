# 3. THUẬT TOÁN TRIỂN KHAI

## 3.1. Phát biểu bài toán

Hệ thống MedVision AI Platform giải quyết đồng thời hai lớp bài toán liên thông: **Bài toán 1 — Điều phối quy trình bệnh viện số an toàn** và **Bài toán 2 — Phân loại đa nhãn 14 bất thường X-quang ngực kèm giải thích Grad-CAM**.

### 3.1.1. Bài toán 1: Điều phối Lượt khám và Kiểm soát Quyền Bệnh viện số
- **Đầu vào (Input):**
  - Thông tin xác thực người dùng $u = (\text{identity}, \text{password}, \text{role} \in \mathcal{R}, |\mathcal{R}| = 10)$, trong đó $\text{identity}$ có thể là email, tên đăng nhập hoặc số điện thoại đã chuẩn hóa (`0xxx` / `+84xxx`).
  - Hồ sơ tiếp đón bệnh nhân $p = (\text{full\_name}, \text{dob}, \text{citizen\_id}, \text{phone}, \text{bhyt}, \text{priority} \in \{\text{ROUTINE}, \text{URGENT}, \text{EMERGENCY}\})$.
  - Chuỗi thao tác nghiệp vụ hợp lệ theo từng vai trò: nhập sinh hiệu, tạo chỉ định xét nghiệm/CĐHA, ghi nhận kết quả xét nghiệm, tải tệp DICOM, kê đơn thuốc, thu viện phí, cấp/chuyển giường nội trú và bác sĩ thẩm định ký duyệt báo cáo.
- **Đầu ra (Output):**
  - Chuyển đổi trạng thái lượt khám hợp lệ $s_{\text{enc}} \in \mathcal{S}$ trên tập `22` trạng thái của máy trạng thái và phiếu hàng đợi $s_q \in \{\text{WAITING}, \text{CALLED}, \text{IN\_SERVICE}, \text{COMPLETED}, \text{SKIPPED}, \text{TRANSFERRED}\}$.
  - Phản hồi HTTP chuẩn xác (`200/201` khi hợp lệ; `401/403/404` khi vi phạm xác thực, RBAC hoặc Anti-IDOR; `409` khi nhảy cóc trạng thái hoặc gán trùng giường; `422` khi vi phạm kiểm tra hợp lệ dữ liệu; `429` khi vượt ngưỡng brute-force) kèm bản ghi `audit_logs` bất biến.

### 3.1.2. Bài toán 2: Phân loại 14 bất thường X-quang ngực và Sinh bản đồ Grad-CAM
- **Đầu vào (Input):**
  - Một tệp ảnh X-quang lồng ngực đơn khung hình $I_{\text{raw}}$ ở định dạng DICOM (`.dcm`/`.dicom`, grayscale `uint16`, `PhotometricInterpretation` dạng `MONOCHROME1` hoặc `MONOCHROME2`) hoặc tệp ảnh 2D chuẩn hóa đầu vào.
- **Đầu ra (Output):**
  - Tensor chuẩn hóa kích thước $X \in \mathbb{R}^{1 \times 3 \times 384 \times 384}$.
  - Vector xác suất 14 bất thường $\hat{\mathbf{y}} = [\hat{y}_0, \dots, \hat{y}_{13}] \in [0, 1]^{14}$ và vector nhãn quyết định nhị phân $\hat{\mathbf{d}} \in \{0, 1\}^{14}$ tương ứng với 14 bệnh lý: *Aortic enlargement, Atelectasis, Calcification, Cardiomegaly, Consolidation, ILD, Infiltration, Lung Opacity, Nodule/Mass, Other lesion, Pleural effusion, Pleural thickening, Pneumothorax, Pulmonary fibrosis*.
  - Bản đồ nhiệt giải thích chuẩn hóa $M^c \in [0, 1]^{384 \times 384}$ hòa trộn thang màu `COLORMAP_JET` ($0.6 \cdot I_{\text{gray}} + 0.4 \cdot M_{\text{RGB}}^c$) cùng danh sách các vùng bao tham chiếu (*pseudo-bboxes*).

## 3.2. Thuật toán

### 3.2.1. Máy trạng thái Encounter và Hàng đợi phòng khám (`state_machine.py`)
Để triệt tiêu lỗi thao tác sai trình tự (như phát hành báo cáo trước khi bác sĩ ký `DoctorReview`, cấp thuốc khi chưa thu tiền `PAID`, hoặc gán trùng hai bệnh nhân vào cùng một giường), hàm `transition_encounter` áp dụng đồ thị chuyển trạng thái đơn hướng bằng bảng băm tập kề `TRANSITIONS`:
1. Kiểm tra điều kiện $s_{\text{target}} \in \text{TRANSITIONS}[s_{\text{current}}]$. Nếu không hợp lệ, hệ thống hủy bỏ thao tác và trả về `409 Conflict` (`INVALID_ENCOUNTER_TRANSITION`).
2. Khi hợp lệ, cập nhật nguyên tử đồng thời `encounter.status = s_target`, thêm lịch sử chuyển trạng thái `EncounterEvent(from_state, to_state, actor_id, reason)` và ghi nhận `audit_logs` trong cùng giao dịch cơ sở dữ liệu.
3. Phiếu hàng đợi `QueueTicket` cũng tuân theo tập chuyển tiếp chặt chẽ: `WAITING` → `{CALLED, SKIPPED, TRANSFERRED}`; `CALLED` → `{IN_SERVICE, SKIPPED, TRANSFERRED}`; `IN_SERVICE` → `{COMPLETED, TRANSFERRED}`.

### 3.2.2. Thuật toán chuẩn hóa định danh SĐT và dung sai lệch đồng hồ JWT
- **Chuẩn hóa định danh đăng nhập (`auth/repository.py`):** Khi nhận chuỗi `identity`, hàm `by_identity` kiểm tra khớp trực tiếp theo `email` hoặc `username`. Nếu không tìm thấy, thuật toán loại bỏ dấu cách/gạch nối/chấm, chuyển đổi tiền tố `+84` hoặc `84` thành `0`, và lọc trong các tài khoản `PATIENT` đang hoạt động (`is_active = True`). Chỉ khi tập kết quả chứa **duy nhất 1 bản ghi** mới cho phép xác thực, giúp ngăn ngừa xung đột danh tính nếu có số điện thoại trùng trong dữ liệu cũ.
- **Khắc phục lệch đồng hồ JWT (`auth/security.py`):** Để tránh hiện tượng đồng hồ giữa tiến trình ký và kiểm tra token trong môi trường container dao động nhẹ (~0.5–1.3 giây) gây lỗi `ImmatureSignatureError`, hàm `decode_access` cấu hình tham số `leeway=timedelta(seconds=5)` bên cạnh cơ chế kiểm tra chữ ký `HS256` và thời hạn `exp` nghiêm ngặt.

### 3.2.3. Thuật toán gom truy vấn Bulk SQL loại bỏ N+1 Query (`hospital/routes.py`)
Trước tối ưu, endpoint `GET /api/v1/hospital/departments` thực hiện $1$ truy vấn lấy $K$ khoa rồi lặp từng khoa để truy vấn danh sách `Room` ($1 + K$ lượt SQL), làm thời gian đáp ứng tăng vọt lên `331.5 ms` và gây bão hòa CPU khi tải đồng thời. Thuật toán mới thay thế hoàn toàn vòng lặp bằng đúng **2 truy vấn `SELECT` độc lập** lấy toàn bộ `Department` và `Room` đang hoạt động, sau đó gom nhóm trong bộ nhớ bằng `defaultdict(list)` theo `department_id` với độ phức tạp $O(|V| + |E|)$, rút ngắn độ trễ trung bình còn **`69.6 ms`** (**nhanh hơn 4.76 lần**).

### 3.2.4. Pipeline tiền xử lý ảnh DICOM thành Tensor chuẩn hóa (`AI_model/inference.py`)
Quy trình `read_dicom` → `normalize_xray` → `prepare_tensor` duy trì tính nhất quán tuyệt đối giữa dữ liệu huấn luyện ngoại tuyến và suy luận trực tuyến:
1. Đọc luồng byte DICOM qua `pydicom.dcmread`, kiểm tra tính hợp lệ mảng 2 chiều (`ndim == 2`).
2. Nếu thẻ `PhotometricInterpretation == "MONOCHROME1"`, đảo cường độ $I \leftarrow \max(I) - I$.
3. Xác định cặp phân vị $p_{\text{low}} = P_{0.5\%}(I)$ và $p_{\text{high}} = P_{99.5\%}(I)$ (lùi về min/max nếu hai phân vị bằng nhau, ném lỗi an toàn nếu ảnh đồng nhất hoàn toàn).
4. Cắt biên và chuẩn hóa tuyến tính về $[0, 1]$:
   $$I_{\text{norm}} = \frac{\text{clip}(I, p_{\text{low}}, p_{\text{high}}) - p_{\text{low}}}{p_{\text{high}} - p_{\text{low}}}$$
5. Co kích thước về $384 \times 384$ bằng nội suy vùng `cv2.INTER_AREA`, chuyển đổi sang `uint8` $[0, 255]$, nhân bản 3 kênh và chuẩn hóa theo thống kê ImageNet:
   $$X_k = \frac{I_{\text{uint8}} / 255.0 - \mu_k}{\sigma_k}, \quad \mu = [0.485, 0.456, 0.406], \; \sigma = [0.229, 0.224, 0.225]$$

### 3.2.5. Thuật toán huấn luyện & suy luận V4 E2 (Effective Number Asymmetric Loss)
Mô hình **V4 E2** kế thừa trọng số backbone `DenseNet121` từ pha domain pretraining trên **CheXpert** (`181.274` ảnh frontal), thay tầng phân loại thành `Linear(1024 → 14)` và tinh chỉnh trên VinDr-CXR bằng Asymmetric Loss ($\gamma_+ = 1, \gamma_- = 4, m = 0.05$) nhân trọng số Effective Number ($\beta = 0.99$):
$$\mathcal{L}_{\text{ASL}, c}(z_c, y_c) = - y_c (1 - p_c)^{\gamma_+} \log(p_c) - (1 - y_c) (p_{m,c})^{\gamma_-} \log(1 - p_{m,c}), \quad p_{m,c} = \max(p_c - 0.05, 0)$$
$$\mathcal{L}_{\text{V4-E2}} = \frac{1}{14}\sum_{c=0}^{13} w_c^{\text{eff}} \cdot \mathcal{L}_{\text{ASL}, c}(z_c, y_c), \qquad w_c^{\text{eff}} = \frac{1 - 0.99}{1 - 0.99^{n_c}}$$
Khi suy luận, mỗi lớp $c$ được so sánh với ngưỡng quyết định tối ưu riêng $\tau_c$ lưu trong `thresholds_v4.json` (khóa `"E2"`): $\hat{d}_c = \mathbb{I}(p_c \ge \tau_c)$.

### 3.2.6. Thuật toán sinh bản đồ nhiệt Grad-CAM và tách Pseudo-BBox
Trong hàm `generate_gradcam_for_class` (`AI_model/inference.py`):
1. Đăng ký `forward_hook` tại lớp `model.features.norm5` (kích thước feature map $1024 \times 12 \times 12$) và `tensor.register_hook` để thu gradient.
2. Cho `input_tensor` đi qua mạng thu `logits` rồi lan truyền ngược `logits[0, class_index].backward()`.
3. Tính trung bình toàn cục gradient $\alpha_k^c$, tổng hợp qua $\text{ReLU}$, nội suy song tuyến tính (`bilinear`) lên $384 \times 384$ và chuẩn hóa Min-Max về $[0, 1]$ để hòa trộn thang màu `COLORMAP_JET`.
4. Hàm `extract_pseudo_bboxes_from_cam` áp ngưỡng nhị phân $M^c \ge 0.5$ và tách thành phần liên thông 8-hướng (`cv2.connectedComponentsWithStats`), giữ lại các vùng có diện tích $\ge 1\%$ khung hình làm hộp bao tham chiếu trực quan.

### 3.2.7. Hệ thống sơ đồ Phân tích & Thiết kế Hệ thống (PTTK)

Các sơ đồ dưới đây mô tả trực quan hóa toàn bộ kiến trúc đa tầng, tác nhân, quy trình nghiệp vụ và mô hình dữ liệu quan hệ của MedVision AI Platform, bảo đảm khớp hoàn toàn với mã nguồn triển khai thực tế:

- **Kiến trúc 4 tầng và Ranh giới tích hợp:** Minh họa cách tách biệt giữa lớp hiển thị React/Cornerstone3D, API FastAPI, hàng đợi Celery/Redis, CSDL PostgreSQL 65 bảng, AI Vision Service và ranh giới mô phỏng Hermes CDS.
- **Sơ đồ Use Case (`UC-01` → `UC-20`) và Ma trận RBAC:** Biểu diễn 10 tác nhân tương tác với 20 ca sử dụng chính cùng hệ thống bảo vệ 35 quyền.
- **Biểu đồ Hoạt động Ngoại trú & CĐHA/AI/Nội trú:** Trình bày dòng trạng thái thực tế theo `state_machine.py` và nguyên tắc tách biệt `AIResult` vs `DoctorReview`.
- **Biểu đồ Tuần tự (Sequence Diagram):** Thể hiện trình tự gọi REST API `/api/v1/...` và xử lý bất đồng bộ qua Celery.
- **Mô hình Dữ liệu ERD (PostgreSQL 18.6):** Tổ chức 65 bảng theo 6 cụm nghiệp vụ (*Bounded Contexts*) liên kết chặt chẽ qua khóa ngoại.
