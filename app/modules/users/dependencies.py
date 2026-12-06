
from app.infrastructure.database.session import DbSession

from .repository import UserRepository
from .service import UserService


def get_user_service(
    session: DbSession
) -> UserService:
    """
    Dependency function to provide a user service.
    Args:
        session (DbSession): The database session dependency.
    Returns:
        UserService: An instance of the user service.
    """
    user_repo = UserRepository(session=session)
    return UserService(user_repo=user_repo, session=session)
