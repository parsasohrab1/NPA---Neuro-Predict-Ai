#!/usr/bin/env python
"""
Create the first administrator account.

There is no default password: it is read from ADMIN_PASSWORD or typed at the prompt.
    python scripts/create_admin.py
"""
import asyncio
import getpass
import importlib
import os
import pkgutil
import sys
from pathlib import Path

# Add parent directory to path for local development
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from sqlalchemy import select

from app.db.session import AsyncSessionLocal, init_db
from app.models.user import User, UserRole
from app.core.security import get_password_hash
import app.models

# Register every model so SQLAlchemy can resolve relationships between them
for module in pkgutil.iter_modules(app.models.__path__):
    importlib.import_module(f"app.models.{module.name}")

MIN_LENGTH = 12


def read_password() -> str:
    password = os.environ.get("ADMIN_PASSWORD")
    if password is None:
        password = getpass.getpass("New admin password: ")
        if password != getpass.getpass("Repeat password: "):
            sys.exit("Passwords do not match.")
    if len(password) < MIN_LENGTH or len(password.encode()) > 72:
        sys.exit(f"Password must be {MIN_LENGTH} to 72 bytes long.")
    return password


async def create_admin():
    """Create the admin user, or reset its password with --reset."""
    await init_db()
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.username == "admin"))
        admin = result.scalar_one_or_none()

        if admin and "--reset" not in sys.argv:
            print("Admin user already exists. Use --reset to change its password.")
            return

        password = read_password()
        if admin:
            admin.hashed_password = get_password_hash(password)
        else:
            session.add(User(
                email="admin@neuropredict.ai",
                username="admin",
                full_name="System Administrator",
                hashed_password=get_password_hash(password),
                role=UserRole.ADMIN,
                is_active=True,
                is_verified=True,
                institution="NeuroPredict-AI",
            ))
        await session.commit()
        print("Admin account saved. Username: admin")


if __name__ == "__main__":
    asyncio.run(create_admin())
