"""Authentication: turn the `Authorization: Bearer <token>` header into a user id.

Flow:
1. FastAPI's HTTPBearer reads the Authorization header.
2. decode_user_id() verifies the JWT signature with the shared secret (HS256).
3. The `sub` claim (e.g. "user-1") is returned and used as the note owner.

Any problem (no header, bad signature, malformed token, no `sub`) -> 401.
"""

import warnings

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import JWT_ALGORITHM, get_jwt_secret

# auto_error=False: we raise our own 401 with a clear message instead of
# FastAPI's default (which has differed between versions: 403 vs 401).
# HTTPBearer also adds the "Authorize" button to the Swagger UI at /docs.
bearer_scheme = HTTPBearer(auto_error=False)


class InvalidTokenError(Exception):
    """Raised when a token cannot be trusted."""


def decode_user_id(token: str) -> str:
    """Verify the token and return its `sub` claim. Pure function -> easy to test."""
    try:
        with warnings.catch_warnings():
            # PyJWT >= 2.10 warns that the challenge secret is only 26 bytes
            # (RFC 7518 recommends >= 32 bytes for HS256). The secret is given
            # by the challenge, so we silence only this warning, only here.
            # TODO: use a secret of at least 32 random bytes in production.
            warnings.filterwarnings("ignore", message=".*HMAC key.*")
            payload = jwt.decode(
                token,
                get_jwt_secret(),
                # Pin the algorithm: never trust the "alg" from the token
                # header (prevents the "alg: none" / algorithm-confusion attack).
                algorithms=[JWT_ALGORITHM],
                options={"require": ["sub"]},
            )
    except jwt.PyJWTError as exc:
        # Covers bad signature, malformed token, missing "sub", expired "exp"...
        raise InvalidTokenError(str(exc)) from exc

    user_id = payload.get("sub")
    if not isinstance(user_id, str) or not user_id:
        raise InvalidTokenError("Token 'sub' claim must be a non-empty string")
    # TODO: the provided tokens have no "exp". With real tokens we would also
    # require "exp" (and maybe check "iss"/"aud").
    return user_id


def get_current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    """FastAPI dependency: every protected endpoint asks for this."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized("Missing or invalid Authorization header")
    try:
        return decode_user_id(credentials.credentials)
    except InvalidTokenError:
        # Do not leak the exact reason to the client; log it in a real system.
        raise _unauthorized("Invalid token")


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )
