"""Операции с учётными записями."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import UserRole
from app.common.pagination import Page, project_page
from app.core.exceptions import AccessDenied, require_found
from app.core.security import Actor, ensure_role
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserQuery, UserRead, UserUpdate


@dataclass(slots=True)
class UserService:
    """Сервис чтения профилей, изменения имени и деактивации пользователей."""

    session: AsyncSession
    users: UserRepository

    async def get_user(self, actor: Actor, user_id: int) -> UserRead:
        """Возвращает пользователю его профиль или позволяет диспетчеру прочитать чужой."""
        if actor.user_id != user_id and actor.role != UserRole.DISPATCHER:
            raise AccessDenied("Only your own account is visible")
        return UserRead.model_validate(require_found(await self.users.get(user_id)))

    async def get_users(self, actor: Actor, query: UserQuery) -> Page[UserRead]:
        """Возвращает диспетчеру страницу пользователей с учётом фильтров."""
        ensure_role(actor, UserRole.DISPATCHER)
        return project_page(await self.users.list_page(query), UserRead, query)

    async def update_user(self, actor: Actor, payload: UserUpdate) -> UserRead:
        """Меняет отображаемое имя текущего пользователя."""
        async with self.session.begin():
            user = require_found(await self.users.get(actor.user_id, for_update=True))
            await self.users.update(user, payload)
            return UserRead.model_validate(user)

    async def deactivate_user(self, actor: Actor, user_id: int) -> UserRead:
        """Деактивирует клиента или свободного курьера либо вызывает StateConflict."""
        ensure_role(actor, UserRole.DISPATCHER)
        async with self.session.begin():
            return UserRead.model_validate(await self.users.deactivate(user_id))
