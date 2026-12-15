from pydantic import UUID4, BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    """ 
    A user creation schema. 
    This schema is used to validate the data required for creating a new user.
    """

    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr
    first_name: str = Field(min_length=2, max_length=100)
    last_name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=8)


class UserResponse(BaseModel):
    """
    A user response schema.
    This schema is used to define the structure of the user data returned in API responses.
    """
    model_config = ConfigDict(from_attributes=True)

    id: UUID4
    email: EmailStr
    first_name: str
    last_name: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
