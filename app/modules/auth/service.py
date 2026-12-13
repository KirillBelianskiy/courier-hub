"""Сервис регистрации и входа."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.common.enums import UserRole
from app.core.config import Settings
from app.core.exceptions import AuthenticationError, DatabaseUnavailable
from app.core.security import JWT_ALGORITHM, AccessClaims, Actor
from app.modules.auth.schemas import AccessToken, CustomerRegistration, LoginRequest
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserRead

PASSWORD_HASH = PasswordHash.recommended()


@dataclass(slots=True)
class AuthService:
    """Регистрация клиентов, проверка паролей и работа с JWT."""

    session: AsyncSession
    users: UserRepository
    settings: Settings

    async def register(self, payload: CustomerRegistration) -> UserRead:
        """Регистрирует клиента или вызывает StateConflict при повторе адреса почты."""
        hashed = await run_in_threadpool(self.hash_password, payload.password)
        async with self.session.begin():
            account = await self.users.create(
                email=str(payload.email).lower(),
                full_name=payload.full_name,
                password_hash=hashed,
                role=UserRole.CUSTOMER,
            )
            return UserRead.model_validate(account)

    async def authenticate(self, payload: LoginRequest) -> AccessToken:
        """Выдаёт токен после проверки пароля и активности учётной записи."""
        user = await self.users.get_by_email(str(payload.email).lower())
        password_hash = user.password_hash if user is not None else None
        if password_hash is None:
            await run_in_threadpool(PASSWORD_HASH.hash, payload.password.get_secret_value())
            valid = False
        else:
            valid = await run_in_threadpool(self.verify_password, payload.password, password_hash)
        if user is None or not user.is_active or not valid:
            raise AuthenticationError("Invalid email or password")
        return self.create_access_token(Actor(user.id, user.role))

    def create_access_token(self, actor: Actor) -> AccessToken:
        """Кодирует в токене идентификатор, роль, время, издателя и получателя."""
        secret = self.settings.jwt_secret
        if secret is None or len(secret.get_secret_value().encode()) < 32:
            raise DatabaseUnavailable("Authentication is not configured")
        now = datetime.now(UTC)
        lifetime = timedelta(minutes=self.settings.jwt_access_ttl_minutes)
        token = jwt.encode(
            {
                "sub": str(actor.user_id),
                "role": actor.role.value,
                "iat": now,
                "exp": now + lifetime,
                "iss": self.settings.jwt_issuer,
                "aud": self.settings.jwt_audience,
            },
            secret.get_secret_value(),
            algorithm=JWT_ALGORITHM,
        )
        return AccessToken(access_token=token, expires_in=int(lifetime.total_seconds()))

    def verify_access_token(self, token: str) -> AccessClaims:
        """Проверяет подпись и поля токена или вызывает AuthenticationError."""
        secret = self.settings.jwt_secret
        if secret is None or len(secret.get_secret_value().encode()) < 32:
            raise DatabaseUnavailable("Authentication is not configured")
        try:
            claims = jwt.decode(
                token,
                secret.get_secret_value(),
                algorithms=[JWT_ALGORITHM],
                issuer=self.settings.jwt_issuer,
                audience=self.settings.jwt_audience,
                options={"require": ["sub", "role", "iat", "exp", "iss", "aud"]},
            )
            subject = claims["sub"]
            if not isinstance(subject, str) or not subject.isascii() or not subject.isdecimal():
                raise ValueError("Invalid subject")
            if type(claims["iat"]) is not int or type(claims["exp"]) is not int:
                raise ValueError("Invalid token times")
            if claims["exp"] <= claims["iat"]:
                raise ValueError("Invalid lifetime")
            user_id = int(subject)
            if not 0 < user_id < 2**63:
                raise ValueError("Invalid subject")
            return AccessClaims(
                user_id,
                UserRole(claims["role"]),
                datetime.fromtimestamp(claims["iat"], UTC),
                datetime.fromtimestamp(claims["exp"], UTC),
            )
        except (jwt.InvalidTokenError, ValueError, TypeError, OverflowError, OSError) as exc:
            raise AuthenticationError("Invalid access token") from exc

    def hash_password(self, password: SecretStr) -> str:
        """Вычисляет хеш пароля новой учётной записи с помощью Argon2."""
        return PASSWORD_HASH.hash(password.get_secret_value())

    def verify_password(self, password: SecretStr, password_hash: str) -> bool:
        """Проверяет пароль по сохранённому хешу Argon2."""
        try:
            return PASSWORD_HASH.verify(password.get_secret_value(), password_hash)
        except UnknownHashError:
            return False
