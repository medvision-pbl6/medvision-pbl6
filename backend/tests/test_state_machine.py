from uuid import uuid4

import pytest

from app.core.errors import DomainError
from app.modules.studies.models import Study
from app.modules.studies.state_machine import TRANSITIONS, transition


def test_release_cannot_skip_doctor_signoff() -> None:
    study = Study(id=uuid4(), status="AI_COMPLETED", version=1)
    with pytest.raises(DomainError, match="Cannot transition"):
        transition(None, study, "RELEASED", None)  # type: ignore[arg-type]
    assert study.status == "AI_COMPLETED"


def test_terminal_archive() -> None:
    assert TRANSITIONS["ARCHIVED"] == set()
