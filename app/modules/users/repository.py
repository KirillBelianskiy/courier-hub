"""Запросы и операции над учётными записями."""

from dataclasses import dataclass

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import UserRole
from app.common.pagination import RepositoryPage
from app.core.exceptions import require_found
from app.db.queries import paginate
from app.modules.users.models import User
from app.modules.users.schemas import UserQuery, UserUpdate


@dataclass(slots=True)
class UserRepository:
    """Репозиторий пользователей."""

    session: AsyncSession

    async def create(
        self, *, email: str, full_name: str, password_hash: str, role: UserRole
    ) -> User:
        """Создаёт учётную запись с проверкой уникальности адреса почты."""
        user_id = await self.session.scalar(
            text("SELECT courier.register_account(:email, :name, :hash, :role)"),
            {"email": email, "name": full_name, "hash": password_hash, "role": role.value},
        )
        return require_found(await self.get(int(user_id)))

    async def get(self, user_id: int, *, for_update: bool = False) -> User | None:
        """Находит учётную запись по идентификатору и при необходимости блокирует строку."""
        return await self.session.get(User, user_id, with_for_update=for_update)

    async def get_by_email(self, email: str) -> User | None:
        """Находит учётную запись по нормализованному адресу почты."""
        return (await self.session.scalars(select(User).where(User.email == email))).one_or_none()

    async def list_page(self, query: UserQuery) -> RepositoryPage[User]:
        """Возвращает страницу пользователей с фильтрами и стабильной сортировкой."""
        stmt = select(User)
        if query.role is not None:
            stmt = stmt.where(User.role == query.role)
        if query.is_active is not None:
            stmt = stmt.where(User.is_active == query.is_active)
        sort = {"id": User.id, "email": User.email, "created_at": User.created_at}
        return await paginate(self.session, stmt, query, sort[query.sort], User.id)

    async def update(self, user: User, payload: UserUpdate) -> User:
        """Сохраняет изменения разрешённых полей профиля."""
        user.full_name = payload.full_name
        return user

    async def deactivate(self, user_id: int) -> User:
        """Деактивирует учётную запись под той же блокировкой профиля, что и при назначении."""
        await self.session.execute(text("SELECT courier.deactivate_account(:id)"), {"id": user_id})
        return require_found(await self.session.get(User, user_id, populate_existing=True))
