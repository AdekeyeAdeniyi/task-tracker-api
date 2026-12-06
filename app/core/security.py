import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import (
    InvalidHashError,
    VerificationError,
    VerifyMismatchError,
)
from fastapi import HTTPException, status
from fastapi.concurrency import run_in_threadpool

from app.core.config import settings

logger = logging.getLogger(__name__)
ph = PasswordHasher()


async def hash_password(password: str) -> str:
    """Offloads CPU-bound hashing to a thread pool."""
    return await run_in_threadpool(ph.hash, password)


def verify_password(user_id: str, plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain password against a hashed password.
    Args:
        user_id (str): The ID of the user for logging purposes.
        plain_password (str): The plain password to verify.
        hashed_password (str): The hashed password to compare against.
    Returns:
        bool: True if the password matches, False otherwise.
    Raises:
        InvalidHashError: If the hashed password is malformed or corrupted.
        VerificationError: If there is a low-level library/OS failure during verification.
    """
    try:
        return ph.verify(hashed_password, plain_password)
    except VerifyMismatchError:
        return False
    except InvalidHashError:
        # Malformed/corrupted hash in storage; log safely without exposing the full hash
        hash_prefix = hashed_password[:15] if hashed_password else "<empty>"
        logger.error(
            "Corrupted password hash encountered for user_id=%s (prefix=%r)",
            user_id,
            hash_prefix,
        )
        raise
    except VerificationError:
        # Low-level library/OS failure (e.g., memory allocation failure); propagate
        logger.exception("Argon2 verification failure for user_id=%s", user_id)

        raise


def create_access_token(user_id: uuid.UUID) -> str:
    """
    Create a JWT access token for a given user ID.
    Args:
        user_id (uuid.UUID): The ID of the user for whom to create the token.
    Returns:
        str: The generated JWT access token.
    """
    now = datetime.now(UTC)
    expires_delta = timedelta(
        minutes=settings.access_token_expire_minutes
    )
    expire = now + expires_delta

    to_encode = {
        "sub": str(user_id),
        "iat": now,
        "exp": expire,
    }

    encoded_jwt = jwt.encode(
        to_encode,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    return encoded_jwt


def decode_access_token(token: str) -> [dict, Any]:
    """
    Decode a JWT access token and return its payload.
    Args:
        token (str): The JWT access token to decode.
    Returns:
        dict: The decoded payload of the JWT token.
    """
    try:
        decoded_token = jwt.decode(
            token,
            settings.jwt_secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
        )
        return decoded_token
    except jwt.ExpiredSignatureError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
        ) from e

    except jwt.InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        ) from e
