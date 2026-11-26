"""Idempotent development hospital structure and service catalog seed."""
import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.base import Base
from app.db.session import AsyncSessionLocal
from app.modules.hospital.models import (
    Bed,
    ClinicalSystemCatalog,
    Department,
    Floor,
    Room,
    ServiceCatalog,
)

DEPARTMENTS = (
    ("GENERAL", "Khoa Khám bệnh Đa khoa", "Outpatient", "CLINICAL"),
    ("RESPIRATORY", "Khoa Nội Hô hấp", "Respiratory Medicine", "CLINICAL"),
    ("CARDIOLOGY", "Khoa Nội Tim mạch", "Cardiology", "CLINICAL"),
    ("LAB", "Khoa Xét nghiệm", "Laboratory", "DIAGNOSTIC"),
    ("IMAGING", "Khoa Chẩn đoán hình ảnh", "Imaging", "DIAGNOSTIC"),
    ("PHARMACY", "Nhà thuốc", "Pharmacy", "SUPPORT"),
    ("BILLING", "Thu ngân", "Billing", "SUPPORT"),
    ("INPATIENT", "Khoa Nội trú", "Inpatient", "INPATIENT"),
)


async def one[ModelT: Base](db: AsyncSession, model: type[ModelT], key: str, value: str, **values) -> ModelT:
    row = await db.scalar(select(model).where(getattr(model, key) == value))
    if row is None:
        row = model(**{key: value}, **values)
        db.add(row)
        await db.flush()
    return row


async def seed(db: AsyncSession) -> None:
    if settings.APP_ENV != "development":
        raise ValueError("Hospital demo catalog can only be seeded in development")
    floor_1 = await one(db, Floor, "code", "F1", name="Tầng 1", sort_order=1)
    floor_2 = await one(db, Floor, "code", "F2", name="Tầng 2", sort_order=2)
    departments = {}
    for code, vi, en, kind in DEPARTMENTS:
        departments[code] = await one(db, Department, "code", code, name_vi=vi, name_en=en, kind=kind)
    room_specs = (
        ("K01", "Phòng khám Đa khoa 01", "GENERAL", floor_1, "CONSULTATION"),
        ("K02", "Phòng khám Đa khoa 02", "GENERAL", floor_1, "CONSULTATION"),
        ("K03", "Phòng khám Cấp cứu - Sàng lọc", "GENERAL", floor_1, "CONSULTATION"),
        ("HH01", "Phòng khám Hô hấp 01", "RESPIRATORY", floor_1, "CONSULTATION"),
        ("HH02", "Phòng khám Hô hấp 02", "RESPIRATORY", floor_1, "CONSULTATION"),
        ("TM01", "Phòng khám Tim mạch 01", "CARDIOLOGY", floor_1, "CONSULTATION"),
        ("XN01", "Phòng lấy mẫu & Huyết học", "LAB", floor_1, "LAB"),
        ("XN02", "Phòng Sinh hóa - Vi sinh", "LAB", floor_1, "LAB"),
        ("CĐHA01", "Phòng X-quang kỹ thuật số", "IMAGING", floor_1, "IMAGING"),
        ("CĐHA02", "Phòng Chụp CT Scanner", "IMAGING", floor_1, "IMAGING"),
        ("TN01", "Quầy thu ngân", "BILLING", floor_1, "BILLING"),
        ("NT01", "Quầy cấp thuốc", "PHARMACY", floor_1, "PHARMACY"),
        ("NT-A", "Phòng nội trú A", "INPATIENT", floor_2, "WARD"),
        ("NT-B", "Phòng nội trú Hô hấp B", "INPATIENT", floor_2, "WARD"),
    )
    rooms = {}
    for code, name, department_code, floor, room_type in room_specs:
        room = await db.scalar(select(Room).where(
            Room.department_id == departments[department_code].id, Room.code == code))
        if room is None:
            room = Room(department_id=departments[department_code].id, floor_id=floor.id,
                        code=code, name=name, room_type=room_type)
            db.add(room)
            await db.flush()
        rooms[code] = room
    for code in ("A-01", "A-02", "A-03"):
        if not await db.scalar(select(Bed).where(Bed.room_id == rooms["NT-A"].id, Bed.code == code)):
            db.add(Bed(room_id=rooms["NT-A"].id, code=code))
    services = (
        ("CBC", "Tổng phân tích tế bào máu", "Complete blood count", "LAB", "XN01", "G/L", 90000),
        ("CRP", "Định lượng CRP (Protein phản ứng C)", "C-reactive protein", "LAB", "XN02", "mg/L", 110000),
        ("SPUTUM_CULTURE", "Nhuộm soi và cấy đờm vi sinh", "Sputum culture", "LAB", "XN02", "", 220000),
        ("ABG", "Khí máu động mạch", "Arterial blood gas", "LAB", "XN01", "mmHg", 180000),
        ("GLU", "Đường huyết", "Blood glucose", "LAB", "XN01", "mmol/L", 50000),
        ("CXR", "X-quang ngực thẳng", "Chest X-ray", "IMAGING", "CĐHA01", "", 180000),
        ("CHEST_CT", "Chụp CT lồng ngực độ phân giải cao", "Chest CT", "IMAGING", "CĐHA02", "", 950000),
    )
    for code, vi, en, category, room_code, unit, price in services:
        await one(db, ServiceCatalog, "code", code, name_vi=vi, name_en=en,
                  category=category, default_department_id=rooms[room_code].department_id,
                  default_room_id=rooms[room_code].id, unit=unit, price=price)
    for code, vi, en in (
        ("RESPIRATORY", "Hô hấp", "Respiratory"),
        ("CARDIOVASCULAR", "Tim mạch", "Cardiovascular"),
        ("GASTROINTESTINAL", "Tiêu hóa", "Gastrointestinal"),
        ("RENAL", "Thận - tiết niệu", "Renal"),
        ("NEUROLOGICAL", "Thần kinh", "Neurological"),
        ("MUSCULOSKELETAL", "Cơ xương khớp", "Musculoskeletal"),
        ("OTHER", "Khác", "Other"),
    ):
        await one(db, ClinicalSystemCatalog, "code", code, name_vi=vi, name_en=en)
    await db.commit()


async def main() -> None:
    async with AsyncSessionLocal() as db:
        await seed(db)
    print("Development hospital catalog seeded.")


if __name__ == "__main__":
    asyncio.run(main())
