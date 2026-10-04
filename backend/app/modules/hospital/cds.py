from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Suggestion:
    condition: str
    support_level: str
    supporting_evidence: str
    missing_evidence: str
    suggested_tests: str


class ClinicalDecisionSupportClient(Protocol):
    name: str
    version: str
    limitations: str

    async def suggest(self, *, organ_system: str, symptoms: str, examination: str) -> list[Suggestion]: ...


class DevelopmentMockClinicalDecisionSupport:
    name = "development-mock"
    version = "rules-v1"
    limitations = (
        "GỢI Ý PHÁT TRIỂN / DEVELOPMENT MOCK. Không phải xác suất bệnh, "
        "không được dùng thay cho đánh giá của bác sĩ."
    )

    async def suggest(self, *, organ_system: str, symptoms: str, examination: str) -> list[Suggestion]:
        label = {
            "RESPIRATORY": "Bệnh lý hô hấp cần phân biệt",
            "CARDIOVASCULAR": "Bệnh lý tim mạch cần phân biệt",
            "GASTROINTESTINAL": "Bệnh lý tiêu hóa cần phân biệt",
            "RENAL": "Bệnh lý thận-tiết niệu cần phân biệt",
            "NEUROLOGICAL": "Bệnh lý thần kinh cần phân biệt",
            "MUSCULOSKELETAL": "Bệnh lý cơ-xương-khớp cần phân biệt",
        }.get(organ_system, "Nguyên nhân toàn thân cần phân biệt")
        return [Suggestion(
            condition=label,
            support_level="UNASSESSED",
            supporting_evidence=f"Triệu chứng đã nhập: {symptoms[:500] or 'chưa có'}",
            missing_evidence="Cần bác sĩ đánh giá bệnh sử, khám và dữ liệu cận lâm sàng phù hợp.",
            suggested_tests={"RESPIRATORY": "CBC; CXR", "CARDIOVASCULAR": "CBC; GLU; CXR", "GASTROINTESTINAL": "CBC; GLU", "RENAL": "CBC; GLU"}.get(organ_system, "CBC"),
        )]


def clinical_decision_support_client() -> ClinicalDecisionSupportClient:
    return DevelopmentMockClinicalDecisionSupport()
