"""Customer registration, credential and token DTOs."""

from typing import Annotated, Literal

from pydantic import ConfigDict, EmailStr, Field, SecretStr

from app.common.schemas import Name, RequestModel


class LoginRequest(RequestModel):
    """Accept the credentials of an existing account."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"email": "customer1@example.com", "password": "<DEMO_PASSWORD>"}]
        }
    )

    email: Annotated[EmailStr, Field(max_length=254)]
    password: Annotated[SecretStr, Field(min_length=1, max_length=128)]


class AccountCredentials(RequestModel):
    """Accept credentials and a name for a new account."""

    email: Annotated[EmailStr, Field(max_length=254)]
    password: Annotated[SecretStr, Field(min_length=8, max_length=128)]
    full_name: Name


class CustomerRegistration(AccountCredentials):
    """Create a customer through public registration."""


class AccessToken(RequestModel):
    """Return a bearer token and its lifetime in seconds."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"access_token": "<JWT>", "token_type": "bearer", "expires_in": 1800}]
        }
    )

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: Annotated[int, Field(gt=0)]
