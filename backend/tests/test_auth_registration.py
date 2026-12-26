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
        email="new.user@example.com",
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


@pytest.mark.asyncio
async def test_signed_refresh_is_rejected_by_both_transports():
    from app.core import security
    from fastapi import HTTPException

    token = security.create_refresh_token({"sub": "7"})
    with pytest.raises(HTTPException) as error:
        await security.get_current_user(token=token, db=None)
    assert error.value.status_code == 401
    assert await security.get_current_user_from_token(token) is None


@pytest.mark.parametrize("role,allowed", [
    ("viewer", False), ("nurse", False), ("radiologist", False),
    ("doctor", True), ("admin", True), ("unknown", False),
])
def test_clinical_role_is_explicit(role, allowed):
    from app.core.security import check_permission

    user = SimpleNamespace(role=role)
    assert check_permission(user, "doctor") is allowed
    assert not check_permission(user, "unknown")


def test_no_debug_account_route():
    assert not any(route.path.endswith("/create-test-admin") for route in auth.router.routes)


@pytest.mark.asyncio
async def test_patient_http_access_and_reassignment():
    from datetime import date

    from fastapi import FastAPI
    from httpx import ASGITransport, AsyncClient
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from app.api import patients
    from app.core.security import create_access_token
    from app.db.session import get_db
    from app.models import Patient, User

    engine = create_async_engine("sqlite+aiosqlite://")
    async with engine.begin() as conn:
        for table in (User.__table__, Patient.__table__):
            await conn.run_sync(table.create)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async with sessions() as db:
        for i, role in enumerate(["doctor", "doctor", "viewer", "admin", "radiologist"], 1):
            db.add(User(id=i, username=f"user{i}", email=f"u{i}@example.com",
                        full_name="Test", hashed_password="unused", role=role))
        for i in [1, 2]:
            db.add(Patient(id=i, patient_id=f"P{i}", first_name="Test", last_name="Case",
                           date_of_birth=date(1960, 1, 1), gender="female", assigned_doctor_id=i))
        await db.commit()

    async def session():
        async with sessions() as db:
            yield db

    app = FastAPI()
    app.include_router(patients.router)
    app.dependency_overrides[get_db] = session

    def headers(i):
        return {"Authorization": "Bearer " + create_access_token({"sub": str(i)})}

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            assert (await client.get("/patients/")).status_code == 401
            for i in (3, 5):
                assert (await client.get("/patients/", headers=headers(i))).status_code == 403
            for i in (1, 2):
                response = await client.get("/patients/?search=Case", headers=headers(i))
                assert [row["id"] for row in response.json()] == [i]
            assert (await client.get("/patients/2", headers=headers(1))).status_code == 404
            assert (await client.get("/patients/2/medical-records", headers=headers(1))).status_code == 404
            change = {"assigned_doctor_id": 2}
            assert (await client.put("/patients/1", headers=headers(1), json=change)).status_code == 403
            assert (await client.put("/patients/1", headers=headers(4), json=change)).status_code == 200
            assert (await client.get("/patients/1", headers=headers(1))).status_code == 404
            assert (await client.get("/patients/1", headers=headers(2))).status_code == 200
    finally:
        await engine.dispose()
