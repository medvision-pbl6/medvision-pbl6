# 5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 5.1. Kết luận

Qua quá trình phân tích, thiết kế, xây dựng và kiểm định toàn diện trên cả **Nền tảng Web Bệnh viện số** và **Hệ thống AI phân tích X-quang ngực**, Nhóm 2 (Lớp `23T_Nhat1`) đã hoàn thành vững chắc các mục tiêu trọng tâm:
1. Triển khai hoàn chỉnh hệ thống Web theo kiến trúc 4 tầng với `65` bảng PostgreSQL 18.6, `10` vai trò / `35` quyền RBAC chặt chẽ, bảo vệ dữ liệu bệnh nhân Anti-IDOR `404` và máy trạng thái `22` trạng thái bảo toàn đúng trình tự nghiệp vụ bệnh viện.
2. Hoàn thành chuỗi thực nghiệm có kiểm soát `V1 → V2 → V3 → V4 (E0, E1, E2)` trên tập dữ liệu chuẩn VinDr-CXR (`14.958` ảnh sạch) kết hợp pretrain miền X-quang CheXpert (`181.274` ảnh frontal), đưa chỉ số **`Macro PR-AUC`** từ `53.68%` (V1) lên **`60.62%` (V4 E2)** cùng `Macro ROC-AUC = 96.87%`, tích hợp trực quan hóa Grad-CAM thời gian thực và kiểm chứng `Export Parity` (`94` ảnh, `0` lần đảo nhãn).
3. Kiểm chứng phần mềm đa tầng bằng `Pytest` (`40/40 PASS`), `tsc/Vite` (`2.526` modules sạch lỗi), `Selenium WebDriver` (`21/21 PASS` qua 10 vai trò và 4 kích thước Responsive), `Artillery` (giảm tỷ lệ lỗi Load từ `70.297%` xuống `3.976%`, chặn brute-force `HTTP 429`) và khắc phục triệt để 6 lỗi thực tế có minh chứng trước/sau.

## 5.2. Hướng phát triển

1. **Mở rộng hạ tầng Production đa tiến trình:** Cấu hình `gunicorn/uvicorn --workers 4+` phía sau Nginx và PgBouncer để nhân khả năng chịu tải đồng thời khi lưu lượng truy cập tăng cao.
2. **Kích hoạt Hermes Live & Chứng cứ bất biến:** Kết nối máy chủ Hermes thực tế (`POST /v1/assess`) thông qua lớp `HermesAdapter`, bảo vệ khóa qua Secret Manager và hoàn thiện chế độ xác thực chứng cứ bất biến mà vẫn giữ quyền quyết định cuối cùng cho bác sĩ.
3. **Nâng cấp mô hình AI lên phân giải 512 × 512 & Hiệu chuẩn độc lập:** Thử nghiệm huấn luyện ở độ phân giải cao hơn để nhận diện tốt hơn các tổn thương nhỏ (*Calcification*, *Nodule/Mass*), áp dụng hiệu chuẩn xác suất (*Temperature Scaling* / *Isotonic Calibration*) trên tập tách biệt và đánh giá trên một tập dữ liệu kiểm thử ngoại vi độc lập (*External Validation*).
4. **Hoàn thiện tính năng bệnh viện mở rộng (Giai đoạn 2):** Bổ sung biểu đồ theo dõi sinh hiệu điều dưỡng nội trú hàng ngày (`TC-INP-04`), kết nối máy chủ PACS Orthanc qua chuẩn DICOM `C-STORE / C-MOVE` (cổng `104`), tích hợp cổng thanh toán VietQR Webhook sandbox và SMS OTP có bảo vệ giới hạn tốc độ kép.

---

## TÀI LIỆU THAM KHẢO

[1] H. Q. Nguyen et al., "VinDr-CXR: An open dataset for chest X-ray image analysis," *Scientific Data*, vol. 9, no. 1, p. 429, 2022, doi: 10.1038/s41597-022-01498-w.
[2] G. Huang, Z. Liu, L. Van Der Maaten, and K. Q. Weinberger, "Densely Connected Convolutional Networks," in *Proc. IEEE Conf. Computer Vision and Pattern Recognition (CVPR)*, 2017, pp. 4700–4708.
[3] J. Irvin et al., "CheXpert: A Large Chest Radiograph Dataset with Uncertainty Labels and Expert Comparison," in *Proc. AAAI Conf. Artificial Intelligence*, vol. 33, no. 01, 2019, pp. 590–597.
[4] S. Woo, J. Park, J. Y. Lee, and I. S. Kweon, "CBAM: Convolutional Block Attention Module," in *Proc. European Conf. Computer Vision (ECCV)*, 2018, pp. 3–19.
[5] T. Ridnik et al., "Asymmetric Loss For Multi-Label Classification," in *Proc. IEEE/CVF Int. Conf. Computer Vision (ICCV)*, 2021, pp. 82–91.
[6] Y. Cui, M. Jia, T.-Y. Lin, Y. Song, and S. Belongie, "Class-Balanced Loss Based on Effective Number of Samples," in *Proc. IEEE/CVF Conf. Computer Vision and Pattern Recognition (CVPR)*, 2019, pp. 9268–9277.
[7] R. R. Selvaraju et al., "Grad-CAM: Visual Explanations from Deep Networks via Gradient-Based Localization," in *Proc. IEEE Int. Conf. Computer Vision (ICCV)*, 2017, pp. 618–626.
[8] S. Ramírez, *FastAPI Framework Documentation (v0.141)*, Tiangolo. [Online]. Available: https://fastapi.tiangolo.com/
[9] M. Bayer, *SQLAlchemy 2.0 Documentation — Asynchronous I/O (asyncio)*, SQLAlchemy. [Online]. Available: https://docs.sqlalchemy.org/
[10] Meta Platforms & Open Health Imaging Foundation, *React 19 Documentation* & *Cornerstone3D DICOM Medical Imaging Toolkit*. [Online]. Available: https://react.dev/ and https://www.cornerstonejs.org/
[11] NEMA PS3 / ISO 12052, *Digital Imaging and Communications in Medicine (DICOM) Standard*, National Electrical Manufacturers Association, Rosslyn, VA, USA.

---

## PHỤ LỤC

*(Trích đoạn mã nguồn thực tế từ phân hệ Web Platform và phân hệ AI Model của MedVision AI Platform.)*
- **Phụ lục A:** Máy trạng thái điều phối lượt khám & Hàng đợi (`backend/app/modules/hospital/state_machine.py`)
- **Phụ lục B:** Xác thực JWT chịu lệch đồng hồ 5 giây (`backend/app/modules/auth/security.py`)
- **Phụ lục C:** Tối ưu Bulk SQL `/hospital/departments` & Validator `ResultInput` (`backend/app/modules/hospital/routes.py` & `schemas.py`)
- **Phụ lục D:** Chuẩn hóa ảnh DICOM `MONOCHROME1` & Phân vị `[0.5%, 99.5%]` (`AI_model/inference.py`)
- **Phụ lục E:** Trích xuất bản đồ nhiệt Grad-CAM trên `features.norm5` (`AI_model/inference.py`)
