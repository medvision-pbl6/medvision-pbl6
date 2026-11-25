"""Educational E2 workup candidates. No disease diagnosis or automatic order."""

from __future__ import annotations

from hermes.app.e2_demo_input import E2DemoInput

TEST_CODES = ("CBC", "CRP", "SPUTUM_CULTURE", "ABG", "CHEST_CT")
TEST_LABELS = {
    "CBC": "Công thức máu",
    "CRP": "CRP",
    "SPUTUM_CULTURE": "Cấy đờm",
    "ABG": "Khí máu động mạch",
    "CHEST_CT": "CT ngực",
}
TEST_REASONS = {
    "CBC": "Đánh giá số lượng bạch cầu (WBC) và Neutrophil để xác định đáp ứng nhiễm trùng cấp.",
    "CRP": "Định lượng protein phản ứng C để đo mức độ hoạt động viêm của tổn thương thâm nhiễm.",
    "SPUTUM_CULTURE": "Nhuộm soi vi sinh và cấy đờm tìm tác nhân vi khuẩn gây bệnh, loại trừ lao phổi (AFB).",
    "ABG": "Khí máu động mạch đánh giá trao đổi khí và phát hiện sớm suy hô hấp.",
    "CHEST_CT": "Chụp cắt lớp vi tính HRCT khảo sát chi tiết cấu trúc tổn thương mờ phổi.",
}


def propose(demo: E2DemoInput) -> dict[str, object]:
    """Flag score ambiguity only; test options are examples for doctor review.

    The E2 scores are not calibrated disease probabilities. A five-point
    margin is a demo UI trigger, not a clinical threshold or test indication.
    """
    near = [finding.class_id for finding in demo.findings
            if abs(finding.score - finding.threshold) <= 0.05]
    nonspecific = [finding.class_id for finding in demo.findings
                   if finding.name in {"Infiltration", "Lung Opacity", "Consolidation"}
                   and finding.decision == "POSITIVE"]
    trigger = bool(near or nonspecific)
    return {
        "profile": "EDUCATIONAL_RULE_BASED_V1",
        "uncertainty": "REVIEW_REQUIRED" if trigger else "NO_WORKUP_TRIGGER",
        "near_threshold_class_ids": near,
        "nonspecific_positive_class_ids": nonspecific,
        "candidates": ([{"code": code, "label": TEST_LABELS[code],
                         "reason": TEST_REASONS[code]}
                        for code in TEST_CODES] if trigger else []),
        "clinical_use_allowed": False,
    }
