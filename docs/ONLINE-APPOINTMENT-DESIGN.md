# Thiết kế Phân hệ Đặt lịch Khám Trực tuyến (Online Appointment Scheduling — Backlog Architecture)

> **Phạm vi tài liệu (`HIGH-01`):** Dự án MedVision hiện vận hành theo mô hình **Tiếp đón trực tiếp & Điều phối số thứ tự thời gian thực** (`POST /api/v1/reception/check-in` một chạm nguyên tử tại quầy tiếp đón). Khi mở rộng tính năng Đặt lịch khám hẹn trước từ cổng bệnh nhân (`PATIENT`), cần tuân thủ thiết kế bảng dữ liệu và chống đặt trùng khung giờ (`race condition`) dưới đây để bảo toàn ranh giới kiến trúc hiện tại.

## 1. Schema PostgreSQL chống Đặt trùng Khung giờ (Exclusion / Unique Constraint)

```sql
CREATE TABLE appointment_slots (
    id UUID PRIMARY KEY,
    doctor_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    room_id UUID NOT NULL REFERENCES rooms(id) ON DELETE RESTRICT,
    slot_date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    capacity INTEGER NOT NULL DEFAULT 1 CHECK (capacity >= 1 AND capacity <= 20),
    booked_count INTEGER NOT NULL DEFAULT 0 CHECK (booked_count >= 0 AND booked_count <= capacity),
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT ck_appointment_slot_window CHECK (end_time > start_time),
    CONSTRAINT uq_doctor_slot_window UNIQUE (doctor_id, slot_date, start_time)
);

CREATE TABLE appointments (
    id UUID PRIMARY KEY,
    code VARCHAR(30) NOT NULL UNIQUE,
    slot_id UUID NOT NULL REFERENCES appointment_slots(id) ON DELETE RESTRICT,
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE RESTRICT,
    encounter_id UUID NULL REFERENCES encounters(id) ON DELETE RESTRICT,
    reason_for_visit VARCHAR(1000) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'BOOKED'
        CHECK (status IN ('BOOKED', 'CONFIRMED', 'CHECKED_IN', 'CANCELLED', 'NO_SHOW')),
    idempotency_key VARCHAR(100) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

-- Chặn 1 bệnh nhân đặt trùng cùng 1 khung giờ đang hiệu lực
CREATE UNIQUE INDEX uq_appointments_active_patient_slot
    ON appointments (patient_id, slot_id)
    WHERE status IN ('BOOKED', 'CONFIRMED', 'CHECKED_IN');
```

## 2. Giao dịch Đặt lịch Chống Race Condition (`SELECT ... FOR UPDATE`)

1. Kiểm tra `idempotency_key` để chống bấm đúp nút **"Đặt lịch"**.
2. Khóa dòng khung giờ bằng `SELECT * FROM appointment_slots WHERE id = :slot_id FOR UPDATE`.
3. Kiểm tra `is_active = true` và `booked_count < capacity` (ràng buộc `CHECK (booked_count <= capacity)` tại tầng PostgreSQL đóng vai trò chốt chặn cuối cùng ngay cả khi có truy cập song song).
4. Tăng `booked_count = booked_count + 1`, chèn bản ghi `appointments` và `COMMIT` trong cùng một giao dịch.
5. Khi bệnh nhân đến viện check-in từ lịch hẹn trước: liên kết `appointments.encounter_id` vào luồng nguyên tử `POST /api/v1/reception/check-in` và chuyển trạng thái lịch hẹn sang `CHECKED_IN`.
