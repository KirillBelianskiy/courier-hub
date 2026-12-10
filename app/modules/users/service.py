"""Coordinate users."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import UserRole
from app.common.pagination import Page, project_page
from app.core.exceptions import AccessDenied, StateConflict, require_found
from app.core.security import Actor, ensure_role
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
        if actor.user_id != user_id and actor.role != UserRole.DISPATCHER:
            raise AccessDenied("Only your own account is visible")
        return UserRead.model_validate(require_found(await self.users.get(user_id)))

    async def get_users(self, actor: Actor, query: UserQuery) -> Page[UserRead]:
        """Return a filtered page for a dispatcher."""
        ensure_role(actor, UserRole.DISPATCHER)
        return project_page(await self.users.list_page(query), UserRead, query)

    async def update_user(self, actor: Actor, payload: UserUpdate) -> UserRead:
        """Change the current actor's display name."""
        async with self.session.begin():
            user = require_found(await self.users.get(actor.user_id, for_update=True))
            await self.users.update(user, payload)
            return UserRead.model_validate(user)

    async def deactivate_user(self, actor: Actor, user_id: int) -> UserRead:
        """Deactivate a customer or an unoccupied courier, or raise StateConflict."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            profile = await self.couriers.get(user_id, for_update=True)
            user = require_found(await self.users.get(user_id, for_update=True))
            if user.role == UserRole.DISPATCHER:
                raise StateConflict("Dispatcher accounts require administrative provisioning")
            if profile is not None and await self.couriers.has_active_assignment(user_id):
                raise StateConflict("The courier has an active assignment")
            await self.users.deactivate(user)
            return UserRead.model_validate(user)
