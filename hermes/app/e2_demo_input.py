"""Narrow, identifier-free input for the local synthetic E2 Hermes demonstration."""

from __future__ import annotations

import hashlib
import json
import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.integrations.canonical_v1 import CANONICAL_CLASSES


E2_CHECKPOINT = "cdbf31bec73904c334f39dd1bac3cd850cc1f3f43dc8a278b659109db12a804a"
E2_VERSION = "v4-e2-beta099-best-epoch-11"
MARKER = "SYNTHETIC_E2_DEMO_ONLY"
WORKUP_CODES = frozenset({"CBC", "CRP", "SPUTUM_CULTURE", "ABG", "CHEST_CT"})


class DemoWorkupResult(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    code: Literal["CBC", "CRP", "SPUTUM_CULTURE", "ABG", "CHEST_CT"]
    result: Literal["NORMAL", "ABNORMAL", "INCONCLUSIVE"]


class DemoFinding(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)

    class_id: int = Field(ge=0, le=13)
    name: str
    score: float = Field(ge=0, le=1)
    threshold: float = Field(ge=0, le=1)
    decision: Literal["POSITIVE", "NEGATIVE"]

    @model_validator(mode="after")
    def consistent(self) -> DemoFinding:
        if (self.name != CANONICAL_CLASSES[self.class_id]
                or not math.isfinite(self.score) or not math.isfinite(self.threshold)
                or self.decision != ("POSITIVE" if self.score >= self.threshold else "NEGATIVE")):
            raise ValueError("E2_DEMO_FINDING_INVALID")
        return self


class E2DemoInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)

    kind: Literal["SYNTHETIC_E2_DEMO"]
    marker: Literal["SYNTHETIC_E2_DEMO_ONLY"]
    model_version: Literal["v4-e2-beta099-best-epoch-11"]
    checkpoint_sha256: Literal["cdbf31bec73904c334f39dd1bac3cd850cc1f3f43dc8a278b659109db12a804a"]
    findings: list[DemoFinding] = Field(min_length=14, max_length=14)
    round_number: Literal[1, 2] = 1
    prior_input_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    workup_results: list[DemoWorkupResult] = Field(default_factory=list, max_length=5)

    @model_validator(mode="after")
    def exact_classes(self) -> E2DemoInput:
        if [finding.class_id for finding in self.findings] != list(range(14)):
            raise ValueError("E2_DEMO_CLASSES_INVALID")
        if self.round_number == 1 and (self.prior_input_sha256 is not None or self.workup_results):
            raise ValueError("E2_DEMO_ROUND_INVALID")
        if self.round_number == 2 and (self.prior_input_sha256 is None or not self.workup_results
                or len({item.code for item in self.workup_results}) != len(self.workup_results)):
            raise ValueError("E2_DEMO_WORKUP_INVALID")
        return self

    def digest(self) -> str:
        raw = json.dumps(self.model_dump(mode="json", exclude_defaults=True), sort_keys=True, separators=(",", ":"),
                         ensure_ascii=False, allow_nan=False).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def prompt(self) -> str:
        decisions = [
            {"class_id": finding.class_id, "name": finding.name,
             "score": finding.score, "threshold": finding.threshold,
             "decision": finding.decision}
            for finding in self.findings
        ]
        if self.round_number == 2:
            results_str = json.dumps([item.model_dump() for item in self.workup_results],
                                     separators=(",", ":"), ensure_ascii=False)
            stage = (
                f"Lượt 2: Tái đánh giá tổng hợp đa bằng chứng. Kết quả cận lâm sàng bác sĩ cung cấp: {results_str}. "
                f"Mã bằng chứng lượt 1: {self.prior_input_sha256}. "
                "Hãy tổng hợp đối chiếu giữa tổn thương X-quang và kết quả cận lâm sàng này để đưa ra: "
                "• Tương quan bệnh lý (hình ảnh kết hợp xét nghiệm). "
                "• Định hướng chẩn đoán củng cố rõ ràng (ví dụ: củng cố viêm phổi thùy do vi khuẩn khi chỉ dấu viêm bất thường). "
                "• Khuyến nghị điều trị/theo dõi cho bác sĩ. "
                "Trình bày rõ ràng theo các gạch đầu dòng (•), viết bằng tiếng Việt y khoa súc tích, tối đa 750 ký tự."
            )
        else:
            stage = (
                "Lượt 1: Sàng lọc và phân tích ban đầu. Hãy phân tích rõ ràng: "
                "• Nhận định tổn thương: Nêu rõ lý do nhận định các nhãn POSITIVE (như Infiltration, Lung Opacity) và nhãn mấp mé ngưỡng (như Pleural Effusion). "
                "• Định hướng lâm sàng nghi ngờ: Gợi ý hội chứng bệnh lý phù hợp (ví dụ hội chứng thâm nhiễm/đông đặc, nghi ngờ viêm phổi hoặc nguyên nhân khác). "
                "• Lý do cần chỉ định cận lâm sàng: Giải thích vì sao hình ảnh X-quang đơn thuần chưa đủ để kết luận và cần làm thêm các xét nghiệm máu/vi sinh. "
                "Trình bày rõ ràng theo các gạch đầu dòng (•), viết bằng tiếng Việt y khoa súc tích, tối đa 750 ký tự."
            )
        return (
            f"{MARKER}. Dữ liệu 14 kết quả mô hình E2 từ ca chụp X-quang phổi demo học tập. "
            "RÀNG BUỘC SANDBOX CÔ LẬP: Trên đĩa chỉ mount DUY NHẤT 1 tệp là "
            "references/NO_FINDING_POLICY.md thuộc skill medvision-evidence-fusion "
            "(KHÔNG tồn tại medvision-safety-check, medvision-disease-analysis, "
            "NO_FINDING_EVIDENCE.md hay NO_FINDING_REFERENCES.md). "
            "Ảnh X-quang DICOM gốc đã được tải lên hệ thống, đã được mô hình AI Vision E2 phân tích cục bộ "
            "thành 14 điểm số dưới đây và đang hiển thị cùng bản đồ nhiệt Grad-CAM trên Viewer của bác sĩ "
            "(vì vậy KHÔNG viết 'thiếu ảnh gốc' hay 'chưa có ảnh gốc', mà nhắc bác sĩ đối chiếu vùng tổn thương trên Viewer/Grad-CAM). "
            "Chỉ gọi ĐÚNG 1 LẦN skill_view với tham số chính xác "
            '{"name":"medvision-evidence-fusion","file_path":"references/NO_FINDING_POLICY.md"}. '
            + stage + " "
            "Bước 1: Gọi đúng 1 tool call skill_view duy nhất cho references/NO_FINDING_POLICY.md. "
            "Bước 2: Sau khi nhận kết quả công cụ, trả về DUY NHẤT JSON thuần có đúng 2 khóa "
            '{"status":"ok","message":"<nội dung phân tích tiếng Việt trên>"}. '
            f"Digest đầu vào: {self.digest()}. Kết quả mô hình: "
            + json.dumps(decisions, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
        )
