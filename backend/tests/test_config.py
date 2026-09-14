import pytest
from pydantic import ValidationError

from app.core.config import Settings


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("http://localhost:5173", ["http://localhost:5173"]),
        ("http://localhost:5173, http://localhost:5174", ["http://localhost:5173", "http://localhost:5174"]),
        ('["http://localhost:5173"]', ["http://localhost:5173"]),
        ("", []),
    ],
)
def test_cors_origins_from_environment(
    monkeypatch: pytest.MonkeyPatch, value: str, expected: list[str]
) -> None:
    monkeypatch.setenv("CORS_ORIGINS", value)
    assert Settings().CORS_ORIGINS == expected


def test_cors_origins_rejects_non_string_items(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "[123]")
    with pytest.raises(ValidationError):
        Settings()
