from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password
from app.infrastructure.database.session import DbSession

from .models import User
from .repository import UserRepository
from .schemas import UserCreate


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
