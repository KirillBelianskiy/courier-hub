"""Persist and read users."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import UserRole
from app.common.pagination import RepositoryPage
from app.modules.users.models import User
from app.modules.users.schemas import UserQuery, UserUpdate


@dataclass(slots=True)
class UserRepository:
    """Persist and read users."""

    session: AsyncSession

    async def create(
        self, *, email: str, full_name: str, password_hash: str, role: UserRole
    ) -> User:
        """Stage a user account and surface duplicate email conflicts."""
        raise NotImplementedError

    async def get(self, user_id: int, *, for_update: bool = False) -> User | None:
        """Fetch an account by ID and optionally acquire a row lock."""
        raise NotImplementedError

    async def get_by_email(self, email: str) -> User | None:
        """Find an account using its normalized email."""
        raise NotImplementedError

    async def list_page(self, query: UserQuery) -> RepositoryPage[User]:
        """Page through users by filters and stable sorting."""
        raise NotImplementedError

    async def update(self, user: User, payload: UserUpdate) -> User:
        """Stage an update of allowed user profile fields."""
        raise NotImplementedError

    async def deactivate(self, user: User) -> User:
        """Stage deactivation while retaining the account and its references."""
        raise NotImplementedError
