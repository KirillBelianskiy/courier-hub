"""Coordinate customer registration and authentication."""

from dataclasses import dataclass

from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.security import AccessClaims, Actor
from app.modules.auth.schemas import AccessToken, CustomerRegistration, LoginRequest
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserRead


@dataclass(slots=True)
class AuthService:
    """Coordinate customer registration and authentication."""

    session: AsyncSession
    users: UserRepository
    settings: Settings

    async def register(self, payload: CustomerRegistration) -> UserRead:
        """Register a customer and raise StateConflict for an existing email."""
        raise NotImplementedError

    async def authenticate(self, payload: LoginRequest) -> AccessToken:
        """Issue a token or reject invalid credentials and inactive accounts."""
        raise NotImplementedError

    def create_access_token(self, actor: Actor) -> AccessToken:
        """Encode the subject, role, timing, issuer and audience claims."""
        raise NotImplementedError

    def verify_access_token(self, token: str) -> AccessClaims:
        """Verify the signature and claims or raise AuthenticationError."""
        raise NotImplementedError

    def hash_password(self, password: SecretStr) -> str:
        """Produce the Argon2 password hash for a new account."""
        raise NotImplementedError

    def verify_password(self, password: SecretStr, password_hash: str) -> bool:
        """Check a password against its stored Argon2 hash."""
        raise NotImplementedError
