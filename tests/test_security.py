import uuid
from datetime import UTC, datetime

import jwt
import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


@pytest.mark.asyncio
async def test_verify_password_with_correct_password():
    plain_password = "Password1234"
    hashed_result = await hash_password(password=plain_password)

    is_valid = verify_password(
        user_id="test-user-123",
        plain_password=plain_password,
        hashed_password=hashed_result,
    )

    assert is_valid is True


@pytest.mark.asyncio
async def test_verify_password_with_incorrect_password():
    plain_password = "Password1234"
    hashed_result = await hash_password(password=plain_password)

    is_valid = verify_password(
        user_id="test-user-123",
        plain_password=f"{plain_password}false",
        hashed_password=hashed_result,
    )

    assert is_valid is False


@pytest.mark.asyncio
async def test_hash_password_generates_unique_hashes():
    plain_password_v1 = "Password1234"
    plain_password_v2 = "Password1234"
    hashed_result_v1 = await hash_password(password=plain_password_v1)
    hashed_result_v2 = await hash_password(password=plain_password_v2)

    assert hashed_result_v1 != hashed_result_v2


def test_create_access_token():
    user_id = uuid.uuid4()
    token = create_access_token(user_id=user_id)

    decoded_token = jwt.decode(token, settings.jwt_secret_key.get_secret_value(
    ), algorithms=[settings.jwt_algorithm])

    assert token is not None
    assert decoded_token["sub"] == str(user_id)
    assert decoded_token["exp"] > decoded_token["iat"]
    assert decoded_token["exp"] > datetime.now(UTC).timestamp()


def test_decode_access_token():
    user_id = uuid.uuid4()
    token = create_access_token(user_id=user_id)

    decoded_token = decode_access_token(token)

    assert decoded_token["sub"] == str(user_id)
    assert decoded_token["exp"] > decoded_token["iat"]
    assert decoded_token["exp"] > datetime.now(UTC).timestamp()


def test_decode_access_token_with_expired_token():
    user_id = uuid.uuid4()
    expired_token = create_access_token(user_id=user_id)

    decoded_token = jwt.decode(
        expired_token,
        settings.jwt_secret_key.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
        options={"verify_exp": False},
    )
    decoded_token["exp"] = datetime.now(
        UTC).timestamp() - 10

    expired_token = jwt.encode(
        decoded_token,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(HTTPException) as exc_info:
        decode_access_token(expired_token)

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Token has expired"


def test_tampered_token():
    user_id = uuid.uuid4()
    token = create_access_token(user_id=user_id)

    header, payload, signature = token.split(".")
    tampered_token = f"{header}.{payload}tampered.{signature}"

    with pytest.raises(HTTPException) as exc_info:
        decode_access_token(tampered_token)

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Invalid token"
