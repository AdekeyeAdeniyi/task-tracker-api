from fastapi import HTTPException, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.exc import IntegrityError

from app.core.security import create_access_token, hash_password, verify_password
from app.infrastructure.database.session import DbSession

from .models import User
from .repository import UserRepository
from .schemas import TokenResponse, UserCreate, UserLogin


class UserService:
    """ 
    A service class for user-related operations. 
    Attributes:
        user_repo (UserRepository): The user repository for database operations.
        session (DbSession): The database session for managing transactions.
    """

    def __init__(self, user_repo: UserRepository, session: DbSession):
        self.user_repo = user_repo
        self.session = session

    async def register_user(self, user_data: UserCreate) -> User:
        """ 
        Register a new user. 
        Args:
            user_data (UserCreate): The user data for registration.
        Returns:
            User: The newly created user.
        Raises:
            HTTPException: If the email is already registered or if there is a database integrity error.
        """
        try:
            # 1. Must await async repository calls
            existing_user = await self.user_repo.get_by_email(email=user_data.email)

            if existing_user:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Email already registered",
                )

            hashed_password = await hash_password(password=user_data.password)

            new_user = await self.user_repo.create({
                **user_data.model_dump(exclude={"password"}),
                "hashed_password": hashed_password,
            })

            await self.session.commit()

            return new_user

        except IntegrityError as e:
            await self.session.rollback()

            if getattr(e.orig, "constraint_name", None) == "ix_users_email":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Email already registered",
                ) from e

            raise

        except Exception as e:
            await self.session.rollback()

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An unexpected error occurred during user registration.",
            ) from e

    async def login(self, credentials: UserLogin) -> TokenResponse:
        """
        Authenticate a user and generate an access token.
        Args:
            credentials (UserLogin): The user's login credentials.
        Returns:
            TokenResponse: The access token and token type.
        Raises:
            HTTPException: If the credentials are invalid or if there is an unexpected error.
        """
        try:
            user = await self.user_repo.get_by_email(email=credentials.email)

            if not user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid email or password",
                )

            password_valid = await run_in_threadpool(
                verify_password,
                user.id,
                credentials.password,
                user.hashed_password,
            )

            if not password_valid:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid email or password",
                )

            if not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid email or password",
                    headers={"WWW-Authenticate": "Bearer"},
                )

            access_token = create_access_token(user_id=user.id)

            return TokenResponse(access_token=access_token)

        except HTTPException:
            raise

        except Exception as e:
            print(f"Unexpected error during login: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An unexpected error occurred during login.",
            ) from e
