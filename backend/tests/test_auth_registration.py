"""Regression tests for safe public account registration."""
from types import SimpleNamespace

import pytest

from app.api import auth
from app.models.user import UserRole
from app.schemas.user import UserCreate


class _ScalarResult:
    def scalar_one_or_none(self):
        return None


class _FakeDB:
    def __init__(self):
        self.added = None

    async def execute(self, _statement):
        return _ScalarResult()

    def add(self, instance):
        self.added = instance

    async def commit(self):
        pass

    async def refresh(self, _instance):
        pass


@pytest.mark.asyncio
async def test_public_registration_cannot_assign_admin_role(monkeypatch):
    monkeypatch.setattr(auth, "get_password_hash", lambda _password: "hashed-password")
    db = _FakeDB()
    payload = UserCreate(
        email="new.user@example.test",
        username="new-user",
        full_name="New User",
        password="a-strong-test-password",
        role=UserRole.ADMIN,
    )

    created = await auth.register(payload, db)

    assert db.added is created
    assert created.role == UserRole.VIEWER
    assert created.hashed_password == "hashed-password"


@pytest.mark.asyncio
async def test_refresh_token_is_rejected_as_access_credential(monkeypatch):
    from fastapi import HTTPException

    from app.core import security

    async def unexpected_db_query(_statement):
        raise AssertionError("database must not be queried for a refresh token")

    db = SimpleNamespace(execute=unexpected_db_query)
    monkeypatch.setattr(
        security,
        "decode_token",
        lambda _token: {"sub": "123", "type": "refresh"},
    )

    with pytest.raises(HTTPException) as exc_info:
        await security.get_current_user(token="refresh-token", db=db)

    assert exc_info.value.status_code == 401
