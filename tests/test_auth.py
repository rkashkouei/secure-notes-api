"""Unit tests for JWT verification (no HTTP involved)."""

import jwt
import pytest

from app.auth import InvalidTokenError, decode_user_id
from app.config import DEFAULT_JWT_SECRET
from tests.conftest import ALICE_TOKEN, BOB_TOKEN

# A 32+ byte key for tokens we forge ourselves (avoids PyJWT's key-length warning).
OTHER_SECRET = "a-completely-different-secret-of-32-bytes!"


def test_provided_tokens_map_to_their_users():
    assert decode_user_id(ALICE_TOKEN) == "user-1"
    assert decode_user_id(BOB_TOKEN) == "user-2"


def test_token_signed_with_wrong_secret_is_rejected():
    forged = jwt.encode({"sub": "user-1"}, OTHER_SECRET, algorithm="HS256")
    with pytest.raises(InvalidTokenError):
        decode_user_id(forged)


def test_tampered_payload_is_rejected():
    header, _payload, signature = ALICE_TOKEN.split(".")
    bob_payload = BOB_TOKEN.split(".")[1]
    with pytest.raises(InvalidTokenError):
        decode_user_id(f"{header}.{bob_payload}.{signature}")


def test_alg_none_token_is_rejected():
    unsigned = jwt.encode({"sub": "user-1"}, key=None, algorithm="none")
    with pytest.raises(InvalidTokenError):
        decode_user_id(unsigned)


def test_token_without_sub_is_rejected():
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        no_sub = jwt.encode({"email": "x@example.com"}, DEFAULT_JWT_SECRET, algorithm="HS256")
    with pytest.raises(InvalidTokenError):
        decode_user_id(no_sub)


def test_garbage_is_rejected():
    with pytest.raises(InvalidTokenError):
        decode_user_id("not-a-jwt")
