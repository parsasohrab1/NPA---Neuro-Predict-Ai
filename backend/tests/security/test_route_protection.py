"""Default-deny check: any new unauthenticated route fails this test."""
import pytest
from fastapi.routing import APIRoute, APIWebSocketRoute

from app.core.security import create_refresh_token
from app.main import app

PUBLIC = {
    "/", "/health", "/metrics",  # probes and Prometheus; restrict /metrics at the proxy
    "/api/v1/auth/login",
    "/api/v1/legal/terms",
    "/api/v1/security/csp/report",  # sent by browsers without credentials
    "/api/v1/monitoring/health/live",
    "/api/v1/monitoring/health/ready",
    "/api/v1/fhir/metadata",  # FHIR capability statement
}


def _has_auth(dependant) -> bool:
    for dep in dependant.dependencies:
        name = getattr(dep.call, "__qualname__", "")
        if "get_current" in name or "role_checker" in name or _has_auth(dep):
            return True
    return False


def test_every_http_route_requires_authentication():
    open_routes = sorted(
        r.path for r in app.routes
        if isinstance(r, APIRoute) and r.path not in PUBLIC and not _has_auth(r.dependant)
    )
    assert open_routes == []


def test_websocket_routes_check_a_token():
    import inspect

    sockets = [r for r in app.routes if isinstance(r, APIWebSocketRoute)]
    assert sockets
    for route in sockets:
        assert "authenticate_websocket(" in inspect.getsource(route.endpoint), route.path


def test_mock_routes_are_off_by_default():
    assert not [r.path for r in app.routes if getattr(r, "path", "").startswith("/api/v1/mock")]


@pytest.mark.asyncio
@pytest.mark.parametrize("method,path", [
    ("get", "/api/v1/admin/users"),
    ("get", "/api/v1/longitudinal/1/episodes"),
    ("get", "/api/v1/data-monitoring/recent"),
    ("get", "/api/v1/imaging/studies/1/preview"),
    ("post", "/api/v1/disease-tracking/clear-all-data"),
    ("post", "/api/v1/auth/register"),
])
async def test_anonymous_request_is_rejected(client, method, path):
    response = await getattr(client, method)(path)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_doctor_cannot_use_admin_routes(client, auth_headers):
    response = await client.get("/api/v1/admin/users", headers=auth_headers)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_dev_routes_are_hidden_even_from_admin(client, admin_auth_headers):
    response = await client.post("/api/v1/disease-tracking/clear-all-data", headers=admin_auth_headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_refresh_token_is_not_an_access_token(client, test_user):
    token = create_refresh_token({"sub": str(test_user.id)})
    response = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
