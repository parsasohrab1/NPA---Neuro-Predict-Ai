"""Offline regression checks for the core runtime."""
import json
import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import Response

from app.core import cache, connection_pool, crypto, metrics, versioning
from app.core import logging as structured


async def test_cache_round_trip_and_expiry(monkeypatch):
    service = cache.CacheService()
    client = AsyncMock()
    monkeypatch.setattr(cache.redis, "from_url", AsyncMock(return_value=client))
    monkeypatch.setattr(cache, "cache_service", service)
    await service.connect()
    client.ping.assert_awaited_once()
    assert await cache.set_cached_response("items:1", {"ok": True}, 60)
    key, ttl, value = client.setex.await_args.args
    assert (key, ttl) == ("items:1", 60)
    client.get.return_value = value
    assert await cache.get_cached_response(key) == {"ok": True}
    loader = AsyncMock(return_value=42)
    assert await service.get_or_set("items", "1", loader) == {"ok": True}
    loader.assert_not_awaited()
    client.get.return_value = None
    assert await service.get_or_set("items", "2", loader) == 42
    client.set.assert_awaited_with("items:2", b"42")
    client.exists.return_value = 1
    assert await service.exists("items", "2")
    client.incrby.return_value = 43
    assert await service.increment("items", "2") == 43
    assert await service.delete("items", "2")

    async def scan(match):
        if match == "items:*":
            yield b"items:1"

    client.scan_iter = scan
    client.delete.return_value = 1
    assert await cache.invalidate_cache_pattern("items:*") == 1
    client.delete.assert_awaited_with(b"items:1")
    assert await cache.invalidate_cache_pattern("*") == 0
    await cache.invalidate_product_cache(1)
    await service.disconnect()
    client.close.assert_awaited_once()


@pytest.mark.parametrize("connected", [True, False])
async def test_cache_failure_is_nonfatal(monkeypatch, connected):
    service = cache.CacheService()
    client = AsyncMock()
    for name in ("get", "set", "exists", "incrby", "delete"):
        getattr(client, name).side_effect = ConnectionError()
    client.scan_iter = Mock(side_effect=ConnectionError())
    if not connected:
        client.ping.side_effect = ConnectionError()
    monkeypatch.setattr(cache.redis, "from_url", AsyncMock(return_value=client))
    await service.connect()
    assert service.enabled is connected
    assert await service.get("n", "k", 7) == 7
    assert not await service.set("n", "k", 1)
    assert not await service.delete("n", "k")
    assert not await service.exists("n", "k")
    assert await service.increment("n", "k") is None
    assert await service.delete_pattern("n", "*") == 0
    assert await service.get_or_set("n", "k", 0) == 0


def test_context_and_headers():
    req = SimpleNamespace(url=SimpleNamespace(path="/catalog"))
    keys = [cache.generate_cache_key("items", request=req, current_user=SimpleNamespace(id=i),
                                     optional=None) for i in (1, 2)]
    assert keys[0] != keys[1]
    response = Response()
    versioning.set_deprecation_headers(response, "later", "/guide")
    assert response.headers["deprecation"] == "true"
    assert response.headers["sunset"] == "later"
    assert "/guide" in response.headers["link"]
    token = crypto.encrypt_text("نمونه")
    assert crypto.decrypt_text(token) == "نمونه"
    assert crypto.decrypt_text("invalid") is None


def test_structured_logging(monkeypatch, capsys):
    root = logging.Logger("isolated")
    root.addHandler(logging.NullHandler())
    monkeypatch.setattr(structured.logging, "getLogger", lambda name=None: root)
    structured.setup_json_logging("api", "test")
    root.info("contact %s", "example@example.org", extra={"phone": "555-555-5555"})
    data = json.loads(capsys.readouterr().err)
    assert data["service"] == "api" and data["env"] == "test"
    assert "example.org" not in data["message"]
    assert "555" not in data["phone"]
    assert structured.mask_pii(None) is None


def test_pool_settings(monkeypatch):
    factory = Mock()
    monkeypatch.setattr(connection_pool, "create_async_engine", factory)
    engine = connection_pool.create_optimized_engine()
    assert factory.call_args.kwargs["pool_pre_ping"]
    session = connection_pool.create_optimized_session_factory(engine)
    assert session.kw["expire_on_commit"] is False


@pytest.mark.parametrize("kind", ["http", "websocket"])
async def test_metrics_forward_response(kind):
    async def handler(scope, receive, send):
        await send({"type": "http.response.start", "status": 503})

    send = AsyncMock()
    await metrics.MetricsMiddleware(handler)(
        {"type": kind, "path": "/test", "method": "GET"}, None, send)
    assert send.await_args.args[0]["status"] == 503
    assert metrics.get_metrics_response().status_code == 200


async def test_unscoped_fusion_requires_admin(client, auth_headers):
    url = "/api/v1/data-fusion/batch-generate"
    assert (await client.post(url, json={})).status_code == 401
    assert (await client.post(url, json={}, headers=auth_headers)).status_code == 403


def test_fusion_padding_preserves_clinical_inputs():
    import numpy as np
    from app.services.data_fusion_model import align_features

    original = np.arange(17, dtype=np.float32)
    padded = align_features(original, 20)
    np.testing.assert_array_equal(padded[17:], np.zeros(3))
    np.testing.assert_array_equal(align_features(padded, 17), original)
    with pytest.raises(ValueError):
        align_features(np.ones(20), 17)
    with pytest.raises(ValueError):
        align_features(np.ones(16), 20)
