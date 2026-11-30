"""Tests for login and authenticated endpoint access."""
from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException
from jose import jwt

from backend.core.config import get_settings
from backend.core.oauth2 import get_optional_current_user
from backend.database.database import get_db


def test_login_success(client, user_payload):
    """Verify valid credentials return a bearer token and the user's role."""

    # Register a user first
    register_response = client.post("/users", json=user_payload)

    assert register_response.status_code == 201

    # Login using the registered credentials
    response = client.post(
        "/login",
        data={
            "username": user_payload["user_email"],
            "password": user_payload["user_password"],
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["role"] == "citizen"
    assert data["access_token"] != ""

def test_login_wrong_password(client, user_payload):
    """Verify login rejects an incorrect password."""

    # Register user
    register_response = client.post("/users", json=user_payload)

    assert register_response.status_code == 201

    # Attempt login using wrong password
    response = client.post(
        "/login",
        data={
            "username": user_payload["user_email"],
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid credentials!"


def test_login_wrong_email(client, user_payload):
    """Verify login rejects an email that is not registered."""

    # Register user
    register_response = client.post("/users", json=user_payload)

    assert register_response.status_code == 201

    # Attempt login using wrong email
    response = client.post(
        "/login",
        data={
            "username": "Wrong@example",
            "password": user_payload["user_password"],
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid credentials!"


def test_access_protected_endpoint_without_token(client):
    """Verify protected incident endpoints reject requests without a token."""

    response = client.get("/incidents/my")

    assert response.status_code == 401

def test_access_protected_endpoint_with_token(client, user_payload):
    """Verify a valid bearer token grants access to the user's incident list."""

    # Register user
    register_response = client.post("/users", json=user_payload)

    assert register_response.status_code == 201

    # Login
    login_response = client.post(
        "/login",
        data={
            "username": user_payload["user_email"],
            "password": user_payload["user_password"],
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    # Access protected endpoint using token
    response = client.get(
        "/incidents/my",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 200
    assert response.json() == []

def test_token_without_user_id_is_rejected(client):
    """Verify a signed token without user_id cannot access protected endpoints."""

    settings = get_settings()

    token = jwt.encode(
        {"role": "citizen"},
        settings.secret_key,
        algorithm=settings.algorithm,
    )

    response = client.get(
        "/incidents/my",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired token"


def test_invalid_token_is_rejected(client):
    """Verify a malformed JWT cannot access protected endpoints."""

    response = client.get(
        "/incidents/my",
        headers={"Authorization": "Bearer invalid.token.value"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired token"


def test_token_for_nonexistent_user_is_rejected(client):
    """Verify a valid token for a nonexistent user is rejected."""

    settings = get_settings()

    token = jwt.encode(
        {"user_id": "999999"},
        settings.secret_key,
        algorithm=settings.algorithm,
    )

    response = client.get(
        "/incidents/my",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired token"

def test_expired_token_is_rejected(client):
    """Verify an expired JWT cannot access protected endpoints."""

    settings = get_settings()

    token = jwt.encode(
        {
            "user_id": "1",
            "exp": datetime.now(UTC) - timedelta(minutes=5),
        },
        settings.secret_key,
        algorithm=settings.algorithm,
    )

    response = client.get(
        "/incidents/my",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired token"


def test_optional_auth_reraises_non_401_exception(db_session):
    """Propagate authorization errors other than HTTP 401."""

    error = HTTPException(status_code=403, detail="Forbidden")

    with patch(
        "backend.core.oauth2.get_current_user",
        side_effect=error,
    ), pytest.raises(HTTPException) as exc_info:
        get_optional_current_user("some-token", db_session)

    assert exc_info.value.status_code == 403
    assert exc_info.value.detail == "Forbidden"

def test_database_pass_property():
    """Expose the configured database password through its alias property."""
    settings = get_settings()

    assert settings.database_pass == settings.database_password

def test_optional_auth_returns_none_for_401(db_session):
    """Return no user when optional authentication receives HTTP 401."""
    error = HTTPException(status_code=401, detail="Invalid token")

    with patch(
        "backend.core.oauth2.get_current_user",
        side_effect=error,
    ):
        result = get_optional_current_user("some-token", db_session)

    assert result is None


def test_get_db_closes_session():
    """Close the database session when its dependency generator ends."""
    mock_db = MagicMock()

    with patch(
        "backend.database.database.SessionLocal",
        return_value=mock_db,
    ):
        db_generator = get_db()

        db = next(db_generator)

        assert db is mock_db

        db_generator.close()

        mock_db.close.assert_called_once()
