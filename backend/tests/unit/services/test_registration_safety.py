import asyncio
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from app.api import auth
from app.models.user import UserRole


def test_public_registration_cannot_assign_admin():
    request = SimpleNamespace(role=UserRole.ADMIN)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(auth.register(request, db=None))
    assert exc.value.status_code == 403


def test_public_registration_is_inactive_and_viewer(monkeypatch):
    captured = {}
    class FakeDB:
        async def execute(self, query):
            return SimpleNamespace(scalar_one_or_none=lambda: None)
        def add(self, user):
            captured.update(user)
        async def commit(self): pass
        async def refresh(self, user): pass
    monkeypatch.setattr(auth, "User", lambda **kwargs: kwargs)
    monkeypatch.setattr(auth, "select", lambda *args: SimpleNamespace(where=lambda *args: None))
    # The query refers to class columns before select is called.
    class FakeUser:
        email = username = SimpleNamespace(__eq__=lambda *args: None)
        def __new__(cls, **kwargs): return kwargs
    monkeypatch.setattr(auth, "User", FakeUser)
    monkeypatch.setattr(auth, "get_password_hash", lambda password: "hash")
    request = SimpleNamespace(role=UserRole.VIEWER, email="a@example.test", username="test",
        full_name="Test", password="test-password", license_number=None, department=None, institution=None)
    asyncio.run(auth.register(request, FakeDB()))
    assert captured["role"] == UserRole.VIEWER
    assert captured["is_active"] is False
    assert captured["is_verified"] is False
