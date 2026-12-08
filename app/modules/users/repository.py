"""Persist and read users."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import UserRole
from app.common.pagination import RepositoryPage
from app.db.queries import paginate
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
        user = User(email=email, full_name=full_name, password_hash=password_hash, role=role)
        self.session.add(user)
        await self.session.flush()
        return user

    async def get(self, user_id: int, *, for_update: bool = False) -> User | None:
        """Fetch an account by ID and optionally acquire a row lock."""
        return await self.session.get(User, user_id, with_for_update=for_update)

    async def get_by_email(self, email: str) -> User | None:
        """Find an account using its normalized email."""
        return (await self.session.scalars(select(User).where(User.email == email))).one_or_none()

    async def list_page(self, query: UserQuery) -> RepositoryPage[User]:
        """Page through users by filters and stable sorting."""
        stmt = select(User)
        if query.role is not None:
            stmt = stmt.where(User.role == query.role)
        if query.is_active is not None:
            stmt = stmt.where(User.is_active == query.is_active)
        sort = {"id": User.id, "email": User.email, "created_at": User.created_at}
        return await paginate(self.session, stmt, query, sort[query.sort], User.id)

    async def update(self, user: User, payload: UserUpdate) -> User:
        """Stage an update of allowed user profile fields."""
        user.full_name = payload.full_name
        return user

    async def deactivate(self, user: User) -> User:
        """Stage deactivation while retaining the account and its references."""
        user.is_active = False
        return user
