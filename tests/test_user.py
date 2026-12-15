
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.core.security import verify_password
from app.modules.users.repository import UserRepository

user_registration_data = {
    "email": "test@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "password": "StrongPassword123!",
}


def test_register_user(client: TestClient):
    response = client.post(
        "/users/register",
        json=user_registration_data,
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["email"] == user_registration_data["email"]
    assert response_data["first_name"] == user_registration_data["first_name"]
    assert response_data["last_name"] == user_registration_data["last_name"]

    assert "id" in response_data

    # Sensitive information must never appear in the response.
    assert "password" not in response_data
    assert "hashed_password" not in response_data


def test_register_user_stores_hashed_password(client, user_lookup):
    response = client.post(
        "/users/register",
        json=user_registration_data,
    )

    assert response.status_code == 201

    stored_user = user_lookup(user_registration_data["email"])

    assert stored_user is not None
    assert stored_user.hashed_password != user_registration_data["password"]
    assert verify_password(
        stored_user.id,
        user_registration_data["password"],
        stored_user.hashed_password,
    )


def test_register_user_duplicate_email(client: TestClient):
    # First registration should succeed.
    first_response = client.post(
        "/users/register",
        json=user_registration_data,
    )

    assert first_response.status_code == 201

    # Second registration with the same email should fail.
    duplicate_response = client.post(
        "/users/register",
        json=user_registration_data,
    )

    assert duplicate_response.status_code == 409
    assert duplicate_response.json()["detail"] == "Email already registered"


def test_register_user_invalid_email(client: TestClient):
    invalid_email_data = user_registration_data.copy()
    invalid_email_data["email"] = "invalid-email"

    response = client.post(
        "/users/register",
        json=invalid_email_data,
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        "email" in error["loc"]
        for error in errors
    )


def test_register_user_missing_fields(client: TestClient):
    missing_fields_data = {
        "email": "test@example.com",
    }

    response = client.post(
        "/users/register",
        json=missing_fields_data,
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    expected_fields = {"first_name", "last_name", "password"}

    missing_fields = {
        error["loc"][-1]
        for error in errors
    }

    assert expected_fields.issubset(missing_fields)


def test_register_user_weak_password(client: TestClient):
    weak_password_data = user_registration_data.copy()
    weak_password_data["password"] = "123"

    response = client.post(
        "/users/register",
        json=weak_password_data,
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        "password" in error["loc"]
        for error in errors
    )


def test_register_user_rolls_back_on_failure(client, user_lookup):
    original_create = UserRepository.create

    async def create_then_fail(repo, user_data):
        await original_create(repo, user_data)
        raise RuntimeError("Simulated failure after flush")

    with patch.object(
        UserRepository,
        "create",
        new=create_then_fail,
    ):
        response = client.post(
            "/users/register",
            json=user_registration_data,
        )

    assert response.status_code == 500
    assert user_lookup(user_registration_data["email"]) is None


def test_login_user_after_registration(client: TestClient):
    # Register the user first
    register_response = client.post(
        "/users/register",
        json=user_registration_data,
    )

    assert register_response.status_code == 201

    # Now attempt to log in with the registered user's credentials
    login_data = {
        "email": user_registration_data["email"],
        "password": user_registration_data["password"],
    }

    login_response = client.post(
        "/users/login",
        json=login_data,
    )

    assert login_response.status_code == 200

    response_data = login_response.json()

    assert "access_token" in response_data
    assert response_data["token_type"] == "bearer"
