# 2. CƠ SỞ LÝ THUYẾT

## 2.1. Ý tưởng

Ý tưởng xuyên suốt của MedVision AI Platform là **kết hợp chặt chẽ quy trình quản lý bệnh viện khép kín hướng bệnh nhân (*Patient-Centric Digital Hospital*)** với **hệ thống hỗ trợ phân tích ảnh X-quang ngực bằng học sâu có khả năng giải thích (*Explainable Multi-Label Deep Learning*)**:

1. **Một dòng dữ liệu xuyên suốt nhưng tách lớp an toàn:** Mọi lượt khám được gắn với một `Encounter` trung tâm đi qua chuỗi trạng thái hợp lệ kiểm soát bằng máy trạng thái. Các quyết định nhạy cảm (chẩn đoán lâm sàng, duyệt kết quả AI, xuất thuốc, cấp giường nội trú) đều phải vượt qua kiểm tra điều kiện tiên quyết, kiểm tra quyền RBAC và ghi nhận vào nhật ký kiểm toán bất biến `audit_logs`.
2. **Học sâu chuyên biệt cho X-quang đa nhãn mất cân bằng mạnh:** Trên phim X-quang ngực, một bệnh nhân có thể đồng thời mắc nhiều bất thường (*Multi-label*), trong khi các tổn thương hiếm (như *Atelectasis* hay *Pneumothorax*) chỉ chiếm dưới 1.5% tập dữ liệu. Thay vì huấn luyện trực tiếp từ ImageNet (`V1`) hay gắn thêm khối chú ý CBAM (`V2`), ý tưởng cốt lõi là **chuyển giao tri thức cùng miền X-quang ngực trên bộ CheXpert (`181.274` ảnh frontal)** (`V3`) kết hợp **hàm mất mát bất đối xứng (*Asymmetric Loss*) và trọng số số lượng mẫu hữu hiệu (*Effective Number*, $\beta = 0.99$)** (`V4 E2`) để cải thiện độ chính xác đồng đều trên cả các lớp hiếm.
3. **Minh bạch giữa gợi ý AI và quyết định của Bác sĩ:** Ngoài 14 điểm xác suất và quyết định Positive/Negative theo ngưỡng từng lớp, hệ thống sử dụng `Grad-CAM` chiếu ngược gradient về tầng đặc trưng cuối `features.norm5` để trực quan hóa vùng mô hình chú ý. Kết quả AI được lưu và hiển thị tách biệt hoàn toàn khỏi phiếu `DoctorReview` để bác sĩ toàn quyền thẩm định.

## 2.2. Cơ sở lý thuyết

### 2.2.1. Kiến trúc Web mô-đun 4 tầng và hàng đợi bất đồng bộ
- **Presentation Tier (SPA):** React 19 kết hợp TypeScript và MUI 9 xây dựng giao diện đơn trang phân rẽ theo 10 vai trò; ảnh DICOM 16-bit được dựng trực tiếp trên trình duyệt qua thư viện `@cornerstonejs/core` giúp giữ nguyên chi tiết dải tương phản y khoa mà không cần ép ảnh sang định dạng nén mất dữ liệu.
- **API Gateway & Domain Tier:** FastAPI bất đồng bộ (`async/await` với `SQLAlchemy 2.0 AsyncSession`) phân tách rõ Router, Schema validation (`Pydantic v2`), Repository và State Machine. Các tác vụ tốn thời gian (ingest metadata DICOM, chạy suy luận DenseNet121, gọi Hermes CDS Adapter) được đẩy vào **Celery Worker** qua **Redis Message Broker**, bảo đảm luồng phục vụ HTTP phản hồi nhanh.
- **Data Tier:** PostgreSQL 18.6 tích hợp phần mở rộng `pgvector 0.8.6` quản lý toàn bộ **65 bảng quan hệ** và lưu trữ vector biểu diễn lâm sàng; các thao tác tài chính và cấp giường nội trú dùng giao dịch nguyên tử (`Transaction`) để chống tranh chấp đồng thời.

### 2.2.2. Cơ chế xác thực Argon2, JWT HS256 và phân quyền RBAC
- **Băm mật khẩu và Token phiên làm việc:** Mật khẩu được băm bằng thuật toán **Argon2** (`argon2-cffi`) kháng tấn công phần cứng GPU/ASIC. Xác thực phiên dùng **JWT chuẩn HS256** kết hợp cặp `access_token` ngắn hạn và `refresh_token` xoay vòng gắn theo `session_id`, cấu hình dung sai lệch đồng hồ `leeway = 5 giây` nhằm tránh lỗi giả do dao động xung nhịp container.
- **Kiểm soát RBAC, Anti-IDOR và Rate Limiting:** Mỗi endpoint REST đều khai báo tường minh quyền truy cập thông qua `require(permission)` đối chiếu trên tập 35 quyền. Riêng đối với vai trò `PATIENT`, lớp truy vấn luôn ràng buộc điều kiện sở hữu theo `patient_id` gắn với người dùng hiện tại và trả về `404 Not Found` khi truy cập trái phép (kỹ thuật **Anti-IDOR** chống dò mã hồ sơ). Song song đó, Redis đếm số lần đăng nhập sai theo cặp định danh và IP để kích hoạt giới hạn tốc độ (`HTTP 429 Too Many Requests`) khi vượt quá 10 lần trong 15 phút.

### 2.2.3. Chuẩn ảnh y khoa DICOM và chuẩn hóa phân vị bền vững
Tệp ảnh **DICOM** (`.dcm`) đóng gói cả ma trận điểm ảnh nguyên thủy (độ sâu 10–16 bit `uint16`) và tập thẻ siêu dữ liệu (`PatientID`, `StudyInstanceUID`, `Modality`, `PhotometricInterpretation`). Để mạng nơ-ron học ổn định và miễn nhiễm với các ký tự chì hoặc nhiễu biên có giá trị cường độ cực đại:
1. Nếu `PhotometricInterpretation == "MONOCHROME1"`, đảo ngược cực tính cường độ theo công thức $I' = \max(I) - I$ để thống nhất quy ước vùng mô dày hiển thị sáng như `MONOCHROME2`.
2. Áp dụng **chuẩn hóa phân vị bền vững (*Robust Percentile Normalization*)** cắt giá trị cường độ vào đoạn $[P_{0.5\%}, P_{99.5\%}]$, đưa về $[0, 1]$, nội suy kích thước về $384 \times 384$ bằng thuật toán `INTER_AREA` và chuẩn hóa theo thống kê kỳ vọng, độ lệch chuẩn ImageNet.

### 2.2.4. Mạng nơ-ron DenseNet121, mô-đun CBAM và bài toán đa nhãn
- **DenseNet121:** Trong mỗi Dense Block, tầng thứ $\ell$ nhận đầu vào là phép nối (*concatenation*) bản đồ đặc trưng của toàn bộ các tầng trước đó:
  $$x_\ell = H_\ell([x_0, x_1, \dots, x_{\ell-1}])$$
  Cơ chế này giúp mạng vừa tái sử dụng đặc trưng biên chi tiết (như nốt nhỏ, vôi hóa) vừa bảo toàn đặc trưng cấu trúc tổng thể (bóng tim, quai động mạch chủ, vòm hoành) với kích thước trọng số gọn nhẹ (~80.68 MB). Ở tầng phân loại cuối, mạng xuất 14 giá trị logit độc lập và áp dụng hàm **Sigmoid** cho từng bất thường $c \in \{0, \dots, 13\}$:
  $$p_c = \sigma(z_c) = \frac{1}{1 + e^{-z_c}}$$
- **CBAM (Convolutional Block Attention Module):** Thực nghiệm đối chứng trên phiên bản `V2` ghép hai nhánh *Channel Attention* (AvgPool + MaxPool qua MLP dùng chung) và *Spatial Attention* (tích chập $7 \times 7$) nhằm đánh giá khả năng tái trọng số vùng nổi bật. Tuy nhiên, kết quả kiểm chứng cho thấy CBAM chưa cải thiện ổn định bằng chiến lược chuyển giao tri thức miền X-quang và tối ưu hàm mất mát.

### 2.2.5. Xử lý mất cân bằng dữ liệu: BCE pos_weight, Asymmetric Loss và Effective Number
Trong tập VinDr-CXR, ảnh bình thường (`No finding`) chiếm tới `70.71%` và nhiều nhãn bệnh lý xuất hiện rất ít (chỉ `12` ảnh dương tính trên tập validation cho *Atelectasis* và *Pneumothorax*). Ba giải pháp hàm mất mát được lý thuyết hóa gồm:
1. **`BCEWithLogitsLoss` giới hạn `pos_weight` (V1):** Cân bằng bằng hệ số $w_c = \min(N^-_c / N^+_c, 50)$ nhằm khuếch đại đóng góp gradient của mẫu dương hiếm.
2. **Asymmetric Loss — ASL (V3 & V4):** Giảm gradient lấn át từ hàng nghìn mẫu âm tính dễ đoán bằng cơ chế dịch xác suất (*probability shifting*) $p_{m,c} = \max(p_c - m, 0)$ với hệ số bất đối xứng $\gamma_- > \gamma_+$ ($\gamma_+ = 1, \gamma_- = 4, m = 0.05$).
3. **Effective Number Weighting (V4 E2):** Theo lý thuyết của Cui et al. (2019), khi số mẫu $n_c$ tăng lên, lượng thông tin mới bổ sung bão hòa theo cấp số nhân. Trọng số cân bằng theo số lượng mẫu hữu hiệu với hệ số làm mượt $\beta = 0.99$ được xác định như sau:
   $$E_{n_c} = \frac{1 - \beta^{n_c}}{1 - \beta}, \qquad w_c = \frac{1 - \beta}{1 - \beta^{n_c}}, \quad \beta = 0.99$$

### 2.2.6. Giải thích mô hình bằng Grad-CAM và các chỉ số đánh giá đa nhãn
- **Grad-CAM (*Gradient-weighted Class Activation Mapping*):** Để giải thích lý do mạng gán điểm cao cho lớp $c$, Grad-CAM lấy đạo hàm riêng của logit mục tiêu $y^c$ theo bản đồ đặc trưng kích hoạt cuối $A^k$ (tầng `features.norm5`), tính trọng số trung bình toàn cục trên miền không gian kích thước $Z = H \cdot W$ và tổng hợp qua hàm chỉnh lưu $\text{ReLU}$:
  $$\alpha_k^c = \frac{1}{Z}\sum_{i}\sum_{j} \frac{\partial y^c}{\partial A_{ij}^k}, \qquad L_{\text{Grad-CAM}}^c = \text{ReLU}\left(\sum_{k} \alpha_k^c A^k\right)$$
- **Hệ thống chỉ số đánh giá khoa học:** Trong bối cảnh mất cân bằng nghiêm trọng, báo cáo lấy **Macro PR-AUC (Macro AP)** và **Macro F1** làm thước đo trọng tâm vì đánh giá công bằng cả 14 bệnh lý ($1/14$ mỗi lớp); kết hợp theo dõi **Micro PR-AUC**, **Macro/Micro ROC-AUC**, **Brier Score** và **ECE (10 bins)** để kiểm định độ hiệu chuẩn xác suất; đồng thời đánh giá khả năng tập trung không gian qua **Pointing Accuracy** (điểm nóng cực đại của Grad-CAM rơi vào hộp bao bác sĩ) và **IoU Proxy**. Hai chỉ số định vị này phản ánh mức độ hợp lý của vùng chú ý chứ không thay thế mô hình phát hiện đối tượng (*Object Detection*) chuyên biệt.
