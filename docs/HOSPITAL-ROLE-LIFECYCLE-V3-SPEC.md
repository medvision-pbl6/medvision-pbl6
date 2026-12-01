# Đặc tả Thiết kế Vòng đời Role & Luồng Nghiệp vụ Bệnh viện Khép kín (MedVision Workflow V3)

> **Trạng thái:** Bản dự thảo chờ xác nhận (`PENDING_APPROVAL`) — **Chưa chỉnh sửa mã nguồn**  
> **Ngày lập:** 26/11/2026  
> **Phạm vi:** Toàn bộ 10 vai trò (`RECEPTIONIST`, `DOCTOR`, `IMAGING_STAFF`, `LAB_STAFF`, `CASHIER`, `PHARMACIST`, `INPATIENT_STAFF`, `STAFF`, `PATIENT`, `ADMIN`), tích hợp chặt với **AI Vision E2 (DenseNet121)**, **Hermes Agent Đa lượt**, **Luồng Ca Tái Khám Đối chiếu Song song (Side-by-Side)** và **Chuỗi Chữ ký Ghi nhận Họ tên Đầy đủ**.

---

## 1. Mục tiêu Nâng cấp

Thiết kế lại và khóa chặt vòng đời nghiệp vụ của toàn bộ hệ thống MedVision theo đúng thực tế vận hành bệnh viện, giải quyết triệt để 4 yêu cầu cốt lõi:

1. **Đúng trình tự trách nhiệm giữa các Role:** Không còn cảnh KTV CĐHA tự tạo ca khám trước khi Bác sĩ khám. Mọi chỉ định chụp X-quang và xét nghiệm đều phải xuất phát từ **y lệnh của Bác sĩ phòng khám**.
2. **Vòng lặp Cận lâm sàng & Hermes Đa bước Khép kín:** Nếu sau khi đọc phim X-quang + xét nghiệm ban đầu cùng Hermes mà Bác sĩ / Hermes yêu cầu làm thêm xét nghiệm hoặc chụp bổ sung, ca khám **tự động quay lại phòng Xét nghiệm / phòng X-quang** theo đúng hàng đợi thực tế rồi mới trả ngược lại đúng Bác sĩ phòng khám ban đầu để tái đánh giá cho đến khi chốt kết quả cuối cùng.
3. **Hỗ trợ Ca Tái Khám & Đối chiếu 2 Bản Song song (Side-by-Side Comparison):** Đối với bệnh nhân tái khám (1 lần hoặc nhiều lần), Bác sĩ có thể mở **2 cột song song** giữa **Lần khám trước (tùy chọn lần $N-1$, $N-2$, ...)** và **Lần khám hiện tại ($N$)** để đối chiếu trực tiếp lâm sàng, X-quang/AI, xét nghiệm, Hermes, chẩn đoán và đơn thuốc cũ, đồng thời có thể dùng lại/kế thừa thông tin tiền sử và chẩn đoán khi cần.
4. **Chuỗi Chữ ký & Ghi rõ Họ tên tại Mọi Điểm Bàn giao:** Mọi thao tác nhận ca khám, nhận chụp X-quang, điền/ký kết quả X-quang, nhận xét nghiệm, điền/ký kết quả xét nghiệm, duyệt AI & ký báo cáo cuối cùng, thu ngân, cấp thuốc và tiếp nhận nội trú đều phải **ghi và ký rõ họ tên người thực hiện + chức danh + thời gian ký**.

---

## 2. Sơ đồ Luồng Vòng Đời Tổng thể (End-to-End Lifecycle V3)

```mermaid
flowchart TD
    START(["Bệnh nhân đến khám\n(Khám mới hoặc Tái khám)"]) --> R

    subgraph G1["GIAI ĐOẠN 1: TIẾP ĐÓN & ĐIỀU PHỐI (RECEPTIONIST)"]
        R["Lễ tân tiếp đón\n• Tra cứu hồ sơ cũ / Tạo bệnh nhân mới (CCCD, BHYT)\n• Hỏi sơ bộ bệnh nhân khám gì (triệu chứng & loại bệnh)\n• Chọn Khoa & Phòng khám tương ứng với loại bệnh\n• Tạo Encounter + Cấp số thứ tự (QueueTicket)\n• Ký ghi nhận: Họ tên Lễ tân tiếp đón"]
    end

    R --> D1

    subgraph G2["GIAI ĐOẠN 2: BÁC SĨ PHÒNG KHÁM NHẬN CA & KHÁM SƠ BỘ (DOCTOR)"]
        D1["Bác sĩ trực tại phòng khám được điều hướng\n• Gọi số & Nhận ca khám (Ký rõ Họ tên Bác sĩ nhận ca)\n• Nếu là Ca Tái Khám: Xem & đối chiếu song song 2 bản\n  (Ca trước N-1, N-2... <-> Ca hiện tại N)\n• Khám sơ bộ, nhập thông tin lâm sàng, tiền sử, sinh hiệu\n• Ra chỉ định Chụp X-quang (CXR/CT) & Xét nghiệm (CBC, CRP...)\n  (Ký rõ Họ tên Bác sĩ chỉ định)"]
    end

    D1 -- "Điều phối tự động\nđến Phòng X-quang" --> IMG
    D1 -- "Điều phối tự động\nđến Phòng Xét nghiệm" --> LAB
    D1 -. "Không cần CLS" .-> D3

    subgraph G3["GIAI ĐOẠN 3: THỰC HIỆN CẬN LÂM SÀNG (PHÒNG X-QUANG & PHÒNG XÉT NGHIỆM)"]
        IMG["Phòng Chụp X-quang (IMAGING_STAFF)\n• Nhận ca từ Hàng đợi Phòng X-quang\n  (Ký rõ Họ tên người nhận chụp)\n• Hệ thống tự tạo Study gắn Encounter (kế thừa lâm sàng)\n• Thực hiện chụp & Tải tệp DICOM (.dcm) lên hệ thống\n• Gửi phim & Xác nhận hoàn tất chụp (KHÔNG chạy AI)\n  (Ký rõ Họ tên người chụp & gửi kết quả X-quang)"]
        LAB["Phòng Xét nghiệm (LAB_STAFF)\n• Nhận ca từ Hàng đợi Phòng Xét nghiệm\n  (Ký rõ Họ tên người nhận xét nghiệm)\n• Thực hiện & Điền chỉ số xét nghiệm (26 preset tự điền đơn vị/TC)\n• Xác nhận hoàn tất kết quả xét nghiệm\n  (Ký rõ Họ tên người điền & xác nhận kết quả)"]
    end

    IMG -- "Tự động trả phim về đúng\nPhòng khám & Bác sĩ ban đầu" --> D2
    LAB -- "Tự động trả kết quả về đúng\nPhòng khám & Bác sĩ ban đầu" --> D2

    subgraph G4["GIAI ĐOẠN 4: BÁC SĨ CHẠY AI VISION E2 + HERMES + VÒNG LẶP BỔ SUNG (DOCTOR)"]
        D2["Bác sĩ phòng khám ban đầu nhận lại ca\n(Trạng thái: WAITING_RECONSULTATION)\n• Xem ảnh DICOM gốc trên Viewer\n• Bác sĩ trực tiếp kích hoạt AI Vision E2 (DenseNet121 + 14 Grad-CAM)\n• Kết hợp dữ liệu lâm sàng + Lab + AI chạy Hermes Agent (Lượt 1 / Lượt N)\n• Đối chiếu ca khám cũ (nếu là ca tái khám)"]
        DEC{"Hermes hoặc Bác sĩ có yêu cầu\nlàm thêm Xét nghiệm / Chụp bổ sung?"}
        D2 --> DEC
        DEC -- "CÓ: Bác sĩ duyệt chỉ định bổ sung\n(CBC, CRP, ABG, Cấy đờm, CT ngực...)\nĐiều phối lại sang Giai đoạn 3" --> G3
        DEC -- "KHÔNG: Đủ bằng chứng chẩn đoán" --> D3
        D3["Bác sĩ chốt kết quả cuối cùng\n• Duyệt 14 nhãn AI (DoctorReview)\n• Ký rõ Họ tên & Phát hành Báo cáo X-quang\n• Chốt Chẩn đoán cuối cùng & Kê đơn thuốc\n  HOẶC Chỉ định Nhập viện Nội trú\n  (Ký rõ Họ tên Bác sĩ kết luận)"]
    end

    D3 -- "Hướng Ngoại trú" --> CASH
    D3 -- "Hướng Nội trú" --> INP

    subgraph G5["GIAI ĐOẠN 5: THANH TOÁN -> DƯỢC SĨ / NỘI TRÚ"]
        CASH["CASHIER (Thu ngân)\n• Đối chiếu hóa đơn khám & cận lâm sàng\n• Xác nhận thanh toán (PAID)\n• Ký rõ Họ tên Thu ngân"]
        PHARM["PHARMACIST (Dược sĩ)\n• Nhận đơn đã thanh toán\n• Kiểm tra & Cấp phát từng thuốc (COMPLETED)\n• Ký rõ Họ tên Dược sĩ cấp thuốc"]
        INP["INPATIENT_STAFF (Khoa Nội trú)\n• Nhận yêu cầu nhập viện từ Bác sĩ\n• Sắp xếp Khoa, Phòng bệnh, Giường trống\n• Hoàn thiện thông tin lưu trú bệnh nhân (ADMITTED)\n• Ký rõ Họ tên người tiếp nhận nhập viện"]
        CASH --> PHARM
    end

    PHARM --> PAT
    INP --> PAT

    subgraph G6["GIAI ĐOẠN 6: BỆNH NHÂN (PATIENT)"]
        PAT["Cổng Bệnh nhân (Patient Portal)\n• Theo dõi lộ trình phòng khám & số thứ tự\n• Xem Báo cáo đã ký (hiển thị rõ Họ tên Bác sĩ ký),\n  Kết quả xét nghiệm, Đơn thuốc & Thông tin nội trú"]
    end
```

---

## 3. Chi tiết Quy trình Từng Giai đoạn & Yêu cầu Chữ ký

### 3.1. Giai đoạn 1 — Lễ tân tiếp đón (`RECEPTIONIST`)
- **Nghiệp vụ:**
  1. Tìm kiếm bệnh nhân theo SĐT / CCCD / BHYT / Mã bệnh nhân / Họ tên.
     - Nếu đã từng khám $\rightarrow$ hệ thống hiển thị nhãn **"Bệnh nhân tái khám (Đã có X lần khám trước)"**.
     - Nếu chưa từng khám $\rightarrow$ tạo hồ sơ mới (kiểm tra hợp lệ CCCD 12 số, BHYT 15 ký tự, SĐT Việt Nam). Tài khoản Cổng Bệnh nhân được khởi tạo mặc định với **Tên đăng nhập = Số CCCD** và **Mật khẩu mặc định = Số điện thoại** của bệnh nhân.
  2. Hỏi sơ bộ bệnh nhân khám gì: ghi nhận **Lý do khám**, **Triệu chứng ban đầu** và **Nhóm bệnh / Chuyên khoa gợi ý** (ví dụ: Hô hấp/Ho sốt khó thở $\rightarrow$ tự gợi ý **Khoa Nội Hô hấp**; Đau ngực/Huyết áp $\rightarrow$ **Khoa Tim mạch**; Khám tổng quát $\rightarrow$ **Khoa Khám bệnh**).
  3. Chọn **Khoa** và **Phòng khám** tương ứng $\rightarrow$ Tạo `Encounter` và cấp số thứ tự `QueueTicket` đẩy vào hàng đợi của đúng phòng khám đó.
  4. Theo dõi trực tiếp **Danh sách tất cả các ca khám đã tiếp nhận trong ngày** ngay tại màn hình Lễ tân (`/reception/dashboard`), hỗ trợ chọn xem bất kỳ ngày cụ thể nào hoặc lọc theo khoảng ngày (`from_date`, `to_date`), khoa điều phối và trạng thái ca khám.
- **Chữ ký ghi nhận:** `registered_by_id`, **`registered_by_name`** (Họ tên Lễ tân), `registered_at`.

---

### 3.2. Giai đoạn 2 — Bác sĩ phòng khám nhận ca, Khám sơ bộ & Chỉ định (`DOCTOR`)
- **Nghiệp vụ:**
  1. Bác sĩ trực tại phòng khám mở **Hàng đợi khám của phòng mình**, thấy danh sách bệnh nhân mà Lễ tân vừa điều hướng tới.
  2. Bấm **"Gọi số & Nhận ca khám"**:
     - Hệ thống khóa `primary_doctor_id = actor.id` và yêu cầu/tự điền xác nhận **Họ tên Bác sĩ nhận ca khám** (`attending_doctor_name`, `claimed_at`).
  3. **Khám sơ bộ & Thu thập lâm sàng:**
     - Bác sĩ nhập/bổ sung: Tiền sử bệnh, Khám thực thể, Sinh hiệu (`Nhiệt độ`, `Mạch`, `Huyết áp`, `SpO2`, `Nhịp thở`), Triệu chứng chi tiết.
     - *(Nếu là Ca Tái Khám: Bác sĩ có thể bật chế độ Đối chiếu 2 bản song song ngay tại bước này — xem chi tiết ở Mục 4).*
  4. **Ra Chỉ định Cận lâm sàng (`DiagnosticOrder`):**
     - Bác sĩ chọn các dịch vụ cần làm:
       - Chẩn đoán hình ảnh (`IMAGING`): Chụp X-quang ngực thẳng PA (`CXR`), Chụp CT ngực (`CHEST_CT`).
       - Xét nghiệm (`LAB`): Công thức máu (`CBC`), Định lượng `CRP`, Khí máu động mạch (`ABG`), Nuôi cấy đờm (`SPUTUM_CULTURE`), Đường huyết (`GLU`)...
     - Bấm **"Ký chỉ định & Điều phối phòng chức năng"**:
       - Hệ thống tự động tạo `QueueTicket` đẩy từng hạng mục đến **đúng Phòng Chụp X-quang** và **đúng Phòng Xét nghiệm** tương ứng.
       - Chuyển trạng thái `Encounter` sang `WAITING_DIAGNOSTIC`.
- **Chữ ký ghi nhận:**
  - `attending_doctor_name` + `claimed_at` (Bác sĩ nhận ca khám).
  - `ordered_by_name` + `ordered_at` (Bác sĩ ký chỉ định cận lâm sàng).

---

### 3.3. Giai đoạn 3 — Thực hiện tại Phòng X-quang (`IMAGING_STAFF`) & Phòng Xét nghiệm (`LAB_STAFF`)
- **Khóa chặt phân quyền:**
  - **Bỏ luồng tạo `Study` tự do không có y lệnh** ở giao diện chính của `IMAGING_STAFF` (mọi ca chụp X-quang đều bắt đầu từ phiếu chỉ định `CXR`/`CHEST_CT` trong Hàng đợi Phòng X-quang).
  - **Nhân viên phòng X-quang (`IMAGING_STAFF`) chỉ chụp và gửi ảnh DICOM, KHÔNG chạy AI Vision E2 và KHÔNG chạy Hermes** (quyền `jobs.write` chỉ dành riêng cho `DOCTOR`).
- **Tại Phòng Chụp X-quang (`IMAGING_STAFF`):**
  1. Nhận phiếu chỉ định từ Hàng đợi Phòng X-quang $\rightarrow$ Bấm **"Nhận ca chụp"** (**ghi & ký rõ Họ tên người nhận chụp**: `received_by_name`, `received_at`).
  2. Hệ thống **tự động tạo `Study` gắn với `Encounter` và `DiagnosticOrderItem`**, đồng thời **tự động kế thừa toàn bộ thông tin lâm sàng, triệu chứng, tiền sử** từ `Encounter` (KTV không phải gõ lại).
  3. Thực hiện chụp và tải tệp ảnh DICOM `.dcm` lên hệ thống (trạng thái ảnh `INGESTED`).
  4. Nhập ghi chú kỹ thuật chụp (tư thế PA/AP, chất lượng phim...) và bấm **"Ký xác nhận & Gửi ảnh X-quang về phòng khám"** (**ghi & ký rõ Họ tên người chụp & người gửi kết quả**: `performed_by_name`, `signed_by_name`, `verified_at`).
- **Tại Phòng Xét nghiệm (`LAB_STAFF`):**
  1. Nhận phiếu chỉ định từ Hàng đợi Phòng Xét nghiệm $\rightarrow$ Bấm **"Nhận mẫu / Nhận ca xét nghiệm"** (**ghi & ký rõ Họ tên người nhận xét nghiệm**: `received_by_name`, `received_at`).
  2. Điền kết quả xét nghiệm (tích hợp sẵn **26 preset xét nghiệm** tự điền đơn vị, khoảng tham chiếu và cờ bất thường `NORMAL` / `HIGH` / `LOW` / `ABNORMAL`).
  3. Bấm **"Ký xác nhận & Trả kết quả xét nghiệm về phòng khám"** (**ghi & ký rõ Họ tên người điền & ký kết quả xét nghiệm**: `entered_by_name`, `verified_by_name`, `verified_at`).
- **Tự động trả ca về phòng khám ban đầu:**
  - Khi tất cả các mục trong đợt chỉ định hiện tại đều đã được ký xác nhận (`VERIFIED`), hệ thống tự động tạo `QueueTicket` ưu tiên tái khám (`WAITING_RECONSULTATION`) trả ca khám về **đúng Phòng khám & đúng Bác sĩ phụ trách ban đầu**.

---

### 3.4. Giai đoạn 4 — Bác sĩ Phòng khám Chạy AI Vision E2 + Hermes + Vòng lặp Xét nghiệm Bổ sung (`DOCTOR`)
- **Nhận lại ca tái khám & Chạy AI Vision E2 (Quyền riêng của Bác sĩ):**
  - Bác sĩ ban đầu nhận thông báo ca đã đủ phim X-quang & kết quả xét nghiệm (`WAITING_RECONSULTATION`) $\rightarrow$ mở màn hình tổng hợp của ca khám (hiển thị đầy đủ: Lâm sàng + Kết quả Xét nghiệm đã ký + Ảnh DICOM gốc + Chữ ký người thực hiện ở từng phòng).
  - **Bác sĩ trực tiếp bấm nút "Chạy phân tích AI Vision E2 (DenseNet121 + 14 Grad-CAM)"** trên ảnh DICOM mà KTV X-quang vừa gửi về, sau đó quan sát 14 nhãn tổn thương và lớp phủ Grad-CAM trên Viewer.
- **Suy luận kết hợp Hermes Agent hỗ trợ báo cáo:**
  - Sau khi có kết quả AI Vision E2, Bác sĩ kích hoạt **Hermes Lượt 1** (phân tích 14 nhãn/ngưỡng E2 kết hợp ngữ cảnh lâm sàng & cận lâm sàng).
- **Vòng lặp Cận lâm sàng Bổ sung (Lặp được nhiều vòng nếu cần):**
  - Nếu **Hermes** đề xuất làm thêm xét nghiệm/chụp bổ sung (`CBC`, `CRP`, `ABG`, `SPUTUM_CULTURE`, `CHEST_CT`) **HOẶC** chính **Bác sĩ** thấy cần làm thêm:
    1. Bác sĩ tích chọn các xét nghiệm/chụp bổ sung và bấm **"Ký chỉ định bổ sung & Chuyển phòng XN/CĐHA"**.
    2. Hệ thống tạo `DiagnosticOrder` đợt 2 (đợt $k$) đẩy thẳng sang hàng đợi **Phòng Xét nghiệm (`LAB_STAFF`) / Phòng X-quang (`IMAGING_STAFF`)** như Giai đoạn 3 (nhân viên phòng chức năng ký nhận và ký trả kết quả rõ họ tên).
    3. Khi đợt bổ sung hoàn tất, ca khám tự động quay lại đúng phòng khám ban đầu để Bác sĩ kích hoạt **Hermes Lượt 2 (Tái đánh giá đa bằng chứng)** — quy trình này có thể lặp lại cho đến khi Bác sĩ hài lòng và chốt kết quả cuối cùng.
- **Chốt Chẩn đoán, Duyệt AI, Ký Báo cáo & Hướng xử trí:**
  1. Bác sĩ hoàn tất **Đánh giá 14 nhãn AI (`DoctorReview`)** (giữ tính năng tự động chấp nhận nhanh các nhãn mặc định).
  2. Soạn, **Ký rõ Họ tên (`signed_by_name`, `signed_at`)** và **Phát hành Báo cáo X-quang**.
  3. Ghi **Chẩn đoán xác định (ICD / Tên bệnh)**, **Lời dặn chăm sóc**, và chọn 1 trong 2 hướng:
     - **Ngoại trú:** Kê **Đơn thuốc** $\rightarrow$ Chuyển sang **Thu ngân (`WAITING_PAYMENT`)**.
     - **Nội trú:** Bấm **"Chỉ định Nhập viện"** (chọn Khoa Nội trú & lý do nhập viện) $\rightarrow$ Chuyển sang **Khoa Nội trú (`ADMISSION_REQUESTED`)**.

---

### 3.5. Giai đoạn 5 — Thu ngân (`CASHIER`), Dược sĩ (`PHARMACIST`) & Nội trú (`INPATIENT_STAFF`)
- **Nhánh Ngoại trú:**
  1. **`CASHIER`:** Kiểm tra hóa đơn (phí khám + tất cả các đợt X-quang/Xét nghiệm) $\rightarrow$ Xác nhận thanh toán (`PAID`) + **Ký rõ Họ tên Thu ngân (`cashier_name`, `paid_at`)**.
  2. **`PHARMACIST`:** Nhận đơn thuốc đã thanh toán (`PHARMACY_WAITING`) $\rightarrow$ Xác nhận cấp phát từng loại thuốc $\rightarrow$ Hoàn tất ca khám (`COMPLETED`) + **Ký rõ Họ tên Dược sĩ (`dispensed_by_name`, `dispensed_at`)**.
- **Nhánh Nội trú (`INPATIENT_STAFF`):**
  1. Nhận danh sách yêu cầu nhập viện (`ADMISSION_REQUESTED`) từ Bác sĩ.
  2. Mở phiếu tiếp nhận nội trú:
     - Chọn **Khoa điều trị**, **Phòng bệnh** và **Giường trống** phù hợp (khóa giường tránh cấp trùng).
     - Cập nhật đầy đủ **Thông tin lưu trú bệnh nhân**: người nhà liên hệ, chẩn đoán vào viện, tình trạng lúc vào viện, chế độ chăm sóc/ăn uống, dự kiến thời gian nằm viện.
  3. Bấm **"Xác nhận xếp giường & Nhập viện (`ADMITTED`)"** + **Ký rõ Họ tên người tiếp nhận nhập viện (`admitted_by_name`, `admitted_at`)**.

---

### 3.6. Giai đoạn 6 — Bệnh nhân (`PATIENT`)
- Trong lúc đi khám: Xem trang `/patient/today` biết rõ đang ở bước nào, số thứ tự và vị trí tầng/phòng cần tới tiếp theo.
- Sau khi hoàn tất: Xem **Báo cáo X-quang đã ký** (thấy rõ Họ tên Bác sĩ ký duyệt), **Kết quả xét nghiệm đã ký**, **Đơn thuốc / Thông tin phòng giường nội trú** và **Lịch sử các lần khám trước**.

---

## 4. Thiết kế Tính năng Ca Tái Khám & Đối chiếu Song song 2 Bản (Side-by-Side Comparison)

Khi bệnh nhân đến **tái khám** (đã có ít nhất 1 `Encounter` trước đó trong hệ thống):

1. **Vòng đời vận hành:** Giống hệt 6 giai đoạn ở trên (Lễ tân nhận diện bệnh nhân cũ $\rightarrow$ Bác sĩ phòng khám $\rightarrow$ Cận lâm sàng nếu cần $\rightarrow$ Hermes $\rightarrow$ Kết luận $\rightarrow$ Thu ngân/Dược sĩ hoặc Nội trú).
2. **Thanh Lịch sử Khám & Chế độ So sánh 2 Cột trên Trang Bác sĩ:**
   - Ngay đầu trang làm việc của Bác sĩ (`Encounter` / `Study`), hiển thị thanh **"Lịch sử khám của bệnh nhân (N lần khám trước)"** kèm nút bật/tắt **"Chế độ So sánh 2 bản (Trước & Hiện tại)"**.
   - **Cột Trái (Bản Khám Trước — Có Dropdown tùy chọn):**
     - Mặc định chọn **Lần khám gần nhất ($N-1$)**, đồng thời cho phép Bác sĩ đổi sang **Lần khám trước nữa ($N-2$, $N-3$, ...)** nếu bệnh nhân tái khám nhiều lần.
     - Hiển thị đầy đủ: Ngày khám & Họ tên Bác sĩ khám trước, Triệu chứng/Lâm sàng, Kết quả X-quang (14 nhãn AI + Báo cáo đã ký + link mở Viewer đối chiếu ảnh cũ), Bảng kết quả Xét nghiệm cũ, Nhận định Hermes cũ, Chẩn đoán xác định & Đơn thuốc cũ.
   - **Cột Phải (Bản Khám Hiện Tại — Lần khám $N$):**
     - Hiển thị song song cùng từng nhóm mục (Lâm sàng, X-quang/AI, Xét nghiệm, Hermes, Chẩn đoán & Đơn thuốc) để Bác sĩ so sánh trực quan sự tiến triển (ví dụ: *WBC giảm từ 15.4 xuống 9.2 G/L*, *Tràn dịch màng phổi giảm từ 83.7% xuống 28.0%*).
   - **Nút "Dùng lại / Kế thừa từ lần khám trước":**
     - Cho phép Bác sĩ bấm 1 nút để sao chép nhanh **Tiền sử bệnh**, **Chẩn đoán tham khảo** hoặc **Đơn thuốc cũ (để chỉnh sửa lại liều)** sang lần khám hiện tại mà không làm thay đổi dữ liệu lịch sử của ca cũ.

---

## 5. Thiết kế Hệ thống Ghi & Ký rõ Họ tên (Signature & Attribution Trail)

Thay vì chỉ lưu mã `UUID` người dùng ở backend, hệ thống sẽ bổ sung cột lưu **bản chụp Họ tên + Chức danh + Thời gian ký** (đảm bảo tính bất biến pháp lý ngay cả khi tài khoản nhân sự đổi tên hoặc nghỉ việc sau này) và hiển thị thành một **Khối "Chuỗi Xác nhận & Chữ ký Ca khám"** rõ ràng trên giao diện:

| Điểm ký xác nhận | Bảng CSDL | Các trường bổ sung / hiển thị |
| :--- | :--- | :--- |
| **1. Tiếp đón bệnh nhân** | `encounters` | `created_by`, `registered_by_name`, `created_at` |
| **2. Bác sĩ nhận ca khám** | `encounters` | `primary_doctor_id`, `attending_doctor_name`, `claimed_at` |
| **3. Bác sĩ ký chỉ định CLS** | `diagnostic_orders` | `ordered_by`, `ordered_by_name`, `created_at` |
| **4. Nhận ca tại Phòng X-quang / Phòng XN** | `diagnostic_order_items` | `received_by`, `received_by_name`, `received_at` |
| **5. Ký trả kết quả X-quang / Xét nghiệm** | `diagnostic_order_items` & `diagnostic_results` | `entered_by_name`, `verified_by`, `verified_by_name`, `verified_at` |
| **6. Thực hiện chụp & tải DICOM** | `studies` | `performed_by`, `performed_by_name`, `performed_at` |
| **7. Bác sĩ duyệt AI & Ký Báo cáo cuối** | `doctor_reviews` & `report_versions` | `doctor_name`, `signed_by_name`, `signed_at` |
| **8. Thu ngân / Dược sĩ / Nội trú** | `invoices`, `prescriptions`, `admissions` | `cashier_name`, `dispensed_by_name`, `admitted_by_name` + thời gian ký |

---

## 6. Tóm tắt Phạm vi Thay đổi Code Dự kiến (Khi Bạn Xác nhận)

1. **Database & Alembic Migration (`0018_role_lifecycle_v3_signatures.py`):**
   - Thêm các cột `*_name`, `received_by`, `received_at`, `claimed_at` và thông tin chi tiết lưu trú nội trú (`admission_notes`, `care_level`, `guardian_name`, `guardian_phone`, `expected_days`) vào bảng hiện có (không ghi đè migration cũ).
2. **Backend (`hospital`, `studies`, `hermes`, `reports`):**
   - Tự động điền và trả về đầy đủ Họ tên người ký ở tất cả các API `Encounter`, `DiagnosticOrderItem`, `DiagnosticResult`, `Study`, `ReportVersion`, `Admission`.
   - Khi `IMAGING_STAFF` nhận phiếu chỉ định `CXR`/`CHEST_CT` và tạo `Study`, tự động sao chép thông tin lâm sàng từ `Encounter` sang `Study`.
   - Kết nối nút duyệt đề xuất từ **Hermes Lượt 1** (khi `Study` gắn `Encounter`) để tạo `DiagnosticOrder` thật đẩy sang hàng đợi `LAB_STAFF` / `IMAGING_STAFF` và tự động nhận lại kết quả cho **Hermes Lượt 2**.
   - Bổ sung API `GET /api/v1/patients/{patient_id}/encounter-history` trả về lịch sử đầy đủ các lần khám trước (kèm X-quang, Xét nghiệm, Hermes, Chẩn đoán, Đơn thuốc) để phục vụ màn hình đối chiếu 2 bản song song.
3. **Frontend (React / MUI):**
   - **Lễ tân (`ReceptionWizard.tsx`):** Thêm gợi ý tự động chọn Khoa/Phòng theo nhóm bệnh/triệu chứng + hiển thị tên nhân viên tiếp đón.
   - **Bác sĩ (`DoctorConsultationPage` & `StudyDetailPage`):**
     - Nút nhận ca có ký rõ họ tên Bác sĩ.
     - Thanh **Lịch sử tái khám & Chế độ So sánh 2 bản song song (Trước $N-1, N-2\dots$ $\leftrightarrow$ Hiện tại $N$)** kèm nút kế thừa tiền sử/chẩn đoán/đơn thuốc.
     - Vòng lặp duyệt chỉ định bổ sung từ Hermes đẩy thẳng sang phòng XN/CĐHA.
   - **Phòng X-quang (`ImagingQueuePage`) & Phòng Xét nghiệm (`LabQueuePage`):**
     - Tách rõ bước **"Nhận ca (Ký tên nhận)"** $\rightarrow$ **"Thực hiện & Gửi kết quả (26 preset cho Lab / Chỉ chụp & tải ảnh DICOM cho Imaging — KHÔNG chạy AI)"** $\rightarrow$ **"Ký tên trả kết quả về phòng khám"**.
     - Gỡ nút tạo `Study` tự do và gỡ nút chạy AI khỏi luồng của `IMAGING_STAFF`; thu hồi quyền `jobs.write` khỏi `IMAGING_STAFF` (chỉ giữ cho `DOCTOR`).
   - **Nội trú (`InpatientPage`):** Hoàn thiện form tiếp nhận nhập viện (Khoa, Phòng, Giường trống, thông tin người nhà, chế độ chăm sóc, ký tên tiếp nhận).
   - **Khối hiển thị "Chuỗi Chữ ký & Họ tên Thực hiện"** trên chi tiết ca khám và báo cáo phát hành.
4. **Cập nhật Tài liệu & Kiểm thử:**
   - Thêm ADR mới (`ADR-0012`) theo đúng quy tắc `AGENTS.md`, viết kiểm thử tự động backend (`pytest`) và `typecheck`/`build` frontend.

---

> **Xác nhận trước khi triển khai:**  
> Mời bạn xem lại toàn bộ bản đặc tả trên. Nếu đã đúng ý hoặc muốn bổ sung/điều chỉnh chi tiết nào (ví dụ: tên các phòng khám, cách nhập chữ ký tay hay tự lấy từ tài khoản đăng nhập + cho xác nhận họ tên, hoặc có giữ lại một nút tạo ca nhanh cho chế độ demo hay không), hãy phản hồi để mình bắt đầu nâng cấp mã nguồn!
