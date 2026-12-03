"""Coordinate users."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import Page
from app.core.security import Actor
from app.modules.couriers.repository import CourierRepository
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserQuery, UserRead, UserUpdate


@dataclass(slots=True)
class UserService:
    """Coordinate users."""

    session: AsyncSession
    users: UserRepository
    couriers: CourierRepository

    async def get_user(self, actor: Actor, user_id: int) -> UserRead:
        """Read the caller's own account or allow dispatcher access to the requested account."""
        raise NotImplementedError

    async def get_users(self, actor: Actor, query: UserQuery) -> Page[UserRead]:
        """Return a filtered page for a dispatcher."""
        raise NotImplementedError

    async def update_user(self, actor: Actor, payload: UserUpdate) -> UserRead:
        """Change the current actor's display name."""
        raise NotImplementedError

    async def deactivate_user(self, actor: Actor, user_id: int) -> UserRead:
        """Deactivate a customer or an unoccupied courier, or raise StateConflict."""
        raise NotImplementedError
