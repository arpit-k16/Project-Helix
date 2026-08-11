from __future__ import annotations

from datetime import timedelta
from uuid import uuid4

from app.core.security import TokenType, create_token, decode_token, hash_password, verify_password


def test_password_hashing_roundtrip() -> None:
    password = "Correct-Horse-Battery-Staple-42!"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrong password", hashed)


def test_jwt_roundtrip() -> None:
    subject = uuid4()
    token = create_token(
        subject=subject,
        token_type=TokenType.ACCESS,
        role="viewer",
        expires_delta=timedelta(minutes=5),
    )

    payload = decode_token(token)

    assert payload["sub"] == str(subject)
    assert payload["type"] == TokenType.ACCESS.value
    assert payload["role"] == "viewer"
