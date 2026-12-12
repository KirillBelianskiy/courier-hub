"""Сборка сервисов и репозиториев на общей сессии запроса."""

from typing import Annotated

from fastapi import Depends

from app.core.config import SettingsDep
from app.db.session import SessionDep
from app.modules.addresses.repository import AddressRepository
from app.modules.addresses.service import AddressService
from app.modules.analytics.repository import AnalyticsRepository
from app.modules.analytics.service import AnalyticsService
from app.modules.assignments.repository import AssignmentRepository
from app.modules.assignments.service import AssignmentService
from app.modules.auth.service import AuthService
from app.modules.couriers.repository import CourierRepository
from app.modules.couriers.service import CourierService
from app.modules.deliveries.repository import DeliveryRepository
from app.modules.deliveries.service import DeliveryService
from app.modules.orders.repository import OrderRepository
from app.modules.orders.service import OrderService
from app.modules.service_levels.repository import ServiceLevelRepository
from app.modules.service_levels.service import ServiceLevelService
from app.modules.users.repository import UserRepository
from app.modules.users.service import UserService
from app.modules.zones.repository import ZoneRepository
from app.modules.zones.service import ZoneService


def get_auth_service(session: SessionDep, settings: SettingsDep) -> AuthService:
    """Создаёт сервис аутентификации с репозиторием пользователей и настройками."""
    return AuthService(session=session, users=UserRepository(session), settings=settings)


def get_user_service(session: SessionDep) -> UserService:
    """Создаёт сервис управления учётными записями."""
    return UserService(session=session, users=UserRepository(session))


def get_courier_service(session: SessionDep, settings: SettingsDep) -> CourierService:
    """Создаёт сервис курьеров с доступом к аккаунтам, зонам и хешированию паролей."""
    return CourierService(
        session=session,
        couriers=CourierRepository(session),
        users=UserRepository(session),
        zones=ZoneRepository(session),
        auth=get_auth_service(session, settings),
    )


def get_zone_service(session: SessionDep) -> ZoneService:
    """Создаёт сервис справочника зон на сессии запроса."""
    return ZoneService(session=session, zones=ZoneRepository(session))


def get_address_service(session: SessionDep) -> AddressService:
    """Создаёт сервис адресной книги и подключает справочник зон."""
    return AddressService(
        session=session, addresses=AddressRepository(session), zones=ZoneRepository(session)
    )


def get_service_level_service(session: SessionDep) -> ServiceLevelService:
    """Создаёт сервис справочника тарифов на сессии запроса."""
    return ServiceLevelService(session=session, service_levels=ServiceLevelRepository(session))


def get_order_service(session: SessionDep) -> OrderService:
    """Создаёт сервис заказов с репозиториями для общей транзакции."""
    return OrderService(
        session=session,
        orders=OrderRepository(session),
        service_levels=ServiceLevelRepository(session),
        deliveries=DeliveryRepository(session),
    )


def get_assignment_service(session: SessionDep) -> AssignmentService:
    """Создаёт сервис назначений с репозиториями назначений и заказов."""
    return AssignmentService(
        session=session,
        assignments=AssignmentRepository(session),
        orders=OrderRepository(session),
    )


def get_delivery_service(session: SessionDep) -> DeliveryService:
    """Создаёт сервис доставки с репозиториями назначений и итогов."""
    return DeliveryService(
        session=session,
        deliveries=DeliveryRepository(session),
        assignments=AssignmentRepository(session),
    )


def get_analytics_service(session: SessionDep, settings: SettingsDep) -> AnalyticsService:
    """Создаёт сервис аналитики с репозиторием отчётов и настройками города."""
    return AnalyticsService(
        session=session, analytics=AnalyticsRepository(session), settings=settings
    )


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
UserServiceDep = Annotated[UserService, Depends(get_user_service)]
CourierServiceDep = Annotated[CourierService, Depends(get_courier_service)]
ZoneServiceDep = Annotated[ZoneService, Depends(get_zone_service)]
AddressServiceDep = Annotated[AddressService, Depends(get_address_service)]
ServiceLevelServiceDep = Annotated[ServiceLevelService, Depends(get_service_level_service)]
OrderServiceDep = Annotated[OrderService, Depends(get_order_service)]
AssignmentServiceDep = Annotated[AssignmentService, Depends(get_assignment_service)]
DeliveryServiceDep = Annotated[DeliveryService, Depends(get_delivery_service)]
AnalyticsServiceDep = Annotated[AnalyticsService, Depends(get_analytics_service)]
