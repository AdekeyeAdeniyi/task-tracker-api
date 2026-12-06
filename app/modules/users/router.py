from typing import Annotated

from fastapi import APIRouter, Depends, status

from .dependencies import get_user_service
from .schemas import UserCreate, UserResponse
from .service import UserService

users_router = APIRouter()
UserServiceDep = Annotated[UserService, Depends(get_user_service)]


@users_router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_user(
    user_data: UserCreate,
    service: UserServiceDep,
):
    """
    Endpoint to register a new user.
    Args:
        user_data (UserCreate): The user data for registration.
        service (UserServiceDep): The user service dependency.
    Returns:
        UserResponse: The response containing the newly created user."""
    return await service.register_user(user_data)
