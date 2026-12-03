"""FastAPI entry point for the Courier Hub architecture scaffold."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.http import error_responses, handle_unimplemented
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
    description="API contracts for a city courier service. Business operations return 501.",
    responses=error_responses(500, 501),
    lifespan=lifespan,
)
app.add_exception_handler(NotImplementedError, handle_unimplemented)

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
