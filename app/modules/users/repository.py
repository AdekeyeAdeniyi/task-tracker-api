import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import User


class UserRepository:
    """
    A repository class for user-related database operations.
    Attributes:
        session (AsyncSession): The database session for managing transactions.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        """
        Retrieve a user by their ID.
        Args:
            user_id (uuid.UUID): The ID of the user to retrieve.
        Returns:
            User | None: The user if found, otherwise None.
        """
        result = await self.session.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        """
        Retrieve a user by their email.
        Args:
            email (str): The email of the user to retrieve.
        Returns:
            User | None: The user if found, otherwise None.
        """
        result = await self.session.execute(
            select(User).where(User.email == email)
        )

        return result.scalar_one_or_none()

    async def create(self, user_data: dict) -> User:
        """
        Create a new user in the database.
        Args:
            user_data (dict): A dictionary containing user data.
        Returns:
            User: The newly created user.
        """
        new_user = User(**user_data)

        self.session.add(new_user)
        await self.session.flush()
        await self.session.refresh(new_user)

        return new_user
