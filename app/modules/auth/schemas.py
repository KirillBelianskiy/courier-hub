"""Схемы регистрации, входа и токенов."""

from typing import Annotated, Literal

from pydantic import ConfigDict, EmailStr, Field, SecretStr

from app.common.schemas import Name, RequestModel


class LoginRequest(RequestModel):
    """Учётные данные пользователя для входа."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"email": "customer1@example.com", "password": "<DEMO_PASSWORD>"}]
        }
    )

    email: Annotated[EmailStr, Field(max_length=254)]
    password: Annotated[SecretStr, Field(min_length=1, max_length=128)]


class AccountCredentials(RequestModel):
    """Имя и учётные данные для создания пользователя."""

    email: Annotated[EmailStr, Field(max_length=254)]
    password: Annotated[SecretStr, Field(min_length=8, max_length=128)]
    full_name: Name


class CustomerRegistration(AccountCredentials):
    """Данные клиента для публичной регистрации."""


class AccessToken(RequestModel):
    """Токен доступа и срок его действия в секундах."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"access_token": "<JWT>", "token_type": "bearer", "expires_in": 1800}]
        }
    )

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: Annotated[int, Field(gt=0)]
