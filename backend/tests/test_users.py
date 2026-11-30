"""Tests for user registration and request validation."""

from backend.core.oauth2 import create_access_token
from backend.models import models
from backend.schemas.user_sch import UserRole


def test_create_user(client , user_payload):
    """Verify registration returns a citizen profile without its password."""

    response = client.post("/users", json=user_payload)

    assert response.status_code == 201

    data = response.json()

    assert data["user_email"] == user_payload["user_email"]
    assert data["user_role"] == "citizen"
    assert "user_id" in data
    assert "created_at" in data
    assert "user_password" not in data

def test_duplicate_user_registration(client , user_payload):
    """Verify registering an existing email returns a conflict response."""

    first_response = client.post("/users", json=user_payload)

    assert first_response.status_code == 201

    second_response = client.post("/users", json=user_payload)

    assert second_response.status_code == 409
    assert second_response.json()["detail"] == (
        "An account with this email already exists."
    )

def test_registration_invalid_email(client, user_payload):
    """Verify registration rejects an invalid email address."""

    payload = user_payload.copy()
    payload["user_email"] = "not-an-email"

    response = client.post("/users", json=payload)

    assert response.status_code == 422


def test_citizen_cannot_access_admin_user_lookup(client, user_payload):
    """Verify a citizen cannot access the admin-only user lookup endpoint."""

    # Register a citizen
    register_response = client.post("/users", json=user_payload)
    assert register_response.status_code == 201

    # Login as the citizen
    login_response = client.post(
        "/login",
        data={
            "username": user_payload["user_email"],
            "password": user_payload["user_password"],
        },
    )
    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    # Try accessing the admin-only endpoint
    response = client.get(
        "/users/1",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You do not have permission to perform this action."
    )


def test_admin_can_access_user_lookup(client, db_session, user_payload):
    """Verify an administrator can access the admin-only user lookup."""

    # Register a citizen whose profile the admin will look up
    register_response = client.post("/users", json=user_payload)
    assert register_response.status_code == 201

    citizen = (
        db_session.query(models.User)
        .filter(models.User.user_email == user_payload["user_email"])
        .first()
    )

    # Create an administrator directly in the test database
    admin = models.User(
        user_fullname="Test Admin",
        user_phoneno="+919876543211",
        user_email="admin_test@example.com",
        user_password="AdminPassword123!",
        user_role=UserRole.ADMIN,
    )

    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)

    # Generate a valid token for the administrator
    token = create_access_token({"user_id": str(admin.user_id)})

    # Access the citizen's profile as an administrator
    response = client.get(
        f"/users/{citizen.user_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["user_email"] == user_payload["user_email"]

def test_admin_get_nonexistent_user_returns_404(client, db_session):
    """Return HTTP 404 when an administrator requests a missing user."""
    admin = models.User(
        user_fullname="Test Admin",
        user_phoneno="+919876543211",
        user_email="admin_test@example.com",
        user_password="hashed_password",
        user_role=UserRole.ADMIN,
    )

    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)

    token = create_access_token({"user_id": str(admin.user_id)})

    response = client.get(
        "/users/999999",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404
    assert "doesnt't exist" in response.json()["detail"]
