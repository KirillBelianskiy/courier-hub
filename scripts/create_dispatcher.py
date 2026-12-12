"""Provision the first dispatcher in an initialized Courier Hub database."""

import argparse
import asyncio
from getpass import getpass

from pydantic import EmailStr, TypeAdapter
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.common.enums import UserRole
from app.core.config import get_settings
from app.db.models import Base
from app.modules.auth.service import PASSWORD_HASH
from app.modules.users.models import User


async def create_dispatcher(email: str, name: str, password: str) -> int:
    """Insert one dispatcher without altering any existing account."""
    Base.registry.configure()
    hashed = await asyncio.to_thread(PASSWORD_HASH.hash, password)
    engine = create_async_engine(get_settings().database_url(migration=True))
    try:
        async with async_sessionmaker(engine).begin() as session:
            user = User(
                email=email.lower(),
                full_name=name,
                password_hash=hashed,
                role=UserRole.DISPATCHER,
            )
            session.add(user)
            await session.flush()
            return user.id
    finally:
        await engine.dispose()


def main() -> None:
    """Read the administrator's password interactively and print the account ID."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    email = TypeAdapter(EmailStr).validate_python(args.email)
    name = args.name.strip()
    if not 1 <= len(name) <= 120:
        parser.error("Name must contain 1 to 120 characters")
    password = getpass("Dispatcher password: ")
    if not 8 <= len(password) <= 128:
        parser.error("Password must contain 8 to 128 characters")
    try:
        ident = asyncio.run(create_dispatcher(email, name, password))
    except IntegrityError as exc:
        raise SystemExit("Cannot create a dispatcher with those details") from exc
    print(f"Created dispatcher {ident}")


if __name__ == "__main__":
    main()
