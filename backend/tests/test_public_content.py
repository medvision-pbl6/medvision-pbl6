from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from tests.conftest import login


def post_payload(slug: str, *, kind: str = "NEWS", expires_at: str | None = None) -> dict:
    return {
        "slug": slug,
        "kind": kind,
        "title_vi": "Thông tin kiểm thử",
        "title_en": "Test information",
        "summary_vi": "Tóm tắt công khai",
        "summary_en": "Public summary",
        "body_vi": "Nội dung công khai không chứa dữ liệu người bệnh.",
        "body_en": "Public content contains no patient data.",
        "priority": "NORMAL",
        "expires_at": expires_at,
    }


def test_public_profile_and_post_publication_lifecycle(client: TestClient) -> None:
    admin = login(client, "admin")
    profile = client.put("/api/v1/admin/public-content/profile", headers=admin, json={
        "name_vi": "Bệnh viện kiểm thử",
        "name_en": "Test Hospital",
        "summary_vi": "Thông tin đã được quản trị viên xác nhận.",
        "summary_en": "Administrator-approved information.",
        "address": "Địa chỉ kiểm thử",
        "phone": "0123456789",
        "email": "public@example.com",
        "opening_hours_vi": "Thứ Hai đến Thứ Sáu",
        "opening_hours_en": "Monday to Friday",
    })
    assert profile.status_code == 200

    created = client.post(
        "/api/v1/admin/public-content/posts", headers=admin,
        json=post_payload("tin-kiem-thu-public-content"),
    )
    assert created.status_code == 201
    row = created.json()
    assert row["status"] == "DRAFT"

    public = client.get("/api/v1/public/content")
    assert public.status_code == 200
    assert public.json()["profile"]["name_vi"] == "Bệnh viện kiểm thử"
    assert "updated_by" not in public.text
    assert "created_by" not in public.text
    assert row["slug"] not in {item["slug"] for item in public.json()["posts"]}
    assert "patient" not in public.text.lower()

    staff = login(client, "staff")
    forbidden = client.post(
        f"/api/v1/admin/public-content/posts/{row['id']}/publish", headers=staff,
    )
    assert forbidden.status_code == 403

    published = client.post(
        f"/api/v1/admin/public-content/posts/{row['id']}/publish", headers=admin,
    )
    assert published.status_code == 200
    assert published.json()["status"] == "PUBLISHED"
    assert client.get(f"/api/v1/public/posts/{row['slug']}").status_code == 200

    updated_payload = post_payload(row["slug"])
    updated_payload["title_vi"] = "Nội dung đã cập nhật"
    updated = client.put(
        f"/api/v1/admin/public-content/posts/{row['id']}", headers=admin,
        json=updated_payload,
    )
    assert updated.status_code == 200
    assert client.get(f"/api/v1/public/posts/{row['slug']}").json()["title_vi"] == "Nội dung đã cập nhật"

    assert client.post(
        f"/api/v1/admin/public-content/posts/{row['id']}/unpublish", headers=admin,
    ).status_code == 200
    assert client.get(f"/api/v1/public/posts/{row['slug']}").status_code == 404


def test_expiry_and_plain_text_validation(client: TestClient) -> None:
    admin = login(client, "admin")
    future = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    payload = post_payload("thong-bao-het-han-kiem-thu", kind="ANNOUNCEMENT", expires_at=future)
    created = client.post("/api/v1/admin/public-content/posts", headers=admin, json=payload)
    assert created.status_code == 201
    post_id = created.json()["id"]
    assert client.post(f"/api/v1/admin/public-content/posts/{post_id}/publish", headers=admin).status_code == 200

    payload["expires_at"] = (datetime.now(UTC) - timedelta(minutes=1)).isoformat()
    assert client.put(
        f"/api/v1/admin/public-content/posts/{post_id}", headers=admin, json=payload,
    ).status_code == 200
    public = client.get("/api/v1/public/content").json()
    assert payload["slug"] not in {item["slug"] for item in public["posts"]}

    unsafe = post_payload("unsafe-script-content")
    unsafe["body_vi"] = "<script>alert('x')</script>"
    response = client.post("/api/v1/admin/public-content/posts", headers=admin, json=unsafe)
    assert response.status_code == 422
