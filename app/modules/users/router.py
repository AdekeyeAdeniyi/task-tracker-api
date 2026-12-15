from typing import Annotated

from fastapi import APIRouter, Depends, status

from .dependencies import get_user_service
from .schemas import UserCreate, UserResponse, TokenResponse, UserLogin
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
        UserResponse: The response containing the newly created user.
    """
    return await service.register_user(user_data)


@users_router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
)
async def login_user(
    credentials: UserLogin,
    service: UserServiceDep,
):
    """
    Endpoint to log in a user.
    Args:
        user_data (UserLogin): The user login data.
        service (UserServiceDep): The user service dependency.
    Returns:
        TokenResponse: The response containing the access token.
    """
    return await service.login(credentials)
