"""FastAPI entry point for the Courier Hub delivery service."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response
from fastapi.exceptions import RequestValidationError
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.exc import TimeoutError as DatabaseTimeout
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.exceptions import DomainError
from app.core.http import (
    error_responses,
    handle_database_error,
    handle_domain_error,
    handle_invalid_request,
    handle_unexpected_error,
)
from app.db.models import Base
from app.db.session import SessionDep
from app.modules.addresses.router import router as addresses_router
from app.modules.analytics.router import router as analytics_router
from app.modules.assignments.router import courier_router, dispatch_router
from app.modules.auth.router import router as auth_router
from app.modules.couriers.router import router as couriers_router
from app.modules.deliveries.router import router as deliveries_router
from app.modules.orders.router import router as orders_router
from app.modules.service_levels.router import router as service_levels_router
from app.modules.users.router import router as users_router
from app.modules.zones.router import router as zones_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Configure a lazy database pool when application credentials are present."""
    settings = get_settings()
    engine = None
    password = settings.db_app_password
    app.state.session_factory = None
    if password is not None and password.get_secret_value():
        engine = create_async_engine(
            settings.database_url(), isolation_level="READ COMMITTED", pool_pre_ping=True
        )
        app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        yield
    finally:
        if engine is not None:
            await engine.dispose()


app = FastAPI(
    title="Courier Hub API",
    version="0.1.0",
    description="""1. Войдите через **POST /auth/login** и вставьте access_token в **Authorize**.
Для смены роли нажмите Logout и введите новый токен. Пароль демостенда задан в DEMO_PASSWORD.

2. Клиент `customer1@example.com` оформляет заказ в Orders. Диспетчер
`dispatcher@example.com` назначает курьера в Dispatch. Курьеры `courier1@example.com` и
`courier2@example.com` работают в Deliveries. В стандартном наборе их ID равны 2 и 3.

3. Для вручения выполните pickup → complete. Для возврата замените курьера до забора,
затем под вторым токеном выполните pickup → fail. Для отмены используйте cancel до pickup.
Проверяйте историю в Orders и отчёты в Analytics.

Коллекции принимают limit, offset и direction. В sort выбирайте поле из списка.
Периоды включают date_from и исключают date_to по времени города.""",
    swagger_ui_parameters={"filter": True, "docExpansion": "list", "defaultModelsExpandDepth": -1},
    openapi_tags=[
        {"name": tag}
        for tag in (
            "Auth",
            "Orders",
            "Dispatch",
            "Deliveries",
            "Analytics",
            "Addresses",
            "Couriers",
            "Service levels",
            "Zones",
            "Users",
        )
    ],
    responses=error_responses(500, 503),
    lifespan=lifespan,
)
Base.registry.configure()
app.add_exception_handler(DomainError, handle_domain_error)
app.add_exception_handler(RequestValidationError, handle_invalid_request)
app.add_exception_handler(Exception, handle_unexpected_error)
for error in (DBAPIError, DatabaseTimeout, OSError):
    app.add_exception_handler(error, handle_database_error)

for router in (
    auth_router,
    users_router,
    couriers_router,
    zones_router,
    addresses_router,
    service_levels_router,
    orders_router,
    dispatch_router,
    courier_router,
    deliveries_router,
    analytics_router,
):
    app.include_router(router)


@app.get("/health", include_in_schema=False)
async def health(session: SessionDep, response: Response) -> dict[str, str]:
    """Verify that the runtime role can connect to its database."""
    database = await session.scalar(text("SELECT current_database()"))
    if isinstance(database, str) and database.endswith("_demo"):
        response.headers["X-Courier-Demo"] = "1"
    return {"status": "ok"}
