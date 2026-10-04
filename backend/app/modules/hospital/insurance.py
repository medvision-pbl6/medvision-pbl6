"""Insurance adapter boundary; no national service is implied by the manual adapter."""
from dataclasses import dataclass
from datetime import date
from typing import Protocol

from app.core.errors import DomainError
from app.modules.hospital.models import InsurancePolicy


@dataclass(frozen=True)
class InsuranceCheck:
    verified: bool
    source: str
    message: str


class InsuranceAdapter(Protocol):
    async def verify(self, policy: InsurancePolicy, on_date: date) -> InsuranceCheck: ...


class ManualInsuranceAdapter:
    async def verify(self, policy: InsurancePolicy, on_date: date) -> InsuranceCheck:
        valid = policy.is_active
        valid = valid and (policy.valid_from is None or policy.valid_from <= on_date)
        valid = valid and (policy.valid_to is None or policy.valid_to >= on_date)
        return InsuranceCheck(
            verified=valid,
            source="MANUAL",
            message="Thông tin bảo hiểm do nhân viên tiếp đón nhập và đối chiếu thủ công.",
        )


class GovernmentInsuranceAdapter:
    async def verify(self, policy: InsurancePolicy, on_date: date) -> InsuranceCheck:
        raise DomainError(
            "GOVERNMENT_INSURANCE_NOT_CONFIGURED",
            "Chưa cấu hình API BHYT được cơ quan có thẩm quyền cấp phép",
            503,
        )


def insurance_adapter(provider: str) -> InsuranceAdapter:
    if provider.upper() in {"MANUAL", "BHYT"}:
        return ManualInsuranceAdapter()
    if provider.upper() == "GOVERNMENT":
        return GovernmentInsuranceAdapter()
    raise DomainError("UNSUPPORTED_INSURANCE_PROVIDER", "Nhà cung cấp bảo hiểm chưa được hỗ trợ", 422)
