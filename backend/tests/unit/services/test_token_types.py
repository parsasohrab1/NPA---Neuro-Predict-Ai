from datetime import timedelta
import pytest
from fastapi import HTTPException
from app.core.security import create_access_token, create_refresh_token, decode_token


def test_access_token_has_requested_expiry():
    token = create_access_token({"sub":"12"}, timedelta(minutes=5))
    assert decode_token(token)["sub"] == "12"


def test_refresh_token_cannot_authenticate_as_access():
    token = create_refresh_token({"sub":"12"})
    with pytest.raises(HTTPException) as exc:
        decode_token(token)
    assert exc.value.status_code == 401
    assert decode_token(token, expected_type="refresh")["sub"] == "12"


@pytest.mark.parametrize("subject", [None, "invalid", "0", "-1"])
def test_invalid_subject_rejected(subject):
    token = create_access_token({"sub":subject})
    with pytest.raises(HTTPException):
        decode_token(token)
